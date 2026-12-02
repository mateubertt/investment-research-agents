---
name: call-history
description: |
  Historial de conference calls de una compañía cotizada en un solo PDF: las últimas ~12 calls (3 años o lo que
  pida el usuario), cada una tal como ocurrió (prepared remarks del CEO y CFO, luego el Q&A), en párrafos largos y
  fieles a lo que dijo el management, con citas en inglés original, y un recuadro de "Lectura del analista" (tono,
  evasivas, dicho frente a cumplido, qué vigilar) al final de cada call. Abre con una sección de evolución del
  discurso a lo largo del periodo. La call más reciente va en profundidad (8-11 páginas), las anteriores resumidas
  (2-3 páginas). Diseño sobrio de una columna, pensado para leer.

  USE WHEN:
  - "resume las calls de UBER", "historial de conference calls de X", "qué ha dicho el management de X en los últimos 3 años"
  - "cómo ha cambiado el discurso de X", "haz el documento de calls de X", "actualiza el historial de calls de X con la última"
  - cualquier petición de leer varias earnings calls de una compañía juntas

  DON'T USE WHEN:
  - resumen de UN trimestre con informe de resultados, sector y noticias -> proyecto Resumen BOT LXIA
  - valoración, tesis, deck de comité -> otros proyectos del usuario
  - un dato suelto de una call -> leer el transcript directamente

  INPUTS: ticker o nombre; opcional años (por defecto 3) o número de calls; opcional cuántas calls en profundidad (por defecto 1); opcional foco
  TOOLS: scripts Python del proyecto, subagentes (Agent), MCP roic.ai si está conectado, WebSearch para fechas de calls
  OUTPUT: outputs/{TICKER}/{TICKER}_CALLS_{desde}-{hasta}_{fecha}.pdf + data/{TICKER}/calls.json
---

# Call history · historial de conference calls

Idioma del documento: **español con términos financieros en inglés**; citas del management en **inglés original**.
Lee antes de empezar [references/style-guide.md](references/style-guide.md) y
[references/schema.md](references/schema.md). Para subagentes antepón siempre el preámbulo de
[references/security.md](references/security.md).

Convenciones: scripts desde la raíz del proyecto con `python scripts/<script>.py` (sin `-I`). Datos en
`data/{TICKER}/`, PDF en `outputs/{TICKER}/`. Windows: PowerShell o Bash.

## Fase 0 · Intake

Determina: ticker, número de calls (años × 4; por defecto 3 años = 12; "al menos 3 años" admite 13 si hay transcript),
cuántas calls van en profundidad `full` (por defecto la más reciente; el usuario puede pedir "las últimas dos largas"),
y si hay un foco ("fíjate en lo que dicen de autonomía"). Si pide actualizar un historial existente, es el mismo flujo:
los `work/*.json` de las calls ya hechas se conservan y solo se escriben los nuevos (y se rehace la evolución).

## Fase 1 · Transcripts

1. `python scripts/resolve_company.py {T}` (ficha SEC con cierre fiscal; si no cotiza en EE.UU. sigue igual, con
   `--fye-month` en el fetch si hace falta).
2. `python scripts/import_from_bot.py {T}`: trae lo que Resumen BOT LXIA ya descargó (transcripts, fechas, reacción
   de la acción). No falla si no hay nada.
3. `python scripts/fetch_transcripts.py {T} --last {N+1}` (Alpha Vantage, 13 s entre llamadas; 25 al día). Para
   huecos concretos: `--quarters 2024Q1 2023Q4`. Si Alpha Vantage no tiene la call (compañías no EE.UU., calls muy
   recientes): roic.ai por MCP (`get_earnings_call_transcript`) guardando el texto en `data/{T}/transcripts/{id}.md`
   con el mismo encabezado `**Nombre** (Cargo)` por intervención, o pídele al usuario el PDF de TIKR en `inbox/` y
   ejecuta `python scripts/ingest_inbox.py`.
4. `python scripts/calls_index.py {T} --calls {N} --full {K}`: índice con palabras, participantes, fechas y plan de
   profundidad. Revisa la tabla: si falta alguna call, intenta conseguirla; si no se puede, sigue (el PDF lo indica).
