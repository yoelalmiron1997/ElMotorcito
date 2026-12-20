# Estado — Arquitecto

Tope: 60 líneas. Lo cerrado se borra (queda en git y en el diseño).

## Vigente
- **#75, pantallas App-first — Etapa 1 (App Shell, Explorar y Mis Colecciones):** diseño entregado en
  `docs/disenos/075-pantallas-app-first-etapa-1.md`. Seis PR (olas: 1 y 2 · 3 · 4 · 5 · 6).
  - PR 1 y PR 2: `opus`. PR 3, PR 4 y PR 5: `sonnet`. PR 6 (docs): `haiku`.
  - Espera al dueño (no frena PR 1–PR 3; P1 necesaria para cerrar PR 4): P1 (sello animado `IDV-015`/`IDV-017`),
    P2 (enlace Makes en Etapa 1), P3 (colección en `logo.html`).
- **#44, marca en las páginas:** diseño entregado en `docs/disenos/044-marca-en-las-paginas.md`. Siete PR (más
  uno opcional) sobre la rama `integracion/44-marca`, que corta la Coordinadora; un solo PR final a
  `Mantra-Development`. Olas: 1 y 2 · 3 y 4 · 5 y 6 · 7.
- Espera al dueño en #44, sin frenar: P1 (esquinas cortadas), P2 (imágenes de perfil en lima), P3 (nombre
  `Eden3D-` de los archivos de macetas).

## Para las dudas de los obreros
- #75 Tailwind: v3.4.17 sin preflight ni CDN, tokens cerrados de `web/tokens.css`, salida en `_site/tailwind.css`.
  No usar modificadores `/NN` sobre `var(--color-*)`; usar `color-mix()` en `tools/tailwind/input.css`.
- #75 Datos reales: `colecciones.html` muestra `n / 45` (9 herramientas con colección; `logo.js` no tiene hoy).
  Cupo diario por herramienta vía `cuposDeHoy()` sobre RLS existente de `public.descargas`.
- #44 Mapa de colores y excepciones: 3.1 y 3.4 del diseño. Si falta un color, se agrega ahí antes de programarlo.
- #39 y #40 esperan a que #44 entre: tocan los mismos archivos.
