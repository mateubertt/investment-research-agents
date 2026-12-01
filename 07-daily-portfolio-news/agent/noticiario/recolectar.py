"""Recoge las noticias del periodo y las guarda en datos/AAAA-MM-DD/bruto.json.

Uso:
    python -m noticiario.recolectar             # desde el último informe (o el día hábil previo)
    python -m noticiario.recolectar --horas 24  # últimas 24 h, para pruebas

No modifica el estado: eso lo hace `python -m noticiario.rutina cerrar` cuando el PDF ya está hecho.
"""
import argparse
import json
import math
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from functools import partial
from urllib.parse import quote_plus

from . import estado, filtros, ventana
from .config import RAIZ, Empresa, cargar
from .fuentes import bolsas, feeds, mercado, paginas, sec
from .modelo import AGREGADOR, COMPANIA, PRENSA, Noticia

# --- Fuentes por empresa ------------------------------------------------------------------------

def _feed_empresa(emp: Empresa, url: str, fuente: str, nivel: int, tipo: str, hasta: datetime,
                  muro: bool | str = False, medio: str = "", medios_pago: dict | None = None) -> list[Noticia]:
    noticias = []
    for e in feeds.leer(url):
        medio_e = e["medio"] or medio
        noticias.append(Noticia(
            emp.ticker, e["titular"], e["url"], e["fecha"] or hasta, fuente, nivel, tipo, medio=medio_e,
            extracto=e["extracto"],
            muro_pago=filtros.muro_pago(medio_e, medios_pago) if medios_pago else muro,
            clave="" if e["fecha"] else f"feed:{e['url']}"))
    return noticias


def tareas_empresa(emp: Empresa, fuentes: dict, desde: datetime, hasta: datetime) -> list[tuple]:
    f, agr = emp.fuentes, fuentes["agregadores"]
    t = []
    if "sec" in f:
        t.append(("sec_edgar", partial(sec.recoger, emp, desde, hasta)))
    if "asx" in f:
        t.append(("asx", partial(bolsas.asx, emp, desde, hasta)))
    if "rns" in f:
        t.append(("rns_investegate", partial(bolsas.rns, emp, desde, hasta)))
    if "tmx" in f:
        t.append(("tmx_money", partial(bolsas.tmx, emp, desde, hasta)))
    if "ir_rss" in f:
        t.append(("ir_rss", partial(_feed_empresa, emp, f["ir_rss"], "ir_rss", 2, COMPANIA, hasta, medio=emp.nombre)))
    if emp.ticker in paginas.RECOLECTORES_HTML:
        t.append(("ir_html", partial(paginas.RECOLECTORES_HTML[emp.ticker], emp, desde, hasta)))

    # Agregadores. Google News en inglés para todas; en español (Chile) solo para las que tienen
    # vínculo con Chile: en el resto trae sobre todo noticias locales de consumo.
    gn = agr["google_news"]
    dias = math.ceil((hasta - desde).total_seconds() / 86400) + 1
    ediciones = gn["ediciones"] if emp.prensa_es else gn["ediciones"][:1]
    for ed in ediciones:
        url = gn["url"].format(consulta=quote_plus(emp.google), dias=dias, **ed)
        t.append((f"google_news_{ed['hl']}", partial(_feed_empresa, emp, url, "google_news", 4, AGREGADOR,
                                                     hasta, medios_pago=gn["medios_pago"])))
    t.append(("yahoo_finance", partial(_feed_empresa, emp, agr["yahoo_finance"]["url"].format(yahoo=emp.yahoo),
                                       "yahoo_finance", 4, AGREGADOR, hasta, medio="Yahoo Finance")))
    if emp.cotiza_en_eeuu:
        t.append(("seeking_alpha", partial(_feed_empresa, emp, agr["seeking_alpha"]["url"].format(ticker=emp.ticker),
                                           "seeking_alpha", 4, AGREGADOR, hasta, muro="parcial", medio="Seeking Alpha")))
        if emp.es_posicion:
            t.append(("nasdaq", partial(_feed_empresa, emp, agr["nasdaq"]["url"].format(ticker=emp.ticker),
                                        "nasdaq", 4, AGREGADOR, hasta, medio="Nasdaq")))
    return t


# --- Prensa general, chilena y sectorial ----------------------------------------------------------

