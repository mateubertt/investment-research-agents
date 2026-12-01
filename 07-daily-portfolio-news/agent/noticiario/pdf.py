"""Genera informes/AAAA-MM/AAAA-MM-DD.pdf con los datos (bruto.json) y la selección de Claude (informe.json).

Formato de nota de research matinal: banda de cabecera, portada con titular y dos columnas (claves del
día y barra lateral de gráficos/tablas numerados), una página por posición y avisos al final.

Titulares, enlaces, medios, niveles y muros de pago se toman siempre de bruto.json por id; de
informe.json solo se usan la selección, los títulos en español, los resúmenes y el impacto. Si
informe.json falta o no es válido, el PDF se genera igual con los titulares de mayor nivel y un aviso:
mejor un informe con un hueco declarado que ningún informe.

Uso: python -m noticiario.pdf [AAAA-MM-DD]
"""
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Flowable, HRFlowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from . import ventana
from .config import RAIZ, Empresa, cargar
from .filtros import DESCARTE

# --- Tipografía (Source Sans 3, incluida en el repositorio: igual en Windows y en GitHub) --------

_TIPOS = RAIZ / "noticiario" / "tipografia"
for _nombre, _archivo in (("Sans", "SourceSans3-Regular"), ("Sans-Semi", "SourceSans3-Semibold"),
                          ("Sans-Negrita", "SourceSans3-Bold"), ("Sans-Cursiva", "SourceSans3-It"),
                          ("Sans-SemiCursiva", "SourceSans3-SemiboldIt")):
    pdfmetrics.registerFont(TTFont(_nombre, str(_TIPOS / f"{_archivo}.ttf")))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Negrita", italic="Sans-Cursiva",
                              boldItalic="Sans-SemiCursiva")
NORMAL, SEMI, NEGRITA, CURSIVA = "Sans", "Sans-Semi", "Sans-Negrita", "Sans-Cursiva"
_GLIFOS = set(pdfmetrics.getFont(NORMAL).face.charToGlyph)

# --- Colores ------------------------------------------------------------------------------------

NAVY = colors.HexColor("#0b2545")
AZUL = colors.HexColor("#1f5fa8")
AZUL_PALIDO = colors.HexColor("#bfd3ea")
FONDO = colors.HexColor("#f3f4f6")
LINEA = colors.HexColor("#d5d9df")
TINTA = colors.HexColor("#1a1a1a")
SECUNDARIO = colors.HexColor("#52514e")
APAGADO = colors.HexColor("#8a8a85")
EJE = colors.HexColor("#c9ccd1")
# Gráficos: par divergente de la paleta de referencia (azul sube, rojo baja).
SUBE, BAJA = colors.HexColor("#2a78d6"), colors.HexColor("#e34948")
# Etiquetas de impacto: pasos más oscuros del mismo par, para que el texto blanco sea legible.
FONDO_IMPACTO = {"positivo": "#1f5fa8", "negativo": "#b3261e", "mixto": "#8a5a00", "neutro": "#5f6368",
                 "sin novedades": "#9aa0a6"}
TEXTO_IMPACTO = {"positivo": "POSITIVO", "negativo": "NEGATIVO", "mixto": "MIXTO", "neutro": "NEUTRO",
                 "sin novedades": "SIN NOVEDADES"}
ENLACE = "#1f5fa8"

NOMBRE_BASE = {"articulo": "resumen del artículo", "extracto": "resumen de titular y entradilla",
               "titular": "solo titular"}
NOMBRE_NIVEL = {1: "N1 regulador", 2: "N2 compañía", 3: "N3 prensa", 4: "N4 agregador"}
# Relevancia de cada noticia de una posición para su accionista, de más a menos (la decide Claude).
RELEVANCIAS = ("muy relevante", "relevante", "poco relevante")
ACCION_ANALISTA = {"up": "Sube", "down": "Baja", "init": "Inicia", "main": "Mantiene", "reit": "Reitera"}
EVENTO_CORTO = {"Resultados": "Resultados", "Fecha ex-dividendo": "Ex-dividendo", "Pago de dividendo": "Pago div."}
NOMBRE_FUENTE = {"sedar_plus": "SEDAR+ (regulador de Canadá)", "sedi": "SEDI (directivos en Canadá)",
                 "euronext": "comunicados de Euronext", "globenewswire": "búsqueda de GlobeNewswire"}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]

ANCHO = A4[0] - 30 * mm  # ancho útil con márgenes de 15 mm
ALTO_UTIL = A4[1] - 24 * mm - 16 * mm


def _estilo(nombre: str, **kw) -> ParagraphStyle:
    base = {"fontName": NORMAL, "fontSize": 9, "leading": 12.2, "textColor": TINTA}
    return ParagraphStyle(nombre, **{**base, **kw})


E = {
    "etiqueta": _estilo("etiqueta", fontName=SEMI, fontSize=7.6, leading=10, textColor=AZUL),
    "titular": _estilo("titular", fontName=NEGRITA, fontSize=20, leading=24, textColor=NAVY, spaceAfter=3),
    "sub": _estilo("sub", fontSize=9, leading=12, textColor=SECUNDARIO),
    "seccion": _estilo("seccion", fontName=NEGRITA, fontSize=10.5, leading=13, textColor=NAVY),
    "lead": _estilo("lead", fontName=SEMI, fontSize=10, leading=13.4, textColor=NAVY, spaceAfter=4),
    "cuerpo": _estilo("cuerpo"),
    "item": _estilo("item", fontName=NEGRITA, fontSize=9.4, leading=12.4, spaceBefore=7, spaceAfter=1),
    "item_menor": _estilo("item_menor", fontName=SEMI, fontSize=8.4, leading=11, spaceBefore=4),
    "relevancia": _estilo("relevancia", fontName=SEMI, fontSize=7.4, leading=9.4, textColor=AZUL, spaceBefore=9),
    "meta": _estilo("meta", fontSize=7, leading=9, textColor=SECUNDARIO, spaceBefore=1.5),
    "grafico": _estilo("grafico", fontName=NEGRITA, fontSize=7.8, leading=10, textColor=NAVY, spaceBefore=2, spaceAfter=3),
    "fuente": _estilo("fuente", fontSize=6.5, leading=8.2, textColor=APAGADO, spaceBefore=2),
    "celda": _estilo("celda", fontSize=7.8, leading=9.8),
    "celda_der": _estilo("celda_der", fontSize=7.8, leading=9.8, alignment=TA_RIGHT),
    "rotulo": _estilo("rotulo", fontName=SEMI, fontSize=6.4, leading=8, textColor=APAGADO),
    "dato": _estilo("dato", fontName=SEMI, fontSize=9.6, leading=12),
    "aviso": _estilo("aviso", fontSize=8.4, leading=11, textColor=colors.HexColor("#7a4a00"),
                     backColor=colors.HexColor("#fff4e0"), borderPadding=5, spaceBefore=6, spaceAfter=6),
    "legal": _estilo("legal", fontSize=7, leading=9.2, textColor=SECUNDARIO, spaceAfter=4),
    "cab_nombre": _estilo("cab_nombre", fontName=NEGRITA, fontSize=15, leading=18, textColor=colors.white),
    "cab_sub": _estilo("cab_sub", fontSize=8.4, leading=11, textColor=AZUL_PALIDO),
    "cab_precio": _estilo("cab_precio", fontName=SEMI, fontSize=14, leading=18, textColor=colors.white, alignment=TA_RIGHT),
}


