# -*- coding: utf-8 -*-
"""Libreria de graficos para las tesis (estilo ONON / Crocs / TGLS / SFM).
Uso: `from charts_lib import *` desde el make_charts.py del directorio de trabajo
(anadir scripts/ al sys.path). Todas las funciones devuelven (fig, ax) o guardan si se pasa `name`.
Paleta: BLUE empresa, ORANGE comparable directo o serie secundaria, AQUA/PURPLE/GOLD otros, GREY referentes de escala, RED negativo.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import os

BLUE, ORANGE, AQUA, PURPLE, GOLD, GREY, RED = "#2a78d6", "#eb6834", "#1baf7a", "#8e5bd6", "#c9a227", "#9a9994", "#d6453d"
INK, INK2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#fcfcfb"
PALETTE = [BLUE, ORANGE, AQUA, PURPLE, GOLD, GREY, RED]
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "text.color": INK, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.facecolor": SURFACE, "figure.facecolor": SURFACE, "savefig.facecolor": SURFACE, "font.size": 11})

OUT = "charts"


def set_out(path):
    global OUT
    OUT = path
    os.makedirs(OUT, exist_ok=True)


def style(ax, grid="y"):
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    if grid == "y":
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    else:
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def twin(ax, color=ORANGE):
    ax2 = ax.twinx()
    for s in ["top", "right", "left"]:
        ax2.spines[s].set_visible(False)
    ax2.tick_params(length=0)
    ax2.yaxis.label.set_color(color)
    return ax2


def title(ax, t):
    ax.set_title(t, loc="left", fontsize=12, color=INK, pad=12)


def note(fig, t):
    fig.text(0.01, -0.03, t, fontsize=7.3, color=MUTED, ha="left", wrap=True)


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight")
    plt.close(fig)


def label_bars(ax, bars, fmt="{:.0f}", dy=None, fontsize=8, color=INK2):
    for b in bars:
        v = b.get_height()
        off = dy if dy is not None else (abs(ax.get_ylim()[1]) * 0.012)
        ax.text(b.get_x() + b.get_width() / 2, v + (off if v >= 0 else -off * 2.2), fmt.format(v), ha="center", fontsize=fontsize, color=color)


# ---------- plantillas ----------

def bars_with_line(x, bars, line=None, bar_label="", line_label="", ylab="", ylab2="", t="", n="", name=None, bar_colors=None,
                   fmt="{:.0f}", fmt2="{:.0f}", figsize=(8.2, 4.4), ylim2=None, highlight_last=False):
    """Barras (p. ej. ingresos) + linea en eje secundario (p. ej. unidades, EPS)."""
    fig, ax = plt.subplots(figsize=figsize)
    cols = bar_colors or ([BLUE] * (len(bars) - 1) + [GREY] if highlight_last else [BLUE] * len(bars))
    b = ax.bar(x, bars, color=cols, width=0.62, zorder=3, label=bar_label)
    label_bars(ax, b, fmt)
    style(ax); ax.set_ylabel(ylab); ax.tick_params(axis="x", labelsize=8.5)
    if line is not None:
        ax2 = twin(ax)
        ax2.plot(x, line, color=ORANGE, lw=2.2, marker="o", ms=4, label=line_label)
        for i, v in enumerate(line):
            if i in (0, len(line) - 1) or i % max(1, len(line) // 4) == 0:
                ax2.text(i, v, "  " + fmt2.format(v), fontsize=8, color=ORANGE, va="bottom")
        ax2.set_ylabel(ylab2)
        if ylim2:
            ax2.set_ylim(*ylim2)
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def bars_two_panel(x1, y1, x2, y2, t1="", t2="", ylab1="", ylab2="", t="", n="", name=None, stacked2=None, figsize=(9.4, 4.2), last_grey=True):
    """Dos paneles de barras con signo (p. ej. comps anuales y trimestrales). stacked2 = serie opcional (idx, vals) en el panel 2."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=figsize)
    for ax, xs, ys, tt, yl in [(a1, x1, y1, t1, ylab1), (a2, x2, y2, t2, ylab2)]:
        cols = [BLUE if v >= 0 else RED for v in ys]
        if last_grey:
            cols[-1] = GREY
        b = ax.bar(xs, ys, color=cols, width=0.62, zorder=3)
        label_bars(ax, b, "{:+.1f}")
        ax.axhline(0, color=MUTED, lw=0.8); style(ax); ax.set_ylabel(yl); ax.tick_params(axis="x", labelsize=8, rotation=45)
        ax.set_title(tt, loc="left", fontsize=10.5, color=INK)
    if stacked2:
        a2.plot(stacked2[0], stacked2[1], color=PURPLE, lw=1.8, ls="--", marker="s", ms=3.5, label="Serie apilada a 2 años")
        a2.legend(frameon=False, loc="upper right", fontsize=8)
    if t:
        fig.suptitle(t, x=0.01, ha="left", fontsize=12, color=INK)
    note(fig, n)
    if name:
        save(fig, name)
    return fig, (a1, a2)


