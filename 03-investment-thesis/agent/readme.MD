# Mini agente de tesis de inversión

Agente para Claude Code que redacta **tesis de inversión** en PDF (estilo research
institucional, 5-10 páginas) a partir de los informes anuales de una empresa, para
la sociedad de inversión familiar. Filosofía **value-quality** (Buffett, Lynch,
Greenblatt, Burry).

## Cómo se usa

1. Crea la carpeta de la empresa y deja dentro los informes anuales (5-10
   ejercicios). Acepta PDF (nativo o escaneado), Excel, CSV, HTML:

   ```
   informes/<empresa>/
   ```

2. En Claude Code, invoca el skill:

   ```
   /mini-agente-tesis-inversion
   ```

   o pídelo en lenguaje natural: *"hazme una tesis de inversión de <empresa>"*.

3. El agente:
   - lista los documentos que ha encontrado y te pide los **datos de mercado**
     que falten (precio, acciones, deuda neta, múltiplos de peers, consenso…);
   - extrae la serie financiera de 5-10 años **con cita de página** en cada dato;
   - propone los **peers** y la valoración por múltiplos/comparables + DCF
     (cuando hay datos suficientes) + escenarios bear/base/bull;
   - asigna **Calidad del negocio (A-D)** y **Convicción (Alta/Media/Baja)** y
     calcula el **margen de seguridad** — sin veredicto compra/vende;
   - genera el PDF.

4. Salida, versionada y archivada:

   ```
   tesis/<empresa>/<AAAA-MM-DD>/
     thesis.json     (datos estructurados de la tesis)
     report.html
     report.pdf
   ```

   Las actualizaciones de una tesis previa crean una carpeta nueva con la fecha
   de hoy y una sección *What changed*; nunca se sobrescribe lo anterior.

## Contenido del PDF

1. **Executive summary** — tesis, rating, valor intrínseco, football field, data gaps.
2. **Business model, moat y management** — cómo gana dinero, ventaja competitiva,
   asignación de capital, gobierno.
3. **Historical financials y valoración** — serie 5-10 años, ROIC vs WACC, FCF,
   deuda, comparables, múltiplos, DCF, sensibilidad, escenarios.
4. **Risks, catalysts y monitoring KPIs** — red flags, qué rompe la tesis, qué
   vigilar cada trimestre.

Idioma del PDF: **inglés**. Divisa de valoración: **USD**.

## Requisitos

- Python 3 (usa solo librería estándar).
- Google Chrome o Microsoft Edge (para HTML→PDF). No hace falta instalar nada más.

## Estructura del repo

```
.claude/skills/mini-agente-tesis-inversion/
  SKILL.md                     instrucciones del agente
  reference/                   metodología, estructura del informe, checklist de datos
  assets/                      build_report.py, charts.py, read_xlsx.py, plantilla, esquema
  examples/thesis.example.json ejemplo completo
informes/<empresa>/            entrada: informes anuales
tesis/<empresa>/<fecha>/        salida: PDF + datos
```

En `tesis/uber-technologies/2026-09-02/` está la primera tesis real (Uber
Technologies). El skill incluye además un ejemplo de datos ficticio en
`.claude/skills/mini-agente-tesis-inversion/examples/thesis.example.json`.

## Regenerar un PDF a mano

```
python .claude/skills/mini-agente-tesis-inversion/assets/build_report.py \
  tesis/<empresa>/<fecha>/thesis.json
```
