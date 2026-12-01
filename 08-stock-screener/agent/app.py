"""
Screener de acciones con datos en vivo de Yahoo Finance (yfinance).

Cómo funciona (dos etapas):

  ETAPA 1 - Filtro en el servidor de Yahoo.
      Yahoo tiene un screener propio que admite una lista cerrada de campos
      (ver explorar_campos.py). Traducimos los filtros del usuario a una
      EquityQuery y Yahoo nos devuelve las candidatas (máx. 250 por página).

  ETAPA 2 - Enriquecer cada candidata.
      Las filas del screener solo traen precio, capitalización, PER...
      Para el resto (ROE, márgenes, FCF...) pedimos Ticker(x).info y, si el
      usuario marca "métricas avanzadas", los estados financieros anuales
      para CALCULAR ROIC, FCF yield, P/FCF, EV/FCF y crecimientos a 3 años.
      Los filtros sobre métricas calculadas se aplican aquí, en Python.

Arranque:  python app.py   (abre el navegador en http://127.0.0.1:8000)
"""
import math
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
import yfinance as yf
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from yfinance import EquityQuery
from yfinance.const import EQUITY_SCREENER_EQ_MAP

PUERTO = 8000
URL = f"http://127.0.0.1:{PUERTO}"
ABRIR_NAVEGADOR = False          # se pone a True solo al ejecutar `python app.py`


@asynccontextmanager
async def al_arrancar(app):
    """Hook de arranque de FastAPI: se ejecuta cuando el servidor YA escucha,
    así el navegador nunca llega antes de que haya página que cargar."""
    if ABRIR_NAVEGADOR:
        print()
        print("=" * 60)
        print(f"  Screener listo en:  {URL}")
        print("  Si el navegador no se abre solo, copia esa direccion.")
        print("  NO cierres esta ventana mientras uses la web (Ctrl+C para apagar).")
        print("=" * 60)
        print()
        webbrowser.open(URL)
    yield                        # aquí vive la app; lo de después sería el apagado


app = FastAPI(title="Screener LXIA", lifespan=al_arrancar)
CARPETA = Path(__file__).parent

