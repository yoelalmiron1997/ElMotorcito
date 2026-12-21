# Idea: Pantallas nuevas App-first (Issue #75)

Fecha: 2026-12-20 · Origen: `../Proposals/FRONTEND_HANDOFF.md` y Issue #75

## Cómo está hoy (medido en `Mantra-Development`)
- **Stack (`package.json`, `tools/build_site.py`)**: HTML/CSS/módulos ES sin framework ni Tailwind. Las dependencias de build son `@supabase/supabase-js`, `jspdf`, `pyodide` y `three`. Los tokens de diseño viven en `web/tokens.css` (`[data-theme="light"]` y `[data-theme="dark"]`).
- **Portada y catálogo (`web/index.html`, `web/home.js`, `web/home.css`, `web/herramientas.js`)**: barra superior clásica (`<header class="tb-nav">`), hero de marketing (`"Creá en 3D sin saber diseñar."`), catálogo de 10 herramientas con buscador (`web/buscador.js`) y filtros por necesidad (`NECESIDADES`), más secciones "Cómo funciona", "Hechas para imprimir", "Gratis o Premium" y "Ayuda".
- **Colecciones (`web/colecciones.js`, `web/planes.js`, `supabase/esquema.sql`)**: existen en Supabase (tabla `disenos`, hasta 5 por herramienta para Pro/Admin) y como modal dentro de cada generador (`montarColecciones`), sin página propia.
- **Makes y Feedback (`web/makes.js`, `web/feedback.js`, `supabase/esquema.sql`)**: `makes.js` vive debajo del visor de cada generador (sin feed global). `feedback.js` vive como modal compartido desde un botón en las páginas.
- **Calidad (`web/calidad/index.html`, `web/calidad/calidad.js`)**: tablero ya existente, restringido a `solo-admin` (`a.perms.admin`), leyendo `data.json` generado por `tools/spec_matrix.py`.
- **Cupos y recientes**: el cupo diario en `supabase/esquema.sql` (`cupo_descarga`, `registrar_descarga`) es **5 descargas por día por herramienta**, no global. `web/historial.js` guarda el historial local por herramienta.

## Qué se propone
Adoptar la arquitectura *App-first* de `../Proposals/FRONTEND_HANDOFF.md` sobre los 10 generadores y datos reales del proyecto, en dos etapas:
- **Etapa 1**: App Shell compartido (menú lateral en escritorio, barra superior con buscador `⌘K`, selector de impresora local, toggle de tema y barra inferior móvil) + **Explorar** (nueva portada como catálogo directo) + **Mis Colecciones** (vista unificada de `disenos`).
- **Etapa 2**: **Makes de la comunidad + Feedback** (feed global) y **Tablero de Calidad** adaptado al App Shell.

## Decisiones del dueño (2026-12-20)
- **D1 (Portada actual):** Explorar directo como portada (*App-first*), moviendo Planes y Ayuda a vistas/modales secundarios.
- **D2 (Tailwind):** Sumar Tailwind compilado en el build (implica nueva dependencia; el Arquitecto define la integración y su convivencia con `tokens.css` y las guardas de marca).
- **D3 (Etapas):** Etapa 1 = App Shell + Explorar + Mis Colecciones; Etapa 2 = Makes + Feedback global y Tablero de Calidad.
- **D4 (Datos reales vs maquetas):** Usar los datos reales de hoy (cupo por herramienta, `disenos`/`makes`/`feedback` de Supabase, Calidad solo admin) y dejar selector de impresora y recientes en `localStorage`.
- **D5 (Sello animado 3D):** Retirarlo de la portada y marcar `IDV-015` / `IDV-017` como `obsoleta`.
- **D6 (Enlace «Makes de la comunidad» en Etapa 1):** No mostrarlo en el menú hasta Etapa 2 (sin ítems deshabilitados ni rotos).
- **D7 (Colección en `logo.html`):** Dejarlo fuera de Etapa 1 (mostrar tope real `n / 45` en Mis Colecciones) y abrir un encargo propio.
- **D8 (`makes.html` Etapa 2):** Solo fotos (`makes`) + rail de Feedback e Ideas (`feedback`), manteniendo los comentarios sin foto dentro de cada generador.
- **D9 (RLS de Feedback en `makes.html`):** Mantener lectura de `feedback` solo para cuentas con sesión según las reglas actuales de `supabase/esquema.sql`.
