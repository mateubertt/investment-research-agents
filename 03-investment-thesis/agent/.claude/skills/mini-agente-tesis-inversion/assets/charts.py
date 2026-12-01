"""
Gráficos SVG sin dependencias para el mini agente de tesis de inversión.

Cada función devuelve un string `<svg ...>...</svg>` autocontenido, pensado para
incrustarse en el HTML del informe. Estética: research institucional sobrio.

Convención de datos:
- Los `None` en una serie se saltan (línea discontinua / hueco).
- Los ejes calculan "nice ticks" automáticamente.
"""
from __future__ import annotations
import html
import math
from typing import Iterable, Sequence

# --- Paleta -----------------------------------------------------------------
NAVY = "#12284b"
STEEL = "#4a6b8a"
GOLD = "#a67c00"
GREY = "#8a97a8"
GRID = "#e3e8ee"
AXIS = "#c3ccd6"
POS = "#2f6f4f"
NEG = "#9b2d2d"
SERIES = [NAVY, GOLD, STEEL, "#6b8f71", "#8a97a8", "#7a5195"]

W, H = 760, 262
PAD_L, PAD_R, PAD_T, PAD_B = 62, 18, 24, 38


# --- Utilidades ------------------------------------------------------------
def _esc(s) -> str:
    return html.escape(str(s), quote=True)


def _fmt(v: float, pct: bool = False, suffix: str = "") -> str:
    if v is None:
        return ""
    if pct:
        return f"{v:.1f}%"
    av = abs(v)
    if av >= 1_000_000:
        s = f"{v/1_000_000:,.1f}M"
    elif av >= 1_000:
        s = f"{v:,.0f}"
    elif av >= 100:
        s = f"{v:,.0f}"
    elif av >= 1:
        s = f"{v:,.1f}"
    else:
        s = f"{v:,.2f}"
    return s + suffix


def _nice(lo: float, hi: float, n: int = 5):
    if lo == hi:
        lo, hi = (lo - 1, hi + 1) if lo == 0 else (lo * 0.9, hi * 1.1)
    rng = hi - lo
    raw = rng / max(1, n)
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    for m in (1, 2, 2.5, 5, 10):
        if raw / mag <= m:
            step = m * mag
            break
    else:
        step = 10 * mag
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    ticks = []
    v = start
    while v <= end + step * 1e-9:
        ticks.append(round(v, 10))
        v += step
    return start, end, ticks


def _clean(values: Sequence) -> list:
    return [v for v in values if v is not None]


class _Canvas:
    def __init__(self, title: str = "", subtitle: str = ""):
        self.parts: list[str] = []
        self.title = title
        self.subtitle = subtitle

    def add(self, s: str):
        self.parts.append(s)

    def render(self, legend: list[tuple[str, str]] | None = None) -> str:
        head = (
            f'<svg class="chart" viewBox="0 0 {W} {H}" '
            f'xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="{_esc(self.title)}">'
        )
        t = ""
        if self.title:
            t += (
                f'<text x="0" y="12" class="chart-title">{_esc(self.title)}</text>'
            )
        if self.subtitle:
            t += (
                f'<text x="{W}" y="12" text-anchor="end" class="chart-note">{_esc(self.subtitle)}</text>'
            )
        leg = ""
        if legend:
            lx = PAD_L
            for name, color in legend:
                leg += (
                    f'<rect x="{lx}" y="{H-24}" width="9" height="9" fill="{color}"/>'
                    f'<text x="{lx+13}" y="{H-16}" class="chart-legend">{_esc(name)}</text>'
                )
                lx += 16 + 7.2 * len(name) + 14
        style = (
            "<style>"
            ".chart-title{font:600 12px system-ui,Arial,sans-serif;fill:#12284b}"
            ".chart-note{font:400 9px system-ui,Arial,sans-serif;fill:#8a97a8}"
            ".chart-legend{font:400 10px system-ui,Arial,sans-serif;fill:#3b475a}"
            ".ax{font:400 9.5px system-ui,Arial,sans-serif;fill:#5b6672}"
            ".val{font:600 9px system-ui,Arial,sans-serif;fill:#12284b}"
            "</style>"
        )
        return head + style + t + "".join(self.parts) + leg + "</svg>"


def _plot_area():
    return PAD_L, PAD_T, W - PAD_R, H - PAD_B


