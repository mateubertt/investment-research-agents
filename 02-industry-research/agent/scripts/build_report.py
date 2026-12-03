#!/usr/bin/env python3
"""Build the mckinsey-research HTML report from a report.json spec.

Usage:
    python scripts/build_report.py <report.json> <out.html> [--check]

The report is chart-first: every section is one "page" with an action title,
one or two charts, at most three bullets and a verdict against the thesis.
Charts are rendered as inline SVG (no external resources, works offline,
prints to PDF). The JSON schema and the chart catalogue are documented in
references/charts.md. Standard library only.
"""
from __future__ import annotations

import html
import json
import math
import re
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Palette (dataviz reference palette, first three categorical slots, which
# validate all-pairs for CVD in light and dark; everything else is neutral).
# Colours are referenced through CSS variables so dark mode swaps in one place.
# --------------------------------------------------------------------------
COLORS = {
    "focus": "var(--c-focus)",    # the company under study
    "rival": "var(--c-rival)",    # the one rival / threat that matters most
    "third": "var(--c-third)",    # a third named entity, used sparingly
    "gray": "var(--c-gray1)",
    "gray1": "var(--c-gray1)",
    "gray2": "var(--c-gray2)",
    "gray3": "var(--c-gray3)",
    "dark": "var(--c-ink)",
    "pos": "var(--c-pos)",
    "neg": "var(--c-neg)",
    "neutral": "var(--c-gray2)",
}
GRAY_CYCLE = ["gray1", "gray2", "gray3"]
SEQ = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced",
       "#338ced", "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]

W = 640  # svg viewBox width


def esc(s) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def md(s) -> str:
    """Escape, then allow **bold** only."""
    t = esc(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)


def col(c, i=0):
    if not c:
        return COLORS[GRAY_CYCLE[i % 3]]
    return COLORS.get(c, c)


def fmt(v, spec: dict | None = None):
    spec = spec or {}
    if v is None:
        return "n.d."
    dec = spec.get("dec", 0 if abs(v) >= 100 else 1)
    s = f"{abs(v):,.{dec}f}"
    if spec.get("decimal_comma", False):  # default follows the report text: 1,234.5
        s = s.replace(",", " ").replace(".", ",")
    neg = v < 0 and float(s.replace(",", "").replace(" ", "")) != 0
    sign = "−" if neg else ("+" if spec.get("signed") and v > 0 else "")
    return f"{sign}{spec.get('prefix', '')}{s}{spec.get('suffix', '')}"


def tip(text):
    return f' data-tip="{esc(text)}"'


def svg_open(h, label):
    return (f'<svg viewBox="0 0 {W} {h}" role="img" aria-label="{esc(label)}" '
            f'preserveAspectRatio="xMidYMid meet">')


def text(x, y, s, cls="t", anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'


def nice_ticks(lo, hi, n=4):
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=mag * 10)
    start = math.floor(lo / step) * step
    ticks = []
    v = start
    while True:
        ticks.append(round(v, 10))
        if v >= hi - step * 0.001:
            break
        v += step
    return ticks


def rbar(x, y, w, h, fill, extra="", round_end="right"):
    """Bar with 4px rounded data-end anchored to the baseline."""
    w = max(w, 0.0)
    h = max(h, 0.0)
    r = min(4, w / 2, h / 2)
    if r <= 0.5:
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" {extra}/>'
    if round_end == "right":
        d = (f"M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} "
             f"a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z")
    elif round_end == "left":
        d = (f"M{x + w:.1f},{y:.1f} h-{w - r:.1f} a{r},{r} 0 0 0 -{r},{r} v{h - 2 * r:.1f} "
             f"a{r},{r} 0 0 0 {r},{r} h{w - r:.1f} z")
    elif round_end == "top":
        d = (f"M{x:.1f},{y + h:.1f} v-{h - r:.1f} a{r},{r} 0 0 1 {r},-{r} h{w - 2 * r:.1f} "
             f"a{r},{r} 0 0 1 {r},{r} v{h - r:.1f} z")
    else:  # bottom
        d = (f"M{x:.1f},{y:.1f} v{h - r:.1f} a{r},{r} 0 0 0 {r},{r} h{w - 2 * r:.1f} "
             f"a{r},{r} 0 0 0 {r},-{r} v-{h - r:.1f} z")
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def legend(items):
    """items: list of (name, colorkey)."""
    if not items:
        return ""
    out = ['<div class="legend">']
    for name, c in items:
        out.append(f'<span><i style="background:{col(c)}"></i>{esc(name)}</span>')
    out.append("</div>")
    return "".join(out)


# --------------------------------------------------------------------------
# Chart renderers. Each returns (svg_html, legend_items, table_rows, table_head)
# --------------------------------------------------------------------------

def ch_hbar(c):
    items = c["items"]
    f = c.get("fmt", {})
    label_w = c.get("label_width", 150)
    row_h, gap = 26, 10
    top = 6
    h = top + len(items) * (row_h + gap) + (18 if c.get("ref") else 4)
    vals = [i["value"] for i in items if i.get("value") is not None]
    lo, hi = min(0, min(vals)), max(0, max(vals))
    ref = c.get("ref")
    if ref:
        lo, hi = min(lo, ref["value"]), max(hi, ref["value"])
    x0, x1 = label_w + 8, W - 64
    sc = lambda v: x0 + (v - lo) / (hi - lo or 1) * (x1 - x0)
    zero = sc(0)
    out = [svg_open(h, c.get("title", "bar chart"))]
    for k, it in enumerate(items):
        y = top + k * (row_h + gap)
        v = it.get("value")
        fill = col(it.get("color") or ("focus" if it.get("highlight") else "gray1"))
        out.append(text(label_w, y + row_h / 2 + 4, it["label"],
                        "t lab" + (" strong" if it.get("highlight") or it.get("color") == "focus" else ""), "end"))
        if v is None:
            out.append(text(x0 + 4, y + row_h / 2 + 4, it.get("note") or "n.d.", "t muted"))
            continue
        xa, xb = (zero, sc(v)) if v >= 0 else (sc(v), zero)
        tipt = f'{it["label"]}: {fmt(v, f)}' + (f' · {it["note"]}' if it.get("note") else "")
        out.append(rbar(xa, y, xb - xa, row_h, fill, tip(tipt), "right" if v >= 0 else "left"))
        lx = xb + 6 if v >= 0 else zero + 6
        out.append(text(lx, y + row_h / 2 + 4, fmt(v, f) + (f'  {it["note"]}' if it.get("note") and c.get("show_notes") else ""),
                        "t val", "start"))
    if lo < 0:
        out.append(f'<line x1="{zero:.1f}" x2="{zero:.1f}" y1="0" y2="{h}" class="axis"/>')
    if ref:
        rx = sc(ref["value"])
        out.append(f'<line x1="{rx:.1f}" x2="{rx:.1f}" y1="0" y2="{h - 14}" class="ref"/>')
        out.append(text(rx, h - 2, ref.get("label", ""), "t muted small", "middle"))
    out.append("</svg>")
    rows = [[i["label"], fmt(i.get("value"), f), i.get("note", "")] for i in items]
    return "".join(out), [], rows, ["", c.get("value_name", "Valor"), "Nota"]


def ch_grouped_hbar(c):
    """Groups of bars, e.g. TAM / SAM / company per segment."""
    groups, series = c["groups"], c["series"]
    f = c.get("fmt", {})
    label_w = c.get("label_width", 110)
    bh, bgap, ggap = 18, 4, 22
    gh = len(series) * (bh + bgap) - bgap
    h = 8 + len(groups) * (gh + ggap)
    hi = max(v for g in groups for v in g["values"] if v is not None)
    x0, x1 = label_w + 10, W - 150
    sc = lambda v: x0 + v / hi * (x1 - x0)
    out = [svg_open(h, c.get("title", "grouped bars"))]
    rows = []
    for gi, g in enumerate(groups):
        y0 = 8 + gi * (gh + ggap)
        out.append(text(label_w, y0 + gh / 2 + 5, g["label"], "t lab strong", "end"))
        for si, s in enumerate(series):
            v = g["values"][si]
            y = y0 + si * (bh + bgap)
            if v is None:
                continue
            fill = col(s.get("color"), si)
            out.append(rbar(x0, y, sc(v) - x0, bh, fill, tip(f'{g["label"]} · {s["name"]}: {fmt(v, f)}')))
            note = (g.get("notes") or [None] * len(series))[si]
            out.append(text(sc(v) + 6, y + bh / 2 + 4, f'{s["name"]} {fmt(v, f)}' + (f' · {note}' if note else ""), "t val"))
        rows.append([g["label"]] + [fmt(v, f) for v in g["values"]])
    out.append("</svg>")
    leg = [(s["name"], s.get("color") or GRAY_CYCLE[i % 3]) for i, s in enumerate(series)]
    return "".join(out), leg, rows, [""] + [s["name"] for s in series]


def _yaxis(out, ticks, sy, xl, xr, f, show=True):
    for t in ticks:
        y = sy(t)
        out.append(f'<line x1="{xl}" x2="{xr}" y1="{y:.1f}" y2="{y:.1f}" class="{"axis" if t == 0 else "grid"}"/>')
        if show:
            out.append(text(xl - 6, y + 4, fmt(t, {**f, "dec": f.get("tick_dec", 0)}), "t muted small", "end"))


def ch_columns(c):
    xs, series = c["x"], c["series"]
    f = c.get("fmt", {})
    stacked = c.get("stacked", False)
    h = c.get("height", 260)
    top, bottom, left, right = 24, 28, 44, 12
    if stacked:
        tot = [sum((s["values"][i] or 0) for s in series) for i in range(len(xs))]
        hi, lo = max(tot), min(0, min(tot))
    else:
        allv = [v for s in series for v in s["values"] if v is not None]
        hi, lo = max(0, max(allv)), min(0, min(allv))
    ticks = nice_ticks(lo, hi, 4)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    sy = lambda v: top + (hi - v) / (hi - lo or 1) * (h - top - bottom)
    out = [svg_open(h, c.get("title", "columns"))]
    _yaxis(out, ticks, sy, left, W - right, f)
    n = len(xs)
    slot = (W - left - right) / n
    groups = 1 if stacked else len(series)
    bw = min(42, slot * 0.7 / groups)
    labels_mode = c.get("labels", "ends")
    for i, xl in enumerate(xs):
        cx = left + slot * (i + 0.5)
        out.append(text(cx, h - 8, xl, "t muted small", "middle"))
        base = 0.0
        for si, s in enumerate(series):
            v = s["values"][i]
            if v is None:
                continue
            fill = col(s.get("colors", [None] * n)[i] if s.get("colors") else s.get("color"), si)
            if stacked:
                y1, y2 = sy(base + v), sy(base)
                x = cx - bw / 2
                last = si == len(series) - 1
                out.append(rbar(x, y1 + (1 if base else 0), bw, y2 - y1 - (1 if base else 0), fill,
                                tip(f'{xl} · {s["name"]}: {fmt(v, f)}'), "top" if last else "none"))
                base += v
            else:
                x = cx - bw * groups / 2 + si * bw + 1
                y1, y2 = (sy(v), sy(0)) if v >= 0 else (sy(0), sy(v))
                out.append(rbar(x, y1, bw - 2, y2 - y1, fill, tip(f'{xl} · {s["name"]}: {fmt(v, f)}'),
                                "top" if v >= 0 else "bottom"))
                show = (labels_mode == "all" or (labels_mode == "ends" and i in (0, n - 1))
                        or (isinstance(labels_mode, list) and i in labels_mode))
                if show and len(series) == 1:
                    out.append(text(cx, (y1 - 5) if v >= 0 else (y2 + 13), fmt(v, f), "t val small", "middle"))
        if stacked:
            show = (labels_mode == "all" or (labels_mode == "ends" and i in (0, n - 1))
                    or (isinstance(labels_mode, list) and i in labels_mode))
            if show:
                out.append(text(cx, sy(base) - 5, fmt(base, f), "t val small", "middle"))
    for a in c.get("annotations", []):
        cx = left + slot * (a["x"] + 0.5)
        out.append(text(cx, 12, a["text"], "t muted small", "middle"))
    out.append("</svg>")
    leg = [(s["name"], s.get("color") or GRAY_CYCLE[i % 3]) for i, s in enumerate(series)] if len(series) > 1 else []
    rows = [[xl] + [fmt(s["values"][i], f) for s in series] for i, xl in enumerate(xs)]
    return "".join(out), leg, rows, [""] + [s["name"] for s in series]


def ch_line(c):
    xs, series = c["x"], c["series"]
    f = c.get("fmt", {})
    h = c.get("height", 240)
    top, bottom, left, right = 18, 28, 44, 120
    allv = [v for s in series for v in s["values"] if v is not None]
    lo = c.get("y_min", min(allv))
    hi = c.get("y_max", max(allv))
    ticks = nice_ticks(lo, hi, 4)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    sy = lambda v: top + (hi - v) / (hi - lo or 1) * (h - top - bottom)
    n = len(xs)
    sx = lambda i: left + 8 + i * (W - left - right - 16) / max(n - 1, 1)
    out = [svg_open(h, c.get("title", "line"))]
    _yaxis(out, ticks, sy, left, W - right + 8, f)
    every = max(1, math.ceil(n / 10))
    for i, xl in enumerate(xs):
        if i % every == 0 or i == n - 1:
            out.append(text(sx(i), h - 8, xl, "t muted small", "middle"))
    for b in c.get("bands", []):
        xa, xb = sx(b["from"]), sx(b["to"])
        out.append(f'<rect x="{xa:.1f}" y="{top}" width="{xb - xa:.1f}" height="{h - top - bottom}" class="band"/>')
        out.append(text((xa + xb) / 2, top + 12, b.get("label", ""), "t muted small", "middle"))
    for si, s in enumerate(series):
        colr = col(s.get("color"), si)
        pts = [(sx(i), sy(v)) for i, v in enumerate(s["values"]) if v is not None]
        d = " ".join(f"{'M' if k == 0 else 'L'}{x:.1f},{y:.1f}" for k, (x, y) in enumerate(pts))
        out.append(f'<path d="{d}" fill="none" stroke="{colr}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>')
        for i, v in enumerate(s["values"]):
            if v is None:
                continue
            out.append(f'<circle cx="{sx(i):.1f}" cy="{sy(v):.1f}" r="9" fill="transparent"{tip(f"{xs[i]} · {s["name"]}: {fmt(v, f)}")}/>')
        li = max(i for i, v in enumerate(s["values"]) if v is not None)
        lv = s["values"][li]
        out.append(f'<circle cx="{sx(li):.1f}" cy="{sy(lv):.1f}" r="4" fill="{colr}" class="ring"/>')
        dy = s.get("label_dy", 0)
        out.append(text(sx(li) + 9, sy(lv) + 4 + dy, f'{s["name"]} {fmt(lv, f)}', "t val small"))
        fi = min(i for i, v in enumerate(s["values"]) if v is not None)
        if c.get("label_start", True) and fi != li:
            fv = s["values"][fi]
            out.append(text(sx(fi), sy(fv) - 8, fmt(fv, f), "t muted small", "middle"))
    out.append("</svg>")
    leg = [(s["name"], s.get("color") or GRAY_CYCLE[i % 3]) for i, s in enumerate(series)] if len(series) > 1 else []
    rows = [[xl] + [fmt(s["values"][i], f) for s in series] for i, xl in enumerate(xs)]
    return "".join(out), leg, rows, [""] + [s["name"] for s in series]


def ch_stacked100(c):
    rows_in = c["rows"]
    f = c.get("fmt", {"dec": 0, "suffix": "%"})
    label_w = c.get("label_width", 120)
    bh, gap = 34, 16
    h = 6 + len(rows_in) * (bh + gap)
    x0, x1 = label_w + 10, W - 8
    out = [svg_open(h, c.get("title", "100% stacked bars"))]
    leg, seen = [], set()
    trows = []
    for ri, r in enumerate(rows_in):
        y = 6 + ri * (bh + gap)
        out.append(text(label_w, y + bh / 2 + 4, r["label"], "t lab strong", "end"))
        tot = sum(s["value"] for s in r["segments"]) or 1
        x = x0
        for si, s in enumerate(r["segments"]):
            w = s["value"] / tot * (x1 - x0)
            fill = col(s.get("color"), si)
            gapw = 2 if si < len(r["segments"]) - 1 else 0
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{max(w - gapw, 0):.1f}" height="{bh}" fill="{fill}" rx="2"'
                       f'{tip(f"{r["label"]} · {s["name"]}: {fmt(s["value"], f)}")}/>')
            cls = "t inbar" + (" onlight" if (s.get("color") or "").startswith("gray") or not s.get("color") else "")
            lab = f'{s.get("short", s["name"])} {fmt(s["value"], f)}'
            if w > len(lab) * 6.4 + 8:
                out.append(text(x + w / 2 - 1, y + bh / 2 + 4, lab, cls, "middle"))
            elif w > len(fmt(s["value"], f)) * 6.4 + 6:
                out.append(text(x + w / 2 - 1, y + bh / 2 + 4, fmt(s["value"], f), cls, "middle"))
            x += w
            if s["name"] not in seen:
                seen.add(s["name"])
                leg.append((s["name"], s.get("color") or GRAY_CYCLE[si % 3]))
        trows.append([r["label"]] + [f'{s["name"]} {fmt(s["value"], f)}' for s in r["segments"]])
    out.append("</svg>")
    return "".join(out), leg, trows, None