# --- Formato ------------------------------------------------------------------------------------

def _x(texto) -> str:
    """Escapa para el mini-HTML de ReportLab y quita caracteres que la tipografía no tiene."""
    return escape("".join(ch for ch in str(texto or "") if ord(ch) in _GLIFOS or ch in "\n\t"))


def _num(v: float, dec: int = 2) -> str:
    return f"{v:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _pct(v: float) -> str:
    return f"{'+' if v > 0 else ''}{_num(v)}%"


def _var(pct: float) -> str:
    color = SUBE.hexval()[2:] if pct > 0 else BAJA.hexval()[2:] if pct < 0 else "8a8a85"
    flecha = "▲ " if pct > 0 else "▼ " if pct < 0 else ""
    return f'<font color="#{color}">{flecha}</font>{_pct(pct)}'


def _fecha_larga(d: date) -> str:
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def _fecha_corta(iso: str) -> str:
    return datetime.fromisoformat(iso).astimezone(ventana.TZ).strftime("%d/%m %H:%M")


def _dia(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{DIAS[d.weekday()][:3]} {d.day:02d}/{d.month:02d}"


def _etiqueta_impacto(imp: str | None) -> str:
    imp = imp if imp in FONDO_IMPACTO else "neutro"
    return (f'<font backColor="{FONDO_IMPACTO[imp]}" color="white" name="{SEMI}" size="6.8">'
            f'&nbsp;{TEXTO_IMPACTO[imp]}&nbsp;</font>')


def _etiqueta_ticker(ticker: str) -> str:
    return f'<font backColor="#0b2545" color="white" name="{SEMI}" size="6.8">&nbsp;{_x(ticker)}&nbsp;</font>'


def _enlace(n: dict, texto: str | None = None) -> str:
    return f'<a href="{_x(n["url"])}" color="{ENLACE}">{_x(texto or n["titular"])}</a>'


def _titulo_seccion(texto: str, ancho: float = ANCHO) -> Table:
    t = Table([[Paragraph(_x(texto), E["seccion"])]], colWidths=[ancho], hAlign="LEFT")
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.9, NAVY), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 8)]))
    return t


