# Dónde encontrar cada documento

## Resumen de vías por tipo de compañía

| Documento | EEUU (SEC) | Europa / España | Reino Unido | Asia / otros |
|---|---|---|---|---|
| Nota de prensa de resultados | 8-K item 2.02, EX-99.1 (`fetch_sec.py`) | Web IR; CNMV (OIR "información financiera intermedia"); BME | RNS (londonstockexchange.com/news) | Web IR; HKEX news; TSE TDnet |
| Informe trimestral/anual | 10-Q / 10-K (`fetch_sec.py`) | Web IR (PDF); CNMV | Web IR | Web IR; 20-F/6-K si tiene ADR |
| Presentación de resultados | Web IR (events & presentations) | Web IR | Web IR | Web IR |
| Transcript | roic.ai (2 últimas), Alpha Vantage (histórico), IR, agregadores | roic.ai; IR (a veces publican transcript o "prepared remarks"); agregadores | igual | roic.ai; IR |
| Financieros trimestrales | XBRL companyfacts (`fetch_sec.py`) | roic.ai `get_income_statement` etc. | roic.ai | roic.ai |
| Precios | Alpha Vantage (`fetch_prices.py`) | roic.ai `get_stock_prices` | roic.ai | roic.ai |

## roic.ai (MCP `roicai`, hospedado, login OAuth)

Configurado en `.mcp.json`. Si las herramientas `mcp__roicai__*` no aparecen, el usuario debe reiniciar la sesión de
Claude Code en esta carpeta y autorizar en `/mcp`. Herramientas útiles:

- `search_tickers`, `search_ticker_by_identifier` (ISIN/CIK), `get_company_profile` → company.json para no-EEUU.
- `list_earnings_calls`, `get_latest_earnings_call`, `get_earnings_call_transcript(ticker, year, quarter)`.
  Free: **solo las 2 últimas calls**, texto en bloque sin oradores. Planes Professional/Enterprise: histórico completo,
  transcript editado con oradores, audio, slides, filings.
- `get_income_statement`, `get_balance_sheet`, `get_cash_flow` (quarterly) → construir financials.json.
- `get_stock_prices(ticker, from, to)`, `get_latest_stock_price`, `get_company_news`.
- Límite free: 5 peticiones/minuto y 2 años de histórico. Espacia las llamadas.

Guarda cada transcript que obtengas por roic.ai en `data/{T}/transcripts/{YYYY}Q{n}.md` (trimestre fiscal) con cabecera
de fuente, para que el resto del flujo lo encuentre.

## Alpha Vantage (clave gratuita en `.env` → `ALPHAVANTAGE_API_KEY`)

- `EARNINGS_CALL_TRANSCRIPT`: transcripts con orador, cargo y sentimiento por intervención; cobertura principalmente
  EEUU (y algunos ADR). Trimestre en formato **fiscal** `YYYYQn`. Es la vía estándar para las 8 calls.
- Límites free: 25 peticiones/día, 5/minuto. 9 transcripts ≈ 2 minutos con la pausa de 13 s. Lanza
  `fetch_transcripts.py` en segundo plano. Si hay que hacer varias compañías el mismo día, prioriza.
- `TIME_SERIES_DAILY` (outputsize=full) gratis: precios para `fetch_prices.py`.

## SEC EDGAR (sin clave; User-Agent obligatorio, ya configurado)

- `fetch_sec.py` descarga 10-Q/10-K/8-K (item 2.02 + EX-99.1/99.2) y construye `financials.json` desde XBRL.
- Para compañías extranjeras con ADR: 20-F (anual) y 6-K (trimestrales como anexos); el script baja los 6-K recientes,
  pero los financieros XBRL pueden ser anuales o IFRS: completa con roic.ai.
- Búsqueda de texto completo: `https://efts.sec.gov/LATEST/search-index?q="frase"&dateRange=custom&forms=8-K`.

## Web de relaciones con inversores (cualquier compañía)

1. WebSearch: `"<compañía>" investor relations quarterly results <trimestre> <año>`.
2. WebFetch la página de resultados; localiza la nota de prensa, la presentación y, si existe, el transcript o los
   prepared remarks. Descarga con `python scripts/extract_text.py <url> data/{T}/raw/<nombre>.txt` (PDF u HTML).
3. Si la web bloquea el fetch (JS, cookies), busca el mismo PDF en caché de buscadores o la versión en el regulador.

## TIKR (suscripción del usuario; transcripts globales de S&P Capital IQ, sin API)

- Cobertura: más de 100.000 cotizadas, incluidas europeas y españolas, con histórico largo. Es la mejor vía para las
  8 calls de compañías fuera de EEUU.
- Obtención: manual. En TIKR, ficha de la compañía → pestaña Transcripts → abrir la call → Ctrl+P → guardar PDF.
- Entrega al agente: el usuario deja el PDF en `inbox/` con nombre `TICKER periodo transcript.pdf`
  (ej. `ITX Q3 2025 transcript.pdf`, `ASML_2025Q4_call.pdf`, `LVMH 1S 2026 transcript.pdf`) o en `inbox/TICKER/`.
  `python scripts/ingest_inbox.py` lo convierte a `data/{T}/transcripts/{PERIODO}.md`, limpia cabeceras de impresión
  y actualiza `manifest.json`. También acepta informes/presentaciones (van a `data/{T}/raw/`).
- Periodos semestrales (europeas): etiqueta `2026H1`/`2026H2`; anual `2025FY`.
- Cita en el informe: «Transcript de la call, TIKR (S&P Capital IQ)».

## Agregadores de transcripts (último recurso, verificar calidad)

- Motley Fool (`fool.com/earnings-call-transcripts`), Seeking Alpha (paywall parcial), Investing.com, Quartr (app),
  The Transcript. WebSearch `"<compañía>" Q3 2026 earnings call transcript`. Si solo consigues un resumen
  periodístico, el estado del transcript es `partial`, no `found`.

## Peers y sector

- Resultados de peers del mismo trimestre: misma lógica (SEC/IR). Para 3 peers basta la nota de prensa de cada uno.
- Datos sectoriales: asociaciones (SIA, SEMI, IATA, ACEA...), reguladores, informes de los propios peers.
- Consenso: solo si se encuentra una fuente citable (prensa financiera que cite LSEG/FactSet/Bloomberg). No inventar.

## Registro de lo que falta

En `data/{T}/manifest.json` (lo escriben los scripts; complétalo tú si usas otras vías) y en `report.json →
meta.doc_status`. El PDF muestra en portada qué se encontró. El mensaje final al usuario repite lo que falta.
