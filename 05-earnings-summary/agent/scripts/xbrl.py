"""Convierte SEC companyfacts (XBRL) en series trimestrales limpias.

Problema que resuelve: en los 10-Q los flujos (cash flow, y a veces P&L) vienen
acumulados en el ejercicio (6M, 9M). La API companyfacts solo asigna 'frame'
trimestral a valores de ~3 meses, asi que Q2/Q3/Q4 de cash flow quedan vacios.
Aqui clasificamos cada valor por duracion (Q / H / 9M / Y) y derivamos:
    Q2 = 6M - Q1,  Q3 = 9M - 6M,  Q4 = 12M - 9M
"""
from __future__ import annotations

from datetime import date, datetime, timedelta


def _d(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def _kind(days: int) -> str | None:
    if 75 <= days <= 105:
        return "Q"
    if 165 <= days <= 195:
        return "H"
    if 255 <= days <= 290:
        return "9M"
    if 345 <= days <= 380:
        return "Y"
    return None


def cy_label(end: date) -> str:
    """Etiqueta de trimestre natural que contiene la fecha de cierre (ajusta cierres a principios de mes)."""
    # un cierre el 1-5 del mes pertenece al trimestre del mes anterior (ej. 52/53 semanas)
    e = end - timedelta(days=6) if end.day <= 5 else end
    return f"CY{e.year}Q{(e.month - 1) // 3 + 1}"


NON_ADDITIVE = {"shares_diluted", "shares_basic"}
MERGE_INSTANT = {"st_debt"}  # un mismo trimestre puede estar etiquetado con distintos conceptos; se toma el primero disponible por fecha


def duration_series(values: list[dict], additive: bool = True) -> dict[date, dict]:
    """De una lista de valores XBRL (con start/end) devuelve {end_date: {val, fy, fp, form, derived}} trimestrales."""
    by_kind: dict[str, dict[date, dict]] = {"Q": {}, "H": {}, "9M": {}, "Y": {}}
    for v in values:
        if "start" not in v or "end" not in v:
            continue
        s, e = _d(v["start"]), _d(v["end"])
        k = _kind((e - s).days)
        if not k:
            continue
        rec = {"val": v["val"], "fy": v.get("fy"), "fp": v.get("fp"), "form": v.get("form"), "filed": v.get("filed", ""), "start": s}
        prev = by_kind[k].get(e)
        # preferimos el dato presentado mas recientemente (reexpresiones), salvo que sea un 10-K/A raro
        if prev is None or rec["filed"] >= prev["filed"]:
            by_kind[k][e] = rec

    q = dict(by_kind["Q"])
    if not additive:
        # medias ponderadas (acciones): solo valores trimestrales exactos; el Q4 se aproxima con el valor anual
        for e, rec in by_kind["Y"].items():
            if e not in q:
                q[e] = {**rec, "derived": "anual como proxy del Q4"}
        annual = {cy_label(e)[:6]: r["val"] for e, r in by_kind["Y"].items()}
        return q, annual

    def find_prior(end: date, approx_days: int, pool: dict[date, dict]) -> dict | None:
        for d, rec in pool.items():
            if abs((end - d).days - approx_days) <= 12:
                return rec
        return None

    # H -> Q2
    for e, rec in by_kind["H"].items():
        if e in q:
            continue
        q1 = find_prior(e, 91, q)
        if q1:
            q[e] = {**rec, "val": rec["val"] - q1["val"], "derived": "6M-Q1"}
    # 9M -> Q3
    for e, rec in by_kind["9M"].items():
        if e in q:
            continue
        h = find_prior(e, 91, by_kind["H"])
        if h:
            q[e] = {**rec, "val": rec["val"] - h["val"], "derived": "9M-6M"}
        else:
            q1 = find_prior(e, 182, q)
            q2 = find_prior(e, 91, q)
            if q1 and q2:
                q[e] = {**rec, "val": rec["val"] - q1["val"] - q2["val"], "derived": "9M-Q1-Q2"}
    # Y -> Q4
    for e, rec in by_kind["Y"].items():
        if e in q:
            continue
        nm = find_prior(e, 91, by_kind["9M"])
        if nm:
            q[e] = {**rec, "val": rec["val"] - nm["val"], "derived": "12M-9M"}
        else:
            qs = [find_prior(e, d, q) for d in (273, 182, 91)]
            if all(qs):
                q[e] = {**rec, "val": rec["val"] - sum(x["val"] for x in qs), "derived": "12M-Q1-Q2-Q3"}
    annual = {cy_label(e)[:6]: r["val"] for e, r in by_kind["Y"].items()}
    return q, annual


def instant_series(values: list[dict]) -> dict[date, dict]:
    out: dict[date, dict] = {}
    for v in values:
        if "end" not in v:
            continue
        e = _d(v["end"])
        rec = {"val": v["val"], "fy": v.get("fy"), "fp": v.get("fp"), "form": v.get("form"), "filed": v.get("filed", "")}
        prev = out.get(e)
        if prev is None or rec["filed"] >= prev["filed"]:
            out[e] = rec
    return out


def pick_unit(units: dict) -> str | None:
    for u in ("USD", "USD/shares", "shares", "EUR", "GBP", "JPY", "CHF", "CAD", "pure"):
        if u in units:
            return u
    return next(iter(units), None)


def build_quarterly(facts: dict, concepts: dict[str, list[str]], instant_keys: set[str], quarters: int) -> dict:
    pool = {}
    for tax in ("ifrs-full", "us-gaap", "dei"):
        pool.update(facts.get("facts", {}).get(tax, {}))

    series: dict[str, dict[date, dict]] = {}
    annuals: dict[str, dict] = {}
    used: dict[str, str] = {}
    for key, cands in concepts.items():
        if key in instant_keys and key in MERGE_INSTANT:
            merged: dict[date, dict] = {}
            names = []
            for c in cands:
                if c not in pool:
                    continue
                unit = pick_unit(pool[c]["units"])
                ser = instant_series(pool[c]["units"][unit])
                for e, rec in ser.items():
                    if e not in merged:
                        merged[e] = rec
                names.append(c)
            if merged:
                series[key], annuals[key], used[key] = merged, {}, " / ".join(names)
            continue
        for c in cands:
            if c not in pool:
                continue
            unit = pick_unit(pool[c]["units"])
            vals = pool[c]["units"][unit]
            if key in instant_keys:
                ser = instant_series(vals)
                ann = {}
            else:
                ser, ann = duration_series(vals, additive=key not in NON_ADDITIVE)
            if len(ser) >= 4:
                series[key], annuals[key], used[key] = ser, ann, f"{c} ({unit})"
                break

    # eje temporal: fechas de cierre de 'revenue' (o del concepto con mas puntos)
    anchor_key = "revenue" if "revenue" in series else max(series, key=lambda k: len(series[k]))
    ends = sorted(series[anchor_key])[-quarters:]

    def nearest(ser: dict[date, dict], e: date) -> dict | None:
        if e in ser:
            return ser[e]
        for d, r in ser.items():
            if abs((d - e).days) <= 7:
                return r
        return None

    rows = []
    for e in ends:
        row = {"frame": cy_label(e), "period_end": e.isoformat()}
        a = series[anchor_key][e]
        row["fy"], row["fp"], row["form"] = a.get("fy"), a.get("fp"), a.get("form")
        derived = []
        for key, ser in series.items():
            r = nearest(ser, e)
            if r is not None:
                row[key] = r["val"]
                if r.get("derived"):
                    derived.append(key)
        if derived:
            row["derived_fields"] = derived
        rows.append(row)
    return {"rows": rows, "used": used, "annual": {k: v for k, v in annuals.items() if v}}
