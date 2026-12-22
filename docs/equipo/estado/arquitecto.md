# Estado — Arquitecto

Tope: 60 líneas. Lo cerrado se borra (queda en git y en el diseño).

## Vigente
- **#75, pantallas App-first — Etapa 2 (Makes + Feedback global y Tablero de Calidad):** diseño entregado en
  `docs/disenos/075-pantallas-app-first-etapa-2.md` (base `Mantra-Development` @ `307c107`).
  - Siete PR (olas: 1 y 2 · 3 · 4 · 5 y 6 · 7).
  - PR 1 y PR 2: `opus`. PR 3, PR 4, PR 5 y PR 6: `sonnet`. PR 7 (docs): `haiku`.
  - No abrir promoción a `main` entre PR 3 y PR 4 (enlace `makes.html`).
  - Preguntas no bloqueantes al dueño: P1 (comentarios sin foto solo en generadores), P2 (mantener RLS de `feedback` solo `authenticated`).
- **#44, marca en las páginas:** diseño entregado en `docs/disenos/044-marca-en-las-paginas.md`. Siete PR (más
  uno opcional) sobre la rama `integracion/44-marca`, que corta la Coordinadora; un solo PR final a
  `Mantra-Development`. Olas: 1 y 2 · 3 y 4 · 5 y 6 · 7.
- Espera al dueño en #44, sin frenar: P1 (esquinas cortadas), P2 (imágenes de perfil en lima), P3 (nombre
  `Eden3D-` de los archivos de macetas).

## Para las dudas de los obreros
- #75 Etapa 2 — `shell.js` en subcarpetas: usar prefijo relativo automático (`BASE_AUTO`: `""` en raíz, `"../"` en
  `calidad/`) para preservar `href="logo.html"` en `test_portada_catalogo.py:115`. Reescribir `licencia.html` en
  `#modal-planes`/`#modal-ayuda` después de `applyI18n`.
- #75 Etapa 2 — RLS real: `public.makes` permite `SELECT` a `anon` y `authenticated`; `public.feedback*` solo a
  `authenticated`. No consultar `feedback` sin sesión ni inventar filtros AMS/PETG o estados `En progreso`/`Planeado`.
- #75 Etapa 2 — `makes.html` es la 16.ª página en guardas (sumar también `colecciones.html` faltante en `test_web.py:1088`).
  Controles táctiles `>= 44 px` en `390×844` y `scrollWidth <= clientWidth` en `390/768/1280/1360`.
- #75 Etapa 2 — `calidad/` usa `../tailwind.css`, entrada única en `calidad.js` (sin script inline), `#q-main` y
  `#q-denegado` ambos `hidden` inicial, y no fetchea `data.json` si `!ok`. Conserva los 6 KPIs reales y `q-*`/`spec-*`.
- #75 Tailwind: v3.4.17 sin preflight ni CDN, tokens cerrados de `web/tokens.css`, salida en `_site/tailwind.css`.
  No usar modificadores `/NN` sobre `var(--color-*)`; usar `color-mix()` en `tools/tailwind/input.css`.
- #44 Mapa de colores y excepciones: 3.1 y 3.4 del diseño. Si falta un color, se agrega ahí antes de programarlo.
- #40 espera a que #44 entre si tocan los mismos archivos.
