# Screener LXIA

Buscador de acciones por criterios financieros con datos en vivo de Yahoo Finance.
Proyecto pensado para aprender: un backend pequeño y una sola página, sin base de datos, sin compilar nada.

## Arranque

```
pip install yfinance fastapi uvicorn
```

Después, **doble clic en `iniciar.bat`** (o `python app.py` en una terminal). Se abre solo el navegador en http://127.0.0.1:8000. Deja la ventana negra abierta mientras uses la web.

Ojo: `index.html` no sirve abrirlo con doble clic. La página necesita que `app.py` esté corriendo, porque es él quien habla con Yahoo.

## Archivos

| Archivo | Qué es |
|---|---|
| `explorar_campos.py` | Script que pregunta a yfinance qué campos existen de verdad. Su salida está en `salida_explorar.txt`. Todos los nombres usados en `app.py` salen de ahí. |
| `app.py` | Backend FastAPI. Catálogo de filtros, traducción a `EquityQuery`, enriquecimiento con `.info` y estados financieros, cálculo de ROIC / FCF yield / crecimientos a 3 años. |
| `iniciar.bat` | Doble clic y arranca todo (Windows). |
| `index.html` | La página, estilo prensa financiera: panel de criterios a la izquierda, tarjetas con mín/máx, tabla con pestañas. HTML, CSS y JavaScript en un solo archivo. |
| `index_simple.html` | La primera versión de la página, más corta, por si quieres leer la idea sin adornos. Para usarla, renómbrala a `index.html`. |

## Cómo se usa la página

- **Universo**: región, bolsa, sector e industria son desplegables con casillas; puedes marcar varios a la vez (por ejemplo España y Chile, o tres industrias). Las bolsas dependen de los países marcados y las industrias de los sectores marcados.
- **Añadir criterio**: pulsa un criterio del panel izquierdo y aparece como tarjeta con mínimo y máximo. Una tarjeta sin valores no filtra. Los marcados como "avanzado" activan solos la casilla de métricas avanzadas.
- **Resultados**: las pestañas cambian las columnas (Resumen, Valoración, Rentabilidad, Dividendo y caja, Crecimiento, Deuda y riesgo). Se ordena pulsando una cabecera y el ticker enlaza a su ficha en Yahoo.
- **Búsquedas predefinidas**: "Cerca de mínimos de 52 semanas", "Valor clásico" y "Calidad y poca deuda" rellenan los criterios y buscan con un clic. Están definidas al principio del JavaScript de `index.html`, por si quieres añadir las tuyas.
- **Rango de 52 semanas**: la distancia al mínimo y al máximo anual y la posición en el rango se calculan con el precio y los extremos que trae cada fila de Yahoo. Yahoo no filtra por ellas en su servidor, así que se aplican sobre las candidatas traídas: sube "Traer candidatas" a 500 o acota con región, sector u otros filtros para no quedarte solo con las mayores empresas.
- Tu selección se guarda en el navegador y reaparece al volver a abrir la página.

## Cómo funciona una búsqueda

1. **Etapa 1, en Yahoo.** Los filtros de los grupos Valoración, Rentabilidad, Dividendo, Crecimiento 1 año, Deuda y Tamaño se envían al screener del servidor de Yahoo, que filtra entre todas las acciones del mundo y devuelve las candidatas ordenadas por capitalización (máximo 250 por página, la app pagina hasta el número que elijas).
2. **Etapa 2, en Python.** Por cada candidata se pide `Ticker.info` (en paralelo, 8 hilos) para sacar ROE, márgenes, FCF, EV, etc. Con eso se calculan FCF yield, P/FCF y EV/FCF. Si marcas **Métricas avanzadas** se descargan además los estados financieros anuales y se calculan ROIC, crecimiento de EBIT a 1 año y crecimientos anualizados a 3 años de ventas, EBIT y FCF. Los filtros del grupo "Métricas calculadas" se aplican en esta etapa.

Los resultados se guardan en memoria 30 minutos para que repetir una búsqueda sea instantáneo.

## Unidades

- Porcentajes se escriben tal cual: `15` significa 15 %.
- Capitalización y FCF absoluto van en **millones de dólares**.
- Múltiplos (PER, EV/EBITDA, P/FCF) son números sin unidad.

## Limitaciones conocidas de los datos de Yahoo

- "Región" es donde cotiza el título, no donde está la empresa. En EE. UU. entran ADRs y OTC; usa el filtro **Bolsa** (Nasdaq, NYSE) para excluirlos.
- En algunas bolsas (Santiago, por ejemplo) Yahoo etiqueta ETFs como acciones. Un filtro de ROE o margen mínimo los elimina, porque no tienen fundamentales.
- En ADRs la caja viene en la moneda de origen y la capitalización en dólares. Cuando no coinciden, la app deja en blanco FCF yield, P/FCF y EV/FCF en vez de mostrar un número absurdo.
- Yahoo a veces tiene datos erróneos tras splits o cambios contables. Comprueba siempre antes de invertir.
