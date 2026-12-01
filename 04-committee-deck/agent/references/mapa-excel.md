# Cómo lee el extractor el Excel del usuario

Los modelos del usuario no comparten plantilla (Uber, Netflix, HP, NZME y Hellofresh tienen hojas
y filas distintas), así que `extract_excel.py` busca **etiquetas**, no celdas fijas.

## Detección automática
- **Selector de escenarios:** celda numérica a la derecha de "SCENARIO SELECTION" en las primeras
  filas. Se prefiere la hoja de supuestos (Assumptions): es la que mueve el modelo. 1 = Base,
  2 = Bull, 3 = Bear. Las demás hojas con selector se sincronizan solo como etiqueta.
- **Hoja de valorización:** nombre "Valuation" / "Valoración" / "DCF" (no "Reverse").
  - FCF proyectado: fila "Unlevered Free Cash Flow" o "Free Cash Flow"; años desde la fila de
    encabezados FY más cercana.
  - Rentabilidad exigida: fila "WACC". Múltiplo de salida: número < 100 en la fila "Terminal Value".
  - Deuda neta ("Net Debt"), acciones ("Shares Outstanding"), valor por acción ("Equity Value per
    Share"), precio ("Current Price" o "Precio Actual").
  - Se lee el bloque de números a la derecha de cada etiqueta hasta la primera celda con texto, para
    no mezclar tablas vecinas en la misma fila.
- **Históricos** (hoja Model / Financial Statements): Revenue, EBITDA, EBIT, Net income attributable,
  EPS diluted, Unlevered Free Cash Flow, ROIC, EBITDA Margin.

## Control de mapeo
El extractor replica el DCF del Excel: suma de FCF descontados desde el año 1 de la proyección +
FCF del último año × múltiplo, menos deuda neta, dividido por acciones. Si su resultado difiere más
de 1% del "Equity Value per Share" del Excel, avisa: el mapeo no es confiable.

## Overrides (`--map mapa.json`)
```json
{
  "driver": {"sheet": "Assumptions", "cell": "H2"},
  "valuation_sheet": "Valuation",
  "model_sheet": "Model",
  "labels": {
    "fcf": ["^free cash flow to firm$"],
    "required_return": ["^discount rate$"],
    "terminal": ["exit multiple"],
    "price": ["^share price$"]
  },
  "hist_labels": {"ingresos": ["^net sales$"]},
  "tasas": [0.10, 0.125, 0.15, 0.175, 0.20],
  "multiplos": [12, 13, 14, 15, 16, 17, 18]
}
```
Guardar el mapa junto al deck (`output/<TICKER>/mapa.json`) para reutilizarlo.

## Precio
Por defecto se usa el precio **guardado** en el archivo (reproducible). Excel puede actualizar
precios en vivo al abrir el libro; esos valores se reportan como advertencia pero no se usan.
Para otro precio o fecha: `--price`.

## Problemas típicos a reportar al usuario
- Selectores de escenario que no coinciden entre hojas (etiquetas engañosas).
- Celdas `#REF!` / `#VALUE!` en Valuation o Reverse DCF.
- Títulos heredados de otra empresa o unidades mal rotuladas ("in $ thousands" con cifras en millones).
- Acciones del modelo distintas de las acciones diluidas más recientes.