def _tabla(filas: list[list], anchos: list[float], cabecera: bool = True) -> Table:
    t = Table(filas, colWidths=anchos, repeatRows=1 if cabecera else 0, hAlign="LEFT")
    estilo = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINEA),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
              ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if cabecera:
        estilo += [("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY), ("BACKGROUND", (0, 0), (-1, 0), FONDO)]
    t.setStyle(TableStyle(estilo))
    return t


def _celda(texto: str, der: bool = False) -> Paragraph:
    return Paragraph(texto, E["celda_der" if der else "celda"])


def _cab(texto: str, der: bool = False) -> Paragraph:
    return _celda(f'<font name="{SEMI}" color="#0b2545">{_x(texto)}</font>', der)


def _fuentes_de(ids: list[int], noticias: list[dict]) -> str:
    vistos, partes = set(), []
    for i in ids:
        n = noticias[i]
        medio = n["medio"] or n["fuente"]
        if medio not in vistos:
            vistos.add(medio)
            partes.append(_enlace(n, medio))
    return ", ".join(partes[:5])


class Numerador:
    """Numera gráficos y tablas en orden de aparición, como en las notas de research."""

    def __init__(self):
        self.n = Counter()

    def __call__(self, tipo: str, titulo: str) -> Paragraph:
        self.n[tipo] += 1
        return Paragraph(f"{tipo} {self.n[tipo]}: {_x(titulo)}", E["grafico"])


class Marcador(Flowable):
    """Entrada del índice lateral del PDF (marcadores), sin ocupar espacio."""

    def __init__(self, titulo: str, clave: str):
        super().__init__()
        self.titulo, self.clave = titulo, clave
        self.width = self.height = 0

    def draw(self):
        self.canv.bookmarkPage(self.clave)
        self.canv.addOutlineEntry(self.titulo, self.clave, level=0)


class BarrasVariacion(Flowable):
    """Barras horizontales divergentes de variación diaria: azul si sube, rojo si baja, eje en 0.

    Barras finas con el extremo de datos redondeado y la base recta; el valor va en la punta, en
    tinta secundaria (nunca del color de la serie)."""

    def __init__(self, filas: list[tuple[str, float, bool]], ancho: float, grosor: float = 7, sep: float = 5):
        super().__init__()
        self.filas, self.width, self.grosor, self.sep = filas, ancho, grosor, sep
        self.height = len(filas) * (grosor + sep) + 2

    def wrap(self, aw, ah):
        return self.width, self.height

    def draw(self):
        c = self.canv
        etiquetas, hueco_valor = 30, 31
        media = (self.width - etiquetas - 2 * hueco_valor) / 2
        x0 = etiquetas + hueco_valor + media
        vmax = max((abs(v) for _, v, _ in self.filas), default=1) or 1
        c.setStrokeColor(EJE)
        c.setLineWidth(0.6)
        c.line(x0, 0, x0, self.height)
        for i, (etq, v, destacada) in enumerate(self.filas):
            y = self.height - (i + 1) * (self.grosor + self.sep) + self.sep / 2
            c.setFillColor(TINTA)
            c.setFont(NEGRITA if destacada else NORMAL, 7.6)
            c.drawString(0, y + 1.2, etq)
            largo = abs(v) / vmax * media
            r = min(2, largo / 2, self.grosor / 2)
            c.setFillColor(SUBE if v > 0 else BAJA)
            if largo > 0.3:
                if v > 0:
                    c.roundRect(x0, y, largo, self.grosor, r, stroke=0, fill=1)
                    c.rect(x0, y, min(r, largo), self.grosor, stroke=0, fill=1)
                else:
                    c.roundRect(x0 - largo, y, largo, self.grosor, r, stroke=0, fill=1)
                    c.rect(x0 - min(r, largo), y, min(r, largo), self.grosor, stroke=0, fill=1)
            c.setFillColor(SECUNDARIO)
            c.setFont(NORMAL, 7.2)
            if v >= 0:
                c.drawString(x0 + largo + 3, y + 1.2, _pct(v))
            else:
                c.drawRightString(x0 - largo - 3, y + 1.2, _pct(v))


def _alto(flowables: list) -> float:
    return sum(f.wrap(ANCHO, ALTO_UTIL)[1] + f.getSpaceBefore() + f.getSpaceAfter() for f in flowables)


def _dos_columnas(izq: list[list], der: list[list], ancho_izq: float, ancho_der: float, disponible: float) -> list:
    """Columna principal y barra lateral gris, cada una como lista de bloques (listas de flowables).

    Dentro de una tabla no se puede usar KeepTogether (fuerza una altura enorme para provocar el
    salto de página), así que los bloques se aplanan; si no cabe en el espacio que queda en la
    página, se apilan a ancho completo y cada bloque se mantiene unido."""
    plano_izq = [f for b in izq for f in b]
    plano_der = [f for b in der for f in b]
    t = Table([[plano_izq, plano_der]], colWidths=[ancho_izq, ancho_der], hAlign="LEFT")
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (1, 0), (1, 0), FONDO),
                           ("LEFTPADDING", (0, 0), (0, 0), 0), ("RIGHTPADDING", (0, 0), (0, 0), 12),
                           ("LEFTPADDING", (1, 0), (1, 0), 8), ("RIGHTPADDING", (1, 0), (1, 0), 8),
                           ("TOPPADDING", (1, 0), (1, 0), 6), ("BOTTOMPADDING", (1, 0), (1, 0), 8)]))
    _, alto = t.wrap(ancho_izq + ancho_der, ALTO_UTIL)
    if alto <= disponible - 6:
        return [t]
    return [KeepTogether(b) for b in izq] + [Spacer(1, 8)] + [KeepTogether(b) for b in der]


# --- Validación de lo que escribe Claude --------------------------------------------------------

def validar(informe: dict, noticias: list[dict], empresas: list[Empresa]) -> tuple[dict, list[str]]:
    """Quita lo que no cuadre con los datos (ids inexistentes, tickers desconocidos…) y devuelve
    el informe limpio y la lista de avisos."""
    avisos = []
    tickers = {e.ticker for e in empresas}
    grupo = {e.ticker: e.posicion for e in empresas}

    def ids_validos(ids, permitidos: set[str], donde: str) -> list[int]:
        buenos = [i for i in ids or [] if isinstance(i, int) and 0 <= i < len(noticias)
                  and noticias[i]["ticker"] in permitidos]
        if len(buenos) != len(ids or []):
            avisos.append(f"{donde}: se descartaron ids que no existen o no corresponden ({ids}).")
        return buenos

    limpio = {"titular_del_dia": informe.get("titular_del_dia"), "resumen_ejecutivo": [], "posiciones": {}}
    for r in informe.get("resumen_ejecutivo", []):
        if r.get("ticker") not in tickers:
            avisos.append(f"Resumen ejecutivo: ticker desconocido {r.get('ticker')}.")
            continue
        r["ids"] = ids_validos(r.get("ids"), {t for t, p in grupo.items() if p == r["ticker"]}, f"Resumen {r['ticker']}")
        limpio["resumen_ejecutivo"].append(r)
    for p in informe.get("posiciones", []):
        t = p.get("ticker")
        if t not in tickers:
            avisos.append(f"Posición desconocida {t}.")
            continue
        for n in p.get("noticias", []):
            n["ids"] = ids_validos(n.get("ids"), {t}, f"{t}")
            if n.get("relevancia") not in RELEVANCIAS:
                n["relevancia"] = "relevante"
        p["noticias"] = sorted((n for n in p.get("noticias", []) if n["ids"]),
                               key=lambda n: RELEVANCIAS.index(n["relevancia"]))
        for c in p.get("competidores", []):
            c["ids"] = ids_validos(c.get("ids"), {c.get("ticker")}, f"{t} → {c.get('ticker')}")
        p["competidores"] = [c for c in p.get("competidores", []) if c.get("ticker") in tickers and grupo[c["ticker"]] == t]
        limpio["posiciones"][t] = p
    return limpio, avisos


def _seleccion_sin_ia(noticias: list[dict], empresas: list[Empresa]) -> dict:
    """Sin informe de Claude: los 5 titulares de mayor nivel de cada posición, sin resumir."""
    posiciones = {}
    for e in (e for e in empresas if e.es_posicion):
        propias = sorted((i for i, n in enumerate(noticias) if n["ticker"] == e.ticker
                          and n["tipo"] != "directivos" and not DESCARTE & set(n["etiquetas"])),
                         key=lambda i: (noticias[i]["nivel"], noticias[i]["fecha"]))[:5]
        posiciones[e.ticker] = {"ticker": e.ticker, "tono": None, "competidores": [],
                                "noticias": [{"ids": [i], "titulo": noticias[i]["titular"], "resumen": "",
                                              "impacto": "neutro", "base": "titular"} for i in propias]}
    return {"titular_del_dia": None, "resumen_ejecutivo": [], "posiciones": posiciones}