def lines_simple(x, series, t="", n="", name=None, ylab="%", fmt="{:.1f}", colors=None, vline=None, vline_text="", ylim=None, figsize=(8.0, 4.4)):
    """Varias lineas con etiqueta en cada punto (p. ej. margen bruto y EBIT). series = {nombre: valores}."""
    fig, ax = plt.subplots(figsize=figsize)
    colors = colors or PALETTE
    for (k, ys), c in zip(series.items(), colors):
        ax.plot(x, ys, color=c, lw=2.4, marker="o", label=k)
        for i, v in enumerate(ys):
            if v is not None:
                ax.text(i, v, " " + fmt.format(v), fontsize=8, color=c, va="bottom", ha="center")
    if vline is not None:
        ax.axvline(vline, color=MUTED, lw=1, ls="--")
        ax.text(vline + 0.1, (ylim or ax.get_ylim())[0] + 1, vline_text, fontsize=8, color=MUTED)
    style(ax); ax.set_ylabel(ylab); ax.legend(frameon=False, fontsize=9)
    if ylim:
        ax.set_ylim(*ylim)
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def indexed_lines(years, series, company, t="", n="", name=None, figsize=(7.8, 4.8)):
    """Ingresos indexados (primer ano = 100) frente a pares. series = {nombre: valores absolutos}; company resaltada."""
    fig, ax = plt.subplots(figsize=figsize)
    for (k, s), c in zip(series.items(), PALETTE):
        idx = [None if v is None else v / s[0] * 100 for v in s]
        xs = [y for y, v in zip(years, idx) if v is not None]; vs = [v for v in idx if v is not None]
        ax.plot(xs, vs, color=BLUE if k == company else c, lw=2.6 if k == company else 1.8, marker="o", ms=4, label=k, zorder=4 if k == company else 3)
        ax.annotate(f"{vs[-1]:.0f}", (xs[-1], vs[-1]), textcoords="offset points", xytext=(6, 0), va="center", fontsize=8.5, color=BLUE if k == company else c, fontweight="bold")
    ax.axhline(100, color=MUTED, lw=0.8, ls=":")
    style(ax); ax.set_xticks(years); ax.set_xlim(years[0] - 0.2, years[-1] + 0.5); ax.set_ylabel(f"Ingresos indexados ({years[0]} = 100)")
    ax.legend(frameon=False, loc="upper left", fontsize=8.5, ncol=2)
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def peer_bars(names, vals, t="", n="", name=None, fmt="{:.1f}%", extra=None, colors=None, figsize=(6.8, 4.2), xlim=None):
    """Barras horizontales de pares (margen, multiplo, FCF yield). extra = lista de textos adicionales por barra."""
    fig, ax = plt.subplots(figsize=figsize)
    colors = colors or [BLUE] + [GREY] * (len(names) - 1)
    b = ax.barh(names, vals, color=colors, height=0.62, zorder=3)
    for i, (bb, v) in enumerate(zip(b, vals)):
        ax.text(max(v, 0) + max(vals) * 0.02, bb.get_y() + bb.get_height() / 2, fmt.format(v) + (f"  {extra[i]}" if extra else ""), va="center", fontsize=8.5, color=INK2)
    style(ax, "x"); ax.invert_yaxis(); ax.tick_params(axis="y", labelsize=9); ax.set_xlim(xlim or (min(0, min(vals) * 1.3), max(vals) * 1.3))
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def peer_dashboard(names, cagr, op_margin, roic, pe_fwd, fcf_yield=None, t="", n="", name=None, colors=None, figsize=(10.4, 7.6)):
    """Panel 2x2 de pares: CAGR ventas, margen operativo, ROIC, P/E forward (con FCF yield entre parentesis)."""
    colors = colors or [BLUE] + [GREY] * (len(names) - 1)
    fig, axs = plt.subplots(2, 2, figsize=figsize)
    panels = [(axs[0, 0], cagr, "Crecimiento de ventas, CAGR 3 años", "{:+.1f}%"), (axs[0, 1], op_margin, "Margen operativo TTM", "{:.1f}%"),
              (axs[1, 0], roic, "ROIC (TTM)", "{:.1f}%"), (axs[1, 1], pe_fwd, "P/E forward" + (" (FCF yield entre paréntesis)" if fcf_yield else ""), "{:.1f}x")]
    for ax, vals, tt, fmt in panels:
        b = ax.barh(names, vals, color=colors, height=0.62, zorder=3)
        for i, (bb, v) in enumerate(zip(b, vals)):
            lab = fmt.format(v) + (f"  ({fcf_yield[i]:.1f}%)" if (fcf_yield and ax is axs[1, 1]) else "")
            ax.text(max(v, 0) + max(vals) * 0.02, bb.get_y() + bb.get_height() / 2, lab, va="center", fontsize=8.5, color=INK2)
        style(ax, "x"); ax.invert_yaxis(); ax.tick_params(axis="y", labelsize=8.5); ax.set_xlim(min(0, min(vals) * 1.3), max(vals) * 1.3)
        ax.set_title(tt, loc="left", fontsize=10.5, color=INK)
    fig.suptitle(t, x=0.01, ha="left", fontsize=12, color=INK); note(fig, n)
    if name:
        save(fig, name)
    return fig, axs


