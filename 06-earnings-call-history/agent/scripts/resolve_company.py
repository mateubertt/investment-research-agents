"""Resuelve ticker o nombre -> ficha de compania (CIK, bolsa, nombre, cierre fiscal).

Uso:
    python scripts/resolve_company.py AAPL
    python scripts/resolve_company.py "Inditex"
    python scripts/resolve_company.py AAPL --json

Fuente: lista oficial de tickers de la SEC (solo compañias registradas en EDGAR,
es decir, EEUU y ADRs). Si no la encuentra, devuelve candidatos por nombre y
marca `sec: false` para que el agente use roic.ai (search_tickers) o la web.
Escribe data/{TICKER}/company.json cuando hay un unico resultado.
"""
from __future__ import annotations

import argparse
import json
import sys
from difflib import SequenceMatcher

from common import DATA, get, log, parse_fye, read_json, session, ticker_dir, write_json

TICKERS_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"


def load_sec_tickers(s):
    cache = DATA / "_cache" / "company_tickers_exchange.json"
    data = read_json(cache)
    if data is None:
        data = get(s, TICKERS_URL).json()
        write_json(cache, data)
    fields = data["fields"]
    rows = [dict(zip(fields, r)) for r in data["data"]]
    return rows


def find(rows, query: str):
    q = query.strip().upper()
    exact = [r for r in rows if (r.get("ticker") or "").upper() == q]
    if exact:
        return exact
    # por nombre
    scored = []
    for r in rows:
        name = (r.get("name") or "").upper()
        if q in name:
            scored.append((1.0, r))
        else:
            ratio = SequenceMatcher(None, q, name).ratio()
            if ratio > 0.72:
                scored.append((ratio, r))
    scored.sort(key=lambda x: -x[0])
    return [r for _, r in scored[:8]]


def profile(s, row) -> dict:
    cik = int(row["cik"])
    sub = get(s, SUBMISSIONS_URL.format(cik=cik)).json()
    fye = sub.get("fiscalYearEnd")
    return {
        "ticker": row["ticker"],
        "name": sub.get("name") or row.get("name"),
        "cik": cik,
        "exchange": row.get("exchange"),
        "sic": sub.get("sic"),
        "sic_description": sub.get("sicDescription"),
        "fiscal_year_end": fye,
        "fiscal_year_end_month": parse_fye(fye),
        "state_of_incorporation": sub.get("stateOfIncorporation"),
        "country": sub.get("addresses", {}).get("business", {}).get("stateOrCountryDescription"),
        "website": None,
        "sec": True,
        "source": "SEC EDGAR submissions API",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", help="ticker o nombre de la compañia")
    ap.add_argument("--json", action="store_true", help="imprime JSON en stdout")
    a = ap.parse_args()

    s = session(sec=True)
    rows = load_sec_tickers(s)
    hits = find(rows, a.query)
    if len(hits) == 1:
        p = profile(s, hits[0])
        write_json(ticker_dir(p["ticker"]) / "company.json", p)
        log(f"OK {p['ticker']} -> {p['name']} ({p['exchange']}), CIK {p['cik']}, FYE mes {p['fiscal_year_end_month']}")
        print(json.dumps(p, ensure_ascii=False, indent=2) if a.json else p["ticker"])
        return 0
    if not hits:
        out = {"query": a.query, "sec": False, "candidates": [],
               "hint": "No esta en SEC EDGAR: probablemente cotiza fuera de EEUU. Usa roic.ai search_tickers o la web de IR."}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 2
    out = {"query": a.query, "sec": True, "candidates": [
        {"ticker": r["ticker"], "name": r["name"], "exchange": r.get("exchange"), "cik": r["cik"]} for r in hits],
        "hint": "Varios candidatos. Repite con el ticker exacto."}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 3


if __name__ == "__main__":
    sys.exit(main())
