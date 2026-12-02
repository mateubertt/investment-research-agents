# -*- coding: utf-8 -*-
"""DCF estilo 'modelo de banca' para Uber (UBER): Reservas brutas -> EBITDA ajustado -> SBC -> D&A -> EBIT -> impuestos de caja
-> capex (mantenimiento + flota autonoma) -> FCF despues de SBC; valor terminal por multiplo EV/EBITDA de salida, puente a valor
por accion y grilla WACC x multiplo. Mismo formato que output/crox_work/bank_dcf.py. USD miles de millones.
Toma las rutas de uber_model.py (EBITDA ajustado incluye Delivery Hero desde 2028). Precio 30-oct-2026."""
from uber_model import run, BASE, BEAR, BULL, PRICE, SHARES_END_2026, STAKES, NET_DEBT_NOW, DH_CASH

DH_NET_DEBT = 3.1          # deuda neta de Delivery Hero que Uber asume al consolidar (EUR 2.6B)
CASH_TAX = [0.07, 0.09, 0.11, 0.13, 0.15]   # la empresa: 2026 "mid-to-high single digits", luego 10-15% por las perdidas fiscales
MAINT_CAPEX = 0.35
DA = [0.75, 0.79, 0.83, 0.87, 0.91]


def build(name, cfg):
    r = run(name, **cfg)["rows"]
    out = []
    for i, row in enumerate(r):
        ebitda = row["ebitda"]; sbc = row["sbc"]; da = DA[i] + row["av_oi"] * 0.6
        ebit = ebitda - sbc - da
        tax = max(0.0, ebit) * CASH_TAX[i]
        capex = MAINT_CAPEX + row["av_capex"]
        fcf = ebit - tax + da - capex
        out.append(dict(year=row["year"], gb=row["gb"], ebitda=ebitda, sbc=sbc, da=da, ebit=ebit, tax=tax, capex=capex, fcf=fcf))
    return out


def value(rows, wacc, mult):
    pv = 0.0; dfs = []
    for t, r in enumerate(rows):
        frac = 0.25 if t == 0 else 1.0                     # 2026: solo el 4T queda por delante
        when = 0.1 if t == 0 else t - 0.2
        df = 1 / (1 + wacc) ** when
        dfs.append(df)
        pv += r["fcf"] * frac * df
    tv = rows[-1]["ebitda"] * mult
    pv_tv = tv / (1 + wacc) ** 4.2
    ev = pv + pv_tv
    eq = ev - NET_DEBT_NOW - DH_CASH / (1 + wacc) ** 0.8 - DH_NET_DEBT / (1 + wacc) ** 0.8 + STAKES
    return dict(pv=pv, tv=tv, pv_tv=pv_tv, ev=ev, eq=eq, ps=eq * 1000 / SHARES_END_2026, tv_pct=pv_tv / ev, dfs=dfs)


WACC_BASE, EXIT_BASE = 0.10, 13.0      # Uber hoy ~13.8x EV/EBITDA ajustado TTM y ~12x 2026E
WACCS = [0.09, 0.10, 0.12, 0.13, 0.15]
MULTS = [10.0, 12.0, 13.0, 15.0, 18.0]

if __name__ == "__main__":
    cases = {"Bear": (build("Bear", BEAR), 9.0), "Base": (build("Base", BASE), EXIT_BASE), "Bull": (build("Bull", BULL), 16.0)}
    rows = cases["Base"][0]
    print("=== DCF estilo banca, caso base (USD miles de millones) ===")
    print(f"{'':28}" + "".join(f"{r['year']:>9}" for r in rows))
    for lab, k in [("Reservas brutas", "gb"), ("EBITDA ajustado", "ebitda"), ("(-) SBC", "sbc"), ("(-) D&A", "da"), ("EBIT despues de SBC", "ebit"),
                   ("(-) Impuestos de caja", "tax"), ("(-) Capex (mant. + flota AV)", "capex"), ("FCF despues de SBC", "fcf")]:
        print(f"{lab:28}" + "".join(f"{r[k]:9.2f}" for r in rows))
    v = value(rows, WACC_BASE, EXIT_BASE)
    print("Factor de descuento        " + "".join(f"{d:9.3f}" for d in v["dfs"]))
    print(f"\nVP de los FCF 4T26-2030: {v['pv']:.1f} | VT = EBITDA 2030 {rows[-1]['ebitda']:.1f} x {EXIT_BASE:.0f}x = {v['tv']:.1f} -> VP {v['pv_tv']:.1f} "
          f"({v['tv_pct']:.0%} del EV)")
    print(f"EV {v['ev']:.1f} - deuda neta hoy {NET_DEBT_NOW} - pago DH {DH_CASH} - deuda neta DH {DH_NET_DEBT} (descontados) + participaciones {STAKES} "
          f"= equity {v['eq']:.1f} -> USD {v['ps']:.0f} por accion ({v['ps'] / PRICE - 1:+.0%})")
    print("\n=== Grilla WACC x multiplo de salida (USD/accion) ===")
    print("WACC/mult " + "".join(f"{m:>8.0f}x" for m in MULTS))
    grid = []
    for w in WACCS:
        vals = [value(rows, w, m)["ps"] for m in MULTS]; grid.append(vals)
        print(f"{w:>8.0%} " + "".join(f"{x:>9.0f}" for x in vals) + ("  <= base" if w == WACC_BASE else ""))
    print("\n=== Tres escenarios (WACC 10%) ===")
    for nm, (rw, m) in cases.items():
        vv = value(rw, WACC_BASE, m)
        print(f"{nm:5} salida {m:.0f}x: EBITDA 2030 {rw[-1]['ebitda']:.1f}, FCF 2030 {rw[-1]['fcf']:.1f} -> USD {vv['ps']:.0f} ({vv['ps'] / PRICE - 1:+.0%})")
    import json
    json.dump({"base_rows": rows, "grid": dict(rows=WACCS, cols=MULTS, vals=grid),
               "cases": {nm: value(rw, WACC_BASE, m)["ps"] for nm, (rw, m) in cases.items()}}, open("bank_dcf_output.json", "w"), indent=1)
