# -*- coding: utf-8 -*-
"""Modelo de Uber (UBER) viaje a viaje: reservas brutas (GB) por segmento x margen operativo no GAAP sobre GB.
USD miles de millones salvo por accion. Base FY2025 (GB Mobility 97.5, Delivery 90.9, Freight 5.1; OI no GAAP 6.45).
2026 calibrado a 1S26 real + guia 3T26 (GB 58.25-60.25, EPS 0.84-0.88) + un 4T26 propio -> EPS no GAAP ~3.35 (consenso 3.36).
El EPS no GAAP de Uber INCLUYE la compensacion en acciones (SBC) y la D&A: es el beneficio "honesto" (desde 1T26).
Margenes por segmento = OI no GAAP del segmento / GB (1S26: Mobility 7.66%, Delivery 3.77%, Freight -1.9%; corporativo -2.18 en 1S26).
Conversion a beneficio neto: (OI - intereses netos) x (1 - 21%) (2T26: 2,143 -> 1,660 = 0.775).
Delivery Hero: OPA a EUR 41.50 (USD 14.8B el 100%); Uber ya tiene ~37% economico (24.99% + TRS). Supuesto: cierra a fin de 2027, Uber
paga ~9.3B por el resto con deuda (bonos EUR 4.5B ya emitidos en sep-2026 + term loans) y asume ~3.1B de deuda neta de DH -> intereses
~0.55B/ano desde 2028. DH aporta OI no GAAP propio + sinergias (la empresa dice >1.2B en 18 meses; el modelo usa la mitad, desfasada).
Vehiculos autonomos: lastre en OI (depreciacion de flota, perdidas de arranque) y capex de flota fuera del OI, por escenario.
Precio 30-oct-2026: USD 65.25. Acciones diluidas ~2,050M (2T26). Participaciones (Didi, Grab, Aurora, Lime y otras, ex DH): ~8.8B."""
import json

PRICE = 65.25
SHARES_AVG_2026 = 2055.0
SHARES_END_2026 = 2030.0
STAKES = 8.8                 # inversiones ex Delivery Hero (30-jun-2026), no estan en el EPS no GAAP
NET_DEBT_NOW = 7.3           # deuda 12.7 - caja e inversiones CP 5.4 (30-jun-2026), sin arrendamientos
GB0 = dict(mob=97.5, dlv=90.9, frt=5.1)
YEARS = [2026, 2027, 2028, 2029, 2030]
TAX = 0.21
SBC0 = 2.10                  # 2026E (TTM 1.94; 2T26 0.55)
DA0 = 0.75
DH_CASH = 9.3                # pago por el ~63% que no tiene (cierre supuesto a fin de 2027)


def run(name, g_mob, m_mob, g_dlv, m_dlv, m_frt, g_corp, av_oi, av_capex, dh_oi, net_int, conv, payout, exit_pe,
        wacc=0.10, horizon=4.2, g_frt=0.08):
    irr_guess = 0.12
    for _ in range(10):
        gb = dict(GB0); corp = 4.40; shares = SHARES_END_2026; sbc = SBC0; rows = []
        for i, yr in enumerate(YEARS):
            gb["mob"] *= 1 + g_mob[i]; gb["dlv"] *= 1 + g_dlv[i]; gb["frt"] *= 1 + (0.18 if i == 0 else g_frt)
            if i > 0:
                corp *= 1 + g_corp[i]
            oi_mob = gb["mob"] * m_mob[i]; oi_dlv = gb["dlv"] * m_dlv[i]; oi_frt = gb["frt"] * m_frt[i]
            oi = oi_mob + oi_dlv + oi_frt - corp - av_oi[i] + dh_oi[i]
            ni = (oi - net_int[i]) * (1 - TAX)
            sbc = SBC0 * 1.06 ** i
            ebitda = oi + sbc + DA0 * 1.05 ** i + av_oi[i] * 0.6          # el lastre AV es sobre todo depreciacion de flota
            fcf = ebitda * conv[i] - av_capex[i] - net_int[i] * (1 - 0.12)
            if i == 0:
                avg_shares = SHARES_AVG_2026; price_bb = 68.0; bb = 6.0; shares = SHARES_END_2026
            else:
                price_bb = PRICE * (1 + irr_guess) ** (i - 0.3)
                bb = max(0.0, fcf * payout[i])
                bought = bb * 1000 / price_bb
                avg_shares = shares - bought / 2 + 12
                shares = shares - bought + 25                             # ~25M acciones/ano por RSU
            eps = ni * 1000 / avg_shares
            rows.append(dict(year=yr, gb=sum(gb.values()), gb_mob=gb["mob"], gb_dlv=gb["dlv"], gb_frt=gb["frt"],
                             oi_mob=oi_mob, oi_dlv=oi_dlv, oi_frt=oi_frt, corp=corp, av_oi=av_oi[i], dh_oi=dh_oi[i], oi=oi,
                             oi_pct_gb=oi / sum(gb.values()), ni=ni, eps=eps, sbc=sbc, ebitda=ebitda, fcf=fcf, owner_fcf=fcf - sbc,
                             av_capex=av_capex[i], buyback=bb, bb_price=price_bb, shares=shares, avg_shares=avg_shares))
        stakes_ps = STAKES * 1000 / rows[-1]["shares"]
        p_end = rows[-1]["eps"] * exit_pe + stakes_ps
        irr = (p_end / PRICE) ** (1 / horizon) - 1
        irr_guess = irr
    # valor hoy: caja del duenio (FCF - SBC) de 4T26 y 2027-30, menos el pago por DH en 2027, mas capitalizacion terminal
    # (beneficio neto 2030 x P/E) y participaciones, menos la deuda neta de hoy, por accion de hoy
    pv = rows[0]["owner_fcf"] * 0.25 / (1 + wacc) ** 0.1
    for i, r in enumerate(rows[1:], start=1):
        pv += (r["owner_fcf"] - (DH_CASH if r["year"] == 2027 else 0)) / (1 + wacc) ** (i - 0.2)
    tv = rows[-1]["ni"] * exit_pe
    pv_tv = tv / (1 + wacc) ** horizon
    equity = pv + pv_tv + STAKES - NET_DEBT_NOW
    per_share = equity * 1000 / SHARES_END_2026
    return dict(name=name, rows=rows, p_end=p_end, irr=irr, per_share=per_share, tv_pct=pv_tv / (pv + pv_tv), end_shares=rows[-1]["shares"])


