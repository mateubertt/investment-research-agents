"""
read_pdf.py — extrae el texto de un PDF con marcadores de página, para que el
agente pueda leer informes anuales y citar la página exacta.

Uso:
    python read_pdf.py informe.pdf                 # todo el texto
    python read_pdf.py informe.pdf 40-60           # solo páginas 40-60 (1-indexado)
    python read_pdf.py informe.pdf --outline       # índice / marcadores del PDF
    python read_pdf.py informe.pdf --find "revenue" # páginas que contienen el término

Requiere PyMuPDF:  python -m pip install --user pymupdf
Cada página se separa con una línea  ===== PAGE N =====  (N = página del visor,
1-indexada) para poder citar "p.N".
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    import pymupdf  # PyMuPDF >= 1.24
except ImportError:  # nombre antiguo
    import fitz as pymupdf  # type: ignore


def _pages_arg(s: str, n: int) -> range:
    m = re.match(r"^(\d+)(?:-(\d+))?$", s)
    if not m:
        raise SystemExit(f"Rango de páginas no válido: {s}")
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    return range(max(1, a), min(n, b) + 1)


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    src = Path(args[0])
    doc = pymupdf.open(src)
    n = doc.page_count

    if "--outline" in args:
        toc = doc.get_toc()
        if not toc:
            print("(sin marcadores)")
        for lvl, title, page in toc:
            print(f"{'  ' * (lvl - 1)}- {title}  ->  p.{page}")
        return

    if "--find" in args:
        term = args[args.index("--find") + 1].lower()
        hits = []
        for i in range(n):
            if term in doc.load_page(i).get_text().lower():
                hits.append(i + 1)
        print(f"'{term}' aparece en las páginas: " + ", ".join(map(str, hits)))
        return

    rng = _pages_arg(args[1], n) if len(args) > 1 and re.match(r"^\d", args[1]) else range(1, n + 1)
    print(f"# {src.name} — {n} páginas\n")
    for p in rng:
        page = doc.load_page(p - 1)
        txt = page.get_text("text").strip()
        print(f"===== PAGE {p} =====")
        print(txt if txt else "(página sin texto extraíble — puede ser imagen/escaneada)")
        print()


if __name__ == "__main__":
    main()
