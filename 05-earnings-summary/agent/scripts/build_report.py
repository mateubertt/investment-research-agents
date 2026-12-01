"""Genera el PDF del resumen a partir de report.json (+ financials.json opcional).

Uso:
    python scripts/build_report.py IBM                       # usa data/IBM/report.json y data/IBM/financials.json
    python scripts/build_report.py IBM --validate            # solo valida el JSON y estima paginas
    python scripts/build_report.py IBM --no-auto-charts      # no genera los graficos automaticos de financials.json
    python scripts/build_report.py IBM --report otro.json --out outputs/IBM/prueba.pdf

Salida:
    outputs/{TICKER}/{TICKER}_{periodo}_{fecha}.pdf
    outputs/{TICKER}/{...}.html              (misma pagina, para depurar)
    outputs/{TICKER}/preview/page-NN.png     (miniaturas para revisar el diseño; --no-preview para omitir)

El esquema de report.json esta en .claude/skills/earnings-summary/references/report-schema.md
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
from datetime import date
from pathlib import Path

import markdown as mdlib
import matplotlib
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from common import OUTPUTS, SKILL, log, read_json, slugify, ticker_dir

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

TEMPLATES = SKILL / "templates"

# Paleta validada (skill dataviz, referencia). Orden fijo, nunca ciclar.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
SINGLE = "#1c5cab"        # barra de una sola serie (azul secuencial 550)
SINGLE_HL = "#0d366b"     # resaltado del ultimo periodo (700)
SINGLE_SOFT = "#86b6ef"   # barras secundarias (250)
GOOD, BAD = "#0ca30c", "#d03b3b"
INK, INK2, GRID = "#1a1a1a", "#5f6368", "#e3e5e8"

plt.rcParams.update({
    "svg.fonttype": "none",
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Segoe UI", "Helvetica", "DejaVu Sans"],
    "font.size": 8,
    "axes.edgecolor": GRID, "axes.linewidth": 0.8,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "axes.titlesize": 9, "axes.titleweight": "bold", "axes.titlecolor": INK,
    "legend.fontsize": 7.5, "legend.frameon": False,
})

# ---------------------------------------------------------------------------
# Formato numerico (estilo espanol: 1.234,5)
# ---------------------------------------------------------------------------

def fmt_num(x, decimals=1, pct=False, plus=False):
    if x is None or x == "":
        return "n.d."
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    s = f"{v:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if plus and v > 0:
        s = "+" + s
    return s + ("%" if pct else "")


def scale_for(values, unit_divisor):
    return [None if v is None else v / unit_divisor for v in values]


# ---------------------------------------------------------------------------
# Graficos
# ---------------------------------------------------------------------------

def _style_axes(ax, pct=False, decimals=0, baseline=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0)
    if pct:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_num(v, decimals) + "%"))
    else:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_num(v, decimals)))
    if baseline:
        ax.axhline(0, color=INK2, linewidth=0.8)


def _label(ax, x, y, text, above=True, color=INK):
    if y is None:
        return
    off = 3 if above else -3
    ax.annotate(text, (x, y), textcoords="offset points", xytext=(0, off), ha="center",
                va="bottom" if above else "top", fontsize=7, color=color)


def render_chart(spec: dict) -> str:
    """Devuelve el SVG (string) de un grafico segun su spec. Tipos: bar, stacked, line, hbar, waterfall."""
    ctype = spec.get("type", "bar")
    cats = spec.get("categories", [])
    series = spec.get("series", [])
    fmt = spec.get("format", "num")
    pct = fmt == "pct"
    decimals = spec.get("decimals", 1 if fmt in ("pct", "eps") else 0)
    width_in = 6.9 if spec.get("width", "full") == "full" else 3.35
    height_in = spec.get("height", 2.5 if ctype != "hbar" else max(1.6, 0.28 * len(cats) + 0.6))
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=100)
    n = len(cats)
    x = list(range(n))
    labels_mode = spec.get("value_labels", "last" if n > 8 or len(series) > 1 else "all")
    hl = spec.get("highlight_last", len(series) == 1 and ctype == "bar")

    def lab(v):
        return fmt_num(v, decimals, pct=pct, plus=spec.get("signed", False))

    if ctype in ("bar", "stacked") and n:
        k = len(series)
        if ctype == "stacked":
            bottom_pos = [0.0] * n
            bottom_neg = [0.0] * n
            for i, s in enumerate(series):
                vals = [v or 0 for v in s["values"]]
                bottoms = [bottom_pos[j] if vals[j] >= 0 else bottom_neg[j] for j in range(n)]
                ax.bar(x, vals, 0.62, bottom=bottoms, color=SERIES[i % 8], label=s["name"], linewidth=0.8, edgecolor="white")
                for j in range(n):
                    if vals[j] >= 0:
                        bottom_pos[j] += vals[j]
                    else:
                        bottom_neg[j] += vals[j]
            if labels_mode != "none":
                for j in range(n):
                    if labels_mode == "all" or j == n - 1:
                        _label(ax, j, bottom_pos[j], lab(bottom_pos[j]))
        else:
            w = 0.62 / k if k > 1 else 0.58
            for i, s in enumerate(series):
                vals = s["values"]
                xs = [xi + (i - (k - 1) / 2) * w for xi in x]
                if k == 1:
                    colors = [SINGLE_HL if (hl and j == n - 1) else SINGLE for j in range(n)]
                    if spec.get("color_by_sign"):
                        colors = [GOOD if (v or 0) >= 0 else BAD for v in vals]
                else:
                    colors = SERIES[i % 8]
                ax.bar(xs, [v or 0 for v in vals], w * 0.92, color=colors, label=s["name"], linewidth=0)
                if labels_mode != "none":
                    for j, v in enumerate(vals):
                        if v is None:
                            continue
                        if labels_mode == "all" or j == n - 1:
                            _label(ax, xs[j], v, lab(v), above=v >= 0)
        ax.set_xticks(x)
        ax.set_xticklabels(cats, rotation=0 if n <= 8 else 45, ha="center" if n <= 8 else "right")
        _style_axes(ax, pct, decimals)
        # linea secundaria opcional (misma escala, p.ej. YoY en % sobre un grafico en %)
        if len(series) > 1 or ctype == "stacked":
            ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22 if n <= 8 else -0.38), ncol=min(4, len(series)), handlelength=1.2, columnspacing=1.2)

    elif ctype == "line" and n:
        for i, s in enumerate(series):
            vals = s["values"]
            ax.plot(x, [float("nan") if v is None else v for v in vals], color=SERIES[i % 8], linewidth=2,
                    marker="o", markersize=4, markeredgecolor="white", markeredgewidth=1, label=s["name"],
                    solid_joinstyle="round", solid_capstyle="round")
            if labels_mode != "none":
                for j, v in enumerate(vals):
                    if v is None:
                        continue
                    if labels_mode == "all" or j == n - 1:
                        ax.annotate(lab(v), (j, v), textcoords="offset points", xytext=(5 if j == n - 1 else 0, 5),
                                    ha="left" if j == n - 1 else "center", fontsize=7, color=INK)
        if spec.get("reference") is not None:
            ax.axhline(spec["reference"], color=INK2, linewidth=0.8, linestyle=(0, (4, 3)))
        ax.set_xticks(x)
        ax.set_xticklabels(cats, rotation=0 if n <= 8 else 45, ha="center" if n <= 8 else "right")
        _style_axes(ax, pct, decimals, baseline=False)
        if len(series) > 1:
            ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22 if n <= 8 else -0.38), ncol=min(4, len(series)), handlelength=1.2, columnspacing=1.2)
        ax.margins(x=0.04)

    elif ctype == "hbar" and n:
        vals = series[0]["values"] if series else []
        y = list(range(n))[::-1]
        colors = [GOOD if (v or 0) >= 0 else BAD for v in vals] if spec.get("color_by_sign") else SINGLE
        ax.barh(y, [v or 0 for v in vals], 0.6, color=colors, linewidth=0)
        ax.set_yticks(y)
        ax.set_yticklabels(cats)
        for yi, v in zip(y, vals):
            if v is None:
                continue
            ax.annotate(lab(v), (v, yi), textcoords="offset points", xytext=(4 if v >= 0 else -4, 0),
                        ha="left" if v >= 0 else "right", va="center", fontsize=7, color=INK)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.xaxis.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(axis="both", length=0)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: lab(v)))
        ax.axvline(0, color=INK2, linewidth=0.8)
        ax.margins(x=0.15)

    elif ctype == "waterfall" and n:
        vals = series[0]["values"] if series else []
        running = 0.0
        for j, v in enumerate(vals):
            is_total = spec.get("totals") and j in spec["totals"]
            if is_total:
                ax.bar(j, v, 0.6, color=SINGLE_HL, linewidth=0)
                running = v
                _label(ax, j, v, lab(v), above=v >= 0)
            else:
                base = running
                color = GOOD if v >= 0 else BAD
                ax.bar(j, v, 0.6, bottom=base, color=color, linewidth=0)
                _label(ax, j, base + v if v >= 0 else base, lab(v), above=True)
                running += v
                if j + 1 < n:
                    ax.plot([j + 0.3, j + 0.7], [running, running], color=INK2, linewidth=0.6)
        ax.set_xticks(x)
        ax.set_xticklabels(cats, rotation=0 if n <= 7 else 30, ha="center" if n <= 7 else "right")
        _style_axes(ax, pct, decimals)

    if ctype in ("bar", "stacked", "line", "waterfall"):
        ax.margins(y=0.18)
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], fontsize=7.5)
    fig.tight_layout(pad=0.6)
    buf = io.StringIO()
    fig.savefig(buf, format="svg", bbox_inches="tight")
    plt.close(fig)
    svg = buf.getvalue()
    svg = svg[svg.index("<svg"):]
    # ancho fluido dentro de la figura HTML
    svg = re.sub(r'<svg([^>]*?) width="[^"]*" height="[^"]*"', r'<svg\1 style="width:100%;height:auto"', svg, count=1)
    return svg


def auto_charts(fin: dict, meta: dict) -> list[dict]:
    """Graficos estandar a partir de financials.json (ultimos 8-12 trimestres)."""
    q = fin.get("quarters", [])
    if not q:
        return []
    cur = meta.get("currency", "USD")
    div = meta.get("unit_divisor", 1_000_000)
    unit = meta.get("unit_label", f"{cur} mn")
    cats = [f"{r['frame'][6:]} {r['frame'][4:6]}" if r.get("fp") in (None, "FY") else f"{r['fp']} FY{str(r.get('fy'))[-2:]}" for r in q]
    # etiqueta: usar trimestre fiscal si la compania no cierra en diciembre
    if fin.get("fiscal_year_end_month", 12) == 12:
        cats = [f"{r['frame'][6:]} {r['frame'][4:6]}" for r in q]  # CY2026Q3 -> "Q3 26"

    def col(k):
        return [r.get(k) for r in q]

    src = "Fuente: SEC XBRL companyfacts (10-Q/10-K); trimestres derivados de acumulados donde aplica."
    charts = []
    if any(col("revenue")):
        charts.append({"id": "auto_revenue", "section": "results.summary", "type": "bar", "width": "half",
                       "title": f"Ingresos trimestrales ({unit})", "categories": cats,
                       "series": [{"name": "Ingresos", "values": scale_for(col("revenue"), div)}], "format": "num", "decimals": 0,
                       "value_labels": "last", "source": src})
    if any(col("revenue_yoy")):
        charts.append({"id": "auto_revenue_yoy", "section": "results.summary", "type": "bar", "width": "half",
                       "title": "Crecimiento de ingresos interanual (%)", "categories": cats, "color_by_sign": True,
                       "series": [{"name": "YoY", "values": col("revenue_yoy")}], "format": "pct", "decimals": 1, "signed": True,
                       "value_labels": "all" if len(q) <= 8 else "last", "source": src})
    margins = [(k, nm) for k, nm in (("gross_margin", "Bruto"), ("operating_margin", "Operativo"), ("net_margin", "Neto"), ("fcf_margin", "FCF"))
               if any(col(k))]
    if margins:
        charts.append({"id": "auto_margins", "section": "results.summary", "type": "line", "width": "half",
                       "title": "Márgenes (% de ingresos)", "categories": cats,
                       "series": [{"name": nm, "values": col(k)} for k, nm in margins], "format": "pct", "decimals": 1,
                       "value_labels": "last", "source": src})
    if any(col("eps_diluted")):
        charts.append({"id": "auto_eps", "section": "results.summary", "type": "bar", "width": "half",
                       "title": f"EPS diluido ({cur})", "categories": cats,
                       "series": [{"name": "EPS", "values": col("eps_diluted")}], "format": "eps", "decimals": 2,
                       "value_labels": "all" if len(q) <= 8 else "last", "source": src})
    if any(col("ocf")) and any(col("fcf")):
        charts.append({"id": "auto_cash", "section": "results.capital_allocation", "type": "bar", "width": "half",
                       "title": f"Cash flow operativo, capex y FCF ({unit})", "categories": cats,
                       "series": [{"name": "OCF", "values": scale_for(col("ocf"), div)},
                                  {"name": "Capex", "values": scale_for([(-v if v else v) for v in col("capex")], div)},
                                  {"name": "FCF", "values": scale_for(col("fcf"), div)}],
                       "format": "num", "decimals": 0, "value_labels": "none", "source": src})
    if any(col("buybacks")) or any(col("dividends")):
        charts.append({"id": "auto_returns", "section": "results.capital_allocation", "type": "stacked", "width": "half",
                       "title": f"Retribución al accionista ({unit})", "categories": cats,
                       "series": [{"name": "Recompras", "values": scale_for([v or 0 for v in col("buybacks")], div)},
                                  {"name": "Dividendos", "values": scale_for([v or 0 for v in col("dividends")], div)}],
                       "format": "num", "decimals": 0, "value_labels": "last", "source": src})
    if any(col("total_debt")) and any(col("cash")):
        liq = [((r.get("cash") or 0) + (r.get("st_investments") or 0)) for r in q]
        charts.append({"id": "auto_balance", "section": "results.capital_allocation", "type": "line", "width": "half",
                       "title": f"Caja e inversiones vs. deuda total ({unit})", "categories": cats,
                       "series": [{"name": "Caja + inversiones", "values": scale_for(liq, div)},
                                  {"name": "Deuda total", "values": scale_for(col("total_debt"), div)}],
                       "format": "num", "decimals": 0, "value_labels": "last", "source": src})
    if any(col("sbc")) and any(col("revenue")):
        sbc_pct = [round(r["sbc"] / r["revenue"] * 100, 2) if r.get("sbc") and r.get("revenue") else None for r in q]
        charts.append({"id": "auto_sbc", "section": "results.capital_allocation", "type": "line", "width": "half",
                       "title": "Stock-based compensation (% de ingresos)", "categories": cats,
                       "series": [{"name": "SBC/ingresos", "values": sbc_pct}], "format": "pct", "decimals": 1,
                       "value_labels": "last", "source": src})
    return charts


# ---------------------------------------------------------------------------
# Markdown + citas
# ---------------------------------------------------------------------------

CITE_RE = re.compile(r"\[(?:(calc\.|est\.|aprox\.)\s*)?(S\d+)((?:\s*,\s*S\d+)*)([^\]]*)\]")


def md(text, sources_ids=None) -> str:
    if not text:
        return ""
    if isinstance(text, list):
        text = "\n".join(f"- {t}" for t in text)

    def repl(m):
        ids = [m.group(2)] + [x.strip() for x in m.group(3).split(",") if x.strip()]
        extra = m.group(4).strip()
        prefix = (m.group(1) or "").strip()
        parts = [f'<a href="#src-{i}">{i[1:]}</a>' for i in ids]
        return f'<sup class="cite">{(prefix + " ") if prefix else ""}{",".join(parts)}{(" " + extra) if extra else ""}</sup>'

    text = CITE_RE.sub(repl, text)
    # Python-Markdown exige linea en blanco antes de una lista; los subagentes a menudo la omiten
    nl = chr(10)
    src, fixed = text.split(nl), []
    list_re = re.compile(r"\s*([-*+]|\d+\.)\s+")
    for i, ln in enumerate(src):
        if list_re.match(ln) and i > 0 and src[i - 1].strip() and not list_re.match(src[i - 1]):
            fixed.append("")
        fixed.append(ln)
    text = nl.join(fixed)
    html = mdlib.markdown(text, extensions=["tables", "sane_lists", "smarty"])
    return Markup(html)


INLINE_BOLD = re.compile(r"\*\*(.+?)\*\*")
INLINE_IT = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")


def inline(text) -> str:
    """Markdown minimo para celdas y campos cortos: negrita, cursiva y citas. Sin bloques (evita que '>' sea cita)."""
    if text is None:
        return ""
    if isinstance(text, bool):
        return "Sí" if text else "No"
    if isinstance(text, (int, float)):
        return Markup(fmt_num(text, 0 if float(text).is_integer() else 2))
    t = str(escape(str(text)))

    def cite(m):
        ids = [m.group(2)] + [x.strip() for x in m.group(3).split(",") if x.strip()]
        links = ",".join(f'<a href="#src-{i}">{i[1:]}</a>' for i in ids)
        extra = m.group(4).strip()
        prefix = (m.group(1) or "").strip()
        return '<sup class="cite">' + ((prefix + " ") if prefix else "") + links + ((" " + extra) if extra else "") + "</sup>"

    t = CITE_RE.sub(cite, t)
    t = INLINE_BOLD.sub(r"<b>\1</b>", t)
    t = INLINE_IT.sub(r"<i>\1</i>", t)
    return Markup(t.replace(chr(10), "<br>"))


def tone_class(t):
    t = (t or "").lower()
    if t in ("good", "positivo", "alcista", "refuerza", "up", "mejora", "optimista", "confiado"):
        return "good"
    if t in ("bad", "negativo", "bajista", "debilita", "down", "empeora", "defensivo", "cauto"):
        return "bad"
    return "neutral"


# ---------------------------------------------------------------------------
# Validacion
# ---------------------------------------------------------------------------

REQUIRED = {
    "meta": ["company", "ticker", "period_label", "report_date"],
    "cover": ["headline", "stance", "kpis", "bullets"],
    "results": ["summary", "segments", "timeline", "events", "capital_allocation", "sector_context", "risks", "watch_next", "notes"],
    "transcript": ["key_messages", "subtext", "qa", "risk_vectors", "market_context", "watch_validate"],
    "calls_history": ["intro"],
    "analyst_view": ["thesis_impact", "positives", "negatives", "stance"],
    "sources": None,
}


def _words(x) -> int:
    if x is None:
        return 0
    if isinstance(x, str):
        return len(x.split())
    if isinstance(x, list):
        return sum(_words(i) for i in x)
    if isinstance(x, dict):
        return sum(_words(v) for v in x.values())
    return 0


def validate(rep: dict) -> list[str]:
    problems = []
    for sec, keys in REQUIRED.items():
        if sec not in rep:
            problems.append(f"FALTA seccion '{sec}'")
            continue
        for k in keys or []:
            v = rep[sec].get(k)
            if v in (None, "", [], {}):
                problems.append(f"VACIO {sec}.{k}")
    # citas
    ids = {s.get("id") for s in rep.get("sources", [])}
    blob = json.dumps(rep, ensure_ascii=False)
    cited = set(re.findall(r"\[(?:(?:calc\.|est\.|aprox\.)\s*)?(S\d+)", blob))
    for c in sorted(cited - ids):
        problems.append(f"CITA sin fuente: [{c}]")
    unused = ids - cited
    if unused:
        problems.append(f"AVISO fuentes no citadas en el texto: {', '.join(sorted(unused))}")
    H = rep.get("calls_history", {})
    themes = H.get("themes") or []
    threads = H.get("threads") or []
    calls = H.get("calls") or []
    if not themes and not threads and not calls:
        problems.append("VACIO calls_history.themes (extractos literales por tema; 6-8)")
    for th in themes:
        ex = th.get("extracts") or []
        if len(ex) < 3:
            problems.append(f"AVISO tema '{th.get('title')}' tiene {len(ex)} extractos (objetivo 4-8)")
        for e in ex:
            n = len((e.get("text") or "").split())
            if n < 50:
                problems.append(f"AVISO extracto corto ({n} palabras) en '{th.get('title')}' {e.get('call')}")
        for c in th.get("comparisons") or []:
            if (c.get("verdict") or "").lower() not in ("coherente", "cambia", "contradice"):
                problems.append(f"CHART tema '{th.get('title')}': verdict de comparación debe ser coherente|cambia|contradice")
    if threads and len(threads) < 5:
        problems.append(f"AVISO calls_history tiene {len(threads)} hilos (objetivo 6-8)")
    for th in threads:
        nq = (th.get("narrative") or "").count(chr(10) + ">")
        if nq < 4:
            problems.append(f"AVISO hilo '{th.get('title')}' tiene {nq} citas en blockquote (objetivo >= 5)")
        if (th.get("verdict") or "").lower() not in ("consistente", "matizado", "contradictorio"):
            problems.append(f"CHART hilo '{th.get('title')}': verdict debe ser Consistente|Matizado|Contradictorio")
    ds = rep.get("meta", {}).get("doc_status", {})
    for k in ("transcript_latest", "results_latest"):
        if ds.get(k) not in ("found", "missing", "partial"):
            problems.append(f"meta.doc_status.{k} debe ser found|missing|partial")
    for ch in rep.get("charts", []):
        n = len(ch.get("categories", []))
        for s in ch.get("series", []):
            if len(s.get("values", [])) != n:
                problems.append(f"CHART {ch.get('id')}: serie '{s.get('name')}' tiene {len(s.get('values', []))} valores y {n} categorias")
    total = _words(rep)
    problems.append(f"INFO palabras totales: {total:,} (~{total / 450:.0f} paginas de texto + graficos/tablas). Objetivo 15-25 paginas.")
    return problems


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

def build_html(rep: dict, fin: dict | None, auto: bool) -> tuple[str, dict]:
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=select_autoescape(["html"]))
    env.filters["md"] = md
    env.filters["inline"] = inline
    env.filters["num"] = fmt_num
    env.filters["tone"] = tone_class
    meta = rep["meta"]
    charts = list(rep.get("charts", []))
    if auto and fin:
        existing = {c.get("id") for c in charts}
        charts = [c for c in auto_charts(fin, meta) if c["id"] not in existing and c["id"] not in set(meta.get("disable_auto_charts", []))] + charts
    rendered = {}
    for c in charts:
        try:
            rendered.setdefault(c.get("section", "results.summary"), []).append({**c, "svg": render_chart(c)})
        except Exception as e:  # noqa: BLE001
            log(f"  chart {c.get('id')} fallo: {e}")
    toc = rep.get("_toc_pages", {})
    tpl = env.get_template("report.html")
    html = tpl.render(r=rep, meta=meta, charts=rendered, toc=toc, today=date.today().isoformat())
    return html, rendered


def html_to_pdf(html_path: Path, pdf_path: Path, meta: dict) -> None:
    from playwright.sync_api import sync_playwright

    header = (
        '<div style="font-family:Arial,sans-serif;font-size:7.5px;color:#5f6368;width:100%;padding:0 14mm;'
        'display:flex;justify-content:space-between;border-bottom:0.5px solid #c9ced6;padding-bottom:3px;">'
        f'<span>{meta.get("company", "")} ({meta.get("ticker", "")}) &nbsp;|&nbsp; {meta.get("period_label", "")}</span>'
        '<span>LXIA Research &nbsp;|&nbsp; Resumen de resultados y conference call</span></div>'
    )
    footer = (
        '<div style="font-family:Arial,sans-serif;font-size:7px;color:#5f6368;width:100%;padding:0 14mm;'
        'display:flex;justify-content:space-between;">'
        '<span>Documento generado por un agente de IA para uso personal. Verificar cifras con las fuentes primarias citadas.</span>'
        '<span>Página <span class="pageNumber"></span> de <span class="totalPages"></span></span></div>'
    )
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto(html_path.resolve().as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=False,
                 display_header_footer=True, header_template=header, footer_template=footer,
                 margin={"top": "16mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
        b.close()


def toc_pages(pdf_path: Path, anchors: list[str]) -> dict:
    import pymupdf as fitz

    out = {}
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc, 1):
            txt = page.get_text("text")
            for a in anchors:
                if a in out:
                    continue
                if a in txt and i > 2:     # ignorar portada e indice
                    out[a] = i
    return out


def previews(pdf_path: Path, out_dir: Path, dpi: int = 70) -> int:
    import pymupdf as fitz

    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("page-*.png"):
        f.unlink()
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc, 1):
            pix = page.get_pixmap(dpi=dpi)
            pix.save(out_dir / f"page-{i:02d}.png")
        return len(doc)


TOC_ANCHORS = [
    "1. Resumen de resultados", "2. Segmentos y geografías", "3. Cronología de hitos del periodo", "4. Hechos y eventos relevantes",
    "5. Capital allocation", "6. Contexto sectorial", "7. Análisis de riesgos", "8. Qué vigilar en los próximos resultados",
    "9. Notas y fuentes del informe", "10. Mensajes clave de management", "11. Subtexto y cambios de tono", "12. Q&A relevante",
    "13. Vectores de riesgo inferidos", "14. Contexto de mercado", "15. Qué vigilar y qué falta por validar",
    "16. Evolución de las últimas 8 conference calls", "17. Las palabras de management", "18. Lectura del analista", "19. Fuentes",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--report")
    ap.add_argument("--financials")
    ap.add_argument("--out")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--no-auto-charts", action="store_true")
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--html-only", action="store_true")
    a = ap.parse_args()
    t = a.ticker.upper()
    rep_path = Path(a.report) if a.report else ticker_dir(t) / "report.json"
    rep = read_json(rep_path)
    if rep is None:
        log(f"No existe {rep_path}")
        return 2
    fin_path = Path(a.financials) if a.financials else ticker_dir(t) / "financials.json"
    fin = read_json(fin_path)

    probs = validate(rep)
    for p in probs:
        log("  " + p)
    hard = [p for p in probs if p.startswith(("FALTA", "VACIO", "CITA", "CHART"))]
    if a.validate:
        return 1 if hard else 0
    if hard:
        log("Hay errores de esquema. Corrige report.json (o usa --validate para verlos).")
        return 1

    meta = rep["meta"]
    out_dir = OUTPUTS / t
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = slugify(f"{t}_{meta.get('period_label', 'periodo')}_{meta.get('report_date', date.today().isoformat())}").upper()
    pdf_path = Path(a.out) if a.out else out_dir / f"{stem}.pdf"
    html_path = pdf_path.with_suffix(".html")

    html, _ = build_html(rep, fin, not a.no_auto_charts)
    html_path.write_text(html, encoding="utf-8")
    if a.html_only:
        print(html_path)
        return 0
    log("  render PDF (pasada 1)...")
    html_to_pdf(html_path, pdf_path, meta)
    pages = toc_pages(pdf_path, TOC_ANCHORS)
    if pages:
        rep["_toc_pages"] = pages
        html, _ = build_html(rep, fin, not a.no_auto_charts)
        html_path.write_text(html, encoding="utf-8")
        log("  render PDF (pasada 2, con indice paginado)...")
        html_to_pdf(html_path, pdf_path, meta)
    n = 0
    if not a.no_preview:
        n = previews(pdf_path, out_dir / "preview")
        log(f"  {n} paginas; previews en {out_dir / 'preview'}")
    print(pdf_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
