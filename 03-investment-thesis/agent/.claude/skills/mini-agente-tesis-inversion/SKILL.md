---
name: mini-agente-tesis-inversion
description: >-
  Genera una tesis de inversión profesional (estilo research institucional tipo
  JP Morgan) en PDF de 5-10 páginas a partir de informes anuales de una empresa.
  Filosofía value-quality (Buffett, Lynch, Greenblatt, Burry). Una empresa por
  ejecución. Lee los documentos de ./informes/<empresa>/, pide al gestor los
  datos de mercado, extrae la serie financiera de 5-10 años con citas página a
  página, valora por múltiplos/comparables + DCF cuando hay datos, y entrega el
  PDF en ./tesis/<empresa>/<fecha>/. Úsalo cuando el usuario pida una tesis de
  inversión, analizar una empresa para la sociedad, o actualizar una tesis
  existente.
---

# Mini agente de tesis de inversión

Produce una tesis de inversión en PDF, en **inglés**, estilo nota de research
institucional, para el gestor de una sociedad de inversión familiar con
filosofía **value-quality** (Warren Buffett, Peter Lynch, Joel Greenblatt,
Michael Burry).

## Reglas de la casa (no negociables)

1. **Nunca inventes un dato.** Si una cifra necesaria no está en los documentos
   aportados ni en los inputs del gestor, déjala como `null` y regístrala en
   `gaps[]` con una nota. En el PDF aparece como "n/d" y se lista en el recuadro
   *Data gaps*. No estimes una cifra "plausible" para rellenar.
2. **Toda cifra dura lleva cita.** Cada número de la serie financiera y cada
   afirmación cuantitativa del texto referencia una fuente `[S#]` con documento
   y **página**. Sin página no hay cita válida (salvo inputs de mercado del
   gestor, que se citan como "Gestor, <fecha>").
3. **Sin veredicto Comprar/Mantener/Vender.** El entregable da *Calidad del
   negocio* (A-D), *Convicción* (Alta/Media/Baja), valor intrínseco central +
   rango bear/base/bull y **margen de seguridad**. La decisión la toma el gestor.
4. **Una empresa por ejecución.**
5. **Idioma del PDF: inglés.** Los informes fuente pueden venir en cualquier
   idioma y cualquier formato (PDF nativo o escaneado, Excel, HTML). Cuando cites
   un término del original en otro idioma, tradúcelo entre paréntesis.
6. **Divisa:** la que reporte la empresa; convierte a **USD** para la valoración
   y los comparables, indicando el tipo de cambio usado y su fuente/fecha.

## Flujo de trabajo

### Paso 1 — Localizar los documentos
- Busca en `./informes/<empresa>/`. Acepta `.pdf`, `.xlsx/.xls`, `.csv`, `.html`,
  `.txt`. Espera 5-10 ejercicios.
- Si la carpeta no existe o está vacía, pídesela al gestor.
- Lista al gestor los ficheros encontrados y para qué ejercicio es cada uno
  antes de seguir.

### Paso 2 — Pedir los inputs de mercado
Los inputs **varían según lo que suba el gestor**. Revisa qué falta y pídelo con
la checklist de `reference/checklist-datos.md`. Como mínimo necesitas: precio
actual y fecha, nº de acciones diluidas, y —si no están en los informes— deuda
neta y caja del último cierre. Todo lo demás (consenso, múltiplos de peers,
guidance) es deseable pero opcional; si no lo da, se marca como gap y se acota
el análisis. **Espera la respuesta del gestor antes de continuar.**

### Paso 3 — Extraer y estructurar (con citas)
- Lee todos los documentos con los helpers (la tool Read no renderiza PDF aquí):
  - PDF: `python .claude/skills/mini-agente-tesis-inversion/assets/read_pdf.py <f.pdf>`
    (subrangos: `... <f.pdf> 55-75`; índice: `--outline`; buscar: `--find "revenue"`).
    Requiere `python -m pip install --user pymupdf` una sola vez.
  - Excel: `python .claude/skills/mini-agente-tesis-inversion/assets/read_xlsx.py <f.xlsx>`
