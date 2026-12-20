# Encargo: Pantallas App-first — Etapa 1 (App Shell, Explorar y Mis Colecciones)

Fecha: 2026-12-20 · Pedido por: dueño del producto · Estado: en diseño
Idea de origen: `docs/ideas/2026-12-20-pantallas-app-first.md` · Issue: #75

## Cómo está hoy (medido en `Mantra-Development`)
- `web/index.html` + `web/home.js` + `web/home.css` renderizan una landing con hero, catálogo de 10 herramientas (`web/herramientas.js`), secciones informativas ("Cómo funciona", "Beneficios", "Planes", "Ayuda") y barra superior (`<header class="tb-nav">`).
- `web/colecciones.js` + `web/planes.js` implementan "Mi colección" como modal por herramienta contra la tabla `disenos` de `supabase/esquema.sql` (máx. 5 por herramienta en Pro/Admin). No existe una vista unificada `web/colecciones.html`.
- `package.json` no incluye Tailwind; todo el CSS usa `web/tokens.css` (`[data-theme="light"]` / `[data-theme="dark"]`), `web/style.css` y `web/home.css`, con guardas estrictas en `tests/motor/test_guardas_marca.py` y `tests/web/test_esquinas.py`.
- Los 10 generadores (`logo.html`, `llaveros.html`, `mate.html`, `macetas.html`, `topper.html`, `chapita.html`, `trofeo.html`, `medallas.html`, `banda.html`, `sopa.html`) y `web/calidad/index.html` tienen su propia cabecera `<header class="top">`.
- `tests/web/test_portada_catalogo.py`, `tests/web/test_marca_portada.py`, `tests/web/test_productos_rediseno.py` y `tests/web/test_planes.py` fijan varios `data-testid` y flujos de la portada actual.

## Decisiones del dueño
- **D1:** La portada (`index.html`) pasa a ser **Explorar** directo (*App-first*), moviendo Planes y Ayuda a vistas o modales secundarios.
- **D2:** Sumar **Tailwind compilado** en el build (requiere justificación de dependencia y convivencia con `web/tokens.css` y guardas).
- **D3:** **Etapa 1** incluye App Shell compartido + Explorar + Mis Colecciones. (**Etapa 2**, en encargo separado, cubrirá Makes + Feedback global y Tablero de Calidad).
- **D4:** Usar **datos reales de hoy** (cupo por herramienta en `supabase/esquema.sql`, tabla `disenos`, `Calidad` solo admin) y guardar selector de impresora / recientes en `localStorage`.
- **D5:** Retirar el sello animado 3D de la portada y marcar `IDV-015` / `IDV-017` como `obsoleta`.
- **D6:** No mostrar el enlace «Makes de la comunidad» en el menú durante Etapa 1 (sin ítems deshabilitados ni rotos).
- **D7:** Dejar la colección en `logo.html` fuera de Etapa 1 (mostrar tope real `n / 45` en Mis Colecciones) y abrir un encargo propio.

## Propuesta por etapas
- **Este encargo (Etapa 1):**
  1. Integración de Tailwind compilado en el build (`tools/build_site.py` + `package.json`) respetando `web/tokens.css`.
  2. `AppShell` compartido (menú lateral fijo en desktop, barra superior con buscador `⌘K`, selector de impresora local, toggle claro/oscuro, acceso a Planes/Ayuda/Feedback y cuenta; barra inferior fija en mobile).
  3. **Explorar (`web/index.html`)**: catálogo de los 10 generadores reales con filtros por categoría/necesidad, orden y tira compacta de estado/acceso.
  4. **Mis Colecciones (`web/colecciones.html`)**: listado unificado de los diseños guardados en Supabase (`disenos`) con KPIs reales, filtros por herramienta, descarga/apertura directa en el generador y borrado.
- **Etapa 2 (encargo futuro):** Makes de la comunidad + Feedback global y Tablero de Calidad en el nuevo Shell.

## Criterios de aceptación
- **CA1.** Dado `index.html` en desktop (`>= 768px`) y mobile (`390px`), cuando se carga la página, entonces se muestra el App Shell (menú lateral en desktop, barra superior con buscador y toggle de tema, barra inferior en mobile) sin solapamientos ni desbordes horizontales.
- **CA2.** Dado el catálogo en **Explorar**, cuando el usuario busca por texto (`⌘K` o input) o filtra por categoría/necesidad u orden, entonces se muestran las tarjetas de los 10 generadores reales con sus miniaturas locales y enlace directo a cada estudio.
- **CA3.** Dados los bloques secundarios de la portada anterior (Planes Free/Pro y Ayuda/FAQ), cuando el usuario los solicita desde el widget de plan o el menú/ayuda, entonces puede consultarlos completos en un modal o vista secundaria sin perder ninguna información ni enlace legal/comercial.
- **CA4.** Dada la vista **Mis Colecciones**, cuando el usuario inicia sesión (o usa mock Pro/Admin), entonces ve todos sus diseños guardados en `disenos` agrupados o filtrables por herramienta, con acciones funcionales para abrir en el generador o borrar; si es visitante o Free, ve el estado claro y el acceso a Pro.
- **CA5.** Dados ambos temas (`light` y `dark`), cuando se navega por Explorar y Mis Colecciones, entonces cumplen contraste AA y las guardas de marca (`test_guardas_marca.py`, `test_esquinas.py`, `test_contraste_paginas.py`).
- **CA6.** Dado el proceso de build (`python tools/build_site.py --out _site`), cuando se compila el sitio desde cero, entonces genera el CSS de Tailwind sin requerir CDN en tiempo de ejecución ni romper los 10 generadores ni el gate estricto de specs.

Cada criterio termina en una spec (`specs/*.yml`) y al menos un test.

## Fuera de alcance
- Cambiar el esquema de Supabase (`supabase/esquema.sql`), pasar el cupo diario a global o abrir `Calidad` a no-admins (D4).
- Feed global de Makes/Feedback y rediseño de `web/calidad/` (Etapa 2).
- Rediseñar el interior de los 10 estudios 3D (más allá de que sigan funcionando y enlazados).
- Traducción i18n (#39) y marca de agua (#72).

## A definir por arquitectura
- Cómo compilar Tailwind en el flujo actual (`package.json` / `tools/build_site.py` / CI `.github/workflows/calidad.yml`) minimizando dependencias y manteniendo el sitio 100% offline/estático en `_site`.
- Cómo convive Tailwind con `web/tokens.css` y la guarda `test_guardas_marca.py` (sin HEX sueltos fuera de `tokens.css`).
- Cómo se comparte el `AppShell` entre `index.html`, `colecciones.html` (y luego los demás) sin duplicar HTML ni romper los `data-testid` que siguen aplicando.
- Qué `data-testid` viejos de `index.html` se conservan, cuáles se migran en el mismo PR que sus tests (`CLAUDE.md` regla 3) y cómo se abren Planes/Ayuda/Tutoriales.