def _recuento(seleccion: list[dict]) -> str:
    """Total de noticias seleccionadas y, si las hay, cuántas son muy relevantes."""
    muy = sum(n.get("relevancia") == "muy relevante" for n in seleccion)
    nota = f' <font name="{NORMAL}" size="7.4" color="#52514e">· {muy} muy relevante{"s" if muy > 1 else ""}</font>' if muy else ""
    return f"{len(seleccion)}{nota}"


def _lectura(sel: dict) -> str:
    """Lectura del día de una posición: la de Claude o, si falta, la que se deduce de sus noticias."""
    if sel.get("impacto") in FONDO_IMPACTO:
        return sel["impacto"]
    impactos = {n.get("impacto") for n in sel.get("noticias", [])}
    if not impactos:
        return "sin novedades"
    if {"positivo", "negativo"} <= impactos or "mixto" in impactos:
        return "mixto"
    return "negativo" if "negativo" in impactos else "positivo" if "positivo" in impactos else "neutro"


# --- Portada ------------------------------------------------------------------------------------

def _portada(fecha: date, datos: dict, informe: dict, empresas: list[Empresa], sin_ia: bool, num: Numerador) -> list:
    noticias, m = datos["noticias"], datos["mercado"]
    p = datos["periodo"]
    posiciones = [e for e in empresas if e.es_posicion]
    titular = informe.get("titular_del_dia") or f"Informe diario de la cartera del {_fecha_larga(fecha)}"
    out = [Marcador("Portada y claves del día", "portada"),
           Paragraph("CARTERA · INFORME DIARIO", E["etiqueta"]),
           Paragraph(_x(titular), E["titular"]),
           Paragraph(f"{_fecha_larga(fecha).capitalize()} · noticias del {_fecha_corta(p['desde'])} al "
                     f"{_fecha_corta(p['hasta'])} (hora de Chile) · 11 posiciones y 35 competidores", E["sub"]),
           Spacer(1, 10)]

    ancho_izq, ancho_der = 112 * mm, ANCHO - 112 * mm
    izq = [[_titulo_seccion("Claves del día", ancho_izq)]]
    if sin_ia:
        izq.append([Paragraph("Hoy no hay resúmenes: la selección con IA no estuvo disponible. En cada página se "
                              "muestran los titulares de mayor nivel de la posición, sin seleccionar ni resumir.", E["aviso"])])
    for r in informe["resumen_ejecutivo"]:
        izq.append([
            Paragraph(f'{_etiqueta_ticker(r["ticker"])} {_etiqueta_impacto(r.get("impacto"))}&nbsp; {_x(r.get("titulo"))}', E["item"]),
            Paragraph(_x(r.get("texto")), E["cuerpo"]),
            Paragraph("Fuentes: " + _fuentes_de(r["ids"], noticias), E["meta"]) if r["ids"] else Spacer(1, 1),
            HRFlowable(width="100%", thickness=0.3, color=LINEA, spaceBefore=5, spaceAfter=0)])
    izq.append([Spacer(1, 4)] + _directivos_destacados(noticias, {e.ticker for e in posiciones}, ancho_izq))

    precios = m["precios"]
    w = ancho_der - 16
    der = [[num("Gráfico", "Variación de las posiciones en la última sesión"),
            BarrasVariacion(sorted(((e.ticker, precios[e.ticker]["variacion_pct"], True) for e in posiciones
                                    if e.ticker in precios), key=lambda f: -f[1]), w),
            Paragraph("Fuente: Yahoo Finance. Última sesión cerrada de cada bolsa; las fechas pueden diferir.", E["fuente"]),
            Spacer(1, 8)]]
    filas = [[_cab("Ticker"), _cab("Cierre", True), _cab("Mon."), _cab("Sesión", True)]]
    for e in posiciones:
        pr = precios.get(e.ticker)
        filas.append([_celda(f"<b>{_x(e.ticker)}</b>"), _celda(_num(pr["cierre"]) if pr else "—", True),
                      _celda(pr["moneda"] if pr else ""),
                      _celda(f'{pr["sesion"][8:10]}/{pr["sesion"][5:7]}' if pr else "—", True)])
    der.append([num("Tabla", "Cierres de la última sesión"), _tabla(filas, [w * 0.27, w * 0.3, w * 0.18, w * 0.25]),
                Paragraph("Fuente: Yahoo Finance.", E["fuente"]), Spacer(1, 8)])
    propios = [ev for ev in m["eventos"] if ev["ticker"] in {e.ticker for e in posiciones}]
    der.append([Paragraph("Próximos catalizadores (14 días)", E["grafico"])]
               + ([Paragraph(f'{_dia(ev["fecha"])} · <b>{_x(ev["ticker"])}</b> {_x(ev["evento"]).lower()}', E["celda"])
                   for ev in propios] or [Paragraph("Ninguno en las posiciones.", E["celda"])])
               + [Paragraph("Los de los competidores, en la página de cada posición.", E["fuente"])])
    out += _dos_columnas(izq, der, ancho_izq, ancho_der, ALTO_UTIL - _alto(out))
    return out


# --- Página de cada posición --------------------------------------------------------------------------