# 2026 comun a los tres escenarios (1S26 real + guia 3T26 + 4T26 propio): Mobility +21%, Delivery +23%
INT_BASE = [0.30, 0.45, 0.80, 0.75, 0.70]   # intereses netos: deuda previa + bonos EUR (sep-26) + financiacion DH desde 2028
BASE = dict(g_mob=[0.21, 0.16, 0.14, 0.12, 0.11], m_mob=[0.077, 0.075, 0.075, 0.076, 0.077],
            g_dlv=[0.23, 0.18, 0.15, 0.13, 0.12], m_dlv=[0.0385, 0.041, 0.044, 0.046, 0.048], m_frt=[-0.016, -0.01, -0.005, 0.0, 0.0],
            g_corp=[0, 0.08, 0.06, 0.06, 0.06], av_oi=[0.0, 0.3, 0.5, 0.6, 0.5], av_capex=[0.8, 1.5, 2.0, 2.0, 1.5],
            dh_oi=[0.0, 0.0, 0.45, 0.85, 1.15], net_int=INT_BASE, conv=[1.00, 0.97, 0.93, 0.90, 0.88],
            payout=[0, 0.50, 0.50, 0.70, 0.70], exit_pe=18.0)
# Bajista: los robotaxis propios (Waymo, Tesla, Zoox) se quedan con las grandes ciudades de EE.UU. y empujan precios a la baja
BEAR = dict(g_mob=[0.21, 0.10, 0.06, 0.04, 0.03], m_mob=[0.077, 0.070, 0.065, 0.062, 0.060],
            g_dlv=[0.23, 0.14, 0.11, 0.09, 0.08], m_dlv=[0.0385, 0.039, 0.040, 0.040, 0.040], m_frt=[-0.016, -0.015, -0.01, -0.01, -0.01],
            g_corp=[0, 0.08, 0.06, 0.05, 0.05], av_oi=[0.0, 0.5, 0.8, 0.8, 0.7], av_capex=[0.8, 2.0, 2.5, 2.5, 2.0],
            dh_oi=[0.0, 0.0, 0.10, 0.25, 0.40], net_int=[0.30, 0.45, 0.85, 0.85, 0.85], conv=[1.00, 0.95, 0.90, 0.87, 0.85],
            payout=[0, 0.40, 0.40, 0.60, 0.60], exit_pe=12.0)
# Alcista: Uber se convierte en el agregador de flotas autonomas; publicidad y Uber One suben el margen de Delivery
BULL = dict(g_mob=[0.21, 0.19, 0.17, 0.15, 0.14], m_mob=[0.077, 0.078, 0.080, 0.083, 0.085],
            g_dlv=[0.23, 0.20, 0.17, 0.15, 0.14], m_dlv=[0.0385, 0.043, 0.047, 0.050, 0.053], m_frt=[-0.016, -0.005, 0.0, 0.005, 0.005],
            g_corp=[0, 0.08, 0.06, 0.06, 0.06], av_oi=[0.0, 0.2, 0.3, 0.2, 0.0], av_capex=[0.8, 1.2, 1.5, 1.2, 0.8],
            dh_oi=[0.0, 0.0, 0.60, 1.20, 1.70], net_int=INT_BASE, conv=[1.00, 0.98, 0.95, 0.92, 0.90],
            payout=[0, 0.55, 0.55, 0.75, 0.75], exit_pe=22.0)
