"""Bolsas y reguladores fuera de EE.UU.: ASX (Australia), RNS vía Investegate (Londres),
TMX Money (Toronto) y registro de directivos de la AFM (Países Bajos)."""
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from ..config import Empresa
from ..modelo import COMPANIA, DIRECTIVOS, REGULADOR, Noticia
from ..red import pedir
from .feeds import limpiar

LONDRES = ZoneInfo("Europe/London")
AMSTERDAM = ZoneInfo("Europe/Amsterdam")

_DIRECTIVOS_ASX = re.compile(r"director'?s'? interest|appendix 3[xyz]", re.I)
_DIRECTIVOS_RNS = re.compile(r"PDMR|director.{0,15}(dealing|shareholding)|managerial responsibilit|"
                             r"transactions? by (a )?(director|person)", re.I)


_ASX = "https://asx.api.markitdigital.com/asx-research/1.0"
# Líneas de instrucciones del formulario Appendix 3Y que no son datos.
_NOTAS_3Y = re.compile(r"^(Note:|Example:|and (an )?estimated valuation|of options, issue|reinvestment plan|"
                       r"For personal use only|\(including registered holder\)|to the relevant interest|"
                       r"Provide details|disclosed in this part|\+ ?See chapter|Appendix 3Y|Change of Director|"
                       r"\d\d/\d\d/\d{4} Appendix|Introduced|Rule 3)", re.I)
_NADA = re.compile(r"^(nil|n/?a|-|–|0|none)?$", re.I)


def _campo(texto: str, inicio: str, fin: str) -> str:
    """Texto entre las expresiones `inicio` y `fin`, sin las líneas de instrucciones del formulario."""
    m = re.search(inicio + r"(.*?)" + fin, texto, re.S | re.M | re.I)
    if not m:
        return ""
    lineas = (linea.strip() for linea in m.group(1).splitlines())
    return " ".join(linea for linea in lineas if linea and not _NOTAS_3Y.match(linea)).strip()


def _sin_instrucciones(valor: str, final_instruccion: str) -> str:
    """Quita el texto de ejemplo del formulario, que cada PDF corta en líneas distintas: todo lo
    que hay hasta el final de la instrucción."""
    resto = re.split(final_instruccion, valor, flags=re.I)[-1]
    resto = re.sub(r"^(\s*(and|an|estimated|valuation)\b)+", "", resto, flags=re.I)  # restos de la instrucción
    return resto.strip(" .:;")[:120]


def detalle_3y(clave_documento: str) -> dict:
    """Lee un Appendix 3Y (cambio de participación de un consejero) y lo clasifica.

    sentido: "compra" (compra en mercado o en colocación), "venta" o "otra" (concesión de opciones o
    RSU, ejercicio de opciones…). Si el PDF trae varios cambios, se lee el primero."""
    import pypdfium2 as pdfium  # solo hace falta aquí; importarlo arriba ralentiza el arranque

    pdf = pdfium.PdfDocument(pedir(f"{_ASX}/file/{clave_documento}", plazo=45).content)
    texto = "\n".join(p.get_textpage().get_text_range() for p in pdf)
    persona = _campo(texto, r"Name of director:?", r"\n")[:80]
    # Appendix 3X (alta de un consejero) y 3Z (baja) declaran tenencias, no operaciones.
    for formulario, naturaleza in (("Appendix 3X", "notificación inicial al incorporarse como consejero"),
                                   ("Appendix 3Z", "notificación final al dejar de ser consejero")):
        if formulario in texto[:300]:
            return {"persona": persona, "naturaleza": naturaleza, "sentido": "otra", "fecha_cambio": "", "clase": "",
                    "adquiridas": "", "dispuestas": "", "contraprestacion": "", "moneda": "AUD"}
    parte1 = texto.split("Part 2")[0]
    d = {"persona": persona,
         "fecha_cambio": _campo(parte1, r"^Date of change", r"No\. of securities held prior")[:40],
         "clase": _campo(parte1, r"^Class", r"Number acquired")[:80],
         "adquiridas": _campo(parte1, r"Number acquired", r"Number disposed")[:60],
         "dispuestas": _campo(parte1, r"Number disposed", r"Value/Consideration")[:60],
         "contraprestacion": _sin_instrucciones(_campo(parte1, r"Value/Consideration", r"No\. of securities held after change"),
                                                r"estimated\s+valuation"),
         "naturaleza": _sin_instrucciones(_campo(parte1, r"Nature of change", r"\Z"),
                                          r"participation\s+in\s+buy.{0,2}back")}
    adquiere, dispone = not _NADA.match(d["adquiridas"]), not _NADA.match(d["dispuestas"])
    naturaleza = d["naturaleza"].lower()
    instrumento = f"{d['clase']} {naturaleza}".lower()
    d["sentido"] = "otra"
    if re.search(r"on[- ]market|off[- ]market|purchase|placement|sale|sold|dispos", naturaleza):
        if dispone and not adquiere:
            d["sentido"] = "venta"
        elif adquiere and not dispone and not re.search(r"option|right|rsu|performance|warrant", instrumento):
            d["sentido"] = "compra"
    d["moneda"] = "AUD"
    return d