def _seccion(e: Empresa, datos: dict, informe: dict, empresas: list[Empresa], sin_ia: bool, num: Numerador) -> list:
    noticias, m = datos["noticias"], datos["mercado"]
    precios = m["precios"]
    sel = informe["posiciones"].get(e.ticker, {"noticias": [], "competidores": [], "tono": None})
    grupo = [c for c in empresas if c.posicion == e.ticker]
    tickers = {c.ticker for c in grupo}
    pr = precios.get(e.ticker)
    eventos = [ev for ev in m["eventos"] if ev["ticker"] in tickers]
    propio = next((ev for ev in eventos if ev["ticker"] == e.ticker), None)

    # Banda con nombre y precio
    sub = " · ".join(x for x in (e.ticker, e.bolsa, e.sector) if x)
    precio = (f'{_num(pr["cierre"])} {pr["moneda"]}<br/><font size="9" color="#bfd3ea">{_pct(pr["variacion_pct"])} '
              f'en la sesión del {_dia(pr["sesion"])}</font>') if pr else "sin precio"
    banda = Table([[[Paragraph(_x(e.nombre), E["cab_nombre"]), Paragraph(_x(sub), E["cab_sub"])],
                    Paragraph(precio, E["cab_precio"])]], colWidths=[ANCHO * 0.62, ANCHO * 0.38])
    banda.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                               ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))

    # Franja de datos clave
    def bloque(rotulo, valor):
        return [Paragraph(rotulo, E["rotulo"]), Paragraph(valor, E["dato"])]
    franja = Table([[bloque("LECTURA DEL DÍA", _etiqueta_impacto(_lectura(sel))),
                     bloque("CIERRE", f'{_num(pr["cierre"])} {pr["moneda"]}' if pr else "—"),
                     bloque("VARIACIÓN", _var(pr["variacion_pct"]) if pr else "—"),
                     bloque("NOTICIAS SELECCIONADAS", _recuento(sel["noticias"])),
                     bloque("PRÓXIMO CATALIZADOR", f'{_x(propio["evento"])} {_dia(propio["fecha"])}' if propio else "—")]],
                   colWidths=[ANCHO * 0.21, ANCHO * 0.19, ANCHO * 0.16, ANCHO * 0.18, ANCHO * 0.26])
    franja.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FONDO), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LINEAFTER", (0, 0), (-2, -1), 0.4, LINEA), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                                ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    out = [Marcador(f"{e.ticker} · {e.nombre}", e.ticker), banda, franja, Spacer(1, 8)]

    # Columna principal: lectura y noticias
    ancho_izq, ancho_der = 118 * mm, ANCHO - 118 * mm
    izq = []
    if sel.get("tono"):
        izq.append([Paragraph(_x(sel["tono"]), E["lead"])])
    izq.append([_titulo_seccion("Noticias de la compañía", ancho_izq)])
    if not sel["noticias"]:
        izq.append([Paragraph("Sin noticias relevantes en el periodo.", _estilo("vacio", spaceBefore=6, textColor=SECUNDARIO))])
    nivel_previo = None
    for k, item in enumerate(sel["noticias"], 1):
        n = noticias[item["ids"][0]]
        relevancia = None if sin_ia else item.get("relevancia", "relevante")
        if relevancia != nivel_previo:
            izq.append([Paragraph(relevancia.upper(), E["relevancia"])])
            nivel_previo = relevancia
        marcas = [NOMBRE_NIVEL[n["nivel"]], _fecha_corta(n["fecha"])]
        if n["muro_pago"] is True:
            marcas.append('<font color="#b3261e">muro de pago</font>')
        elif n["muro_pago"] == "parcial":
            marcas.append("posible muro de pago")
        if not sin_ia:
            marcas.append(NOMBRE_BASE.get(item.get("base"), "solo titular"))
        otros = len({noticias[i]["medio"] for i in item["ids"][1:]} - {n["medio"]})
        if otros:
            marcas.append(f"+{otros} medio{'s' if otros > 1 else ''}")
        titulo = _x(item.get("titulo") or n["titular"])
        if relevancia == "poco relevante":  # solo título y fuente
            izq.append([Paragraph(f"{k}. {titulo}", E["item_menor"]),
                        Paragraph(f'{_enlace(n)} — {_x(n["medio"] or n["fuente"])} · {" · ".join(marcas)}', E["meta"])])
            continue
        bloque_n = [Paragraph(f"{k}. {'' if sin_ia else _etiqueta_impacto(item.get('impacto')) + '&nbsp; '}{titulo}", E["item"])]
        if item.get("resumen"):
            bloque_n.append(Paragraph(_x(item["resumen"]), E["cuerpo"]))
        bloque_n.append(Paragraph(f'{_enlace(n)} — {_x(n["medio"] or n["fuente"])}<br/>{" · ".join(marcas)}', E["meta"]))
        izq.append(bloque_n)

    # Barra lateral: gráfico frente a comparables y catalizadores
    filas_graf = [(c.ticker, precios[c.ticker]["variacion_pct"], c.es_posicion) for c in grupo if c.ticker in precios]
    der = [[num("Gráfico", f"{e.ticker} frente a sus comparables: variación en la sesión"),
            BarrasVariacion(filas_graf, ancho_der - 16),
            Paragraph("Fuente: Yahoo Finance. Última sesión cerrada de cada bolsa.", E["fuente"]), Spacer(1, 8)],
           [Paragraph("Catalizadores (14 días)", E["grafico"])]
           + ([Paragraph(f'{_dia(ev["fecha"])} · <b>{_x(ev["ticker"])}</b> {_x(ev["evento"]).lower()}', E["celda"])
               for ev in eventos] or [Paragraph("Sin eventos conocidos.", E["celda"])])]
    huecos = e.fuentes.get("huecos")
    if huecos:
        der.append([Spacer(1, 8), Paragraph("Cobertura limitada", E["grafico"]),
                    Paragraph(_x("; ".join(huecos)) + ".", E["fuente"])])
    out += _dos_columnas(izq, der, ancho_izq, ancho_der, ALTO_UTIL - _alto(out))

    # Competidores: lectura cruzada
    out.append(_titulo_seccion("Competidores: lectura cruzada"))
    lineas = {c["ticker"]: c for c in sel["competidores"]}
    filas = [[_cab("Empresa"), _cab("Variación", True), _cab("Hecho material del periodo")]]
    for c in (c for c in grupo if not c.es_posicion):
        pc = precios.get(c.ticker)
        linea = lineas.get(c.ticker)
        texto = (_x(linea.get("linea")) + (f'<br/><font size="6.6" color="#52514e">Fuentes: {_fuentes_de(linea["ids"], noticias)}</font>'
                                            if linea["ids"] else "")) if linea else '<font color="#8a8a85">Sin hechos materiales.</font>'
        filas.append([_celda(f"<b>{_x(c.ticker)}</b> {_x(c.nombre)}"), _celda(_var(pc["variacion_pct"]) if pc else "—", True),
                      _celda(texto)])
    out += [Spacer(1, 3), num("Tabla", f"Hechos materiales de los competidores de {e.ticker}"),
            _tabla(filas, [ANCHO * 0.27, ANCHO * 0.12, ANCHO * 0.61])]

    cambios = [a for a in m["analistas"] if a["ticker"] in tickers]
    if cambios:
        filas = [[_cab("Empresa"), _cab("Firma"), _cab("Acción"), _cab("Recomendación"), _cab("Precio objetivo", True)]]
        for a in cambios:
            objetivo = ""
            if a["precio_objetivo"]:
                objetivo = (f'{_num(a["precio_objetivo_previo"])} → ' if a["precio_objetivo_previo"] else "") + _num(a["precio_objetivo"])
            reco = f'{_x(a["de"])} → {_x(a["a"])}' if a["de"] and a["de"] != a["a"] else _x(a["a"] or "—")
            filas.append([_celda(f"<b>{_x(a['ticker'])}</b>"), _celda(_x(a["firma"])),
                          _celda(ACCION_ANALISTA.get(a["accion"], _x(a["accion"]))), _celda(reco), _celda(objetivo, True)])
        out += [Spacer(1, 6), num("Tabla", "Cambios de recomendación y de precio objetivo"),
                _tabla(filas, [ANCHO * 0.12, ANCHO * 0.28, ANCHO * 0.14, ANCHO * 0.28, ANCHO * 0.18]),
                Paragraph("Fuente: Yahoo Finance. Solo valores que cotizan en EE.UU.; el resto, si sale en prensa.", E["fuente"])]

    directivos = [n for n in noticias if n["tipo"] == "directivos" and n["ticker"] in tickers]
    if directivos:
        filas = [[_cab("Empresa"), _cab("Tipo"), _cab("Operación"), _cab("Registro"), _cab("Fecha")]]
        for n in sorted(directivos, key=lambda n: (_clase_operacion(n) not in DESTACADAS, n["fecha"])):
            filas.append([_celda(f"<b>{_x(n['ticker'])}</b>"), _celda(_etiqueta_operacion(n)), _celda(_enlace(n)),
                          _celda(_x(n["medio"])), _celda(_fecha_corta(n["fecha"]))])
        out += [Spacer(1, 6), num("Tabla", "Operaciones de directivos"),
                _tabla(filas, [ANCHO * 0.09, ANCHO * 0.17, ANCHO * 0.5, ANCHO * 0.09, ANCHO * 0.15]),
                Paragraph("Compras y ventas en mercado. Venta relevante: más de 1 millón de USD fuera de un plan 10b5-1. "
                          "Las notificaciones de la AFM y del RNS no detallan importe ni sentido.", E["fuente"])]
    return out


