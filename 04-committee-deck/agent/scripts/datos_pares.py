"""Prepara las series comparativas de pares para el deck (graficos nativos y editables).

Lee los archivos que deja equity-research-skill en <ticker>_work:
  peers_fin.json  (stockanalysis: anual, TTM y metricas actuales por empresa)
  peers_kpi.json  (comunicados: reservas/GMV, EBITDA ajustado sobre reservas, volumen, usuarios)
y replica los calculos de los graficos de pares de la tesis.

Uso:
    python datos_pares.py --work "<...>/output/uber_work" --empresa Uber --directo Lyft \
                          --out output/UBER/graficos_pares.json [--overrides overrides.json]

overrides.json (opcional) corrige datos puntuales igual que la tesis, p. ej.:
    {"ebitda_reservas": {"Delivery Hero": 1.7},   # % ultimo periodo (publica semestral)
     "ebitda_ttm": {"Delivery Hero": 903},         # EBITDA ajustado TTM en moneda local
     "ev": {"Uber": 138021},                       # valor de empresa usado en la tesis
     "pe_forward": {"Uber": 19.4},
     "excluir_dispersion": ["Meituan"]}

Salida: un JSON cuyas claves se usan en deck.json con {"$ref": "graficos_pares.json#clave"}.
Cada clave trae un dict de grafico listo para TesisEngine (categorias, series, formato, ...).
"""
import argparse
import json
import os
import re


def _q_key(label):
    """"Q3'24" -> (2024, 3); "3Q24" -> (2024, 3)"""
    m = re.match(r"Q(\d)'(\d{2})", label) or re.match(r"(\d)Q(\d{2})", label)
    return (2000 + int(m.group(2)), int(m.group(1))) if m else (0, 0)


def _q_es(label):
    y, q = _q_key(label)
    return f"{q}T{str(y)[2:]}"


def _last(v):
    vv = [x for x in v if x is not None]
    return vv[-1] if vv else None


def _cagr(a, b, n):
    return None if (a is None or b is None or a <= 0 or n <= 0) else ((b / a) ** (1 / n) - 1) * 100


