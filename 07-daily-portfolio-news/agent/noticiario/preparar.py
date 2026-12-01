"""Convierte datos/AAAA-MM-DD/bruto.json en entrada.md: el listado compacto que lee Claude.

Cada noticia útil lleva un número [id]. Claude solo cita esos números; titulares, enlaces, medios
y muros de pago se toman luego de bruto.json, así que no pueden inventarse.

Uso: python -m noticiario.preparar [AAAA-MM-DD]
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime

from . import ventana
from .config import RAIZ, cargar
from .filtros import DESCARTE

NOMBRE_TIPO = {"regulador": "regulador", "compania": "compañía", "prensa": "prensa",
               "agregador": "agregador", "directivos": "directivos"}
MAX_POR_EMPRESA = 60  # tope de titulares por empresa para no desbordar la entrada en días de resultados


def _hora(iso: str) -> str:
    return datetime.fromisoformat(iso).astimezone(ventana.TZ).strftime("%d/%m %H:%M")


def _linea(i: int, n: dict) -> str:
    pago = {True: " [PAGO]", "parcial": " [PAGO PARCIAL]"}.get(n["muro_pago"], "")
    # [L]: enlace directo y abierto que Claude puede leer con WebFetch. Los de Google News son
    # redirecciones por JavaScript y no se pueden leer automáticamente.
    legible = " [L]" if n["muro_pago"] is not True and "news.google.com" not in n["url"] else ""
    tambien = [e.split(":", 1)[1] for e in n["etiquetas"] if e.startswith("tambien:")]
    marcas = [e for e in n["etiquetas"] if not e.startswith("tambien:")]
    extra = f" ({', '.join(marcas)})" if marcas else ""
    if tambien:
        extra += f" [también en {len(tambien)}: {', '.join(tambien[:4])}]"
    texto = f"[{i}] N{n['nivel']} {NOMBRE_TIPO[n['tipo']]} | {_hora(n['fecha'])} | {n['medio'] or n['fuente']}{pago}{legible} | {n['titular']}{extra}"
    if n["extracto"]:
        texto += f"\n     › {n['extracto'][:220]}"
    return texto


def preparar(fecha: str) -> str:
    carpeta = RAIZ / "datos" / fecha
    datos = json.loads((carpeta / "bruto.json").read_text(encoding="utf-8"))
    empresas, fuentes = cargar()
    m = datos["mercado"]

    utiles = defaultdict(list)
    bufetes = Counter()
    for i, n in enumerate(datos["noticias"]):
        if "bufete" in n["etiquetas"]:
            bufetes[n["ticker"]] += 1
        elif not DESCARTE & set(n["etiquetas"]):
            utiles[n["ticker"]].append((i, n))
    analistas = defaultdict(list)
    for a in m["analistas"]:
        analistas[a["ticker"]].append(a)
    eventos = defaultdict(list)
    for e in m["eventos"]:
        eventos[e["ticker"]].append(e)

    p = datos["periodo"]
    out = [f"# Noticias del {_hora(p['desde'])} al {_hora(p['hasta'])} (hora de Chile)", "",
           "Formato: [id] N<nivel> <tipo> | <fecha> | <medio> [PAGO] | <titular original> (etiquetas) [también en N medios]",
           "Niveles: N1 regulador, N2 compañía, N3 prensa, N4 agregador. [PAGO]: solo hay titular y entradilla.",
           "[L]: el enlace se puede leer con WebFetch.", ""]

    for emp in empresas:
        if emp.es_posicion:
            out += ["", "=" * 100, f"## POSICIÓN: {emp.nombre} ({emp.ticker})"]
            huecos = emp.fuentes.get("huecos")
            if huecos:
                out.append(f"Huecos de cobertura conocidos: {'; '.join(huecos)}")
        else:
            out += ["", f"### Competidor de {emp.posicion}: {emp.nombre} ({emp.ticker})"]
        pr = m["precios"].get(emp.ticker)
        if pr:
            out.append(f"Precio: {pr['cierre']} {pr['moneda']} ({pr['variacion_pct']:+.2f}%) en la sesión del {pr['sesion']}")
        for a in analistas[emp.ticker]:
            objetivo = f", precio objetivo {a['precio_objetivo_previo'] or '?'} → {a['precio_objetivo']}" if a["precio_objetivo"] else ""
            out.append(f"Analista: {a['firma']} ({a['accion']}) {a['de'] or '-'} → {a['a'] or '-'}{objetivo}")
        for e in eventos[emp.ticker]:
            out.append(f"Próximo evento: {e['evento']} el {e['fecha']}")
        if bufetes[emp.ticker]:
            out.append(f"Avisos de bufetes sobre posible demanda colectiva: {bufetes[emp.ticker]} (no se listan)")
        lista = sorted(utiles[emp.ticker], key=lambda x: (x[1]["nivel"], x[1]["fecha"]))
        if not lista:
            out.append("(sin noticias en el periodo)")
        for i, n in lista[:MAX_POR_EMPRESA]:
            out.append(_linea(i, n))
        if len(lista) > MAX_POR_EMPRESA:
            out.append(f"(… {len(lista) - MAX_POR_EMPRESA} titulares más de agregadores omitidos)")

    if datos["errores"]:
        out += ["", "=" * 100, "## Fuentes que fallaron hoy (avísalo si afecta a una posición)"]
        out += [f"- {e['tarea']}: {e['error'][:120]}" for e in datos["errores"]]

    texto = "\n".join(out) + "\n"
    (carpeta / "entrada.md").write_text(texto, encoding="utf-8")
    enlaces = {i: n["url"] for i, n in enumerate(datos["noticias"])
               if n["muro_pago"] is not True and "news.google.com" not in n["url"]}
    (carpeta / "enlaces.json").write_text(json.dumps(enlaces, indent=0), encoding="utf-8")
    return texto


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    fecha = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ventana.TZ).date().isoformat()
    texto = preparar(fecha)
    print(f"datos/{fecha}/entrada.md: {len(texto):,} caracteres, {texto.count(chr(10)):,} líneas")


if __name__ == "__main__":
    main()
