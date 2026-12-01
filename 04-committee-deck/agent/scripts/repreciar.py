"""Actualiza el precio de valuation.json sin volver a abrir el Excel.

Los valores por accion de cada escenario no dependen del precio; solo cambian el upside,
la TIR comprando hoy, el multiplo necesario y el ponderado. Sirve cuando el comite es
otro dia que la extraccion y el Excel del usuario ya no esta en el mismo estado.

Uso:
    python repreciar.py <valuation.json> --price 65.00 [--fecha 2026-11-20]
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_excel import analyse  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("valuation")
    ap.add_argument("--price", type=float, required=True)
    ap.add_argument("--fecha", default=datetime.date.today().isoformat())
    a = ap.parse_args()

    val = json.load(open(a.valuation, encoding="utf-8"))
    price, hurdle = a.price, val["hurdle"]
    fcf0 = (val.get("fcf_ultimo_real") or {}).get("valor")
    anterior = val["precio"]
    for v in val["escenarios"].values():
        sen = v["sensibilidad"]
        v.update(analyse(v, price, hurdle, fcf0, sen["tasas"], sen["multiplos"]))

    probs, esc = val.get("probabilidades"), val["escenarios"]
    if probs and all(k in esc for k in probs):
        p = {"valor_por_accion_al_hurdle": sum(probs[k] * esc[k]["valor_por_accion_al_hurdle"] for k in probs),
             "rentabilidad_implicita": sum(probs[k] * esc[k]["rentabilidad_implicita"] for k in probs)}
        if all(esc[k].get("valor_por_accion_excel") for k in probs):
            p["valor_por_accion_excel"] = sum(probs[k] * esc[k]["valor_por_accion_excel"] for k in probs)
            p["upside_excel"] = p["valor_por_accion_excel"] / price - 1
        p["upside_al_hurdle"] = p["valor_por_accion_al_hurdle"] / price - 1
        val["ponderado"] = p

    val["precio"], val["fecha_precio"] = price, a.fecha
    if val.get("acciones"):
        val["capitalizacion"] = price * val["acciones"]
    val["advertencias"] = [w for w in val.get("advertencias", []) if "precio" not in w.lower()]
    val["advertencias"].append(f"Precio actualizado a mano de {anterior:.2f} a {price:.2f} ({a.fecha}) "
                               "con repreciar.py; valores por escenario sin cambio.")
    with open(a.valuation, "w", encoding="utf-8") as f:
        json.dump(val, f, ensure_ascii=False, indent=2)

    print(f"Precio {anterior:.2f} -> {price:.2f} ({a.fecha})")
    for k, v in esc.items():
        print(f"  {k:8s} valor {v.get('valor_por_accion_excel') or 0:7.2f} ({v.get('upside_excel', 0):+.0%})"
              f" | TIR comprando hoy {v['rentabilidad_implicita']:.1%}")
    if val.get("ponderado"):
        p = val["ponderado"]
        print(f"  ponderado valor {p.get('valor_por_accion_excel', 0):.2f} ({p.get('upside_excel', 0):+.0%})"
              f" | TIR comprando hoy {p['rentabilidad_implicita']:.1%}")


if __name__ == "__main__":
    main()
