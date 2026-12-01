---
name: tesis-comite
description: >-
  Arma el deck de una tesis de inversión en una acción listada (Global Listed Equities) para
  presentarla al comité de inversión: 20-30 láminas en español, estilo McKinsey, .pptx editable.
  Toma la narrativa de equity-research-skill (tesis .md y carpeta <ticker>_work) y la valorización
  del Excel del usuario, que es la fuente oficial; recalcula los escenarios Base/Alcista/Bajista con
  Excel y calcula la rentabilidad anual implícita frente al hurdle de 15%. USAR cuando el usuario pida
  "deck / presentación / láminas para el comité", "pasar la tesis de X a PPT", "presentar X al
  comité" o actualizar un deck de comité existente. NO usar para investigar una empresa desde cero
  (equity-research-skill), para valorizar (el Excel del usuario) ni para decks que no sean de
  inversión (mck-ppt-design).
---

# Tesis para el comité de inversión

Convierte una tesis escrita y el modelo en Excel del usuario en un deck de comité. El estilo
visual es el de `mck-ppt-design` (azul marino, títulos de acción, fuentes en cada lámina), con
láminas propias para tesis de inversión: navegador de pilares, gráfico o tabla con columna
"so-what", scorecard con harvey balls, escenarios contra el precio y mapa de sensibilidad.

## Principios (no negociables)

1. **El Excel manda.** Toda cifra de valorización (precio, valor por acción, rentabilidad,
   múltiplos, escenarios, proyecciones) entra al deck solo mediante marcadores `{{...}}` que leen
   `valuation.json`. Si la tesis escrita trae otra valorización (p. ej. `uber_model.py`,
   `model_output.json`), **no se usa**: se informa la diferencia al usuario.
2. **Para el usuario el WACC ES su TIR.** El WACC del Excel es la **TIR exigida** (nunca
   "corregirlo" a un costo de capital de manual). Con ella sale el valor por acción. La **TIR
   comprando hoy** es el WACC con el que el DCF del Excel vale exactamente el precio actual. El
   deck usa siempre ese lenguaje (TIR exigida / TIR comprando hoy), no "WACC" y "TIR" como cosas
   distintas. El valor terminal sale de un múltiplo de salida sobre el FCF del último año.
3. **Comparaciones:** TIR comprando hoy frente a la TIR exigida del modelo y frente al hurdle del
   portafolio (15% anual en USD).
4. **Español, títulos de acción** (una frase completa que afirma la conclusión), pie
   "Confidencial · n/N", **sin nombre de fondo ni de persona**. Ver `references/estilo.md`.
5. **Nunca se toca el archivo del usuario.** El extractor copia el Excel y recalcula en una
   instancia propia y oculta de Excel, en solo lectura.
6. **No se entrega sin mirar.** Control automático + render de todas las láminas + revisión visual.

## Flujo

**Instalación y salidas.** La skill vive en `~/.claude/skills/tesis-comite` y usa el motor de
`~/.claude/skills/mck-ppt-design` (no modificarlo). `<SALIDA>` es siempre
`<carpeta de salida>`, sin importar la carpeta desde la
que se trabaje. Correr Python con `PYTHONUTF8=1` (Windows, consola cp1252).

### 1. Reunir insumos
- **Tesis** (narrativa): `<carpeta equity-research>\output\`
  → `<Empresa>_<TICKER>_Tesis_Inversion_<fecha>.md` y carpeta `<ticker>_work/` (`peers_fin.json`,
  `peers_kpi.json`, `raw/`, `calls_research.md`, `qualitative_research.md`).
- **Modelo** (valorización): normalmente `<carpeta de modelos>\<TICKER>\*.xlsx`.
  Si no está o hay varios, preguntar cuál es.
- **Preguntar al usuario solo lo que falte**, en una sola pregunta:
  - precio y fecha (por defecto, el guardado en el Excel; avisar si el comité es otro día);
  - probabilidades Base/Alcista/Bajista (el Excel no las trae; proponer las de la tesis escrita);
  - fecha del comité.
- Revisar la fecha de la tesis: si hubo resultados o hechos relevantes después, decirlo y
  dejarlo explícito en el deck (no investigar por cuenta propia salvo que el usuario lo pida).

### 2. Extraer la valorización del Excel
```bash
python ~/.claude/skills/tesis-comite/scripts/extract_excel.py --excel "<modelo.xlsx>" \
       --out "<SALIDA>/<TICKER>" --hurdle 0.15 --probs <base>,<alcista>,<bajista> [--price <precio>]
```
Genera `<SALIDA>/<TICKER>/valuation.json` y copias por escenario en `<SALIDA>/<TICKER>/_excel/`.
- Leer **todas** las advertencias y contárselas al usuario en lenguaje simple (selectores de
  escenario descoordinados, celdas `#REF!`, unidades mal rotuladas, títulos de otra empresa).
- Si aparece "mi réplica del DCF difiere" (>1%), el mapeo de celdas está mal: corregir con
  `--map` (ver `references/mapa-excel.md`) antes de seguir.
- **Solo cambió el precio** (deck ya armado): no volver a abrir el Excel, que el usuario pudo
  dejar en otro estado. Usar `python scripts/repreciar.py <SALIDA>/<TICKER>/valuation.json --price <p>`,
  volver a correr `datos_empresa.py` si usa el precio, y revisar los textos escritos a mano que
  dependen del precio ("bajo/sobre la exigida", "supera el precio desde Nx"). Guardar como versión nueva.
