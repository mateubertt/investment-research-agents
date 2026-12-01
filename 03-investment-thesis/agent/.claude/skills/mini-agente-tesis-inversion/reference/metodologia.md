# Metodología — value-quality

Referencia de criterio para el mini agente de tesis de inversión. Inspiración:
Warren Buffett (calidad del negocio y del management), Peter Lynch (clasificación
del negocio, PEG, "the story"), Joel Greenblatt (ROIC + earnings yield / Magic
Formula), Michael Burry (deep value, riesgo de balance, asimetría a la baja).

## 1. Marco de análisis del negocio

Evalúa y puntúa cada eje. La puntuación por eje alimenta la *Calidad del negocio*
(§2).

| Eje | Qué mirar |
|---|---|
| **Foso competitivo** | Fuente del moat (costes, intangibles/marca, efecto red, costes de cambio, escala eficiente). Evidencia: estabilidad de cuota, poder de precio, márgenes vs peers a lo largo del ciclo. ¿Se ensancha o se estrecha? |
| **Retornos sobre capital** | ROIC vs WACC a lo largo de 5-10 años. Consistencia > pico. ROIC incremental. Cuánto capital puede reinvertir a esos retornos (reinvestment runway). |
| **Previsibilidad** | Recurrencia de ingresos, ciclicidad, concentración de clientes/proveedores, exposición a materias primas y divisa, sensibilidad regulatoria. Clasificación Lynch: slow grower / stalwart / fast grower / cyclical / turnaround / asset play. |
| **Balance** | Deuda neta / EBITDA, cobertura de intereses, calendario de vencimientos, deuda a tipo variable, pensiones y off-balance, leases. Test Burry: ¿sobrevive a 2 años malos sin ampliar capital? |
| **Generación de caja** | Conversión FCF (FCF / beneficio neto), intensidad de capex (mantenimiento vs crecimiento), dinámica de working capital. |
| **Asignación de capital** | Historial: reinversión orgánica, M&A (¿crea valor? múltiplos pagados, write-offs), recompras (¿a qué valoración?), dividendos, reducción de deuda. ROIC de las adquisiciones. |
| **Management y gobierno** | Skin in the game (participación de insiders), retribución (¿ligada a ROIC/valor por acción o a volumen?), calidad y franqueza de la comunicación, rotación del equipo, estructura accionarial y de voto, partes vinculadas. |
| **Riesgo de disrupción** | Tecnología, cambio de hábitos, nuevos entrantes, transición energética, obsolescencia del canal. Horizonte 5-10 años. |
| **Contabilidad / red flags** | Beneficio vs caja divergentes, provisiones/one-offs recurrentes, capitalización agresiva, cambios de criterio, DSO/inventarios creciendo más que ventas, goodwill elevado vs equity. |

## 2. Rúbrica de rating

### Calidad del negocio

| Nota | Perfil |
|---|---|
| **A** | Moat ancho y estable o ensanchándose. ROIC consistentemente >15-20% y muy por encima del WACC. Ingresos muy previsibles. Balance sólido (ND/EBITDA <1,5x o caja neta). Conversión de FCF alta. Asignación de capital que crea valor de forma demostrada. Management alineado y franco. Sin red flags contables. |
| **B** | Moat estrecho o moderado. ROIC ~10-15%, por encima del WACC pero con alguna variabilidad. Previsibilidad media. ND/EBITDA <3x. Asignación de capital razonable. Sin red flags materiales. |
| **C** | Moat débil, erosionándose o muy cíclico. ROIC en torno al WACC. Apalancamiento elevado o previsibilidad baja. Dudas puntuales sobre asignación de capital o gobierno. |
| **D** | Destrucción de valor: ROIC < WACC de forma persistente. Balance tensionado. Red flags contables o de gobierno. Riesgo de disrupción alto y no mitigado. |

### Convicción

| Nivel | Cuándo |
|---|---|
| **Alta** | Tesis simple y sostenida por datos completos. Valor claramente atractivo en base y también en un bear razonable. Pocos data gaps y no materiales. |
| **Media** | Algún data gap relevante, o dispersión moderada entre escenarios, o la tesis depende de 1-2 variables con visibilidad limitada. |
| **Baja** | Data gaps materiales, dispersión amplia entre escenarios, o la tesis depende de desenlaces difíciles de estimar (regulatorios, litigios, turnaround no probado). |

La convicción **no puede ser Alta** si hay data gaps que afectan a la valoración
central.

## 3. Comparables

- El agente **propone** la lista de peers (5-10), justificando por qué cada uno
  es comparable (modelo de negocio, geografía, tamaño, fase). El gestor valida.