# =============================================================================
# 1) CATÁLOGO DE FILTROS QUE RESUELVE YAHOO (nombres sacados de explorar_campos.py)
#
#    unidad:  "%"  -> el usuario escribe 15 para 15 %, Yahoo también espera 15
#             "x"  -> múltiplo o ratio (PER 12, EV/EBITDA 8...)
#             "M"  -> millones de dólares; se multiplica por 1e6 antes de enviar
#             "n"  -> número sin unidad (beta, años, volumen)
# =============================================================================
FILTROS_YAHOO = [
    # --- Valoración ---
    dict(id="per",           grupo="Valoración", etiqueta="PER (12 meses)",        campo="peratio.lasttwelvemonths",                        unidad="x"),
    dict(id="peg",           grupo="Valoración", etiqueta="PEG (5 años)",          campo="pegratio_5y",                                     unidad="x"),
    dict(id="p_vl",          grupo="Valoración", etiqueta="Precio / Valor libros", campo="pricebookratio.quarterly",                        unidad="x"),
    dict(id="p_ventas",      grupo="Valoración", etiqueta="Precio / Ventas",       campo="lastclosemarketcaptotalrevenue.lasttwelvemonths", unidad="x"),
    dict(id="ev_ventas",     grupo="Valoración", etiqueta="EV / Ventas",           campo="lastclosetevtotalrevenue.lasttwelvemonths",       unidad="x"),
    dict(id="ev_ebitda",     grupo="Valoración", etiqueta="EV / EBITDA",           campo="lastclosetevebitda.lasttwelvemonths",             unidad="x"),
    dict(id="ev_ebit",       grupo="Valoración", etiqueta="EV / EBIT",             campo="lastclosetevebit.lasttwelvemonths",               unidad="x"),
    # --- Rentabilidad ---
    dict(id="roe",           grupo="Rentabilidad", etiqueta="ROE",                          campo="returnonequity.lasttwelvemonths",       unidad="%"),
    dict(id="roa",           grupo="Rentabilidad", etiqueta="ROA",                          campo="returnonassets.lasttwelvemonths",       unidad="%"),
    dict(id="rotc",          grupo="Rentabilidad", etiqueta="Rentab. capital total (≈ROIC)", campo="returnontotalcapital.lasttwelvemonths", unidad="%"),
    dict(id="margen_bruto",  grupo="Rentabilidad", etiqueta="Margen bruto",                 campo="grossprofitmargin.lasttwelvemonths",    unidad="%"),
    dict(id="margen_ebitda", grupo="Rentabilidad", etiqueta="Margen EBITDA",                campo="ebitdamargin.lasttwelvemonths",         unidad="%"),
    dict(id="margen_neto",   grupo="Rentabilidad", etiqueta="Margen neto",                  campo="netincomemargin.lasttwelvemonths",      unidad="%"),
    # --- Dividendo ---
    dict(id="div_yield",     grupo="Dividendo", etiqueta="Rentabilidad por dividendo",        campo="dividendyield",                              unidad="%"),
    dict(id="div_yield_fwd", grupo="Dividendo", etiqueta="Rent. dividendo estimada",          campo="forward_dividend_yield",                     unidad="%"),
    dict(id="div_anios",     grupo="Dividendo", etiqueta="Años seguidos subiendo dividendo",  campo="consecutive_years_of_dividend_growth_count", unidad="n"),
    # --- Crecimiento a 1 año (últimos 12 meses vs. los 12 anteriores) ---
    dict(id="crec_ventas",      grupo="Crecimiento 1 año", etiqueta="Ventas",                          campo="totalrevenues1yrgrowth.lasttwelvemonths",       unidad="%"),
    dict(id="crec_ventas_trim", grupo="Crecimiento 1 año", etiqueta="Ventas (último trimestre interanual)", campo="quarterlyrevenuegrowth.quarterly",         unidad="%"),
    dict(id="crec_ebitda",      grupo="Crecimiento 1 año", etiqueta="EBITDA",                          campo="ebitda1yrgrowth.lasttwelvemonths",              unidad="%"),
    dict(id="crec_bn",          grupo="Crecimiento 1 año", etiqueta="Beneficio neto",                  campo="netincome1yrgrowth.lasttwelvemonths",           unidad="%"),
    dict(id="crec_bpa",         grupo="Crecimiento 1 año", etiqueta="BPA diluido",                     campo="dilutedeps1yrgrowth.lasttwelvemonths",          unidad="%"),
    dict(id="crec_fco",         grupo="Crecimiento 1 año", etiqueta="Flujo de caja operativo",         campo="cashfromoperations1yrgrowth.lasttwelvemonths",  unidad="%"),
    dict(id="crec_fcf",         grupo="Crecimiento 1 año", etiqueta="FCF apalancado",                  campo="leveredfreecashflow1yrgrowth.lasttwelvemonths", unidad="%"),
    # --- Deuda y liquidez ---
    dict(id="dn_ebitda",  grupo="Deuda y liquidez", etiqueta="Deuda neta / EBITDA",      campo="netdebtebitda.lasttwelvemonths",       unidad="x"),
    dict(id="dt_ebitda",  grupo="Deuda y liquidez", etiqueta="Deuda total / EBITDA",     campo="totaldebtebitda.lasttwelvemonths",     unidad="x"),
    dict(id="deuda_pn",   grupo="Deuda y liquidez", etiqueta="Deuda total / Patrimonio", campo="totaldebtequity.lasttwelvemonths",     unidad="%"),
    dict(id="cobertura",  grupo="Deuda y liquidez", etiqueta="EBIT / Intereses",         campo="ebitinterestexpense.lasttwelvemonths", unidad="x"),
    dict(id="ratio_corr", grupo="Deuda y liquidez", etiqueta="Ratio corriente",          campo="currentratio.lasttwelvemonths",        unidad="x"),
    dict(id="altman",     grupo="Deuda y liquidez", etiqueta="Altman Z",                 campo="altmanzscoreusingtheaveragestockinformationforaperiod.lasttwelvemonths", unidad="n"),
    # --- Tamaño y mercado ---
    dict(id="cap",           grupo="Tamaño y mercado", etiqueta="Capitalización (millones USD)",     campo="intradaymarketcap",                    unidad="M"),
    dict(id="fcf_abs",       grupo="Tamaño y mercado", etiqueta="FCF apalancado (millones USD)",     campo="leveredfreecashflow.lasttwelvemonths", unidad="M"),
    dict(id="beta",          grupo="Tamaño y mercado", etiqueta="Beta",                              campo="beta",                                 unidad="n"),
    dict(id="var_52s",       grupo="Tamaño y mercado", etiqueta="Variación 52 semanas",              campo="fiftytwowkpercentchange",              unidad="%"),
    dict(id="insiders",      grupo="Tamaño y mercado", etiqueta="% en manos de insiders",            campo="pctheldinsider",                       unidad="%"),
    dict(id="institucional", grupo="Tamaño y mercado", etiqueta="% institucional",                   campo="pctheldinst",                          unidad="%"),
    dict(id="short",         grupo="Tamaño y mercado", etiqueta="% cortos sobre flotante",           campo="short_percentage_of_float.value",      unidad="%"),
    dict(id="volumen",       grupo="Tamaño y mercado", etiqueta="Volumen medio 3 meses (títulos)",   campo="avgdailyvol3m",                        unidad="n"),
]
FILTROS_YAHOO_POR_ID = {f["id"]: f for f in FILTROS_YAHOO}

