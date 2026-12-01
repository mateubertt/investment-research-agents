"""Descarga transcripts de conference calls (ultimas N) y los guarda en markdown.

Uso:
    python scripts/fetch_transcripts.py IBM --last 9          # ultimas 9 calls disponibles (8 historico + la actual)
    python scripts/fetch_transcripts.py IBM --quarters 2025Q3 2025Q2
    python scripts/fetch_transcripts.py IBM --last 9 --source fmp

Fuentes (en orden de intento):
    alphavantage  EARNINGS_CALL_TRANSCRIPT. Gratis con clave (25 req/dia, 5/min). Con orador y sentimiento.
                  Trimestre en formato FISCAL YYYYQn (ej. Apple 2026Q1 = trimestre terminado dic-2025).
    fmp           earning-call-transcript (puede requerir plan de pago).

Si una fuente no devuelve nada para un trimestre, lo registra en manifest.json como
'missing' para que el agente lo intente por roic.ai (MCP) o por la web de IR.

Salida: data/{TICKER}/transcripts/{YYYY}Q{n}.md  +  data/{TICKER}/manifest.json (clave 'transcripts')
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import date

import requests

from common import (FiscalQuarter, last_completed_quarters, log, parse_period, read_json, session, ticker_dir,
                    write_json)

AV_URL = "https://www.alphavantage.co/query"
FMP_URL = "https://financialmodelingprep.com/stable/earning-call-transcript"


def av_fetch(s, ticker: str, q: FiscalQuarter, key: str) -> dict | None:
    r = s.get(AV_URL, params={"function": "EARNINGS_CALL_TRANSCRIPT", "symbol": ticker, "quarter": q.label, "apikey": key}, timeout=90)
    r.raise_for_status()
    j = r.json()
    if "Information" in j or "Note" in j:
        raise RuntimeError(f"Alpha Vantage limite/aviso: {j.get('Information') or j.get('Note')}")
    if not j.get("transcript"):
        return None
    lines = [f"# {ticker} — Earnings call {q.human} (Alpha Vantage: {q.label})", "",
             f"- Fuente: Alpha Vantage EARNINGS_CALL_TRANSCRIPT, descargado {date.today().isoformat()}",
             f"- Trimestre fiscal: {q.label}", ""]
    for seg in j["transcript"]:
        who = seg.get("speaker", "?")
        title = seg.get("title")
        sent = seg.get("sentiment")
        head = f"**{who}**" + (f" ({title})" if title else "") + (f" [sent {sent}]" if sent else "")
        lines.append(head)
        lines.append("")
        lines.append(seg.get("content", "").strip())
        lines.append("")
    return {"markdown": "\n".join(lines), "n_segments": len(j["transcript"]), "source": "alphavantage"}


def fmp_fetch(s, ticker: str, q: FiscalQuarter, key: str) -> dict | None:
    r = s.get(FMP_URL, params={"symbol": ticker, "year": q.fy, "quarter": q.q, "apikey": key}, timeout=90)
    if r.status_code in (402, 403):
        raise RuntimeError(f"FMP: endpoint no disponible en tu plan ({r.status_code})")
    r.raise_for_status()
    j = r.json()
    if not j:
        return None
    item = j[0] if isinstance(j, list) else j
    content = item.get("content", "")
    if not content:
        return None
    md = (f"# {ticker} — Earnings call {q.human}\n\n- Fuente: Financial Modeling Prep, descargado {date.today().isoformat()}\n"
          f"- Fecha de la call: {item.get('date')}\n\n{content}")
    return {"markdown": md, "n_segments": None, "source": "fmp", "date": item.get("date")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--last", type=int, default=9, help="numero de calls a intentar, de la mas reciente hacia atras")
    ap.add_argument("--quarters", nargs="*", help="trimestres fiscales explicitos, ej. 2025Q3 'Q2 FY2025'")
    ap.add_argument("--source", choices=["auto", "alphavantage", "fmp"], default="auto")
    ap.add_argument("--max-misses", type=int, default=2, help="trimestres consecutivos sin transcript antes de parar")
    ap.add_argument("--sleep", type=float, default=13.0, help="pausa entre llamadas (AV gratis = 5/min)")
    ap.add_argument("--fye-month", type=int, help="mes de cierre fiscal si no hay company.json")
    a = ap.parse_args()

    t = a.ticker.upper()
    comp = read_json(ticker_dir(t) / "company.json", {})
    fye = a.fye_month or comp.get("fiscal_year_end_month") or 12
    av_key = os.environ.get("ALPHAVANTAGE_API_KEY") or ""
    fmp_key = os.environ.get("FMP_API_KEY") or ""

    sources = []
    if a.source in ("auto", "alphavantage") and av_key:
        sources.append("alphavantage")
    if a.source in ("auto", "fmp") and fmp_key:
        sources.append("fmp")
    if not sources:
        log("Sin claves: define ALPHAVANTAGE_API_KEY (gratis) o FMP_API_KEY en .env. "
            "Alternativa: roic.ai MCP (get_earnings_call_transcript) o web de IR.")
        return 2

    if a.quarters:
        targets = [parse_period(x, fye) for x in a.quarters]
        targets = [x for x in targets if x]
    else:
        # un trimestre extra de margen: el ultimo trimestre cerrado puede no tener call todavia
        targets = last_completed_quarters(a.last + 2, fye)

    out_dir = ticker_dir(t) / "transcripts"
    out_dir.mkdir(exist_ok=True)
    manifest = read_json(ticker_dir(t) / "manifest.json", {})
    status = manifest.get("transcripts", {})
    s = session()

    found, misses = 0, 0
    for q in targets:
        if not a.quarters and found >= a.last:
            break
        dest = out_dir / f"{q.label}.md"
        if dest.exists():
            log(f"  {q.label} ya descargado")
            status[q.label] = {**status.get(q.label, {}), "found": True, "file": dest.name}
            found += 1
            misses = 0
            continue
        res, err = None, None
        for src in sources:
            try:
                if src == "alphavantage":
                    res = av_fetch(s, t, q, av_key)
                else:
                    res = fmp_fetch(s, t, q, fmp_key)
                time.sleep(a.sleep if src == "alphavantage" else 0.5)
            except (RuntimeError, requests.RequestException) as e:
                err = str(e)
                log(f"  {q.label} {src}: {err}")
                if "limite" in err.lower() or "rate" in err.lower():
                    break
            if res:
                break
        if res:
            dest.write_text(res["markdown"], encoding="utf-8")
            status[q.label] = {"found": True, "file": dest.name, "source": res["source"], "segments": res.get("n_segments"),
                               "human": q.human, "approx_quarter_end": q.end.isoformat()}
            log(f"  {q.label} OK ({res['source']}, {len(res['markdown']):,} chars)")
            found += 1
            misses = 0
        else:
            status[q.label] = {"found": False, "human": q.human, "approx_quarter_end": q.end.isoformat(),
                               "error": err, "tried": sources}
            log(f"  {q.label} no disponible")
            misses += 1
            if not a.quarters and misses > a.max_misses and found == 0 and len(status) >= 2:
                # probablemente la call mas reciente aun no esta; seguimos un poco mas
                pass
            if misses > a.max_misses + (1 if found == 0 else 0):
                log("  demasiados trimestres seguidos sin transcript; paro.")
                break

    manifest["transcripts"] = dict(sorted(status.items(), reverse=True))
    manifest["transcripts_found"] = found
    write_json(ticker_dir(t) / "manifest.json", manifest)
    print(f"{found} transcripts en {out_dir}")
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