- Para cada peer: EV/EBIT, EV/EBITDA, P/E, EV/FCF (o EV/Sales y P/B si el sector
  lo exige), crecimiento, márgenes, ROIC, ND/EBITDA. **Fuente y fecha de cada
  múltiplo** en `sources[]`. Si el gestor no aporta múltiplos de peers y no hay
  acceso a datos de mercado, se registra como gap y los comparables quedan como
  cualitativos.
- Aplica múltiplos de referencia (mediana de peers ajustada por calidad y
  crecimiento relativos) a la métrica **normalizada** de la empresa.
- Muestra también el rango histórico de múltiplos de la propia empresa (de-rating
  / re-rating).

## 4. Múltiplos → valor intrínseco

- Normaliza la métrica base: márgenes mid-cycle, excluye one-offs identificados,
  ajusta por arrendamientos y por participadas si es material.
- Valor por EV/EBIT, P/E y EV/FCF. Puente EV → equity: resta deuda neta, minus
  minoritarios, minus pensiones netas de impuestos, suma participadas / activos
  no operativos.
- Por acción, con acciones **diluidas**.

## 5. DCF (solo con datos suficientes)

- Proyección explícita de FCF a 5 años a partir del modelo de líneas clave.
- **Supuestos, estimados y justificados** en tabla:
  - WACC: coste de equity por CAPM (rf actual, ERP 4,5-5,5%, beta de-/re-apalancada
    de peers), coste de deuda after-tax por el spread implícito. Indica fuentes.
  - g perpetuo: ≤ crecimiento nominal de largo plazo de la economía relevante
    (típico 2-2,5%). Nunca por encima.
  - Método terminal: Gordon **y** múltiplo de salida (EV/EBIT sobre EBIT terminal)
    como cruce de sanidad.
- **Sensibilidad**: matriz WACC × g y WACC × margen terminal.
- Si faltan datos para proyectar FCF con fundamento (p. ej. no hay desglose de
  capex, o histórico <4 años, o el negocio acaba de cambiar de perímetro): **no
  se hace DCF**, se anota en `gaps[]` y la valoración se apoya en múltiplos y
  comparables.

## 6. Sectores donde cambia la metodología

- **Bancos:** no EV, no EV/EBITDA, no FCF clásico. Valorar por P/TBV vs ROTE,
  P/E, exceso de capital sobre requisito, coste del riesgo normalizado, DDM.
- **Aseguradoras:** P/BV vs ROE, combined ratio, valor intrínseco embebido (vida).
- **Inmobiliario / REIT:** NAV / EPRA NTA, P/FFO, LTV, coste medio de la deuda.
- **Utilities reguladas:** RAB y retorno regulado permitido, base de activos,
  DDM.
- **Recursos / cíclicas puras:** precios de materia prima mid-cycle, curva de
  costes (posición en el cuartil), EV/capacidad, no extrapolar el pico.
Si detectas uno de estos, **avisa al gestor** antes de valorar y adapta la
sección de valoración.

## 7. Margen de seguridad — marco de referencia

Orientativo. No es una orden de compra; el PDF lo presenta como referencia y el
gestor decide.

| Perfil de la empresa | Margen de seguridad sugerido |
|---|---|
| Calidad A, negocio muy previsible (compounder) | 15-25% |
| Calidad B, previsibilidad media | 30-40% |
| Calidad C/D o alta incertidumbre (situación especial / deep value) | 45-60%+ |

Regla general estilo Graham/Greenblatt: **~30% como referencia base**, ajustado
por calidad y previsibilidad. Margen de seguridad = `(valor_central - precio) /
valor_central`.

## 8. Reglas de citas

- `sources[]`: lista numerada `S1, S2, ...`, cada una `{id, doc, page, note}`.
  `doc` = nombre del fichero o título del informe + ejercicio. `page` obligatoria
  para documentos; para un Excel, la hoja y celda/rango. Para inputs del gestor:
  `doc: "Gestor", page: "<fecha>"`.
- En `narrative`, marca la cita en línea como `[S3]` (o `[S3, S7]`).
- Toda fila de la serie financiera en `financials` lleva `src` con el/los id(s).
- Si un dato es cálculo propio del agente a partir de cifras citadas, márcalo
  `src: ["calc"]` y asegúrate de que los inputs del cálculo sí están citados.
- El PDF renderiza las citas como superíndices y una tabla *Sources* al final.

## 9. Data gaps

`gaps[]`: cada uno `{item, why_needed, impact}`. `impact` = "valuation" |
"quality_rating" | "context". Los gaps con impacto "valuation" o "quality_rating"
limitan la convicción a Media o Baja y se listan en un recuadro visible de la
primera página.