# --- Operaciones de directivos ------------------------------------------------------------------------

UMBRAL_VENTA_RELEVANTE_USD = 1_000_000
DESTACADAS = {"compra", "venta relevante"}
_TIPO_OPERACION = {"compra": ("COMPRA", "#1f5fa8"), "venta relevante": ("VENTA RELEVANTE", "#b3261e"),
                   "venta": ("VENTA", "#5f6368"), "compra y venta": ("COMPRA Y VENTA", "#8a5a00"),
                   "otra": ("OTRA", "#9aa0a6"), "notificación": ("NOTIFICACIÓN", "#9aa0a6")}


def _clase_operacion(n: dict) -> str:
    """compra, venta relevante, venta, compra y venta, otra (concesiones, opciones…) o notificación
    (registros sin detalle: AFM, RNS)."""
    d = n.get("datos") or {}
    sentido = d.get("sentido")
    if not sentido:
        return "notificación"
    if (sentido == "venta" and d.get("moneda") == "USD" and not d.get("plan_10b5_1")
            and d.get("importe_venta", 0) >= UMBRAL_VENTA_RELEVANTE_USD):
        return "venta relevante"
    return sentido


def _etiqueta_operacion(n: dict) -> str:
    texto, fondo = _TIPO_OPERACION[_clase_operacion(n)]
    return f'<font backColor="{fondo}" color="white" name="{SEMI}" size="6.6">&nbsp;{texto}&nbsp;</font>'


def _directivos_destacados(noticias: list[dict], posiciones: set[str], ancho: float) -> list:
    """Bloque de portada: compras de directivos de las posiciones y sus ventas relevantes."""
    destacadas = [n for n in noticias if n["tipo"] == "directivos" and n["ticker"] in posiciones
                  and _clase_operacion(n) in DESTACADAS]
    bloque = [_titulo_seccion("Directivos de tus posiciones", ancho)]
    if not destacadas:
        bloque.append(Paragraph("Sin compras ni ventas relevantes de directivos en el periodo.",
                                _estilo("sin_dir", spaceBefore=5, textColor=SECUNDARIO)))
    for n in sorted(destacadas, key=lambda n: (_clase_operacion(n) != "compra", n["ticker"])):
        bloque.append(Paragraph(f'{_etiqueta_ticker(n["ticker"])} {_etiqueta_operacion(n)}&nbsp; {_enlace(n)}'
                                f' <font size="7" color="#52514e">({_x(n["medio"])}, {_fecha_corta(n["fecha"])})</font>',
                                _estilo("dir_portada", spaceBefore=5)))
    return bloque


# --- Páginas finales ------------------------------------------------------------------------------------

