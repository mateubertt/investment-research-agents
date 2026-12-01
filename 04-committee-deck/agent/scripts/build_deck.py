"""Construye el deck de comite a partir de una especificacion JSON y de valuation.json.

Uso:
    python build_deck.py <deck.json>

Las cifras de valorizacion NO se escriben a mano: se insertan con marcadores que leen
valuation.json (el Excel del usuario), p. ej.
    "{{base.rentabilidad_implicita|pct1}}"      -> 18.6%
    "{{precio|usd2}}"                           -> USD 69.67
    "{{base.valor_por_accion_excel|num2}}"      -> 74.65
Formatos: pct0 pct1 pct0s pct1s pp1 usd0 usd2 num0 num1 num2 x0 x1 musd raw fecha.

Datos de graficos: cualquier valor {"$ref": "graficos_pares.json#clave"} se reemplaza por el
contenido de esa clave (se pueden sobrescribir campos agregando claves junto a "$ref").

Tipos de lamina (campo "tipo"): portada, separador, indice, una_pagina_auto, navegador,
grafico_sowhat, grafico_doble, panel_cuatro, dispersion_sowhat, tabla_calor, tabla_sowhat,
puntos_sowhat, tabla, scorecard, cockpit_auto, sensibilidad_triple_auto.
Ver references/blueprint.md.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from tesis_ppt import TesisEngine  # noqa: E402

TOKEN = re.compile(r"\{\{\s*([\w.]+)\s*\|\s*(\w+)\s*\}\}")
# Cifras de valorizacion escritas a mano (deberian venir de valuation.json)
LINT = re.compile(r"(rentabilidad|TIR|IRR|upside|downside|valor (por acción|justo)|precio objetivo|hurdle)"
                  r"[^.;]{0,25}?\b\d+([.,]\d+)?\s*(%|x\b)|USD\s?\d{1,3}([.,]\d{1,2})\b", re.I)
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
NOMBRES = {"bajista": "Bajista", "base": "Base", "alcista": "Alcista"}


def _fecha(iso):
    y, m, d = (int(x) for x in str(iso)[:10].split("-"))
    return f"{d}-{MESES[m - 1]}-{y}"


def fmt(v, f):
    if v is None:
        return "n.d."
    return {
        "pct0": lambda: f"{v * 100:.0f}%", "pct1": lambda: f"{v * 100:.1f}%",
        "pct0s": lambda: f"{v * 100:+.0f}%", "pct1s": lambda: f"{v * 100:+.1f}%",
        "pp1": lambda: f"{v:+.1f} pp",
        "usd0": lambda: f"USD {v:,.0f}", "usd2": lambda: f"USD {v:,.2f}",
        "num0": lambda: f"{v:,.0f}", "num1": lambda: f"{v:,.1f}", "num2": lambda: f"{v:,.2f}",
        "x0": lambda: f"{v:.0f}x", "x1": lambda: f"{v:.1f}x",
        "musd": lambda: f"USD {v / 1000:,.1f} mil M", "musd0": lambda: f"USD {v / 1000:,.0f} mil M",
        "raw": lambda: str(v), "fecha": lambda: _fecha(v),
    }[f]()


def lookup(val, path):
    parts = path.split(".")
    if parts[0] in val.get("escenarios", {}):
        node = val["escenarios"][parts[0]]
        parts = parts[1:]
    elif parts[0] == "ponderado":
        node = val.get("ponderado") or {}
        parts = parts[1:]
    else:
        node = val
    for p in parts:
        node = node[int(p)] if isinstance(node, list) else node[p]
    return node


def resolve(obj, val, lint, where, base_dir):
    if isinstance(obj, str):
        for m in LINT.finditer(TOKEN.sub("", obj)):
            lint.append(f"{where}: cifra escrita a mano '{m.group(0)}' — usa un marcador de valuation.json")
        return TOKEN.sub(lambda m: fmt(lookup(val, m.group(1)), m.group(2)), obj)
    if isinstance(obj, list):
        return [resolve(o, val, lint, where, base_dir) for o in obj]
    if isinstance(obj, dict):
        if "$ref" in obj:
            fname, key = obj["$ref"].split("#")
            data = json.load(open(os.path.join(base_dir, fname), encoding="utf-8"))
            for k in key.split("."):
                data = data[k]
            data = dict(data) if isinstance(data, dict) else data
            extra = {k: v for k, v in obj.items() if k != "$ref"}
            if isinstance(data, dict):
                data.update(resolve(extra, val, lint, where, base_dir))
            return data
        return {k: resolve(v, val, lint, where, base_dir) for k, v in obj.items()}
    return obj


# ─────────────────────────────── laminas automaticas ───────────────────────────────
def _orden(val, orden=("bajista", "base", "alcista")):
    return [k for k in orden if k in val["escenarios"]]


def _esc_resumen(val, k):
    e = val["escenarios"][k]
    probs = val.get("probabilidades") or {}
    return {"clave": k, "nombre": NOMBRES.get(k, k), "prob": probs.get(k),
            "tir": e["rentabilidad_implicita"], "valor": e.get("valor_por_accion_excel") or e["valor_por_accion_al_hurdle"],
            "upside": e.get("upside_excel", e.get("upside_al_hurdle"))}


def _celda(e, fuente, formato):
    if fuente == "exigida":
        v = e.get("rentabilidad_exigida_excel")
    elif fuente == "multiplo":
        v = e.get("multiplo_salida")
    elif fuente.startswith("sup:") or fuente.startswith("sup_suma:"):
        rx = re.compile(fuente.split(":", 1)[1], re.I)
        hits = [list(s.values())[-1] for lab, s in e.get("supuestos", {}).items() if rx.search(lab)]
        v = (sum(hits) if fuente.startswith("sup_suma:") else hits[0]) if hits else None
    else:
        v = e.get(fuente)
    return fmt(v, formato)


def _ponderado(val):
    p = val.get("ponderado")
    if not p:
        return None
    return {"tir": p["rentabilidad_implicita"],
            "valor": p.get("valor_por_accion_excel", p["valor_por_accion_al_hurdle"]),
            "upside": p.get("upside_excel", p["upside_al_hurdle"])}


def main():
    spec_path = sys.argv[1]
    base_dir = os.path.dirname(os.path.abspath(spec_path))
    spec = json.load(open(spec_path, encoding="utf-8"))
    val = json.load(open(os.path.join(base_dir, spec.get("valuation", "valuation.json")), encoding="utf-8"))
    lint = []
    slides = []
    for i, sl in enumerate(spec["slides"], 1):
        where = f"lámina {i} ({sl.get('tipo')})"
        exempt = sl.pop("_sin_lint", False)
        slides.append(resolve(sl, val, [] if exempt else lint, where, base_dir))

    from pptx.util import Pt
    eng = TesisEngine(total_slides=len(slides), empresa=spec.get("empresa", ""))
    precio, hurdle = val["precio"], val["hurdle"]
    fecha_precio = _fecha(val["fecha_precio"]) if val.get("fecha_precio") else ""
    for sl in slides:
        t = sl.pop("tipo")
        if isinstance(sl.get("size"), (int, float)):
            sl["size"] = Pt(sl["size"])
        if t == "cockpit_auto":
            ks = _orden(val)
            filas = []
            for f in sl.pop("filas"):
                grupo, etiqueta, fuente, formato = f
                filas.append((grupo, etiqueta, [_celda(val["escenarios"][k], fuente, formato) for k in ks]))
            base = val["escenarios"].get("base") or next(iter(val["escenarios"].values()))
            eng.cockpit(escenarios=[_esc_resumen(val, k) for k in ks], filas=filas, precio=precio,
                        hurdle=hurdle, ponderado=_ponderado(val), fecha_precio=fecha_precio,
                        exigida=base.get("rentabilidad_exigida_excel", hurdle), **sl)
        elif t == "sensibilidad_triple_auto":
            tasas_sel = sl.pop("tasas", None)
            grillas = []
            for k in _orden(val):
                e = val["escenarios"][k]
                sen = e["sensibilidad"]
                idx = [i for i, r in enumerate(sen["tasas"])
                       if tasas_sel is None or any(abs(r - x) < 1e-9 for x in tasas_sel)]
                r = _esc_resumen(val, k)
                grillas.append({**r, "tasas": [sen["tasas"][i] for i in idx], "multiplos": sen["multiplos"],
                                "valores": [sen["valores"][i] for i in idx],
                                "exigida": e.get("rentabilidad_exigida_excel", hurdle),
                                "multiplo_base": e["multiplo_salida"], "hurdle": hurdle})
            eng.sensibilidad_triple(grillas=grillas, precio=precio, **sl)
        elif t == "una_pagina_auto":
            base = val["escenarios"].get("base") or next(iter(val["escenarios"].values()))
            v = {"escenarios": [_esc_resumen(val, k) for k in _orden(val)], "hurdle": hurdle, "precio": precio,
                 "ponderado": _ponderado(val), "exigida": base.get("rentabilidad_exigida_excel", hurdle),
                 "multiplo": base["multiplo_salida"]}
            eng.una_pagina(valorizacion=v, **sl)
        else:
            getattr(eng, t)(**sl)

    out = os.path.join(base_dir, spec.get("salida", "deck.pptx"))
    eng.save(out)
    print(f"Deck -> {out} ({len(slides)} láminas)")
    if lint:
        print("\nRevisar cifras escritas a mano:")
        for l in lint:
            print("  ! " + l)


if __name__ == "__main__":
    main()