PROBS = {"Bear": 0.30, "Base": 0.45, "Bull": 0.25}
WACC_BASE = 0.10; WACCS = [0.09, 0.10, 0.11, 0.12, 0.13]; PES = [12.0, 15.0, 18.0, 20.0, 22.0]
MOB_G = [0.03, 0.06, 0.09, 0.12, 0.15]


def table(r, cfg):
    print(" " * 26 + "".join(f"{y:>10}" for y in YEARS))
    for lab, key, fmt in [("GB total", "gb", "{:10,.1f}"), ("  Mobility", "gb_mob", "{:10,.1f}"), ("  Delivery", "gb_dlv", "{:10,.1f}"),
                          ("  Freight", "gb_frt", "{:10,.1f}"), ("OI Mobility", "oi_mob", "{:10.2f}"), ("OI Delivery", "oi_dlv", "{:10.2f}"),
                          ("OI Freight", "oi_frt", "{:10.2f}"), ("Corporativo y plataforma", "corp", "{:10.2f}"), ("Lastre AV", "av_oi", "{:10.2f}"),
                          ("Delivery Hero + sinergias", "dh_oi", "{:10.2f}"), ("OI no GAAP", "oi", "{:10.2f}"), ("OI / GB", "oi_pct_gb", "{:10.2%}"),
                          ("Bº neto no GAAP", "ni", "{:10.2f}"), ("EPS no GAAP", "eps", "{:10.2f}"), ("SBC", "sbc", "{:10.2f}"),
                          ("EBITDA ajustado", "ebitda", "{:10.2f}"), ("Capex AV", "av_capex", "{:10.2f}"), ("FCF", "fcf", "{:10.2f}"),
                          ("FCF - SBC", "owner_fcf", "{:10.2f}"), ("Recompras", "buyback", "{:10.2f}"), ("Precio recompra", "bb_price", "{:10.1f}"),
                          ("Acciones fin (M)", "shares", "{:10.0f}")]:
        print(f"{lab:26}" + "".join(fmt.format(row[key]) for row in r["rows"]))


if __name__ == "__main__":
    out = {}
    for nm, cfg in [("Bear", BEAR), ("Base", BASE), ("Bull", BULL)]:
        r = run(nm, **cfg); out[nm] = r
        print(f"\n=== {nm.upper()} === salida P/E {cfg['exit_pe']}x")
        table(r, cfg)
        print(f"Precio 2030E = EPS x {cfg['exit_pe']}x + participaciones = USD {r['p_end']:.0f} -> TIR {r['irr']:+.1%} | "
              f"DCF hoy (10%): USD {r['per_share']:.0f} ({r['per_share'] / PRICE - 1:+.0%}); TV {r['tv_pct']:.0%}")
    pw = sum(PROBS[k] * out[k]["per_share"] for k in out); pwi = sum(PROBS[k] * out[k]["irr"] for k in out)
    print(f"\nValor ponderado 30/45/25 = USD {pw:.0f} ({pw / PRICE - 1:+.0%}); TIR ponderada {pwi:+.1%}")
    print("\n=== SENSIBILIDAD: crecimiento de GB Mobility 2027-30 x P/E de salida (USD/accion hoy) ===")
    print("Mob g / PE " + "".join(f"{p:>8.0f}x" for p in PES))
    sens_mob = []
    for g in MOB_G:
        cfg = {**BASE, "g_mob": [BASE["g_mob"][0]] + [g] * 4}
        vals = [run("Base", **{**cfg, "exit_pe": p})["per_share"] for p in PES]
        sens_mob.append(vals)
        print(f"{g:>+9.0%} " + "".join(f"{v:>9.0f}" for v in vals))
    print("\n=== SENSIBILIDAD: WACC x P/E (USD/accion hoy) ===")
    sens_w = []
    for w in WACCS:
        vals = [run("Base", **{**BASE, "exit_pe": p}, wacc=w)["per_share"] for p in PES]
        sens_w.append(vals)
        print(f"{w:>8.1%} " + "".join(f"{v:>9.0f}" for v in vals) + ("  <= base" if w == WACC_BASE else ""))
    print("\n=== TIR segun P/E de salida (base) ===")
    irr_pe = {p: run("Base", **{**BASE, "exit_pe": p})["irr"] for p in PES}
    print("  ".join(f"{p:.0f}x: {v:+.1%}" for p, v in irr_pe.items()))
    json.dump({"scenarios": {k: dict(per_share=v["per_share"], irr=v["irr"], p_end=v["p_end"], tv_pct=v["tv_pct"], rows=v["rows"]) for k, v in out.items()},
               "weighted": dict(value=pw, irr=pwi, probs=PROBS), "sens_mob": dict(rows=MOB_G, cols=PES, grid=sens_mob),
               "sens_wacc": dict(rows=WACCS, cols=PES, grid=sens_w), "irr_by_pe": irr_pe},
              open("model_output.json", "w"), indent=1)
