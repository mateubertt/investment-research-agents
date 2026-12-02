# -*- coding: utf-8 -*-
"""Bloque de pares de la industria para la tesis UBER (seccion 8).
Datos: peers_fin.json (stockanalysis.com, 30/31-oct-2026; se arma desde raw/*.json) y peers_kpi.json (comunicados de cada empresa).
Pares: Lyft (comparable directo en movilidad), DoorDash, Instacart (DoorDash la compra, 29-oct-2026), Grab, Delivery Hero (Uber la compra)
y Meituan. Usa las funciones peer_* de scripts/charts_lib.py."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
from charts_lib import *
set_out(os.path.join(HERE, "charts"))

TICK = {"Uber": "UBER", "Lyft": "LYFT", "DoorDash": "DASH", "Instacart": "CART", "Grab": "GRAB", "Delivery Hero": "DHER", "Meituan": "MEITUAN"}
FIN = {c: json.load(open(os.path.join(HERE, "raw", t + ".json"), encoding="utf-8")) for c, t in TICK.items()}
json.dump({"asof": "2026-10-30", "source_note": "stockanalysis.com via WebFetch, 31-oct-2026 (Uber 2019-2020 desde XBRL de la SEC). Dinero en millones "
           "de la moneda de reporte (Delivery Hero EUR, Meituan CNY; precio de Meituan en HKD). Margenes/ROIC/yields en %.",
           "companies": FIN}, open(os.path.join(HERE, "peers_fin.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
KPI = json.load(open(os.path.join(HERE, "peers_kpi.json"), encoding="utf-8"))["companies"]

ORDER = ["Uber", "Lyft", "DoorDash", "Instacart", "Grab", "Delivery Hero", "Meituan"]
CO, DIRECT = "Uber", "Lyft"
set_peer_order(ORDER)
YRS = FIN["Uber"]["annual"]["years"]


def ann(co, f):
    return FIN[co]["annual"][f]


def ttm(co, f):
    return FIN[co]["annual"]["ttm"].get(f)


def cur(co, f):
    return FIN[co]["current"].get(f)


def kq(co, f):
    return KPI[co]["quarterly"][f]


def ka(co, f):
    return KPI[co]["annual"][f]


def cagr(a, b, n):
    return None if (a is None or b is None or a <= 0) else ((b / a) ** (1 / n) - 1) * 100


SRC = ("Fuente: stockanalysis.com (30-oct-2026) y comunicados de cada empresa (reservas brutas, EBITDA ajustado). Reservas = Gross Bookings (Uber, Lyft), "
       "Marketplace GOV (DoorDash), GTV (Instacart), GMV on-demand (Grab), GMV (Delivery Hero). Meituan no publica su GMV.")

# ---------- P1. Scorecard ----------
def bk_cagr(c):
    b = ka(c, "bookings")
    if c == "Meituan":
        r = ka(c, "revenue"); return cagr(r[1], r[4], 3)       # ingresos de comercio local (no publica GMV)
    return cagr(b[1], b[4], 3)


def last(v):
    vv = [x for x in v if x is not None]
    return vv[-1] if vv else None


def ttm_bookings(c):
    b = [x for x in kq(c, "bookings") if x is not None]
    return sum(b[-4:]) if len(b) >= 4 else None


cg = [bk_cagr(c) for c in ORDER]
eb = [last(kq(c, "adj_ebitda_pct_bookings")) for c in ORDER]
eb[ORDER.index("Delivery Hero")] = 1.7                         # 1S26, semestral (comunicado de Delivery Hero)
om = [ttm(c, "op_margin") for c in ORDER]
fcfb = [None if ttm_bookings(c) is None else ttm(c, "fcf") / ttm_bookings(c) * 100 for c in ORDER]
sbcr = [ttm(c, "sbc") / ttm(c, "revenue") * 100 if ttm(c, "sbc") else None for c in ORDER]
roic = [cur(c, "roic_ttm") for c in ORDER]
evb = [None if ttm_bookings(c) is None else cur(c, "enterprise_value") / ttm_bookings(c) for c in ORDER]
evb[ORDER.index("Uber")] = 138021 / ttm_bookings("Uber")
evb[ORDER.index("Delivery Hero")] = cur("Delivery Hero", "enterprise_value") / ttm_bookings("Delivery Hero")
def ttm_ebitda(c):
    if c == "Delivery Hero":
        return 903.0                                            # EBITDA ajustado 2025 (EUR), publica semestral
    b, e = kq(c, "bookings"), kq(c, "adj_ebitda_pct_bookings")
    pts = [(x, y) for x, y in zip(b, e) if x is not None and y is not None]
    return sum(x * y / 100 for x, y in pts[-4:]) if len(pts) >= 4 else None


eve = [None if ttm_ebitda(c) is None else (138021 if c == "Uber" else cur(c, "enterprise_value")) / ttm_ebitda(c) for c in ORDER]
pe = [cur(c, "pe_forward") for c in ORDER]
pe[ORDER.index("Uber")] = 65.25 / 3.36                          # EPS no GAAP 2026E de consenso (incluye SBC)
fy = [cur(c, "fcf_yield") for c in ORDER]
shy = [cur(c, "shareholder_yield") for c in ORDER]
peer_scorecard(ORDER, {
    "Crecimiento de\nreservas 2022-25": (cg, True, "{:+.0f}%"),
    "EBITDA aj. /\nreservas (últ. trim.)": (eb, True, "{:.1f}%"),
    "Margen operativo\nGAAP (TTM)": (om, True, "{:.1f}%"),
    "FCF / reservas\n(TTM)": (fcfb, True, "{:.1f}%"),
    "SBC / ingresos\n(TTM)": (sbcr, False, "{:.1f}%"),
    "ROIC\n(TTM)": (roic, True, "{:.0f}%"),
    "EV / reservas\n(TTM)": (evb, False, "{:.2f}x"),
    "EV / EBITDA aj.\n(TTM)": (eve, False, "{:.1f}x"),
    "P/E\nforward": (pe, False, "{:.1f}x"),
    "FCF\nyield": (fy, True, "{:.1f}%"),
    "Rentabilidad al\naccionista": (shy, True, "{:.1f}%")},
    CO, t="La industria en una tabla: Uber gana más por dólar movido que nadie y diluye poco; por reservas es la más cara, por beneficio no",
    n=SRC + " Verde = mejor dentro de cada columna (en SBC, EV y P/E, más bajo es mejor). Meituan: crecimiento de ingresos de comercio local (no publica GMV); "
      "está en pérdidas por la guerra de delivery en China. Delivery Hero: EBITDA del 1S26 (publica semestral). Uber: P/E sobre EPS no GAAP 2026E de consenso (3.36, incluye SBC). "
      "Lyft: P/E forward y ROE distorsionados por un crédito fiscal de ~2,900M en el 4T25. FCF yield de Grab negativo por su cartera de préstamos.",
    name="20_peer_scorecard.png", figsize=(16.5, 5.2))

# ---------- P2. Reservas indexadas 2022 = 100 ----------
X2 = [2022, 2023, 2024, 2025]
idx = {}
for c in ORDER:
    s = ka(c, "revenue") if c == "Meituan" else ka(c, "bookings")
    s = s[1:]
    idx[c] = [v / s[0] * 100 for v in s]
peer_lines(X2, idx, CO, direct=DIRECT, fmt="{:.0f}", hline=100, ylab="Reservas brutas (2022 = 100)",
           t="Reservas indexadas 2022 = 100: Uber +68% en tres años, más que Lyft (+53%) y Grab (+59%); solo DoorDash crece más, con Deliveroo",
           n=SRC + " Meituan: ingresos de comercio local. Delivery Hero en EUR. DoorDash 2025 incluye Deliveroo desde oct-2025 (+5 puntos aprox.).",
           name="21_peer_bookings_index.png")

# ---------- P3. Crecimiento trimestral de reservas ----------
CAL = ["Q3'24", "Q4'24", "Q1'25", "Q2'25", "Q3'25", "Q4'25", "Q1'26", "Q2'26", "Q3'26"]
qser = {}
for c in ORDER:
    if c == "Meituan":
        continue
    labs, vals = kq(c, "labels"), kq(c, "bookings_yoy")
    m = dict(zip(labs, vals))
    qser[c] = [m.get(l) for l in CAL]
peer_lines([l[1] + "T" + l[3:] for l in CAL], qser, CO, direct=DIRECT, fmt="{:+.0f}%", hline=0, ylab="Reservas, % interanual (reportado)",
           t="Uber acelera hasta +24-25% mientras Delivery Hero llegó a caer: solo DoorDash crece más, y con Deliveroo dentro",
           n="Fuente: comunicados de cada empresa. Crecimiento reportado (Uber en moneda constante: +21-22%). DoorDash sin Deliveroo: +23% en el 3T26; "
             "Lyft con FreeNow desde ago-2025. Grab, Uber y Lyft publican el 3T26 el 2, 4 y 5 de noviembre.",
           name="22_peer_quarterly_growth.png", figsize=(9.4, 4.8))

# ---------- P4. Panel de rentabilidad en el tiempo ----------
X = ["2021", "2022", "2023", "2024", "2025", "TTM"]
sl = slice(YRS.index(2021), None)
opm = {c: ann(c, "op_margin")[sl] + [ttm(c, "op_margin")] for c in ORDER}
opm = {c: [None if (v is not None and v < -40) else v for v in vals] for c, vals in opm.items()}   # Grab 2021-22 (-230%, -95%) fuera de escala
rc = {c: ann(c, "roic")[sl] + [cur(c, "roic_ttm")] for c in ORDER}
fcfbk = {}
for c in ORDER:
    if c == "Meituan":
        continue
    b = ka(c, "bookings"); f = ann(c, "fcf")[sl]
    fcfbk[c] = [None if (bb is None or ff is None) else ff / bb * 100 for bb, ff in zip(b, f)] + [fcfb[ORDER.index(c)]]
sbcm = {c: [None if (s is None or r is None) else s / r * 100 for s, r in zip(ann(c, "sbc")[sl], ann(c, "revenue")[sl])] + [sbcr[ORDER.index(c)]] for c in ORDER}
sbcm["Instacart"][2] = None                                     # 2023: SBC de la salida a bolsa (74% de ingresos)
rc["Instacart"][2] = None; rc["Meituan"] = [None if (v is not None and abs(v) > 60) else v for v in rc["Meituan"]]
peer_small_multiples(X, {"Margen operativo GAAP, %": (opm, "{:.0f}%"),
                         "Caja libre / reservas, %": (fcfbk, "{:.1f}%"),
                         "ROIC, %": (rc, "{:.0f}%"),
                         "Compensación en acciones / ingresos, %": (sbcm, "{:.0f}%")},
                     CO, direct=DIRECT, ncols=2,
                     t="Cinco años frente a la industria: Uber pasó de perder 22% a ganar 12% operativo y paga en acciones la mitad que DoorDash o Grab",
                     n="Fuente: stockanalysis.com (márgenes, ROIC, SBC) y comunicados (reservas). Grab 2021-22 fuera del margen operativo (-230% y -95%). Instacart 2023 fuera en SBC y ROIC (salida a bolsa). "
                       "Meituan fuera de caja/reservas (no publica GMV) y del ROIC de 2025-TTM por pérdidas extremas. El margen GAAP de Uber 2024-25 no incluye "
                       "las ganancias por participaciones (están bajo la línea operativa).",
                     name="23_peer_profitability_panel.png", figsize=(11.8, 7.8))

# ---------- P5a. KPI: EBITDA ajustado / reservas, trimestral ----------
CAL5 = ["Q1'24", "Q2'24", "Q3'24", "Q4'24", "Q1'25", "Q2'25", "Q3'25", "Q4'25", "Q1'26", "Q2'26", "Q3'26"]
e5 = {}
for c in ["Uber", "Lyft", "DoorDash", "Instacart", "Grab"]:
    m = dict(zip(kq(c, "labels"), kq(c, "adj_ebitda_pct_bookings")))
    e5[c] = [m.get(l) for l in CAL5]
peer_lines([l[1] + "T" + l[3:] for l in CAL5], e5, CO, direct=DIRECT, fmt="{:.1f}%", ylab="EBITDA ajustado / reservas, %",
           t="El KPI del sector: Uber gana 4.9 centavos por dólar movido, 50% más que DoorDash, Instacart o Lyft, y sigue subiendo",
           n="Fuente: comunicados de cada empresa (EBITDA ajustado según su propia definición, excluye SBC). Cálculo propio sobre reservas. "
             "Delivery Hero: 1.7% en el 1S26 (semestral). Meituan no publica GMV.", name="24_peer_ebitda_on_bookings.png", figsize=(9.4, 4.8))

# ---------- P5b. KPI: volumen y usuarios, ultimo trimestre ----------
vol_names = ["Uber: viajes", "Uber: usuarios activos mensuales", "Lyft: viajes", "Lyft: usuarios activos",
             "DoorDash: pedidos", "Instacart: pedidos", "Grab: usuarios activos mensuales"]


def yoy_last(c, f):
    v = [x for x in kq(c, f)]
    return (v[-1] / v[-5] - 1) * 100 if (v[-1] and v[-5]) else None


vg = [yoy_last("Uber", "volume"), yoy_last("Uber", "users"), yoy_last("Lyft", "volume"), yoy_last("Lyft", "users"),
      yoy_last("DoorDash", "volume"), yoy_last("Instacart", "volume"), yoy_last("Grab", "users")]
peer_bars(vol_names, vg, fmt="{:+.0f}%", colors=[BLUE, BLUE, ORANGE, ORANGE, PURPLE, GOLD, AQUA],
          extra=["2T26, 3,867M", "208M", "2T26, con FreeNow", "30.5M", "3T26, con Deliveroo (+17% sin)", "3T26", "2T26, 53.9M"],
          t="Volumen: Uber crece 18% en viajes sobre 3,900 millones por trimestre, más que Lyft (+12%) con FreeNow dentro",
          n="Fuente: comunicados de cada empresa, crecimiento interanual del último trimestre publicado. Delivery Hero y Meituan no publican series comparables.",
          name="26_peer_volume_growth.png", figsize=(8.8, 4.4), xlim=(0, 38))

# ---------- P6. Acciones: variacion en 12 meses ----------
shc = [cur(c, "shares_change_yoy") for c in ORDER]
peer_bars(ORDER, [-v for v in shc], fmt="{:+.1f}%", colors=[peer_colors(ORDER, CO, DIRECT)[c] for c in ORDER],
          extra=["recompra 6,900M en 12 meses" , "", "", "recompra 2,050M", "emite pese a recomprar", "emite (salida a bolsa de Talabat)", ""],
          t="¿Devuelve caja o diluye? Uber reduce un 2% sus acciones al año, menos que Lyft (5%) e Instacart (11%); Grab y Delivery Hero diluyen",
          n="Fuente: stockanalysis.com, variación de las acciones en circulación en 12 meses (positivo = reducción). Uber: el 2T26 recompró solo 510M porque "
            "destinó ~4,000M a acciones de Delivery Hero; autorización restante ~15,700M.", name="25_peer_shares.png", figsize=(8.6, 4.4), xlim=(-8, 16))

# ---------- P7. EV / reservas en el tiempo ----------
X7 = ["2022", "2023", "2024", "2025", "oct-26"]
uber_ev = [49322 + 4000, 67.77 * 1933, 36.35 * 3536, 26.83 * 6312, 138021]
evh = {"Uber": [e / b for e, b in zip(uber_ev, ka("Uber", "bookings")[1:] + [ttm_bookings("Uber")])]}
for c in ["Lyft", "DoorDash", "Instacart", "Grab", "Delivery Hero"]:
    evs = ann(c, "ev_sales")[YRS.index(2022):]; rev = ann(c, "revenue")[YRS.index(2022):]; bk = ka(c, "bookings")[1:]
    evh[c] = [None if (e is None or b is None) else e * r / b for e, r, b in zip(evs, rev, bk)] + [evb[ORDER.index(c)]]
peer_lines(X7, evh, CO, direct=DIRECT, fmt="{:.2f}x", ylab="Valor de empresa / reservas brutas (x)",
           t="El mercado paga 0.64 dólares por cada dólar que mueve Uber, un tercio menos que en 2023; DoorDash bajó de 0.94 a 0.59",
           n=SRC + " EV/ventas de stockanalysis x ingresos / reservas al cierre de cada año (cálculo propio). Uber 2022: capitalización + ~4,000M de deuda neta (aproximado). "
                   "oct-26: EV actual / reservas de los últimos 4 trimestres. El EV de Uber no incluye la deuda de la compra de Delivery Hero.",
           name="27_peer_ev_bookings_history.png")

# ---------- P8. Multiplo frente a crecimiento y frente a rentabilidad ----------
sc_names = ["Uber", "Lyft", "DoorDash", "Instacart", "Grab", "Delivery Hero"]
peer_scatter(sc_names, [cg[ORDER.index(c)] for c in sc_names], [eve[ORDER.index(c)] for c in sc_names], CO, direct=DIRECT,
             xlab="Crecimiento anual de reservas 2022-2025 (CAGR, %)", ylab="EV / EBITDA ajustado TTM (x)", xfmt="{:+.0f}%", yfmt="{:.1f}x",
             t="Por beneficio, Uber cotiza algo por debajo de la recta de los pares: 13.7x EBITDA frente a 21.5x de DoorDash",
             n=SRC + " EBITDA ajustado de los últimos 4 trimestres según la definición de cada empresa (excluye SBC). Delivery Hero: EBITDA 2025 en EUR. "
                     "Recta de los pares sin Uber (mínimos cuadrados, cinco puntos: referencia, no ley). Meituan fuera (no publica GMV y está en pérdidas).",
             name="28_peer_ev_vs_growth.png")
peer_scatter(sc_names, [eb[ORDER.index(c)] for c in sc_names], [evb[ORDER.index(c)] for c in sc_names], CO, direct=DIRECT, fit=False,
             xlab="EBITDA ajustado / reservas, último trimestre (%)", ylab="EV / reservas TTM (x)", xfmt="{:.1f}%", yfmt="{:.2f}x",
             t="La prima de Uber por dólar movido la explica el margen: gana 4.9 centavos; el resto del sector, entre 1.7 y 3.3",
             n=SRC + " Delivery Hero: EBITDA del 1S26. Meituan fuera.", name="29_peer_ev_vs_margin.png")

px = [cg[ORDER.index(c)] for c in sc_names if c != CO]; py = [eve[ORDER.index(c)] for c in sc_names if c != CO]
m, b = np.polyfit(px, py, 1)
print("EV/EBITDA:", {c: None if v is None else round(v, 1) for c, v in zip(ORDER, eve)})
print("Recta de pares: EV/EBITDA en el CAGR de Uber =", round(m * cg[0] + b, 2))
print("CAGR:", {c: None if v is None else round(v, 1) for c, v in zip(ORDER, cg)})
print("EV/bookings:", {c: None if v is None else round(v, 2) for c, v in zip(ORDER, evb)})
print("EBITDA/bookings:", dict(zip(ORDER, eb)))
print("FCF/bookings:", {c: None if v is None else round(v, 1) for c, v in zip(ORDER, fcfb)})
print("SBC/rev:", {c: None if v is None else round(v, 1) for c, v in zip(ORDER, sbcr)})
print("PE:", {c: None if v is None else round(v, 1) for c, v in zip(ORDER, pe)})
print("vol:", dict(zip(vol_names, [None if v is None else round(v, 1) for v in vg])))
print("shares chg:", dict(zip(ORDER, shc)))
print("EV hist:", {c: [None if x is None else round(x, 2) for x in v] for c, v in evh.items()})
print("idx:", {c: [round(x) for x in v] for c, v in idx.items()})