def ch_dumbbell(c):
    rows_in = c["rows"]
    f = c.get("fmt", {"dec": 0, "suffix": "%"})
    label_w = c.get("label_width", 120)
    rh = 28
    h = 26 + len(rows_in) * rh
    allv = [v for r in rows_in for v in (r["from"], r["to"])]
    lo, hi = c.get("min", 0), c.get("max", max(allv) * 1.1)
    x0, x1 = label_w + 14, W - 70
    sc = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    out = [svg_open(h, c.get("title", "dumbbell"))]
    out.append(text(x0, 12, f'○ {c.get("from_label", "antes")}   ● {c.get("to_label", "ahora")}', "t muted small"))
    for ri, r in enumerate(rows_in):
        y = 26 + ri * rh + rh / 2
        colr = col(r.get("color") or "gray1")
        out.append(text(label_w, y + 4, r["label"], "t lab" + (" strong" if r.get("color") == "focus" else ""), "end"))
        out.append(f'<line x1="{sc(r["from"]):.1f}" x2="{sc(r["to"]):.1f}" y1="{y}" y2="{y}" stroke="{colr}" stroke-width="2"/>')
        out.append(f'<circle cx="{sc(r["from"]):.1f}" cy="{y}" r="5" class="hollow" stroke="{colr}"'
                   f'{tip(f"{r["label"]} {c.get("from_label", "")}: {fmt(r["from"], f)}")}/>')
        out.append(f'<circle cx="{sc(r["to"]):.1f}" cy="{y}" r="5.5" fill="{colr}" class="ring"'
                   f'{tip(f"{r["label"]} {c.get("to_label", "")}: {fmt(r["to"], f)}")}/>')
        d = r["to"] - r["from"]
        out.append(text(max(sc(r["to"]), sc(r["from"])) + 10, y + 4,
                        f'{fmt(r["to"], f)} ({fmt(d, {"dec": f.get("dec", 0), "signed": True, "suffix": c.get("delta_suffix", " pp")})})',
                        "t val small"))
    out.append("</svg>")
    trows = [[r["label"], fmt(r["from"], f), fmt(r["to"], f)] for r in rows_in]
    return "".join(out), [], trows, ["", c.get("from_label", "antes"), c.get("to_label", "ahora")]


