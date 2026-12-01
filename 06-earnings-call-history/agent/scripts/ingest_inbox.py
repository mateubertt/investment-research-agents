"""Procesa los documentos que el usuario deja en inbox/ (transcripts de TIKR, informes de IR, presentaciones).

Uso:
    python scripts/ingest_inbox.py                       # procesa todo inbox/
    python scripts/ingest_inbox.py --ticker ITX          # fuerza el ticker para ficheros sin ticker en el nombre
    python scripts/ingest_inbox.py --dry-run             # solo dice que haria

Como nombrar los ficheros (cualquier orden, mayusculas/minusculas indiferentes):
    ITX_2025Q3_transcript.pdf        ASML Q3 2025 call.pdf        LVMH 1S 2026 resultados.pdf
    inbox/ITX/Q3 2025.pdf            (subcarpeta con el ticker: no hace falta ticker en el nombre)
    NESN FY2025 transcript.pdf       SAN H1 2026 presentacion.pdf

Reglas de deteccion:
    ticker  -> primer token del nombre (letras/numeros/puntos, 1-6 chars) o nombre de la subcarpeta o --ticker
    periodo -> Q3 2025 / 2025Q3 / 3T25 / Q3 FY25 / H1 2026 / 1S 2026 / FY2025 ; si no esta en el nombre se busca en el texto
    tipo    -> 'transcript' si el nombre contiene transcript/call/earnings call o el texto tiene marcas de call
               (Operator, Q&A, "Analyst"); si no, 'results' (informe/nota/presentacion)

Salida:
    transcripts -> data/{T}/transcripts/{PERIODO}.md   (mismo formato que fetch_transcripts.py)
    resultados  -> data/{T}/raw/{PERIODO}_{nombre}.txt
    originales  -> inbox/_procesados/{T}/
    manifest.json actualizado (transcripts[periodo] = found, source inbox)
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import date
from pathlib import Path

from common import ROOT, log, read_json, ticker_dir, write_json
from extract_text import html_to_text, pdf_to_text

INBOX = ROOT / "inbox"
DONE = INBOX / "_procesados"
TEXT_EXT = {".pdf", ".htm", ".html", ".txt", ".md"}

PERIOD_PATTERNS = [
    (re.compile(r"\b(20\d{2})\s*[-_ ]?\s*Q([1-4])\b", re.I), lambda m: f"{m.group(1)}Q{m.group(2)}"),
    (re.compile(r"\bQ([1-4])\s*[-_ ]?\s*(?:FY)?\s*'?(20\d{2}|\d{2})\b", re.I), lambda m: f"{_y(m.group(2))}Q{m.group(1)}"),
    (re.compile(r"\b([1-4])\s*[TQ]\s*[-_ ]?\s*(?:FY)?\s*'?(20\d{2}|\d{2})\b", re.I), lambda m: f"{_y(m.group(2))}Q{m.group(1)}"),
    (re.compile(r"\b(?:H|S)([12])\s*[-_ ]?\s*(20\d{2}|\d{2})\b", re.I), lambda m: f"{_y(m.group(2))}H{m.group(1)}"),
    (re.compile(r"\b([12])\s*[SH]\s*[-_ ]?\s*(20\d{2}|\d{2})\b", re.I), lambda m: f"{_y(m.group(2))}H{m.group(1)}"),
    (re.compile(r"\bFY\s*'?(20\d{2}|\d{2})\b", re.I), lambda m: f"{_y(m.group(1))}FY"),
    (re.compile(r"\b(first|second|third|fourth)\s+quarter\s+(?:of\s+)?(?:fiscal\s+)?(?:year\s+)?(20\d{2})", re.I),
     lambda m: f"{m.group(2)}Q{['first', 'second', 'third', 'fourth'].index(m.group(1).lower()) + 1}"),
    (re.compile(r"\b(first|second)\s+half\s+(?:of\s+)?(20\d{2})", re.I), lambda m: f"{m.group(2)}H{1 if m.group(1).lower() == 'first' else 2}"),
    (re.compile(r"\b(primer|segundo|tercer|cuarto)\s+trimestre\s+(?:de\s+)?(20\d{2})", re.I),
     lambda m: f"{m.group(2)}Q{['primer', 'segundo', 'tercer', 'cuarto'].index(m.group(1).lower()) + 1}"),
    (re.compile(r"\b(primer|segundo)\s+semestre\s+(?:de\s+)?(20\d{2})", re.I), lambda m: f"{m.group(2)}H{1 if m.group(1).lower() == 'primer' else 2}"),
    (re.compile(r"\bfull[- ]year\s+(20\d{2})|\bejercicio\s+(20\d{2})", re.I), lambda m: f"{m.group(1) or m.group(2)}FY"),
]
CALL_MARKERS = re.compile(r"\b(Operator|Q&A|question-and-answer|Analyst|conference call|earnings call|prepared remarks)\b", re.I)
TRANSCRIPT_WORDS = re.compile(r"transcript|call|conference|llamada", re.I)


def _y(s: str) -> str:
    return s if len(s) == 4 else f"20{s}"


def detect_period(text: str) -> str | None:
    for rx, fn in PERIOD_PATTERNS:
        m = rx.search(text)
        if m:
            return fn(m)
    return None


def detect_ticker(path: Path, forced: str | None) -> str | None:
    if forced:
        return forced.upper()
    if path.parent != INBOX and path.parent.parent == INBOX:
        return path.parent.name.upper()
    m = re.match(r"\s*([A-Za-z][A-Za-z0-9.\-]{0,7})[\s_\-]", path.stem + " ")
    tok = m.group(1).upper() if m else None
    if tok and tok not in {"Q1", "Q2", "Q3", "Q4", "FY", "H1", "H2", "THE", "CALL", "TRANSCRIPT"} and not tok[0].isdigit():
        return tok
    return None


def to_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return pdf_to_text(path)
    if ext in (".htm", ".html"):
        return html_to_text(path.read_text(encoding="utf-8", errors="replace"))
    return path.read_text(encoding="utf-8", errors="replace")


def clean_tikr(text: str) -> str:
    """Quita cabeceras/pies repetidos de la impresion de TIKR y marcas de pagina."""
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2,4},? \d{1,2}:\d{2}(:\d{2})?( [AP]M)?.*", s):
            continue
        if re.fullmatch(r"https?://\S*tikr\.com\S*( \d+/\d+)?", s):
            continue
        if re.fullmatch(r"\d+/\d+", s):
            continue
        lines.append(ln)
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def process(path: Path, forced_ticker: str | None, dry: bool) -> bool:
    if path.suffix.lower() not in TEXT_EXT:
        log(f"  {path.name}: extension no soportada (pdf/htm/html/txt/md)")
        return False
    ticker = detect_ticker(path, forced_ticker)
    if not ticker:
        log(f"  {path.name}: no detecto el ticker. Renombra 'TICKER_Q3 2025 transcript.pdf', usa inbox/TICKER/ o --ticker")
        return False
    text = clean_tikr(to_text(path))
    period = detect_period(path.stem.replace("_", " ")) or detect_period(text[:6000])
    if not period:
        log(f"  {path.name}: no detecto el periodo. Pon 'Q3 2025', '1S 2026' o 'FY2025' en el nombre")
        return False
    is_transcript = bool(TRANSCRIPT_WORDS.search(path.stem)) or len(CALL_MARKERS.findall(text[:20000])) >= 3
    kind = "transcript" if is_transcript else "results"
    d = ticker_dir(ticker)
    if kind == "transcript":
        dest = d / "transcripts" / f"{period}.md"
        body = (f"# {ticker} — Earnings call {period}\n\n- Fuente: documento aportado por el usuario (inbox), fichero '{path.name}', "
                f"ingresado {date.today().isoformat()}\n- Periodo: {period}\n\n{text}")
    else:
        safe = re.sub(r"[^A-Za-z0-9]+", "-", path.stem)[:40].strip("-")
        dest = d / "raw" / f"{period}_{safe}.txt"
        body = f"FUENTE: documento aportado por el usuario (inbox), fichero '{path.name}', ingresado {date.today().isoformat()}. Periodo: {period}.\n\n{text}"
    log(f"  {path.name} -> {ticker} {period} [{kind}] -> {dest.relative_to(ROOT)} ({len(text):,} chars)")
    if dry:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(body, encoding="utf-8")
    manifest = read_json(d / "manifest.json", {})
    if kind == "transcript":
        tr = manifest.setdefault("transcripts", {})
        tr[period] = {"found": True, "file": dest.name, "source": "inbox", "original": path.name, "human": period}
        manifest["transcripts"] = dict(sorted(tr.items(), reverse=True))
        manifest["transcripts_found"] = sum(1 for v in manifest["transcripts"].values() if v.get("found"))
    else:
        manifest.setdefault("inbox_docs", []).append({"period": period, "file": dest.name, "original": path.name})
    write_json(d / "manifest.json", manifest)
    target_dir = DONE / ticker
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), str(target_dir / path.name))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    INBOX.mkdir(exist_ok=True)
    files = [p for p in INBOX.rglob("*") if p.is_file() and DONE not in p.parents and not p.name.startswith(".")
             and not re.match(r"(leeme|readme)", p.name, re.I)]
    if not files:
        log("inbox/ vacio")
        return 0
    ok = sum(process(p, a.ticker, a.dry_run) for p in sorted(files))
    print(f"{ok}/{len(files)} ficheros procesados")
    return 0 if ok == len(files) else 1


if __name__ == "__main__":
    sys.exit(main())
