"""Convierte HTML o PDF a texto plano legible para el agente.

Uso:
    python scripts/extract_text.py fichero.pdf [salida.txt]
    python scripts/extract_text.py https://ir.ejemplo.com/Q3-release.pdf data/XYZ/raw/q3.txt
    python scripts/extract_text.py pagina.htm

Tambien se importa desde fetch_sec.py (html_to_text).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style", "head", "noscript"]):
        t.decompose()
    # tablas: separar celdas con ' | ' y filas con salto de linea para que sigan siendo legibles
    for tr in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        tr.replace_with(soup.new_string(" | ".join(cells) + "\n"))
    for br in soup.find_all("br"):
        br.replace_with("\n")
    text = soup.get_text("\n")
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    # XBRL inline suele dejar numeros pegados a parentesis; normalizar guiones largos
    return text.strip()


def pdf_to_text(path: Path) -> str:
    import pymupdf as fitz

    out = []
    with fitz.open(path) as doc:
        for i, page in enumerate(doc, 1):
            out.append(f"\n\n===== Pagina {i} =====\n")
            out.append(page.get_text("text"))
    return "".join(out)


def fetch_url(url: str) -> bytes:
    import requests

    r = requests.get(url, timeout=90, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) LXIA-research-bot/1.0"})
    r.raise_for_status()
    return r.content


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    src = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if src.startswith("http"):
        raw = fetch_url(src)
        is_pdf = raw[:5] == b"%PDF-" or src.lower().endswith(".pdf")
        tmp = (out.parent if out else Path.cwd()) / ("_download.pdf" if is_pdf else "_download.html")
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(raw)
        text = pdf_to_text(tmp) if is_pdf else html_to_text(raw.decode("utf-8", "replace"))
    else:
        p = Path(src)
        text = pdf_to_text(p) if p.suffix.lower() == ".pdf" else html_to_text(p.read_text(encoding="utf-8", errors="replace"))
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"{out} ({len(text):,} chars)")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
