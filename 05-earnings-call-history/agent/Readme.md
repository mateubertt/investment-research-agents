# Resumen Conference Call

Agente de Claude Code que reúne en un solo **PDF** las últimas conference calls de una compañía cotizada (por defecto
las últimas 12, tres años) y cuenta, call por call y en párrafos largos, **lo que dijo el management**. Está pensado
para leerlo, no para escanearlo.

## Qué contiene el PDF

1. **Portada**: titular, de qué va el discurso de la compañía, tabla de las calls cubiertas (fecha, management, número
   de preguntas, reacción de la acción al día siguiente).
2. **Parte 1 · Evolución del discurso**: 5-8 temas seguidos call a call, tabla de "lo que prometieron y lo que pasó",
   temas que dejaron de mencionarse y el arco del tono.
3. **Una parte por call**, de la más reciente a la más antigua, tal como ocurrió:
   - prepared remarks de cada directivo (CEO, CFO...) por tema;
   - preguntas y respuestas de los analistas, en orden, con analista y firma;
   - recuadro **Lectura del analista**: tono, evasivas, dicho frente a cumplido, qué vigilar.
   La call más reciente ocupa 8-11 páginas; las anteriores, 2-3 cada una.
4. **Fuentes**: de dónde salió cada transcript.

El texto del management es fiel y sin opinión; las citas se mantienen en inglés original. La interpretación va solo en
los recuadros y en la Parte 1. Español con términos financieros en inglés.

## Puesta en marcha (una vez)

1. Python 3.13 y dependencias: `python -m pip install -r requirements.txt` y `python -m playwright install chromium`.
2. Claves: copia `.env.example` a `.env` y rellena `ALPHAVANTAGE_API_KEY` (gratis, 25 peticiones/día). Opcional
   `FMP_API_KEY`.
3. roic.ai por MCP (`.mcp.json`): en Claude Code escribe `/mcp` y autoriza `roicai`. Útil para compañías no EE.UU.
4. Compañías sin transcript en Alpha Vantage (europeas, etc.): descarga la call desde TIKR como PDF y déjala en `inbox/`
   con nombre `TICKER Q3 2025 transcript.pdf`; el agente la recoge.

## Uso

En Claude Code, dentro de esta carpeta:

```
resume las calls de UBER
historial de calls de Inditex, 2 años, las dos últimas en detalle
actualiza el historial de UBER con la última call
```

Scripts sueltos (para depurar):

```
python scripts/resolve_company.py UBER
python scripts/import_from_bot.py UBER                  # trae transcripts ya descargados por Resumen BOT LXIA
python scripts/fetch_transcripts.py UBER --last 13      # Alpha Vantage
python scripts/calls_index.py UBER --calls 13 --full 1  # plan de calls
python scripts/build_pdf.py UBER --check-work           # valida los JSON de los subagentes
python scripts/build_pdf.py UBER --assemble             # ensambla y genera el PDF
```

## Estructura

```
.claude/skills/call-history/   SKILL.md, references/ (style-guide, schema, prompts, security), templates/report.html
scripts/                       fetch_transcripts, import_from_bot, calls_index, build_pdf, ingest_inbox, fetch_prices...
data/{TICKER}/                 transcripts/, calls_index.json, work/{id}.json, work/evolution.json, calls.json
outputs/{TICKER}/              PDF, HTML de depuración y preview/ (PNG por página)
inbox/                         PDFs de TIKR u otros transcripts aportados a mano
```
