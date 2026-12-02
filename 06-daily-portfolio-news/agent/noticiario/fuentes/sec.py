"""SEC EDGAR: hechos relevantes (8-K, 6-K, informes) y compras/ventas de directivos (Form 4)."""
import re
import xml.etree.ElementTree as ET
from datetime import datetime

import feedparser

from ..config import Empresa
from ..modelo import DIRECTIVOS, REGULADOR, Noticia
from ..red import UA_SEC, pedir

ATOM = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}"
        "&type=&dateb=&owner=include&count=100&output=atom")

FORMULARIOS = {
    "8-K": "Hecho relevante", "8-K/A": "Hecho relevante (corrección)",
    "6-K": "Comunicación de emisor extranjero", "6-K/A": "Comunicación de emisor extranjero (corrección)",
    "10-Q": "Informe trimestral", "10-K": "Informe anual", "20-F": "Informe anual", "40-F": "Informe anual",
    "SC 13D": "Participación significativa (activista)", "SC 13D/A": "Cambio en participación activista",
    "SCHEDULE 13D": "Participación significativa (activista)", "SCHEDULE 13D/A": "Cambio en participación activista",
    "425": "Comunicación sobre fusión", "S-4": "Registro de acciones por fusión",
    "SC TO-T": "Oferta pública de adquisición", "SC 14D9": "Respuesta del consejo a una OPA",
    "DEFM14A": "Convocatoria de junta por fusión", "NT 10-K": "Retraso del informe anual",
    "NT 10-Q": "Retraso del informe trimestral", "15-12B": "Baja del registro de la SEC",
}

ITEMS_8K = {
    "1.01": "Acuerdo material", "1.02": "Fin de acuerdo material", "1.03": "Quiebra o concurso",
    "1.05": "Incidente de ciberseguridad", "2.01": "Compra o venta de activos", "2.02": "Resultados",
    "2.03": "Nueva obligación financiera", "2.04": "Vencimiento anticipado de deuda",
    "2.05": "Reestructuración o despidos", "2.06": "Deterioro de activos",
    "3.01": "Aviso de exclusión de cotización", "3.02": "Emisión de acciones no registrada",
    "3.03": "Cambio en derechos de los accionistas", "4.01": "Cambio de auditor",
    "4.02": "Los estados financieros previos dejan de ser fiables", "5.01": "Cambio de control",
    "5.02": "Cambios en consejo o directivos", "5.03": "Cambio de estatutos",
    "5.07": "Votación en junta de accionistas", "7.01": "Comunicación Reg FD", "8.01": "Otros hechos relevantes",
}


def recoger(emp: Empresa, desde: datetime, hasta: datetime) -> list[Noticia]:
    cik = emp.fuentes["sec"]["cik"]
    feed = feedparser.parse(pedir(ATOM.format(cik=cik), ua=UA_SEC).content)
    noticias = []
    for e in feed.entries:
        fecha = datetime.fromisoformat(e.updated)
        if not desde <= fecha < hasta:
            continue
        form = e.tags[0].term if e.get("tags") else ""
        if form == "4":
            noticias.extend(_form4(emp, e.link, fecha))
        elif form in FORMULARIOS:
            items = re.findall(r"Item (\d\.\d\d)", e.get("summary", ""))
            detalle = "; ".join(ITEMS_8K.get(i, f"Item {i}") for i in items if i != "9.01")
            noticias.append(Noticia(emp.ticker, f"{form}: {detalle or FORMULARIOS[form]}", e.link, fecha,
                                    "sec_edgar", 1, REGULADOR, medio="SEC", etiquetas=[form, *items]))
    return noticias


def _numero(nodo: ET.Element, ruta: str) -> float:
    try:
        return float(nodo.findtext(ruta) or 0)
    except ValueError:
        return 0.0


def _form4(emp: Empresa, enlace_indice: str, fecha: datetime) -> list[Noticia]:
    """Solo interesan compras (P) y ventas (S) en mercado. Concesiones, ejercicios de opciones y
    retenciones fiscales son rutina y se descartan."""
    carpeta = enlace_indice.rsplit("/", 1)[0]
    indice = pedir(carpeta + "/index.json", ua=UA_SEC).json()
    xmls = [i["name"] for i in indice["directory"]["item"] if i["name"].lower().endswith(".xml")]
    if not xmls:
        return []
    raiz = ET.fromstring(pedir(f"{carpeta}/{xmls[0]}", ua=UA_SEC).content)

    acciones = {"P": 0.0, "S": 0.0}
    importe = {"P": 0.0, "S": 0.0}
    for t in raiz.iter("nonDerivativeTransaction"):
        codigo = t.findtext("transactionCoding/transactionCode")
        if codigo in acciones:
            n = _numero(t, "transactionAmounts/transactionShares/value")
            acciones[codigo] += n
            importe[codigo] += n * _numero(t, "transactionAmounts/transactionPricePerShare/value")
    if not acciones["P"] and not acciones["S"]:
        return []

    nombre = (raiz.findtext(".//rptOwnerName") or "").strip()
    rel = raiz.find(".//reportingOwnerRelationship")
    cargo = ""
    if rel is not None:
        cargo = (rel.findtext("officerTitle") or "").strip()
        if not cargo and rel.findtext("isDirector") in ("1", "true"):
            cargo = "Consejero"
        elif not cargo and rel.findtext("isTenPercentOwner") in ("1", "true"):
            cargo = "Accionista de más del 10%"
    plan = raiz.findtext(".//aff10b5One") in ("1", "true")

    def es(v: float) -> str:  # 18.000 en lugar de 18,000
        return f"{v:,.0f}".replace(",", ".")

    partes = []
    if acciones["P"]:
        partes.append(f"compra {es(acciones['P'])} acciones (~{es(importe['P'])} USD)")
    if acciones["S"]:
        partes.append(f"vende {es(acciones['S'])} acciones (~{es(importe['S'])} USD)")
    titular = f"{nombre}{f' ({cargo})' if cargo else ''} {' y '.join(partes)}"
    if plan:
        titular += ", bajo plan 10b5-1 programado de antemano"
    sentido = "compra y venta" if acciones["P"] and acciones["S"] else "compra" if acciones["P"] else "venta"
    datos = {"sentido": sentido, "persona": nombre, "cargo": cargo, "plan_10b5_1": plan, "moneda": "USD",
             "acciones_compra": acciones["P"], "importe_compra": round(importe["P"]),
             "acciones_venta": acciones["S"], "importe_venta": round(importe["S"])}
    etiquetas = ["Form 4", sentido] + (["plan 10b5-1"] if plan else [])
    return [Noticia(emp.ticker, titular, enlace_indice, fecha, "sec_edgar", 1, DIRECTIVOS,
                    medio="SEC", etiquetas=etiquetas, datos=datos)]
