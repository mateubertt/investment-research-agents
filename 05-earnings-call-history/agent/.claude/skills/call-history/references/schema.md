# Esquema de los JSON del proyecto

Todos los textos van en **español** con términos financieros en inglés; las citas textuales del management, en
**inglés original** entre comillas. Markdown permitido en los campos de texto (párrafos separados por línea en blanco,
`**negrita**`, listas, `> cita` para citas de más de ~25 palabras). Cifras en formato español (58.000 mn; 22 %).

## 1. `data/{T}/calls_index.json` (lo genera `scripts/calls_index.py`)

```json
{
  "ticker": "UBER", "company": "Uber Technologies, Inc", "fye_month": 12,
  "range": {"from": "3T 2023", "to": "3T 2026"},
  "calls": [
    {"id": "2026Q3", "label": "3T 2026", "file": "transcripts/2026Q3.md", "quarter_end": "2026-09-30",
     "date": "2026-11-04", "date_source": "call_dates.json", "words": 9100, "words_prepared": 2100, "words_qa": 7000,
     "analyst_turns": 14, "depth": "full",
     "participants": {"management": [{"name": "Dara Khosrowshahi", "role": "CEO"}], "analysts": [{"name": "...", "firm": "..."}]},
     "reaction_1d_pct": -5.3, "reaction_5d_pct": 9.1, "timing": "premarket"}
  ],
  "missing": [{"id": "2024Q1", "label": "1T 2024"}]
}
```

`id` es el trimestre **fiscal** en formato Alpha Vantage (`2026Q3`); `label` es la etiqueta que ve el lector (`3T 2026`,
o `3T FY2026` si el cierre fiscal no es diciembre). `depth` es `full` (call reciente, 8-10 páginas) o `medium` (2-3 páginas).

## 2. `data/{T}/work/{id}.json` (lo escribe el subagente de cada call)

```json
{
  "id": "2026Q3",
  "label": "3T 2026",
  "date": "2026-11-04",
  "depth": "full",
  "participants": {
    "management": [{"name": "Dara Khosrowshahi", "role": "CEO"}, {"name": "Balaji Krishnamurthy", "role": "CFO"}],
    "analysts": [{"name": "Brian Nowak", "firm": "Morgan Stanley"}]
  },
  "headline": "Una frase (máx. 30 palabras) que resume la call: el mensaje central que quiso dejar el management.",
  "key_points": ["5 (3-7) frases completas con lo más importante, con cifras si las dieron."],
  "prepared_remarks": [
    {"speaker": "Dara Khosrowshahi", "role": "CEO",
     "blocks": [
       {"topic": "Demanda y crecimiento", "text": "Uno o varios párrafos (90-180 palabras cada uno) que reproducen en español lo que dijo, con la cita clave en inglés: \"...\"."},
       {"topic": "Vehículos autónomos", "text": "..."}
     ]},
    {"speaker": "Balaji Krishnamurthy", "role": "CFO", "blocks": [{"topic": "Resultados del trimestre", "text": "..."}, {"topic": "Guidance", "text": "..."}]}
  ],
  "qa": [
    {"analyst": "Brian Nowak", "firm": "Morgan Stanley",
     "question": "La pregunta, parafraseada con fidelidad en 1-3 frases (en español).",
     "answer": "La respuesta en uno o varios párrafos (en `full`: 100-220 palabras; en `medium`: 60-120), con la cita clave en inglés si la hay.",
     "answered_by": "CEO"}
  ],
  "qa_other": "Opcional. Una o dos frases agrupando las preguntas repetidas o menores que no se detallan (quién preguntó qué, en una línea cada una).",
  "commitments": [
    {"topic": "Margen EBITDA", "statement": "Lo que el management se comprometió, dio como guidance o anticipó, con la cifra y la cita en inglés.", "horizon": "4T 2026 / FY2027 / 'in the coming quarters'"}
  ],
  "analyst_box": {
    "tone": "1-2 párrafos: tono general, cambios respecto a lo habitual, palabras que repiten, confianza o cautela.",
    "evasions": "1-2 párrafos o lista: preguntas que esquivaron, respuestas genéricas a preguntas concretas, temas que no mencionaron aunque eran esperables.",
    "said_vs_done": "",
    "watch": ["3-5 puntos concretos para la siguiente call."]
  },
  "anomalies": [],
  "gaps": []
}
```

