# Encargo: Pantallas App-first — Etapa 2 (Makes + Feedback global y Tablero de Calidad)

Fecha: 2026-12-21 · Pedido por: dueño del producto · Estado: en diseño
Idea de origen: `docs/ideas/2026-12-20-pantallas-app-first.md` · Issue: #75 (depende de Etapa 1, ya integrada en `307c107`)

## Cómo está hoy (medido en `Mantra-Development` @ `307c107`)
- **App Shell (`web/shell.js`)**: ya montado en `web/index.html` (Explorar) y `web/colecciones.html` (Mis Colecciones), con soporte i18n ES/EN (`web/i18n.js`), Tailwind v3 compilado (`tools/tailwind/input.css` → `_site/tailwind.css`) y `ocultarMakes` implícito por D6 (todavía no hay ruta `makes.html` en el menú).
- **Makes (`web/makes.js`, `supabase/esquema.sql`)**: funciona debajo del visor de cada uno de los 10 generadores (`datos.listar(h)` filtra por `.eq("herramienta", h)`), con fotos sin EXIF (`prepararFoto`), impresora, estrellas, likes/dislikes, denuncias y comentarios. No existe una página global `web/makes.html`.
- **Feedback (`web/feedback.js`, `supabase/esquema.sql`)**: funciona como modal global (`datos.listar()` trae hasta 150 ítems de todas las herramientas, con votos `Me sumo` y respuestas), abierto desde `btn-feedback` en el topbar del Shell.
- **Tablero de Calidad (`web/calidad/index.html`, `web/calidad/calidad.js`, `web/calidad/calidad.css`)**: página ya existente bajo subcarpeta `calidad/`, protegida por `.solo-admin` y `a.perms.admin` (`CUE-005`), con su propia cabecera `<header class="top">` en vez del App Shell. Lee `data.json` generado en CI por `tools/spec_matrix.py`.
- **Guardas (`tests/motor/test_paginas_marca.py`, `test_cuentas.py`, `tests/web/test_contraste_paginas.py`, `test_esquinas.py`)**: verifican 15 páginas hoy (`index.html`, `colecciones.html`, 10 generadores, `admin.html`, `licencia.html`, `calidad/index.html`).

## Decisiones del dueño (heredadas de Etapa 1 + confirmación de Etapa 2)
- **D3:** Etapa 2 cubre **Makes de la comunidad + Feedback global** y **Tablero de Calidad** dentro del App Shell.
- **D4:** Usar datos reales de hoy (`makes`, `feedback`, `data.json`), manteniendo `Calidad` **solo para administradores** (`CUE-005`).
- **D6 (actualización al cerrar Etapa 1):** Al existir `makes.html` en Etapa 2, se habilita el enlace «Makes de la comunidad» en el rail, drawer y barra inferior móvil de `web/shell.js`.
- **D8 (`makes.html`):** Solo fotos (`makes`) + rail de Feedback e Ideas (`feedback`), manteniendo los comentarios sin foto dentro de cada generador.
- **D9 (RLS de Feedback):** Mantener lectura de `feedback` solo para cuentas con sesión según las reglas actuales de `supabase/esquema.sql`.

## Propuesta por etapas (Etapa 2)
1. **Soporte de rutas en `web/shell.js` + datos globales en `web/makes.js`:** permitir montar `shell.js` desde subcarpetas (`calidad/`), habilitar el ítem «Makes de la comunidad» (`makes.html`) en la navegación, y exponer `datos.listarTodos()` en `web/makes.js` (sin tocar `supabase/esquema.sql`).
2. **Makes de la comunidad + Feedback (`web/makes.html`):** feed global de fotos reales filtrable por herramienta/impresora/orden, nota técnica de privacidad (`EXIF/GPS borrado · máx 5/día`), botón `+ Subir mi Make` (eligiendo herramienta) y rail derecho de **Feedback e Ideas** conectado a `web/feedback.js` (`Me sumo`, estado y publicación).
3. **Tablero de Calidad (`web/calidad/index.html`, `calidad.js`, `calidad.css`):** migrar al App Shell compartido y Tailwind manteniendo todos los `data-testid` existentes (`q-denegado`, `q-main`, `q-run`, `q-gate`, `q-historial`, `q-matriz`, `q-tests`, `spec-*`), el gráfico de cobertura, filtros, tabla de tests y control `solo-admin` (`CUE-005`).
4. **Docs y novedades:** actualizar `README.md`, `PRODUCT.md` y estado de #75.

## Criterios de aceptación
- **CA1.** Dada cualquier página con App Shell (`index.html`, `colecciones.html`, `makes.html`, `calidad/index.html`), cuando se navega desde desktop (`>= 768px`) o mobile (`390px`), entonces «Makes de la comunidad» lleva a `makes.html` con estado activo, sin desbordes ni controles `< 44 px` en mobile.
- **CA2.** Dada `makes.html`, cuando carga el feed (real o con `__EDEN_MAKES_MOCK` / `__EDEN_FEEDBACK_MOCK`), entonces muestra Makes de todas las herramientas con filtro por herramienta/orden, enlace directo al generador origen, y el rail/panel de Feedback e Ideas con voto interactivo y publicación (si tiene sesión).
- **CA3.** Dada `makes.html`, cuando un usuario con sesión pulsa `+ Subir mi Make`, entonces puede elegir la herramienta y subir una foto con la misma validación sin EXIF y tope de 5/día que en los generadores.
- **CA4.** Dada `calidad/index.html`, cuando entra un no-admin (con cuentas configuradas), entonces ve `q-denegado` (`CUE-005`) dentro del App Shell; cuando entra un admin (o sin cuentas), ve KPIs, historial de cobertura, matriz de trazabilidad, tests y problemas usando los mismos `data-testid` y sin regresiones en `test_web.py` / `test_cuentas.py`.
- **CA5.** Dadas `makes.html` y `calidad/index.html` en ambos temas (`light` y `dark`) e idiomas (`es` y `en`), entonces cumplen contraste AA, i18n (`WEB-037`) y todas las guardas de marca (`test_guardas_marca.py`, `test_esquinas_marca.py`, `test_paginas_marca.py`, `test_contraste_paginas.py`, `test_esquinas.py`).

Cada criterio termina en una spec (`specs/*.yml`) y al menos un test.

## Fuera de alcance
- Modificar `supabase/esquema.sql` o abrir `Calidad` a usuarios no-admin (D4).
- Rediseñar los 10 estudios 3D para que usen el App Shell lateral (siguen con su barra de estudio).
- Etapa 2 no cambia la geometría ni los motores Python (`engine/`).

## A definir por arquitectura
- Cómo resuelve `web/shell.js` las rutas relativas cuando se monta desde `calidad/index.html` (`../`) sin romper las páginas en raíz (`./`).
- Qué `data-testid` nuevos usa `makes.html` y cómo se conservan los `data-testid` de `calidad/index.html` (`q-*`, `spec-*`) y `test_cuentas.py`.
- Cómo se integra la subida de Make desde `makes.html` reutilizando `web/makes.js` sin duplicar lógica ni HEX/radios fuera de `tokens.css`.
- Partición en PRs chicos, specs nuevas/actualizadas y orden de integración contra `Mantra-Development`.