def ch_scatter(c):
    pts = c["points"]
    fx, fy = c.get("fmt_x", {}), c.get("fmt_y", {})
    h = c.get("height", 300)
    top, bottom, left, right = 30, 40, 48, 20
    xs = [p["x"] for p in pts]
    ys = [p["y"] for p in pts]
    xlo, xhi = c.get("x_min", min(xs)), c.get("x_max", max(xs))
    ylo, yhi = c.get("y_min", min(ys)), c.get("y_max", max(ys))
    xt, yt = nice_ticks(xlo, xhi, c.get("x_ticks", 5)), nice_ticks(ylo, yhi, c.get("y_ticks", 4))
    xlo, xhi, ylo, yhi = min(xlo, xt[0]), max(xhi, xt[-1]), min(ylo, yt[0]), max(yhi, yt[-1])
    sx = lambda v: left + (v - xlo) / (xhi - xlo or 1) * (W - left - right)
    sy = lambda v: top + (yhi - v) / (yhi - ylo or 1) * (h - top - bottom)
    out = [svg_open(h, c.get("title", "scatter"))]
    _yaxis(out, yt, sy, left, W - right, fy)
    for t in xt:
        out.append(text(sx(t), h - bottom + 16, fmt(t, {**fx, "dec": fx.get("tick_dec", 0)}), "t muted small", "middle"))
    out.append(text((left + W - right) / 2, h - 4, c.get("x_title", ""), "t muted small", "middle"))
    out.append(text(left - 40, 12, c.get("y_title", ""), "t muted small"))
    for key, axis in (("x_ref", "x"), ("y_ref", "y")):
        if c.get(key) is not None:
            if axis == "x":
                rx = sx(c[key])
                out.append(f'<line x1="{rx:.1f}" x2="{rx:.1f}" y1="{top}" y2="{h - bottom}" class="ref"/>')
            else:
                ry = sy(c[key])
                out.append(f'<line x1="{left}" x2="{W - right}" y1="{ry:.1f}" y2="{ry:.1f}" class="ref"/>')
    smax = max((p.get("size") or 1) for p in pts)
    for p in sorted(pts, key=lambda p: -(p.get("size") or 1)):
        r = 6 + 18 * math.sqrt((p.get("size") or 1) / smax) if c.get("sized", True) else 7
        colr = col(p.get("color") or "gray1")
        tipt = f'{p["label"]}: {c.get("x_name", "x")} {fmt(p["x"], fx)}, {c.get("y_name", "y")} {fmt(p["y"], fy)}' + (
            f', {p["size_label"]}' if p.get("size_label") else "")
        out.append(f'<circle cx="{sx(p["x"]):.1f}" cy="{sy(p["y"]):.1f}" r="{r:.1f}" fill="{colr}" fill-opacity="0.85" class="ring"{tip(tipt)}/>')
        anchor = p.get("anchor", "start")
        dx = p.get("dx", (r + 4) if anchor == "start" else -(r + 4) if anchor == "end" else 0)
        dy = p.get("dy", 4 if anchor != "middle" else -(r + 5))
        out.append(text(sx(p["x"]) + dx, sy(p["y"]) + dy, p["label"],
                        "t lab small" + (" strong" if p.get("color") == "focus" else ""), anchor))
    out.append("</svg>")
    trows = [[p["label"], fmt(p["x"], fx), fmt(p["y"], fy), p.get("size_label", "")] for p in pts]
    return "".join(out), [], trows, ["", c.get("x_name", "x"), c.get("y_name", "y"), c.get("size_name", "tamaño")]


