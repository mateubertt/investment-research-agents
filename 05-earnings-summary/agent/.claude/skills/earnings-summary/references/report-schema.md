# Esquema de `data/{TICKER}/report.json`

El generador (`scripts/build_report.py`) consume este JSON y la plantilla `templates/report.html`.
Ejemplo completo y real (3T 2026 de IBM, con partes marcadas como ilustrativas): [example-report.json](example-report.json).

Convenciones:
- Los campos de texto admiten **Markdown** (negrita, listas, tablas, citas en bloque) salvo donde se indica *inline* (solo negrita/cursiva/citas, sin bloques). Los campos inline son: celdas de tablas, `cover.headline/subheadline`, `kpis[].note`, `qa[].question/answer/read`, `risks[].signal`, `watch_next[].why/metric`, `calls[].headline`, `analyst_view.stance`.
- Citas: `[S1]`, `[S1][S2]`, `[S1, S3]`, `[S2 p.14]`. Se convierten en superíndices enlazados a `sources`. Toda `Sn` citada debe existir en `sources`.
- Listas de strings se renderizan como `<ul>`; también puedes pasar un único string Markdown.
- Números dentro del texto en formato español: `17.103 mn`, `56,8%`, `+70 pb`, `2,95 USD`.
- Vacío = `""`, `[]` o `null`. El validador exige los campos marcados **(obligatorio)**.

## meta (obligatorio)

| Campo | Tipo | Notas |
|---|---|---|
| company, ticker, exchange | str | |
| currency | str | "USD", "EUR"... |
| unit_label | str | Etiqueta de unidad de los gráficos automáticos: "USD mn" (por defecto) |
| unit_divisor | num | 1000000 (mn) o 1000000000 (bn) para escalar financials.json |
| period_label | str | Como se nombra el periodo en el PDF: "3T 2026", "Q1 FY2027", "FY2025", "1S 2026" |
| period_end, results_date, call_date, report_date | str | ISO `YYYY-MM-DD` |
| sector, industry, watchlist_type | str | watchlist_type: cartera / watchlist / competidor |
| doc_status | obj | **obligatorio** `results_latest`, `transcript_latest` ∈ found/partial/missing; `results_prev`, `transcript_prev` igual; `calls_history_found` (int), `calls_history_target` (8); `financials` (str libre, ej. "12 trimestres (SEC XBRL)"); `notes` (str: qué falta y por qué, qué vía alternativa se usó) |
| disable_auto_charts | [str] | ids de gráficos automáticos a omitir (ver abajo) |

## cover (obligatorio)

- `headline` (inline): la idea del trimestre en una frase (máx. 30 palabras).
- `subheadline` (inline): 2ª línea con 3-4 cifras clave.
- `stance`: `{ "label": "Refuerza la tesis" | "Neutral" | "Debilita la tesis" | otro, "tone": "good"|"neutral"|"bad" }`.
- `kpis`: 6 objetos `{label, value, delta, delta_tone: good|bad|neutral, note}`; `note` inline con cita.
- `bullets`: 5-6 strings Markdown (resumen ejecutivo), cada uno con negrita inicial y cita.

## results (Parte I) (obligatorio)

| Campo | Tipo | Contenido |
|---|---|---|
| summary | md | 2-4 párrafos. Cifras reportadas vs. consenso si se conoce, GAAP vs. ajustado, guía |
| kpi_table | tabla | Cuenta de resultados resumida: periodo, comparable, variación, acumulado |
| segments | md | Segmentos y geografías relevantes, con márgenes por segmento |
| segments_table | tabla | opcional |
| timeline | [obj] | `{date, title, detail (md), type}`; type ∈ producto/corporativo/financiero/regulatorio/directivos/macro |
| timeline_intro | md | opcional |
| events | md | Hechos relevantes: guía, M&A, cambios contables, litigios, directivos |
| capital_allocation | md | Dividendos, buybacks, M&A, capex, deuda, rating. Juicio sobre prioridades |
| capital_table | tabla | opcional |
| sector_context | md | Ciclo, demanda, precios, regulación, peers del mismo trimestre |
| peers_table | tabla | opcional |
| risks_intro | md | opcional |
| risks | [obj] | 5-8 `{risk, detail, category, probability: Alta/Media/Baja, impact: Alto/Medio/Bajo, trend: ↑/→/↓, signal}` |
| watch_next | [obj] o md | 5-7 `{item, why, metric}` con umbral cuantificado cuando sea posible |
| notes | md | Metodología: definiciones non-GAAP, diferencias XBRL vs. nota de prensa, lagunas |

## transcript (Parte II) (obligatorio)

| Campo | Tipo | Contenido |
|---|---|---|
| key_messages | md | 4-6 mensajes que management quiere que se retengan, con cita |
| quotes | [obj] | 2-5 `{who, role, text}` citas textuales (en el idioma original) |
| subtext | md | Qué cambia frente a la call anterior: palabras que entran/salen, lo que no se cuantifica, lo que se evita |
| tone_table | tabla | opcional pero recomendada: tema / call anterior / esta call / lectura |
| qa_intro | md | opcional |
| qa | [obj] | 6-12 `{analyst, firm, question, answer, read}` (inline). `read` = tu lectura de la respuesta |
| risk_vectors | md | Riesgos que se deducen de la presentación aunque no se nombren |
| market_context | md | Reacción de la acción, posicionamiento, consenso, peers que ya han publicado |
| watch_validate | md | Qué hay que validar en los próximos trimestres y qué quedó sin responder |

Si `doc_status.transcript_latest == "missing"` el PDF muestra un aviso rojo al inicio de la Parte II; rellena las secciones con lo que sí haya (nota de prensa, presentación, prensa) dejando claro el origen.

## calls_history (Parte III) (obligatorio)