Reglas del fichero de call:
- `said_vs_done` se deja **vacío** en el fichero de call: lo rellena el subagente de evolución, que es el único que ve
  todas las calls (`said_vs_done_by_call`). Lo que sí debe hacer el subagente de call es registrar en `commitments`
  todo lo que el management prometió, guió o anticipó, para que el de evolución pueda contrastarlo.
- `prepared_remarks` sigue el orden real de la call (normalmente CEO y después CFO). Los `blocks` agrupan por tema en el
  orden en que se trataron. Operador e Investor Relations no se incluyen salvo que digan algo sustantivo.
- `qa` sigue el orden real de la call. En `full`: las 8-10 preguntas con contenido nuevo; el resto va en `qa_other`.
  En `medium`: las 4-6 más relevantes; el resto en `qa_other` o se omite.
- Presupuesto de palabras (`scripts/build_pdf.py --check-work` lo comprueba y lo imprime por call):
  - `full`: prepared 1.600-2.800, Q&A 1.800-3.200, recuadro 300-600, total 4.200-6.500 (~8-11 páginas).
  - `medium`: prepared 450-800, Q&A 350-750, recuadro 120-300, total 1.000-1.700 (~2-3 páginas).
  - Estos topes se **recortan según el transcript** (`budget_for` en `build_pdf.py`): un resumen `full` debe quedar
    entre el 45 % y el 80 % de las palabras del transcript y uno `medium` entre el 12 % y el 35 %, por bloque
    (prepared / Q&A). Así, si la compañía publica los prepared remarks por escrito y el CEO habla 600 palabras,
    el presupuesto de prepared baja a ~270-480 en `full` y ~80-210 en `medium`. El coordinador pone en el prompt
    del subagente el presupuesto efectivo (lo imprime `--check-work`, o se calcula a ojo con esos porcentajes).
    Pasarse por arriba es un AVISO, no un error: el lector prefiere párrafos largos.

## 3. `data/{T}/work/evolution.json` (lo escribe el subagente de evolución)

```json
{
  "headline": "Una frase (máx. 35 palabras) para la portada: qué ha cambiado y qué no en el discurso del management en estos tres años.",
  "cover_intro": "1-2 párrafos para la portada: de qué va la compañía según su propio management y cuáles son los 3-4 hilos del discurso que recorre el documento.",
  "intro": "1-2 párrafos de entrada a la Parte 1.",
  "themes": [
    {"title": "Crecimiento de gross bookings: de 'durable' a 'above 20 % for four quarters'",
     "narrative": "2-4 párrafos (90-180 palabras cada uno) que siguen el tema call a call, citando la call (3T 2023, 4T 2024...) y la frase en inglés que marca cada giro."}
  ],
  "promises": [
    {"call": "4T 2024", "promise": "Lo que dijo (con cifra y, si cabe, cita en inglés).", "outcome": "Lo que reportaron después (en qué call).", "status": "cumplido | parcial | incumplido | retirado | pendiente"}
  ],
  "dropped_topics": "1-2 párrafos: temas que ocupaban espacio en las primeras calls y desaparecieron, y temas nuevos que los sustituyeron.",
  "tone_arc": "1-2 párrafos: cómo cambió el tono (defensivo, confiado, cauteloso) a lo largo del periodo y en qué calls se nota el cambio.",
  "said_vs_done_by_call": {
    "2026Q3": "1-2 párrafos (80-160 palabras) para el recuadro de esa call: qué habían prometido en calls anteriores que se verificó o no en esta, y qué comprometieron aquí que queda pendiente.",
    "2026Q2": "..."
  }
}
```

Presupuesto: `themes` + `promises` + `dropped_topics` + `tone_arc` + `intro` = 1.500-2.500 palabras (3-5 páginas);
5-8 temas; 8-15 promesas; un `said_vs_done_by_call` por cada call (la más antigua puede decir que no hay calls
anteriores en el documento y limitarse a lo que comprometió).

## 4. `data/{T}/calls.json` (lo ensambla `scripts/build_pdf.py --assemble`)

```json
{
  "meta": {"company", "ticker", "exchange", "report_date", "n_calls", "period_from", "period_to", "headline", "cover_intro", "missing"},
  "evolution": {"intro", "themes", "promises", "dropped_topics", "tone_arc"},
  "calls": [ {calls_index[i] + work/{id}.json, con analyst_box.said_vs_done ya rellenado} ],
  "sources": [{"label", "file", "provider"}]
}
```

No se edita a mano: si algo está mal, se corrige el fichero de `work/` y se vuelve a ensamblar.