def unit_economics(years, sales, margin_pct, investment, tax_on_ebitda=0.22, t1="Ventas y margen de una unidad nueva", t2="", n="", name=None, figsize=(9.4, 4.2)):
    """Panel izquierdo: ventas (barras) y margen EBITDA (linea). Derecho: caja acumulada tras impuestos menos inversion."""
    ebitda = [s * m / 100 for s, m in zip(sales, margin_pct)]
    cum = np.cumsum([e * (1 - tax_on_ebitda) for e in ebitda]) - investment
    pay = next((i + 1 for i, c in enumerate(cum) if c >= 0), None)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=figsize)
    a1.bar(years, sales, color=BLUE, width=0.6, zorder=3)
    for i, v in enumerate(sales):
        a1.text(i, v, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5, color=INK2)
    a1b = twin(a1); a1b.plot(years, margin_pct, color=ORANGE, lw=2.2, marker="o")
    for i, v in enumerate(margin_pct):
        a1b.text(i, v, f" {v:.0f}%", fontsize=8.5, color=ORANGE, va="bottom")
    a1b.set_ylim(0, max(margin_pct) * 1.5); a1b.set_ylabel("Margen EBITDA (%)")
    style(a1); a1.set_ylim(0, max(sales) * 1.2); a1.set_ylabel("Ventas"); a1.set_title(t1, loc="left", fontsize=10.5, color=INK)
    a2.bar(years, cum, color=[RED if c < 0 else AQUA for c in cum], width=0.6, zorder=3)
    for i, v in enumerate(cum):
        a2.text(i, v / 2, f"{v:+.1f}", ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
    a2.axhline(0, color=MUTED, lw=0.9); style(a2); a2.set_ylabel(f"Caja acumulada tras inversión de {investment}")
    a2.set_title(t2 or (f"La inversión se recupera en el año {pay}" if pay else "La inversión no se recupera en el horizonte"), loc="left", fontsize=10.5, color=INK)
    for a in (a1, a2):
        a.tick_params(axis="x", labelsize=8.5)
    note(fig, n)
    if name:
        save(fig, name)
    return fig, (a1, a2)


def cash_buybacks(x, cfo, capex, buybacks, shares, t="", n="", name=None, figsize=(8.2, 4.4)):
    fig, ax = plt.subplots(figsize=figsize); xi = np.arange(len(x)); w = 0.25
    for j, (lab, s, c) in enumerate([("Flujo operativo", cfo, BLUE), ("Capex", capex, ORANGE), ("Recompras", buybacks, PURPLE)]):
        bars = ax.bar(xi + (j - 1) * w, s, w, color=c, label=lab, zorder=3)
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{b.get_height():.0f}", ha="center", va="bottom", fontsize=7.5, color=INK2)
    ax.set_xticks(xi); ax.set_xticklabels(x); style(ax); ax.set_ylabel("Moneda, millones"); ax.set_ylim(0, max(cfo + capex + buybacks) * 1.25)
    ax2 = twin(ax, INK); ax2.plot(xi, shares, color=INK, lw=2, marker="o", label="Acciones en circulación (M)")
    for i, v in enumerate(shares):
        ax2.text(i, v, f" {v:.0f}", fontsize=8, color=INK, va="bottom")
    ax2.set_ylim(min(shares) * 0.85, max(shares) * 1.12); ax2.set_ylabel("Acciones (M)")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left", fontsize=8.5, ncol=2)
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def heatmap(grid, rows, cols, price, row_lab="WACC / tasa exigida", col_lab="Múltiplo de salida", base=(None, None), t="", n="", name=None, figsize=(7.6, 4.4), fmt="{:.0f}"):
    """grid[i][j] = valor por accion; base = (fila, columna) a resaltar."""
    g = np.array(grid)
    fig, ax = plt.subplots(figsize=figsize)
    vmax = max(abs(g.max() - price), abs(price - g.min()))
    ax.imshow(g, cmap="RdYlGn", vmin=price - vmax, vmax=price + vmax, aspect="auto")
    for i in range(len(rows)):
        for j in range(len(cols)):
            v = g[i, j]
            ax.text(j, i, fmt.format(v) + f"\n{v / price - 1:+.0%}", ha="center", va="center", fontsize=8.5, color=INK, fontweight="bold" if (i, j) == base else "normal")
    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols); ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows)
    ax.set_xlabel(col_lab); ax.set_ylabel(row_lab); ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def scenario_dumbbell(names, values_today, price, labels, t="", n="", name=None, colors=None, xlim=None, figsize=(8.0, 3.8)):
    """Escenarios frente al precio. labels = texto por escenario (p. ej. 'USD 105 hoy (+65%)\\nprecio 2031E USD 165 -> TIR 20%')."""
    colors = colors or [RED, BLUE, AQUA]
    fig, ax = plt.subplots(figsize=figsize)
    for i, nm in enumerate(names):
        ax.plot([price, values_today[i]], [i, i], color=GRID, lw=6, solid_capstyle="round", zorder=2)
        ax.scatter([values_today[i]], [i], color=colors[i], s=110, zorder=3)
        ax.text(values_today[i] + (xlim[1] - xlim[0]) * 0.02 if xlim else values_today[i] + 3, i, labels[i], va="center", fontsize=8.5, color=INK2)
    ax.axvline(price, color=ORANGE, lw=1.6, ls="--"); ax.text(price + 1, len(names) - 0.45, f"Precio {price:.2f}", color=ORANGE, fontsize=9)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=10); ax.set_ylim(-0.6, len(names) - 0.1)
    if xlim:
        ax.set_xlim(*xlim)
    style(ax, "x"); ax.set_xlabel("Por acción")
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def stacked_area(x, layers, labels, t="", n="", name=None, ylab="", colors=None, figsize=(8.0, 4.4), total_fmt="{:.1f}B", total_div=1000.0):
    fig, ax = plt.subplots(figsize=figsize)
    ax.stackplot(x, *layers, colors=colors or [BLUE, AQUA, ORANGE, PURPLE], labels=labels, alpha=0.9)
    tot = np.sum(layers, axis=0)
    for i, v in enumerate(tot):
        ax.text(i, v, total_fmt.format(v / total_div), ha="center", va="bottom", fontsize=8.5, color=INK2)
    style(ax); ax.set_ylabel(ylab); ax.set_ylim(0, max(tot) * 1.15); ax.legend(frameon=False, loc="upper left", fontsize=8.5)
    title(ax, t); note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