def _y_axis(c: _Canvas, lo, hi, ticks, pct=False, suffix=""):
    x0, y0, x1, y1 = _plot_area()
    for tk in ticks:
        y = y1 - (tk - lo) / (hi - lo) * (y1 - y0)
        c.add(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        c.add(f'<text x="{x0-6}" y="{y+3:.1f}" text-anchor="end" class="ax">{_fmt(tk, pct, suffix)}</text>')
    c.add(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y1}" stroke="{AXIS}" stroke-width="1"/>')
    c.add(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="{AXIS}" stroke-width="1"/>')


def _x_labels(c: _Canvas, labels: Sequence, band: bool):
    x0, y0, x1, y1 = _plot_area()
    n = len(labels)
    if n == 0:
        return
    if band:
        step = (x1 - x0) / n
        xs = [x0 + step * (i + 0.5) for i in range(n)]
    else:
        step = (x1 - x0) / max(1, n - 1)
        xs = [x0 + step * i for i in range(n)]
    for x, lab in zip(xs, labels):
        c.add(f'<text x="{x:.1f}" y="{y1+14:.1f}" text-anchor="middle" class="ax">{_esc(lab)}</text>')
    return xs


# --- Gráficos públicos ----------------------------------------------------
def combo_bars_line(
    labels, bar_values, line_values, *,
    title="", bar_name="", line_name="", line_pct=True,
    bar_suffix="", subtitle="", value_labels=True,
):
    """Barras (eje izq.) + línea (eje der., normalmente %)."""
    c = _Canvas(title, subtitle)
    x0, y0, x1, y1 = _plot_area()
    blo, bhi, bticks = _nice(min(0, min(_clean(bar_values) or [0])),
                             max(_clean(bar_values) or [1]))
    _y_axis(c, blo, bhi, bticks, suffix=bar_suffix)
    n = len(labels)
    step = (x1 - x0) / n
    bw = step * 0.54
    for i, v in enumerate(bar_values):
        if v is None:
            continue
        cx = x0 + step * (i + 0.5)
        yv = y1 - (v - blo) / (bhi - blo) * (y1 - y0)
        y_top = min(yv, y1 - (0 - blo) / (bhi - blo) * (y1 - y0))
        h = abs(yv - (y1 - (0 - blo) / (bhi - blo) * (y1 - y0)))
        c.add(f'<rect x="{cx-bw/2:.1f}" y="{y_top:.1f}" width="{bw:.1f}" height="{max(0.5,h):.1f}" fill="{NAVY}" opacity="0.88"/>')
        if value_labels:
            c.add(f'<text x="{cx:.1f}" y="{y_top-4:.1f}" text-anchor="middle" class="val">{_fmt(v, suffix=bar_suffix)}</text>')
    # línea
    lc = _clean(line_values)
    if lc:
        llo, lhi, _ = _nice(min(0, min(lc)), max(lc))
        pts = []
        for i, v in enumerate(line_values):
            if v is None:
                continue
            cx = x0 + step * (i + 0.5)
            ly = y1 - (v - llo) / (lhi - llo) * (y1 - y0)
            pts.append(f"{cx:.1f},{ly:.1f}")
            c.add(f'<circle cx="{cx:.1f}" cy="{ly:.1f}" r="2.6" fill="{GOLD}"/>')
        if len(pts) > 1:
            c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{GOLD}" stroke-width="2"/>')
        for i, v in enumerate(line_values):
            if v is None:
                continue
            cx = x0 + step * (i + 0.5)
            ly = y1 - (v - llo) / (lhi - llo) * (y1 - y0)
            c.add(f'<text x="{cx:.1f}" y="{ly-6:.1f}" text-anchor="middle" class="val" fill="{GOLD}">{_fmt(v, pct=line_pct)}</text>')
    _x_labels(c, labels, band=True)
    legend = []
    if bar_name:
        legend.append((bar_name, NAVY))
    if line_name:
        legend.append((line_name, GOLD))
    return c.render(legend or None)


def multi_line(labels, series: dict, *, title="", pct=True, subtitle="", suffix=""):
    """Varias líneas sobre el mismo eje. series = {nombre: [valores]}."""
    c = _Canvas(title, subtitle)
    x0, y0, x1, y1 = _plot_area()
    allv = _clean([v for s in series.values() for v in s])
    lo, hi, ticks = _nice(min(allv or [0]), max(allv or [1]))
    _y_axis(c, lo, hi, ticks, pct=pct, suffix=suffix)
    n = len(labels)
    step = (x1 - x0) / max(1, n - 1)
    legend = []
    for idx, (name, vals) in enumerate(series.items()):
        color = SERIES[idx % len(SERIES)]
        legend.append((name, color))
        pts = []
        for i, v in enumerate(vals):
            if v is None:
                continue
            cx = x0 + step * i
            cy = y1 - (v - lo) / (hi - lo) * (y1 - y0)
            pts.append(f"{cx:.1f},{cy:.1f}")
            c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.4" fill="{color}"/>')
        if len(pts) > 1:
            c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="2"/>')
    _x_labels(c, labels, band=False)
    return c.render(legend)


def roic_wacc(labels, roic, wacc, *, title="ROIC vs WACC", subtitle=""):
    c = _Canvas(title, subtitle)
    x0, y0, x1, y1 = _plot_area()
    allv = _clean(list(roic) + list(wacc))
    lo, hi, ticks = _nice(min(0, min(allv or [0])), max(allv or [1]))
    _y_axis(c, lo, hi, ticks, pct=True)
    n = len(labels)
    step = (x1 - x0) / n
    bw = step * 0.5
    for i, v in enumerate(roic):
        if v is None:
            continue
        cx = x0 + step * (i + 0.5)
        yv = y1 - (v - lo) / (hi - lo) * (y1 - y0)
        y_base = y1 - (0 - lo) / (hi - lo) * (y1 - y0)
        col = POS if (wacc[i] is not None and v >= wacc[i]) else NEG
        c.add(f'<rect x="{cx-bw/2:.1f}" y="{min(yv,y_base):.1f}" width="{bw:.1f}" height="{abs(yv-y_base):.1f}" fill="{col}" opacity="0.82"/>')
        c.add(f'<text x="{cx:.1f}" y="{min(yv,y_base)-4:.1f}" text-anchor="middle" class="val">{_fmt(v, pct=True)}</text>')
    pts = []
    for i, v in enumerate(wacc):
        if v is None:
            continue
        cx = x0 + step * (i + 0.5)
        cy = y1 - (v - lo) / (hi - lo) * (y1 - y0)
        pts.append(f"{cx:.1f},{cy:.1f}")
    if len(pts) > 1:
        c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{NAVY}" stroke-width="2" stroke-dasharray="4 3"/>')
    _x_labels(c, labels, band=True)
    return c.render([("ROIC ≥ WACC", POS), ("ROIC < WACC", NEG), ("WACC", NAVY)])


def stacked_bars(labels, segments: list[dict], *, title="", subtitle="", suffix=""):
    """segments = [{'label':..., 'values':[...]}, ...] (todos ≥ 0)."""
    c = _Canvas(title, subtitle)
    x0, y0, x1, y1 = _plot_area()
    totals = []
    for i in range(len(labels)):
        totals.append(sum((s["values"][i] or 0) for s in segments))
    lo, hi, ticks = _nice(0, max(totals or [1]))
    _y_axis(c, lo, hi, ticks, suffix=suffix)
    n = len(labels)
    step = (x1 - x0) / n
    bw = step * 0.56
    legend = []
    for i in range(n):
        cx = x0 + step * (i + 0.5)
        acc = 0.0
        for idx, s in enumerate(segments):
            v = s["values"][i] or 0
            if v == 0:
                continue
            color = SERIES[idx % len(SERIES)]
            y_bot = y1 - (acc - lo) / (hi - lo) * (y1 - y0)
            y_top = y1 - (acc + v - lo) / (hi - lo) * (y1 - y0)
            c.add(f'<rect x="{cx-bw/2:.1f}" y="{y_top:.1f}" width="{bw:.1f}" height="{abs(y_bot-y_top):.1f}" fill="{color}" opacity="0.9"/>')
            acc += v
    for idx, s in enumerate(segments):
        legend.append((s["label"], SERIES[idx % len(SERIES)]))
    _x_labels(c, labels, band=True)
    return c.render(legend)


def peer_bars(names, values, *, title="", subtitle="", suffix="x", highlight_idx=None):
    """Barras verticales para comparar un múltiplo entre peers."""
    c = _Canvas(title, subtitle)
    x0, y0, x1, y1 = _plot_area()
    vc = _clean(values)
    lo, hi, ticks = _nice(0, max(vc or [1]))
    _y_axis(c, lo, hi, ticks, suffix=suffix)
    n = len(names)
    step = (x1 - x0) / n
    bw = step * 0.5
    for i, v in enumerate(values):
        if v is None:
            continue
        cx = x0 + step * (i + 0.5)
        yv = y1 - (v - lo) / (hi - lo) * (y1 - y0)
        col = GOLD if (highlight_idx is not None and i in (highlight_idx if isinstance(highlight_idx, (list, tuple, set)) else [highlight_idx])) else STEEL
        c.add(f'<rect x="{cx-bw/2:.1f}" y="{yv:.1f}" width="{bw:.1f}" height="{y1-yv:.1f}" fill="{col}" opacity="0.9"/>')
        c.add(f'<text x="{cx:.1f}" y="{yv-4:.1f}" text-anchor="middle" class="val">{_fmt(v, suffix=suffix)}</text>')
    xs = _x_labels(c, [str(x)[:16] for x in names], band=True)
    return c.render()


def football_field(rows: list[dict], marker: float | None = None, *,
                   title="Valuation summary", marker_label="Current price",
                   subtitle="Per share, valuation currency"):
    """rows = [{'label':..., 'low':..., 'high':...}, ...]; marker = precio actual."""
    c = _Canvas(title, subtitle)
    left = 200
    x0, x1 = left, W - PAD_R
    y0, y1 = PAD_T + 6, H - PAD_B
    lows = [r["low"] for r in rows] + ([marker] if marker is not None else [])
    highs = [r["high"] for r in rows] + ([marker] if marker is not None else [])
    lo, hi, ticks = _nice(min(lows), max(highs))
    for tk in ticks:
        x = x0 + (tk - lo) / (hi - lo) * (x1 - x0)
        c.add(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        c.add(f'<text x="{x:.1f}" y="{y1+14:.1f}" text-anchor="middle" class="ax">{_fmt(tk)}</text>')
    n = len(rows)
    band = (y1 - y0) / max(1, n)
    for i, r in enumerate(rows):
        cy = y0 + band * (i + 0.5)
        xa = x0 + (r["low"] - lo) / (hi - lo) * (x1 - x0)
        xb = x0 + (r["high"] - lo) / (hi - lo) * (x1 - x0)
        c.add(f'<text x="{left-10}" y="{cy+3:.1f}" text-anchor="end" class="ax">{_esc(r["label"])}</text>')
        c.add(f'<rect x="{xa:.1f}" y="{cy-8:.1f}" width="{max(2,xb-xa):.1f}" height="16" rx="2" fill="{STEEL}" opacity="0.55"/>')
        c.add(f'<text x="{xa-4:.1f}" y="{cy+3:.1f}" text-anchor="end" class="val">{_fmt(r["low"])}</text>')
        c.add(f'<text x="{xb+4:.1f}" y="{cy+3:.1f}" class="val">{_fmt(r["high"])}</text>')
    if marker is not None:
        xm = x0 + (marker - lo) / (hi - lo) * (x1 - x0)
        c.add(f'<line x1="{xm:.1f}" y1="{y0-4}" x2="{xm:.1f}" y2="{y1+4}" stroke="{NEG}" stroke-width="1.6" stroke-dasharray="3 2"/>')
        c.add(f'<text x="{xm:.1f}" y="{y0-8:.1f}" text-anchor="middle" class="val" fill="{NEG}">{_esc(marker_label)} {_fmt(marker)}</text>')
    return c.render()


def scenario_bars(names, values, marker=None, *, title="Scenario values (per share)", subtitle=""):
    c = _Canvas(title, subtitle)
    x0, y0, x1, y1 = _plot_area()
    vc = _clean(list(values) + ([marker] if marker is not None else []))
    lo, hi, ticks = _nice(0, max(vc or [1]))
    _y_axis(c, lo, hi, ticks)
    n = len(names)
    step = (x1 - x0) / n
    bw = step * 0.46
    cols = {"Bear": NEG, "Base": NAVY, "Bull": POS}
    for i, (nm, v) in enumerate(zip(names, values)):
        if v is None:
            continue
        cx = x0 + step * (i + 0.5)
        yv = y1 - (v - lo) / (hi - lo) * (y1 - y0)
        c.add(f'<rect x="{cx-bw/2:.1f}" y="{yv:.1f}" width="{bw:.1f}" height="{y1-yv:.1f}" fill="{cols.get(nm, STEEL)}" opacity="0.88"/>')
        c.add(f'<text x="{cx:.1f}" y="{yv-4:.1f}" text-anchor="middle" class="val">{_fmt(v)}</text>')
    if marker is not None:
        ym = y1 - (marker - lo) / (hi - lo) * (y1 - y0)
        c.add(f'<line x1="{x0}" y1="{ym:.1f}" x2="{x1}" y2="{ym:.1f}" stroke="{NEG}" stroke-width="1.4" stroke-dasharray="3 2"/>')
        c.add(f'<text x="{x1}" y="{ym-4:.1f}" text-anchor="end" class="val" fill="{NEG}">Price {_fmt(marker)}</text>')
    _x_labels(c, names, band=True)
    return c.render()