# =============================================================================
# 2) MÉTRICAS CALCULADAS POR NOSOTROS (se filtran en Python, tras la etapa 1)
#    fuente "cotizacion" -> sale de la propia fila del screener (gratis, 0 peticiones)
#    fuente "info"       -> solo necesita Ticker.info (rápido, 1 petición)
#    fuente "estados"    -> necesita los estados financieros (lento; casilla "avanzadas")
# =============================================================================
METRICAS_CALCULADAS = [
    dict(id="dist_min_52s", etiqueta="Distancia al mínimo de 52 semanas (% por encima)",       unidad="%", fuente="cotizacion"),
    dict(id="dist_max_52s", etiqueta="Distancia al máximo de 52 semanas (% por debajo, negativo)", unidad="%", fuente="cotizacion"),
    dict(id="pos_52s",      etiqueta="Posición en el rango de 52 semanas (0 = mínimo, 100 = máximo)", unidad="%", fuente="cotizacion"),
    dict(id="fcf_yield",    etiqueta="FCF yield (FCF / capitalización)",         unidad="%", fuente="info"),
    dict(id="p_fcf",        etiqueta="Precio / FCF",                             unidad="x", fuente="info"),
    dict(id="ev_fcf",       etiqueta="EV / FCF",                                 unidad="x", fuente="info"),
    dict(id="per_fwd",      etiqueta="PER estimado (forward)",                   unidad="x", fuente="info"),
    dict(id="payout",       etiqueta="Payout",                                   unidad="%", fuente="info"),
    dict(id="roic",         etiqueta="ROIC = EBIT·(1−t) / Capital invertido",    unidad="%", fuente="estados"),
    dict(id="cagr_ventas",  etiqueta="Crecimiento ventas 3 años (anualizado)",   unidad="%", fuente="estados"),
    dict(id="cagr_ebit",    etiqueta="Crecimiento EBIT 3 años (anualizado)",     unidad="%", fuente="estados"),
    dict(id="cagr_fcf",     etiqueta="Crecimiento FCF 3 años (anualizado)",      unidad="%", fuente="estados"),
    dict(id="crec_ebit_1a", etiqueta="Crecimiento EBIT 1 año",                   unidad="%", fuente="estados"),
]
METRICAS_POR_ID = {m["id"]: m for m in METRICAS_CALCULADAS}


# =============================================================================
# 3) MODELO DE LA PETICIÓN QUE ENVÍA EL NAVEGADOR (FastAPI valida el JSON)
# =============================================================================
class Rango(BaseModel):
    min: float | None = None
    max: float | None = None


class Peticion(BaseModel):
    regiones: list[str] = []             # códigos de Yahoo: "us", "es", "cl"...
    bolsas: list[str] = []               # códigos de exchange: NMS, NYQ, MCE...
    sectores: list[str] = []
    industrias: list[str] = []
    filtros: dict[str, Rango] = {}       # id de FILTROS_YAHOO -> rango
    calculadas: dict[str, Rango] = {}    # id de METRICAS_CALCULADAS -> rango
    avanzadas: bool = False              # ¿descargar estados financieros?
    maximo: int = 100                    # candidatas a traer de Yahoo (1..500)