def ch_heatmap(c):
    rows_in, cols_in, vals = c["rows"], c["cols"], c["values"]
    lo, hi = c.get("min", 1), c.get("max", 10)
    label_w = c.get("label_width", 170)
    ch = 34
    h = 30 + len(rows_in) * ch + 6
    cw = (W - label_w - 12) / len(cols_in)
    out = [svg_open(h, c.get("title", "heatmap"))]
    for j, cn in enumerate(cols_in):
        out.append(text(label_w + 8 + cw * (j + 0.5), 18, cn, "t lab strong", "middle"))
    for i, rn in enumerate(rows_in):
        y = 30 + i * ch
        out.append(text(label_w, y + ch / 2 + 4, rn, "t lab", "end"))
        for j in range(len(cols_in)):
            v = vals[i][j]
            k = int(round((v - lo) / (hi - lo or 1) * (len(SEQ) - 1)))
            k = max(0, min(len(SEQ) - 1, k))
            x = label_w + 8 + j * cw
            out.append(f'<rect x="{x + 1:.1f}" y="{y + 1}" width="{cw - 2:.1f}" height="{ch - 2}" rx="3" fill="{SEQ[k]}"'
                       f'{tip(f"{rn} · {cols_in[j]}: {v}/{hi}")}/>')
            note = (c.get("notes") or [[None] * len(cols_in)] * len(rows_in))[i][j]
            label = f"{v}" + (f" · {note}" if note else "")
            out.append(text(x + cw / 2, y + ch / 2 + 4, label, "t cell" + (" inv" if k >= 7 else ""), "middle"))
    out.append("</svg>")
    if c.get("scale_label"):
        c["note"] = (c["scale_label"] + (" " + c["note"] if c.get("note") else ""))
    trows = [[rn] + [str(v) for v in vals[i]] for i, rn in enumerate(rows_in)]
    return "".join(out), [], trows, [""] + cols_in


def ch_waterfall(c):
    steps = c["steps"]
    f = c.get("fmt", {})
    h = c.get("height", 260)
    top, bottom, left, right = 22, 40, 12, 12
    run, bars = 0.0, []
    for s in steps:
        if s.get("kind") == "total":
            bars.append((0, s["value"], s))
            run = s["value"]
        else:
            bars.append((run, run + s["value"], s))
            run += s["value"]
    hi = max(max(a, b) for a, b, _ in bars)
    lo = min(0, min(min(a, b) for a, b, _ in bars))
    sy = lambda v: top + (hi - v) / (hi - lo or 1) * (h - top - bottom)
    n = len(steps)
    slot = (W - left - right) / n
    bw = min(54, slot * 0.62)
    out = [svg_open(h, c.get("title", "waterfall"))]
    out.append(f'<line x1="{left}" x2="{W - right}" y1="{sy(0):.1f}" y2="{sy(0):.1f}" class="axis"/>')
    for i, (a, b, s) in enumerate(bars):
        cx = left + slot * (i + 0.5)
        y1, y2 = sy(max(a, b)), sy(min(a, b))
        fill = col(s.get("color") or ("gray2" if s.get("kind") != "total" else "gray1"))
        out.append(f'<rect x="{cx - bw / 2:.1f}" y="{y1:.1f}" width="{bw:.1f}" height="{max(y2 - y1, 1):.1f}" rx="3" fill="{fill}"'
                   f'{tip(f"{s["label"]}: {fmt(s["value"], f)}")}/>')
        val = fmt(s["value"], {**f, "signed": s.get("kind") != "total"})
        out.append(text(cx, y1 - 5, val, "t val small", "middle"))
        for li, part in enumerate(str(s["label"]).split("\n")):
            out.append(text(cx, h - bottom + 15 + li * 12, part, "t muted small", "middle"))
        if i < n - 1:
            nxt = b if s.get("kind") != "total" else s["value"]
            out.append(f'<line x1="{cx + bw / 2:.1f}" x2="{cx + slot - bw / 2:.1f}" y1="{sy(nxt):.1f}" y2="{sy(nxt):.1f}" class="grid"/>')
    out.append("</svg>")
    trows = [[s["label"].replace("\n", " "), fmt(s["value"], f)] for s in steps]
    return "".join(out), [], trows, ["", c.get("value_name", "Valor")]


def ch_matrix(c):
    """2x2-style bubble matrix (trends: timing x impact; risks: probability x impact)."""
    pts = c["points"]
    h = c.get("height", 320)
    top, bottom, left, right = 20, 52, 36, 14
    xlo, xhi = c.get("x_range", [0, 10])
    ylo, yhi = c.get("y_range", [0, 10])
    sx = lambda v: left + (v - xlo) / (xhi - xlo) * (W - left - right)
    sy = lambda v: top + (yhi - v) / (yhi - ylo) * (h - top - bottom)
    out = [svg_open(h, c.get("title", "matrix"))]
    out.append(f'<rect x="{left}" y="{top}" width="{W - left - right}" height="{h - top - bottom}" class="frame"/>')
    mx, my = c.get("x_mid", (xlo + xhi) / 2), c.get("y_mid", (ylo + yhi) / 2)
    out.append(f'<line x1="{sx(mx):.1f}" x2="{sx(mx):.1f}" y1="{top}" y2="{h - bottom}" class="grid"/>')
    out.append(f'<line x1="{left}" x2="{W - right}" y1="{sy(my):.1f}" y2="{sy(my):.1f}" class="grid"/>')
    q = c.get("quadrants", {})
    if q.get("tl"):
        out.append(text(left + 8, top + 16, q["tl"], "t quad"))
    if q.get("tr"):
        out.append(text(W - right - 8, top + 16, q["tr"], "t quad", "end"))
    if q.get("bl"):
        out.append(text(left + 8, h - bottom - 8, q["bl"], "t quad"))
    if q.get("br"):
        out.append(text(W - right - 8, h - bottom - 8, q["br"], "t quad", "end"))
    xa = c.get("x_axis", {})
    ya = c.get("y_axis", {})
    out.append(text(left, h - bottom + 16, xa.get("low", ""), "t muted small"))
    out.append(text(W - right, h - bottom + 16, xa.get("high", ""), "t muted small", "end"))
    out.append(text((left + W - right) / 2, h - 8, xa.get("title", ""), "t muted small strong", "middle"))
    if ya.get("high"):
        out.append(text(left, top - 5, f'↑ {ya["high"]}', "t muted small", "start"))
    out.append(f'<text x="14" y="{(top + h - bottom) / 2:.1f}" class="t muted small strong" text-anchor="middle" '
               f'transform="rotate(-90 14 {(top + h - bottom) / 2:.1f})">{esc(ya.get("title", ""))}</text>')
    if ya.get("low"):
        out.append(text(left, h - bottom + 29, f'↓ {ya["low"]}', "t muted small"))
    for p in pts:
        r = p.get("r", 8)
        colr = col(p.get("color") or {"pos": "pos", "neg": "neg", "mixed": "gray1"}.get(p.get("kind"), "gray1"))
        out.append(f'<circle cx="{sx(p["x"]):.1f}" cy="{sy(p["y"]):.1f}" r="{r}" fill="{colr}" class="ring"'
                   f'{tip(p.get("tip") or p["label"])}/>')
        anchor = p.get("anchor", "start")
        dx = p.get("dx", (r + 4) if anchor == "start" else -(r + 4) if anchor == "end" else 0)
        dy = p.get("dy", 4)
        out.append(text(sx(p["x"]) + dx, sy(p["y"]) + dy, p["label"], "t lab small", anchor))
    out.append("</svg>")
    leg = c.get("legend", [])
    leg = [(l[0], l[1]) for l in leg]
    trows = [[p["label"], str(p["x"]), str(p["y"]), p.get("tip", "")] for p in pts]
    return "".join(out), leg, trows, ["", xa.get("title", "x"), ya.get("title", "y"), "Detalle"]