def tareas_prensa(empresas: list[Empresa], fuentes: dict, hasta: datetime, asignador: filtros.Asignador) -> list[tuple]:
    todas = [e.ticker for e in empresas]
    medios = [(m, todas) for grupo in ("general", "chile_latam") for m in fuentes["prensa"][grupo]]
    for sector, lista in fuentes["prensa"]["sectorial"].items():
        candidatas = [e.ticker for e in empresas if sector in e.fuentes.get("sectores", [])]
        medios.extend((m, candidatas) for m in lista)

    def leer_medio(m: dict, candidatas: list[str]) -> list[Noticia]:
        if m.get("tipo") == "html":
            entradas = paginas.el_mercurio_inversiones(m["url"])
        else:
            entradas = feeds.leer(m["url"])
        noticias = []
        for e in entradas:
            for ticker in asignador.empresas_en(f"{e['titular']} {e['extracto']}", candidatas):
                noticias.append(Noticia(
                    ticker, e["titular"], e["url"], e["fecha"] or hasta, m["id"], 3, PRENSA, medio=m["nombre"],
                    extracto=e["extracto"], muro_pago=m.get("muro_pago", False),
                    solo_fecha=e.get("solo_fecha", False), clave="" if e["fecha"] else f"feed:{e['url']}"))
        return noticias

    return [(m["id"], partial(leer_medio, m, c)) for m, c in medios if c]


# --- Periodo y registro de vistos -----------------------------------------------------------------

def _en_periodo(n: Noticia, desde: datetime, hasta: datetime, vistos: dict | None) -> bool:
    if n.clave:
        # Fuentes sin fecha de publicación fiable: cuenta como nueva si no se había visto antes.
        if vistos is not None:
            return n.clave not in vistos and n.fecha >= desde - timedelta(days=10)
        # Primera ejecución, sin registro: se cae al filtro por fecha.
    if n.solo_fecha:
        dia = n.fecha.astimezone(ventana.TZ).date()
        return desde.date() <= dia <= hasta.date()
    return desde <= n.fecha < hasta


# --- Ejecución ----------------------------------------------------------------------------------

def _cronometrar(fn) -> tuple[list, float]:
    inicio = time.monotonic()
    return fn(), time.monotonic() - inicio


def _ejecutar(tareas: list[tuple], errores: list[dict], tiempos: dict[str, float], hilos: int = 32) -> list:
    """Ejecuta las tareas en paralelo. Muchos hilos porque buena parte del tiempo esperan al límite
    de conexiones por dominio (red.py) y no deben bloquear a las tareas de otros dominios."""
    resultados = []
    inicio = time.monotonic()
    with ThreadPoolExecutor(hilos) as ex:
        futuros = {ex.submit(_cronometrar, fn): nombre for nombre, fn in tareas}
        for i, fut in enumerate(as_completed(futuros), 1):
            nombre = futuros[fut]
            try:
                datos, segundos = fut.result()
                resultados.extend(datos)
                tiempos[nombre] = round(segundos, 1)
            except Exception as e:  # una fuente caída no debe tumbar el informe: se anota y se sigue
                errores.append({"tarea": nombre, "error": f"{type(e).__name__}: {e}"[:300]})
            if i % 50 == 0 or i == len(tareas):
                print(f"  … {i}/{len(tareas)} tareas ({time.monotonic() - inicio:.0f}s)", file=sys.stderr, flush=True)
    return resultados


