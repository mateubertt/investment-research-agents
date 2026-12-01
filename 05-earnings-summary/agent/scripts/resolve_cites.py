"""Resuelve marcadores de fuente en work/cover_analyst.json a ids S<n> del report.json fusionado y los vuelca en meta.json.

Uso (despues de merge_work.py y antes de volver a fusionar con --meta):
    python scripts/resolve_cites.py PYPL --period 3T26 --prev 2T26 --oldest 4T24

Marcadores admitidos en cover_analyst.json:
    [PR] nota de prensa del periodo      [PRPREV] nota de prensa del periodo anterior   [10Q] informe del periodo
    [TR] transcript del periodo          [TRPREV] transcript del periodo anterior       [PX] precios / reacciones
    [HLAST] transcript del periodo (historiador)  [HOLD] transcript mas antiguo del historiador  [XBRL] series
Si un marcador no se resuelve, se sustituye por [TR] (o S1) y se avisa.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

from common import log, read_json, ticker_dir, write_json

QMAP = {"1": ("first quarter", "q1"), "2": ("second quarter", "q2"), "3": ("third quarter", "q3"), "4": ("fourth quarter", "q4")}


def variants(label: str) -> list[str]:
    """'3T26' -> ['3t26', '3t 2026', 'q3 2026', 'third quarter 2026', '3q26', 'q3 fy2026']"""
    m = re.fullmatch(r"(\d)T(\d{2})", label.upper())
    if not m:
        return [label.lower()]
    q, yy = m.group(1), m.group(2)
    long_name, short = QMAP[q]
    return [f"{q}t{yy}", f"{q}t 20{yy}", f"{short} 20{yy}", f"{long_name} 20{yy}", f"{q}q{yy}", f"{short} fy20{yy}", f"{short}'{yy}", f"{q}q'{yy}", f"{q}q 20{yy}"]


def has_any(t: str, opts: list[str]) -> bool:
    return any(o in t for o in opts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--period", required=True, help="ej. 3T26")
    ap.add_argument("--prev", required=True, help="ej. 2T26")
    ap.add_argument("--oldest", required=True, help="call mas antigua del historiador, ej. 4T24")
    a = ap.parse_args()
    t = a.ticker.upper()
    d = ticker_dir(t)
    rep = read_json(d / "report.json")
    srcs = [{**s, "_t": (s.get("title") or "").lower(), "_ty": (s.get("type") or "").lower()} for s in rep["sources"]]

    def find(pred, label):
        for s in srcs:
            if pred(s["_t"], s["_ty"]):
                return s["id"]
        log(f"  marcador sin resolver: {label}")
        return None

    P, V, O = variants(a.period), variants(a.prev), variants(a.oldest)
    is_pr = lambda t, ty: ("99.1" in t or "press" in ty or "nota de prensa" in t or "nota de prensa" in ty or "results" in t or "resultados" in t) and "10-q" not in t
    is_call = lambda t, ty: ("call" in t or "transcript" in t)
    tokens = {
        "PR": find(lambda t, ty: has_any(t, P) and is_pr(t, ty) and not is_call(t, ty), "PR"),
        "PRPREV": find(lambda t, ty: has_any(t, V) and is_pr(t, ty) and not is_call(t, ty), "PRPREV"),
        "10Q": find(lambda t, ty: ("10-q" in t or "10q" in t) and (has_any(t, P) or "trimestre cerrado" in t), "10Q"),
        "TR": find(lambda t, ty: has_any(t, P) and is_call(t, ty), "TR"),
        "TRPREV": find(lambda t, ty: has_any(t, V) and is_call(t, ty), "TRPREV"),
        "PX": find(lambda t, ty: "price reactions" in t or "reacciones" in t or "precios" in t or "yahoo" in t, "PX"),
        "HOLD": find(lambda t, ty: has_any(t, O) and is_call(t, ty), "HOLD"),
        "XBRL": find(lambda t, ty: "xbrl" in t or "companyfacts" in t, "XBRL"),
    }
    tokens["HLAST"] = tokens["TR"]
    fallback = tokens.get("TR") or "S1"
    for k, v in list(tokens.items()):
        if v is None:
            tokens[k] = fallback
    log(f"  tokens: {tokens}")
    c_path = d / "work" / "cover_analyst.json"
    txt = c_path.read_text(encoding="utf-8")
    for k, v in tokens.items():
        txt = txt.replace("[" + k + "]", "[" + v + "]")
    c = json.loads(txt)
    m = read_json(d / "work" / "meta.json")
    m["cover"], m["analyst_view"] = c["cover"], c["analyst_view"]
    if c.get("notes"):
        m["meta"].setdefault("doc_status", {})["notes"] = c["notes"]
    write_json(d / "work" / "meta.json", m)
    cited = sorted(set(re.findall(r"\[(S\d+)", txt)), key=lambda x: int(x[1:]))
    log(f"  meta actualizada; citas: {cited}")
    print(d / "work" / "meta.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