5. Fechas y reacción de la acción (deseable, no bloqueante): si `date` sale `n.d.` en varias calls, consigue las
   fechas (WebSearch "{company} Q3 2025 earnings call date", o la web de IR), escríbelas en `data/{T}/call_dates.json`
   (lista de `YYYY-MM-DD`) y ejecuta `python scripts/fetch_prices.py {T} --timing premarket|afterhours --events ...`;
   luego repite `calls_index.py`. Yahoo da 2 años de precios: las calls más antiguas pueden quedarse sin reacción.

## Fase 2 · Un subagente por call

Para cada call del índice sin `work/{id}.json` (o con uno inválido), lanza un subagente con el prompt de
[references/prompts/call-analyst.md](references/prompts/call-analyst.md), sustituyendo los `{{...}}` (ruta absoluta
del transcript, `WORK_PATH` = `data/{T}/work/{id}.json`, `SKILL_DIR` = ruta absoluta de esta skill). Lotes de 4-6 en
paralelo en un mismo mensaje. Cada subagente escribe solo su fichero.

Al volver cada lote: `python scripts/build_pdf.py {T} --check-work`. Relanza (con la queja concreta en el prompt) las
calls con `FALTA`, `VACIO`, `CORTO` o JSON inválido. "CORTO" es el fallo típico: el subagente resume de menos; pídele
que amplíe los bloques indicados, no que reescriba todo.

## Fase 3 · Evolución del discurso

Con todos los `work/{id}.json` válidos, lanza UN subagente con
[references/prompts/evolution.md](references/prompts/evolution.md) (`EVOLUTION_PATH` = `data/{T}/work/evolution.json`).
Comprueba con `--check-work` que hay `said_vs_done_by_call` para todas las calls y 5-8 temas.

## Fase 4 · Ensamblar, generar y revisar

1. `python scripts/build_pdf.py {T} --assemble` (ensambla `calls.json`, valida, genera PDF, índice paginado y previews).
   Reciente primero por defecto; `--chronological` si el usuario lo prefiere.
2. Revisa con Read al menos: `outputs/{T}/preview/page-01.png` (portada), `page-02.png` (índice), la primera página de
   la Parte 1, la primera página de la call `full`, una página de Q&A y una con el recuadro del analista. Busca:
   tabla de portada desbordada, encabezados huérfanos al pie de página, recuadros partidos de forma fea, texto en inglés
   fuera de comillas, cifras con formato anglosajón.
3. Corrige en `work/*.json` (no en `calls.json`) y repite `--assemble`. Problemas de maquetación: en la plantilla
   `templates/report.html`.
4. Lee tú mismo, con Read, el `work/{id}.json` de la call `full` completo y 2 de las `medium` al azar: ¿se lee como
   texto de verdad? ¿los párrafos tienen 90-180 palabras? ¿hay opinión colada en la voz del management? Si no pasa
   esa lectura, no entregues: corrige.

## Fase 5 · Entrega

Responde en pocas líneas: ruta del PDF, páginas, calls cubiertas (desde-hasta), calls sin transcript, de dónde salió
cada transcript, y 3-4 frases con lo que más llama la atención de la evolución (sin repetir el documento). Si alguna
fecha o reacción de la acción quedó en n.d., dilo.

## Errores frecuentes

- Subagentes que escriben en inglés o copian el transcript: el `--check-work` avisa; relanzar con la guía de estilo.
- Párrafos cortos tipo bullet: el usuario quiere párrafos medianos-largos; relanzar pidiendo desarrollo.
- Opinión colada en prepared remarks ("sorprendentemente", "como era de esperar"): mover al recuadro.
- Alpha Vantage devuelve `Information`/límite: esperar o usar roic.ai / inbox.
- Trimestre fiscal ≠ calendario (Apple, Microsoft, Nvidia...): el `id` es fiscal (lo que usa Alpha Vantage) y la
  etiqueta sale `3T FY2026`; no renombres los ficheros.