def recolectar(desde: datetime, hasta: datetime) -> dict:
    empresas, fuentes = cargar()
    asignador = filtros.Asignador(empresas)
    errores: list[dict] = []
    tiempos: dict[str, float] = {}

    tareas = []
    for emp in empresas:
        tareas += [(f"{fuente}:{emp.ticker}", fn) for fuente, fn in tareas_empresa(emp, fuentes, desde, hasta)]
    tareas += tareas_prensa(empresas, fuentes, hasta, asignador)
    tareas.append(("afm_directivos", partial(bolsas.afm, empresas, desde, hasta)))
    brutas = _ejecutar(tareas, errores, tiempos)

    vistos = estado.cargar_vistos()
    por_ticker = {e.ticker: e for e in empresas}
    noticias = [n for n in brutas if _en_periodo(n, desde, hasta, vistos)
                and (n.tipo != AGREGADOR or por_ticker[n.ticker].en_titular.search(n.titular))]
    filtros.marcar(noticias, fuentes["ruido"])
    noticias = filtros.deduplicar(noticias)
    noticias.sort(key=lambda n: (n.ticker, n.nivel, n.fecha))

    # Datos de mercado
    con_yf = [e for e in empresas if e.fuentes.get("analistas") == "yfinance"]
    try:
        precios = mercado.precios(empresas)
    except Exception as e:
        precios = {}
        errores.append({"tarea": "precios", "error": f"{type(e).__name__}: {e}"[:300]})
    cambios = _ejecutar([(f"analistas:{e.ticker}", partial(mercado.analistas, e, desde, hasta)) for e in con_yf], errores, tiempos, 8)
    eventos = _ejecutar([(f"eventos:{e.ticker}", partial(mercado.eventos, e, hasta.date())) for e in con_yf], errores, tiempos, 8)

    return {
        "generado": datetime.now(ventana.TZ).isoformat(),
        "periodo": {"desde": desde.isoformat(), "hasta": hasta.isoformat()},
        "noticias": [n.a_dict() for n in noticias],
        "mercado": {"precios": precios, "analistas": cambios, "eventos": sorted(eventos, key=lambda x: x["fecha"])},
        "errores": sorted(errores, key=lambda x: x["tarea"]),
        "brutas": len(brutas),
        "claves_vistas": sorted({n.clave for n in brutas if n.clave}),
        "tareas_lentas": dict(sorted(tiempos.items(), key=lambda x: -x[1])[:10]),
    }


def resumen(datos: dict) -> str:
    """Resumen legible para revisar la recolección en la terminal."""
    empresas, _ = cargar()
    noticias = datos["noticias"]
    utiles = [n for n in noticias if not filtros.DESCARTE & set(n["etiquetas"])]
    desde = datetime.fromisoformat(datos["periodo"]["desde"])
    hasta = datetime.fromisoformat(datos["periodo"]["hasta"])
    lineas = [
        f"Periodo: {desde:%a %d/%m %H:%M} → {hasta:%a %d/%m %H:%M} (hora de Chile)",
        f"Entradas brutas: {datos['brutas']} | en el periodo y sin duplicados: {len(noticias)} | "
        f"útiles: {len(utiles)} | bufetes: {sum('bufete' in n['etiquetas'] for n in noticias)} | "
        f"rutina: {sum('rutina' in n['etiquetas'] for n in noticias)} | "
        f"automáticas o baja calidad: {sum('automatica' in n['etiquetas'] for n in noticias)}",
        "",
        "Útiles por posición (la propia empresa | sus competidores), por tipo:",
    ]
    for p in (e for e in empresas if e.es_posicion):
        grupo = {e.ticker for e in empresas if e.posicion == p.ticker}
        propias = [n for n in utiles if n["ticker"] == p.ticker]
        comp = [n for n in utiles if n["ticker"] in grupo - {p.ticker}]
        tipos = Counter(n["tipo"] for n in propias)
        lineas.append(f"  {p.ticker:6} {len(propias):3} | {len(comp):3}   " + ", ".join(f"{k} {v}" for k, v in sorted(tipos.items())))
    lineas += ["", "Útiles por fuente: " + ", ".join(f"{k} {v}" for k, v in Counter(n["fuente"] for n in utiles).most_common())]
    m = datos["mercado"]
    lineas.append(f"Mercado: {len(m['precios'])} precios, {len(m['analistas'])} cambios de analistas, {len(m['eventos'])} eventos próximos")
    lineas.append("Tareas más lentas: " + ", ".join(f"{k} {v}s" for k, v in list(datos["tareas_lentas"].items())[:6]))
    if datos["errores"]:
        lineas += ["", f"Fuentes con error ({len(datos['errores'])}):"] + [f"  {e['tarea']}: {e['error'][:110]}" for e in datos["errores"]]
    return "\n".join(lineas)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--horas", type=float, help="recoger las últimas N horas en lugar del periodo normal")
    args = ap.parse_args()

    ahora = datetime.now(ventana.TZ)
    if args.horas:
        desde, hasta = ahora - timedelta(hours=args.horas), ahora
    else:
        desde, hasta = ventana.calcular(ahora, estado.ultimo_hasta())

    datos = recolectar(desde, hasta)
    salida = RAIZ / "datos" / hasta.date().isoformat() / "bruto.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(resumen(datos))
    print(f"\nGuardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
