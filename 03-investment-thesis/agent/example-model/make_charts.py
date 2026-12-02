# -*- coding: utf-8 -*-
"""Graficos de la tesis UBER (empresa, unidad, valoracion). Datos: raw/UBER_kpi.json (8-K de Uber), raw/UBER.json (stockanalysis),
model_output.json (uber_model.py) y bank_dcf_output.json (bank_dcf.py). El bloque de pares va en make_peer_charts.py."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
from charts_lib import *
set_out(os.path.join(HERE, "charts"))

K = json.load(open(os.path.join(HERE, "raw", "UBER_kpi.json"), encoding="utf-8"))
F = json.load(open(os.path.join(HERE, "raw", "UBER.json"), encoding="utf-8"))
M = json.load(open(os.path.join(HERE, "model_output.json"), encoding="utf-8"))
B = json.load(open(os.path.join(HERE, "bank_dcf_output.json"), encoding="utf-8"))
A, Q = K["annual"], K["quarterly"]
PRICE = 65.25
SRC_K = "Fuente: comunicados de resultados de Uber (8-K, ex. 99.1) y 10-K."
base = M["scenarios"]["Base"]["rows"]

# 1. Reservas brutas y viajes 2019-2026E
yrs = [str(y) for y in A["years"]] + ["2026E"]
gb = [v / 1000 for v in A["gross_bookings_total"]] + [base[0]["gb"]]
trips = [v / 1000 for v in A["trips_m"]] + [None]
trips[-1] = (Q["trips_m"][-4] + Q["trips_m"][-3] + Q["trips_m"][-2] + Q["trips_m"][-1]) / 1000 * 1.06   # 1S26 real + 2S26 estimado
bars_with_line(yrs, gb, line=trips, ylab="Reservas brutas (USD miles de millones)", ylab2="Viajes (miles de millones)",
               t="De 65,000 a 236,000 millones en reservas: Uber triplicó su tamaño desde 2019 y los viajes se duplicaron",
               n=SRC_K + " 2026E: 1S26 real + guía 3T26 + 4T26 propio. Viajes 2026E: últimos 4 trimestres +6% (cálculo propio). 2020: pandemia.",
               name="1_gb_trips.png", fmt="{:.0f}", fmt2="{:.1f}", highlight_last=True, ylim2=(0, 24))

# 2. Crecimiento trimestral de reservas (moneda constante) y viajes
lab = Q["labels"][-8:]
bars_two_panel(lab, Q["gb_yoy_cc_pct"][-8:], lab, [(Q["trips_m"][i] / Q["trips_m"][i - 4] - 1) * 100 for i in range(len(Q["trips_m"]) - 8, len(Q["trips_m"]))],
               t1="Reservas brutas, % interanual en moneda constante", t2="Viajes, % interanual",
               t="Ocho trimestres sin bajar del 18%: el crecimiento de Uber no se ha frenado por los robotaxis",
               n=SRC_K + " El 3T25 incluye Trendyol Go (~1 punto). Guía 3T26: +18% a +22% en moneda constante.", name="2_quarterly_growth.png", last_grey=False)

# 3. Margen sobre reservas: EBITDA ajustado y OI no GAAP
labq = Q["labels"]
lines_simple(labq, {"EBITDA ajustado / reservas": Q["adj_ebitda_pct_gb"],
                    "Beneficio operativo no GAAP / reservas (incluye SBC)": Q["non_gaap_oi_pct_gb"]},
             t="Cada trimestre gana un poco más por dólar movido: del 3.1% al 4.9% en EBITDA en tres años",
             n=SRC_K + " Uber cambió de métrica en 2026: el beneficio operativo no GAAP descuenta la compensación en acciones y la D&A. "
                       "3T23-3T24 y 3T25 no publicados en esa métrica.", name="3_margin_on_gb.png", ylab="% de las reservas brutas", fmt="{:.1f}",
             colors=[BLUE, ORANGE], figsize=(9.0, 4.4))

# 4. La economia de 100 dolares de reservas (2T26) y el beneficio por viaje
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.4, 4.4), gridspec_kw={"width_ratios": [1.15, 1]})
cats = ["Mobility", "Delivery"]
earner = [100 - 25.4, 100 - 19.1]          # lo que no es ingreso de Uber: conductor, repartidor, restaurante (2T26)
costs = [25.4 - 7.6, 19.1 - 3.8]
oi = [7.6, 3.8]
a1.barh(cats, earner, color=GREY, label="Conductor, repartidor y comercio", height=0.55, zorder=3)
a1.barh(cats, costs, left=earner, color=ORANGE, label="Costes de Uber (seguro, pagos, soporte, marketing, tecnología)", height=0.55, zorder=3)
a1.barh(cats, oi, left=[e + c for e, c in zip(earner, costs)], color=BLUE, label="Beneficio operativo del segmento", height=0.55, zorder=3)
for i in range(2):
    a1.text(earner[i] / 2, i, f"{earner[i]:.0f}", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
    a1.text(earner[i] + costs[i] / 2, i, f"{costs[i]:.1f}", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
    a1.text(101, i, f"{oi[i]:.1f}", va="center", color=BLUE, fontsize=10, fontweight="bold")
a1.set_xlim(0, 108); style(a1, "x"); a1.invert_yaxis(); a1.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1)
a1.set_title("De cada USD 100 de reservas (2T26)", loc="left", fontsize=10.5, color=INK)
oi_trip = [None if o is None else o / t for o, t in zip(Q["non_gaap_oi_pct_gb"], Q["trips_m"])]
oi_trip = [None if Q["non_gaap_operating_income"][i] is None else Q["non_gaap_operating_income"][i] / Q["trips_m"][i] for i in range(len(labq))]
gbt = Q["gb_per_trip_usd_own_calc"]
xi = [i for i, v in enumerate(oi_trip) if v is not None]
bb = a2.bar([labq[i] for i in xi], [oi_trip[i] for i in xi], color=BLUE, width=0.6, zorder=3)
label_bars(a2, bb, "{:.2f}")
style(a2); a2.set_ylabel("Beneficio operativo no GAAP por viaje (USD)"); a2.tick_params(axis="x", labelsize=8, rotation=45)
a2.set_ylim(0, 0.7)
a2.set_title(f"Beneficio por viaje: de 0.43 a 0.55 dólares (reserva media {gbt[-1]:.0f})", loc="left", fontsize=10.5, color=INK)
note(fig, SRC_K + " Take rate = ingresos / reservas del 2T26 (Mobility 25.4% tras el cambio de modelo en el Reino Unido, ~30% antes; Delivery 19.1%). "
     "Beneficio del segmento antes de 1.9 puntos de costes corporativos y de plataforma. Por viaje: beneficio operativo no GAAP consolidado / viajes (cálculo propio).")
save(fig, "4_unit_economics.png")

# 5. Robotaxis: cuanto pesan hoy
names = ["Waymo: cuota de reservas\nen Phoenix (jun-26)", "Waymo en San Francisco", "Waymo en Los Ángeles", "Viajes autónomos en Uber\n(% de sus viajes)", "Robotaxis en el mundo\n(% de los viajes, feb-26)"]
vals = [16.0, 15.0, 15.0, 0.5, 0.1]
peer_bars(names, vals, fmt="{:.1f}%", colors=[RED, RED, RED, BLUE, GREY],
          t="Donde Waymo opera ya tiene el 15-16% del mercado; en Uber los robotaxis son menos del 0.5% de los viajes",
          n="Fuentes: YipitData vía Business Insider (ago-2026), Uber (call 2T26: 'cientos de miles' de viajes autónomos por semana sobre ~300M; prepared remarks 4T25). "
            "Waymo: >500,000 viajes pagados por semana en 14 ciudades (sep-2026).", name="5_av_share.png", figsize=(8.4, 4.2), xlim=(0, 20))

# 6. Mezcla de reservas por segmento
X6 = list(range(len(A["years"]) + 1))
mob = [v / 1000 for v in A["gb_mobility_own_calc_sum_of_quarters"]] + [base[0]["gb_mob"]]
dlv = [v / 1000 for v in A["gb_delivery_own_calc_sum_of_quarters"]] + [base[0]["gb_dlv"]]
frt = [v / 1000 for v in A["gb_freight_own_calc_sum_of_quarters"]] + [base[0]["gb_frt"]]
fig, ax = stacked_area(X6, [mob, dlv, frt], ["Mobility", "Delivery", "Freight"], ylab="Reservas brutas (USD miles de millones)",
                       t="Dos negocios casi del mismo tamaño: Delivery ya es el 47% de las reservas y crece más rápido que Mobility",
                       n=SRC_K + " Suma de trimestres (cálculo propio). 2026E del modelo.", total_fmt="{:.0f}", total_div=1.0)
ax.set_xticks(X6); ax.set_xticklabels([str(y) for y in A["years"]] + ["2026E"])
save(fig, "6_segment_mix.png")

# 8. EPS no GAAP y multiplo implicito
x8 = ["2024", "2025", "2026E", "2027E (consenso)"]
eps8 = [1.82, 2.45, base[0]["eps"], 4.41]
pe8 = [60.32 / 1.82, 81.71 / 2.45, PRICE / base[0]["eps"], PRICE / 4.41]
bars_with_line(x8, eps8, line=pe8, ylab="EPS no GAAP (USD, incluye SBC)", ylab2="P/E (x)", fmt="{:.2f}", fmt2="{:.0f}x",
               t="El beneficio por acción sube 35% al año y el múltiplo bajó de 33x a 20x: el mercado paga menos por más",
               n="Fuentes: Uber (EPS no GAAP 2024-2025), consenso stockanalysis (2027E: 4.41), modelo propio (2026E). P/E con el precio de cierre de cada año y 65.25 (30-oct-2026) para 2026E-2027E.",
               name="8_eps_pe.png", figsize=(8.2, 4.4), ylim2=(0, 45))

# 9. Caja, recompras y acciones
x9 = ["2021", "2022", "2023", "2024", "2025", "TTM 2T26"]
cfo = [-445, 642, 3585, 7137, 10099, 10424]
capex = [298, 252, 223, 242, 336, 308]
bbk = [0, 0, 0, 1252, 6523, 6904]
sh = [1896, 1975, 2092, 2151, 2120, 2050]
fig, ax = plt.subplots(figsize=(8.6, 4.4)); xi = np.arange(len(x9)); w = 0.27
for j, (labl, s, c) in enumerate([("Flujo operativo", cfo, BLUE), ("Capex", capex, ORANGE), ("Recompras", bbk, PURPLE)]):
    bars = ax.bar(xi + (j - 1) * w, s, w, color=c, label=labl, zorder=3)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, max(b.get_height(), 0), f"{b.get_height() / 1000:.1f}", ha="center", va="bottom", fontsize=7.5, color=INK2)
ax.axhline(0, color=MUTED, lw=0.8); ax.set_xticks(xi); ax.set_xticklabels(x9); style(ax); ax.set_ylabel("USD millones")
ax2 = twin(ax, INK); ax2.plot(xi, sh, color=INK, lw=2, marker="o", label="Acciones diluidas (M)")
for i, v in enumerate(sh):
    ax2.text(i, v, f" {v:.0f}", fontsize=8, color=INK, va="bottom")
ax2.set_ylim(1700, 2300); ax2.set_ylabel("Acciones (M)")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left", fontsize=8.5, ncol=2)
title(ax, "De quemar caja a generar 10,000 millones al año con capex casi nulo; las recompras empezaron en 2024")
note(fig, SRC_K + " Etiquetas en miles de millones. Acciones diluidas promedio ponderado (2T26 trimestral). 2T26: recompras de solo 0.5 por la compra de acciones de Delivery Hero (~4.0).")
save(fig, "9_cash_buybacks.png")

# 10. Heatmap WACC x P/E (modelo)
sw = M["sens_wacc"]
heatmap(sw["grid"], [f"{w:.0%}" for w in sw["rows"]], [f"{p:.0f}x" for p in sw["cols"]], PRICE, row_lab="Tasa de descuento", col_lab="P/E de salida 2030",
        base=(1, 2), t="Valor hoy por acción, caso base: con 10% y 18x vale 103; a 13% y 12x sigue en 67",
        n="Modelo propio (uber_model.py): caja del dueño (FCF - SBC) 4T26-2030, menos el pago por Delivery Hero, más beneficio neto 2030 x P/E, participaciones y deuda neta de hoy.",
        name="10_dcf_heatmap.png")

# 11. Escenarios
S = M["scenarios"]
labels = [f"USD {S[k]['per_share']:.0f} hoy ({S[k]['per_share'] / PRICE - 1:+.0%})\nprecio 2030E USD {S[k]['p_end']:.0f} -> TIR {S[k]['irr']:+.0%}" for k in ["Bear", "Base", "Bull"]]
scenario_dumbbell(["Bajista", "Base", "Alcista"], [S[k]["per_share"] for k in ["Bear", "Base", "Bull"]], PRICE, labels,
                  t="El bajista (robotaxis propios en las grandes ciudades) vale 34; el base 103; el alcista 163",
                  n="Modelo propio. TIR a 4.2 años con salida a 12x / 18x / 22x el EPS no GAAP 2030 más participaciones. Probabilidades 30/45/25: valor ponderado USD 97.",
                  name="11_scenarios.png", xlim=(20, 240), figsize=(8.6, 3.8))

# 12. ROIC frente al coste de capital
ry = ["2021", "2022", "2023", "2024", "2025", "TTM"]
roic = F["annual"]["roic"][2:] + [F["annual"]["ttm"]["roic"]]
fig, ax = plt.subplots(figsize=(8.0, 4.2))
b = ax.bar(ry, roic, color=[RED if v < 10 else BLUE for v in roic], width=0.6, zorder=3)
label_bars(ax, b, "{:.0f}%")
ax.axhline(10, color=ORANGE, lw=1.6, ls="--"); ax.text(-0.3, 11, "Coste de capital ~10%", color=ORANGE, fontsize=8.5)
ax.axhline(0, color=MUTED, lw=0.8); style(ax); ax.set_ylabel("ROIC (%)")
title(ax, "El ROIC pasó de -19% a 19% en cuatro años: desde 2024 Uber gana más que su coste de capital")
note(fig, "Fuente: stockanalysis.com (ROIC con la misma definición para todos los pares). El ROIC GAAP de 2024-2025 está algo inflado por beneficios no operativos; con el OI no GAAP el orden de magnitud es similar.")
save(fig, "12_roic.png")

# 13. Construccion de reservas, caso base
X13 = list(range(6))
m13 = [97.5] + [r["gb_mob"] for r in base]; d13 = [90.9] + [r["gb_dlv"] for r in base]; f13 = [5.1] + [r["gb_frt"] for r in base]
fig, ax = stacked_area(X13, [m13, d13, f13], ["Mobility", "Delivery", "Freight"], ylab="Reservas brutas (USD miles de millones)",
                       t="Caso base: de 193,000 a 394,000 millones en reservas en 2030 (+15% al año), sin contar Delivery Hero",
                       n="Modelo propio. Mobility +21% en 2026 y 16/14/12/11% después; Delivery +23% y 18/15/13/12%. Las reservas de Delivery Hero no están sumadas.",
                       total_fmt="{:.0f}", total_div=1.0)
ax.set_xticks(X13); ax.set_xticklabels(["2025", "2026E", "2027E", "2028E", "2029E", "2030E"])
save(fig, "13_gb_build.png")

# 14. Lo que descuenta el precio: crecimiento de Mobility x P/E
sm = M["sens_mob"]
heatmap(sm["grid"], [f"{g:+.0%}" for g in sm["rows"]], [f"{p:.0f}x" for p in sm["cols"]], PRICE, row_lab="Crecimiento anual de Mobility 2027-30",
        col_lab="P/E de salida 2030", base=(3, 2),
        t="Lo que descuenta el precio: Mobility creciendo 3-6% al año desde 2027 y un múltiplo de 12-15x",
        n="Modelo propio, caso base con el resto de supuestos fijos (Delivery, márgenes, recompras). Valor hoy por acción descontado al 10%.",
        name="14_implied_mobility.png")

# 15. DCF estilo banca: grilla WACC x EV/EBITDA
g = B["grid"]
heatmap(g["vals"], [f"{w:.0%}" for w in g["rows"]], [f"{m:.0f}x" for m in g["cols"]], PRICE, row_lab="WACC", col_lab="EV/EBITDA de salida 2030",
        base=(1, 2), t="DCF estilo banca: 113 por acción con 10% y 13x; incluso al 15% y 10x da 76",
        n="bank_dcf.py: EBITDA ajustado - SBC - D&A - impuestos de caja - capex (incluida la flota autónoma) = FCF después de SBC 4T26-2030; "
          "valor terminal = EBITDA 2030 x múltiplo; menos deuda neta, pago y deuda de Delivery Hero; más participaciones.",
        name="15_bank_dcf_heatmap.png")

# 16. Guia frente a resultado (seccion 18)
gh = K["guidance"]["guidance_history_vs_actual"]["rows"]
qs = [r[0] for r in gh if r[3] is not None]
lo = [r[1] / 1000 for r in gh if r[3] is not None]; hi = [r[2] / 1000 for r in gh if r[3] is not None]; ac = [r[3] / 1000 for r in gh if r[3] is not None]
fig, ax = plt.subplots(figsize=(9.0, 4.4))
for i in range(len(qs)):
    ax.plot([i, i], [lo[i], hi[i]], color=GREY, lw=9, solid_capstyle="butt", zorder=2, alpha=0.6)
    ax.scatter([i], [ac[i]], color=BLUE if ac[i] >= hi[i] - 0.05 * (hi[i] - lo[i]) else AQUA, s=60, zorder=3)
    ax.text(i + 0.12, ac[i], f"{(ac[i] - lo[i]) / (hi[i] - lo[i]) * 100:.0f}%", fontsize=8, color=INK2, va="center")
ax.set_xticks(range(len(qs))); ax.set_xticklabels(qs); style(ax); ax.set_ylabel("Reservas brutas (USD miles de millones)")
title(ax, "Once trimestres de guía: nunca por debajo del rango, y los últimos cuatro en el techo o por encima")
note(fig, "Fuente: sección Outlook de cada comunicado de Uber frente al resultado del trimestre siguiente. Barra gris = rango guiado; punto = resultado; "
          "% = posición dentro del rango (100% = techo). Azul = en el techo o por encima. Reservas reportadas en dólares (no en moneda constante).")
save(fig, "16_guidance_vs_actual.png")
print("ok")