# =============================================================================
# 4) ETAPA 1: construir la EquityQuery y preguntar a Yahoo
# =============================================================================
def condicion_lista(campo: str, valores: list[str]) -> EquityQuery:
    """Uno -> EQ; varios -> IS-IN (yfinance lo convierte en un OR de EQ)."""
    if len(valores) == 1:
        return EquityQuery("eq", [campo, valores[0]])
    return EquityQuery("is-in", [campo, *valores])


def construir_consulta(p: Peticion) -> EquityQuery:
    condiciones = []
    for campo, valores in (("region", p.regiones), ("exchange", p.bolsas),
                           ("sector", p.sectores), ("industry", p.industrias)):
        if valores:
            condiciones.append(condicion_lista(campo, valores))

    for fid, rango in p.filtros.items():
        if fid not in FILTROS_YAHOO_POR_ID:
            raise HTTPException(400, f"Filtro desconocido: {fid}")
        f = FILTROS_YAHOO_POR_ID[fid]
        escala = 1e6 if f["unidad"] == "M" else 1
        lo = None if rango.min is None else rango.min * escala
        hi = None if rango.max is None else rango.max * escala
        if lo is not None and hi is not None:
            condiciones.append(EquityQuery("btwn", [f["campo"], lo, hi]))
        elif lo is not None:
            condiciones.append(EquityQuery("gte", [f["campo"], lo]))
        elif hi is not None:
            condiciones.append(EquityQuery("lte", [f["campo"], hi]))

    if not condiciones:                  # Yahoo exige al menos una condición
        condiciones.append(EquityQuery("gt", ["intradaymarketcap", 0]))
    return condiciones[0] if len(condiciones) == 1 else EquityQuery("and", condiciones)


def buscar_en_yahoo(consulta: EquityQuery, maximo: int) -> tuple[list[dict], int]:
    """Pagina de 250 en 250 (límite de Yahoo) hasta reunir `maximo` filas."""
    filas, total, offset = [], 0, 0
    while len(filas) < maximo:
        tam = min(250, maximo - len(filas))
        r = yf.screen(consulta, size=tam, offset=offset,
                      sortField="intradaymarketcap", sortAsc=False)
        total = r.get("total", 0)
        lote = r.get("quotes", [])
        # Yahoo cuela ETFs y fondos en la lista; nos quedamos solo con acciones
        filas.extend(q for q in lote if q.get("quoteType") == "EQUITY")
        offset += len(lote)
        if len(lote) < tam or offset >= total:
            break
    return filas, total


# =============================================================================
# 5) ETAPA 2: enriquecer cada ticker (con caché en memoria para no repetir)
# =============================================================================
CACHE: dict[str, tuple[float, dict]] = {}   # clave -> (momento, datos)
CACHE_TTL = 30 * 60                          # 30 minutos


def con_cache(clave: str, calcular):
    ahora = time.time()
    if clave in CACHE and ahora - CACHE[clave][0] < CACHE_TTL:
        return CACHE[clave][1]
    datos = calcular()
    CACHE[clave] = (ahora, datos)
    return datos


def pct(x):
    """Tanto por uno (0.153) -> porcentaje (15.3). None si no hay dato."""
    return None if x is None else x * 100


def div(a, b):
    """División segura: None si falta algo o el denominador es 0."""
    if a is None or b is None or b == 0:
        return None
    return a / b