| Campo | Tipo | Contenido |
|---|---|---|
| intro | md | Visión de los 2 años: trayectoria de la guía, credibilidad, temas que entran/salen, preocupaciones persistentes del sell-side |
| guidance_table | tabla | Una fila por call: guía de ingresos / margen / FCF / EPS, cambio vs. anterior, real después |
| themes_table | tabla | Temas × calls con ● ○ – (usa `"center": true`) |
| scorecard | md | Promesas cuantificadas: cumplidas / retrasadas / abandonadas |
| coherence_table | tabla | Hilo / Veredicto / Evidencia clave (≤ 22 palabras) |
| recurring_questions | [obj] | 5-8 `{topic, calls: [...], management_pattern}`; se renderiza como tabla en la sección 16 |
| themes | [obj] | **Formato preferido (6-8 temas)**: `{id, title, extracts: [{call, date, speaker, role, section, text (80-200 palabras literales en inglés), context (una línea en español)}] (4-8, de la más antigua a la más reciente), comparisons: [{topic, before_call, before_quote, after_call, after_quote, verdict: coherente/cambia/contradice}] (2-5)}` |
| latest_call_extracts | [obj] | 6-8 `{speaker, role, section, text}` literales de la última call; `merge_work.py` los coloca en `transcript.quotes` (sección 10) |
| threads | [obj] | Formato anterior (hilos narrativos con veredicto); solo compatibilidad |
| calls | [obj] | Formato antiguo (fichas por call), solo si no hay transcripts suficientes para hilos: `{period, date, tone, stock_reaction, headline, summary, guidance, promises, delivered, analyst_focus, narrative}` |

## analyst_view (Parte IV) (obligatorio)

`stance` (inline, 2-3 frases), `thesis_impact` (md, referencia a la tesis de la watchlist y al resumen anterior si existe), `positives` [str], `negatives` [str], `what_would_change` (md), `open_questions` [str].

## charts

Lista de specs. Cada uno:

```json
{"id": "seg_rev", "section": "results.segments", "type": "hbar", "width": "half",
 "title": "Crecimiento por segmento, 3T 2026 (% a/a, cc)", "subtitle": "",
 "categories": ["Software", "Consulting"], "series": [{"name": "cc", "values": [9, 2]}],
 "format": "pct", "decimals": 0, "signed": true, "color_by_sign": true,
 "value_labels": "all", "highlight_last": false, "height": 2.5, "reference": null,
 "totals": [0, 6], "source": "Fuente: ... [S1].", "note": ""}
```

- `section` ∈ cover, results.summary, results.segments, results.events, results.capital_allocation, results.sector_context, results.risks, transcript.key_messages, transcript.subtext, transcript.market_context, calls_history, analyst_view.
- `type` ∈ bar (agrupado si hay varias series), stacked, line, hbar (una serie), waterfall (una serie; `totals` = índices que son totales).
- `width` full/half (los half se maquetan de dos en dos). `height` en pulgadas (2.5 por defecto).
- `format` ∈ num / pct / eps / money. `decimals`. `signed` añade "+". `color_by_sign` verde/rojo por signo (solo una serie).
- `value_labels` ∈ all / last / none. `reference` dibuja una línea horizontal (ej. guía). `series[].values` admite `null`.
- Reglas (skill dataviz): **un solo eje** (nunca dos escalas: haz dos gráficos), paleta fija en orden (azul, naranja, verde-agua, amarillo), máximo 4 series, etiquetas selectivas, el texto nunca lleva el color de la serie.

Gráficos automáticos (desde `financials.json`, 12 trimestres): `auto_revenue`, `auto_revenue_yoy`, `auto_margins`, `auto_eps` (en results.summary); `auto_cash`, `auto_returns`, `auto_balance`, `auto_sbc` (en results.capital_allocation). Desactiva con `meta.disable_auto_charts`.

## sources (obligatorio)

`[{id: "S1", title, type, date, url, note}]`. Orden: documentos primarios (nota de prensa, 10-Q/10-K, presentación), transcripts, datos (XBRL, precios), peers, prensa.

## Tablas (`kpi_table`, `segments_table`, `capital_table`, `peers_table`, `tone_table`, `guidance_table`, `themes_table`)

```json
{"title": "...", "columns": ["Métrica", "3T26", "3T25", "Var."], "rows": [["Ingresos", "17.103", "16.331", "+4,7%"]],
 "note": "Fuente: [S1].", "text_cols": [4], "center": false}
```
Las columnas 2+ se alinean a la derecha salvo las listadas en `text_cols` (índices 1-based). Celdas inline (negrita con `**`).

## financials.json (lo produce `fetch_sec.py`; si lo escribes tú desde roic.ai, respeta esto)

```json
{"ticker": "X", "fiscal_year_end_month": 12, "note": "...", "concepts_used": {}, "annual": {},
 "quarters": [{"frame": "CY2026Q3", "period_end": "2026-09-30", "fy": 2026, "fp": "Q3",
   "revenue": 0, "cost_of_revenue": 0, "gross_profit": 0, "operating_income": 0, "net_income": 0, "eps_diluted": 0,
   "ocf": 0, "capex": 0, "fcf": 0, "buybacks": 0, "dividends": 0, "sbc": 0, "cash": 0, "st_investments": 0,
   "lt_debt": 0, "st_debt": 0, "total_debt": 0, "net_debt": 0, "shares_diluted": 0,
   "gross_margin": 0, "operating_margin": 0, "net_margin": 0, "fcf_margin": 0, "revenue_yoy": 0, "eps_diluted_yoy": 0}],
 "source": "..."}
```
Valores absolutos en unidades de moneda (no millones); el generador escala con `meta.unit_divisor`. Márgenes y YoY en %.
