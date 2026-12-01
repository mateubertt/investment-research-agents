"""Datos de mercado vía yfinance: precio de la última sesión, cambios de analistas y próximos eventos."""
import logging
from datetime import date, datetime, timedelta

import pandas as pd
import yfinance as yf

from ..config import Empresa

logging.getLogger("yfinance").setLevel(logging.CRITICAL)

DIAS_EVENTOS = 14


def precios(empresas: list[Empresa]) -> dict[str, dict]:
    """Cierre y variación de la última sesión completa. Fuera de EE.UU. la última fila puede venir
    vacía, por eso se usa el último cierre válido."""
    df = yf.download([e.yahoo for e in empresas], period="15d", interval="1d", group_by="ticker",
                     auto_adjust=False, progress=False, threads=True)
    resultado = {}
    for e in empresas:
        try:
            cierres = df[e.yahoo]["Close"].dropna()
        except KeyError:
            continue
        if len(cierres) < 2:
            continue
        ultimo, previo = float(cierres.iloc[-1]), float(cierres.iloc[-2])
        resultado[e.ticker] = {"sesion": str(cierres.index[-1].date()), "cierre": round(ultimo, 4),
                               "variacion_pct": round(100 * (ultimo / previo - 1), 2), "moneda": e.moneda}
    return resultado


def analistas(emp: Empresa, desde: datetime, hasta: datetime) -> list[dict]:
    df = yf.Ticker(emp.yahoo).upgrades_downgrades
    if df is None or df.empty:
        return []
    fechas = pd.to_datetime(df.index)
    if fechas.tz is None:
        fechas = fechas.tz_localize("UTC")
    df = df[(fechas >= desde) & (fechas < hasta)]
    cambios = []
    for fecha, fila in df.iterrows():
        objetivo, previo = _num(fila.get("currentPriceTarget")), _num(fila.get("priorPriceTarget"))
        # "main"/"reit" sin cambio de precio objetivo es ruido: solo subidas, bajadas, inicios de
        # cobertura y cambios de precio objetivo.
        if fila.get("Action") not in ("up", "down", "init") and (objetivo is None or objetivo == previo):
            continue
        cambios.append({
            "ticker": emp.ticker, "fecha": str(pd.Timestamp(fecha).date()), "firma": fila.get("Firm"),
            "accion": fila.get("Action"), "de": fila.get("FromGrade") or None, "a": fila.get("ToGrade") or None,
            "precio_objetivo": objetivo, "precio_objetivo_previo": previo,
        })
    return cambios


def eventos(emp: Empresa, hoy: date) -> list[dict]:
    """Resultados y dividendos de los próximos DIAS_EVENTOS días."""
    cal = yf.Ticker(emp.yahoo).calendar or {}
    limite = hoy + timedelta(days=DIAS_EVENTOS)
    encontrados = []
    for clave, nombre in (("Earnings Date", "Resultados"), ("Ex-Dividend Date", "Fecha ex-dividendo"),
                          ("Dividend Date", "Pago de dividendo")):
        valores = cal.get(clave)
        for v in valores if isinstance(valores, list) else [valores]:
            if isinstance(v, date) and hoy <= v <= limite:
                encontrados.append({"ticker": emp.ticker, "evento": nombre, "fecha": v.isoformat()})
    return encontrados


def _num(v) -> float | None:
    try:
        v = float(v)
        return None if pd.isna(v) or v == 0 else round(v, 2)
    except (TypeError, ValueError):
        return None