# ---------- comparacion con pares de la industria (bloque obligatorio, seccion 8) ----------
# Convencion: la empresa en BLUE y trazo grueso; el comparable directo (direct=) en ORANGE; el resto en tonos apagados.
# Las funciones aceptan None en las series (dato no publicado) y lo saltan sin interpolar.

PEER_OTHERS = [AQUA, PURPLE, GOLD, GREY, "#6f6e69", RED, "#4f8f9d"]
PEER_ORDER = None


def set_peer_order(names):
    """Fija el orden de los pares para que cada empresa conserve su color aunque un grafico excluya a alguna. Llamar una vez al inicio."""
    global PEER_ORDER
    PEER_ORDER = list(names)


def peer_colors(keys, company, direct=None):
    """Color por empresa: company BLUE, direct ORANGE, el resto en PEER_OTHERS por orden (el de set_peer_order si se fijo)."""
    keys = list(keys)
    if PEER_ORDER:
        keys = PEER_ORDER + [k for k in keys if k not in PEER_ORDER]
    out, k = {}, 0
    for key in keys:
        if key == company:
            out[key] = BLUE
        elif key == direct:
            out[key] = ORANGE
        else:
            out[key] = PEER_OTHERS[k % len(PEER_OTHERS)]
            k += 1
    return out


