# Noticiario LXIA

Informe diario en PDF con las noticias de las 11 posiciones de la cartera y de 3 competidores
cotizados de cada una. Lo genera una rutina programada de Claude Code (en la nube de Anthropic, con
la suscripción Max) de lunes a viernes a las 8:05 (hora de Chile), y cubre todo lo publicado desde el informe anterior: el lunes recoge el fin de semana y, tras un
festivo de Chile o de la bolsa de EE.UU., el día festivo.

Los informes quedan en [informes/](informes/), en una carpeta por mes (`informes/2026-10/`), y se descargan a este PC al iniciar sesión.

## Cómo funciona

1. **Recolección** (`noticiario/recolectar.py`): lee unas 250 fuentes en paralelo: reguladores
   (SEC, ASX, AFM, RNS de Londres), notas de prensa de las empresas, prensa general, chilena y
   sectorial, y agregadores (Google News, Yahoo Finance, Seeking Alpha). Marca como ruido los
   anuncios de bufetes, los comunicados de rutina y los titulares generados automáticamente.
2. **Preparación** (`noticiario/preparar.py`): deja en `entrada.md` un listado numerado de titulares
   útiles, con precios, analistas y eventos.
3. **Selección con Claude** ([prompts/redactar.md](prompts/redactar.md)): elige y resume en español
   las noticias relevantes citándolas por número.
4. **PDF** (`noticiario/pdf.py`): titulares, enlaces, medios y muros de pago salen siempre de los
   datos, nunca de lo que escribe Claude. Si Claude falla, el PDF sale igual con un aviso.
5. **Cierre** (`noticiario/rutina.py cerrar`): solo si todo fue bien avanza el estado
   ([estado/](estado/)), así que un fallo nunca hace perder noticias.

## Configuración

- [config/portfolio.example.yaml](config/portfolio.example.yaml) (copiar a `portfolio.yaml`): posiciones, competidores y cómo buscarlos en prensa.
- [config/fuentes.yaml](config/fuentes.yaml): base de datos de fuentes con su nivel de fiabilidad,
  estado (ok, frágil, bloqueado), muros de pago y huecos de cobertura conocidos.

## Probarlo en local

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m noticiario.recolectar --horas 24   # datos/AAAA-MM-DD/bruto.json
.venv\Scripts\python -m noticiario.preparar               # entrada.md para Claude
.venv\Scripts\python -m noticiario.pdf                    # informes/AAAA-MM/AAAA-MM-DD.pdf
```

Sin `informe.json` el PDF muestra los titulares sin resumir.

## La rutina diaria

Rutina "Noticiario LXIA" en claude.ai/code/routines
(entorno de la nube "Noticiario LXIA", modelo Sonnet 5.5):

- Para generar un informe a mano (por ejemplo, para regenerar el de hoy): en la rutina, **Ejecutar
  ahora** con el texto `forzar`. Sin ese texto, la ejecución manual respeta el calendario.

- Se lanza a las 11:05 y a las 12:05 UTC de lunes a viernes. Chile cambia de horario, así que una
  de las dos cae a las 8:05; `python -m noticiario.rutina toca` hace que la otra termine sin hacer
  nada, igual que en festivos.
- Cada ejecución clona este repositorio, ejecuta recolectar → preparar → redacción con Claude →
  pdf, y termina con [scripts/publicar.sh](scripts/publicar.sh), que cierra el informe y sube a `main`
  el PDF y el estado. La rutina no debe usar `git config`: pide un permiso que nadie puede dar y la
  ejecución se queda esperando sin publicar (pasó del 4 al 9 de noviembre de 2026).
- El entorno de la nube necesita acceso a internet **completo** (Full): el acceso por defecto solo
  permite gestores de paquetes y GitHub, y el recolector consulta unos 250 sitios.
- En Windows, la tarea programada "Noticiario LXIA" ejecuta [scripts/sincronizar.ps1](scripts/sincronizar.ps1)
  al iniciar sesión y a diario a las 9:00 para traer los PDF nuevos a [informes/](informes/).