def _finales(datos: dict, avisos: list[str], fuentes: dict, empresas: list[Empresa], num: Numerador) -> list:
    noticias, m = datos["noticias"], datos["mercado"]
    por_ticker = {e.ticker: e for e in empresas}
    out = [Marcador("Calendario y método", "anexo"), _titulo_seccion("Calendario de catalizadores (14 días)"), Spacer(1, 3)]
    if m["eventos"]:
        filas = [[_cab("Fecha"), _cab("Empresa"), _cab("Relación con la cartera"), _cab("Evento")]]
        for ev in m["eventos"]:
            e = por_ticker[ev["ticker"]]
            filas.append([_celda(_dia(ev["fecha"])), _celda(f"<b>{_x(e.ticker)}</b> {_x(e.nombre)}"),
                          _celda("Posición" if e.es_posicion else f"Competidor de {_x(e.posicion)}"), _celda(_x(ev["evento"]))])
        tabla = _tabla(filas, [ANCHO * 0.14, ANCHO * 0.4, ANCHO * 0.24, ANCHO * 0.22])
        for k, ev in enumerate(m["eventos"], 1):  # las filas de las posiciones, resaltadas
            if por_ticker[ev["ticker"]].es_posicion:
                tabla.setStyle(TableStyle([("BACKGROUND", (0, k), (-1, k), colors.HexColor("#eaf1f9"))]))
        out += [num("Tabla", "Próximos resultados y dividendos"), tabla,
                Paragraph("Fuente: Yahoo Finance. Fuera de EE.UU. las fechas no están disponibles.", E["fuente"])]

    utiles = [n for n in noticias if not DESCARTE & set(n["etiquetas"])]
    etiquetas = Counter(t for n in noticias for t in n["etiquetas"] if t in DESCARTE)
    por_nivel = Counter(n["nivel"] for n in utiles)
    bloqueadas = [k for k, v in fuentes["reguladores"].items() if v.get("estado") == "bloqueado"]

    col1 = [Paragraph("<b>Cobertura de hoy.</b> Se revisaron "
                      f"{_num(datos['brutas'], 0)} entradas. En el periodo quedaron {_num(len(noticias), 0)} sin duplicados, "
                      f"de las que {_num(len(utiles), 0)} pasaron a la selección ("
                      + ", ".join(f"{NOMBRE_NIVEL[k]} {v}" for k, v in sorted(por_nivel.items())) + "). Se apartaron "
                      f"{etiquetas['automatica']} titulares automáticos o de medios de baja calidad, {etiquetas['bufete']} "
                      f"anuncios de bufetes sobre demandas colectivas y {etiquetas['rutina']} comunicados de rutina.", E["legal"])]
    if datos["errores"]:
        col1.append(Paragraph("<b>Fuentes con problemas hoy:</b> "
                              + "; ".join(f'{_x(err["tarea"])} ({_x(err["error"][:60])})' for err in datos["errores"]) + ".", E["legal"]))
    else:
        col1.append(Paragraph("<b>Fuentes con problemas hoy:</b> ninguna; todas respondieron.", E["legal"]))
    if avisos:
        col1.append(Paragraph("<b>Ajustes a la selección automática:</b> " + _x(" ".join(avisos)), E["legal"]))
    col1.append(Paragraph("<b>Fuentes bloqueadas</b> que no se pueden consultar: "
                          + _x(", ".join(NOMBRE_FUENTE.get(b, b) for b in bloqueadas)) + ".", E["legal"]))

    col2 = [Paragraph("<b>Niveles de fuente.</b> N1 regulador (documento oficial: SEC, ASX, AFM, RNS), N2 compañía (nota "
                      "de prensa propia), N3 prensa, N4 agregador (Google News, Yahoo Finance, Seeking Alpha…). Si una "
                      "noticia aparece en varios medios se cita la fuente de mejor nivel.", E["legal"]),
            Paragraph("<b>Relevancia.</b> Las noticias de cada posición se ordenan en muy relevantes (pueden mover "
                      "la tesis o la acción), relevantes (conviene saberlas) y poco relevantes (solo título y enlace). "
                      "Es una valoración automática.", E["legal"]),
            Paragraph("<b>Base del resumen.</b> Indica qué se leyó para escribirlo: el artículo, el titular con su "
                      "entradilla o solo el titular. Las noticias con muro de pago nunca se resumen más allá de lo que "
                      "dicen su titular y su entradilla.", E["legal"]),
            Paragraph("<b>Lectura e impacto.</b> Positivo, negativo, mixto o neutro es una valoración automática para el "
                      "accionista de cada posición, no una recomendación.", E["legal"]),
            Paragraph("<b>Aviso.</b> Informe de uso personal generado automáticamente a partir de fuentes públicas. Puede "
                      "contener errores u omisiones: verifica cada dato en la fuente enlazada antes de tomar decisiones. "
                      "No constituye asesoramiento ni recomendación de inversión.", E["legal"])]
    t = Table([[col1, col2]], colWidths=[ANCHO / 2, ANCHO / 2])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, 0), 0),
                           ("RIGHTPADDING", (0, 0), (0, 0), 10), ("LEFTPADDING", (1, 0), (1, 0), 10),
                           ("LINEBEFORE", (1, 0), (1, 0), 0.4, LINEA)]))
    out += [Spacer(1, 10), _titulo_seccion("Método, fuentes y avisos"), Spacer(1, 5), t]
    return out


# --- Cuerpo del correo -------------------------------------------------------------------------------

def _correo(fecha: date, datos: dict, informe: dict, empresas: list[Empresa]) -> str:
    """Resumen en HTML (con estilos en línea, como exigen los clientes de correo) que acompaña al PDF.
    El asunto va en <title> para que noticiario.correo lo reutilice."""
    from html import escape as h

    noticias, precios = datos["noticias"], datos["mercado"]["precios"]
    titular = informe.get("titular_del_dia") or "Informe diario de la cartera"
    asunto = f"Noticiario LXIA {fecha:%d/%m} · {titular}"
    celda = 'style="padding:6px 8px;border-bottom:1px solid #e5e7eb;font-size:14px"'

    claves = ""
    for r in informe["resumen_ejecutivo"]:
        imp = r.get("impacto") if r.get("impacto") in FONDO_IMPACTO else "neutro"
        claves += (f'<p style="margin:14px 0 4px"><b style="background:#0b2545;color:#fff;padding:1px 5px">{h(r["ticker"])}</b> '
                   f'<b style="background:{FONDO_IMPACTO[imp]};color:#fff;padding:1px 5px">{TEXTO_IMPACTO[imp]}</b> '
                   f'<b>{h(r.get("titulo") or "")}</b></p><p style="margin:0;font-size:14px">{h(r.get("texto") or "")}</p>')
    if not claves:
        claves = '<p style="font-size:14px">Hoy no hay resumen con IA: el PDF trae los titulares sin seleccionar.</p>'

    filas = ""
    for e in (e for e in empresas if e.es_posicion):
        pr = precios.get(e.ticker)
        var = pr["variacion_pct"] if pr else None
        color = "#2a78d6" if var and var > 0 else "#e34948" if var and var < 0 else "#52514e"
        filas += (f'<tr><td {celda}><b>{h(e.ticker)}</b> {h(e.nombre)}</td>'
                  f'<td {celda} align="right">{_num(pr["cierre"]) + " " + pr["moneda"] if pr else "—"}</td>'
                  f'<td {celda} align="right" style="color:{color}">{_pct(var) if var is not None else "—"}</td></tr>')

    posiciones = {e.ticker for e in empresas if e.es_posicion}
    destacadas = [n for n in noticias if n["tipo"] == "directivos" and n["ticker"] in posiciones
                  and _clase_operacion(n) in DESTACADAS]
    directivos = "".join(f'<li style="font-size:14px">{_TIPO_OPERACION[_clase_operacion(n)][0]} · <b>{h(n["ticker"])}</b>: '
                         f'{h(n["titular"])}</li>' for n in destacadas)

    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{h(asunto)}</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;color:#1a1a1a;max-width:680px;margin:0 auto">
