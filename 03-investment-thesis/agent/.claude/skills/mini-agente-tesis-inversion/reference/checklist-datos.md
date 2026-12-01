# Checklist de inputs de mercado a pedir al gestor

Los inputs varían según lo que el gestor haya subido a `./informes/<empresa>/`.
Antes de pedir nada, revisa los documentos y marca qué ya tienes. Pide solo lo
que falte. Presenta la petición como una lista corta y numerada.

## Imprescindibles (sin esto no se puede valorar)
1. **Precio actual de la acción** y fecha/hora de referencia.
2. **Nº de acciones diluidas** en circulación (y autocartera si aplica).
3. **Deuda neta y caja** del último cierre — solo si no están en los informes.
4. **Divisa de cotización** y, si difiere de la de reporte, el **tipo de cambio**
   a usar (o autorización para tomar el spot con fuente y fecha).

## Muy recomendables (si faltan, se acota el análisis y se marca gap)
5. **Múltiplos de los peers** (EV/EBIT, EV/EBITDA, P/E, EV/FCF) o autorización
   para que el agente los busque con acceso a datos de mercado.
6. **Consenso de analistas**: ingresos, EBIT, BPA y FCF estimados para los
   próximos 2-3 años.
7. **Guidance de la compañía** más reciente (si es posterior al último informe
   anual): resultados trimestrales, capital markets day, profit warnings.
8. **Lista de peers** que el gestor considera relevante (el agente propone la
   suya igualmente y se contrastan).

## Opcionales (mejoran el contexto)
9. Rating de crédito y spread de la deuda / YTM de los bonos.
10. Estructura accionarial actual (free float, principales accionistas, pactos).
11. Parámetros macro que el gestor quiera fijar: tipo libre de riesgo, prima de
    riesgo de mercado (ERP), inflación de largo plazo. Si no los fija, el agente
    los estima y los justifica.
12. Cualquier hecho relevante posterior al cierre (litigios, M&A, ampliaciones,
    cambios en el consejo).
13. Restricciones de la sociedad aplicables a este caso (exclusiones sectoriales,
    límites de concentración) — para contextualizar, no para emitir veredicto.

## Nota
Si el gestor no puede aportar un input recomendable y no hay acceso a datos de
mercado en vivo, **no se inventa**: se registra en `gaps[]` con su impacto y se
sigue adelante con la valoración apoyada en lo disponible.
