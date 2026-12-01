"""Series propias de Uber para el deck, replicando make_charts.py de la tesis (uber_work).

Uso: python datos_empresa.py  -> graficos_empresa.json (misma carpeta)
Fuentes: raw/UBER_kpi.json (8-K y 10-K de Uber), peers_fin.json (ROIC), cifras puntuales citadas en la tesis.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
W = r"<carpeta equity-research>\output\uber_work"
K = json.load(open(os.path.join(W, "raw", "UBER_kpi.json"), encoding="utf-8"))
F = json.load(open(os.path.join(W, "peers_fin.json"), encoding="utf-8"))["companies"]["Uber"]
A, Q = K["annual"], K["quarterly"]
VAL = json.load(open(os.path.join(HERE, "valuation.json"), encoding="utf-8"))
PRECIO = VAL["precio"]


def qes(l):  # "3Q23" -> "3T23"
    return l[0] + "T" + l[2:]


yrs = [str(y) for y in A["years"]]
out = {}

# 1. Reservas (barras) con flecha de CAGR; ingresos y viajes como insignias
def cagr(a, b, n):
    return (b / a) ** (1 / n) - 1


gb = [v / 1000 for v in A["gross_bookings_total"]]
viajes = [v / 1000 for v in A["trips_m"]]
ingr = [v / 1000 for v in A["revenue_total"]]
n = len(yrs) - 1
out["reservas_viajes"] = {
    "tipo": "columnas", "categorias": yrs,
    "series": [["Reservas brutas (USD mil millones)", gb]], "formato": "0",
    "cagr": [{"desde": 0, "hasta": n, "periodos": n, "etiqueta": f"CAGR {yrs[0]}-{yrs[-1][2:]}"}],
    "insignias": [f"Ingresos: {ingr[0]:.0f} → {ingr[-1]:.0f} mil M ({cagr(ingr[0], ingr[-1], n) * 100:+.0f}% anual)",
                  f"Viajes: {viajes[0]:.1f} → {viajes[-1]:.1f} mil M ({cagr(viajes[0], viajes[-1], n) * 100:+.0f}% anual)"],
}

# 2. Mezcla por segmento (area apilada)
out["mezcla"] = {
    "tipo": "area_apilada", "categorias": yrs,
    "series": [["Mobility", [v / 1000 for v in A["gb_mobility_own_calc_sum_of_quarters"]]],
               ["Delivery", [v / 1000 for v in A["gb_delivery_own_calc_sum_of_quarters"]]],
               ["Freight", [v / 1000 for v in A["gb_freight_own_calc_sum_of_quarters"]]]],
    "formato": "0", "etiquetas": False, "eje_valores": True,
}
_mob, _dlv = A["gb_mobility_own_calc_sum_of_quarters"], A["gb_delivery_own_calc_sum_of_quarters"]
out["mezcla"]["insignias"] = [f"Mobility {cagr(_mob[0], _mob[-1], n) * 100:+.0f}% anual",
                              f"Delivery {cagr(_dlv[0], _dlv[-1], n) * 100:+.0f}% anual ({yrs[0]}-{yrs[-1][2:]})"]

# 3. De cada USD 100 de reservas (2T26): conductor/comercio, costos de Uber, beneficio
tr = {"Mobility": 25.4, "Delivery": 19.1}
oi = {"Mobility": 7.6, "Delivery": 3.8}
cats = ["Delivery", "Mobility"]  # barras: la primera queda abajo
out["cien_dolares"] = {
    "tipo": "barras_apiladas", "categorias": cats,
    "series": [["Conductor, repartidor y comercio", [100 - tr[c] for c in cats]],
               ["Costos de Uber (seguro, pagos, soporte, marketing, tecnología)", [tr[c] - oi[c] for c in cats]],
               ["Beneficio del segmento", [oi[c] for c in cats]]],
    "formato": "0.0", "colores": ["gris_claro", "cian", "azul"], "max": 100, "gap": 45,
}

# 4. Beneficio operativo no GAAP por viaje (USD)
pts = [(qes(l), o / t) for l, o, t in zip(Q["labels"], Q["non_gaap_operating_income"], Q["trips_m"]) if o is not None]
out["beneficio_viaje"] = {"tipo": "columnas", "categorias": [p[0] for p in pts],
                          "series": [["Beneficio operativo no GAAP por viaje (USD)", [p[1] for p in pts]]],
                          "formato": "0.00", "min": 0,
                          # 4T24 -> 2T26 = 1.5 anos
                          "cagr": [{"desde": 0, "hasta": len(pts) - 1, "periodos": 1.5}]}

# 5. Crecimiento trimestral: reservas (cc) y viajes
lab = Q["labels"][-8:]
tq = Q["trips_m"]
out["crec_reservas_q"] = {"tipo": "columnas", "categorias": [qes(l) for l in lab],
                          "series": [["Reservas, % interanual cc", Q["gb_yoy_cc_pct"][-8:]]],
                          "formato": '+0"%"', "min": 0, "max": 30,
                          "insignias": [f"Promedio de 8 trimestres: {sum(Q['gb_yoy_cc_pct'][-8:]) / 8:+.0f}%"]}
out["crec_viajes_q"] = {"tipo": "columnas", "categorias": [qes(l) for l in lab],
                        "series": [["Viajes, % interanual", [(tq[i] / tq[i - 4] - 1) * 100
                                                             for i in range(len(tq) - 8, len(tq))]]],
                        "formato": '+0"%"', "min": 0, "max": 30, "colores": ["cian"]}
_v8 = out["crec_viajes_q"]["series"][0][1]
out["crec_viajes_q"]["insignias"] = [f"Promedio de 8 trimestres: {sum(_v8) / 8:+.0f}%"]

# 6. EBITDA ajustado y beneficio operativo no GAAP sobre reservas (trimestral)
out["margen_reservas_q"] = {
    "tipo": "lineas", "categorias": [qes(l) for l in Q["labels"]],
    "series": [["EBITDA ajustado", Q["adj_ebitda_pct_gb"]],
               ["Benef. op. no GAAP", Q["non_gaap_oi_pct_gb"]]],
    "formato": "0.0", "min": 2.5, "max": 5.2, "etiquetas_finales": True, "colores": ["azul", "cian"],
}
_e = Q["adj_ebitda_pct_gb"]
out["margen_reservas_q"]["insignias"] = [f"EBITDA / reservas: {_e[0]:.1f}% → {_e[-1]:.1f}% (+{_e[-1] - _e[0]:.1f} pp en tres años)"]

# 7. Caja, capex, recompras (barras) y acciones diluidas (linea)
x9 = ["2021", "2022", "2023", "2024", "2025", "12m 2T26"]
out["caja_recompras"] = {
    "tipo": "columnas", "categorias": x9,
    "series": [["Flujo operativo", [-0.445, 0.642, 3.585, 7.137, 10.099, 10.424]],
               ["Capex", [0.298, 0.252, 0.223, 0.242, 0.336, 0.308]],
               ["Recompras", [0, 0, 0, 1.252, 6.523, 6.904]]],
    "formato": "0.0", "colores": ["azul", "gris", "cian"], "gap": 60,
    "linea_secundaria": {"nombre": "Acciones diluidas (M)", "valores": [1896, 1975, 2092, 2151, 2120, 2050],
                         "formato": "#,##0", "min": 1500, "max": 2300},
    "insignias": ["Flujo operativo: x16 desde 2022", "Acciones: −4.7% desde el máximo de 2024"],
}

# 8. ROIC frente al costo de capital
ry = ["2021", "2022", "2023", "2024", "2025", "12m"]
roic = F["annual"]["roic"][2:] + [F["current"]["roic_ttm"]]
out["roic"] = {
    "tipo": "columnas", "categorias": ry, "series": [["ROIC", roic]], "formato": '0"%"',
    "colores_puntos": ["rojo" if v < 10 else "azul" for v in roic],
    "linea_secundaria": {"nombre": "Costo de capital ~10%", "valores": [10] * len(ry), "mismo_eje": True,
                         "punteada": True, "sin_etiquetas": True, "color": "gris"},
    "min": -22, "max": 25,
}

# 9. EPS no GAAP (barras) y P/E (linea): el mercado paga menos por mas
eps = [1.82, 2.45, 3.36, 4.41]
pe = [60.32 / 1.82, 81.71 / 2.45, PRECIO / 3.36, PRECIO / 4.41]
out["eps_pe"] = {
    "tipo": "columnas", "categorias": ["2024", "2025", "2026E (consenso)", "2027E (consenso)"],
    "series": [["EPS no GAAP (USD, incluye SBC)", eps]], "formato": "0.00",
    "proyectado_desde": 2, "min": 0, "max": 5.5,
    "linea_secundaria": {"nombre": "P/E (x)", "valores": pe, "formato": '0"x"', "min": 0, "max": 45,
                         "color": "rojo"},
    "insignias": [f"EPS: CAGR {cagr(eps[0], eps[-1], 3) * 100:+.0f}% anual 2024-27E", f"P/E: de {pe[0]:.0f}x a {pe[-1]:.0f}x"],
}

# 10. Robotaxis: cuanto pesan hoy
out["robotaxis"] = {
    "tipo": "barras",
    "categorias": ["Robotaxis en el mundo (% de viajes)", "Viajes autónomos en Uber (% del total)",
                   "Waymo: cuota en Los Ángeles", "Waymo: cuota en San Francisco", "Waymo: cuota en Phoenix"],
    "series": [["Peso de los robotaxis", [0.1, 0.5, 15, 15, 16]]], "formato": '0.0"%"', "min": 0, "max": 20,
    "colores_puntos": ["gris", "azul", "rojo", "rojo", "rojo"],
}

json.dump(out, open(os.path.join(HERE, "graficos_empresa.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("graficos_empresa.json:", list(out))