- Si Excel no pudo recalcular, el JSON solo tiene el escenario guardado: decirlo y no inventar
  los otros.

### 3. Preparar los datos de los gráficos
El usuario quiere decks **visuales**: cada lámina de contenido con un gráfico comparativo o
ilustrativo tomado de la tesis (ver `references/blueprint.md`).
```bash
python ~/.claude/skills/tesis-comite/scripts/datos_pares.py --work "<...>/output/<ticker>_work" \
       --empresa <Nombre> --directo <Comparable> --out <SALIDA>/<TICKER>/graficos_pares.json \
       [--overrides <SALIDA>/<TICKER>/overrides_pares.json]
```
Y escribir `<SALIDA>/<TICKER>/datos_empresa.py` (series propias de la empresa desde
`raw/<TICKER>_kpi.json`, replicando el `make_charts.py` de la tesis; modelo en
`references/ejemplo_uber_datos_empresa.py`). Verificar que las cifras coincidan con las de la tesis.

### 4. Escribir el guion
Crear `<SALIDA>/<TICKER>/deck.json` siguiendo `references/blueprint.md` (estructura estándar de
~27 láminas y parámetros de cada tipo). Partir de `references/ejemplo_uber_deck.json`.
- Siempre: **tesis en una página** (lámina 2), **cockpit Base/Bull/Bear** con TIR y supuestos
  (WACC, múltiplo, crecimiento, gastos, margen) y **sensibilidad de los tres escenarios**.
- **No** incluir plan de entrada por tramos ni condiciones de compra.
- La primera lámina de la sección 01 lleva un **párrafo breve con la historia** de la empresa (`intro`).
- Todo gráfico que muestre crecimiento lleva su **CAGR**: flecha `cagr` sobre las barras o
  `insignias` (CAGR de ingresos, viajes, segmentos, EPS; pp para márgenes). Calcularlos en el script
  de datos, nunca a mano. El anexo lleva una columna de CAGR.
- Hechos del negocio (reservas, márgenes, cuotas) salen de la tesis escrita, con su fuente.
- Cifras de valorización: **solo marcadores** (`{{base.rentabilidad_implicita|pct1}}`, etc.).
- Scorecard: criterios y escala de `references/scorecard.md`; el puntaje es una propuesta que el
  usuario valida.
- La primera vez que se hace una empresa, mostrar al usuario la lista de títulos de acción antes de
  construir.

### 5. Construir y revisar
```bash
python ~/.claude/skills/tesis-comite/scripts/build_deck.py <SALIDA>/<TICKER>/deck.json
PYTHONPATH=~/.claude/skills/mck-ppt-design python ~/.claude/skills/mck-ppt-design/references/scripts/gate_check.py \
       <SALIDA>/<TICKER>/<archivo>.pptx <SALIDA>/<TICKER>
python ~/.claude/skills/tesis-comite/scripts/render_preview.py <SALIDA>/<TICKER>/<archivo>.pptx <carpeta_scratchpad>
```
- `build_deck.py` lista las "cifras escritas a mano" que parecen de valorización: reemplazarlas
  por marcadores o confirmar que son hechos de la tesis.
- `gate_check` debe dar `passed: true`. Sus avisos `shape_overlap` en etiquetas de pilar, celdas de
  sensibilidad, cockpit y destacados son esperados.
- Si el `.pptx` está abierto en PowerPoint no se puede sobrescribir: cambiar `salida` en `deck.json`.
- Mirar **cada** PNG: etiquetas que chocan, texto cortado, espacios vacíos, gráficos ilegibles.
  Corregir y volver a construir.
- En Windows, correr Python con `PYTHONUTF8=1` (los emojis del motor rompen la consola cp1252).

### 6. Entregar
- Ruta del `.pptx`.
- Cifras clave del Excel: rentabilidad implícita por escenario, valor por acción, ponderado.
- Diferencias entre la tesis escrita y el Excel (precio, acciones, escenarios, supuestos).
- Problemas del Excel encontrados y pendientes que el usuario debe confirmar.

## Archivos
- `scripts/extract_excel.py` — Excel → `valuation.json` (recalcula escenarios, réplica del DCF,
  rentabilidad implícita, múltiplo necesario al hurdle, crecimiento de FCF que descuenta el precio,
  sensibilidad).
- `scripts/datos_pares.py` — series comparativas de pares desde `peers_fin.json` y `peers_kpi.json`.
- `scripts/build_deck.py` — `deck.json` + `valuation.json` + `graficos_*.json` → `.pptx`.
- `scripts/render_preview.py` — `.pptx` → PNG por lámina (PowerPoint).
- `tesis_ppt/engine.py` — `TesisEngine` (subclase de `MckEngine`) con los layouts propios.
- `references/blueprint.md`, `references/scorecard.md`, `references/estilo.md`,
  `references/mapa-excel.md`, `references/ejemplo_uber_deck.json`,
  `references/ejemplo_uber_datos_empresa.py`, `references/ejemplo_uber_overrides_pares.json`.

Dependencias: `python-pptx`, `lxml`, `openpyxl`, `pywin32`, Excel y PowerPoint instalados.