- Identifica el ejercicio de cada documento y renómbralos de forma legible.
- Construye la serie de 5-10 años.
- Vuelca todo en `thesis.json` siguiendo `assets/thesis.schema.json`.
- Cada entrada de `sources[]` = `{id, doc, page, note}`.
- Comprueba coherencia: sumas, variaciones interanuales bruscas sin explicación,
  cambios de criterio contable. Anótalo en `analysis_notes`.
- Detecta si es banco/aseguradora/inmobiliaria/utility regulada: si lo es, avisa
  al gestor de que la metodología cambia (ver `reference/metodologia.md` §6).

### Paso 4 — Modelo de líneas clave y KPIs
- Modelo de líneas clave (no estados financieros completos): ingresos y su
  desglose disponible, márgenes (bruto, EBIT, neto, FCF), FCF y conversión,
  capex, working capital, deuda neta, ND/EBITDA, ROIC, ROE, WACC estimado.
- KPIs operativos propios del sector/empresa (los que la propia empresa reporta).
- Proyección de líneas clave a 5 años para el DCF, con supuestos explícitos.

### Paso 5 — Valoración
Sigue `reference/metodologia.md` §3-5:
- **Comparables:** el agente propone la lista de peers y los múltiplos, con
  fuente de cada dato. El gestor los valida en la revisión.
- **Múltiplos:** valor intrínseco por EV/EBIT, P/E y EV/FCF normalizados.
- **DCF:** solo si hay datos suficientes para proyectar FCF con fundamento; si
  no, se omite y se registra el gap. WACC, g y múltiplo de salida **estimados y
  justificados** en la tabla de supuestos, con sensibilidad.
- **Escenarios** bear / base / bull con sus supuestos.
- **Football field** + precio actual. Margen de seguridad =
  `(valor_central - precio) / valor_central`.

### Paso 6 — Rating
Asigna *Calidad del negocio* (A-D) y *Convicción* (Alta/Media/Baja) con la
rúbrica de `reference/metodologia.md` §2. Justifica cada una en 2-3 frases.

### Paso 7 — Redactar
Rellena `narrative` en `thesis.json`. Cuatro secciones obligatorias
(`reference/estructura-informe.md`), todas con citas `[S#]` en línea. Tono:
research institucional, denso, sin adjetivos de venta. Incluye la lente de cada
inversor donde aporte (Buffett/Lynch/Greenblatt/Burry) de forma sobria.

### Paso 8 — Generar el PDF
```
python .claude/skills/mini-agente-tesis-inversion/assets/build_report.py \
  "./tesis/<empresa>/<fecha>/thesis.json"
```
Genera `report.html` y `report.pdf` (Chrome headless) en la misma carpeta.
Si Chrome no está en la ruta estándar, pásalo con `--chrome "<ruta>"`.

### Paso 9 — Archivar y versionar
- Ruta: `./tesis/<empresa>/<AAAA-MM-DD>/`.
- `thesis.json` lleva `version` (`v1`, `v2`, ...). Para una **actualización** de
  una tesis previa: nueva carpeta con la fecha de hoy, `version` incrementada,
  y una sección *What changed since <fecha anterior>* al principio del cuerpo.
- Nunca sobrescribas una tesis anterior.

### Paso 10 — Entregar
Enseña al gestor el resumen ejecutivo en el chat y envíale el PDF con
SendUserFile.

## Ficheros del skill
- `reference/metodologia.md` — framework value-quality, rúbrica de rating, tabla
  de margen de seguridad, tratamiento de financieras, reglas de citas.
- `reference/estructura-informe.md` — las 4 secciones y qué va en cada una.
- `reference/checklist-datos.md` — inputs de mercado a pedir al gestor.
- `assets/thesis.schema.json` — esquema del fichero de entrada.
- `assets/build_report.py` — genera HTML + PDF (Chrome headless; sin dependencias pip).
- `assets/charts.py` — gráficos SVG (sin dependencias).
- `assets/read_pdf.py` — texto de un PDF con marcadores de página (requiere `pymupdf`).
- `assets/read_xlsx.py` — vuelca un `.xlsx` a texto (sin dependencias).
- `assets/styles.css` — hoja de estilo del informe.
- `examples/thesis.example.json` — ejemplo mínimo válido.