def _titular_3y(d: dict) -> str:
    verbo = {"compra": "compra", "venta": "vende", "otra": "cambio de participación"}[d["sentido"]]
    cifras = []
    if not _NADA.match(d["adquiridas"]):
        cifras.append(f"adquiere {d['adquiridas']}")
    if not _NADA.match(d["dispuestas"]):
        cifras.append(f"dispone de {d['dispuestas']}")
    texto = f"{d['persona']} ({verbo}): {d['naturaleza'] or 'sin detalle'}"
    if cifras:
        texto += f"; {' y '.join(cifras)} {d['clase']}".rstrip()
    if d["contraprestacion"] and not _NADA.match(d["contraprestacion"]):
        texto += f"; contraprestación {d['contraprestacion']}"
    return texto


def asx(emp: Empresa, desde: datetime, hasta: datetime) -> list[Noticia]:
    """Anuncios de la ASX con enlace directo al PDF. El endpoint solo devuelve los 5 más recientes.
    Los Appendix 3Y del periodo se abren para extraer quién compra o vende, cuánto y a qué precio."""
    codigo = emp.fuentes["asx"]
    datos = pedir(f"{_ASX}/companies/{codigo}/announcements").json()
    noticias = []
    for a in datos["data"]["items"]:
        fecha = datetime.fromisoformat(a["date"].replace("Z", "+00:00"))
        directivo = bool(_DIRECTIVOS_ASX.search(a["headline"]))
        etiquetas = [a["announcementType"]] + (["precio_sensible"] if a.get("isPriceSensitive") else [])
        titular, detalle = a["headline"], {}
        if directivo and desde - timedelta(days=1) <= fecha < hasta:
            try:
                detalle = detalle_3y(a["documentKey"])
                titular = _titular_3y(detalle)
            except Exception:  # el anuncio sigue saliendo, solo sin el detalle
                etiquetas.append("detalle no disponible")
        noticias.append(Noticia(emp.ticker, titular, f"{_ASX}/file/{a['documentKey']}", fecha, "asx", 1,
                                DIRECTIVOS if directivo else REGULADOR, medio="ASX", etiquetas=etiquetas,
                                datos=detalle))
    return noticias


