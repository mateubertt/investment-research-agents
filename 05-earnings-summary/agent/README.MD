# Resumen BOT LXIA

Agente de Claude Code que resume el **informe de resultados** y la **conference call** de una compañía cotizada y
genera un **PDF profesional** (15-25 páginas, estilo research institucional) en español con términos financieros en
inglés. Incluye además la evolución de las **últimas 8 conference calls** y una página de opinión del analista.

## Qué hace cuando le pides «resume NVDA»

1. Resuelve la compañía (ticker o nombre) y el último periodo publicado (o el que indiques).
2. Descarga: nota de prensa y 10-Q/10-K (SEC EDGAR), 12 trimestres de financieros (XBRL), transcript de la call
   (roic.ai o Alpha Vantage), los 8 últimos transcripts, precios y reacción de la acción.
3. Lanza cinco subagentes en paralelo: resultados, transcript, histórico de calls, sector/peers, noticias/mercado.
4. Sintetiza todo en `data/{TICKER}/report.json`, genera el PDF con gráficos, lo revisa visualmente y lo guarda en
   `outputs/{TICKER}/`.
5. Actualiza `watchlist.yaml` y `data/{TICKER}/history.md` para que el siguiente resumen cierre el bucle.
6. Te dice qué documentos **no** encontró (si falta el transcript o el informe, el PDF lo marca en la portada).

Estructura del PDF: Parte I informe de resultados (resumen, segmentos, cronología, hechos relevantes, capital
allocation, contexto sectorial, riesgos, qué vigilar, notas) · Parte II conference call (mensajes clave, subtexto y
tono, Q&A, riesgos inferidos, contexto de mercado, qué validar) · Parte III últimas 8 calls (evolución + ficha por
call) · Parte IV lectura del analista y fuentes.

## Puesta en marcha (una vez)

1. **Python 3.13** ya instalado. Dependencias: `python -m pip install -r requirements.txt` y
   `python -m playwright install chromium` (ya hecho en esta máquina).
2. **Claves**: copia `.env.example` a `.env` y rellena:
   - `ALPHAVANTAGE_API_KEY`: gratis en https://www.alphavantage.co/support/#api-key (transcripts con orador e histórico; 25 peticiones/día).
   - `FMP_API_KEY` (opcional).
3. **roic.ai**: crea cuenta en https://www.roic.ai. El MCP ya está en `.mcp.json`; al abrir Claude Code en esta
   carpeta, escribe `/mcp` y autoriza `roicai` (login en el navegador). Plan free: 2 últimas calls, financieros y
   precios de 60.000 compañías (útil para no-EEUU). Para las 8 calls completas desde roic.ai hace falta el plan
   Professional; con Alpha Vantage gratis se consiguen para compañías de EEUU.
4. **Watchlist**: edita `watchlist.yaml` (tipo cartera/watchlist/competidor, tesis, peers, qué vigilar).
5. **TIKR (opcional, para europeas y otras no-EEUU)**: TIKR tiene los transcripts pero no API. Descarga la call
   desde TIKR (Transcripts → abrir → Ctrl+P → guardar PDF) y déjala en `inbox/` con nombre
   `TICKER periodo transcript.pdf` (ej. `ITX Q3 2025 transcript.pdf`) o dentro de `inbox/TICKER/`. El agente la
   recoge solo; también puedes lanzar `python scripts/ingest_inbox.py`. Sirve igual para informes y presentaciones de IR.

## Uso

En Claude Code, dentro de esta carpeta:

```
resume IBM
resume Microsoft Q1 FY2027
resume NVDA y AMD, últimos dos trimestres
actualiza los resúmenes de la watchlist
```

Scripts sueltos (para depurar):

```
python scripts/resolve_company.py IBM --json
python scripts/fetch_sec.py IBM --periods 2 --quarters 12
python scripts/fetch_transcripts.py IBM --last 9
python scripts/fetch_prices.py IBM --events 2026-10-21 2026-07-22
python scripts/build_report.py IBM --validate
python scripts/build_report.py IBM
python scripts/update_history.py IBM --period "3T 2026" --pdf outputs/IBM/....pdf --stance "Refuerza la tesis"
```

## Estructura

```
.claude/skills/earnings-summary/   skill: SKILL.md (flujo), references/ (esquema, guía, fuentes, prompts), templates/report.html
scripts/                           descarga (SEC, transcripts, precios), XBRL, generador de PDF, histórico
data/{TICKER}/                     datos de trabajo por compañía (no se versionan los documentos descargados)
outputs/{TICKER}/                  PDFs generados (+ preview PNG por página)
watchlist.yaml                     cartera / watchlist / competidores con tesis y peers
.mcp.json                          servidor MCP de roic.ai
```

## Limitaciones conocidas

- Sin clave de Alpha Vantage ni plan de pago de roic.ai, el histórico de 8 calls depende de la web de IR de la
  compañía o de agregadores, y puede quedar incompleto (el PDF indica cuántas calls se analizaron).
- Las series XBRL de la SEC solo cubren compañías registradas en EEUU; para el resto se usan roic.ai o los informes.
- El consenso de mercado solo se incluye si hay una fuente citable; no se inventa.
- El informe lo escribe un agente de IA: las cifras llevan cita a la fuente primaria y las que no se han podido
  verificar van marcadas. No es asesoramiento de inversión.
