# Estructura del deck y tipos de lámina (versión 2)

**Regla de diseño:** el usuario quiere decks visuales. Cada lámina de contenido lleva un gráfico
(comparativo con pares o ilustrativo) salvo las pocas que son tabla por naturaleza (promesas de la
dirección, riesgos, vigilancia, anexo). Los gráficos salen de los mismos datos y cálculos que usa la
tesis escrita. **No incluir plan de entrada por tramos** ni condiciones de compra.

## Estructura estándar (≈27 láminas)

| # | Sección | Lámina | Tipo |
|---|---|---|---|
| 1 | — | Portada oscura con 3 chips: precio, capitalización, TIR del caso base | `portada` |
| 2 | — | **Tesis en una página**: tesis, por qué nos gusta, qué vemos distinto, TIR por escenario, riesgos y qué vigilamos | `una_pagina_auto` |
| 3 | — | Índice | `indice` |
| 4 | 01 | Separador | `separador` |
| 5-7 | 01 | Historia en un párrafo (`intro`) + escala con CAGR, mezcla de negocios, economía unitaria | `grafico_sowhat`, `grafico_doble` |
| 8 | 02 | Separador | `separador` |
| 9 | 02 | Navegador de pilares A-E | `navegador` |
| 10-19 | 02 | 1-3 láminas por pilar. Pares: crecimiento trimestral, tabla de la industria, KPI del sector, panel 2×2 de rentabilidad, recompras/dilución, dispersión múltiplo vs crecimiento. Empresa: caja y recompras, ROIC vs costo de capital, EPS vs P/E | `grafico_sowhat`, `grafico_doble`, `tabla_calor`, `panel_cuatro`, `dispersion_sowhat`, `tabla_sowhat` |
| 20 | 02 | Scorecard de criterios | `scorecard` |
| 21 | 03 | Separador "Valorización" (WACC = rentabilidad exigida; salida por múltiplo) | `separador` |
| 22 | 03 | **Cockpit Base / Bull / Bear**: TIR comprando hoy (vs TIR exigida y hurdle), valor a la TIR exigida, supuestos (TIR exigida = WACC, múltiplo, crecimiento, gastos, margen), resultados 2030 con CAGR, ponderado | `cockpit_auto` |
| 23 | 03 | **Sensibilidad de los tres escenarios** (rentabilidad exigida × múltiplo) | `sensibilidad_triple_auto` |
| 24 | 04 | Separador "Riesgos y seguimiento" | `separador` |
| 25 | 04 | Riesgos: mecanismo y señal temprana | `tabla_sowhat` |
| 26 | 04 | Indicadores a vigilar: confirma / invalida | `tabla` |
| 27 | Anexo | Números históricos | `tabla` |

El último pilar es siempre la *lectura diferente* (dónde se equivoca el mercado; qué descuenta el
precio: `cagr_fcf_que_descuenta_precio` vs `cagr_fcf_escenario`).

## Datos de los gráficos

1. **Pares** (genérico): `scripts/datos_pares.py --work <ticker>_work --empresa <Nombre> --directo <Comparable>
   --out <SALIDA>/<TICKER>/graficos_pares.json [--overrides overrides_pares.json]`. Claves:
   `tabla_industria`, `indice_reservas`, `crecimiento_trimestral`, `ebitda_reservas_trimestral`,
   `panel_rentabilidad.{margen_operativo, fcf_reservas, roic, sbc_ingresos}`, `acciones`,
   `dispersion_crecimiento`, `dispersion_margen`. Revisar que las cifras coincidan con las de la tesis
   (la tesis aplica correcciones puntuales; replicarlas en `overrides_pares.json`, ver el ejemplo de Uber).
2. **Empresa** (específico): escribir `output/<TICKER>/datos_empresa.py` leyendo `raw/<TICKER>_kpi.json`
   y replicando el `make_charts.py` de la tesis (ver `references/ejemplo_uber_datos_empresa.py`).
   Produce `graficos_empresa.json`.
3. En `deck.json`, usar `{"$ref": "graficos_pares.json#clave"}`; se pueden sobrescribir campos
   agregándolos junto al `$ref`.

## Marcadores de valuation.json

`{{ruta|formato}}`. Formatos: `pct0 pct1 pct0s pct1s pp1 usd0 usd2 num0 num1 num2 x0 x1 musd musd0 raw fecha`.