def _end_labels(ax, items, fmt, min_gap_frac=0.06):
    """Etiqueta el ultimo valor de cada serie a la derecha y separa las que se solapan. items = [(x, y, nombre, color, bold)]."""
    if not items:
        return
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * min_gap_frac
    items = sorted(items, key=lambda it: it[1])
    ys = [it[1] for it in items]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    top_over = ys[-1] - (hi - gap * 0.5)
    if top_over > 0:
        ys = [y - top_over for y in ys]
    for (x, y, nm, c, bold), yy in zip(items, ys):
        ax.annotate(f"{nm} {fmt.format(y)}", xy=(x, y), xytext=(x + 0.18, yy), textcoords="data", va="center", fontsize=7.8,
                    color=c, fontweight="bold" if bold else "normal", annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color=c, lw=0.5, alpha=0.6) if abs(yy - y) > gap * 0.3 else None)


def peer_lines(x, series, company, direct=None, t="", n="", name=None, ylab="%", fmt="{:.1f}", hline=None, hline_text="",
               ylim=None, figsize=(8.6, 4.6), ax=None):
    """Una metrica en el tiempo para la empresa y sus pares (margen, ROIC, crecimiento trimestral YoY, P/E historico).
    x = anos o etiquetas de trimestre; series = {empresa: [valores o None]}. Etiqueta el ultimo dato de cada serie."""
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=figsize)
    else:
        fig = ax.figure
    cols = peer_colors(series.keys(), company, direct)
    pos = list(range(len(x)))
    ends = []
    for k, s in series.items():
        pts = [(p, v) for p, v in zip(pos, s) if v is not None]
        if not pts:
            continue
        main = k == company
        ax.plot([p for p, _ in pts], [v for _, v in pts], color=cols[k], lw=2.8 if main else 1.5, marker="o", ms=4 if main else 2.5,
                alpha=1 if (main or k == direct) else 0.8, zorder=4 if main else 3)
        ends.append((pts[-1][0], pts[-1][1], k, cols[k], main))
    if hline is not None:
        ax.axhline(hline, color=MUTED, lw=0.9, ls=":")
        if hline_text:
            ax.text(pos[0], hline, " " + hline_text, va="bottom", fontsize=7.5, color=MUTED)
    style(ax)
    ax.set_xticks(pos)
    ax.set_xticklabels([str(v) for v in x], fontsize=8.5)
    ax.set_ylabel(ylab)
    ax.set_xlim(-0.3, len(x) - 1 + (2.2 if own else 2.6))
    if ylim:
        ax.set_ylim(*ylim)
    _end_labels(ax, ends, fmt)
    if own:
        title(ax, t)
        note(fig, n)
        if name:
            save(fig, name)
    else:
        ax.set_title(t, loc="left", fontsize=10.5, color=INK)
    return fig, ax


