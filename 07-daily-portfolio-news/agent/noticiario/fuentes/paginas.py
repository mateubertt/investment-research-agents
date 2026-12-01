"""Webs sin RSS que se leen desde el HTML (frágiles: si cambian el diseño, dejan de funcionar)."""
import re
from datetime import datetime, time
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from ..config import Empresa
from ..modelo import COMPANIA, Noticia
from ..red import pedir

AMSTERDAM = ZoneInfo("Europe/Amsterdam")
SANTIAGO = ZoneInfo("America/Santiago")


def _sopa(url: str) -> BeautifulSoup:
    return BeautifulSoup(pedir(url).text, "lxml")


def _texto(nodo) -> str:
    return re.sub(r"\s+", " ", nodo.get_text(" | ", strip=True).replace("\xa0", " "))


def basic_fit(emp: Empresa, desde: datetime, hasta: datetime) -> list[Noticia]:
    url = emp.fuentes["ir_html"]
    noticias = []
    for a in _sopa(url).find_all("a", href=re.compile(r"^/news/.+")):
        bloque = a.find_parent(["article", "li", "div"])
        m = re.match(r"(\d{1,2} \w{3}, \d{4}) \| (.+)", _texto(bloque)) if bloque else None
        if not m:
            continue
        dia = datetime.strptime(m[1], "%d %b, %Y").date()
        noticias.append(Noticia(emp.ticker, m[2].split(" | ")[0], urljoin(url, a["href"]),
                                datetime.combine(dia, time(7, 0), AMSTERDAM), "ir_html", 2, COMPANIA,
                                medio="Basic-Fit", solo_fecha=True, clave=f"web:{a['href']}"))
    return noticias


def golar(emp: Empresa, desde: datetime, hasta: datetime) -> list[Noticia]:
    url = emp.fuentes["ir_html"]
    noticias = []
    for a in _sopa(url).find_all("a", href=re.compile(r"pr-story")):
        bloque = a.find_parent(["tr", "li", "div"])
        m = re.match(r"(\d{1,2} \w{3} \d{4}) \| (.+)", _texto(bloque)) if bloque else None
        if not m:
            continue
        dia = datetime.strptime(m[1], "%d %b %Y").date()
        noticias.append(Noticia(emp.ticker, m[2].split(" | ")[0], urljoin(url, a["href"]),
                                datetime.combine(dia, time(12, 0), ZoneInfo("UTC")), "ir_html", 2, COMPANIA,
                                medio="Golar LNG", solo_fecha=True, clave=f"web:{a['href'][-80:]}"))
    return noticias


RECOLECTORES_HTML = {"BFIT": basic_fit, "GLNG": golar}


def el_mercurio_inversiones(url: str) -> list[dict]:
    """Portada de El Mercurio Inversiones: los enlaces llevan la fecha en la ruta (/AAAA/MM/DD/)."""
    entradas, vistos = [], set()
    for a in _sopa(url).find_all("a", href=re.compile(r"/Inversiones/Noticias/.+/\d{4}/\d{2}/\d{2}/")):
        titular = a.get_text(" ", strip=True)
        enlace = urljoin(url, a["href"])
        if not titular or enlace in vistos:
            continue
        vistos.add(enlace)
        a_, m_, d_ = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", enlace).groups()
        entradas.append({"titular": titular, "url": enlace, "extracto": "", "medio": "El Mercurio Inversiones",
                         "fecha": datetime(int(a_), int(m_), int(d_), 6, 0, tzinfo=SANTIAGO), "solo_fecha": True})
    return entradas