| Marcador | Qué es |
|---|---|
| `precio`, `fecha_precio`, `capitalizacion`, `hurdle`, `acciones`, `deuda_neta` | Datos de mercado y del modelo |
| `<esc>.valor_por_accion_excel` / `<esc>.upside_excel` | Valor del modelo a la rentabilidad exigida del Excel y su variación vs precio |
| `<esc>.rentabilidad_exigida_excel`, `<esc>.multiplo_salida` | WACC (rentabilidad exigida) y múltiplo de salida del Excel |
| `<esc>.rentabilidad_implicita` / `<esc>.exceso_sobre_hurdle_pp` | TIR implícita al precio de hoy; diferencia con el hurdle |
| `<esc>.multiplo_necesario_al_hurdle` | Múltiplo con el que el precio rinde justo el hurdle |
| `<esc>.cagr_fcf_escenario` / `<esc>.cagr_fcf_que_descuenta_precio` | Crecimiento del FCF del escenario / el que basta para rendir el hurdle |
| `<esc>.cagr_ingresos`, `<esc>.margen_ebitda_final`, `<esc>.ingresos_final`, `<esc>.fcf_final`, `<esc>.eps_final` | Resumen de la proyección de cada escenario |
| `ponderado.valor_por_accion_excel`, `ponderado.upside_excel`, `ponderado.rentabilidad_implicita` | Ponderados por probabilidad |
| `historicos.<serie>.<año>` | Series del caso base: `ingresos`, `ebitda`, `margen_ebitda`, `ebit`, `utilidad_neta`, `eps`, `fcf`, `roic` |

## Tipos de lámina

Textos admiten `**negrita**` y `~~rojo~~`. `fuente` va al pie; `tag` es la etiqueta superior derecha.

- **portada**: `titulo`, `subtitulo`, `chips` [[valor, etiqueta]] (3), `fecha`.
- **separador**: `numero`, `titulo`, `subtitulo`.
- **indice**: `titulo`, `secciones` [[num, título, descripción]].
- **una_pagina_auto**: `titulo`, `tesis`, `por_que` (4), `lectura` (3), `riesgos` (3), `vigilar` (3).
  La columna de valorización (TIR por escenario vs hurdle, ponderado, base) sale sola del Excel.
- **navegador**: `titulo`, `pilares` [[letra, nombre, idea]], `activo` (letra o null).
- **grafico_sowhat**: `titulo`, `titulo_grafico`, `grafico`, `conclusiones` (3), `callout` {valor, texto},
  `intro` (párrafo a todo el ancho bajo el título; p. ej. la historia de la empresa).
- **grafico_doble**: `titulo`, `izq`/`der` {titulo, grafico | dispersion, callout?}, `conclusion`, `proporcion`.
- **panel_cuatro**: `titulo`, `graficos` (4 × {titulo, grafico}), `conclusion`. En gráficos chicos solo se
  rotulan la empresa y el comparable directo.
- **dispersion_sowhat**: `titulo`, `titulo_grafico`, `datos` (dispersión), `conclusiones`.
- **tabla_calor**: `titulo`, `datos` {filas, columnas[{nombre, valores, mejor_alto, formato}]}, `resaltar`, `conclusion`.
- **tabla_sowhat** / **tabla** / **puntos_sowhat** / **scorecard**: como antes (ver ejemplo).
- **cockpit_auto**: `titulo`, `filas` [[grupo|null, etiqueta, fuente, formato]], `conclusion`.
  `fuente`: `exigida`, `multiplo`, una clave del escenario (`cagr_ingresos`, `margen_ebitda_final`,
  `ingresos_final`, `fcf_final`, `eps_final`, …), `sup:<regex>` (fila de supuestos de la hoja del
  selector, último año) o `sup_suma:<regex>` (suma de filas, p. ej. gastos como % de ingresos).
- **sensibilidad_triple_auto**: `titulo`, `tasas` (subconjunto, incluir hurdle y exigida), `conclusion`.

### Diccionario de gráfico (`grafico`)
`tipo`: columnas | columnas_apiladas | barras | barras_apiladas | lineas | area_apilada;
`categorias`; `series` [[nombre, valores]]; `formato` (formato Excel: `0.0`, `+0"%"`, `0.0"x"`);
`min`/`max`; `resaltar` (serie de la empresa → azul) y `directo` (comparable → cian), resto gris;
`etiquetas_finales` (true | "destacadas"): rotula el último punto de cada línea, sin leyenda;
`colores` / `colores_puntos` (azul, cian, marino, gris, gris_claro, gris_oscuro, rojo, azul_medio);
`resaltar_categoria`; `negativos_rojo`; `proyectado_desde` (índice); `color_etiquetas`;
`linea_secundaria` {nombre, valores, formato, min, max, mismo_eje, punteada, sin_etiquetas, color}
para combinados barras + línea. En `barras` la primera categoría queda abajo.
`cagr` [{desde, hasta, periodos (años), serie, etiqueta, texto}]: flecha de crecimiento con rótulo
"CAGR +x% anual" (barras o líneas de una serie; evitar en combinados con línea secundaria).
`insignias` [texto]: rótulos arriba del gráfico (CAGR de otras series, variación en pp, promedios).

## Límites de texto
- Título de acción: ≤ 2 líneas (~180 caracteres). Subtítulo de gráfico: 1 línea (~75 caracteres).
- Columna de conclusiones: 3 viñetas de ≤ 30 palabras. Barra de conclusión: ≤ 2 líneas.
- Tablas con conclusiones: ≤ 6 filas; tablas a ancho completo: ≤ 10 filas.