def peer_small_multiples(x, metrics, company, direct=None, t="", n="", name=None, ncols=3, figsize=None):
    """Panel de varias metricas en el tiempo frente a pares: una mini-grafica por metrica (crecimiento, margen bruto,
    margen operativo, margen FCF, ROIC, P/E...). metrics = {titulo: (series, fmt)} con series = {empresa: valores}."""
    k = len(metrics)
    nrows = int(np.ceil(k / ncols))
    fig, axs = plt.subplots(nrows, ncols, figsize=figsize or (4.4 * ncols, 3.4 * nrows), squeeze=False)
    for ax, (tt, (series, fmt)) in zip(axs.flat, metrics.items()):
        peer_lines(x, series, company, direct=direct, t=tt, ylab="", fmt=fmt, ax=ax)
        ax.tick_params(axis="x", labelsize=7.5)
    for ax in list(axs.flat)[k:]:
        ax.axis("off")
    fig.suptitle(t, x=0.01, ha="left", fontsize=12, color=INK)
    note(fig, n)
    if name:
        save(fig, name)
    return fig, axs


def peer_scatter(names, xv, yv, company, direct=None, sizes=None, xlab="", ylab="", t="", n="", name=None, fit=True,
                 xfmt="{:.0f}%", yfmt="{:.1f}x", figsize=(7.8, 5.0)):
    """Dispersion de pares (valoracion frente a crecimiento o ROIC). sizes opcional (p. ej. capitalizacion).
    fit=True dibuja la recta de los pares SIN la empresa: la distancia a la recta mide si el multiplo es justo."""
    cols = peer_colors(names, company, direct)
    fig, ax = plt.subplots(figsize=figsize)
    s = [90] * len(names) if sizes is None else [max(40, v / max(sizes) * 900) for v in sizes]
    for nm, x0, y0, ss in zip(names, xv, yv, s):
        if x0 is None or y0 is None:
            continue
        ax.scatter([x0], [y0], s=ss, color=cols[nm], alpha=1 if nm == company else 0.85, edgecolor="white", lw=1,
                   zorder=4 if nm == company else 3)
        ax.annotate(f"{nm}\n{xfmt.format(x0)} / {yfmt.format(y0)}", (x0, y0), xytext=(8, 6), textcoords="offset points", fontsize=8,
                    color=cols[nm], fontweight="bold" if nm == company else "normal")
    if fit:
        pts = [(a, b) for nm, a, b in zip(names, xv, yv) if nm != company and a is not None and b is not None]
        if len(pts) >= 3:
            m, c = np.polyfit([p[0] for p in pts], [p[1] for p in pts], 1)
            allx = [a for a in xv if a is not None]
            xs = np.linspace(min(allx), max(allx), 50)
            ax.plot(xs, m * xs + c, color=MUTED, lw=1, ls="--", zorder=2)
            ax.text(xs[-1], m * xs[-1] + c, " recta de los pares", fontsize=7.5, color=MUTED, va="center")
    style(ax)
    ax.margins(x=0.1, y=0.14)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    title(ax, t)
    note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def peer_grouped_bars(categories, series, company, direct=None, t="", n="", name=None, ylab="", fmt="{:.1f}", figsize=(8.6, 4.4)):
    """Barras agrupadas: una metrica de la industria por periodo y empresa (take rate por ano, crecimiento de volumen, ARPU).
    categories = periodos; series = {empresa: valores}."""
    cols = peer_colors(series.keys(), company, direct)
    fig, ax = plt.subplots(figsize=figsize)
    k = len(series)
    w = 0.8 / k
    pos = np.arange(len(categories))
    allv = [v for vals in series.values() for v in vals if v is not None]
    ax.set_ylim(min(0, min(allv) * 1.2), max(allv) * 1.22)
    for i, (nm, vals) in enumerate(series.items()):
        xs = [p + (i - (k - 1) / 2) * w for p, v in zip(pos, vals) if v is not None]
        vs = [v for v in vals if v is not None]
        b = ax.bar(xs, vs, w * 0.92, color=cols[nm], label=nm, zorder=3, alpha=1 if nm == company else 0.85)
        label_bars(ax, b, fmt=fmt, fontsize=7, color=cols[nm] if nm == company else INK2)
    style(ax)
    ax.set_xticks(pos)
    ax.set_xticklabels(categories)
    ax.set_ylabel(ylab)
    ax.legend(frameon=False, fontsize=8, ncol=min(k, 6), loc="upper left")
    title(ax, t)
    note(fig, n)
    if name:
        save(fig, name)
    return fig, ax