CHARTS = {
    "hbar": ch_hbar, "grouped_hbar": ch_grouped_hbar, "columns": ch_columns, "line": ch_line,
    "stacked100": ch_stacked100, "dumbbell": ch_dumbbell, "scatter": ch_scatter,
    "heatmap": ch_heatmap, "waterfall": ch_waterfall, "matrix": ch_matrix,
}


# --------------------------------------------------------------------------
# HTML blocks (non-chart visuals)
# --------------------------------------------------------------------------

VERDICTS = {
    "supports": ("▲", "Refuerza la tesis", "v-sup"),
    "nuances": ("◆", "Matiza la tesis", "v-nua"),
    "challenges": ("▼", "Debilita la tesis", "v-cha"),
    "neutral": ("●", "Neutral", "v-neu"),
}
STATUS = {
    "ok": ("✓", "Cumple", "s-ok"),
    "miss": ("✗", "No cumple", "s-miss"),
    "watch": ("!", "Vigilar", "s-watch"),
    "pending": ("…", "Pendiente", "s-pend"),
}


def verdict_chip(v, label=None):
    icon, default, cls = VERDICTS.get(v, VERDICTS["neutral"])
    return f'<span class="chip {cls}">{icon} {esc(label or default)}</span>'


def status_chip(s):
    icon, label, cls = STATUS.get(s, STATUS["pending"])
    return f'<span class="chip {cls}">{icon} {label}</span>'


def blk_kpis(b):
    out = ['<div class="kpis">']
    for k in b["items"]:
        delta = f'<div class="kd {esc(k.get("trend", ""))}">{esc(k["delta"])}</div>' if k.get("delta") else ""
        out.append(f'<div class="kpi"><div class="kl">{esc(k["label"])}</div><div class="kv">{esc(k["value"])}</div>{delta}</div>')
    out.append("</div>")
    return "".join(out)


