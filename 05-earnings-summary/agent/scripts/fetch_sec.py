"""Descarga de SEC EDGAR los documentos de resultados y los financieros XBRL.

Uso:
    python scripts/fetch_sec.py AAPL                  # ultimos 2 periodos (actual + anterior)
    python scripts/fetch_sec.py AAPL --periods 3      # mas periodos
    python scripts/fetch_sec.py AAPL --quarters 12    # trimestres de financieros XBRL (por defecto 12)

Genera en data/{TICKER}/:
    sec/filings.json            lista de 10-K/10-Q/8-K relevantes
    sec/{form}_{date}_{doc}.txt texto plano del documento principal (y EX-99.1 del 8-K = nota de prensa)
    financials.json             series trimestrales estandarizadas (ingresos, margenes, FCF, EPS, caja, deuda, buybacks...)
    manifest.json               actualiza que documentos de resultados se han encontrado

Requiere data/{TICKER}/company.json (ejecuta antes resolve_company.py).
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from datetime import date, datetime

from bs4 import BeautifulSoup

from common import get, log, read_json, session, ticker_dir, write_json
from extract_text import html_to_text
from xbrl import build_quarterly

SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
INDEX = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"

# Conceptos XBRL -> nombre estandarizado. Se prueba en orden hasta encontrar datos.
CONCEPTS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "TotalRevenuesAndOtherIncome"],
    "cost_of_revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices"],
    "gross_profit": ["GrossProfit"],
    "rd": ["ResearchAndDevelopmentExpense"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "eps_diluted": ["EarningsPerShareDiluted"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "buybacks": ["PaymentsForRepurchaseOfCommonStock"],
    "dividends": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
    "sbc": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet"],
    "interest_expense": ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"],
    "tax": ["IncomeTaxExpenseBenefit"],
    # instantaneos (balance)
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "st_investments": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "lt_debt": ["LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations"],
    "st_debt": ["LongTermDebtCurrent", "DebtCurrent", "ShortTermBorrowings", "CommercialPaper"],
    "total_assets": ["Assets"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "shares_diluted": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    "shares_outstanding": ["CommonStockSharesOutstanding", "EntityCommonStockSharesOutstanding"],
    "inventory": ["InventoryNet"],
    "receivables": ["AccountsReceivableNetCurrent"],
    "deferred_revenue": ["ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"],
    "goodwill": ["Goodwill"],
}
INSTANT = {"cash", "st_investments", "lt_debt", "st_debt", "total_assets", "equity", "shares_outstanding",
           "inventory", "receivables", "deferred_revenue", "goodwill"}


# ---------------------------------------------------------------------------
# Filings
# ---------------------------------------------------------------------------

def list_filings(s, cik: int) -> list[dict]:
    sub = get(s, SUBMISSIONS.format(cik=cik)).json()
    rec = sub["filings"]["recent"]
    rows = []
    for i in range(len(rec["form"])):
        form = rec["form"][i]
        if form not in {"10-K", "10-Q", "8-K", "20-F", "6-K", "40-F", "10-K/A", "10-Q/A"}:
            continue
        rows.append({
            "form": form,
            "filed": rec["filingDate"][i],
            "period": rec["reportDate"][i],
            "accession": rec["accessionNumber"][i].replace("-", ""),
            "primary": rec["primaryDocument"][i],
            "items": rec.get("items", [""] * len(rec["form"]))[i],
            "description": rec.get("primaryDocDescription", [""] * len(rec["form"]))[i],
        })
    return rows


def pick_results_filings(filings: list[dict], periods: int) -> list[dict]:
    """Elige, para los ultimos `periods` periodos, el 10-Q/10-K y el 8-K de resultados (item 2.02)."""
    reports = [f for f in filings if f["form"] in {"10-K", "10-Q", "20-F", "40-F"}][:periods]
    out = []
    for r in reports:
        out.append(r)
        # 8-K con Item 2.02 (Results of Operations) presentado entre el fin de periodo y la fecha del 10-Q/K + 5 dias
        pe = datetime.strptime(r["period"], "%Y-%m-%d").date()
        fd = datetime.strptime(r["filed"], "%Y-%m-%d").date()
        for f in filings:
            if f["form"] == "8-K" and "2.02" in (f["items"] or ""):
                d = datetime.strptime(f["filed"], "%Y-%m-%d").date()
                if pe < d <= fd or (d - fd).days <= 5 and d >= pe:
                    f2 = dict(f)
                    f2["for_period"] = r["period"]
                    out.append(f2)
                    break
    # 6-K (extranjeras) los ultimos 4
    out += [f for f in filings if f["form"] == "6-K"][:4]
    return out


def filing_documents(s, cik: int, acc: str) -> list[dict]:
    """Lista los documentos del filing leyendo el indice JSON del directorio."""
    url = INDEX.format(cik=cik, acc=acc) + "index.json"
    try:
        idx = get(s, url).json()
    except Exception:  # noqa: BLE001
        return []
    return [{"name": it["name"], "size": it.get("size")} for it in idx["directory"]["item"]]


def download_text(s, cik: int, acc: str, doc: str, dest) -> int:
    url = ARCHIVE.format(cik=cik, acc=acc, doc=doc)
    r = get(s, url)
    text = html_to_text(r.text) if doc.lower().endswith((".htm", ".html", ".xml")) else r.text
    dest.write_text(text, encoding="utf-8")
    return len(text)


def fetch_filings(s, ticker: str, cik: int, periods: int) -> list[dict]:
    d = ticker_dir(ticker) / "sec"
    d.mkdir(exist_ok=True)
    filings = list_filings(s, cik)
    chosen = pick_results_filings(filings, periods)
    for f in chosen:
        base = f"{f['form'].replace('/', '')}_{f['filed']}"
        saved = []
        # documento principal
        dest = d / f"{base}_main.txt"
        if not dest.exists():
            n = download_text(s, cik, f["accession"], f["primary"], dest)
            log(f"  {f['form']} {f['filed']} main -> {n:,} chars")
        saved.append(dest.name)
        # anexos EX-99 (nota de prensa) en 8-K / 6-K
        if f["form"] in {"8-K", "6-K"}:
            for doc in filing_documents(s, cik, f["accession"]):
                nm = doc["name"].lower()
                if re.search(r"ex[-_]?99|ex99|press|release|earnings", nm) and nm.endswith((".htm", ".html")):
                    dest2 = d / f"{base}_{re.sub(r'[^a-z0-9]+', '', nm)[:30]}.txt"
                    if not dest2.exists():
                        n = download_text(s, cik, f["accession"], doc["name"], dest2)
                        log(f"  {f['form']} {f['filed']} {doc['name']} -> {n:,} chars")
                    saved.append(dest2.name)
        f["saved"] = saved
        f["url"] = ARCHIVE.format(cik=cik, acc=f["accession"], doc=f["primary"])
    write_json(d / "filings.json", chosen)
    return chosen


# ---------------------------------------------------------------------------
# XBRL companyfacts -> series trimestrales
# ---------------------------------------------------------------------------

def fetch_financials(s, ticker: str, cik: int, quarters: int, fye_month: int) -> dict:
    facts = get(s, FACTS.format(cik=cik)).json()
    built = build_quarterly(facts, CONCEPTS, INSTANT, quarters)
    table = built["rows"]

    for row in table:
        rev = row.get("revenue")
        if rev:
            if row.get("gross_profit") is None and row.get("cost_of_revenue") is not None:
                row["gross_profit"] = rev - row["cost_of_revenue"]
            for m, k in (("gross_margin", "gross_profit"), ("operating_margin", "operating_income"), ("net_margin", "net_income")):
                if row.get(k) is not None:
                    row[m] = round(row[k] / rev * 100, 2)
        if row.get("ocf") is not None and row.get("capex") is not None:
            row["fcf"] = row["ocf"] - row["capex"]
            if rev:
                row["fcf_margin"] = round(row["fcf"] / rev * 100, 2)
        if row.get("lt_debt") is not None or row.get("st_debt") is not None:
            debt = (row.get("lt_debt") or 0) + (row.get("st_debt") or 0)
            row["total_debt"] = debt
            row["net_debt"] = debt - (row.get("cash") or 0) - (row.get("st_investments") or 0)
        if row.get("buybacks") is not None or row.get("dividends") is not None:
            row["shareholder_returns"] = (row.get("buybacks") or 0) + (row.get("dividends") or 0)

    # variacion interanual (mismo trimestre natural del ano anterior)
    by_frame = {r["frame"]: r for r in table}
    for r in table:
        y, q = r["frame"][2:6], r["frame"][6:]
        prev = by_frame.get(f"CY{int(y) - 1}{q}")
        for k in ("revenue", "gross_profit", "operating_income", "net_income", "eps_diluted", "fcf", "ocf"):
            if prev and prev.get(k) and r.get(k) is not None:
                r[f"{k}_yoy"] = round((r[k] / prev[k] - 1) * 100, 2)

    out = {
        "ticker": ticker,
        "cik": cik,
        "entity": facts.get("entityName"),
        "fiscal_year_end_month": fye_month,
        "note": ("Series trimestrales construidas desde SEC companyfacts. 'frame' = trimestre natural que contiene el cierre; "
                 "fy/fp = ejercicio y periodo fiscal declarados por la compania. Los campos en 'derived_fields' se han "
                 "derivado de acumulados (6M-Q1, 9M-6M, 12M-9M). Unidades: moneda del informe (normalmente USD); "
                 "EPS en moneda/accion; acciones en unidades. Margenes y YoY en %."),
        "concepts_used": built["used"],
        "annual": built["annual"],
        "quarters": table,
        "source": f"SEC XBRL companyfacts API, descargado {date.today().isoformat()}",
    }
    write_json(ticker_dir(ticker) / "financials.json", out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--periods", type=int, default=2, help="periodos de informes (10-Q/10-K + 8-K) a bajar")
    ap.add_argument("--quarters", type=int, default=12, help="trimestres de financieros XBRL")
    ap.add_argument("--skip-filings", action="store_true")
    ap.add_argument("--skip-financials", action="store_true")
    a = ap.parse_args()
    t = a.ticker.upper()
    comp = read_json(ticker_dir(t) / "company.json")
    if not comp or not comp.get("sec"):
        log("Falta company.json o la compañia no esta en SEC. Ejecuta resolve_company.py primero.")
        return 2
    s = session(sec=True)
    manifest = read_json(ticker_dir(t) / "manifest.json", {})
    if not a.skip_filings:
        log(f"[{t}] descargando filings...")
        chosen = fetch_filings(s, t, comp["cik"], a.periods)
        manifest["sec_filings"] = [{k: f[k] for k in ("form", "filed", "period", "saved", "url") if k in f} for f in chosen]
        reports = [f for f in chosen if f["form"] in {"10-K", "10-Q", "20-F", "40-F"}]
        manifest["results_latest"] = {"found": bool(reports), "form": reports[0]["form"] if reports else None,
                                      "period": reports[0]["period"] if reports else None,
                                      "filed": reports[0]["filed"] if reports else None}
    if not a.skip_financials:
        log(f"[{t}] descargando XBRL companyfacts...")
        fin = fetch_financials(s, t, comp["cik"], a.quarters, comp["fiscal_year_end_month"])
        q = fin["quarters"]
        manifest["financials"] = {"quarters": len(q), "first": q[0]["frame"] if q else None, "last": q[-1]["frame"] if q else None,
                                  "fields": sorted({k for r in q for k in r})}
        log(f"  {len(q)} trimestres, campos: {', '.join(fin['concepts_used'])}")
    write_json(ticker_dir(t) / "manifest.json", manifest)
    print(ticker_dir(t) / "manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