def peer_scorecard(names, metrics, company, t="", n="", name=None, figsize=None):
    """Tabla de calor de la industria: filas = empresas, columnas = metricas, color por posicion dentro de cada columna
    (verde = mejor, rojo = peor). metrics = {etiqueta: (valores, mayor_es_mejor, fmt)}. La fila de la empresa va en negrita."""
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("score", ["#f2cfcb", "#f7f6f2", "#c9ecdd"])
    labels = list(metrics.keys())
    R, C = len(names), len(labels)
    score = np.full((R, C), np.nan)
    for j, lab in enumerate(labels):
        vals, hib, _ = metrics[lab]
        ok = [v for v in vals if v is not None]
        if len(ok) < 2:
            continue
        lo, hi = min(ok), max(ok)
        for i, v in enumerate(vals):
            if v is not None and hi > lo:
                s = (v - lo) / (hi - lo)
                score[i, j] = s if hib else 1 - s
    fig, ax = plt.subplots(figsize=figsize or (1.35 * C + 2.0, 0.5 * R + 1.5))
    ax.imshow(np.nan_to_num(score, nan=0.5), cmap=cmap, vmin=0, vmax=1, aspect="auto")
    for i, nm in enumerate(names):
        for j, lab in enumerate(labels):
            v = metrics[lab][0][i]
            ax.text(j, i, "n.d." if v is None else metrics[lab][2].format(v), ha="center", va="center", fontsize=8.5,
                    color=INK if v is not None else MUTED, fontweight="bold" if nm == company else "normal")
    ax.set_xticks(range(C))
    ax.set_xticklabels(labels, fontsize=7.8)
    ax.xaxis.tick_top()
    ax.set_yticks(range(R))
    ax.set_yticklabels(names, fontsize=9)
    for tl in ax.get_yticklabels():
        if tl.get_text() == company:
            tl.set_fontweight("bold")
            tl.set_color(BLUE)
    ax.set_xticks(np.arange(-0.5, C), minor=True)
    ax.set_yticks(np.arange(-0.5, R), minor=True)
    ax.grid(which="minor", color=SURFACE, lw=2)
    ax.tick_params(which="both", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(t, loc="left", fontsize=12, color=INK, pad=36)
    note(fig, n)
    if name:
        save(fig, name)
    return fig, ax
