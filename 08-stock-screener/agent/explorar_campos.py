"""
Script de comprobación: ¿qué se puede filtrar DE VERDAD con yfinance?

Hay tres fuentes de datos distintas y conviene distinguirlas:

  1) El screener del servidor de Yahoo (yf.screen + EquityQuery).
     Es el único que filtra "entre todas las acciones del mercado".
     Solo admite una lista cerrada de campos -> la imprimimos.

  2) Ticker(...).info -> diccionario con ~150 datos de UNA acción
     (PER, ROE, dividendo, FCF, márgenes...). Sirve para enriquecer
     la tabla una vez tenemos la lista de candidatas.

  3) Los estados financieros (income_stmt, cashflow, balance_sheet).
     Con ellos podemos CALCULAR lo que Yahoo no da hecho:
     ROIC, FCF yield, crecimiento de ventas / EBIT / FCF, etc.
"""
import yfinance as yf
from yfinance import EquityQuery
from yfinance.const import EQUITY_SCREENER_FIELDS, EQUITY_SCREENER_EQ_MAP

SEP = "=" * 78

# ---------------------------------------------------------------- 1) SCREENER
print(SEP)
print("1) CAMPOS FILTRABLES EN EL SCREENER DE YAHOO (EquityQuery.valid_fields)")
print(SEP)
campos = EQUITY_SCREENER_FIELDS
for categoria, lista in campos.items():
    print(f"\n[{categoria}]  ({len(lista)} campos)")
    print("   " + ", ".join(sorted(lista)))

print("\n--- Valores admitidos en los campos de texto (EquityQuery.valid_values) ---")
valores = EQUITY_SCREENER_EQ_MAP
for campo, v in valores.items():
    if isinstance(v, dict):          # exchange viene agrupado por región
        print(f"\n{campo}:")
        for grupo, lista in v.items():
            print(f"   {grupo}: {sorted(lista)}")
    else:
        print(f"\n{campo}: {sorted(v)}")

# ---------------------------------------------------- prueba real de screener
print("\n" + SEP)
print("PRUEBA REAL: acciones de EEUU con PER < 15 y ROE > 15% (5 primeras)")
print(SEP)
consulta = EquityQuery("and", [
    EquityQuery("eq",  ["region", "us"]),
    EquityQuery("lt",  ["peratio.lasttwelvemonths", 15]),
    EquityQuery("gt",  ["returnonequity.lasttwelvemonths", 15]),
    EquityQuery("gt",  ["intradaymarketcap", 2_000_000_000]),
])
resultado = yf.screen(consulta, size=5, sortField="intradaymarketcap", sortAsc=False)
print("Total que cumplen:", resultado.get("total"))
cotizaciones = resultado.get("quotes", [])
if cotizaciones:
    print("Claves que devuelve cada fila del screener:")
    print("   " + ", ".join(sorted(cotizaciones[0].keys())))
    print("\nEjemplo:")
    for c in cotizaciones:
        print(f"   {c.get('symbol'):8} {c.get('shortName','')[:30]:30} "
              f"precio={c.get('regularMarketPrice')} PER={c.get('trailingPE')} "
              f"cap={c.get('marketCap')}")

# --------------------------------------------------------------- 2) .info
print("\n" + SEP)
print("2) Ticker('AAPL').info -> claves con datos fundamentales")
print(SEP)
t = yf.Ticker("AAPL")
info = t.info
interesantes = [k for k in sorted(info) if any(p in k.lower() for p in (
    "pe", "ratio", "yield", "return", "margin", "growth", "cash", "debt",
    "ebitda", "revenue", "enterprise", "book", "dividend", "beta", "marketcap",
    "shares", "price", "sector", "industry", "country", "exchange", "currency"))]
for k in interesantes:
    print(f"   {k:38} = {info[k]}")
print(f"\n   (total de claves en .info: {len(info)})")

# --------------------------------------------- 3) estados financieros
print("\n" + SEP)
print("3) ESTADOS FINANCIEROS ANUALES (filas disponibles para calcular métricas)")
print(SEP)
for nombre, df in [("income_stmt", t.income_stmt),
                   ("cashflow", t.cashflow),
                   ("balance_sheet", t.balance_sheet)]:
    print(f"\n{nombre}: columnas (años) = {[str(c.date()) for c in df.columns]}")
    print("   filas: " + ", ".join(df.index.tolist()))

print("\n--- Filas clave para nuestras métricas (valores AAPL, último año) ---")
ultimo = t.income_stmt.columns[0]
for fila in ["Total Revenue", "EBIT", "Operating Income", "Net Income",
             "Tax Provision", "Pretax Income"]:
    if fila in t.income_stmt.index:
        print(f"   income_stmt[{fila!r}] = {t.income_stmt.loc[fila, ultimo]:,.0f}")
for fila in ["Free Cash Flow", "Operating Cash Flow", "Capital Expenditure"]:
    if fila in t.cashflow.index:
        print(f"   cashflow[{fila!r}] = {t.cashflow.loc[fila, ultimo]:,.0f}")
for fila in ["Invested Capital", "Total Debt", "Stockholders Equity",
             "Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"]:
    if fila in t.balance_sheet.index:
        print(f"   balance_sheet[{fila!r}] = {t.balance_sheet.loc[fila, ultimo]:,.0f}")