def _clip(v, lim):
    return None if (v is None or abs(v) > lim) else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--empresa", required=True)
    ap.add_argument("--directo", help="Comparable directo (se destaca en segundo color)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--overrides")
    a = ap.parse_args()

    FIN = json.load(open(os.path.join(a.work, "peers_fin.json"), encoding="utf-8"))["companies"]
    KPI = json.load(open(os.path.join(a.work, "peers_kpi.json"), encoding="utf-8"))["companies"]
    OV = json.load(open(a.overrides, encoding="utf-8")) if a.overrides else {}
    orden = [a.empresa] + [c for c in KPI if c != a.empresa]
    E = a.empresa

    def ann(c, f):
        return FIN[c]["annual"].get(f) or []

    def ttm(c, f):
        return FIN[c]["annual"].get("ttm", {}).get(f)

    def cur(c, f):
        return FIN[c]["current"].get(f)

    def kq(c, f):
        return KPI[c]["quarterly"].get(f) or []

    def ka(c, f):
        return KPI[c]["annual"].get(f) or []

    def tiene_reservas(c):
        return any(x is not None for x in ka(c, "bookings"))

    def ttm_reservas(c):
        b = [x for x in kq(c, "bookings") if x is not None]
        return sum(b[-4:]) if len(b) >= 4 else None

    def ttm_ebitda(c):
        if c in OV.get("ebitda_ttm", {}):
            return OV["ebitda_ttm"][c]
        pts = [(x, y) for x, y in zip(kq(c, "bookings"), kq(c, "adj_ebitda_pct_bookings"))
               if x is not None and y is not None]
        return sum(x * y / 100 for x, y in pts[-4:]) if len(pts) >= 4 else None

    def ev(c):
        return OV.get("ev", {}).get(c, cur(c, "enterprise_value"))

    # ── indicadores actuales (tabla de la industria) ──
    def cagr_reservas(c):
        s = ka(c, "bookings") if tiene_reservas(c) else ka(c, "revenue")
        s = [x for x in s if x is not None]
        return _cagr(s[-4], s[-1], 3) if len(s) >= 4 else None

    ind = {}
    for c in orden:
        tb = ttm_reservas(c)
        te = ttm_ebitda(c)
        rev = ttm(c, "revenue")
        ind[c] = {
            "cagr_reservas": cagr_reservas(c),
            "ebitda_reservas": OV.get("ebitda_reservas", {}).get(c, _last(kq(c, "adj_ebitda_pct_bookings"))),
            "margen_operativo": ttm(c, "op_margin"),
            "fcf_reservas": None if (tb is None or ttm(c, "fcf") is None) else ttm(c, "fcf") / tb * 100,
            "sbc_ingresos": None if not (ttm(c, "sbc") and rev) else ttm(c, "sbc") / rev * 100,
            "roic": cur(c, "roic_ttm"),
            "ev_reservas": None if (tb is None or ev(c) is None) else ev(c) / tb,
            "ev_ebitda": None if (te is None or ev(c) is None) else ev(c) / te,
            "pe_forward": OV.get("pe_forward", {}).get(c, cur(c, "pe_forward")),
            "fcf_yield": cur(c, "fcf_yield"),
            "rentab_accionista": cur(c, "shareholder_yield"),
            "reduccion_acciones": None if cur(c, "shares_change_yoy") is None else -cur(c, "shares_change_yoy"),
        }

    col_defs = [
        ("Crec. reservas 22-25", "cagr_reservas", True, '+0"%"'),
        ("EBITDA / reservas", "ebitda_reservas", True, '0.0"%"'),
        ("Margen op. GAAP", "margen_operativo", True, '0.0"%"'),
        ("FCF / reservas", "fcf_reservas", True, '0.0"%"'),
        ("SBC / ingresos", "sbc_ingresos", False, '0.0"%"'),
        ("ROIC", "roic", True, '0"%"'),
        ("EV / reservas", "ev_reservas", False, '0.00"x"'),
        ("EV / EBITDA", "ev_ebitda", False, '0.0"x"'),
        ("P/E forward", "pe_forward", False, '0.0"x"'),
        ("FCF yield", "fcf_yield", True, '0.0"%"'),
    ]
    out = {"empresa": E, "directo": a.directo, "orden": orden, "indicadores": ind}
    out["tabla_industria"] = {
        "filas": orden,
        "columnas": [{"nombre": n, "valores": [ind[c][k] for c in orden], "mejor_alto": hi, "formato": f}
                     for n, k, hi, f in col_defs],
    }

    def series_dict(dic, fmt, **kw):
        g = {"tipo": "lineas", "resaltar": E, "directo": a.directo, "etiquetas_finales": True,
             "formato": fmt}
        g.update(kw)
        g["series"] = [[c, v] for c, v in dic.items() if any(x is not None for x in v)]
        return g

    # ── reservas indexadas (ultimos 4 anos = 100) ──
    years = KPI[E]["annual"]["years"]
    idx = {}
    for c in orden:
        s = ka(c, "bookings") if tiene_reservas(c) else ka(c, "revenue")
        s = s[-4:]
        if len(s) == 4 and s[0]:
            idx[c] = [None if v is None else v / s[0] * 100 for v in s]
    out["indice_reservas"] = series_dict(idx, "0", categorias=[str(y) for y in years[-4:]], min=90)

    # ── crecimiento trimestral de reservas ──
    labs = sorted({l for c in orden for l in kq(c, "labels")}, key=_q_key)[-9:]
    qs = {}
    for c in orden:
        m = dict(zip(kq(c, "labels"), kq(c, "bookings_yoy")))
        if any(m.get(l) is not None for l in labs):
            qs[c] = [m.get(l) for l in labs]
    out["crecimiento_trimestral"] = series_dict(qs, '+0"%"', categorias=[_q_es(l) for l in labs])

    # ── EBITDA ajustado / reservas trimestral ──
    labs11 = sorted({l for c in orden for l in kq(c, "labels")}, key=_q_key)[-11:]
    eb = {}
    for c in orden:
        m = dict(zip(kq(c, "labels"), kq(c, "adj_ebitda_pct_bookings")))
        vals = [m.get(l) for l in labs11]
        if sum(v is not None for v in vals) >= 4:
            eb[c] = vals
    out["ebitda_reservas_trimestral"] = series_dict(eb, "0.0", categorias=[_q_es(l) for l in labs11], min=1)

    # ── panel de rentabilidad en el tiempo ──
    fy = FIN[E]["annual"]["years"]
    i0 = fy.index(2021) if 2021 in fy else max(0, len(fy) - 5)
    cats = [str(y) for y in fy[i0:]] + ["12m"]

    def serie(c, f, lim=60):
        return [_clip(v, lim) for v in ann(c, f)[i0:]] + [_clip(ttm(c, f) if f != "roic" else cur(c, "roic_ttm"), lim)]

    panel = {}
    panel["margen_operativo"] = series_dict({c: serie(c, "op_margin") for c in orden}, '0"%"',
                                            categorias=cats, titulo="Margen operativo GAAP, %")
    panel["roic"] = series_dict({c: serie(c, "roic") for c in orden}, '0"%"', categorias=cats, titulo="ROIC, %")
    fcfb = {}
    for c in orden:
        if not tiene_reservas(c):
            continue
        bk = ka(c, "bookings")
        f = ann(c, "fcf")[i0:]
        bk = bk[-len(f):] if len(bk) >= len(f) else [None] * (len(f) - len(bk)) + bk
        fcfb[c] = [None if (b is None or x is None) else _clip(x / b * 100, 30) for b, x in zip(bk, f)] + \
                  [ind[c]["fcf_reservas"]]
    panel["fcf_reservas"] = series_dict(fcfb, '0.0"%"', categorias=cats, titulo="Caja libre / reservas, %")
    sbc = {}
    for c in orden:
        s, r = ann(c, "sbc")[i0:], ann(c, "revenue")[i0:]
        sbc[c] = [None if (x is None or y in (None, 0)) else _clip(x / y * 100, 40) for x, y in zip(s, r)] + \
                 [_clip(ind[c]["sbc_ingresos"], 40)]
    panel["sbc_ingresos"] = series_dict(sbc, '0"%"', categorias=cats, titulo="Compensación en acciones / ingresos, %")
    out["panel_rentabilidad"] = panel

    # ── recompra / dilucion ──
    red = [(c, ind[c]["reduccion_acciones"]) for c in orden if ind[c]["reduccion_acciones"] is not None]
    red = sorted(red, key=lambda t: t[1])
    out["acciones"] = {"tipo": "barras", "categorias": [c for c, _ in red],
                       "series": [["Reducción de acciones en 12 meses", [v for _, v in red]]],
                       "formato": '+0.0"%";-0.0"%"', "resaltar_categoria": E, "negativos_rojo": True}

    # ── dispersiones ──
    excl = set(OV.get("excluir_dispersion", []))

    def disp(xk, yk, xl, yl, xf, yf, recta):
        pts = [(c, ind[c][xk], ind[c][yk]) for c in orden
               if c not in excl and ind[c][xk] is not None and ind[c][yk] is not None]
        d = {"puntos": [{"nombre": c, "x": x, "y": y} for c, x, y in pts], "resaltar": E,
             "directo": a.directo, "x_titulo": xl, "y_titulo": yl, "x_formato": xf, "y_formato": yf}
        if recta:
            px = [x for c, x, _ in pts if c != E]
            py = [y for c, _, y in pts if c != E]
            if len(px) >= 3:
                n = len(px)
                mx, my = sum(px) / n, sum(py) / n
                sxx = sum((x - mx) ** 2 for x in px)
                m = sum((x - mx) * (y - my) for x, y in zip(px, py)) / sxx if sxx else 0
                b = my - m * mx
                d["recta"] = {"m": m, "b": b, "nombre": "Recta de los pares"}
                ex = [p for p in pts if p[0] == E]
                if ex:
                    d["valor_en_recta_empresa"] = m * ex[0][1] + b
        return d

    out["dispersion_crecimiento"] = disp("cagr_reservas", "ev_ebitda", "Crecimiento anual de reservas 2022-25 (%)",
                                         "EV / EBITDA ajustado (x)", '0"%"', '0.0"x"', True)
    out["dispersion_margen"] = disp("ebitda_reservas", "ev_reservas", "EBITDA ajustado / reservas (%)",
                                    "EV / reservas (x)", '0.0"%"', '0.00"x"', False)

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"graficos_pares -> {a.out}")
    for c in orden:
        i = ind[c]
        print(f"  {c:14s} crec {i['cagr_reservas'] or 0:5.1f}  ebitda/res {i['ebitda_reservas'] or 0:4.1f}  "
              f"ev/ebitda {i['ev_ebitda'] or 0:5.1f}  ev/res {i['ev_reservas'] or 0:4.2f}")


if __name__ == "__main__":
    main()
