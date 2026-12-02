# Tesis narrativa value-quality (modo por defecto)

Formato de referencia: `output/Sprouts_SFM_Tesis_Inversion_2026-10-31.pdf` (SFM, 13-oct-2026). Es el formato que el usuario calificó como "la mejor tesis". Reproducirlo, no el informe institucional de nueve capítulos, salvo que el usuario pida explícitamente "informe institucional", "nueve capítulos", "checker" o "modo financiero".

## 1. Qué es y qué no es

Es una tesis escrita en primera persona, en el idioma del usuario (español por defecto), de 20 a 30 páginas, que responde a una sola pregunta: si compro hoy a este precio, cuánto puedo ganar al año y qué tiene que pasar. Sigue el estilo de las tesis de LWS Financial Research (Cake Box, Blue Bird): narrativa, concreta, con números en tablas y con una opinión al final, incluida la indecisión si es honesta.

No lleva: recuadro de conclusión con etiquetas calibradas, tearsheet, tabla de brechas de expectativas, PVGO, EPV, EVA, M-Score, registro de predicciones, ni las nueve secciones del modo institucional. No se corre `check_research_output.py`. Sí se guardan en el directorio de trabajo el modelo, los gráficos y las salidas de script.

## 2. Esqueleto (18 secciones; adaptar los títulos al caso, mantener el orden)

1. **Qué me hizo parar.** Tres cosas concretas (la caída, el margen, el motor de crecimiento). Cerrar con "Mi tesis en una línea" y un gráfico de múltiplo frente a beneficio.
2. **Historia.** De dónde viene la empresa, las "dos empresas en una" si hubo un cambio de régimen (quién llegó, qué cambió, qué cerró). Gráfico de ingresos y unidades.
3. **Cómo gana dinero realmente.** Fuentes de ingresos, take rate implícito si lo hay, mezcla de producto, por qué el margen bruto es el que es y qué va debajo. Gráfico de mezcla y gráfico de margen frente a pares.
4. **La economía de una unidad.** Tienda, franquiciado, bus, planta: inversión, ventas año 1, rampa, margen, retorno cash-on-cash, payback calculado por uno mismo (no fiarse del titular de la empresa; en SFM el payback real es de 6-7 años aunque el retorno anual sea 33%). Tabla y gráfico de dos paneles.
5. **Por qué el cliente elige.** Tabla comparativa frente a alternativas (precio, surtido, tamaño, experiencia). Datos de tráfico de terceros si existen.
6. **El runway.** Objetivo declarado, pipeline firmado, concentración geográfica, "servilleta" de ventas, y la matización (los mercados nuevos rinden menos). Gráfico de aperturas y gráfico de construcción por cohortes.
7. **Las ventajas que cuestan años construir, y las que no tiene.** Lista honesta de ambas. Cruzar con ROIC. Gráfico de ROIC.
8. **Competidores: el panorama real.** Tabla con nombre, tiendas, dueño, qué hace bien, qué le falta. Tamaño de mercado. **Obligatorio: el bloque de pares de la industria de la sección 4 (mínimo 8 gráficos comparativos), seguido de "Lo que dice la comparación" en tres lecturas.** Es la parte que el usuario más valora de la sección: comparar cada métrica con los competidores, hoy y en el tiempo, incluidos los KPI propios del sector.
9. **Los números, sin maquillaje.** Tabla P&L de 8-10 años (ventas, crecimiento, KPI operativo, unidades, margen bruto, SG&A, margen EBIT, beneficio, EPS, flujo operativo, capex, FCF, recompras, acciones). Tres lecturas. Gráficos de márgenes y de caja/recompras.
10. **Qué pasó (el problema actual): causas separadas.** Descomponer en temporal / cíclica / elegida (o estructural). Decir explícitamente qué NO pasó (p. ej. el margen bruto no se rompió). Gráfico de KPI trimestral con la serie apilada a dos años si aplica.
11. **Las primeras señales.** Datos ya publicados que confirman o niegan, y la señal que falta.
12. **El equipo.** Quién, de dónde viene, cuánto posee (skin in the game: dueño frente a ejecutivo), compensación con sus métricas y payout, sucesión, y la asignación de capital con precio de recompra frente a valor. Decir lo que gusta y lo que no.
13. **Donde el consenso se puede estar equivocando.** Dos o tres sesgos, incluido el de los alcistas.
14. **La parte donde el miedo tiene razón.** Riesgos en orden de lo que más preocupa, con el mecanismo.
15. **Qué voy a vigilar trimestre a trimestre.** Tabla: indicador, qué confirma, qué invalida.
16. **Valoración: unidad por unidad.** Modelo por cohortes calibrado a la guía; márgenes, capex, impuestos, recompras explícitos; tabla del caso base por año; **tabla de tres escenarios con el formato fijo de abajo ("Tabla de escenarios"), seguida de "Lo que me dice el cuadro"**; gráfico de escenarios tipo "dumbbell" frente al precio; heatmap WACC × múltiplo; "qué tiene que pasar" en cuatro líneas.
17. **Cierre.** Inclinación (comprar / esperar / no), en tramos si procede, con el dato concreto que decide el siguiente tramo; comparación con las últimas tesis del usuario; una pregunta al lector; "Un saludo,". 
18. **Las últimas ocho conference calls: qué prometió la dirección y qué cumplió.** Obligatoria desde BFIT (19-oct-2026); va después del cierre y antes de la nota de fuentes. Sirve para entender la visión del CEO y de la dirección y para medir si cumplen lo que dicen. Contenido fijo:
    - **Tabla de las ocho llamadas** (trading updates incluidos; añadir la anterior como "#0" si allí se fijaron las promesas), con columnas: fecha, lo que dijo la dirección (3-5 hechos con cifras y 1-2 citas cortas), guía/promesa, tono (una frase: expansivo, defensivo, sobrio, evasivo...).
    - **Tabla de promesas frente a entregas**: promesa (y cuándo se hizo), qué pasó, nota (cumplida / superada / parcial / con retraso / fallo / fallo repetido). Cerrar con el balance (n de m) y con qué tipo de promesas fallan (p. ej. caja y plataformas) y cuáles se cumplen (lo operativo).
    - **Cómo cambió el discurso del CEO**: 2-3 etapas con nombre ("el constructor", "el que explica costes", "el gestor de retorno"), qué métricas aparecen y, sobre todo, **qué métricas dejan de publicarse** (señal de alerta). Lo que no cambió nunca.
    - **El CFO**: cambios de persona y de vocabulario.
    - **Qué me dice esto sobre la tesis**: 3-4 viñetas que conecten con el modelo (qué guía es fiable para calibrar, qué promesa no usar como ancla), y una fila nueva en la tabla de vigilancia (sección 15) sobre transparencia o sobre la promesa pendiente.
    - Fuentes: transcripciones o resúmenes (Investing.com transcripts, GuruFocus highlights, Yahoo Finance, Seeking Alpha, Motley Fool, roic.ai, quartr), deck de CMD/investor day, comunicados. Decir que las citas vienen de resúmenes si no se leyó la transcripción completa.

