"""Lectura genérica de feeds RSS/Atom."""
import html
import re
from datetime import UTC, datetime

import feedparser

from ..red import UA_NAVEGADOR, pedir

_ETIQUETAS_HTML = re.compile(r"<[^>]+>")


def limpiar(texto: str | None, maximo: int = 500) -> str:
    """Quita HTML y espacios sobrantes."""
    t = html.unescape(_ETIQUETAS_HTML.sub(" ", texto or ""))
    return re.sub(r"\s+", " ", t).strip()[:maximo]


def leer(url: str, ua: str = UA_NAVEGADOR) -> list[dict]:
    """Entradas del feed como dicts {titular, url, fecha, extracto, medio}. `fecha` es None si el feed no la da."""
    f = feedparser.parse(pedir(url, ua=ua).content)
    if f.bozo and not f.entries:
        raise ValueError(f"feed ilegible: {f.bozo_exception}")
    entradas = []
    for e in f.entries:
        t = e.get("published_parsed") or e.get("updated_parsed")
        medio = (e.get("source") or {}).get("title", "")
        titular = limpiar(e.get("title"), 300)
        if medio and titular.endswith(" - " + medio):  # Google News añade " - Medio" al titular
            titular = titular[: -len(medio) - 3]
        extracto = limpiar(e.get("summary"))
        if extracto.startswith(titular):  # Google News repite el titular como extracto
            extracto = ""
        entradas.append({"titular": titular, "url": e.get("link", ""),
                         "fecha": datetime(*t[:6], tzinfo=UTC) if t else None,
                         "extracto": extracto, "medio": medio})
    return entradas
