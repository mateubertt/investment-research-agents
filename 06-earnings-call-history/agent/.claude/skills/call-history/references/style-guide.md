# Guía de estilo: cómo se escribe cada call

El lector es un analista de inversión que quiere **leer de verdad lo que dijo el management**, no un resumen
telegráfico. Lo que se pide es texto corrido, en párrafos, fiel al transcript, y con la interpretación separada.

## Dos voces que no se mezclan

1. **La voz del management** (prepared remarks, respuestas del Q&A, puntos clave, titular de la call): reproduce lo que
   dijeron. Sin adjetivos propios, sin "sorprendentemente", sin "como era de esperar", sin juicios de valor. Si el
   management fue optimista, el texto lo muestra con sus palabras, no lo dice el redactor.
2. **La voz del analista** (recuadro "Lectura del analista" y Parte 1 "Evolución del discurso"): aquí sí se interpreta
   (tono, evasivas, dicho frente a cumplido, qué vigilar). Nunca fuera de esos dos sitios.

## Párrafos

- Párrafos de **90 a 180 palabras**. Ni listas de una línea ni bloques de media página.
- Cada párrafo desarrolla una idea: qué dijeron, con qué cifra, con qué matiz, y qué frase lo resume.
- Se escribe en tercera persona y pasado o presente histórico: "Khosrowshahi explicó que...", "el CFO insistió en...".
  Se nombra a quien habla (apellido o cargo); el lector debe saber en todo momento quién dice qué.
- Dentro de cada tema se respeta el orden del argumento del directivo: primero lo que dijo primero.

## Citas en inglés

- Las frases que marcan la call se citan en el inglés original, entre comillas dobles, integradas en el párrafo en
  español: ... el CEO lo resumió así: "our fourth consecutive quarter above 20 % growth".
- Citas de hasta ~25 palabras, dentro del párrafo. Si una cita más larga es imprescindible (una definición de guidance,
  una respuesta que conviene leer entera), se pone como bloque con `> ` en su propia línea.
- Una cita debe ser literal. Si no es literal, no lleva comillas: se parafrasea.
- Objetivo orientativo: en una call `full`, 1-2 citas por bloque de prepared remarks y 1 por respuesta relevante del Q&A;
  en `medium`, 1 cita por bloque y solo en las respuestas que lo merezcan. No hay que forzarlas.

## Cifras

- Formato español: 58.000 mn (no 58,000 million), 22 %, 1,8 pp, 10.000 mn de FCF. Se mantienen las unidades que usó
  el management (gross bookings, EBITDA ajustado, trips, MAPCs...). Los términos financieros van en inglés.
- Solo cifras que aparecen en el transcript. Si el management dio un rango ("22 % to 24 %"), se reproduce el rango.
  Nunca se completa con datos de la nota de prensa ni de memoria.
- Cuando el management compara con el trimestre anterior o con su guidance previo, se recoge esa comparación tal como
  la hizo; el contraste con lo que **realmente** dijeron en la call anterior va al recuadro del analista, no aquí.

## Prepared remarks

- Un bloque por tema, en el orden en que se trataron. El `topic` es una etiqueta corta (2-6 palabras): "Demanda y
  audiencia", "Márgenes y leverage operativo", "Guidance 4T", "Vehículos autónomos", "Capital allocation".
- El CEO suele hablar de estrategia y narrativa; el CFO de cifras y guidance. Ambos se reproducen. Si la compañía
  publica los prepared remarks por escrito y la call empieza casi directamente en Q&A, se dice en una línea y se
  resume lo poco que dijeron en voz alta.
- Las frases de cortesía, los disclaimers y la presentación de IR no se resumen.

## Q&A

- Orden real. Para cada pregunta: analista y firma (si el transcript la da), la pregunta parafraseada con fidelidad
  (1-3 frases; si tenía dos partes, las dos), quién respondió y la respuesta en párrafo(s).
- Una respuesta "no respondida" también se reproduce: "Khosrowshahi no dio la cifra y remitió al Investor Day". Eso
  es información. Luego, en el recuadro, se señala como evasiva si procede.
- Las preguntas repetidas o de detalle menor se agrupan en `qa_other` en una línea cada una: "Mark Mahaney (Evercore)
  volvió sobre el ritmo de buybacks; respuesta sin novedades frente a la pregunta anterior."
- Criterio de relevancia: contenido nuevo (cifra, matiz, cambio de guidance, tema que no estaba en los prepared
  remarks, tensión entre analista y management) > repetición.

## Recuadro "Lectura del analista"

- **Tono**: cómo sonó el management y respecto a qué (las calls anteriores, el consenso, el tono habitual de ese CEO).
  Palabras que repiten, adjetivos nuevos, cambios de énfasis. 1-2 párrafos.
- **Evasivas y temas esquivados**: preguntas concretas con respuesta genérica, cifras que no quisieron dar, temas
  esperables que no aparecieron. Se nombra la pregunta y el analista. 1-2 párrafos o lista.
- **Dicho frente a cumplido**: lo rellena el subagente de evolución (ve todas las calls). El subagente de call solo
  deja los `commitments` bien registrados.
- **Qué vigilar en la siguiente call**: 3-5 puntos concretos y verificables ("si reiteran el rango de 22-24 % de
  crecimiento de GB para el 4T", "si dan por fin una cifra de inversión en AV").

## Lo que no se hace

- No se inventan cifras, nombres de analistas ni firmas. Si el transcript no da la firma: `"firm": "n.d."`.
- No se traduce la jerga financiera al español forzado: guidance, buybacks, FCF, EBITDA ajustado, take rate se quedan.
- No se copia el transcript: se resume en párrafos propios con citas puntuales.
- No se dejan frases en inglés fuera de las comillas: el texto es español.
- No se rellena un campo con "n.d." para cumplir el esquema si en realidad hay contenido en el transcript.
