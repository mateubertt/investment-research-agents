"""Registra un resumen terminado en data/{TICKER}/history.md y actualiza watchlist.yaml.

Uso:
    python scripts/update_history.py IBM --period "3T 2026" --pdf outputs/IBM/IBM-3T-2026-2026-10-24.pdf \
        --stance "Refuerza la tesis" --headline "Crecimiento acelerado..." [--watch "item1" "item2" ...]
"""
from __future__ import annotations

import argparse
import sys
from datetime import date

import yaml

from common import ROOT, log, read_json, ticker_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--period", required=True)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--stance", default="")
    ap.add_argument("--headline", default="")
    ap.add_argument("--watch", nargs="*", default=None, help="puntos de 'que vigilar' (si no, se leen de report.json)")
    a = ap.parse_args()
    t = a.ticker.upper()
    d = ticker_dir(t)
    rep = read_json(d / "report.json", {})
    watch = a.watch
    if watch is None:
        wn = rep.get("results", {}).get("watch_next", [])
        watch = [w.get("item") if isinstance(w, dict) else str(w) for w in wn] if isinstance(wn, list) else []
    ds = rep.get("meta", {}).get("doc_status", {})

    hist = d / "history.md"
    if not hist.exists():
        hist.write_text(f"# Historial de resúmenes · {t}\n\nCada entrada es un resumen generado. El siguiente resumen debe cerrar el bucle con 'Qué vigilar'.\n", encoding="utf-8")
    entry = [f"\n## {a.period} — generado {date.today().isoformat()}", "",
             f"- PDF: `{a.pdf}`", f"- Postura: **{a.stance}**" if a.stance else "", f"- Titular: {a.headline}" if a.headline else "",
             f"- Documentos: resultados={ds.get('results_latest', 'n.d.')}, transcript={ds.get('transcript_latest', 'n.d.')}, "
             f"calls históricas={ds.get('calls_history_found', 'n.d.')}/{ds.get('calls_history_target', 8)}", ""]
    if watch:
        entry.append("- Qué vigilar (a verificar en el próximo resumen):")
        entry += [f"    - [ ] {w}" for w in watch]
    with open(hist, "a", encoding="utf-8") as f:
        f.write("\n".join(x for x in entry if x is not None) + "\n")
    log(f"  history: {hist}")

    wl_path = ROOT / "watchlist.yaml"
    wl = yaml.safe_load(wl_path.read_text(encoding="utf-8")) if wl_path.exists() else {"companies": []}
    wl.setdefault("companies", [])
    row = next((c for c in wl["companies"] if str(c.get("ticker", "")).upper() == t), None)
    if row is None:
        comp = read_json(d / "company.json", {})
        row = {"ticker": t, "name": comp.get("name"), "exchange": comp.get("exchange"), "type": "watchlist",
               "thesis": "", "peers": [], "watch": ""}
        wl["companies"].append(row)
    row["last_reviewed"] = date.today().isoformat()
    row["last_period"] = a.period
    row["last_stance"] = a.stance or row.get("last_stance")
    wl_path.write_text(yaml.safe_dump(wl, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
    log(f"  watchlist actualizada: {t} {a.period}")
    print(hist)
    return 0


if __name__ == "__main__":
    sys.exit(main())
