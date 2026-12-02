"""Descarga precios diarios (2 anos) y calcula la reaccion de la accion a cada publicacion.

Uso:
    python scripts/fetch_prices.py IBM
    python scripts/fetch_prices.py IBM --events 2026-10-22 2026-07-23   # fechas de las calls (publica tras el cierre)
    python scripts/fetch_prices.py UBER --timing premarket --events ...  # publica antes de la apertura

Fuente: Yahoo Finance chart API (sin clave, 2 anos diarios); respaldo Alpha Vantage compact (100 sesiones).
Si ambas fallan, el agente debe usar roic.ai get_stock_prices.
Salida: data/{TICKER}/prices.csv y data/{TICKER}/price_reactions.json
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import date, datetime, timedelta

from common import log, read_json, session, ticker_dir, write_json

AV_URL = "https://www.alphavantage.co/query"


def fetch_yahoo(ticker: str) -> list[list]:
    """Yahoo Finance chart API (sin clave). 2 anos diarios."""
    s = session()
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    try:
        r = s.get(url, params={"range": "2y", "interval": "1d", "events": "div,splits"}, timeout=60)
        r.raise_for_status()
        res = r.json()["chart"]["result"][0]
        ts = res["timestamp"]
        q = res["indicators"]["quote"][0]
        rows = []
        for i, t in enumerate(ts):
            if q["close"][i] is None:
                continue
            d = datetime.utcfromtimestamp(t).date().isoformat()
            rows.append([d, q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]])
        return rows
    except Exception as e:  # noqa: BLE001
        log(f"  Yahoo fallo: {e}")
        return []


def fetch_av_compact(ticker: str, key: str | None) -> list[list]:
    """Alpha Vantage compact (ultimas ~100 sesiones; 'full' es premium)."""
    if not key:
        return []
    s = session()
    r = s.get(AV_URL, params={"function": "TIME_SERIES_DAILY", "symbol": ticker, "outputsize": "compact", "apikey": key}, timeout=90)
    ts = r.json().get("Time Series (Daily)")
    if not ts:
        log(f"  Alpha Vantage: {r.json()}")
        return []
    return [[d, v["1. open"], v["2. high"], v["3. low"], v["4. close"], v["5. volume"]] for d, v in sorted(ts.items())]


def load_prices(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({"date": r["date"], "close": float(r["close"]), "volume": float(r["volume"])})
    return rows


def reactions(prices: list[dict], events: list[str], timing: str = "afterclose") -> list[dict]:
    idx = {p["date"]: i for i, p in enumerate(prices)}
    dates = [p["date"] for p in prices]
    out = []
    for ev in events:
        # primer dia de mercado >= evento (la call suele ser tras el cierre: reaccion = siguiente sesion)
        d = datetime.strptime(ev, "%Y-%m-%d").date()
        after = next((x for x in dates if x >= ev), None)
        if after is None:
            continue
        i = idx[after]
        if timing == "premarket":
            # publicacion antes de la apertura: la reaccion es la propia sesion del dia 'ev' vs el cierre anterior
            base_i = i - 1
            if base_i < 0:
                continue
            react_i = i
        else:
            # publicacion tras el cierre: la reaccion es la sesion siguiente al dia 'ev'
            base_i = i if dates[i] == ev else i - 1
            react_i = base_i + 1
        if base_i < 1 or react_i >= len(prices):
            continue
        base = prices[base_i]["close"]
        nxt = prices[react_i]["close"]
        r = {"event": ev, "timing": timing, "close_before": base, "close_after": nxt,
             "reaction_1d_pct": round((nxt / base - 1) * 100, 2)}
        if base_i + 5 < len(prices):
            r["reaction_5d_pct"] = round((prices[base_i + 5]["close"] / base - 1) * 100, 2)
        if base_i + 21 < len(prices):
            r["reaction_1m_pct"] = round((prices[base_i + 21]["close"] / base - 1) * 100, 2)
        if base_i - 21 >= 0:
            r["pre_1m_pct"] = round((base / prices[base_i - 21]["close"] - 1) * 100, 2)
        out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--events", nargs="*", default=[], help="fechas YYYY-MM-DD de publicaciones/calls")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--timing", choices=["afterclose", "premarket"], default="afterclose",
                    help="afterclose: call tras el cierre (reaccion = sesion siguiente); premarket: call antes de abrir (reaccion = misma sesion)")
    a = ap.parse_args()
    t = a.ticker.upper()
    key = os.environ.get("ALPHAVANTAGE_API_KEY")
    dest = ticker_dir(t) / "prices.csv"
    if dest.exists() and not a.refresh:
        log(f"  precios ya descargados ({dest})")
    else:
        rows = fetch_yahoo(t) or fetch_av_compact(t, key)
        if not rows:
            log("Sin precios: Yahoo no respondio y no hay ALPHAVANTAGE_API_KEY. Usa roic.ai get_stock_prices.")
            return 2
        with open(dest, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "volume"])
            w.writerows(rows)
        log(f"  precios guardados en {dest} ({len(rows)} sesiones)")
    prices = load_prices(dest)
    summary = {
        "ticker": t, "first": prices[0]["date"], "last": prices[-1]["date"], "last_close": prices[-1]["close"],
        "ytd_pct": None, "1y_pct": None, "source": "Yahoo Finance chart API (diario, 2 anos) o Alpha Vantage compact",
    }
    y0 = [p for p in prices if p["date"] >= f"{date.today().year}-01-01"]
    if y0:
        summary["ytd_pct"] = round((prices[-1]["close"] / y0[0]["close"] - 1) * 100, 2)
    if len(prices) > 252:
        summary["1y_pct"] = round((prices[-1]["close"] / prices[-253]["close"] - 1) * 100, 2)
    if a.events:
        summary["reactions"] = reactions(prices, a.events, a.timing)
        summary["timing"] = a.timing
    write_json(ticker_dir(t) / "price_reactions.json", summary)
    manifest = read_json(ticker_dir(t) / "manifest.json", {})
    manifest["prices"] = {"found": True, "last": summary["last"], "last_close": summary["last_close"]}
    write_json(ticker_dir(t) / "manifest.json", manifest)
    print(ticker_dir(t) / "price_reactions.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