<div style="background:#0b2545;color:#fff;padding:10px 14px"><b>NOTICIARIO LXIA</b> · {h(_fecha_larga(fecha))}</div>
<h2 style="color:#0b2545;margin:16px 0 4px">{h(titular)}</h2>
<p style="color:#52514e;font-size:13px;margin:0">Noticias del {_fecha_corta(datos["periodo"]["desde"])} al {_fecha_corta(datos["periodo"]["hasta"])} (hora de Chile). El informe completo va adjunto en PDF.</p>
<h3 style="color:#0b2545;border-bottom:2px solid #0b2545;padding-bottom:3px">Claves del día</h3>{claves}
<h3 style="color:#0b2545;border-bottom:2px solid #0b2545;padding-bottom:3px">La cartera en la última sesión</h3>
<table style="border-collapse:collapse;width:100%">{filas}</table>
{f'<h3 style="color:#0b2545;border-bottom:2px solid #0b2545;padding-bottom:3px">Directivos de tus posiciones</h3><ul>{directivos}</ul>' if directivos else ''}
<p style="color:#8a8a85;font-size:11px;margin-top:24px">Uso personal. Generado automáticamente a partir de fuentes públicas; no constituye recomendación de inversión.</p>
</body></html>"""


# --- Documento ------------------------------------------------------------------------------------

def generar(fecha_iso: str) -> "Path":
    carpeta = RAIZ / "datos" / fecha_iso
    datos = json.loads((carpeta / "bruto.json").read_text(encoding="utf-8"))
    empresas, fuentes = cargar()

    avisos: list[str] = []
    ruta_informe = carpeta / "informe.json"
    sin_ia = True
    if ruta_informe.exists():
        try:
            informe, avisos = validar(json.loads(ruta_informe.read_text(encoding="utf-8")), datos["noticias"], empresas)
            sin_ia = False
        except (json.JSONDecodeError, AttributeError, KeyError, TypeError) as e:
            avisos = [f"informe.json no es válido ({type(e).__name__}); se usa la selección sin IA."]
    if sin_ia:
        informe = _seleccion_sin_ia(datos["noticias"], empresas)

    fecha = date.fromisoformat(fecha_iso)
    salida = RAIZ / "informes" / fecha_iso[:7] / f"{fecha_iso}.pdf"  # una carpeta por mes
    salida.parent.mkdir(parents=True, exist_ok=True)

    def marco(canvas, doc):
        ancho, alto = A4
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, alto - 12 * mm, ancho, 12 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.white)
        canvas.setFont(NEGRITA, 9.5)
        canvas.drawString(15 * mm, alto - 7.6 * mm, "NOTICIARIO LXIA")
        canvas.setFillColor(AZUL_PALIDO)
        canvas.setFont(NORMAL, 8.5)
        canvas.drawString(15 * mm + pdfmetrics.stringWidth("NOTICIARIO LXIA", NEGRITA, 9.5) + 8, alto - 7.6 * mm,
                          "Informe diario de cartera")
        canvas.setFillColor(colors.white)
        canvas.drawRightString(ancho - 15 * mm, alto - 7.6 * mm, _fecha_larga(fecha).capitalize())
        canvas.setStrokeColor(AZUL)
        canvas.setLineWidth(1.5)
        canvas.line(0, alto - 12 * mm - 0.75, ancho, alto - 12 * mm - 0.75)
        canvas.setStrokeColor(LINEA)
        canvas.setLineWidth(0.4)
        canvas.line(15 * mm, 12 * mm, ancho - 15 * mm, 12 * mm)
        canvas.setFont(NORMAL, 6.6)
        canvas.setFillColor(APAGADO)
        canvas.drawString(15 * mm, 8 * mm, "Uso personal. No constituye recomendación de inversión. "
                                           "Fuentes, método y avisos en la última página.")
        canvas.setFont(SEMI, 7)
        canvas.drawRightString(ancho - 15 * mm, 8 * mm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(salida), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=20 * mm,
                            bottomMargin=16 * mm, title=f"Noticiario LXIA · {_fecha_larga(fecha)}",
                            author="Noticiario LXIA", subject="Informe diario de cartera")
    num = Numerador()
    historia = _portada(fecha, datos, informe, empresas, sin_ia, num)
    for e in (e for e in empresas if e.es_posicion):
        historia += [PageBreak()] + _seccion(e, datos, informe, empresas, sin_ia, num)
    historia += [PageBreak()] + _finales(datos, avisos, fuentes, empresas, num)
    doc.build(historia, onFirstPage=marco, onLaterPages=marco)
    # Cuerpo del correo que envía .github/workflows/enviar-informe.yml junto al PDF.
    (RAIZ / "estado").mkdir(exist_ok=True)
    (RAIZ / "estado" / "correo.html").write_text(_correo(fecha, datos, informe, empresas), encoding="utf-8")
    return salida


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    fecha = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ventana.TZ).date().isoformat()
    salida = generar(fecha)
    print(f"PDF generado: {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