Nota de fuentes y método al final del documento, después de la sección 18.

## 3. Reglas de estilo

- Primera persona, frases cortas, una idea por frase. Números en tablas, no en párrafos largos.
- Cada cifra con fuente y fecha en la nota del gráfico o en la tabla. Lo que no se encuentra se dice: "no publicado", "aproximado", "cálculo propio".
- Hechos y juicio separados por el contexto ("Mi lectura:", "Mi juicio:"), sin marcadores técnicos del modo institucional.
- Separar siempre lo temporal de lo estructural. Separar siempre "valor del negocio" de "calidad de la asignación de capital".
- Comparar con las tesis anteriores del usuario cuando ayude (Crocs, Tecnoglass, Sprouts, Cake Box, Blue Bird): asimetría, skin in the game, posición en el rango.
- Admitir indecisión si los datos no alcanzan; decir qué dato la resolvería y cuándo sale.

## 4. Gráficos (estilo ONON/Crocs/TGLS/SFM, `scripts/charts_lib.py`)

Mínimo 12, en este orden aproximado. Todos con título que diga la conclusión, nota con fuente y fecha, paleta de la librería, 200 dpi.

| # | Gráfico | Función de la librería |
|---|---|---|
| 1 | Ingresos y unidades (10-13 años, último = guía) | `bars_with_line` |
| 2 | KPI operativo anual y trimestral (comps, órdenes, backlog) con serie apilada a 2 años | `bars_two_panel` |
| 3 | Margen bruto y EBIT, 8-10 años, con la fecha del cambio de régimen | `lines_simple` |
| 4 | Economía de la unidad (ventas y margen por año; caja acumulada frente a inversión) | `unit_economics` |
| 5 | Aperturas/cierres y pipeline | `bars_with_line` |
| 6 | Mezcla de producto/canal | `bars_two_panel` |
| 7 | **Pares: margen operativo y EV/EBITDA** (barras horizontales) | `peer_bars` |
| 8 | Múltiplo implícito (capitalización/beneficio) y EPS por año | `bars_with_line` |
| 9 | Flujo operativo, capex, recompras y acciones en circulación | `cash_buybacks` |
| 10 | Heatmap DCF WACC × múltiplo de salida | `heatmap` |
| 11 | Escenarios frente al precio (dumbbell con valor hoy, precio objetivo y TIR) | `scenario_dumbbell` |
| 12 | ROIC (propio o de la empresa) frente a WACC | `bars_with_line` |
| 13 | Construcción de ventas por cohorte (caso base) | `stacked_area` |
| 14 | **Panel de pares: CAGR de ventas 3 años, margen operativo, ROIC, P/E forward (FCF yield)** | `peer_dashboard` |
| 15 | **Ingresos indexados frente a pares (base = 100)** | `indexed_lines` |