def desde_info(symbol: str) -> dict:
    """Métricas que salen de Ticker.info (una sola petición a Yahoo)."""
    info = yf.Ticker(symbol).info or {}
    fcf, cap, ev = info.get("freeCashflow"), info.get("marketCap"), info.get("enterpriseValue")
    # Ojo: en ADRs y OTC Yahoo da el FCF en la moneda de las cuentas (p. ej. wones)
    # y la capitalización en la de cotización (USD). Mezclarlas da ratios absurdas.
    misma_moneda = info.get("financialCurrency") == info.get("currency")
    if not misma_moneda:
        fcf = None
    return dict(
        moneda_cuentas=info.get("financialCurrency"),
        sector=info.get("sector"), industria=info.get("industry"), pais=info.get("country"),
        roe=pct(info.get("returnOnEquity")), roa=pct(info.get("returnOnAssets")),
        margen_bruto=pct(info.get("grossMargins")), margen_op=pct(info.get("operatingMargins")),
        margen_neto=pct(info.get("profitMargins")),
        div_yield=info.get("dividendYield"),              # ya viene en %
        payout=pct(info.get("payoutRatio")),
        crec_ventas=pct(info.get("revenueGrowth")), crec_bn=pct(info.get("earningsGrowth")),
        per_fwd=info.get("forwardPE"), peg=info.get("trailingPegRatio"),
        p_vl=info.get("priceToBook"), p_ventas=info.get("priceToSalesTrailing12Months"),
        ev_ebitda=info.get("enterpriseToEbitda"), ev_ventas=info.get("enterpriseToRevenue"),
        deuda_pn=info.get("debtToEquity"),                # ya viene en %
        ratio_corr=info.get("currentRatio"), beta=info.get("beta"),
        fcf_m=div(fcf, 1e6), ev_m=div(ev, 1e6),
        fcf_yield=pct(div(fcf, cap)), p_fcf=div(cap, fcf), ev_fcf=div(ev, fcf),
    )


def fila(df, nombre, i=0):
    """Valor de la fila `nombre` en la columna i (0 = año más reciente)."""
    try:
        v = df.loc[nombre].iloc[i]
    except (KeyError, IndexError):
        return None
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    return float(v)


def cagr(df, nombre, anios=3):
    """Crecimiento anualizado entre el año más reciente y `anios` atrás."""
    if df.shape[1] <= anios:
        return None
    fin, ini = fila(df, nombre, 0), fila(df, nombre, anios)
    if fin is None or ini is None or ini <= 0 or fin <= 0:
        return None                      # con signos distintos la CAGR no tiene sentido
    return pct((fin / ini) ** (1 / anios) - 1)


def desde_estados(symbol: str) -> dict:
    """Métricas calculadas con los estados financieros anuales (3 peticiones)."""
    t = yf.Ticker(symbol)
    inc, cf, bs = t.income_stmt, t.cashflow, t.balance_sheet

    nombre_ebit = "EBIT" if fila(inc, "EBIT") is not None else "Operating Income"
    ebit, ebit_ant = fila(inc, nombre_ebit, 0), fila(inc, nombre_ebit, 1)

    tasa = fila(inc, "Tax Rate For Calcs")
    if tasa is None:
        tasa = div(fila(inc, "Tax Provision"), fila(inc, "Pretax Income"))
    if tasa is None or not (0 <= tasa <= 0.5):
        tasa = 0.25                      # tipo impositivo razonable si el dato es raro

    nopat = None if ebit is None else ebit * (1 - tasa)
    return dict(
        roic=pct(div(nopat, fila(bs, "Invested Capital"))),
        cagr_ventas=cagr(inc, "Total Revenue"),
        cagr_ebit=cagr(inc, nombre_ebit),
        cagr_fcf=cagr(cf, "Free Cash Flow"),
        crec_ebit_1a=None if ebit is None or not ebit_ant else pct((ebit - ebit_ant) / abs(ebit_ant)),
    )


