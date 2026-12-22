# Diseño: Pantallas App-first — Etapa 1 (App Shell, Explorar y Mis Colecciones)

Encargo: `docs/encargos/075-pantallas-app-first-etapa-1.md` (issue #75) · Autor: Arquitecto · Fecha: 2026-12-20
Base medida: `Mantra-Development` (verificado en archivos del repo). Maquetas de referencia: `Proposals/FRONTEND_HANDOFF.md`, `Proposals/2-dashboard.html`, `Proposals/2-colecciones.html`.

## 1. Requerimiento

**Problema.** Hoy `web/index.html` funciona como landing promocional (hero con muestra 3D, «Cómo funciona», «Beneficios», «Planes», «Ayuda») y las colecciones solo existen como modal dentro de 9 de los 10 generadores (`web/colecciones.js`). La web no tiene un App Shell compartido ni una vista unificada para administrar los diseños guardados en `disenos`.

**Decisiones cerradas del dueño (D1–D4):**
- **D1:** `web/index.html` pasa a ser **Explorar** directo (*App-first*). Planes y Ayuda pasan a modales/vistas secundarias sin perder información ni enlaces legales/comerciales.
- **D2:** Sumar **Tailwind compilado** en el build (sin CDN en runtime), respetando `web/tokens.css`, `DESIGN.md` y las guardas de marca y esquinas.
- **D3:** **Etapa 1** = App Shell compartido + Explorar + Mis Colecciones. **Etapa 2** (encargo futuro) = Makes globales + Feedback global + Tablero de Calidad en el nuevo Shell.
- **D4:** Usar **datos reales de hoy** (`disenos`, cupo diario por herramienta en `supabase/esquema.sql`, `Calidad` solo admin) y guardar selector de impresora y recientes en `localStorage`.

**Supuestos medidos en el código:**
- **S1:** En `web/historial.js` (único integrador de `montarColecciones`), hoy solo **9 herramientas** tienen colección (`macetas`, `mate`, `sopa`, `topper`, `chapita`, `trofeo`, `banda`, `llaveros`, `medallas`). `web/logo.js` no llama a `montarHistorial` ni `montarColecciones`, y `web/colecciones.js:10` no incluye `logo` en `NOMBRES`, aunque `supabase/esquema.sql:196` y `web/planes.js:12` sí la aceptan. El tope real desde la UI hoy es `9 × 5 = 45` diseños.
- **S2:** `public.descargas` tiene política RLS `for select to authenticated using (autor = auth.uid())` (`supabase/esquema.sql:213-214`), así que la web ya puede leer cuántas descargas lleva hoy el usuario en cada herramienta sin cambiar el esquema.
- **S3:** `public.disenos` guarda parámetros `{ c, x }` (`datos jsonb`), nombre y `miniatura`, **no** el archivo `.3MF`/`.STL` armado. Re-descargar exige abrir el diseño en su estudio (Pyodide).
- **S4:** Los 10 generadores, `web/planes.js:122-123` y `web/premium.js:28` enlazan a `./#planes` y `./#herramientas`; `tests/web/test_productos_rediseno.py:211-213` exige `#productos`, `#herramientas` y `#categorias`.
- **S5:** Las miniaturas reales en `web/assets/herramientas/miniaturas/*.webp` son **16:9** (1200×675 y 600×338) y ya traen dibujado su cartelito arriba a la izquierda (`web/herramientas.js:5-7`). Usar `aspect-[4/3]` con `object-cover` recortaría ese texto.
- **S6:** `web/fonts/` solo permite `Plus Jakarta Sans` y `JetBrains Mono` con tope de 150 KB (`tests/motor/test_identidad.py:19-24`, `tests/motor/test_guardas_marca.py:284-289`, `IDV-003`). No se puede cargar `Material Symbols Outlined` por CDN ni incrustarlo como woff2 sin romper `IDV-003`.
- **S7:** `package.json` usa Node 22 en CI (`.github/workflows/calidad.yml:106,159,229`); los jobs `motor`, `web` y `calidad` ya corren `npm ci` y `python tools/build_site.py --out _site`. `package-lock.json` existe en la raíz.
- **S8:** Entorno local medido: Node `v22.14.0`, npm `11.16.0`.

**Fuera de alcance:**
- Cambios en `supabase/esquema.sql`, cupo diario global o abrir `Calidad` a no-admins (D4).
- Feed global de Makes/Feedback y rediseño de `web/calidad/` y `web/admin.html` (Etapa 2).
- Rediseñar el interior visual de los 10 estudios 3D o agregar colección a `logo.html` (ver P3).
- i18n (#39) y marca de agua (#72).
- Renombrar claves heredadas (`tb-tema`, `tb-catalogo`, `tecnobear.cotizador`, `eden_*`, `__EDEN_AUTH_MOCK`, `EDEN3D_SITE`).

**Criterios de aceptación.** CA1 a CA6 del encargo, sin cambios. La parte 5 vincula cada uno con su spec y test automático.

### Preguntas abiertas para el dueño (cerradas, no frenan PR 1–PR 3)

- **P1. Sello animado de la boquilla 3D en la portada (`IDV-015`, `IDV-017`).** Hoy vive en la sección «Cómo funciona» (`sello-traza`, `sello-boquilla`, `sello-fichas`, `sello-estado`, `logo-hero`). Al pasar `index.html` a Explorar directo (D1) ya no está en el hero. ¿Qué hacemos?
  1. *Recomendada:* Retirarlo de la portada y marcar `IDV-015` e `IDV-017` como `obsoleta` (Explorar queda enfocada en el catálogo).
  2. Mover el sello animado adentro del modal «Ayuda / Cómo funciona» (mantiene ambas specs, suma animación y peso al diálogo).
- **P2. Enlace «Makes de la comunidad» en el rail lateral durante Etapa 1.** La maqueta tiene 4 rutas, pero Makes global llega en Etapa 2 (D3).
  1. *Recomendada:* No mostrar el enlace en Etapa 1 (sin ítems muertos ni deshabilitados); sumarlo en Etapa 2.
  2. Mostrarlo deshabilitado con la etiqueta `Pronto`.
- **P3. Colección en «Llavero desde tu logo» (`logo.html`).** La base ya acepta `logo`, pero `logo.js` hoy no tiene botón «Colección» (el tope real desde la UI es `9 × 5 = 45`).
  1. *Recomendada:* Dejarlo fuera de Etapa 1 (mostrar `n / 45` real en Mis Colecciones y aclararlo) y tratar `logo.html` en un encargo propio.
  2. Sumar un PR extra a Etapa 1 para conectar `logo.html` con `disenos` (`n / 50`).

---

## 2. Dominio y contratos

### Entidades, almacenamiento y reglas

| Fuente | Contrato real | Invariante |
|---|---|---|
| `public.disenos` (`esquema.sql:253-303`) | `id`, `autor`, `herramienta`, `nombre` (1–60), `datos` (`jsonb` ≤ 64 KB), `miniatura` (dataURL JPEG ≤ 120 KB o `""`), `creado`. | `SELECT` y `DELETE` siempre para el dueño (un ex-Pro ve y borra lo guardado). `INSERT`/`UPDATE` solo `es_premium()`. Máx. 5 por herramienta. |
| `public.descargas` (`esquema.sql:204-248`) | `autor`, `herramienta`, `dia` (`America/Argentina/Buenos_Aires`), `creado`. | `SELECT` propio permitido por RLS (`esquema.sql:213-214`). Gratis: 5/día **por herramienta**; Pro/Admin: sin límite. Nunca mostrar un cupo global falso. |
| `public.perfiles` / `auth.js` | Roles `visitante`, `usuario`, `pro`, `admin` (y `sin-cuentas` cuando `!configured`). | `Calidad` (`calidad/`) y `Administración` (`admin.html`) **solo admin** (`html.es-admin .solo-admin`, `CUE-005`). |
| `localStorage["tb-tema"]` | `"light"` \| `"dark"` (ausente = `prefers-color-scheme`). | No se renombra; el script del `<head>` es idéntico en las 15 páginas (`IDV-006`, `WEB-013`). |
| `localStorage["tb-impresora"]` *(nueva, D4)* | String ≤ 50 chars (ej. `"Bambu Lab A1 mini"`). | Solo preferencia local; si falta, sugiere `perfil().impresora` en memoria sin persistir hasta que la persona elija. |
| `localStorage["tb-recientes"]` *(nueva, D4)* | JSON `[{ id, ts }]` (máx. 3, sin duplicados, solo IDs válidos de `HERRAMIENTAS`). | Se actualiza al abrir un generador desde Explorar o Mis Colecciones. Se lee con `try/catch` (si falla o tiene basura, `[]`). |
| `sessionStorage["tb-catalogo"]` | `{ q, f, ord, y }` (retrocompatible con `{ q, f, y }` existente). | Al volver con Atrás recupera búsqueda, filtro, orden y posición (`WEB-021`). |
| `sessionStorage["motorcito-abrir-diseno"]` *(nueva)* | `{ herramienta, nombre, datos }` para handoff `?diseno=1`. | Análogo a `motorcito-marca` (`marca-reuso.js`). Se lee y borra en la carga; se limpia `?diseno=1` con `history.replaceState`. |

### Invariantes de marca, accesibilidad y geometría
- **Doble tema (`DESIGN.md`):** `data-theme="light" | "dark"` en `<html>` (NO `html.dark`).
- **Regla del Contraste (`IDV-002`, `IDV-013`):** texto sobre `--color-primary` usa siempre `--color-on-primary` (nunca blanco); enlaces/texto azul usan `--color-primary-text`; texto ≥ 4,5:1 y foco ≥ 3,0:1 en ambos temas.
- **Guardas de marca y esquinas (`IDV-001`, `IDV-003`, `IDV-007`, `IDV-011`, `IDV-012`):** ningún HEX/`rgb()`/`oklch()`/`clip-path`/`--color-*`/`--font-*`/radio suelto fuera de `web/tokens.css` y `EXCEPCIONES`. `border-radius` solo `var(--radius-sm|-md|-lg|-full)`, `0`, `50%` o `inherit`. Anillo de foco real con `outline: 2px solid var(--color-focus); outline-offset: 2px` (no reemplazar por `outline-none` + `box-shadow` únicamente).
- **Responsive y táctil:** cero scroll horizontal a `390px` y `1360px` (y `768px`, donde entra el rail izquierdo de `240px`). Controles táctiles ≥ 44 px en móvil. `prefers-reduced-motion` apaga transiciones/animaciones de interfaz.
- **Sin `data-testid` rotos (`CLAUDE.md` regla 3):**

| `data-testid` | Estado | Dónde vive / acción en el mismo PR |
|---|---|---|
| `logo-nav`, `btn-tema`, `btn-ingresar`, `btn-cuenta`, `menu-cuenta`, `rol`, `btn-perfil`, `menu-feedback`, `link-admin`, `menu-calidad`, `btn-salir` | **Conservado** | App Shell (`shell.js` + `auth-ui.js`). `logo-nav` y `.tb-marca-txt` visibles también a `390px` (`test_web.py:1098-1103`). |
| `btn-feedback` | **Conservado** | Pasa de `.fb-flotante` al botón del topbar en `index.html` y `colecciones.html` (solo si `configured`), evitando doble nodo (`CUE-008`). |
| `link-calidad` | **Conservado** | En rail y drawer móvil, siempre con clase `solo-admin` (`CUE-005`). |
| `buscar`, `filtros`, `filtro-*`, `contador`, `grilla`, `card-*`, `foto-*`, `ir-*`, `accion-*`, `tool-*`, `tool-imagen*`, `fuera-de-filtro`, `ver-fuera-de-filtro`, `sugerencias`, `sugerencia-*`, `sin-resultados`, `ejemplo-*`, `limpiar-busqueda` | **Conservado** | Explorar (`index.html` + `home.js`). Los 16 casos de `tests/web/datos/busqueda.json` y `window.__buscador` siguen intactos (`WEB-020`, `WEB-021`). |
| `popup-<id>`, `abrir-<id>` (los 10 generadores) | **Conservado** | Diálogos `<dialog class="modal">` de `index.html` (`WEB-012`, `WEB-021`). |
| `nav-planes`, `nav-ayuda`, `plan-gratis`, `plan-premium`, `plan-gratis-cta`, `plan-premium-cta`, `planes-uso`, `planes-uso-comercial`, `faq`, `cta-tutoriales` | **Conservado (en modales)** | `nav-planes` / `nav-ayuda` abren los modales `modal-planes` / `modal-ayuda` (y responden a `#planes`, `#ayuda`, `#como-funciona`). `PLN-003` e `IDV-016` abren `modal-planes` antes de medir. |
| `red-youtube`, `red-instagram`, `uso-comercial` | **Conservado** | Footer compacto `#contacto` de Explorar (y links legales en `modal-planes` / `modal-ayuda`). |
| `btn-menu` | **Conservado** | Abre `#shell-drawer` en `< 768px` (en vez de `#tb-menu`). Se migra el selector `#tb-menu` en `test_web.py`. |
| `home-titulo` | **Conservado (cambia texto)** | Pasa a `<h1>Catálogo de Generadores</h1>`. Migra assert en `test_portada_catalogo.py` y `test_web.py` (`WEB-019`, `WEB-012`). |
| `cta-logo`, `cta-productos`, `cta-ejemplo`, `hero-nota`, `muestra`, `nav-productos`, `nav-como` | **Retirado (D1)** | Reemplazados por `cta-nuevo` (`logo.html`), `nav-explorar`, `nav-colecciones`. Se migran `test_portada_catalogo.py`, `test_marca_portada.py`, `test_productos_rediseno.py` y `test_esquinas.py` en PR 4. |
| `logo-hero`, `sello-traza`, `sello-boquilla`, `sello-fichas`, `sello-estado` | **Según P1** | Retirados si el dueño elige P1.1 (recomendada) o movidos al modal Ayuda si elige P1.2. |
| `nav-explorar`, `nav-colecciones`, `shell-rail`, `shell-topbar`, `shell-drawer`, `shell-bottom`, `shell-recientes`, `selector-impresora`, `widget-plan`, `cta-nuevo`, `orden-catalogo`, `modal-planes`, `modal-ayuda`, `toast` | **Nuevo** | App Shell y Explorar (`WEB-033`, `WEB-034`, `WEB-035`). |
| `col-page-root`, `col-kpi-guardados`, `col-kpi-herramientas`, `col-kpi-descargas`, `col-page-filtro-*`, `col-page-orden`, `col-page-lista`, `col-page-item-*`, `col-page-abrir-*`, `col-page-borrar-*`, `col-sin-cuentas`, `col-visitante`, `col-free`, `col-banner-pro`, `col-page-error`, `col-reintentar`, `col-page-vacia` | **Nuevo** | Mis Colecciones (`colecciones.html`, `PLN-004`). No pisan `col-*` del modal `colecciones.js` en los generadores. |

### Contratos de exportación y `data-testid` de los 10 generadores
Sin cambios en formato 3MF/STL, mallas, holguras ni en los `data-testid` de los 10 generadores (`btn-coleccion`, `coleccion`, `col-*`, `cupo`, `premium`).

---

## 3. Diseño técnico

### 3.1 Tailwind compilado en el build (D2)

- **Paquete:** `tailwindcss` versión exacta `"3.4.17"` en `devDependencies` (ver justificación frente a v4 en parte 4).
- **Configuración (`tailwind.config.js` en raíz):**
  - `darkMode: ["selector", '[data-theme="dark"]']` (compatible con `DESIGN.md` y `theme.js`).
  - `corePlugins: { preflight: false }` (no pisa `style.css`, `home.css`, formularios ni `<dialog>`).
  - `content`: lista explícita de Etapa 1: `["./web/index.html", "./web/colecciones.html", "./web/shell.js", "./web/home.js", "./web/colecciones-pagina.js"]`.
  - **Sobrescritura total** (no `extend`) de `colors`, `borderRadius` y `fontFamily`:
    - `colors`: solo `transparent`, `current`, `inherit` y las claves de `DESIGN.md` mapeadas a `var(--color-*)` (`canvas`, `panel`, `input`, `hover`, `border`, `text`, `text-muted`, `primary`, `primary-hover`, `primary-pressed`, `on-primary`, `primary-text`, `focus`, `success`, `warning`, `error`, `info`, `on-status`, `success-text`, `warning-text`, `error-text`, `info-text`).
    - `borderRadius`: `none: "0"`, `DEFAULT: "var(--radius-sm)"`, `sm: "var(--radius-sm)"`, `md: "var(--radius-md)"`, `lg: "var(--radius-lg)"`, `full: "var(--radius-full)"`.
    - `fontFamily`: `ui: "var(--font-ui)"`, `mono: "var(--font-mono)"`.
  - **Prohibición de modificadores de opacidad `/NN` sobre colores `var(--color-*)`** (en Tailwind v3 `/10` no funciona con variables CSS sin canales RGB separados). Para superficies tintadas (ítem activo del rail, banners sutiles) se definen clases cortas en `tools/tailwind/input.css` usando `color-mix(in srgb, var(--color-primary) 10%, transparent)`, igual que ya hacen `web/style.css` y `web/home.css`.
- **Entrada (`tools/tailwind/input.css`):**
  - Solo `@tailwind components; @tailwind utilities;` (sin `@tailwind base;` ni `@import` externos).
  - Utilidades mínimas de shell/superficie (`bg-primary-soft`, `border-primary-soft`, `focus-ring` con `outline: 2px solid var(--color-focus); outline-offset: 2px`, `tabular-nums`, `.shell-layout`, `.marca-iso` tamaño rail) escritas exclusivamente con `var(--color-*)`, `var(--radius-*)`, `var(--font-*)`.
- **Compilación (`tools/build_site.py`):**
  - Función `compilar_tailwind(out, node_modules)`:
    - Resuelve `cli = os.path.join(node_modules, "tailwindcss", "lib", "cli.js")`. Si no existe, lanza `RuntimeError("Falta tailwindcss en node_modules; corré npm ci.")`.
    - Ejecuta `subprocess.run(["node", cli, "-c", config, "-i", inp, "-o", os.path.join(out, "tailwind.css"), "--minify"], cwd=ROOT, check=True)`. Usar `node <cli.js>` funciona igual en Windows PowerShell y Ubuntu CI, sin `.cmd` ni `shell=True`.
    - Se llama desde `build(out, node_modules)` antes de `modo_servidor` (así también queda disponible en modo VPS).
  - Salida: **`_site/tailwind.css`** (artefacto de build, NO se commitea en `web/`).
  - `package.json`: agrega `"tailwindcss": "3.4.17"` en `devDependencies` y script `"css"` de conveniencia; `"build"` sigue siendo `python tools/build_site.py --out _site`.
  - `.github/workflows/calidad.yml`: **sin cambios necesarios**, porque `motor`, `web` y `calidad` ya hacen `npm ci` + `python tools/build_site.py --out _site`. `control-docs` no compila ni corre tests (solo `--collect-only`).
- **Orden de hojas en `<head>`:**
  - `web/index.html`: `tokens.css` → `style.css` → `tailwind.css` → `home.css` (se conserva `home.css` adelgazado para `.tb-card`, filtros, modales y keyframes sin duplicar reglas de `style.css`).
  - `web/colecciones.html`: `tokens.css` → `style.css` → `tailwind.css`.
  - Las otras 13 páginas: sin cambios (`tokens.css` → `style.css` [+ `calidad.css`]).
- **Guardas:**
  - `tests/motor/test_paginas_marca.py`: agrega `"colecciones.html"` a `PAGINAS` y `CON_OG`, y `GENERADOS = {"tailwind.css"}` para omitir su verificación en `web/` (y verificarla en `_site/` si existe, además de exigir `tools/tailwind/input.css` y `tailwind.config.js`).
  - `tests/motor/test_guardas_marca.py`: suma test que verifica `tailwind.config.js`, `tools/tailwind/input.css` y `_site/tailwind.css` (si existe) contra HEX, `rgb()` de color, `oklch()`/`color()` y declaraciones `--color-*`/`--font-*`.
  - `tests/motor/test_esquinas_marca.py`: suma verificación equivalente de `clip-path` y `border-radius` sobre `tailwind.config.js`, `tools/tailwind/input.css` y `_site/tailwind.css`.
  - `DESIGN.md`: actualiza línea 182 y 485 (nota de D2: Tailwind v3 compilado en build sin CDN ni preflight, consumiendo `tokens.css`). No cambia el frontmatter ni la tabla de contraste.

### 3.2 Módulos y responsabilidades (`web/`)

- **Iconografía:** sprite SVG inline inyectado por `web/shell.js` (extiende el conjunto actual de `index.html`: `lupa`, `todas`, `cubo`, `lapiz`, `pieza`, `planta`, `pata`, `copa`, `destello`, `menu`, `cerrar`, `check`, `flecha`, `youtube`, `instagram`, `play`, más `brujula` [explorar], `coleccion`, `impresora`, `ayuda`, `plan`, `reloj`, `mas`, `basura`, `feedback`, `calidad`, `externo`). **0 fuentes extra, 100% offline.**
- **`web/impresoras.js` (nuevo):**
  - Exporta `IMPRESORAS` (extraída de `web/auth-ui.js:17-19`, única fuente de verdad).
  - `leerImpresoraLocal()` / `guardarImpresoraLocal(nombre)` sobre `localStorage["tb-impresora"]`.
  - `leerRecientes()` / `registrarReciente(id)` sobre `localStorage["tb-recientes"]` (filtra contra los 10 IDs válidos, máx. 3, más reciente primero).
- **`web/auth-ui.js` (cambio mínimo retrocompatible):**
  - Importa `IMPRESORAS` desde `./impresoras.js`.
  - `mountAccount(host, { themeHost = null, sinBotonFeedbackFlotante = false } = {})`:
    - Si `themeHost` existe, monta `mountTheme(themeHost)` ahí en vez de antes de `host`.
    - Si `sinBotonFeedbackFlotante` es `true`, inicializa el diálogo de feedback (`mountFeedback(openLogin)` con opción `{ sinFlotante: true }` en `web/feedback.js`) sin renderizar `.fb-flotante`. El botón `data-testid="btn-feedback"` del topbar cumple ese rol.
    - Los 10 generadores, `admin.html` y `calidad/` siguen llamando `mountAccount(host)` sin cambios.
- **`web/planes.js` (extensiones sin romper API existente):**
  - Exporta `HERRAMIENTAS_CON_COLECCION` (las 9 actuales, sin `logo`) y `MAX_DISENOS_TOTAL = MAX_DISENOS * HERRAMIENTAS_CON_COLECCION.length` (`45`).
  - `cuposDeHoy()`:
    - Mock: lee `hoyMock()` → `{ ...descargas }`.
    - Real: `c.client.from("descargas").select("herramienta").eq("dia", hoyArgentina())` (donde `hoyArgentina()` usa `Intl.DateTimeFormat("en-CA", { timeZone: "America/Argentina/Buenos_Aires" })`), agrupando en `{ [h]: count }`. Con `aTiempo(...)` para no colgar la UI si la base no contesta.
    - Si no hay sesión o `!configured`, devuelve `{}`.
  - `listarTodosLosDisenos()`:
    - Mock: ordena `disenosMock()` por `creado` desc.
    - Real: `c.client.from("disenos").select("id,herramienta,nombre,datos,miniatura,creado").order("creado", { ascending: false })`.
  - `prepararAperturaDiseno(herramienta, datos, nombre)`: guarda en `sessionStorage["motorcito-abrir-diseno"]`.
  - `consumirAperturaDiseno(herramienta)`: lee, valida `herramienta` y borra la clave (se usa desde `historial.js`).
- **`web/historial.js` (handoff `?diseno=1`):**
  - Al iniciar, si `location.search` tiene `diseno=1`: lee `consumirAperturaDiseno(herramienta)` y limpia `?diseno=1` con `history.replaceState` (exactamente como `web/marca-reuso.js:68-72`).
  - Cuando el primer armado base ya corrió (`visto !== null`, `origen` registrado y `!ocupado()`), aplica `abrirDiseno(payload.datos)` como un paso más del historial (deshacible con `Ctrl+Z`, como `PLN-002`). Sin `?diseno=1`, un generador abierto normal no lee ni aplica nada.
- **`web/shell.js` (nuevo — App Shell compartido):**
  - Exporta `montarShell({ paginaActiva, placeholderBuscar, valorBuscar, onBuscar, onNuevo, ctaTexto = "Nuevo diseño", ctaHref = "logo.html" })`.
  - Rellena los slots HTML estructurales (`#shell-rail`, `#shell-topbar`, `#shell-drawer`, `#shell-bottom`) para evitar reparenting de `<main>` y saltos de layout.
  - **Rail izquierdo (`md:flex`, `w-60`, sticky):**
    - Brand: isotipo `logo-nav` (`.tb-iso.marca-iso`) + `El Motorcito` (`.tb-marca-txt`) + badge mono `v0.4` (o etiqueta neutra `App`, sin inventar `v2.0`).
    - Rutas Etapa 1: `Explorar` (`./`), `Mis Colecciones` (`colecciones.html`), `Calidad` (`calidad/`, `.solo-admin`, `link-calidad`), más acciones secundarias `Planes` (`nav-planes`), `Ayuda` (`nav-ayuda`), `Tutoriales` (YouTube `@TecnoBearARG`). (`Makes` queda fuera por D3 / ver P2).
    - Bloque `Recientes` (`shell-recientes`): lee `leerRecientes()` (máx. 3), enlaces con `data-reciente-id` al estudio correspondiente.
    - Widget de plan (`widget-plan`), anclado abajo:
      - Sin cuentas: oculto.
      - Visitante: `"Gratis · 5/día por herramienta"` + botón `"Ver planes"`.
      - Free: consulta `cuposDeHoy()` de forma no bloqueante; muestra `"Gratis · 5/día por herramienta"`, y si hay descargas hoy, muestra barra de la herramienta más usada (ej. `"Llaveros: 3/5 hoy"`) o `"0 usadas hoy"`. Nunca muestra un cupo global inventado.
      - Pro / Admin: badge `"Pro · Sin límite de descargas"`.
    - Nota de perfil compacta en el pie del rail cuando hay sesión (muestra impresora local o `perfil().impresora` + botón para abrir `Mi perfil`), mientras `#account` vive siempre en el topbar derecho (evita que `[data-testid=menu-cuenta]` se recorte abajo o se duplique en el DOM).
  - **Top App Bar (`h-14`, sticky):**
    - Móvil (`< 768px`): `[btn-menu] [logo-nav + El Motorcito] ... [btn-feedback?] [btn-tema] [#account]`. El buscador (`data-testid="buscar"`) va en un único nodo que en móvil fluye en una segunda fila compacta (o dentro del área superior del `<main>` vía grid/CSS responsive sin duplicar `id` ni `data-testid`), evitando cualquier overflow a `390px`.
    - Desktop (`>= 768px`): `[buscar con ⌘K] ... [selector-impresora] [btn-feedback?] [btn-tema] [cta-nuevo] [#account]`.
    - Atajo `Ctrl+K` / `⌘K` (ignorado si hay `<dialog open>`) enfoca el buscador; `Escape` cierra `#shell-drawer` y devuelve el foco a `btn-menu`.
    - `btn-feedback` se muestra solo cuando `a.configured === true` (igual que `fb-flotante`) y llama a `abrirFeedback()`.
  - **Mobile Bottom Bar (`md:hidden`, fixed bottom, alto ≥ 56px + `env(safe-area-inset-bottom)`):**
    - 4 accesos con ícono + rótulo corto y target ≥ 44px: `Explorar`, `Colecciones`, `Planes`, `Ayuda`.
  - **Modales compartidos (`modal-planes`, `modal-ayuda`)** montados con `.modal` / `.modal-box` de `web/style.css`:
    - `modal-planes`: traslada íntegros `plan-gratis`, `plan-premium`, `plan-gratis-cta` (con lógica `onAuth` de `home.js:123-136`), `plan-premium-cta` (Instagram `@elmotorcito3d`), `planes-uso`, `planes-uso-comercial`, `licencia.html` y `LIMITE_DIARIO` dinámico.
    - `modal-ayuda`: traslada íntegros los 3 pasos de «Cómo funciona», las 5 `<details>` del `faq`, `cta-tutoriales` (YouTube `@TecnoBearARG`), redes y `licencia.html`.
    - Deep-links: al cargar y en `hashchange`, `#planes` abre `modal-planes`; `#ayuda` y `#como-funciona` abren `modal-ayuda`. Al cerrar, el foco vuelve al botón disparador y se limpia el hash si vino de clic (no pisa scroll normal).
  - Exporta `mostrarToast(texto, tipo = "ok")` con `role="status"` abajo a la derecha (`bottom-20 md:bottom-6` para no tapar la bottom bar móvil).
  - Respeta `IDV-012`: la URL `youtube.com/@TecnoBearARG` se suma a `PERMITIDO` de `test_guardas_marca.py` para `shell.js` (y se retira de `index.html` en PR 4).
- **`web/index.html` + `web/home.js` + `web/home.css` (Explorar):**
  - Cabecera compacta: `<h1 data-testid="home-titulo">Catálogo de Generadores</h1>`, bajada de 1 línea y `<output id="tb-n" data-testid="contador">10</output> productos` en `JetBrains Mono`.
  - Preserva anclas `<span id="herramientas">`, `<span id="categorias">` y `<section id="productos">` (`WEB-032`).
  - Filtros por `NECESIDADES` (`filtro-todos`, `filtro-logo`, `filtro-nombres`, `filtro-eventos`, `filtro-hogar`, `filtro-mascotas`, `filtro-juegos`) + `<select data-testid="orden-catalogo">` (`relevancia`, `az`, `za`, `categoria`). Con búsqueda `q` no vacía manda el ranking de `buscador.js`.
  - Grilla `grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4`. Cada tarjeta (`.tb-card`) usa miniatura local `aspect-video` (`16:9`), `ir-<id>`, `foto-<id>`, descripción corta, chips mono reales (`personaliza` + formato/uso), botón primario `accion-<id>` y secundario `tool-<id>` (abre los 10 `<dialog>` existentes).
  - Clic en abrir tarjeta llama a `registrarReciente(h.id)`.
  - Tira inferior compacta: acceso a `Mis Colecciones` (con conteo real si hay sesión y `configured`), aviso de uso personal/licencia y enlace a `Calidad` con `solo-admin` (sin cifras de specs inventadas).
  - Pie compacto `<footer class="tb-pie" id="contacto">` con `red-youtube`, `red-instagram`, `uso-comercial`, `licencia.html` y botones Planes/Ayuda.
  - Conserva `window.__buscador`, `sessionStorage["tb-catalogo"]` (ahora `{ q, f, ord, y }`), y `precargarMotor()` (`window.__precargaMotor`).
- **`web/colecciones.html` + `web/colecciones-pagina.js` (Mis Colecciones):**
  - Misma cabecera `<head>` estándar (`tokens.css` → `style.css` → `tailwind.css`) y `montarShell({ paginaActiva: "colecciones", ... })`.
  - Carga al iniciar `onAuth`:
    - `!configured`: muestra `col-sin-cuentas`.
    - `configured && !user`: muestra `col-visitante` con botones `Ingresar` y `Ver planes`.
    - `user`: siempre consulta `listarTodosLosDisenos()` y (si `!perms.premium`) `cuposDeHoy()`.
      - Si `!perms.premium` y no tiene diseños previos: muestra `col-free` (explica Pro: hasta 5 por herramienta, descargas sin límite, render/PDF, sin marca de agua) + CTA `Ver planes` / `Quiero Premium`.
      - Si `!perms.premium` y **sí** tiene diseños previos (ex-Pro): muestra `col-banner-pro` + la lista completa con `Abrir` y `Borrar` (cumple `PLN-002`: no pierde lo guardado).
      - Si `perms.premium`: muestra los 3 KPIs reales, filtros por las 9 herramientas con conteo `n/5`, orden (`recientes`, `antiguos`, `az`, `herramienta`), búsqueda conectada al topbar y la lista/tabla híbrida.
  - **3 KPIs reales** (nunca datos del mockup):
    1. `Diseños guardados` (`n / 45`, subtítulo `máx. 5 por herramienta`).
    2. `Herramientas usadas` (`k / 9`, subtítulo fecha del último guardado o `—`).
    3. `Descargas hoy` (`sum` en Free / `Ilimitadas` en Pro/Admin, desde `cuposDeHoy()`).
  - Acciones por fila:
    - `Abrir en estudio` (`col-page-abrir-<id>`): llama `registrarReciente(h)`, `prepararAperturaDiseno(h, d.datos, d.nombre)` y navega a `<h>.html?diseno=1`.
    - `Borrar` (`col-page-borrar-<id>`): confirmación en 2 toques (como `feedback.js:355-360`: cambia a `¿Seguro? Tocá de nuevo` durante 4 s), llama `borrarDiseno(d.id)`, refresca y dispara `mostrarToast("Diseño borrado")`.
  - Rail derecho (`xl`, 300 px): resumen de cupo por herramienta (`HERRAMIENTAS_CON_COLECCION`) + card compacta «Enviar feedback» que abre `abrirFeedback()` (reutiliza `feedback.js`, no es el feed global de Etapa 2).
  - Error de red / timeout: `col-page-error` (`role="alert"`) + botón `col-reintentar`.
- **Concurrencia / Pyodide:** ni `index.html` ni `colecciones.html` inician Pyodide ni WebGL (`test_portada_catalogo.py:130`). `index.html` solo conserva el `prefetch` inactivo de `precargarMotor()`. En el handoff `?diseno=1`, `historial.js` espera a que el primer build del Worker termine (`visto !== null && !ocupado()`) antes de aplicar el diseño guardado.
- **Permisos y errores:** la seguridad real sigue en Supabase RLS (`esquema.sql`). La web no confía en el rol del cliente para escribir/borrar. Errores se muestran en español rioplatense con `role="alert"` y sin exponer trazas técnicas.

---

## 4. Riesgos y alternativas

### Justificación de dependencia nueva (D2): `tailwindcss@3.4.17`
- **Qué se agrega:** `tailwindcss: "3.4.17"` en `devDependencies` (solo build, nunca en `_site/vendor/` ni en runtime).
- **Por qué no Tailwind v4 (`@tailwindcss/cli`):** v4 añade binarios nativos opcionales (`lightningcss-*`, `@parcel/watcher`) que generan diferencias de `package-lock.json` entre Windows y Linux CI, y su salida por defecto incluye `oklch(...)`, `color-mix(in oklab, ...)` y declaraciones `@theme` (`--color-*`, `--font-*`) que chocan de frente con `IDV-001` (`test_solo_tokens_define_colores`), `IDV-011` (`test_guardas_marca.py`) y `IDV-007` (`test_esquinas_marca.py`).
- **Por qué no CDN (`cdn.tailwindcss.com`):** rompe el sitio offline/estático, añade latencia y dependencia externa, y lo prohíbe `DESIGN.md:495`.
- **Alternativa evaluada (sin Tailwind):** mantener CSS puro. Fue descartada por decisión explícita D2 del dueño; la integración elegida (v3 sin preflight, tokens cerrados, salida en `_site/tailwind.css`) minimiza el peso (~8–15 KB minificado) y el riesgo sobre los 10 generadores.

### Otros riesgos y mitigaciones
1. **Recorte de miniaturas 16:9.** Si se aplica `aspect-[4/3]` del handoff, se corta el cartelito dibujado en `web/assets/herramientas/miniaturas/*.webp`. *Mitigación:* usar `aspect-video` (16:9).
2. **Modificadores de opacidad Tailwind `/10` con variables CSS.** Tailwind v3 no genera alfa válido para `var(--color-primary)/10`. *Mitigación:* prohibir `/NN` sobre colores de marca; usar clases semánticas con `color-mix(in srgb, ...)` en `tools/tailwind/input.css`.
3. **Condición de carrera en handoff `?diseno=1`.** Si `historial.js` aplica los parámetros antes de que `origen` esté capturado o mientras el motor arma el modelo inicial, se pierde el `Ctrl+Z` o se pisa el diseño. *Mitigación:* esperar `visto !== null && !ocupado()` y aplicar vía `abrirDiseno` (mismo camino que el modal `colecciones.js`).
4. **Doble `[data-testid=btn-feedback]` o menú de cuenta recortado.** Si `auth-ui.js` monta `.fb-flotante` además del botón en topbar, o `#account` queda abajo en el rail, fallan `CUE-008` y `test_esquinas.py`. *Mitigación:* opción retrocompatible `sinBotonFeedbackFlotante` + `#account` siempre en el topbar.
5. **Colisión de `data-testid` y regresiones en guardas.** Hay 7+ archivos de test que revisan `index.html`, `home.css`, `tokens.css` y `PAGINAS`. *Mitigación:* tabla exacta de la parte 2, migración atómica de tests en el mismo PR (nunca dejar la rama en rojo) y extensión de guardas a `tailwind.config.js` / `tools/tailwind/input.css` / `_site/tailwind.css`.
6. **`material-symbols` no permitido (IDV-003).** Usar CDN o woff2 rompe la guarda de fuentes y el tope de 150 KB. *Mitigación:* sprite SVG inline en `web/shell.js`.
7. **Links rotos a `./#planes` o `./#herramientas` desde los 10 generadores y `premium.js`.** *Mitigación:* anclas reales `#herramientas`, `#categorias`, `#productos` en Explorar y apertura automática de `modal-planes` / `modal-ayuda` desde hash.
8. **Datos engañosos (cupo global, 12/50, 98/98 specs OK, botón `.3MF` falso).** *Mitigación:* KPIs y widget de plan 100% reales de `disenos` y `descargas`; `Calidad` siempre `.solo-admin`; acción `Abrir en estudio` en vez de `.3MF` ficticio.
9. **Conflictos entre PRs.** PR 4 y PR 5 tocan `test_esquinas.py`, `test_paginas_marca.py` y `test_cuentas.py`. *Mitigación:* integrarlos en serie (`PR 4 → PR 5`).
10. **Fallo silencioso de Tailwind sin `node_modules`.** *Mitigación:* `compilar_tailwind` falla explícito pidiendo `npm ci` (mientras `test_cuentas.py` sigue saltando si no hay `node_modules`).
11. **Regresión en modo servidor (`EDEN3D_API`).** `modo_servidor` no toca `tailwind.css`, `shell.js` ni `colecciones.html`. Se mantiene compatibilidad automática.

---

## 5. Fases y pruebas

| PR | Qué entra | Specs (ID) | Test automático por criterio | Prueba a mano | Modelo |
|---|---|---|---|---|---|
| **1** | `package.json` (`tailwindcss@3.4.17`), `package-lock.json`, `tailwind.config.js`, `tools/tailwind/input.css`, `tools/build_site.py` (`compilar_tailwind`), `DESIGN.md` (nota D2), specs `pendiente` (`WEB-033..036`, `PLN-004`), guardas estáticas sobre Tailwind (`test_guardas_marca.py`, `test_esquinas_marca.py`, `test_paginas_marca.py` con `GENERADOS`, `test_cuentas.py`). | `WEB-036` → `activa` · `WEB-033..035`, `PLN-004` (`pendiente`) · `IDV-001`, `IDV-007`, `IDV-011`, `CUE-001` | **CA6:** `python tools/build_site.py --out _site` genera `_site/tailwind.css` offline sin CDN; `test_guardas_marca.py` (sin HEX/`oklch`/`--color-*`), `test_esquinas_marca.py` (sin `clip-path`/radios sueltos), `test_cuentas.py` y `spec_matrix.py --strict` en verde. | Correr `npm ci && python tools/build_site.py --out _site` y abrir `macetas.html` verificando que no cambió su estilo. | **opus** |
| **2** | `web/impresoras.js` (`IMPRESORAS`, `tb-impresora`, `tb-recientes`), `web/auth-ui.js` (opciones `{ themeHost, sinBotonFeedbackFlotante }`), `web/feedback.js` (`sinFlotante`), `web/planes.js` (`HERRAMIENTAS_CON_COLECCION`, `cuposDeHoy`, `listarTodosLosDisenos`, `prepararAperturaDiseno`, `consumirAperturaDiseno`), `web/historial.js` (handoff `?diseno=1`), `web/herramientas.js` (tags reales opcionales). | `PLN-001`, `PLN-002`, `CUE-008` | **CA4 (base):** tests en `tests/web/test_planes.py` cubriendo `cuposDeHoy()` por herramienta, `listarTodosLosDisenos()` multi-herramienta y handoff `llaveros.html?diseno=1` restaurando controles y permitiendo `Ctrl+Z`. Regresión: `test_web.py` (`CUE-008`), `test_planes.py`. | Abrir `llaveros.html` con cuenta `pro` mock, guardar diseño, recargar normal (no lo aplica) y abrir con `?diseno=1`. | **opus** |
| **3** | `web/shell.js` (App Shell completo: rail `240px`, topbar `56px` con `⌘K`, impresora local, `btn-feedback` único, tema, cuenta en topbar, drawer `<768px`, bottom bar móvil, `Recientes`, `widget-plan` real, modales `Planes` y `Ayuda` con deep-links `#planes`/`#ayuda`/`#como-funciona`, `mostrarToast`, sprite SVG) + `shell.js` en `PERMITIDO` de `test_guardas_marca.py`. | `WEB-033`, `WEB-035` (`pendiente` hasta PR 4) | Guardas estáticas de `shell.js` en `test_guardas_marca.py` (`IDV-011`, `IDV-012`), `test_esquinas_marca.py` (`IDV-007`) y `spec_matrix.py --strict`. | Revisión de estructura y accesibilidad en conjunto con PR 4. | **sonnet** |
| **4** | `web/index.html` (Explorar App-first + 10 `<dialog>` + `#herramientas`/`#categorias`/`#productos`/`#contacto`), `web/home.js` (AppShell, orden, `registrarReciente`, `sessionStorage` con `ord`, precarga motor), `web/home.css` (limpieza de hero/muestra/sello). Migración atómica: `test_portada_catalogo.py`, `test_marca_portada.py`, `test_productos_rediseno.py`, `test_web.py`, `test_esquinas.py`, `test_paginas_marca.py`, `test_guardas_marca.py` (saca `index.html` de `PERMITIDO` YouTube). | `WEB-033`, `WEB-034`, `WEB-035` → `activa` · `WEB-012`, `WEB-019`, `PLN-003`, `IDV-008` actualizadas · `IDV-015`, `IDV-017` (según P1) | **CA1:** `test_inicio_celular_y_tablet` (390, 768, 1366) y `test_celular_390_sin_desborde_ni_solapes`. **CA2:** `test_casos_de_busqueda` (BUS-01..16), `test_buscador_en_la_interfaz`, `⌘K` y ordenamiento. **CA3:** `modal-planes`, `modal-ayuda`, `#planes`, `#ayuda`, `#como-funciona`, `PLN-003`, `IDV-016`. **CA5:** `test_contraste_paginas.py`, `test_esquinas.py`, `test_guardas_marca.py`. | Probar en celular real/390px y escritorio: `⌘K`, filtro + orden + volver con Atrás, selector de impresora persistido, Planes y Ayuda, cambio claro/oscuro, `Calidad` oculto sin admin. | **sonnet** |
| **5** | `web/colecciones.html`, `web/colecciones-pagina.js` (3 KPIs reales, filtros por 9 herramientas, orden, búsqueda del topbar, estados `sin-cuentas`/`visitante`/`free`/ex-Pro/`pro`/`vacio`/`error`+reintentar, borrado 2 toques, `toast`, rail derecho `xl` con cupo por herramienta + feedback) + tests y listas de páginas. | `PLN-004` → `activa` · `IDV-006`, `IDV-007`, `IDV-013`, `CUE-001` | **CA4:** `tests/web/test_colecciones_pagina.py` (visitante, free, ex-Pro con diseños previos, pro CRUD + filtro + búsqueda + apertura real en `llaveros.html?diseno=1` + error/reintentar + borrado 2 toques). **CA5:** `test_contraste_paginas.py` (+ `colecciones.html`), `test_esquinas.py` (+ `colecciones.html`), `test_paginas_marca.py` (15 páginas), `test_cuentas.py`. | Probar flujo completo Pro: guardar en `llaveros.html` → abrir `colecciones.html` → filtrar → `Abrir en estudio` → borrar con confirmación. Probar en 390px y modo oscuro. | **sonnet** |
| **6** | Actualizar `README.md`, `PRODUCT.md` y nota de novedades (solo docs → CI corto). | Ninguna | `python tools/equipo_check.py` y `control-docs` en CI. | Lectura rápida de textos orientados al maker. | **haiku** |

**Orden de integración y dependencias:**
- **Ola 1 (en paralelo, cero archivos en común):** PR 1 (`opus`) y PR 2 (`opus`).
- **Ola 2:** PR 3 (`sonnet`) — requiere PR 1 y PR 2.
- **Ola 3:** PR 4 (`sonnet`) — requiere PR 3 (y respuesta a P1 del dueño para cerrar `IDV-015`/`IDV-017`).
- **Ola 4:** PR 5 (`sonnet`) — requiere PR 1, PR 2, PR 3 y se integra **después de PR 4** (comparten `test_esquinas.py`, `test_paginas_marca.py`, `test_cuentas.py`).
- **Ola 5:** PR 6 (`haiku`) — después de PR 5.

**Rama de trabajo:** una rama por PR cortada de `Mantra-Development` (o rama de integración `integracion/75-app-first` si la Coordinadora prefiere agrupar antes de `Mantra-Development`, como en #44).

**Criterio de tamaño:** cada PR queda en ~80–380 líneas propias (excluyendo `package-lock.json` generado en PR 1 y el HTML borrado en PR 4).

**Mostrá el rojo (obligatorio en cada PR):**
- PR 1: inyectar un `#123456` o `rounded-[14px]` en `tools/tailwind/input.css` y mostrar en rojo `test_guardas_marca.py` / `test_esquinas_marca.py`.
- PR 2: quitar la limpieza de `?diseno=1` y mostrar que recargar vuelve a aplicar el diseño (o que `Ctrl+Z` falla).
- PR 4: ocultar `link-calidad` sin `solo-admin` o romper `data-testid="filtro-mascotas"` y mostrar `CUE-005` / `WEB-020` en rojo; romper contraste de un botón y mostrar `IDV-013` en rojo.
- PR 5: permitir borrado en 1 solo clic o quitar el estado de ex-Pro y mostrar `PLN-004` en rojo.

---

## 6. Impacto en el usuario

- **Qué cambia para quien entra:** al abrir El Motorcito entra directo al catálogo (**Explorar**) con buscador `⌘K`, filtros por necesidad, selector de orden, selector de impresora local y acceso rápido a sus últimos 3 generadores. **Planes** y **Ayuda** (con tutoriales, FAQ y licencia) siguen a un clic desde el menú lateral (desktop), la barra inferior (celular) y los enlaces de siempre (`#planes`, `#ayuda`).
- **Nueva vista «Mis Colecciones»:** las cuentas Pro/Admin (y ex-Pro para ver/borrar) pueden ver en un solo lugar todos sus diseños guardados de las 9 herramientas que hoy soportan colección, filtrarlos y abrirlos directo en el generador.
- **Textos y documentación:** español rioplatense claro, sin precios inventados ni cifras de specs simuladas. En el PR 6 se actualizan `README.md`, `PRODUCT.md` y novedades (paso 9 del ciclo de equipo).
- **Aviso al dueño:** confirmar **P1** (sello animado de la boquilla), **P2** (enlace Makes en Etapa 1) y **P3** (colección en `logo.html`) antes de mergear el PR 4; avisar que en `colecciones.html` se muestra `n / 45` (y no `12/50` de la maqueta) porque `logo.html` hoy no tiene botón «Colección».
