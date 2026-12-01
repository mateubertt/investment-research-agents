"""Extrae la valorizacion del Excel del usuario a valuation.json.

El Excel del usuario es la fuente oficial de la valorizacion. Para el usuario el "WACC" del
modelo es la RENTABILIDAD QUE EXIGE (no un costo de capital) y el valor terminal sale de un
multiplo de salida sobre el FCF del ultimo ano. Por eso la cifra central es la rentabilidad
anual implicita: la tasa a la que el DCF del Excel iguala el precio actual.

Uso:
    python extract_excel.py --excel "<modelo.xlsx>" --out "<carpeta_trabajo>" [--hurdle 0.15]
                            [--map mapa.json] [--no-recalc] [--probs 0.25,0.45,0.30]

Pasos:
 1. Copia el Excel a <out>/_excel/ (el original nunca se toca).
 2. Si hay Excel instalado, recalcula cada escenario (selector 1=Base, 2=Bull, 3=Bear) en una
    instancia propia de Excel (pywin32) y guarda una copia por escenario.
 3. Detecta las celdas por etiqueta (o usa --map) y lee FCF, multiplo, rentabilidad exigida,
    deuda neta, acciones, precio y el valor por accion del Excel.
 4. Replica el DCF del Excel y verifica que de el mismo valor por accion (control de mapeo).
 5. Calcula rentabilidad implicita, multiplo necesario al hurdle, crecimiento de FCF que
    descuenta el precio y la tabla de sensibilidad rentabilidad x multiplo.
 6. Escribe <out>/valuation.json y un resumen legible en consola.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sys
import tempfile
import time

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ERR_VALUES = ("#REF!", "#VALUE!", "#DIV/0!", "#N/A", "#NAME?", "#NUM!", "#NULL!")
SCEN_LABELS = {1: "base", 2: "alcista", 3: "bajista"}
SCEN_ES = {"base": "Base", "alcista": "Alcista", "bajista": "Bajista"}


# ─────────────────────────────── utilidades de lectura ───────────────────────────────
def _txt(v):
    return re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def find_sheet(wb, patterns, exclude=()):
    for pat in patterns:
        for ws in wb.worksheets:
            name = ws.title.lower()
            if re.search(pat, name) and not any(re.search(e, name) for e in exclude):
                return ws
    return None


def find_label(ws, patterns, max_row=None, max_col=8):
    """Primera celda (de arriba a abajo) cuyo texto calza con algun patron."""
    max_row = max_row or ws.max_row
    for pat in patterns:
        rx = re.compile(pat, re.I)
        for row in ws.iter_rows(min_row=1, max_row=max_row, max_col=max_col):
            for c in row:
                if isinstance(c.value, str) and rx.search(_txt(c.value)):
                    return c.row, c.column
    return None


def row_numbers(ws, row, start_col=1, end_col=None):
    """Bloque de numeros a la derecha de una etiqueta.

    Salta celdas vacias, y se detiene en la primera celda con texto despues de haber leido
    algun numero: asi no mezcla tablas vecinas en la misma fila (p. ej. la tabla de
    multiplos a la derecha del DCF).
    """
    end_col = end_col or ws.max_column
    out = []
    for col in range(start_col, end_col + 1):
        v = ws.cell(row=row, column=col).value
        if _num(v):
            out.append((col, float(v)))
        elif isinstance(v, str) and v.strip() and out:
            break
    return out


def year_header(ws, near_row, min_hits=3):
    """Fila mas cercana por encima (o igual) con varias etiquetas tipo FY2026 / FY 2025A."""
    rx = re.compile(r"(FY|20)\s?\d{2,4}", re.I)
    for r in range(near_row, 0, -1):
        hits = {}
        for c in ws[r]:
            if isinstance(c.value, str) and rx.search(c.value):
                hits[c.column] = _txt(c.value)
            elif _num(c.value) and 1990 < c.value < 2100:
                hits[c.column] = str(int(c.value))
        if len(hits) >= min_hits:
            return hits
    return {}


def year_label(s):
    m = re.search(r"(20\d{2})\s*([AE])?", s.replace(" ", ""), re.I)
    if not m:
        return s
    return m.group(1) + ("E" if (m.group(2) or "").upper() == "E" else ("A" if m.group(2) else ""))


# ─────────────────────────────── matematicas del DCF ───────────────────────────────
def dcf_per_share(fcfs, multiple, r, net_debt, shares):
    n = len(fcfs)
    pv = sum(f / (1 + r) ** (t + 1) for t, f in enumerate(fcfs))
    tv = fcfs[-1] * multiple / (1 + r) ** n
    return (pv + tv - net_debt) / shares


def solve(f, lo, hi, target, it=200):
    """Biseccion para f(x)=target con f monotona."""
    flo, fhi = f(lo) - target, f(hi) - target
    if flo * fhi > 0:
        return None
    for _ in range(it):
        mid = (lo + hi) / 2
        fm = f(mid) - target
        if abs(fm) < 1e-9:
            break
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def implied_return(fcfs, multiple, net_debt, shares, price):
    return solve(lambda r: dcf_per_share(fcfs, multiple, r, net_debt, shares), -0.9, 3.0, price)


def multiple_needed(fcfs, r, net_debt, shares, price):
    n = len(fcfs)
    pv = sum(f / (1 + r) ** (t + 1) for t, f in enumerate(fcfs))
    return (price * shares + net_debt - pv) * (1 + r) ** n / fcfs[-1]


def fcf_cagr_needed(fcf0, n, multiple, r, net_debt, shares, price):
    def val(g):
        return dcf_per_share([fcf0 * (1 + g) ** (t + 1) for t in range(n)], multiple, r, net_debt, shares)
    return solve(val, -0.6, 1.5, price)


# ─────────────────────────────── extraccion ───────────────────────────────
def detect_driver(path):
    """Hoja y celda del selector de escenarios que realmente mueve el modelo."""
    wb = openpyxl.load_workbook(path, data_only=False)
    candidates = []
    for ws in wb.worksheets:
        loc = find_label(ws, [r"scenario selection", r"selecci[oó]n de escenario"], max_row=6, max_col=12)
        if not loc:
            continue
        r, c = loc
        for k in range(1, 5):
            cell = ws.cell(row=r, column=c + k)
            if _num(cell.value) and not (isinstance(cell.value, str) and cell.value.startswith("=")):
                candidates.append((ws.title, cell.coordinate, int(cell.value)))
                break
    if not candidates:
        return None, []
    # Preferimos la hoja de supuestos: es la que alimenta las filas por escenario.
    for name, coord, v in candidates:
        if re.search(r"assumption|supuesto", name, re.I):
            return {"sheet": name, "cell": coord}, candidates
    name, coord, _ = candidates[0]
    return {"sheet": name, "cell": coord}, candidates


def read_valuation(path, cfg):
    wb = openpyxl.load_workbook(path, data_only=True)
    warn = []
    vs = wb[cfg["valuation_sheet"]] if cfg.get("valuation_sheet") else find_sheet(
        wb, [r"^valuation$", r"valuation", r"valoraci", r"dcf"], exclude=[r"reverse"])
    if vs is None:
        raise SystemExit("No encontre la hoja de valorizacion; usa --map con 'valuation_sheet'.")
    L = cfg.get("labels", {})

    def lab(key, default):
        return find_label(vs, L.get(key, default), max_col=cfg.get("label_max_col", 8))

    out = {"hoja_valorizacion": vs.title}
    # FCF proyectado
    loc = lab("fcf", [r"^unlevered free cash flow$", r"^free cash flow$", r"^ufcf$", r"^fcf$"])
    if not loc:
        raise SystemExit("No encontre la fila de FCF en la hoja de valorizacion.")
    r, c = loc
    nums = row_numbers(vs, r, start_col=c + 1)
    hdr = year_header(vs, r)
    nums = [(col, v) for col, v in nums if col in hdr] or nums
    out["fcf"] = [v for _, v in nums]
    out["anios"] = [year_label(hdr.get(col, "")) for col, _ in nums]
    # Rentabilidad exigida (el "WACC" del usuario)
    loc = lab("required_return", [r"^wacc$", r"^wacc\b", r"rentabilidad exigida", r"discount rate"])
    out["rentabilidad_exigida_excel"] = row_numbers(vs, loc[0], loc[1] + 1)[0][1] if loc else None
    # Multiplo de salida y valor terminal
    loc = lab("terminal", [r"terminal value", r"valor terminal"])
    if loc:
        rn = row_numbers(vs, loc[0], loc[1] + 1)
        small = [v for _, v in rn if 0 < v < 100]
        out["multiplo_salida"] = small[0] if small else None
        big = [v for _, v in rn if v >= 100]
        out["valor_terminal_excel"] = big[-1] if big else None
        out["base_valor_terminal"] = _txt(vs.cell(row=loc[0], column=loc[1]).value)
    else:
        out["multiplo_salida"] = None
    # Deuda neta, acciones, valor por accion, precio
    for key, pats in {
        "deuda_neta": [r"net debt", r"deuda neta"],
        "acciones": [r"^shares outstanding$", r"^shares outstand", r"acciones"],
        "valor_por_accion_excel": [r"equity value per share", r"valor por acci"],
        "valor_patrimonio_excel": [r"^equity value$", r"valor del patrimonio"],
        "valor_empresa_excel": [r"^enterprise value$", r"valor empresa"],
    }.items():
        loc = lab(key, pats)
        rn = row_numbers(vs, loc[0], loc[1] + 1) if loc else []
        out[key] = rn[-1][1] if rn else None
    price = None
    loc = find_label(vs, L.get("price", [r"^current price$", r"precio actual"]), max_col=30)
    if loc:
        rn = row_numbers(vs, loc[0], loc[1] + 1, loc[1] + 3)
        if rn:
            price = rn[0][1]
        else:
            below = vs.cell(row=loc[0] + 1, column=loc[1]).value
            price = float(below) if _num(below) else None
    out["precio_excel"] = price
    # Etiqueta del escenario que muestra la hoja de supuestos
    for ws in wb.worksheets:
        loc = find_label(ws, [r"scenario selection"], max_row=6, max_col=12)
        if loc and re.search(r"assumption|supuesto", ws.title, re.I):
            out["etiqueta_escenario"] = _txt(ws.cell(row=loc[0] + 1, column=loc[1] + 2).value)
    # Errores visibles en hojas de valorizacion
    for ws in wb.worksheets:
        if re.search(r"valuation|valoraci|dcf|reverse", ws.title, re.I):
            bad = [c.coordinate for row in ws.iter_rows() for c in row
                   if isinstance(c.value, str) and c.value.strip() in ERR_VALUES]
            if bad:
                warn.append(f"Hoja '{ws.title}': {len(bad)} celdas con error ({', '.join(bad[:6])}"
                            f"{'...' if len(bad) > 6 else ''}).")
    return out, warn


def read_historicals(path, cfg):
    wb = openpyxl.load_workbook(path, data_only=True)
    ms = wb[cfg["model_sheet"]] if cfg.get("model_sheet") else find_sheet(
        wb, [r"^model$", r"model", r"financial statements", r"modelo"], exclude=[r"assumption", r">>"])
    if ms is None:
        return {}, ["No encontre la hoja del modelo (historicos)."]
    L = cfg.get("hist_labels", {})
    specs = {
        "ingresos": L.get("ingresos", [r"^revenues?$", r"^total revenues?$", r"^ingresos$"]),
        "ebitda": L.get("ebitda", [r"^ebitda$"]),
        "ebit": L.get("ebit", [r"^ebit$", r"operating income"]),
        "utilidad_neta": L.get("utilidad_neta", [r"^net income(?!.*non[- ]?controll).*attributable",
                                                   r"^net income$", r"^utilidad neta"]),
        "eps": L.get("eps", [r"^eps diluted", r"^eps"]),
        "fcf": L.get("fcf", [r"^unlevered free cash flow$", r"^free cash flow$"]),
        "roic": L.get("roic", [r"^roic$"]),
        "margen_ebitda": L.get("margen_ebitda", [r"^ebitda margin"]),
    }
    out = {"hoja_modelo": ms.title}
    for key, pats in specs.items():
        loc = find_label(ms, pats, max_col=6)
        if not loc:
            continue
        hdr = year_header(ms, loc[0])
        vals = {year_label(hdr[col]): v for col, v in row_numbers(ms, loc[0], loc[1] + 1) if col in hdr}
        out[key] = vals
    titles = {}
    for ws in wb.worksheets:
        t = [_txt(ws.cell(row=r, column=c).value) for r in (2, 3, 5) for c in (2, 3)
             if isinstance(ws.cell(row=r, column=c).value, str)]
        if t:
            titles[ws.title] = t
    out["titulos_hojas"] = titles
    return out, []


def _com_retry(fn, tries=120):
    """Excel rechaza llamadas COM mientras esta ocupado (p. ej. actualizando precios en vivo)."""
    import pywintypes
    for _ in range(tries):
        try:
            return fn()
        except pywintypes.com_error as e:  # RPC_E_CALL_REJECTED / RPC_E_SERVERCALL_RETRYLATER
            if e.hresult in (-2147418111, -2147417846):
                time.sleep(0.5)
                continue
            raise
    raise RuntimeError("Excel siguio ocupado tras 60 s")


def _wait_ready(xl):
    for _ in range(120):
        try:
            if xl.Ready:
                return
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)


def read_supuestos(path, sheet_name):
    """Filas de supuestos del escenario activo en la hoja del selector (excluye las filas
    'Base/Bull/Bear Case', que son las alternativas). Devuelve {etiqueta: {anio: valor}}."""
    wb = openpyxl.load_workbook(path, data_only=True)
    if sheet_name not in wb.sheetnames:
        return {}
    ws = wb[sheet_name]
    skip = re.compile(r"^(base|bull|bear)\s*case$|^caso\s+(base|alcista|bajista)$|scenario selection",
                      re.I)
    out = {}
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=6):
        for c in row:
            if not isinstance(c.value, str) or skip.search(_txt(c.value)):
                continue
            nums = row_numbers(ws, c.row, c.column + 1)
            if len(nums) < 3:
                continue
            hdr = year_header(ws, c.row)
            vals = {year_label(hdr[col]): v for col, v in nums if col in hdr}
            if len(vals) >= 3:
                out[_txt(c.value)] = vals
            break
    return out


def resumen_proyeccion(hist):
    """CAGR de ingresos y cifras del ultimo ano proyectado."""
    res = {}
    ing = hist.get("ingresos", {})
    act = [y for y in ing if y.endswith("A")]
    est = [y for y in ing if y.endswith("E")]
    if act and est:
        y0, y1 = act[-1], est[-1]
        n = int(y1[:4]) - int(y0[:4])
        if ing[y0] > 0 and n > 0:
            res["cagr_ingresos"] = (ing[y1] / ing[y0]) ** (1 / n) - 1
        res["anio_final"] = y1
        res["anio_base"] = y0
        res["ingresos_final"] = ing[y1]
    for k in ("margen_ebitda", "ebitda", "fcf", "eps"):
        serie = hist.get(k, {})
        if res.get("anio_final") in serie:
            res[f"{k}_final"] = serie[res["anio_final"]]
    return res


def recalc(src_copy, outdir, driver, scenarios):
    """Recalcula cada escenario con Excel (instancia propia, oculta, solo lectura) sobre una
    copia en una carpeta temporal fuera de OneDrive, y guarda una copia por escenario.
    El archivo del usuario nunca se abre."""
    import pythoncom
    import win32com.client

    work = tempfile.mkdtemp(prefix="tesis_xl_")
    tmp_src = os.path.join(work, "modelo.xlsx")
    shutil.copy2(src_copy, tmp_src)
    # La copia hereda la marca "descargado de internet"; sin quitarla Excel abre en Vista
    # protegida y no entrega el libro por COM. Solo se toca la copia temporal.
    try:
        os.remove(tmp_src + ":Zone.Identifier")
    except OSError:
        pass

    pythoncom.CoInitialize()
    xl = wb = None
    out = {}
    try:
        xl = win32com.client.DispatchEx("Excel.Application")  # instancia nueva, no la del usuario
        xl.Visible = False
        xl.DisplayAlerts = False
        xl.AskToUpdateLinks = False
        xl.EnableEvents = False
        _wait_ready(xl)
        wb = _com_retry(lambda: xl.Workbooks.Open(tmp_src, 0, True))
        if wb is None:
            pv = _com_retry(lambda: xl.ProtectedViewWindows.Open(tmp_src))
            wb = _com_retry(pv.Edit)
        _wait_ready(xl)
        for s in scenarios:
            cell = _com_retry(lambda: wb.Worksheets(driver["sheet"]).Range(driver["cell"]))
            _com_retry(lambda: setattr(cell, "Value", s))
            # Sincroniza los demas selectores (en algunas plantillas son solo etiquetas).
            # No es critico: si Excel falla aqui, se sigue con el selector principal.
            for i in range(1, _com_retry(lambda: wb.Worksheets.Count) + 1):
                try:
                    ws = _com_retry(lambda: wb.Worksheets(i))
                    f = _com_retry(lambda: ws.Range("A1:L5").Find("SCENARIO SELECTION"))
                    if f is None:
                        continue
                    r0, c0 = _com_retry(lambda: f.Row), _com_retry(lambda: f.Column)
                    for k in range(1, 5):
                        c = _com_retry(lambda: ws.Cells(r0, c0 + k))
                        val = _com_retry(lambda: c.Value)
                        has_f = _com_retry(lambda: c.HasFormula)
                        if _num(val) and not has_f:
                            _com_retry(lambda: setattr(c, "Value", s))
                            break
                except (AttributeError, TypeError):
                    continue
            _com_retry(xl.CalculateFull)
            _wait_ready(xl)
            tmp_out = os.path.join(work, f"escenario_{s}.xlsx")
            _com_retry(lambda: wb.SaveCopyAs(tmp_out))
            dst = os.path.join(outdir, f"escenario_{s}.xlsx")
            shutil.copy2(tmp_out, dst)
            out[s] = dst
    finally:
        try:
            if wb is not None:
                wb.Close(False)
        except Exception:  # noqa: BLE001
            pass
        try:
            if xl is not None:
                xl.Quit()
        except Exception:  # noqa: BLE001
            pass
        xl = wb = None
        pythoncom.CoUninitialize()
        shutil.rmtree(work, ignore_errors=True)
    return out


def analyse(v, price, hurdle, fcf0, rates, multiples):
    fcfs, m, nd, sh = v["fcf"], v["multiplo_salida"], v["deuda_neta"], v["acciones"]
    req = v.get("rentabilidad_exigida_excel")
    res = {}
    if req is not None:
        replica = dcf_per_share(fcfs, m, req, nd, sh)
        res["valor_por_accion_replica"] = replica
        if v.get("valor_por_accion_excel"):
            res["dif_replica_vs_excel"] = replica / v["valor_por_accion_excel"] - 1
    if v.get("valor_por_accion_excel"):
        res["upside_excel"] = v["valor_por_accion_excel"] / price - 1
    res["valor_por_accion_al_hurdle"] = dcf_per_share(fcfs, m, hurdle, nd, sh)
    res["upside_al_hurdle"] = res["valor_por_accion_al_hurdle"] / price - 1
    res["rentabilidad_implicita"] = implied_return(fcfs, m, nd, sh, price)
    res["exceso_sobre_hurdle_pp"] = (res["rentabilidad_implicita"] - hurdle) * 100 \
        if res["rentabilidad_implicita"] is not None else None
    res["multiplo_necesario_al_hurdle"] = multiple_needed(fcfs, hurdle, nd, sh, price)
    if fcf0:
        res["cagr_fcf_que_descuenta_precio"] = fcf_cagr_needed(fcf0, len(fcfs), m, hurdle, nd, sh, price)
        res["cagr_fcf_escenario"] = (fcfs[-1] / fcf0) ** (1 / len(fcfs)) - 1
    res["sensibilidad"] = {
        "tasas": rates, "multiplos": multiples,
        "valores": [[dcf_per_share(fcfs, mm, r, nd, sh) for mm in multiples] for r in rates],
    }
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--excel", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hurdle", type=float, default=0.15)
    ap.add_argument("--map", help="JSON con overrides de hojas/etiquetas/selector")
    ap.add_argument("--no-recalc", action="store_true", help="Lee solo los valores guardados")
    ap.add_argument("--price", type=float, help="Precio actual (si difiere del Excel)")
    ap.add_argument("--probs", help="Probabilidades base,alcista,bajista (ej. 0.45,0.25,0.30)")
    a = ap.parse_args()

    cfg = json.load(open(a.map, encoding="utf-8")) if a.map else {}
    os.makedirs(a.out, exist_ok=True)
    xdir = os.path.join(a.out, "_excel")
    os.makedirs(xdir, exist_ok=True)
    src_copy = os.path.join(xdir, "_copia_original.xlsx")
    shutil.copy2(a.excel, src_copy)
    precio_guardado = None
    try:
        _v, _ = read_valuation(src_copy, cfg)
        precio_guardado = _v.get("precio_excel")
    except SystemExit:
        pass

    warnings = []
    driver, cands = (cfg.get("driver"), []) if cfg.get("driver") else detect_driver(src_copy)
    if len(cands) > 1:
        vals = {f"{n}!{c}": v for n, c, v in cands}
        if len(set(vals.values())) > 1:
            warnings.append("Los selectores de escenario de las hojas no coinciden en el archivo "
                            f"guardado: {vals}. Uso {driver['sheet']}!{driver['cell']} como selector.")

    files = {}
    if driver and not a.no_recalc:
        try:
            files = recalc(os.path.abspath(src_copy), os.path.abspath(xdir), driver, [1, 2, 3])
        except Exception as e:  # noqa: BLE001
            warnings.append(f"No pude recalcular con Excel ({e}). Uso solo el escenario guardado.")
    if not files:
        files = {0: src_copy}

    hist, w = read_historicals(src_copy if 1 not in files else files[1], cfg)
    warnings += w
    fcf_hist = hist.get("fcf", {})
    actual_years = [y for y in fcf_hist if y.endswith("A")] or list(fcf_hist)
    fcf0 = fcf_hist[actual_years[-1]] if actual_years else None

    scenarios = {}
    precio_recalc = None
    for s, path in files.items():
        v, w = read_valuation(path, cfg)
        if s in (0, 1):
            warnings += w
        key = SCEN_LABELS.get(s, "guardado")
        # Proyecciones y supuestos de este escenario (para el cockpit)
        h_s, _ = read_historicals(path, cfg)
        v["proyeccion"] = {k: h_s[k] for k in ("ingresos", "ebitda", "margen_ebitda", "fcf", "eps")
                           if k in h_s}
        v.update(resumen_proyeccion(h_s))
        if driver:
            v["supuestos"] = read_supuestos(path, driver["sheet"])
        scenarios[key] = v
        precio_recalc = precio_recalc or v.get("precio_excel")
    # Precio: --price > precio guardado en el archivo del usuario (reproducible) > recalculado.
    # Los precios en vivo de Excel se actualizan de forma irregular al abrir el libro.
    price = a.price or precio_guardado or precio_recalc
    if not price:
        raise SystemExit("No encontre el precio actual; pasalo con --price.")
    fecha_archivo = datetime.date.fromtimestamp(os.path.getmtime(a.excel)).isoformat()
    if not a.price:
        warnings.append(f"Uso el precio guardado en el Excel ({price:.2f}, archivo modificado el "
                        f"{fecha_archivo}). Si el comite es otro dia, pasa el precio vigente con --price.")
        if precio_recalc and abs(precio_recalc / price - 1) > 0.001:
            warnings.append(f"Al recalcular, Excel actualizo el precio en vivo a {precio_recalc:.2f}.")
    # Los valores por escenario no dependen del precio, pero si el upside y la rentabilidad.
    for v in scenarios.values():
        v["precio_excel_recalculado"] = v.get("precio_excel")

    ref = scenarios.get("base") or next(iter(scenarios.values()))
    multiples = cfg.get("multiplos") or sorted({round(ref["multiplo_salida"] + d) for d in range(-4, 3)})
    rates = cfg.get("tasas") or [0.10, 0.125, 0.15, 0.175, 0.20]
    for extra in (a.hurdle, ref.get("rentabilidad_exigida_excel")):
        if extra is not None and all(abs(extra - r) > 1e-9 for r in rates):
            rates = sorted(rates + [round(extra, 4)])
    for key, v in scenarios.items():
        v.update(analyse(v, price, a.hurdle, fcf0, rates, multiples))
        d = v.get("dif_replica_vs_excel")
        if d is not None and abs(d) > 0.01:
            warnings.append(f"Escenario {key}: mi replica del DCF difiere {d:+.1%} del valor del Excel; "
                            "revisa el mapeo de celdas antes de usar estas cifras.")

    probs = None
    if a.probs:
        p = [float(x) for x in a.probs.split(",")]
        probs = dict(zip(["base", "alcista", "bajista"], p))
        if abs(sum(p) - 1) > 1e-6:
            warnings.append(f"Las probabilidades suman {sum(p):.2f}, no 1.")
    ponderado = None
    if probs and all(k in scenarios for k in probs):
        ponderado = {
            "valor_por_accion_al_hurdle": sum(probs[k] * scenarios[k]["valor_por_accion_al_hurdle"] for k in probs),
            "rentabilidad_implicita": sum(probs[k] * scenarios[k]["rentabilidad_implicita"] for k in probs),
        }
        if all(scenarios[k].get("valor_por_accion_excel") for k in probs):
            ponderado["valor_por_accion_excel"] = sum(probs[k] * scenarios[k]["valor_por_accion_excel"]
                                                      for k in probs)
            ponderado["upside_excel"] = ponderado["valor_por_accion_excel"] / price - 1
        ponderado["upside_al_hurdle"] = ponderado["valor_por_accion_al_hurdle"] / price - 1

    units_note = None
    for sheet, texts in hist.get("titulos_hojas", {}).items():
        for t in texts:
            if re.search(r"thousand|miles", t, re.I) and ref.get("acciones") and ref["acciones"] < 1e5:
                units_note = (f"La hoja '{sheet}' dice '{t}', pero las acciones estan en millones "
                              f"({ref['acciones']:,.0f}); asumo cifras en USD millones.")
    if units_note:
        warnings.append(units_note)

    result = {
        "fuente": os.path.abspath(a.excel),
        "extraido": datetime.datetime.now().isoformat(timespec="seconds"),
        "unidades": "USD millones (salvo por accion)",
        "convencion": "La rentabilidad exigida del usuario se usa como tasa de descuento; "
                      "valor terminal = FCF ultimo ano x multiplo de salida; flujos descontados "
                      "desde el ano 1 de la proyeccion, como en el Excel.",
        "precio": price,
        "fecha_precio": fecha_archivo if not a.price else datetime.date.today().isoformat(),
        "acciones": ref.get("acciones"),
        "capitalizacion": price * ref["acciones"] if ref.get("acciones") else None,
        "deuda_neta": ref.get("deuda_neta"),
        "hurdle": a.hurdle,
        "selector": driver,
        "probabilidades": probs,
        "ponderado": ponderado,
        "fcf_ultimo_real": {"anio": actual_years[-1] if actual_years else None, "valor": fcf0},
        "escenarios": scenarios,
        "historicos": hist,
        "advertencias": warnings,
    }
    out_json = os.path.join(a.out, "valuation.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    # Resumen legible
    print(f"valuation.json -> {out_json}")
    print(f"Precio {price:.2f} | hurdle {a.hurdle:.0%} | selector {driver}")
    for key, v in scenarios.items():
        ri = v["rentabilidad_implicita"]
        print(f"  {SCEN_ES.get(key, key):8s} valor Excel {v.get('valor_por_accion_excel') or 0:7.2f}"
              f" (al {v.get('rentabilidad_exigida_excel') or 0:.1%}, {v['multiplo_salida']:.0f}x)"
              f" | al hurdle {v['valor_por_accion_al_hurdle']:7.2f} ({v['upside_al_hurdle']:+.0%})"
              f" | rentab. implicita {ri:.1%}" if ri is not None else "")
    if ponderado:
        print(f"  Ponderado: {ponderado['valor_por_accion_al_hurdle']:.2f} al hurdle | "
              f"rentab. implicita {ponderado['rentabilidad_implicita']:.1%}")
    for w in warnings:
        print("  ! " + w)


if __name__ == "__main__":
    sys.exit(main())