def rns(emp: Empresa, desde: datetime, hasta: datetime) -> list[Noticia]:
    """Anuncios regulados de Londres desde la página de la empresa en Investegate."""
    codigo = emp.fuentes["rns"]
    sopa = BeautifulSoup(pedir(f"https://www.investegate.co.uk/company/{codigo}").text, "lxml")
    noticias, vistos = [], set()
    for a in sopa.find_all("a", href=re.compile(r"/announcement/")):
        fila = a.find_parent("tr")
        if fila is None or a["href"] in vistos:
            continue
        m = re.search(r"(\d{1,2} \w{3} \d{4}).*?(\d{1,2}:\d{2} [AP]M)", fila.get_text(" ", strip=True))
        titular = a.get_text(" ", strip=True)
        if not m or not titular:
            continue
        vistos.add(a["href"])
        fecha = datetime.strptime(f"{m[1]} {m[2]}", "%d %b %Y %I:%M %p").replace(tzinfo=LONDRES)
        directivo = bool(_DIRECTIVOS_RNS.search(titular))
        noticias.append(Noticia(emp.ticker, titular, a["href"], fecha, "rns_investegate", 1,
                                DIRECTIVOS if directivo else REGULADOR, medio="RNS"))
    return noticias


_TMX_CONSULTA = ("query getNewsForSymbol($symbol: String!, $page: Int!, $limit: Int!, $locale: String!) "
                 "{ news: getNewsForSymbol(symbol: $symbol, page: $page, limit: $limit, locale: $locale) "
                 "{ headline datetime source newsid summary } }")


def tmx(emp: Empresa, desde: datetime, hasta: datetime) -> list[Noticia]:
    """Notas de prensa difundidas por agencias, desde la web de la Bolsa de Toronto."""
    simbolo = emp.fuentes["tmx"]
    r = pedir("https://app-money.tmx.com/graphql", metodo="POST",
              cabeceras={"Origin": "https://money.tmx.com", "Referer": "https://money.tmx.com/"},
              json={"operationName": "getNewsForSymbol", "query": _TMX_CONSULTA,
                    "variables": {"symbol": simbolo, "page": 1, "limit": 20, "locale": "en"}})
    return [Noticia(emp.ticker, n["headline"], f"https://money.tmx.com/en/quote/{simbolo}/news/{n['newsid']}",
                    datetime.fromisoformat(n["datetime"]), "tmx_money", 2, COMPANIA,
                    medio=n["source"].replace(" via QuoteMedia", ""), extracto=limpiar(n.get("summary")))
            for n in r.json()["data"]["news"] or []]


AFM_URL = "https://www.afm.nl/export.aspx?type=0ee836dc-5520-459d-bcf4-a4a689de6614&format=xml"
AFM_REGISTRO = "https://www.afm.nl/en/sector/registers/meldingenregisters/transacties-leidinggevenden-mar19-"


def afm(empresas: list[Empresa], desde: datetime, hasta: datetime) -> list[Noticia]:
    """Operaciones de directivos notificadas a la AFM. El registro no trae fecha de notificación,
    solo de la operación, así que se miran los últimos 7 días y el registro de vistos evita repetir."""
    por_emisor = {e.fuentes["afm"]: e for e in empresas if e.fuentes.get("afm")}
    raiz = ET.fromstring(pedir(AFM_URL, plazo=90).content.lstrip(b"\xef\xbb\xbf"))
    noticias = []
    for v in raiz.iter("vermelding"):
        id_ = v.findtext("meldingid")
        emp = por_emisor.get(v.findtext("uitgevendeinstelling") or "")
        if not id_ or emp is None:
            continue
        fecha = datetime.strptime(v.findtext("transactiedatum"), "%m/%d/%Y %I:%M:%S %p").replace(tzinfo=AMSTERDAM)
        if fecha < desde - timedelta(days=7):
            continue
        persona, cargo = v.findtext("meldingsplichtige") or "", v.findtext("functie") or ""
        vinculado = v.findtext("nauwgelieerdaan") or ""
        quien = f"{persona} ({cargo})" if cargo else persona
        if vinculado:
            quien += f", vinculado a {vinculado}"
        titular = f"{quien} notifica una operación con acciones de {emp.nombre} del {fecha:%d/%m/%Y} (sin importe en el registro)"
        noticias.append(Noticia(emp.ticker, titular, AFM_REGISTRO, fecha, "afm_directivos", 1, DIRECTIVOS,
                                medio="AFM", solo_fecha=True, clave=f"afm:{id_}"))
    return noticias