Pares: 5-7, con al menos un comparable directo y los referentes de escala del sector. Datos de `stockanalysis.com/stocks/<ticker>/statistics/` y `/financials/`. Asignar años fiscales al calendario más cercano y decirlo en la nota.

### Bloque de pares de la industria (obligatorio, mínimo 8 gráficos, va en la sección 8)

Los gráficos 7, 14 y 15 de la tabla anterior son solo el punto de partida. El usuario pidió (30-oct-2026, tras PYPL) "varios gráficos comparativos en métricas con los competidores de la industria": la empresa frente a sus pares en cada métrica, no solo la foto de hoy, sino la evolución y los KPI propios del sector.

| # | Pregunta que responde | Gráfico | Función |
|---|---|---|---|
| P1 | ¿Dónde gana y dónde pierde hoy? | Scorecard de la industria: crecimiento 3 años, margen bruto, margen operativo, margen FCF, ROIC, deuda neta/EBITDA, P/E forward, EV/EBITDA, FCF yield, rentabilidad al accionista. Color por posición en cada columna | `peer_scorecard` |
| P2 | ¿Crece más o menos que la industria? | Ingresos indexados (base = 100), 5-7 años | `indexed_lines` |
| P3 | ¿Se está acelerando o frenando frente a los pares? | Crecimiento interanual de los últimos 8 trimestres | `peer_lines` |
| P4 | ¿Su rentabilidad mejora o empeora frente a los pares? | Panel 2x2 o 2x3 en el tiempo: margen bruto, margen operativo, margen FCF, ROIC (7-10 años) | `peer_small_multiples` |
| P5 | ¿Cómo está en la métrica que define el sector? | 1-2 gráficos del KPI operativo propio de la industria: take rate y volumen en pagos; comps y ventas por m² en retail; ARPU y churn en suscripciones; AISC en minería; ocupación y RevPAR en hoteles; backlog y book-to-bill en industriales | `peer_grouped_bars` / `peer_lines` |
| P6 | ¿Devuelve caja o diluye? | Acciones en circulación indexadas, o rentabilidad al accionista (dividendo + recompras) frente a pares | `peer_lines` / `peer_bars` |
| P7 | ¿El mercado la re-valoró o la castigó? | P/E o EV/EBITDA histórico frente a pares | `peer_lines` |
| P8 | ¿El múltiplo es justo para lo que entrega? | Dispersión del múltiplo frente al crecimiento o al ROIC, con la recta de los pares | `peer_scatter` |
| P9 | (Opcional) Resumen de hoy en barras | Panel 2x2 y barras de margen operativo / EV/EBITDA | `peer_dashboard` / `peer_bars` |

Reglas del bloque:
- Mismos pares y mismos colores en todos los gráficos: la empresa en azul con trazo grueso, el comparable directo (`direct=`) en naranja.
- Definiciones homogéneas: el mismo ROIC para todos, años fiscales asignados al calendario y dicho en la nota, monedas distintas comparadas solo en porcentajes o índices. Si una métrica no es comparable (p. ej. ingresos de Block con bitcoin a valor bruto), usar la equivalente (beneficio bruto) y decirlo.
- Dato no encontrado = `None` en la serie y "n.d." en el scorecard; nunca se interpola.
- Guardar los datos en `output/<work>/peers_fin.json` (estados y múltiplos) y `peers_kpi.json` (KPI del sector), con fuente y fecha, para poder actualizar la tesis.
- El título de cada gráfico dice la conclusión de la comparación (p. ej. "PayPal crece como Fiserv y cotiza como Fiserv, pero gana como un buen negocio").
- Después del bloque, "Lo que dice la comparación": tres lecturas que conecten con la tesis (dónde está la ventaja, dónde está el problema, qué precio pone el mercado a cada cosa).