def enriquecer(q: dict, avanzadas: bool) -> dict:
    """Une la fila del screener + info (+ estados) en una fila para la tabla."""
    s = q["symbol"]
    fila_tabla = dict(
        ticker=s, nombre=q.get("longName") or q.get("shortName") or s,
        precio=q.get("regularMarketPrice"), moneda=q.get("currency"),
        bolsa=q.get("fullExchangeName"),
        cap_m=div(q.get("marketCap"), 1e6),
        per=q.get("trailingPE"), var_52s=q.get("fiftyTwoWeekChangePercent"),
        min_52s=q.get("fiftyTwoWeekLow"), max_52s=q.get("fiftyTwoWeekHigh"),
    )
    # Rango de 52 semanas: calculado con el precio actual y los extremos del año
    precio, lo, hi = fila_tabla["precio"], fila_tabla["min_52s"], fila_tabla["max_52s"]
    fila_tabla["dist_min_52s"] = pct(div(precio - lo, lo)) if precio is not None and lo else None
    fila_tabla["dist_max_52s"] = pct(div(precio - hi, hi)) if precio is not None and hi else None
    fila_tabla["pos_52s"] = pct(div(precio - lo, hi - lo)) if None not in (precio, lo, hi) and hi != lo else None
    try:
        fila_tabla.update(con_cache("info:" + s, lambda: desde_info(s)))
        if avanzadas:
            fila_tabla.update(con_cache("estados:" + s, lambda: desde_estados(s)))
    except Exception as e:               # un ticker roto no debe tumbar la búsqueda
        fila_tabla["error"] = f"{type(e).__name__}: {e}"
    return fila_tabla


def pasa_filtros_calculados(f: dict, calculadas: dict[str, Rango]) -> bool:
    for mid, rango in calculadas.items():
        v = f.get(mid)
        if v is None:
            return False
        if rango.min is not None and v < rango.min:
            return False
        if rango.max is not None and v > rango.max:
            return False
    return True


# =============================================================================
# 6) RUTAS HTTP
# =============================================================================
@app.get("/")
def portada():
    return FileResponse(CARPETA / "index.html")


@app.get("/api/opciones")
def opciones():
    """Listas para los desplegables y el catálogo de filtros (lo lee index.html)."""
    m = EQUITY_SCREENER_EQ_MAP
    return dict(
        regiones=sorted(m["region"]),
        bolsas={r: sorted(v) for r, v in m["exchange"].items()},
        sectores=sorted(m["sector"]),
        industrias={s: sorted(v) for s, v in m["industry"].items()},
        filtros_yahoo=FILTROS_YAHOO,
        metricas_calculadas=METRICAS_CALCULADAS,
    )


@app.post("/api/buscar")
def buscar(p: Peticion):
    if not 1 <= p.maximo <= 500:
        raise HTTPException(400, "maximo debe estar entre 1 y 500")
    for mid in p.calculadas:
        if mid not in METRICAS_POR_ID:
            raise HTTPException(400, f"Métrica calculada desconocida: {mid}")
        if METRICAS_POR_ID[mid]["fuente"] == "estados" and not p.avanzadas:
            raise HTTPException(400, f"El filtro '{mid}' necesita marcar 'métricas avanzadas'")

    t0 = time.time()
    try:
        consulta = construir_consulta(p)
    except ValueError as e:              # p. ej. región o industria que Yahoo no conoce
        raise HTTPException(400, f"Valor no admitido por Yahoo: {e}")
    try:
        candidatas, total = buscar_en_yahoo(consulta, p.maximo)
    except Exception as e:
        raise HTTPException(502, f"Yahoo no respondió: {e}")

    # Enriquecer en paralelo: Yahoo tarda ~0,5-2 s por ticker; en serie sería eterno
    with ThreadPoolExecutor(max_workers=8) as pool:
        filas = list(pool.map(lambda q: enriquecer(q, p.avanzadas), candidatas))

    filas = [f for f in filas if pasa_filtros_calculados(f, p.calculadas)]
    return dict(
        total_yahoo=total, traidas=len(candidatas), mostradas=len(filas),
        segundos=round(time.time() - t0, 1),
        consulta=consulta.to_dict(),     # para que veas qué se envió a Yahoo
        filas=filas,
    )


# =============================================================================
# 7) ARRANQUE: python app.py  -> servidor + abrir el navegador
# =============================================================================
def puerto_libre(inicial: int) -> int:
    """Devuelve `inicial` si está libre; si no, el primer puerto libre siguiente."""
    import socket
    for p in range(inicial, inicial + 20):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", p)) != 0:   # nadie responde -> libre
                return p
    return inicial


if __name__ == "__main__":
    PUERTO = puerto_libre(PUERTO)
    URL = f"http://127.0.0.1:{PUERTO}"
    ABRIR_NAVEGADOR = True       # al_arrancar() lo lee cuando el servidor ya escucha
    uvicorn.run(app, host="127.0.0.1", port=PUERTO)
