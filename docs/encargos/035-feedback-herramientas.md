# Encargo: Feedback con Banda, Llaveros y Medallas

Fecha: 2026-12-13 · Pedido por: dueño del producto (issue #35) · Estado: en curso
Idea de origen: issue #35 de yoelalmiron1997/ElMotorcito

## Cómo está hoy (medido)
`web/feedback.js` (`HERRAMIENTAS`) ofrece General, Macetas, Mate, Sopa de letras, Topper, Chapitas,
Trofeos y Llavero desde tu logo. Faltan `banda`, `llaveros` y `medallas`, que sí están publicados en
`web/herramientas.js`. Los dos `check (herramienta in (...))` de `public.feedback` en
`supabase/esquema.sql` tienen la misma lista corta, así que la base rechazaría esas etiquetas.
`herramientaDeLaPagina()` preselecciona por nombre de archivo, así que alcanza con tener la clave.

## Decisiones del dueño
- D1: La lista del feedback y la de la base se completan con los tres generadores faltantes; nada más.

## Propuesta por etapas
Una sola etapa: sumar las tres herramientas en la web y en los dos check del esquema, y reforzar el
test para que el próximo generador que se publique sin sumarse al feedback haga fallar el gate.

## Criterios de aceptación
- **CA1.** Dado un usuario con sesión en banda, llaveros o medallas, cuando abre el feedback, entonces
  la herramienta viene preseleccionada y lo que publica queda etiquetado con ese nombre (CUE-016).
- **CA2.** Dado el repo, entonces la lista de `web/feedback.js`, los dos check de `supabase/esquema.sql`
  y los generadores de `web/herramientas.js` (más `general`) son el mismo conjunto (CUE-015).
- **CA3.** Dada una base existente, cuando se vuelve a correr `supabase/esquema.sql`, entonces la
  restricción `feedback_herramienta_check` se reemplaza (drop if exists + add) y no se pierden datos.

## Fuera de alcance
Otros cambios de `web/`, la marca, dependencias. No se corre SQL contra ninguna base real desde el PR.

## A definir por arquitectura
Nada abierto. Riesgo operativo: hasta que se vuelva a correr `supabase/esquema.sql` en Supabase, la
base sigue con la lista vieja y rechaza el feedback de las tres herramientas nuevas.