## 5. Modelo (`<ticker>_model.py`, plantilla en `output/sfm_work/sfm_model.py`)

- Unidad por unidad: base madura con comps + cohortes ya abiertas en rampa + cohortes nuevas (aperturas, ventas año 1, rampa, decaimiento por cohorte, apertura a mitad de año).
- Calibrar el primer año a la guía (ventas, EBIT, capex) y decirlo.
- Márgenes, D&A, capex (por unidad + % de ventas), impuestos, capital de trabajo, recompras con todo el FCF a un precio que converge con la TIR.
- Tres escenarios con supuestos distintos (no base ±20%): aperturas, comps, ventas año 1, margen terminal, múltiplo de salida. Probabilidades solo para el valor ponderado.
- **Tabla de escenarios (formato fijo, obligatorio desde 2-nov-2026; referencia: SFM sec. 16 y UBER sec. 16).** Columnas `| | Bear | Base | Bull |`. Filas, en este orden:
    1. 3-5 filas de **motores operativos propios del negocio**, escritas como trayectoria y no como un solo número ("42 → 55", "+16%, +14%, +12%, luego +11%", "USD 13M con −2% anual"): aperturas, comparables, ventas año 1 por unidad, reservas por segmento, usuarios, conversión, precio por usuario, etc. Si un supuesto del bear necesita explicación, va entre paréntesis en la celda ("6.0% (inversión en precio permanente)").
    2. Margen terminal (EBIT u operativo, el que use el modelo).
    3. EPS del año terminal.
    4. P/E de salida.
    5. Precio del año terminal.
    6. **TIR a N años** (fila en negrita).
    7. Valor hoy (DCF X%, salida P/E) y Valor hoy (DCF banca X%, salida a / b / c EBITDA): las dos filas si hay modelo de P/E y DCF de banca; si solo hay uno, una fila diciendo cuál.
    8. Probabilidad.
  Sin filas narrativas ("qué pasa") ni de recompras dentro de la tabla: la historia de cada escenario y las recompras van debajo. Debajo, en este orden: una línea con el valor ponderado (con cada DCF) y la TIR ponderada, y por qué esas probabilidades; luego **"Lo que me dice el cuadro:"** con 3-4 viñetas con negrita inicial: (a) qué escenario está pagando el precio de hoy; (b) qué requiere el caso base, comparado con la historia y con el múltiplo actual; (c) qué es el bull y si hace falta para que la inversión funcione; (d) la asimetría: cuánto se gana en el base frente a cuánto se pierde en el bear, y de dónde viene la pérdida (múltiplo o negocio).
- Salidas: tabla anual, EPS terminal × P/E de salida = precio a 5 años y TIR; DCF hoy con múltiplo de salida EV/EBITDA; sensibilidad WACC × múltiplo; TIR según P/E de salida.
- Arrendamientos: fuera de la deuda neta si el FCF ya paga rentas; decirlo.

## 6. Datos que hay que buscar antes de escribir

10-K (negocio, unidades por región, mezcla, proveedores y concentración, empleados, competidores nombrados, riesgos), últimos 3 8-K de resultados y **las últimas 8 transcripciones de llamadas** (KPI, guía, promesas con fecha, cambios de tono, métricas que desaparecen; buscar "<empresa> earnings call transcript <trimestre>" en Investing.com, GuruFocus, Yahoo Finance, Seeking Alpha; las de pago suelen devolver solo la apertura, usar los resúmenes "highlights"), deck de inversionistas (economía de la unidad, algoritmo de largo plazo, pipeline), proxy (propiedad, compensación, métricas del bono, payout, ratio CEO/mediana), 8-K de cambios de dirección, stockanalysis (precio, múltiplos, estados, historial de ingresos, capitalización por año, consenso y cambios de rating), tráfico de terceros (Placer.ai), tamaño de mercado (asociaciones), noticias de competidores (expansión, precios), historia de la acción (máximo, caída). Si un PDF no se deja leer por WebFetch, guardarlo y extraer el texto con `pypdf` en el scratchpad.

## 7. Entrega

- `output/<work>/<TICKER>_tesis.md` → HTML con `scripts/md_to_pdf.py` → PDF con Chrome headless (`--headless=new --no-pdf-header-footer --print-to-pdf`).
- Copiar a `output/<Empresa>_<TICKER>_Tesis_Inversion_<fecha>.pdf` y `.md`.
- Guardar en memoria el veredicto, la TIR por escenario y el dato que decide el siguiente paso.
- En la respuesta al usuario: entregable, veredicto en dos líneas, la variable única, lo que no gusta.
