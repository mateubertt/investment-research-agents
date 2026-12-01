"""
build_report.py — genera el PDF de la tesis de inversión.

Uso:
    python build_report.py path/to/thesis.json [--chrome "C:\\...\\chrome.exe"] [--html-only]

Entrada:  un único fichero `thesis.json` (ver thesis.schema.json).
Salida:   report.html y report.pdf en la misma carpeta que el thesis.json.

Sin dependencias externas. El PDF se genera con Chrome/Edge en modo headless
(--print-to-pdf). Los gráficos son SVG generados por charts.py.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charts  # noqa: E402

ASSETS = Path(__file__).resolve().parent


# --------------------------------------------------------------------------
# Utilidades de formato / markdown mínimo
# --------------------------------------------------------------------------
def esc(s) -> str:
    return html.escape("" if s is None else str(s))


CITE_RE = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*|calc)\]")


def _inline(text: str) -> str:
    text = esc(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)

    def cite(m):
        return f'<sup class="cite">{m.group(1).replace(" ", "")}</sup>'

    return CITE_RE.sub(cite, text)


def _md_table(rows: list[str]) -> str:
    """Render a GitHub-style pipe table (rows already split on newlines)."""
    def cells(line):
        return [c.strip() for c in line.strip().strip("|").split("|")]
    head = cells(rows[0])
    body = [cells(r) for r in rows[2:]]  # rows[1] is the --- separator
    thead = "".join(f"<th>{_inline(c)}</th>" for c in head)
    trs = ""
    for r in body:
        trs += "<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>"
    return f'<table class="mdtable"><thead><tr>{thead}</tr></thead><tbody>{trs}</tbody></table>'


def md(text: str | None) -> str:
    """Reduced markdown: '### ' headings, '- ' and '1. ' lists, pipe tables,
    blank-line paragraphs, **bold**, *italic*, [S#] citations. Line-oriented."""
    if not text:
        return ""
    out: list[str] = []
    lines = text.strip("\n").splitlines()
    i, n = 0, len(lines)
    while i < n:
        ln = lines[i].rstrip()
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith("### "):
            out.append(f'<h3 class="sub">{_inline(s[4:])}</h3>')
            i += 1
        elif s.startswith("#### "):
            out.append(f'<h4 class="sub2">{_inline(s[5:])}</h4>')
            i += 1
        elif s.startswith("|") and i + 1 < n and set(lines[i + 1].strip()) <= set("|-: "):
            tbl = [ln]
            i += 1
            while i < n and lines[i].strip().startswith("|"):
                tbl.append(lines[i]); i += 1
            out.append(_md_table(tbl))
        elif re.match(r"[-*]\s+", s):
            items = []
            while i < n and re.match(r"[-*]\s+", lines[i].strip()):
                items.append(_inline(re.sub(r"^[-*]\s+", "", lines[i].strip()))); i += 1
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>")
        elif re.match(r"\d+\.\s+", s):
            items = []
            while i < n and re.match(r"\d+\.\s+", lines[i].strip()):
                items.append(_inline(re.sub(r"^\d+\.\s+", "", lines[i].strip()))); i += 1
            out.append("<ol>" + "".join(f"<li>{x}</li>" for x in items) + "</ol>")
        else:
            para = [s]
            i += 1
            while i < n and lines[i].strip() and not re.match(r"([-*]\s+|\d+\.\s+|#{3,4}\s+|\|)", lines[i].strip()):
                para.append(lines[i].strip()); i += 1
            out.append(f"<p>{_inline(' '.join(para))}</p>")
    return "".join(out)


def bullets(items) -> str:
    if not items:
        return ""
    return "<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ul>"


def num(v, dec=1):
    if v is None or v == "":
        return "n/d"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return esc(v)
    if abs(f) >= 1000:
        return f"{f:,.0f}"
    return f"{f:,.{dec}f}"


def pct(v, dec=1):
    if v is None or v == "":
        return "n/d"
    try:
        return f"{float(v):,.{dec}f}%"
    except (TypeError, ValueError):
        return esc(v)


def parse_number(s):
    """'14.2x' -> 14.2 ; '18%' -> 18.0 ; '1,234' -> 1234.0 ; None si no se puede."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = (str(s).strip().replace(",", "").replace("x", "").replace("%", "")
         .replace("$", "").replace("~", "").replace("≈", "").replace("+", "").strip())
    m = re.match(r"^-?\d+(\.\d+)?", t)
    return float(m.group(0)) if m else None


# --------------------------------------------------------------------------
# Acceso a filas de la serie financiera
# --------------------------------------------------------------------------
def find_row(block, *names):
    if not block or "rows" not in block:
        return None
    want = [n.lower() for n in names]
    for r in block["rows"]:
        if r.get("label", "").lower() in want:
            return r.get("values")
    for r in block["rows"]:
        lab = r.get("label", "").lower()
        if any(w in lab for w in want):
            return r.get("values")
    return None


# --------------------------------------------------------------------------
# Render de tablas
# --------------------------------------------------------------------------
def data_table(block, caption=None):
    if not block or not block.get("rows"):
        return ""
    years = block.get("years", [])
    head = "".join(f"<th>{esc(y)}</th>" for y in years)
    body = []
    for r in block["rows"]:
        cls = " ".join(c for c in [("hl" if r.get("hl") else ""), ("total" if r.get("total") else "")] if c)
        unit = f' <span class="small">({esc(r["unit"])})</span>' if r.get("unit") else ""
        cells = []
        for v in r.get("values", []):
            cells.append(f"<td>{esc(v) if isinstance(v, str) else num(v)}</td>")
        body.append(f'<tr class="{cls}"><td>{esc(r.get("label",""))}{unit}</td>{"".join(cells)}</tr>')
    cap = f"<caption>{esc(caption)}</caption>" if caption else ""
    return (
        f'<table class="data">{cap}<thead><tr><th>{esc(block.get("row_header","") )}</th>{head}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table>'
    )


def peers_table(peers):
    if not peers or not peers.get("rows"):
        return ""
    cols = peers.get("columns", [])
    head = "".join(f"<th>{esc(c)}</th>" for c in cols)
    body = []
    for r in peers["rows"]:
        cls = "hl" if r.get("highlight") else ""
        cells = "".join(f"<td>{esc(v)}</td>" for v in r.get("values", []))
        body.append(f'<tr class="{cls}"><td>{esc(r.get("name",""))}</td>{cells}</tr>')
    return (
        f'<table class="data"><caption>Peer comparison — multiples on stated basis; '
        f'source per figure in Sources.</caption><thead><tr><th>Company</th>{head}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table>'
    )


def kv_table(rows, cls="snapshot"):
    if not rows:
        return ""
    body = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in rows)
    return f'<table class="{cls}"><tbody>{body}</tbody></table>'


# --------------------------------------------------------------------------
# Gráficos
# --------------------------------------------------------------------------
def wrap(svg):
    return f'<div class="chart-wrap">{svg}</div>' if svg else ""


def build_charts(t):
    fin = t.get("financials", {})
    years = [str(y) for y in fin.get("years", [])]
    out = {}
    if not years:
        return out

    rev = find_row(fin, "revenue", "sales", "net sales")
    grw = find_row(fin, "revenue growth", "sales growth", "organic growth")
    if rev:
        out["revenue"] = charts.combo_bars_line(
            years, rev, grw or [None] * len(years),
            title="Revenue and growth", bar_name="Revenue", line_name="YoY growth",
            bar_suffix="", subtitle=f'Reporting currency ({t.get("meta",{}).get("reporting_currency","")})',
        )

    margins = {}
    for lbl, key in [("Gross", "gross margin"), ("EBIT", "ebit margin"),
                     ("Operating", "operating margin"),
                     ("Adj. EBITDA", "adjusted ebitda margin"),
                     ("Net", "net margin"), ("FCF", "fcf margin")]:
        v = find_row(fin, key)
        if v is not None and all(v is not vv for vv in margins.values()):
            margins[lbl] = v
    if len(margins) >= 2:
        out["margins"] = charts.multi_line(years, margins, title="Margins", pct=True)

    roic = find_row(fin, "roic", "return on invested capital")
    wacc = find_row(fin, "wacc")
    if roic:
        out["roic"] = charts.roic_wacc(years, roic, wacc or [None] * len(years))

    fcf = find_row(fin, "free cash flow", "fcf")
    conv = find_row(fin, "fcf conversion", "cash conversion")
    if fcf:
        out["fcf"] = charts.combo_bars_line(
            years, fcf, conv or [None] * len(years),
            title="Free cash flow and conversion", bar_name="FCF",
            line_name="FCF conversion",
        )

    nd = find_row(fin, "net debt", "net debt (cash)", "net cash (debt)")
    lev = find_row(fin, "net debt / ebitda", "net debt / adj", "nd/ebitda", "leverage", "/ ebitda")
    if nd:
        out["netdebt"] = charts.combo_bars_line(
            years, nd, lev or [None] * len(years),
            title="Net debt and leverage", bar_name="Net debt",
            line_name="Net debt / EBITDA", line_pct=False,
        )

    ca = t.get("capital_allocation")
    if ca and ca.get("segments"):
        cyears = [str(y) for y in ca.get("years", fin.get("years", []))]
        out["capalloc"] = charts.stacked_bars(
            cyears, ca["segments"], title="Uses of capital",
            subtitle=f'Reporting currency ({t.get("meta",{}).get("reporting_currency","")})',
        )

    peers = t.get("peers")
    if peers and peers.get("rows") and peers.get("columns"):
        col_idx = 0
        ticker = (t.get("meta", {}) or {}).get("ticker", "Company")

        def _short(nm):
            low = nm.lower()
            if "current" in low or low.startswith("company"):
                return ticker
            if "median" in low:
                return "Median"
            return nm[:14]

        names = [_short(r.get("name", "")) for r in peers["rows"]]
        vals = [parse_number(r["values"][col_idx]) if r.get("values") else None for r in peers["rows"]]
        hl = [i for i, r in enumerate(peers["rows"]) if r.get("highlight")]
        if peers.get("chart", True) and any(v is not None for v in vals):
            out["peers"] = charts.peer_bars(
                names, vals, title=f'Peer comparison — {peers["columns"][col_idx]}',
                suffix="x", highlight_idx=hl,
            )

    ff = t.get("football_field")
    if ff and ff.get("rows"):
        out["ff"] = charts.football_field(
            ff["rows"], ff.get("marker"),
            marker_label=ff.get("marker_label", "Current price"),
            subtitle=f'Per share, {t.get("meta",{}).get("valuation_currency","USD")}',
        )

    sc = t.get("scenarios")
    if sc and sc.get("rows"):
        out["scenarios"] = charts.scenario_bars(
            [r["name"] for r in sc["rows"]],
            [r.get("value_ps") for r in sc["rows"]],
            marker=(t.get("market_data", {}) or {}).get("price"),
            subtitle=f'Per share, {t.get("meta",{}).get("valuation_currency","USD")}',
        )
    return out


# --------------------------------------------------------------------------
# Secciones del informe
# --------------------------------------------------------------------------
def doc_header(t):
    m = t.get("meta", {})
    md_ = t.get("market_data", {})
    fx = ""
    if m.get("reporting_currency") and m.get("valuation_currency") and \
       m["reporting_currency"] != m["valuation_currency"]:
        fx = f' · FX {esc(m["reporting_currency"])}/{esc(m["valuation_currency"])} {num(m.get("fx_rate"),4)}'
    return f"""
<div class="doc-head">
  <div class="row1">
    <div><h1>{esc(m.get("company",""))}</h1><span class="ticker">{esc(m.get("ticker",""))}</span></div>
    <div class="meta">
      Investment thesis · {esc(m.get("version","v1"))}<br>
      {esc(m.get("report_date",""))}<br>
      {esc(m.get("author","Mini agente de tesis de inversión"))}
    </div>
  </div>
  <div class="subline">
    <span>{esc(m.get("exchange",""))}</span><span>{esc(m.get("sector",""))}</span>
    <span>{esc(m.get("country",""))}</span>
    <span>Reporting: {esc(m.get("reporting_currency",""))} · Valuation: {esc(m.get("valuation_currency","USD"))}{fx}</span>
  </div>
  <div class="confidential" style="margin-top:4px">Confidential — prepared for internal use of the family investment company</div>
</div>
"""


def exec_summary(t):
    n = t.get("narrative", {})
    r = t.get("rating", {})
    vs = t.get("valuation_summary", {})
    md_ = t.get("market_data", {})
    mos = vs.get("margin_of_safety")
    mos_txt = pct(mos * 100) if isinstance(mos, (int, float)) else "n/d"

    rating_box = f"""
<div class="rating-box">
  <div class="r-item"><div class="r-label">Business quality</div>
    <div class="r-value">{esc(r.get("quality","–"))}</div>
    <div class="r-note">{esc(r.get("quality_rationale",""))}</div></div>
  <div class="r-item"><div class="r-label">Conviction</div>
    <div class="r-value small">{esc(r.get("conviction","–"))}</div>
    <div class="r-note">{esc(r.get("conviction_rationale",""))}</div></div>
  <div class="r-item"><div class="r-label">Margin of safety</div>
    <div class="r-value small">{mos_txt}</div>
    <div class="r-note">Reference band: {esc(vs.get("reference_mos_band",""))}</div></div>
</div>
"""

    snap = kv_table([
        ("Current price", f'{num(md_.get("price"),2)} {esc(md_.get("currency",""))}  ({esc(md_.get("price_date",""))})'),
        ("Central intrinsic value", f'{num(vs.get("central_value_ps"),2)} {esc(t.get("meta",{}).get("valuation_currency","USD"))}'),
        ("Bear / Base / Bull", f'{num(vs.get("bear_ps"),2)} / {num(vs.get("base_ps"),2)} / {num(vs.get("bull_ps"),2)}'),
        ("Methods", ", ".join(vs.get("methods", []))),
    ])

    kf = ""
    if t.get("key_figures"):
        kf = kv_table([(x.get("label"), x.get("value")) for x in t["key_figures"]])

    gaps_box = ""
    vg = [g for g in t.get("gaps", []) if g.get("impact") in ("valuation", "quality_rating")]
    if vg:
        gaps_box = (
            '<div class="callout warn"><h4>Data gaps affecting valuation / rating</h4><ul>'
            + "".join(f'<li>{esc(g["item"])} — {esc(g.get("why_needed",""))}</li>' for g in vg)
            + "</ul></div>"
        )

    wtb = t.get("narrative", {}).get("what_has_to_be_true") or []
    wbi = t.get("narrative", {}).get("what_breaks_it") or []
    boxes = ""
    if wtb:
        boxes += f'<div class="callout"><h4>What has to be true</h4>{bullets(wtb)}</div>'
    if wbi:
        boxes += f'<div class="callout break"><h4>What breaks the thesis</h4>{bullets(wbi)}</div>'

    changed = ""
    if n.get("what_changed"):
        changed = f'<div class="callout warn"><h4>What changed since {esc(t.get("meta",{}).get("previous_thesis_date",""))}</h4>{md(n["what_changed"])}</div>'

    ff = wrap(t["_charts"].get("ff"))

    return f"""
<h2 class="section">1 · Executive summary</h2>
<div class="exec-grid">
  <div class="exec-main">
    <div class="lead">{md(n.get("executive_summary"))}</div>
    {changed}
    {snap}
    {boxes}
  </div>
  <div>{rating_box}{kf}</div>
</div>
{gaps_box}
{ff}
"""


def _sub(title, text):
    """Section subheading + body; skip the generic subheading if the body brings
    its own '### ' heading."""
    if not text:
        return ""
    if text.lstrip().startswith("#"):
        return md(text)
    return f'<h3 class="sub">{esc(title)}</h3>' + md(text)


def business_section(t):
    n = t.get("narrative", {})
    ca = t.get("capital_allocation")
    parts = [f'<h2 class="section sec-break">2 · Business model, moat and management</h2>']
    parts.append(_sub("How it makes money", n.get("business_model")))
    parts.append(_sub("Competitive moat", n.get("moat")))
    parts.append(_sub("Industry structure", n.get("industry")))
    parts.append(_sub("Management and capital allocation", n.get("management_capital_allocation")))
    if ca and ca.get("segments"):
        cyears = ca.get("years", t.get("financials", {}).get("years", []))
        blk = {
            "years": cyears,
            "row_header": "Use of capital",
            "rows": [{"label": s["label"], "values": s["values"]} for s in ca["segments"]],
        }
        parts.append(data_table(blk, "Capital deployment by year (reporting currency)"))
    parts.append(wrap(t["_charts"].get("capalloc")))
    parts.append(_sub("Governance", n.get("governance")))
    return "".join(parts)


def financials_section(t):
    n = t.get("narrative", {})
    fin = t.get("financials", {})
    parts = [f'<h2 class="section sec-break">3 · Historical financials and valuation</h2>']

    fin_tbl = dict(fin)
    fin_tbl.setdefault("row_header", "Financial year")
    parts.append(data_table(fin_tbl, "Key-line historical series"))

    parts.append('<div class="chart-grid">')
    for k in ("revenue", "margins", "roic", "fcf", "netdebt"):
        parts.append(wrap(t["_charts"].get(k)))
    parts.append("</div>")

    if t.get("kpis") and t["kpis"].get("rows"):
        kp = dict(t["kpis"])
        kp.setdefault("row_header", "Operating KPI")
        parts.append(data_table(kp, "Operating KPIs"))

    parts.append(_sub("Earnings quality and balance-sheet resilience", n.get("earnings_quality")))

    # Comparables
    parts.append('<h3 class="sub">Comparables</h3>')
    parts.append(peers_table(t.get("peers")))
    parts.append(wrap(t["_charts"].get("peers")))

    # Múltiplos → valor
    mv = t.get("multiples_valuation")
    if mv and mv.get("rows"):
        head = "<tr><th>Method</th><th>Metric</th><th>Value</th><th>Multiple</th><th>EV</th><th>Equity / sh</th></tr>"
        rows = "".join(
            f'<tr><td>{esc(r.get("method",""))}</td>'
            f'<td style="text-align:left">{esc(r.get("metric_label",""))}</td>'
            f'<td>{num(r.get("metric"))}</td><td>{esc(r.get("multiple",""))}</td>'
            f'<td>{num(r.get("ev"))}</td><td>{num(r.get("equity_ps"),2)}</td></tr>'
            for r in mv["rows"]
        )
        parts.append(f'<table class="data"><caption>Multiples-based intrinsic value (normalized metrics)</caption>'
                     f'<thead>{head}</thead><tbody>{rows}</tbody></table>')
        if mv.get("bridge_note"):
            parts.append(f'<p class="small">EV→equity bridge: {_inline(mv["bridge_note"])}</p>')

    # DCF
    dcf = t.get("dcf")
    if dcf and dcf.get("applicable"):
        parts.append('<h3 class="sub">Discounted cash flow</h3>')
        if dcf.get("assumptions"):
            arows = "".join(
                f'<tr><td>{esc(a.get("label",""))}</td><td>{esc(a.get("value",""))}</td><td>{_inline(a.get("note",""))}</td></tr>'
                for a in dcf["assumptions"]
            )
            parts.append(f'<table class="assump"><tbody>{arows}</tbody></table>')
        if dcf.get("projection"):
            pj = dict(dcf["projection"])
            pj.setdefault("row_header", "Projection year")
            parts.append(data_table(pj, "Explicit FCF projection"))
        if dcf.get("fair_value_ps") is not None:
            parts.append(f'<p><strong>DCF fair value: {num(dcf["fair_value_ps"],2)} '
                         f'{esc(t.get("meta",{}).get("valuation_currency","USD"))} per share.</strong></p>')
        s = dcf.get("sensitivity")
        if s and s.get("values"):
            head = "<th></th>" + "".join(f"<th>{esc(c)}</th>" for c in s.get("cols", []))
            body = ""
            for lbl, row in zip(s.get("rows", []), s["values"]):
                body += f'<tr><td>{esc(lbl)}</td>' + "".join(f"<td>{num(v,2)}</td>" for v in row) + "</tr>"
            parts.append(f'<table class="data"><caption>Sensitivity — {esc(s.get("row_label",""))} (rows) '
                         f'vs {esc(s.get("col_label",""))} (columns), fair value per share</caption>'
                         f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')
    elif dcf is not None:
        parts.append('<h3 class="sub">Discounted cash flow</h3>')
        parts.append(f'<p class="small">DCF not performed: {esc(dcf.get("reason","insufficient data"))}. '
                     f'See data gaps. Valuation relies on multiples and comparables.</p>')

    # Escenarios
    sc = t.get("scenarios")
    if sc and sc.get("rows"):
        parts.append('<h3 class="sub">Scenarios</h3>')
        rows = "".join(
            f'<tr><td>{esc(r.get("name",""))}</td>'
            f'<td style="text-align:left">{esc(r.get("assumptions",""))}</td>'
            f'<td>{num(r.get("value_ps"),2)}</td></tr>' for r in sc["rows"]
        )
        parts.append(f'<table class="data"><thead><tr><th>Scenario</th><th>Key assumptions</th>'
                     f'<th>Value / sh</th></tr></thead><tbody>{rows}</tbody></table>')
        parts.append(wrap(t["_charts"].get("scenarios")))

    parts.append(_sub("Valuation synthesis", n.get("valuation_discussion")))
    return "".join(parts)


def risks_section(t):
    n = t.get("narrative", {})
    parts = [f'<h2 class="section sec-break">4 · Risks, catalysts and monitoring</h2>']
    if n.get("risks_intro"):
        parts.append(md(n["risks_intro"]))
    if t.get("risks"):
        rows = ""
        for r in t["risks"]:
            p = (r.get("prob", "") or "").lower()[:1]
            badge = f'<span class="badge {p}">{esc(r.get("prob",""))}</span>' if p in ("h", "m", "l") else esc(r.get("prob", ""))
            rows += (
                f'<tr><td>{esc(r.get("risk",""))}</td><td>{badge}</td>'
                f'<td>{esc(r.get("impact",""))}</td><td>{esc(r.get("mitigant",""))}</td>'
                f'<td>{esc(r.get("early_indicator",""))}</td></tr>'
            )
        parts.append(
            '<table class="grid"><thead><tr><th>Risk</th><th>Prob.</th><th>Impact on value</th>'
            f'<th>Mitigant</th><th>Early indicator</th></tr></thead><tbody>{rows}</tbody></table>'
        )
    rf = t.get("red_flags")
    parts.append('<h3 class="sub">Red flags</h3>')
    parts.append(bullets(rf) if rf else "<p>None identified in the reviewed documents.</p>")

    if t.get("catalysts"):
        parts.append('<h3 class="sub">Catalysts (12–24 months)</h3>')
        if n.get("catalysts_intro"):
            parts.append(md(n["catalysts_intro"]))
        parts.append(bullets(t["catalysts"]))

    if t.get("monitoring_kpis"):
        rows = "".join(
            f'<tr><td>{esc(k.get("kpi",""))}</td><td>{esc(k.get("current",""))}</td>'
            f'<td>{esc(k.get("confirms_if",""))}</td><td>{esc(k.get("concerns_if",""))}</td></tr>'
            for k in t["monitoring_kpis"]
        )
        parts.append(
            '<h3 class="sub">Quarterly monitoring KPIs</h3>'
            '<table class="grid"><thead><tr><th>KPI</th><th>Current</th><th>Confirms thesis if</th>'
            f'<th>Concerning if</th></tr></thead><tbody>{rows}</tbody></table>'
        )

    if t.get("thesis_breakers"):
        parts.append('<div class="callout break"><h4>What would invalidate the thesis</h4>'
                     + bullets(t["thesis_breakers"]) + "</div>")
    return "".join(parts)


def sources_section(t):
    src = t.get("sources", [])
    gaps = t.get("gaps", [])
    parts = ['<h2 class="section sec-break">Sources</h2><div class="sources"><table><tbody>']
    for s in src:
        parts.append(f'<tr><td>{esc(s.get("id",""))}</td><td>{esc(s.get("doc",""))} — {esc(s.get("page",""))}'
                     f'{(" · " + esc(s.get("note",""))) if s.get("note") else ""}</td></tr>')
    parts.append("</tbody></table></div>")
    if gaps:
        rows = "".join(
            f'<tr><td>{esc(g.get("item",""))}</td><td>{esc(g.get("why_needed",""))}</td>'
            f'<td>{esc(g.get("impact",""))}</td></tr>' for g in gaps
        )
        parts.append('<h3 class="sub">Data gaps</h3><table class="grid"><thead><tr><th>Missing item</th>'
                     f'<th>Why needed</th><th>Impact</th></tr></thead><tbody>{rows}</tbody></table>')
    parts.append('<p class="footnote">Prepared by an automated analysis agent from company-published '
                 'reports and manager-supplied market data. Not investment advice. No Buy/Hold/Sell '
                 'recommendation is expressed; position sizing and the investment decision rest with the manager.</p>')
    return "".join(parts)


# --------------------------------------------------------------------------
# Ensamblado y PDF
# --------------------------------------------------------------------------
def render_html(t) -> str:
    css = (ASSETS / "styles.css").read_text(encoding="utf-8")
    m = t.get("meta", {})
    foot = f'{esc(m.get("company",""))} · Investment thesis {esc(m.get("version","v1"))} · {esc(m.get("report_date",""))} · Confidential'
    body = "\n".join([
        doc_header(t),
        f'<div class="running-foot"><span>{foot}</span><span>Mini agente de tesis de inversión</span></div>',
        '<div class="page">',
        exec_summary(t),
        '</div><div class="page">',
        business_section(t),
        '</div><div class="page">',
        financials_section(t),
        '</div><div class="page">',
        risks_section(t),
        sources_section(t),
        '</div>',
    ])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{esc(m.get('company',''))} — Investment thesis {esc(m.get('version',''))}</title>
<style>{css}</style></head><body>{body}</body></html>"""


def find_chrome(explicit=None):
    if explicit:
        return explicit
    env = os.environ.get("CHROME_PATH")
    if env and Path(env).exists():
        return env
    cands = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in cands:
        if Path(c).exists():
            return c
    for name in ("chrome", "google-chrome", "chromium", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    return None


def _kill(proc):
    """Mata el proceso de Chrome y su árbol (Chrome headless a veces no sale solo)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, timeout=15)
        else:
            proc.kill()
    except Exception:
        pass
    try:
        proc.wait(timeout=10)
    except Exception:
        pass


_CHROME_QUIET_FLAGS = [
    "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
    "--no-default-browser-check", "--no-pdf-header-footer", "--disable-extensions",
    "--disable-crash-reporter", "--disable-breakpad", "--disable-sync",
    "--disable-background-networking", "--disable-background-timer-throttling",
    "--disable-client-side-phishing-detection", "--disable-component-update",
    "--disable-default-apps", "--disable-domain-reliability", "--disable-hang-monitor",
    "--disable-notifications", "--disable-popup-blocking", "--disable-prompt-on-repost",
    "--metrics-recording-only", "--mute-audio", "--safebrowsing-disable-auto-update",
    "--password-store=basic", "--use-mock-keychain",
    "--disable-features=Translate,OptimizationHints,MediaRouter,DialMediaRouteProvider,"
    "CalculateNativeWinOcclusion,InterestFeedContentSuggestions,ChromeWhatsNewUI,"
    "PrivacySandboxSettings4,AutofillServerCommunication,OptimizationTargetPrediction",
]


def to_pdf(html_path: Path, pdf_path: Path, chrome: str):
    """Genera el PDF con Chrome/Edge headless.

    Notas de robustez (Windows):
    - Se usa un perfil PERSISTENTE en %TEMP% para que el arranque de primera vez
      (registro GCM, apps web, etc.) ocurra una sola vez y no en cada informe.
    - Chrome headless a veces no termina el proceso tras escribir el PDF: se
      vigila el fichero y, cuando su tamaño se estabiliza, se mata el árbol.
    - El PDF se escribe primero en %TEMP% (disco local) y luego se mueve al
      destino, para que un filtro de sincronización (OneDrive) no interfiera.
    """
    import tempfile
    import time

    prof = Path(tempfile.gettempdir()) / "thesis_agent_chrome_profile"
    prof.mkdir(parents=True, exist_ok=True)
    tmp_pdf = Path(tempfile.gettempdir()) / f"thesis_report_{os.getpid()}.pdf"
    if tmp_pdf.exists():
        tmp_pdf.unlink()

    cmd = [chrome, *_CHROME_QUIET_FLAGS, f"--user-data-dir={prof}",
           "--virtual-time-budget=12000", f"--print-to-pdf={tmp_pdf}",
           html_path.resolve().as_uri()]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    deadline = time.time() + 150
    last_size, stable = -1, 0
    try:
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            if tmp_pdf.exists():
                sz = tmp_pdf.stat().st_size
                stable = stable + 1 if (sz == last_size and sz > 0) else 0
                last_size = sz
                if stable >= 4:            # tamaño constante ~2s -> PDF completo
                    break
            time.sleep(0.5)
    finally:
        if proc.poll() is None:
            _kill(proc)

    if not tmp_pdf.exists() or tmp_pdf.stat().st_size == 0:
        err = b""
        try:
            err = proc.stderr.read() if proc.stderr else b""
        except Exception:
            pass
        raise RuntimeError("Chrome no generó el PDF.\nCMD: " + " ".join(cmd) +
                           "\nSTDERR:\n" + err.decode(errors="replace"))

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if pdf_path.exists():
        pdf_path.unlink()
    shutil.move(str(tmp_pdf), str(pdf_path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("thesis_json")
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--html-only", action="store_true")
    args = ap.parse_args()

    src = Path(args.thesis_json).resolve()
    t = json.loads(src.read_text(encoding="utf-8"))
    t["_charts"] = build_charts(t)

    html_path = src.parent / "report.html"
    html_path.write_text(render_html(t), encoding="utf-8")
    print(f"HTML  -> {html_path}")

    if args.html_only:
        return
    chrome = find_chrome(args.chrome)
    if not chrome:
        print("AVISO: no se encontró Chrome/Edge. Genera el PDF manualmente desde report.html "
              "o pasa --chrome <ruta>.", file=sys.stderr)
        sys.exit(2)
    pdf_path = src.parent / "report.pdf"
    to_pdf(html_path, pdf_path, chrome)
    print(f"PDF   -> {pdf_path}  (Chrome: {chrome})")


if __name__ == "__main__":
    main()