def blk_checks(b):
    out = [f'<div class="blk-title">{esc(b.get("title", ""))}</div>' if b.get("title") else "",
           '<table class="checks"><thead><tr>']
    heads = b.get("head", ["Condición", "Umbral", "Dato", "Estado"])
    out += [f"<th>{esc(hh)}</th>" for hh in heads]
    out.append("</tr></thead><tbody>")
    for r in b["rows"]:
        out.append(f'<tr><td>{md(r["item"])}</td><td>{esc(r.get("target", ""))}</td>'
                   f'<td class="num">{esc(r.get("actual", ""))}</td><td>{status_chip(r.get("status"))}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def blk_scorecard(b):
    out = [f'<div class="blk-title">{esc(b.get("title", ""))}</div>' if b.get("title") else "",
           '<table class="score"><tbody>']
    for r in b["rows"]:
        link = f'<a href="#{esc(r["anchor"])}">{esc(r["label"])}</a>' if r.get("anchor") else esc(r["label"])
        out.append(f'<tr><td class="sl">{link}</td><td>{md(r["text"])}</td><td class="scv">{verdict_chip(r.get("verdict"))}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def blk_scenarios(b):
    out = ['<div class="scen">']
    for s in b["items"]:
        cls = {"bull": "sc-bull", "base": "sc-base", "bear": "sc-bear"}.get(s.get("kind"), "")
        rows = "".join(f'<tr><td>{esc(k)}</td><td>{md(v)}</td></tr>' for k, v in s.get("metrics", []))
        sig = "".join(f"<li>{md(x)}</li>" for x in s.get("signposts", []))
        out.append(f'<div class="sc {cls}"><div class="sch"><span>{esc(s["name"])}</span>'
                   f'<span class="prob">{esc(s.get("prob", ""))}</span></div>'
                   f'<div class="pbar"><i style="width:{esc(s.get("prob", "0").strip("%"))}%"></i></div>'
                   f'<p>{md(s.get("story", ""))}</p><table>{rows}</table>'
                   + (f'<div class="sig">Señales</div><ul>{sig}</ul>' if sig else "") + "</div>")
    out.append("</div>")
    return "".join(out)


def blk_debates(b):
    out = [f'<div class="blk-title">{esc(b.get("title", ""))}</div>' if b.get("title") else "", '<div class="debates">']
    for d in b["items"]:
        lean = max(0, min(100, d.get("lean", 50)))  # 0 = bear, 100 = bull
        out.append(
            f'<div class="deb"><div class="dq">{md(d["question"])}</div>'
            f'<div class="dsides"><div class="bear"><b>Bajista:</b> {md(d["bear"])}</div>'
            f'<div class="bull"><b>Alcista:</b> {md(d["bull"])}</div></div>'
            f'<div class="lean"><span>Bajista</span><div class="track"><i style="left:{lean}%"></i></div><span>Alcista</span></div>'
            f'<div class="dv">{md(d.get("evidence", ""))}</div></div>')
    out.append("</div>")
    return "".join(out)


def blk_table(b):
    out = [f'<div class="blk-title">{esc(b.get("title", ""))}</div>' if b.get("title") else "",
           '<table class="plain"><thead><tr>']
    out += [f"<th>{esc(hh)}</th>" for hh in b["head"]]
    out.append("</tr></thead><tbody>")
    hl = set(b.get("highlight_rows", []))
    for i, r in enumerate(b["rows"]):
        out.append(f'<tr class="{"hl" if i in hl else ""}">' + "".join(
            f'<td class="{"num" if j and len(str(cell)) <= 18 and re.match(r"^[-+−~<>≥≤]?[\d.,]", str(cell)) else ""}">{md(cell)}</td>'
            for j, cell in enumerate(r)) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def blk_moats(b):
    """Moat scorecard with 5-dot strength rating."""
    out = [f'<div class="blk-title">{esc(b.get("title", ""))}</div>' if b.get("title") else "",
           '<table class="moats"><tbody>']
    for r in b["rows"]:
        dots = "".join(f'<i class="{"on" if k < r["score"] else ""}"></i>' for k in range(5))
        trend = {"up": "↑", "down": "↓", "flat": "→"}.get(r.get("trend"), "")
        out.append(f'<tr><td class="ml">{esc(r["label"])}</td><td class="dots" title="{r["score"]}/5">{dots}'
                   f'<span class="tr">{trend}</span></td><td>{md(r.get("note", ""))}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def blk_text(b):
    out = []
    if b.get("heading"):
        out.append(f'<h3>{md(b["heading"])}</h3>')
    for para in b.get("paragraphs", []):
        if isinstance(para, list):
            out.append("<ul>" + "".join(f"<li>{md(x)}</li>" for x in para) + "</ul>")
        else:
            out.append(f"<p>{md(para)}</p>")
    return f'<div class="txt">{"".join(out)}</div>'


def blk_callout(b):
    kind = b.get("kind", "info")
    return (f'<div class="callout {esc(kind)}">' + (f'<div class="ct">{md(b["title"])}</div>' if b.get("title") else "")
            + "".join(f"<p>{md(x)}</p>" for x in b.get("paragraphs", [b.get("text", "")])) + "</div>")


def blk_takeaways(b):
    items = "".join(f"<li>{md(x)}</li>" for x in b.get("items", []))
    return f'<div class="take wide"><div class="tk">{esc(b.get("title", "Lo que importa"))}</div><ul>{items}</ul></div>'


BLOCKS = {"kpis": blk_kpis, "text": blk_text, "callout": blk_callout, "takeaways": blk_takeaways, "checks": blk_checks, "scorecard": blk_scorecard, "scenarios": blk_scenarios,
          "debates": blk_debates, "table": blk_table, "moats": blk_moats}


def render_visual(v, sid, idx):
    t = v["type"]
    if t == "row":
        return '<div class="two">' + "".join(render_visual(x, sid, idx * 10 + k) for k, x in enumerate(v["items"])) + "</div>"
    if t in ("text", "callout", "takeaways"):
        return BLOCKS[t](v)
    if t in BLOCKS:
        return f'<figure class="viz blk">{BLOCKS[t](v)}</figure>'
    global W
    # half-width charts get a narrower viewBox so text keeps its size on screen
    W = v.get("vw", 370 if v.get("half") else 640)
    svg, leg, rows, head = CHARTS[t](v)
    W = 640
    title = f'<figcaption><b>{esc(v.get("title", ""))}</b>' + (
        f' <span class="unit">{esc(v["unit"])}</span>' if v.get("unit") else "") + "</figcaption>"
    tbl = ""
    if rows:
        th = "".join(f"<th>{esc(x)}</th>" for x in head) if head else ""
        tb = "".join("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in r) + "</tr>" for r in rows)
        tbl = f'<details class="data"><summary>Ver datos</summary><table>{"<thead><tr>" + th + "</tr></thead>" if th else ""}<tbody>{tb}</tbody></table></details>'
    note = f'<div class="cnote">{md(v["note"])}</div>' if v.get("note") else ""
    return f'<figure class="viz">{title}{legend(leg)}{svg}{note}{tbl}</figure>'


# --------------------------------------------------------------------------
# Page assembly
# --------------------------------------------------------------------------

def words(s):
    return len(re.findall(r"[^\W\d_]+", s or ""))  # numbers do not count as words


def section_words(s):
    n = words(s.get("title", "")) + words(s.get("lede", "")) + words(s.get("so_what", ""))
    n += words(" ".join(s.get("bullets", [])))
    for v in s.get("body", []) + s.get("visuals", []) + s.get("below", []):
        if v.get("type") == "text":
            for para in v.get("paragraphs", []):
                n += words(" ".join(para) if isinstance(para, list) else para)
        elif v.get("type") in ("callout", "takeaways"):
            n += words(" ".join(v.get("paragraphs", v.get("items", [v.get("text", "")]))))
    return n


def check(report) -> list[str]:
    warn = []
    total = 0
    meta = report.get("meta", {})
    max_sec = meta.get("max_words_section", 170)
    max_total = meta.get("max_words", 2200)
    for s in report["sections"]:
        sid = s.get("id", "?")
        t = s.get("title", "")
        if not re.search(r"\d", t):
            warn.append(f"[{sid}] action title has no number: '{t}'")
        if words(t) > 26:
            warn.append(f"[{sid}] action title too long ({words(t)} words)")
        if len(s.get("bullets", [])) > 3:
            warn.append(f"[{sid}] more than 3 bullets ({len(s['bullets'])})")
        allv = s.get("visuals", []) + s.get("body", []) + s.get("below", [])
        charts = [v for v in allv if v["type"] in CHARTS or v["type"] == "row"]
        if not charts:
            warn.append(f"[{sid}] no visual")
        if not s.get("verdict") and sid != "thesis":
            warn.append(f"[{sid}] no verdict against the thesis")
        if not s.get("sources"):
            warn.append(f"[{sid}] no sources")
        n = section_words(s)
        total += n
        if n > max_sec:
            warn.append(f"[{sid}] prose {n} words (> {max_sec})")
    if total > max_total:
        warn.append(f"report prose {total} words (> {max_total:,})")
    print(f"INFO prose {total:,} words in {len(report['sections'])} sections")
    return warn


def render_section(s, n):
    sid = s["id"]
    if s.get("body"):
        return render_section_body(s, n)
    vis = s.get("visuals", [])
    layout = s.get("layout", "side")  # side: charts left, takeaways right; stack: full width
    parts, buf = [], []
    for i, v in enumerate(vis):  # consecutive visuals flagged "half" share a row
        if v.get("half"):
            buf.append(render_visual(v, sid, i))
            if len(buf) == 2:
                parts.append(f'<div class="two">{"".join(buf)}</div>')
                buf = []
            continue
        if buf:
            parts.append(f'<div class="two">{"".join(buf)}</div>')
            buf = []
        parts.append(render_visual(v, sid, i))
    if buf:
        parts.append(f'<div class="two">{"".join(buf)}</div>')
    vhtml = "".join(parts)
    bullets = "".join(f"<li>{md(b)}</li>" for b in s.get("bullets", []))
    take = ""
    if bullets or s.get("so_what"):
        take = '<aside class="take">'
        if bullets:
            take += f'<div class="tk">Lo que importa</div><ul>{bullets}</ul>'
        if s.get("so_what"):
            take += (f'<div class="sowhat"><div class="tk">Para la tesis</div>'
                     f'{verdict_chip(s.get("verdict"), s.get("verdict_label")) if s.get("verdict") else ""}'
                     f'<p>{md(s["so_what"])}</p></div>')
        take += "</aside>"
    lede = f'<p class="lede">{md(s["lede"])}</p>' if s.get("lede") else ""
    below = "".join(render_visual(v, sid, 100 + i) for i, v in enumerate(s.get("below", [])))
    below = f'<div class="below">{below}</div>' if below else ""
    src = f'<div class="src">Fuentes: {md("; ".join(s.get("sources", [])))}</div>' if s.get("sources") else ""
    body = (f'<div class="grid {layout}"><div class="vizcol">{vhtml}</div>{take}</div>{below}' if layout == "side"
            else f'<div class="stack">{vhtml}</div>{below}{take}')
    return (f'<section class="page" id="{esc(sid)}"><div class="kick"><span class="num">{n}</span>'
            f'{esc(s.get("kicker", ""))}</div><h2>{md(s["title"])}</h2>{lede}{body}{src}</section>')


def render_section_body(s, n):
    sid = s["id"]
    parts = []
    for i, v in enumerate(s["body"]):
        # consecutive "half" visuals share a row (same convenience as the side layout)
        parts.append(render_visual(v, sid, i))
    body = "".join(parts)
    lede = f'<p class="lede">{md(s["lede"])}</p>' if s.get("lede") else ""
    sowhat = ""
    if s.get("so_what"):
        sowhat = (f'<div class="sowhat wide"><div class="tk">Para la tesis</div>'
                  f'{verdict_chip(s.get("verdict"), s.get("verdict_label")) if s.get("verdict") else ""}'
                  f'<p>{md(s["so_what"])}</p></div>')
    src = f'<div class="src">Fuentes: {md("; ".join(s.get("sources", [])))}</div>' if s.get("sources") else ""
    return (f'<section class="page" id="{esc(sid)}"><div class="kick"><span class="num">{n}</span>'
            f'{esc(s.get("kicker", ""))}</div><h2>{md(s["title"])}</h2>{lede}<div class="stack body">{body}</div>{sowhat}{src}</section>')


CSS = r"""
:root{--bg:#fff;--fg:#1f2328;--ink:#0b2a5b;--muted:#5f6368;--line:#e3e5e8;--card:#f6f7f9;
--c-focus:#257de0;--c-rival:#f47230;--c-third:#00b894;--c-gray1:#8f98a3;--c-gray2:#b9c0c8;--c-gray3:#dde1e6;
--c-ink:#0b2a5b;--c-pos:#257de0;--c-neg:#ec4647;--ok:#1a7f37;--miss:#c62828;--watch:#a15c00;}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){--bg:#15181d;--fg:#e8eaed;--ink:#a8c7fa;--muted:#9aa0a6;
--line:#2c323a;--card:#1c2027;--c-focus:#338ced;--c-rival:#e76624;--c-third:#00a888;--c-gray1:#7d8691;--c-gray2:#59616b;
--c-gray3:#3d434b;--c-ink:#a8c7fa;--c-pos:#338ced;--c-neg:#eb6263;--ok:#57c46b;--miss:#ef6b6b;--watch:#e0a040;}}
:root[data-theme="dark"]{--bg:#15181d;--fg:#e8eaed;--ink:#a8c7fa;--muted:#9aa0a6;--line:#2c323a;--card:#1c2027;
--c-focus:#338ced;--c-rival:#e76624;--c-third:#00a888;--c-gray1:#7d8691;--c-gray2:#59616b;--c-gray3:#3d434b;--c-ink:#a8c7fa;
--c-pos:#338ced;--c-neg:#eb6263;--ok:#57c46b;--miss:#ef6b6b;--watch:#e0a040;}
*{box-sizing:border-box}html{color-scheme:light dark}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 "Segoe UI",system-ui,-apple-system,Arial,sans-serif}
.wrap{max-width:1040px;margin:0 auto;padding:0 24px}
header.cover{padding:40px 0 18px;border-bottom:3px solid var(--ink)}
.cover .kicker{font-weight:600;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink)}
.cover h1{font:600 32px/1.15 Georgia,"Times New Roman",serif;margin:8px 0 6px;color:var(--ink)}
.cover .meta{color:var(--muted);font-size:13px}
nav.toc{display:grid;grid-template-columns:repeat(2,1fr);gap:4px 40px;margin:18px 0 0;font-size:14px;counter-reset:t}
nav.toc a{color:var(--fg);text-decoration:none;padding:3px 0;border-bottom:1px solid var(--line)}
nav.toc a:hover{color:var(--ink)}nav.toc a b{color:var(--ink);display:inline-block;width:26px}
section.page{padding:30px 0 26px;border-bottom:1px solid var(--line)}
.kick{font-size:12px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);display:flex;align-items:center;gap:10px}
.kick .num{background:var(--ink);color:var(--bg);border-radius:4px;padding:2px 7px;letter-spacing:0}
h1,h2,.kv,.prob{font-variant-numeric:lining-nums}
h2{font:600 23px/1.25 Georgia,"Times New Roman",serif;color:var(--ink);margin:8px 0 6px;max-width:980px}
.lede{color:var(--muted);margin:0 0 12px;max-width:900px}
.grid.side{display:grid;grid-template-columns:minmax(0,1fr) 310px;gap:28px;align-items:start}
.vizcol{display:grid;gap:18px}
figure.viz{margin:0;background:var(--bg)}.stack>figure.viz:not(.blk){max-width:760px}figure.viz svg{width:100%;height:auto;display:block;overflow:visible}
figcaption{font-size:13px;margin:0 0 6px;color:var(--fg)}figcaption .unit{color:var(--muted);font-weight:400}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:var(--muted);margin:0 0 6px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.cnote{font-size:12px;color:var(--muted);margin-top:4px}
details.data{font-size:12px;color:var(--muted);margin-top:4px}details.data summary{cursor:pointer}
details.data table{border-collapse:collapse;margin-top:6px}details.data td,details.data th{padding:2px 10px 2px 0;border-bottom:1px solid var(--line);text-align:left}
svg .t{font-size:12px;fill:var(--fg);font-family:inherit}svg .lab{fill:var(--fg)}svg .val{fill:var(--fg);font-weight:600}
svg .muted{fill:var(--muted)}svg .small{font-size:11px}svg .strong{font-weight:700}
svg .inbar{fill:#fff;font-weight:600;font-size:11.5px}svg .inbar.onlight{fill:#1f2328}
svg .cell{font-weight:600;fill:#1f2328}svg .cell.inv{fill:#fff}svg .quad{fill:var(--muted);font-size:11px;font-style:italic}
svg .grid{stroke:var(--line);stroke-width:1}svg .axis{stroke:var(--muted);stroke-width:1}
svg .ref{stroke:var(--muted);stroke-width:1;stroke-dasharray:3 3}svg .band{fill:var(--card)}
svg .frame{fill:none;stroke:var(--line)}svg .ring{stroke:var(--bg);stroke-width:2}
svg .hollow{fill:var(--bg);stroke-width:2}
svg [data-tip]{cursor:default}svg [data-tip]:hover{opacity:.82}
aside.take{background:var(--card);border-radius:8px;padding:14px 16px;font-size:14px}
.tk{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--ink);margin-bottom:6px}
aside.take ul{margin:0 0 10px;padding-left:18px}aside.take li{margin-bottom:7px}
.sowhat{border-top:1px solid var(--line);padding-top:10px}.sowhat p{margin:6px 0 0}
.chip{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:2px 9px;white-space:nowrap;border:1px solid currentColor}
.v-sup{color:var(--c-focus)}.v-nua{color:var(--watch)}.v-cha{color:var(--c-neg)}.v-neu{color:var(--muted)}
.s-ok{color:var(--ok)}.s-miss{color:var(--miss)}.s-watch{color:var(--watch)}.s-pend{color:var(--muted)}
.src{font-size:11.5px;color:var(--muted);margin-top:14px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.kpi{border-top:3px solid var(--ink);background:var(--card);padding:10px 12px;border-radius:0 0 6px 6px}
.kl{font-size:11.5px;color:var(--muted)}.kv{font:600 22px/1.2 Georgia,serif;color:var(--ink);margin-top:2px}
.kd{font-size:12px;color:var(--muted)}.kd.up{color:var(--ok)}.kd.down{color:var(--miss)}
.blk-title{font-size:13px;font-weight:600;margin:0 0 6px}
table.checks,table.score,table.plain,table.moats{width:100%;border-collapse:collapse;font-size:13.5px}
table.checks th,table.plain th{text-align:left;font-size:11.5px;color:var(--muted);font-weight:600;border-bottom:2px solid var(--line);padding:5px 8px}
table.checks td,table.score td,table.plain td,table.moats td{border-bottom:1px solid var(--line);padding:7px 8px;vertical-align:top}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}table.plain tr.hl td{background:var(--card);font-weight:600}
table.score .sl{width:150px;font-weight:600}table.score .sl a{color:var(--ink);text-decoration:none}table.score .scv{width:150px;text-align:right}
table.moats .ml{width:170px;font-weight:600}table.moats .dots{width:120px;white-space:nowrap}
table.moats .dots i{display:inline-block;width:11px;height:11px;border-radius:50%;border:1.5px solid var(--c-focus);margin-right:3px}
table.moats .dots i.on{background:var(--c-focus)}table.moats .tr{margin-left:6px;color:var(--muted);font-weight:700}
.scen{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.sc{background:var(--card);border-radius:8px;padding:12px 14px;font-size:13px;border-top:4px solid var(--c-gray1)}
.sc.sc-bull{border-top-color:var(--c-focus)}.sc.sc-bear{border-top-color:var(--c-neg)}
.sch{display:flex;justify-content:space-between;font-weight:700;font-size:14px}.prob{font:600 18px Georgia,serif;color:var(--ink)}
.pbar{height:4px;background:var(--line);border-radius:2px;margin:4px 0 8px}.pbar i{display:block;height:4px;background:var(--ink);border-radius:2px}
.sc p{margin:0 0 8px}.sc table{width:100%;border-collapse:collapse}.sc td{padding:3px 0;border-bottom:1px solid var(--line)}
.sc td:last-child{text-align:right;font-weight:600}.sig{font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-top:8px}
.sc ul{margin:4px 0 0;padding-left:16px}
.debates{display:grid;gap:10px}.deb{background:var(--card);border-radius:8px;padding:10px 14px;font-size:13.5px}
.dq{font-weight:700;color:var(--ink);margin-bottom:6px}.dsides{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.lean{display:flex;align-items:center;gap:8px;font-size:11px;color:var(--muted);margin:8px 0 4px}
.lean .track{flex:1;height:6px;border-radius:3px;background:linear-gradient(90deg,var(--c-neg),var(--c-gray3) 50%,var(--c-focus));position:relative;opacity:.9}
.lean .track i{position:absolute;top:-5px;width:4px;height:16px;margin-left:-2px;background:var(--fg);border-radius:2px}
.dv{font-size:13px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:24px}.stack{display:grid;gap:18px}.below{margin-top:18px}
.stack+aside.take,.below+aside.take{margin-top:16px}
#tip{position:fixed;pointer-events:none;background:var(--fg);color:var(--bg);font-size:12px;padding:5px 8px;border-radius:4px;
opacity:0;transition:opacity .08s;z-index:9;max-width:320px}
.txt{max-width:900px}.txt p{margin:0 0 10px;line-height:1.6}.txt ul{margin:0 0 10px;padding-left:20px}.txt li{margin-bottom:5px}
.txt h3,.stack h3{font:600 16px/1.3 "Segoe UI",system-ui,sans-serif;color:var(--ink);margin:14px 0 6px}
.callout{border-left:4px solid var(--ink);background:var(--card);padding:10px 14px;border-radius:0 6px 6px 0;max-width:900px}
.callout.warn{border-color:var(--c-neg)}.callout.good{border-color:var(--c-focus)}.callout .ct{font-weight:700;margin-bottom:4px}.callout p{margin:0 0 6px}
.take.wide{max-width:none}.take.wide ul{columns:2;column-gap:28px}.take.wide li{break-inside:avoid}
.sowhat.wide{background:var(--card);border-radius:8px;padding:12px 16px;margin-top:16px;max-width:900px;border-top:0}
.stack.body{gap:14px}.stack.body>figure.viz:not(.blk){max-width:820px}.stack.body>.two{max-width:none}
table.plain td,table.checks td{font-size:13px}
footer{color:var(--muted);font-size:12px;padding:20px 0 40px}
@media (max-width:860px){.grid.side,.scen,.two,.dsides{grid-template-columns:1fr}nav.toc{grid-template-columns:1fr}}
@media print{@page{size:A4 portrait;margin:9mm}html{zoom:.68}.wrap{max-width:1090px;padding:0}body{-webkit-print-color-adjust:exact;print-color-adjust:exact}
section.page{break-before:page;border:0;padding-top:0}section.page:first-of-type{break-before:auto}
details.data,#tip,.notprint{display:none}header.cover{padding-top:0}
figure.viz:not(.blk),aside.take,.sc,.deb,.kpis,tr,.callout{break-inside:avoid}thead{display:table-header-group}figcaption,.blk-title{break-after:avoid}
.grid.side{grid-template-columns:minmax(0,1fr) 300px}.two,.dsides,nav.toc{grid-template-columns:1fr 1fr}.scen{grid-template-columns:repeat(3,1fr)}
.take.wide ul{columns:2}h3{break-after:avoid}}
"""

JS = r"""
(function(){var t=document.getElementById('tip');
document.addEventListener('mousemove',function(e){var el=e.target.closest&&e.target.closest('[data-tip]');
if(!el){t.style.opacity=0;return}t.textContent=el.getAttribute('data-tip');t.style.opacity=1;
var x=e.clientX+14,y=e.clientY+14;if(x+t.offsetWidth>innerWidth-8)x=e.clientX-t.offsetWidth-14;t.style.left=x+'px';t.style.top=y+'px';});})();
"""


def build(report: dict) -> str:
    meta = report["meta"]
    toc = "".join(f'<a href="#{esc(s["id"])}"><b>{i}.</b>{esc(s.get("toc", s.get("kicker", "")))}</a>'
                  for i, s in enumerate(report["sections"], 1))
    # order the toc column-wise (1-5 left, 6-10 right) like a contents page
    secs = report["sections"]
    half = math.ceil(len(secs) / 2)
    order = [i for pair in zip(range(half), range(half, len(secs) + 1)) for i in pair if i < len(secs)]
    toc = "".join(f'<a href="#{esc(secs[i]["id"])}"><b>{i + 1}.</b>{esc(secs[i].get("toc", secs[i].get("kicker", "")))}</a>'
                  for i in order)
    body = "".join(render_section(s, i) for i, s in enumerate(report["sections"], 1))
    foot = md(report.get("footer", ""))
    return f"""<!DOCTYPE html>
<html lang="{esc(meta.get('lang', 'es'))}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(meta['title'])}</title><style>{CSS}</style></head>
<body><div class="wrap">
<header class="cover"><div class="kicker">{esc(meta.get('kicker', 'Market & industry research'))}</div>
<h1>{esc(meta['title'])}</h1><div class="meta">{esc(meta.get('subtitle', ''))}</div>
<nav class="toc">{toc}</nav></header>
<main>{body}</main>
<footer>{foot}</footer></div><div id="tip" role="tooltip"></div><script>{JS}</script></body></html>"""


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    src, dst = Path(argv[1]), Path(argv[2])
    report = json.loads(src.read_text(encoding="utf-8"))
    for w in check(report):
        print("WARN", w)
    if "--check" in argv:
        return 0
    dst.write_text(build(report), encoding="utf-8")
    print(f"wrote {dst} ({dst.stat().st_size // 1024} KB, {len(report['sections'])} sections)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
