# Diseño: Pantallas App-first — Etapa 2 (Makes + Feedback global y Tablero de Calidad)

Encargo: `docs/encargos/075-pantallas-app-first-etapa-2.md` (issue #75) · Autor: Arquitecto · Fecha: 2026-12-21
Base medida: `Mantra-Development` @ `307c107` (Etapa 1 e i18n #39 integrados). Maquetas de referencia: `Proposals/FRONTEND_HANDOFF.md`, `Proposals/2-dark-makes-comunidad.html`, `Proposals/2-dark-tablero-calidad.html`.

## 1. Requerimiento

**Problema.** Etapa 1 migró `web/index.html` (Explorar) y `web/colecciones.html` (Mis Colecciones) al App Shell compartido con Tailwind v3 compilado e i18n ES/EN, pero todavía no existe una vista global para explorar los **Makes** reales de los 10 generadores junto al **Feedback e Ideas**, y el **Tablero de Calidad** (`web/calidad/index.html`) conserva la cabecera `<header class="top">` heredada fuera del App Shell.

**Decisiones cerradas del dueño (D1–D7, con actualización Etapa 2):**
- **D3:** Etapa 2 cubre **Makes de la comunidad + Feedback global** y **Tablero de Calidad** dentro del App Shell.
- **D4:** Usar **datos reales de hoy** (`makes`, `feedback`, `data.json`), sin inventar columnas, estados ni métricas de maqueta, y manteniendo `Calidad` **solo para administradores** (`CUE-005`).
- **D6 (actualización Etapa 2):** Al incorporar `makes.html`, se habilita el enlace «Makes de la comunidad» en el rail lateral, drawer móvil y barra inferior móvil de `web/shell.js`.
- **D1 / D2 (heredadas):** Tailwind v3.4.17 compilado en build (`tools/build_site.py` → `_site/tailwind.css`), sin CDN ni preflight, consumiendo únicamente `web/tokens.css` y `DESIGN.md`.

**Supuestos medidos en el código (`Mantra-Development` @ `307c107`):**
- **S1 (RLS asimétrico `makes` vs `feedback`):** En `supabase/esquema.sql:335-336`, `public.makes` permite `select to anon, authenticated` (público, salvo `oculto`). En cambio, `supabase/esquema.sql:88-90` (y `tests/motor/test_cuentas.py:120`) restringe `public.feedback`, `feedback_respuestas` y `feedback_votos` a **`select to authenticated`** únicamente (sin política `to anon`). Un visitante sin sesión puede ver el feed de Makes, pero no leer ni votar Feedback hasta ingresar.
- **S2 (Esquema real de `makes` y `feedback`):** `public.makes` (`supabase/esquema.sql:313-331`) guarda `id`, `autor`, `nombre`, `avatar`, `herramienta`, `foto`, `miniatura`, `texto`, `impresora`, `estrellas`, `likes`, `dislikes`, `denuncias`, `oculto`, `creado`. **No** existen columnas de `filamento`, `material` ni `ams`. `public.feedback` (`supabase/esquema.sql:68-80`) admite `estado` únicamente `'abierto'` o `'resuelto'`; **no** existen `'En progreso'` ni `'Planeado'`.
- **S3 (Tope de Makes):** `limite_makes()` (`supabase/esquema.sql:368`) limita a **5 fotos en 24 h por cuenta en total** (sumando todas las herramientas, no por herramienta; el admin no tiene tope). `web/makes.js:111` ya aplica ese mismo conteo en mock.
- **S4 (Excepción `#fff` única):** `tests/motor/test_guardas_marca.py:38,71` solo permite `#fff` en `g.fillStyle = "#fff";` dentro de `web/makes.js` (`prepararFoto`). Reutilizar `prepararFoto` y los diálogos desde `web/makes.js` evita duplicar la excepción.
- **S5 (Rutas en `web/shell.js` y aserción exacta):** `web/shell.js` hoy usa rutas relativas de raíz (`"./"`, `"colecciones.html"`, `"calidad/"`, `"logo.html"`, `"licencia.html"` y `${h.ruta}`). Además, `tests/web/test_portada_catalogo.py:115` exige `get_attribute("href") == "logo.html"` en `cta-nuevo`. Por eso no sirve convertir los enlaces en URLs absolutas `http://…`; hace falta un prefijo relativo por profundidad (`""` en raíz, `"../"` en `calidad/`).
- **S6 (Links `licencia.html` dentro de `data-i18n-html`):** `home.plans_use` y `home.faq_2_a` en `web/i18n.js` (inyectados por `applyI18n` en `#modal-planes` y `#modal-ayuda`) contienen `<a href="licencia.html">`. En `calidad/index.html` apuntarían a `calidad/licencia.html` (404) si `shell.js` no los reescribe tras `applyI18n`.
- **S7 (`calidad/index.html` actual):** Tiene un `<script type="module">` inline (`web/calidad/index.html:81-92`) que llama `mountAccount(document.getElementById("account"))` por separado; `web/calidad/calidad.js` hace `fetch("data.json")` al cargar sin esperar a `onAuth`, y `#q-main` arranca sin `hidden`. Además `calidad.js` renderiza **6 KPIs reales** (`k-cobertura`, `k-specs`, `k-tests`, `k-fallas`, `k-pendientes`, `k-duracion`), no 4.
- **S8 (Tests y guardas existentes sobre páginas):**
  - `tests/motor/test_paginas_marca.py:22` y `tests/web/test_contraste_paginas.py:18` verifican **15 páginas** (`index.html`, `colecciones.html`, 10 generadores, `admin.html`, `calidad/index.html`, `licencia.html`).
  - `tests/web/test_web.py:1088` (`PAGINAS_MARCA`) todavía lista **14 páginas** (le falta `colecciones.html` además de `makes.html`) y asume `.brand-logo.marca-iso` / `.brand-tb` para todo salvo `index.html`.
  - `tests/web/test_marca_generadores.py:14,63-107` exige `.brand`, `.brand-sub`, `.brand-tb` y `.top .nav > a:visible == 0` en `calidad/`.
  - `tests/motor/test_estilos_marca.py:26,39` valida que `web/calidad/calidad.css` mantenga un único bloque `:root` con alias a `var(--color-*)`.
  - `tests/web/test_i18n.py:76-90` recorre generadores, `admin.html`, `calidad/` y `licencia.html` (no incluye todavía `colecciones.html` ni `makes.html`).
  - `tests/motor/test_cuentas.py:72` chequea `("index.html", "colecciones.html", "macetas.html", "admin.html")` en `_site/`.
- **S9 (Estilos y guardas Etapa 1):** `tools/tailwind/input.css` ya incluye `[hidden] { display: none !important; }` y `.shell-topbar .acc-btn { min-height: 44px; }`. En `web/style.css:1099`, `.tema-btn`, `.idioma-btn` y `.cuenta-btn` miden `44×44 px` en `@media (max-width: 860px), (pointer: coarse)`. En `tests/web/test_esquinas.py:88`, `.shell-rail`, `.shell-topbar`, `.shell-bottom`, `.shell-drawer aside` y `.tb-pie` ya están excluidos de `RECTAS`.
- **S10 (Herramienta de build):** `tools/build_site.py:152` compila `tools/tailwind/input.css` → `_site/tailwind.css`; `web/calidad/index.html` lo referenciará como `../tailwind.css` (ya soportado por `tests/motor/test_paginas_marca.py:103`).

**Fuera de alcance:**
- Modificar `supabase/esquema.sql` o abrir `Calidad` a no-admins (D4).
- Abrir `SELECT` de `public.feedback` a usuarios sin sesión (`to anon`).
- Inventar filtros por filamento/AMS, estados `En progreso`/`Planeado`, métricas `Dual Runtime` o etiquetas `v2.0.4 · main`.
- Rediseñar los 10 estudios 3D o `web/admin.html`.
- Cambios en `engine/` o en el formato 3MF/STL.

**Criterios de aceptación.** CA1 a CA5 del encargo, sin cambios. La parte 5 vincula cada uno con su spec y test automático.

### Preguntas cerradas para el dueño (no bloquean PR 1–PR 4)

- **P1. Comentarios de texto sin foto (`public.comentarios`) en `makes.html`.** Hoy `public.comentarios` vive debajo de cada generador. ¿Confirmamos dejar `makes.html` solo con fotos (`makes`) + rail de Feedback e Ideas (`feedback`)?
  1. *Recomendada:* Sí; `makes.html` muestra fotos (`makes`) + rail de Feedback e Ideas (`feedback`), y los comentarios sin foto siguen dentro de cada generador.
  2. Sumar también una pestaña con los comentarios sin foto de los 10 generadores en `makes.html`.
- **P2. Visibilidad de Feedback para visitantes sin cuenta.** Por RLS actual (`supabase/esquema.sql:90`, `test_cuentas.py:120`), solo cuentas con sesión pueden leer `feedback`. ¿Mantenemos esa regla en Etapa 2?
  1. *Recomendada:* Sí; visitantes ven el feed público de Makes y un aviso para ingresar en el rail de Feedback (sin cambiar `supabase/esquema.sql`).
  2. En un encargo posterior, evaluar abrir `SELECT` público de lectura en `feedback` (requiere cambio de esquema y revisión de privacidad).

---

## 2. Dominio y contratos

### Entidades, permisos y almacenamiento

| Fuente | Contrato real | Invariante |
|---|---|---|
| `public.makes` (`esquema.sql:313-347`) | Lectura pública (`anon`, `authenticated`), ocultos solo para `autor` o `admin`. `INSERT` `authenticated` en carpeta propia (`<uid>/<id>.jpg`). `DELETE` autor o admin. `UPDATE` solo admin (mostrar oculta). | Tope `5` fotos/24 h por cuenta global (`makes_envios`, excepto admin). EXIF/GPS borrado al re-codificar JPG en canvas (`prepararFoto`). |
| `public.reacciones` (`esquema.sql:511+`) | Una reacción `±1` por cuenta y objeto (`tipo='make'`). No se puede votar lo propio (`reaccion_propia`). | `misReacciones()` devuelve `Map` (`"make:<id>" => 1 \| -1`); `reaccionar("make", m, nuevo, antes)` sirve para cualquier herramienta. |
| `public.makes_denuncias` (`esquema.sql:380-403`) | 1 denuncia por cuenta y foto; a las 3 se oculta sola. | Confirmación en 2 toques (`confirmar`) en `makes.js`. |
| `public.feedback*` (`esquema.sql:68-150`) | Lectura **solo `authenticated`**. Tipos: `idea`, `error`, `comentario`. Herramientas: `general` + 10 generadores (`CUE-015`). Estados: `abierto`, `resuelto`. | Nunca consultar `feedback` sin sesión. Respetar timeout `CUE-017` (`ESPERA_MS` + `Reintentar`). |
| `calidad/data.json` | Generado en CI por `tools/spec_matrix.py`. Trae `run`, `totales`, `suites`, `problemas`, `areas`, `specs`, `tests`, `historial[]` (`fecha`, `commit`, `cobertura_specs_pct`, `passed`, `tests`, `failed`, `gate`, `mensaje`). | `Calidad` solo para admin (`html.es-admin .solo-admin`, `CUE-005`) o modo `sin-cuentas` (`!a.configured`). No fetchear `data.json` si `!ok`. |
| `localStorage["tb-recientes"]` | Máx. 3 IDs válidos de `HERRAMIENTAS` (`impresoras.js`). | Al pulsar `Abrir base →` en `makes.html`, se registra `registrarReciente(m.herramienta)`. |
| `localStorage["tb-impresora"]` | String ≤ 50 chars (`impresoras.js`). | Sugerencia por defecto en `makes-impresora` si `perfil().impresora` está vacío. |
| `localStorage["tb-tema"]` / `["tb-idioma"]` | `light`\|`dark` y `es`\|`en`. | Script `<head>` idéntico en las **16 páginas** (`IDV-006`, `WEB-013`). `DICT.es` y `DICT.en` parejos (`WEB-038`). |

### Invariantes de marca, ergonomía y accesibilidad
- **Doble tema (`DESIGN.md`):** `data-theme="light" | "dark"`, contraste texto ≥ 4,5:1 y foco ≥ 3,0:1 (`IDV-013`). Texto sobre `--color-primary` usa siempre `--color-on-primary`.
- **Guardas (`IDV-001`, `IDV-003`, `IDV-007`, `IDV-011`, `IDV-012`):** cero HEX, `rgb()` de color, `oklch()`, `--color-*:`/`--font-*:`/`--radius*:` sueltos, `clip-path`, `rounded-[...]` ni `TecnoBear` fuera de las excepciones vigentes. Solo `Plus Jakarta Sans` y `JetBrains Mono` (`tabular-nums`); íconos por sprite SVG inline en `web/shell.js`.
- **Responsive y táctil:** `scrollWidth <= clientWidth` en `390×844`, `768×1024`, `1280×800` y `1360×900`. Todo control interactivo visible en `390×844` (topbar, rail/drawer, barra inferior de 5 columnas, filtros, tarjetas, botones de voto, modales y pie) mide **≥ 44 px** de alto (y ancho ≥ 44 px en botones cuadrados/de ícono).
- **i18n (`WEB-037`, `WEB-038`):** `data-i18n*`, `applyI18n(document)` y callback `onLang()` que también re-renderiza estados de error, contadores, filtros y fechas relativas (`fmtFechaRel`, `fmtFecha`). No se traducen textos de usuarios (`nombre`, `texto`, `impresora`).

### Contrato de `data-testid` (`CLAUDE.md` regla 3)

| `data-testid` | Estado | Ubicación / nota |
|---|---|---|
| `shell-rail`, `shell-topbar`, `shell-drawer`, `shell-bottom`, `shell-recientes`, `widget-plan`, `selector-impresora`, `cta-nuevo`, `buscar`, `btn-menu`, `btn-feedback`, `btn-tema`, `btn-idioma`, `btn-ingresar`, `btn-cuenta`, `menu-cuenta`, `logo-nav`, `link-calidad`, `drawer-calidad`, `menu-calidad`, `nav-explorar`, `nav-colecciones`, `drawer-explorar`, `drawer-colecciones`, `bottom-explorar`, `bottom-colecciones`, `nav-planes`, `nav-ayuda`, `modal-planes`, `modal-ayuda`, `toast` | **Conservado** | `web/shell.js`. `link-calidad` y `drawer-calidad` siguen bajo `.solo-admin`. `btn-feedback` sigue único (sin `.fb-flotante`). |
| `makes-dialogo`, `makes-archivo`, `makes-previa`, `makes-estrellas`, `makes-estrellas-1..5`, `makes-texto`, `makes-impresora`, `makes-error`, `makes-publicar`, `makes-ver`, `makes-foto`, `makes-oculto`, `makes-denunciar`, `makes-mostrar`, `makes-borrar`, `voto-like`, `voto-dislike` | **Conservado** | `web/makes.js` (los 10 generadores y diálogos reutilizados en `makes.html`). |
| `feedback`, `fb-form`, `fb-lista`, `fb-item`, `fb-votar`, `fb-reintentar`, … | **Conservado** | Modal `web/feedback.js` sin cambios de `data-testid`. |
| `q-denegado`, `q-main` (id `#q-main`), `q-run`, `q-gate`, `q-historial`, `q-matriz`, `q-tests`, `k-cobertura`, `k-specs`, `k-tests`, `k-fallas`, `k-pendientes`, `k-duracion`, `spec-<ID>` | **Conservado** | `web/calidad/index.html` + `web/calidad/calidad.js`. Controles `#f-area`, `#f-estado`, `#f-q`, `#t-out`, `#rows`, `#trows`, `#hist`, `#problemas`, `#probs`, `#tip` mantienen sus `id`. |
| `nav-makes`, `drawer-makes`, `bottom-makes` | **Nuevo** | `web/shell.js` (D6). |
| `makes-herramienta` | **Nuevo** | `<select>` dentro de `makes-dialogo` **solo** cuando `selectorHerramienta: true` (`makes.html`). No aparece en los 10 generadores. |
| `makes-page-root`, `makes-page-nota-privacidad`, `makes-page-sin-cuentas`, `makes-page-error`, `makes-page-reintentar`, `makes-page-subir`, `makes-filtro-todos`, `makes-filtro-<id>`, `makes-filtro-impresora`, `makes-orden`, `makes-page-lista`, `makes-page-card-<id>`, `makes-page-ver-<id>`, `make-abrir-base-<id>`, `makes-page-vacia`, `makes-page-mas`, `makes-page-limpiar` | **Nuevo** | `web/makes.html` + `web/makes-pagina.js`. No colisionan con `makes-*` de los generadores. |
| `fb-rail`, `fb-rail-ingresar`, `fb-rail-btn-ingresar`, `fb-rail-orden`, `fb-rail-estado`, `fb-rail-reintentar`, `fb-rail-lista`, `fb-rail-item-<id>`, `fb-rail-votar-<id>`, `fb-rail-publicar`, `fb-rail-ver-todo` | **Nuevo** | `web/makes-feedback-rail.js`. |
| `q-releases`, `q-release-<commit>` | **Nuevo** | Franja compacta real de últimas 3 ejecuciones de `DATA.historial` en `web/calidad/index.html`. |

**Contratos intactos:** exportación 3MF/STL, `engine/`, los 10 generadores y sus `data-testid`, `colecciones.html` y `admin.html`.

---

## 3. Diseño técnico

### 3.1 `web/shell.js`: rutas relativas para subcarpetas y navegación Makes (D6)

- **Cálculo automático de prefijo relativo (mantiene `"logo.html"` en raíz, resuelve `"../"` en `calidad/`):**
  ```js
  const RAIZ_PATH = new URL("./", import.meta.url).pathname;      // "/" o "/ElMotorcito/"
  const PAGE_DIR = location.pathname.replace(/[^/]*$/, "");       // "/" o "/ElMotorcito/calidad/"
  const REL_DIR = PAGE_DIR.startsWith(RAIZ_PATH) ? PAGE_DIR.slice(RAIZ_PATH.length) : "";
  const PROFUNDIDAD = REL_DIR.split("/").filter(Boolean).length;
  const BASE_AUTO = PROFUNDIDAD > 0 ? "../".repeat(PROFUNDIDAD) : "";

  export function resolverHrefShell(p, base = BASE_AUTO) {
    if (!p || /^(?:https?:|#|\/|\.\.\/)/.test(p)) return p;
    if (!base) return p;                                          // raíz: devuelve "./", "logo.html", etc. exactos
    return p === "./" ? base : base + p.replace(/^\.\//, "");
  }
  ```
  - Funciona en `http://127.0.0.1:PORT/`, `http://127.0.0.1:PORT/calidad/`, `https://yoelalmiron1997.github.io/ElMotorcito/` y `/ElMotorcito/calidad/`.
  - En `montarShell`, **todos** los enlaces usan `resolverHrefShell(...)`: brand (`./`), `Explorar` (`./`), `Mis Colecciones` (`colecciones.html`), `Makes` (`makes.html`), `Calidad` (`calidad/`), `Recientes` (`h.ruta`), `cta-nuevo` (`ctaHref`), `hrefGratis` (`#herramientas` en Explorar, si no `resolverHrefShell("./#herramientas")`), `licencia.html` en modales, y redirección del buscador sin `onBuscar` (`${resolverHrefShell("./")}?q=...`).
  - Se acepta `base = null` opcional en `montarShell(...)` solo como escape hatch; `calidad/index.html` no necesita pasarlo.
- **Reescritura de `licencia.html` en modales tras `applyI18n`:**
  - Helper `corregirLinksModales(base)`: busca `a[href="licencia.html"]` dentro de `#modal-planes` y `#modal-ayuda` y les asigna `resolverHrefShell("licencia.html", base)`. Se invoca justo después de `applyI18n(document)` al montar y dentro de `onLang()`.
- **Firma extendida retrocompatible de `montarShell`:**
  - Nuevas opciones con defaults seguros: `ctaI18nKey = "shell.new_design"` (si el caller pasa `ctaTexto` + `ctaI18nKey`, el botón desktop `cta-nuevo`, su `aria-label`/`title` y el CTA del drawer se traducen automáticamente en ES/EN), y `base = null`.
  - `aria-describedby="tb-n-txt-largo"` en `input[data-testid="buscar"]` solo se agrega si `document.getElementById("tb-n-txt-largo")` existe (evita referencias colgantes en `colecciones.html`, `makes.html` y `calidad/`).
- **Enlace «Makes de la comunidad» y barra inferior de 5 columnas:**
  - Rail: `nav-makes` (`href="${resolverHrefShell("makes.html")}"`, ícono `comunidad`, entre `Mis Colecciones` y `Calidad`). Todos los ítems activos añaden `aria-current="page"`.
  - Drawer: `drawer-makes`.
  - Bottom bar (`#shell-bottom`): `grid-cols-5 gap-0.5` con `Explorar`, `Colecciones`, `Makes`, `Planes`, `Ayuda`. Cada ítem usa `px-0.5 min-w-[44px] min-h-[48px] text-[10px] leading-tight` y `<span class="truncate max-w-full">` para evitar recorte/overflow a `390×844` tanto en ES (`Colecciones`) como en EN (`Collections`). `Calidad` sigue solo en rail, drawer y menú de cuenta (`CUE-005`).
- **Sprite SVG inline:** agrega `i-estrella`, `i-pulgar-arriba`, `i-pulgar-abajo`, `i-escudo`, `i-flecha-arriba` (cero fuentes extra, `IDV-003`).

### 3.2 Extensiones en `web/makes.js` y `web/feedback.js`

- **`web/makes.js` (sin romper `montarMakes` en los 10 generadores):**
  - `datos.listarTodos({ limite = 120 } = {})`:
    - Mock: filtra `mockLista()` por `(!m.oculto || m.autor === yo || admin)`, ordena `creado` desc, recorta a `limite`.
    - Real: `c.client.from("makes").select("id,autor,nombre,avatar,herramienta,foto,miniatura,texto,impresora,estrellas,likes,dislikes,denuncias,oculto,creado").order("creado", { ascending: false }).limit(limite)`.
    - Mapea `fotoUrl` y `miniUrl` con el mismo helper `url(c, path)`.
  - Exports reutilizables (evitan duplicar lógica y preservan el único `#fff` permitido):
    - `iniciales`, `estrellasHTML`, `votosHTML`, `confirmar` (ya existen adentro de `makes.js`, solo se exportan o comparten).
    - `crearDialogoSubirMake({ herramientaFija = null, selectorHerramienta = false, obtenerImpresoraDefault = () => perfil().impresora || "", onSubido = () => {} })`:
      - Reutiliza `prepararFoto`, validación de tipo/peso 25 MB, re-codificación JPG sin EXIF, estrellas opcionales, texto ≤ 300, impresora ≤ 60, y `datos.subir(...)`.
      - Si `selectorHerramienta === true`, agrega `<select data-testid="makes-herramienta">` con las 10 herramientas de `web/herramientas.js` (etiquetadas con `t("tool." + id)` y actualizadas en `onLang`).
      - Devuelve `{ dlg, abrir({ texto, herramienta, estrellasIniciales } = {}) }` (si no hay sesión llama a `openLogin(t("makes.login_upload"))`).
      - `montarMakes` pasa a delegar su diálogo a `crearDialogoSubirMake({ herramientaFija: herramienta, ... })` sin cambiar ningún `data-testid` ni flujo.
    - `crearVisorMake({ mostrarLinkGenerador = false, onVotar, onCambio })`:
      - Reutiliza el diálogo `<dialog class="modal makes-ver" data-testid="makes-ver">`, botones `denunciar`/`mostrar`/`borrar` (con 2 toques) y votos.
      - Cuando `mostrarLinkGenerador === true`, muestra `<a href="${m.herramienta}.html">` («Abrir generador →») registrando `registrarReciente(m.herramienta)`.
      - Devuelve `{ vis, abrir(makeObj, mias) }`.
- **`web/feedback.js` (cambio mínimo, 100% retrocompatible):**
  - Exporta `tipoLabel`, `herrLabel`, `ESPERA_MS`.
  - Emite `document.dispatchEvent(new CustomEvent("motorcito:feedback-cambio"))` tras completar `datos.enviar`, `datos.responder`, `datos.votar`, `datos.estado`, `datos.borrar` y `datos.borrarRespuesta` (o desde `accion()`/`submit`/`responder()` del modal). Permite que el rail de `makes.html` se refresque automáticamente cuando alguien publica o vota desde el modal completo.

### 3.3 `web/makes.html`, `web/makes-pagina.js` y `web/makes-feedback-rail.js`

- **Cabecera HTML estándar (16.ª página):** `<head>` idéntico al de `colecciones.html` (`theme-color`, script `tb-tema` exacto, `og:*`, íconos, preload Plus Jakarta Sans, `tokens.css` → `style.css` → `tailwind.css`). Sin `home.css` ni Pyodide/WebGL.
- **Montaje del Shell:** `montarShell({ paginaActiva: "makes", ctaTexto: t("makespage.cta_upload"), ctaI18nKey: "makespage.cta_upload", ctaHref: "#subir", placeholderBuscar: t("makespage.search_ph"), onBuscar, onNuevo: (e) => { e.preventDefault(); abrirSubir(); } })`.
- **Encabezado de `<main data-testid="makes-page-root">`:**
  - `<h1>` «Makes de la comunidad» + bajada breve.
  - Badge mono `data-testid="makes-page-nota-privacidad"`: `"EXIF/GPS borrado automáticamente · máx 5/día"` (i18n).
  - Botón visible en mobile y desktop `data-testid="makes-page-subir"` (`+ Subir mi Make`, `min-h-[44px]`), conectado a la misma instancia `subidor.abrir()`.
- **Barra de filtros reales (sin etiquetas ficticias de filamento/AMS):**
  - Pills `makes-filtro-todos` + las 10 herramientas `makes-filtro-<id>` (con contador real de ítems cargados, `min-h-[44px]`, fila scrollable con `overflow-x-auto` sin desbordar la página).
  - `<select data-testid="makes-filtro-impresora">`: `Todas las impresoras` + valores distintos no vacíos presentes en los makes cargados (`min-h-[44px]`).
  - `<select data-testid="makes-orden">`: `recientes`, `votados` (`likes - dislikes` desc), `estrellas` (`estrellas || 0` desc) (`min-h-[44px]`).
  - Búsqueda en topbar (`data-testid="buscar"`): filtra por `texto`, `nombre`, `impresora` y nombre localizado de `herramienta`.
- **Workspace Split (`flex-col xl:flex-row items-start gap-6`):**
  - **Feed principal (`grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4`, `POR_PAGINA = 12`):**
    - Tarjeta `data-testid="makes-page-card-<id>"`: imagen `aspect-[4/3]` (`object-cover`, clic abre lightbox `makes-page-ver-<id>`), badge mono sobre imagen con `m.impresora` (si existe) y badge de herramienta `tool.<h>`, badge `Oculta` si `m.oculto` (solo autor/admin), avatar `caraHTML` + `nombre` + `fmtFechaRel(m.creado)`, estrellas si existen, `texto` truncado a 2 líneas, footer con `<a href="${h}.html" data-testid="make-abrir-base-<id>">Abrir base →</a>` (llama `registrarReciente(h)`) y botones `voto-like`/`voto-dislike` (`min-h-[44px] min-w-[44px]`).
    - Botón `makes-page-mas` («Ver más») si quedan más de 12 filtrados.
    - Estados: `makes-page-sin-cuentas` (`!configured`), `makes-page-error` (`role="alert"` + `makes-page-reintentar`, persistente y retraducido en `onLang()`), `makes-page-vacia` (distingue feed vacío vs filtro sin resultados + `makes-page-limpiar`).
  - **Rail derecho `xl:w-[300px]` (`web/makes-feedback-rail.js`, `data-testid="fb-rail"`):**
    - `!configured`: oculto.
    - `configured && !user`: tarjeta `fb-rail-ingresar` con `fb-rail-btn-ingresar` → `openLogin(t("fb.login_why"))` (no llama `fbDatos.listar()`).
    - `configured && user`: lista de hasta 6 ítems reales (`Promise.race` con `ESPERA_MS`, error/timeout muestra `fb-rail-reintentar`), selector `fb-rail-orden` (`votadas` / `recientes`), tarjeta por ítem con texto (`line-clamp-2`), tags reales (`tipo`, `tool.<h>`, `abierto`/`resuelto`), botón `Me sumo` (`fb-rail-votar-<id>`, `aria-pressed`, `min-h-[44px] min-w-[44px]`), botón `fb-rail-publicar` (abre `abrirFeedback()`) y enlace `fb-rail-ver-todo` (abre `abrirFeedback()`). Se suscribe a `motorcito:feedback-cambio` para refrescarse al toque.
- **Toast:** tras subir, borrar, denunciar o votar con error, usa `mostrarToast(...)` de `web/shell.js`.
- **OnLang:** `applyI18n(document)` + re-render de filtros, cards, fechas relativas, error activo, select del subidor y rail de feedback.

### 3.4 `web/calidad/index.html`, `web/calidad/calidad.js` y `web/calidad/calidad.css`

- **HTML (`web/calidad/index.html`):**
  - Mantiene intacto el `<head>` exigido por `IDV-006`/`WEB-013`, sumando `<link rel="stylesheet" href="../tailwind.css">` antes de `calidad.css` (orden: `tokens.css` → `style.css` → `tailwind.css` → `calidad.css`).
  - Reemplaza `<header class="top">` por la estructura `.shell-layout` (`#shell-rail`, `#shell-topbar`, `<main>`, `footer.tb-pie`, `#shell-drawer`, `#shell-bottom`).
  - Se elimina el `<script type="module">` inline duplicado; **todo** arranca desde `calidad.js` (una sola llamada a `montarShell` / `mountAccount`).
  - `#q-denegado` (`data-testid="q-denegado"`) y `#q-main` arrancan **ambos** con `hidden` dentro de `<main>` para evitar parpadeos o fugas visuales antes de `onAuth`.
- **Lógica (`web/calidad/calidad.js`):**
  - Importa `onAuth` (`../auth.js`), `openLogin` (`../auth-ui.js`), `t`, `onLang`, `applyI18n` (`../i18n.js`) y `montarShell` (`../shell.js`).
  - Llama `montarShell({ paginaActiva: "calidad", placeholderBuscar: t("qa.search_ph"), onBuscar: (q) => { $("f-q").value = q; if (DATA) matrix(); } })`.
  - Sincroniza `#f-q` → `input[data-testid="buscar"]` cuando la persona edita `#f-q` o hace clic en `data-goto` desde la tabla de tests.
  - En `onAuth(a)`:
    - `const ok = !a.configured || a.perms.admin;`
    - Alterna `hidden` en `#q-main` y `#q-denegado`.
    - Si `!ok && !a.user`, abre `openLogin(t("qa.login_why"))` (una sola vez por sesión).
    - Si `ok` y todavía no se cargó `data.json` (`!cargando && !DATA`), recién ahí llama `cargarData()`. **Un no-admin nunca dispara `fetch("data.json")`.**
  - Conserva los **6 KPIs reales** (`k-cobertura`, `k-specs`, `k-tests`, `k-fallas`, `k-pendientes`, `k-duracion`) en grilla `grid-cols-2 sm:grid-cols-3 lg:grid-cols-6`, con clases `.kpi` y `.v` (`font-mono tabular-nums`).
  - Debajo del gráfico SVG de cobertura (`#hist`, `data-testid="q-historial"`), renderiza una franja compacta **Historial de ejecuciones** (`data-testid="q-releases"`) con las últimas 3 entradas reales de `DATA.historial` (commit, fecha, `passed/tests`, badge gate OK/falla; oculta si `historial` está vacío).
  - Mantiene `q-run`, `q-gate`, `q-matriz` (`spec-<ID>` y fila expandible `tr.det`), `q-tests`, `#problemas`/`#probs`, `#tip` y `window.__calidad = DATA`.
  - Controles `#f-area`, `#f-estado`, `#f-q`, `#t-out` con `min-h-[44px]` en `390×844` y tablas dentro de `.table-wrap` (`overflow-x-auto`).
- **CSS (`web/calidad/calidad.css`):**
  - Conserva su único bloque `:root` con alias a `var(--color-*)` (`tests/motor/test_estilos_marca.py:26,39`), más los estilos de `.hist` SVG, `.tip`, `.matrix`, `tr.det` y `.kpi .v` / `.id` en `var(--font-mono)`. La estructura general (cards, grillas, badges, filtros, gate) usa Tailwind con `tokens.css` y utilidades tintadas `color-mix()` de `tools/tailwind/input.css`.
  - Badges semánticos usando `.bg-success-soft`/`.border-success-soft`, `.bg-error-soft`/`.border-error-soft`, `.bg-warning-soft`/`.border-warning-soft`, `.bg-info-soft`/`.border-info-soft` + texto `*-text` (garantiza contraste AA en ambos temas).

### 3.5 Tailwind y guardas (sin dependencias nuevas)

- **`tailwind.config.js`:** sumar a `content`: `"./web/makes.html"`, `"./web/makes-pagina.js"`, `"./web/makes-feedback-rail.js"`, `"./web/calidad/index.html"`, `"./web/calidad/calidad.js"`. Sin tocar `colors`, `borderRadius`, `fontFamily` ni `corePlugins`.
- **`tools/tailwind/input.css`:** sumar utilidades con `color-mix(in srgb, var(--color-*) …%, transparent)` para `bg-success-soft`, `border-success-soft`, `bg-error-soft`, `border-error-soft`, `bg-warning-soft`, `border-warning-soft` (sin modificadores `/NN` de Tailwind).
- **Guardas de las 16 páginas:**
  - `tests/motor/test_paginas_marca.py`: agregar `"makes.html"` a `PAGINAS`, `CON_OG`, `TITULOS`, `esperado` (`["tokens.css", "style.css", "tailwind.css"]`), y `"calidad/index.html": ["tokens.css", "style.css", "tailwind.css", "calidad.css"]`.
  - `tests/motor/test_cuentas.py:72`: agregar `"makes.html"` y `"calidad/index.html"`.
  - `tests/web/test_contraste_paginas.py`: agregar `"makes.html"` a `PAGINAS` (16 páginas), sembrar mock de 1 make + 1 feedback al abrir `makes.html` y mock `data.json` al abrir `calidad/` para medir contraste real de tarjetas y badges en ambos temas.
  - `tests/web/test_esquinas.py`: agregar `test_makes_esquinas_foco_y_nada_recortado` y `test_calidad_esquinas_foco_y_nada_recortado`.
  - `tests/web/test_web.py:1088` (`PAGINAS_MARCA`): agregar `"colecciones.html"` (pendiente de Etapa 1) y `"makes.html"`, y usar `[data-testid=logo-nav]` + `.tb-marca-txt` para las 4 páginas App Shell (`index.html`, `colecciones.html`, `makes.html`, `calidad/`).
  - `tests/web/test_marca_generadores.py`: mantener `calidad/` en la suite pero en una rama App Shell (`[data-testid=shell-topbar]`, `[data-testid=logo-nav]`, `.tb-marca-txt`, colores de `body`/foco, tipografías `Plus Jakarta Sans` + `JetBrains Mono` en `.kpi .v`/`.id`, sin scroll horizontal a `390px`), sin exigir `.brand` / `.brand-sub` / `.top .nav`.
  - `tests/web/test_i18n.py`: agregar `("colecciones.html", "My Collections")` y `("makes.html", "Community Makes")`, y verificar `nav-makes`/`drawer-makes`/`bottom-makes` en `test_shell_traduce_modales_widget_recientes_y_drawer`.

### 3.6 Concurrencia, errores y compatibilidad
- Ni `makes.html` ni `calidad/index.html` cargan Pyodide ni WebGL.
- En `makes-pagina.js` y `makes-feedback-rail.js`, toda carga lleva contador de secuencia (`cargaSeq`) para descartar respuestas viejas al cambiar rápido de sesión (`onAuth`) o reintentar.
- Errores de red o timeout se muestran en español/inglés según idioma con `role="alert"` y botón `Reintentar`, sin trazas técnicas crudas ni estado `Cargando…` eterno.
- Los 10 generadores siguen llamando `montarMakes(herramienta)` y `mountAccount(host)` exactamente igual que hoy.

---

## 4. Riesgos y alternativas

### Dependencias nuevas, esquema y contratos
- **Dependencias nuevas:** **ninguna** (se reutiliza `tailwindcss@3.4.17` ya instalado en Etapa 1).
- **Esquema Supabase (`supabase/esquema.sql`):** **sin cambios** (D4).
- **Cambios de `data-testid`:** ningún renombre ni eliminación de contratos existentes; solo altas nuevas con prefijo propio (`makes-page-*`, `fb-rail-*`, `nav-makes`, `drawer-makes`, `bottom-makes`, `makes-herramienta`, `q-releases`).
- **Formato de exportación 3MF/STL:** sin cambios.

### Riesgos y mitigaciones
1. **Romper `test_portada_catalogo.py:115` al resolver rutas en `shell.js`.** Si `shell.js` usara URLs absolutas (`new URL(p, import.meta.url).href`), `get_attribute("href")` ya no daría `"logo.html"`. *Mitigación:* `resolverHrefShell` devuelve el string relativo intacto en raíz (`BASE_AUTO === ""`) y antepone `"../"` solo en subcarpetas (`calidad/`).
2. **Enlaces `licencia.html` rotos dentro de `data-i18n-html` en `calidad/`.** `applyI18n` pisa el `innerHTML` de `home.plans_use` y `home.faq_2_a` con `<a href="licencia.html">`. *Mitigación:* `corregirLinksModales(base)` los reescribe tras `applyI18n` en montaje y en `onLang()`.
3. **Violación de RLS al cargar Feedback sin sesión en `makes.html`.** `public.feedback` no permite `select to anon`. *Mitigación:* `makes-feedback-rail.js` solo invoca `fbDatos.listar()` cuando `a.configured && a.user`; en `visitante` muestra `fb-rail-ingresar`.
4. **Filtros, estados o KPIs falsos copiados de las maquetas.** Las maquetas tienen `Multicolor AMS`, `PETG`, `En progreso`, `Planeado`, `CI Gate: PASSING · main` y `v2.0.4`. *Mitigación:* usar solo columnas y valores reales (`herramienta`, `impresora` dinámica, `abierto`/`resuelto`, 6 KPIs y últimas 3 entradas reales de `DATA.historial`).
5. **Enlace `makes.html` apuntando a 404 entre PR 3 y PR 4.** PR 3 habilita el enlace en `shell.js` y PR 4 crea `makes.html`. *Mitigación:* no abrir PR en borrador de promoción `Mantra-Development → main` entre PR 3 y PR 4 (el ciclo normal solo promueve al cerrar la etapa).
6. **Barra inferior móvil de 5 ítems apretada en `390px`.** `Colecciones`/`Collections` puede desbordar si tiene padding amplio. *Mitigación:* `grid-cols-5 gap-0.5 px-1`, `text-[10px]`, `truncate max-w-full`, `min-w-[44px] min-h-[48px]` y test explícito en `390×844` en ES y EN.
7. **Doble `mountAccount` o fuga de `data.json` en `calidad/index.html`.** *Mitigación:* eliminar el `<script type="module">` inline duplicado, arrancar ambos `#q-main` y `#q-denegado` con `hidden` y disparar `fetch("data.json")` solo tras confirmar `ok = !a.configured || a.perms.admin`.
8. **Regresiones en `test_marca_generadores.py` y `test_web.py:1088`.** Ambos asumen cabecera `.top`/`.brand` en `calidad/`. *Mitigación:* migrarlos atómicamente en PR 6 (y `makes.html` + `colecciones.html` en PR 4).
9. **Estado de error sin traducir al cambiar ES/EN.** (Lección Etapa 1, commit `230e633`). *Mitigación:* guardar `hayError`/`ultimoError` y re-renderizar con `t(...)` dentro de `onLang()` en `makes-pagina.js` y `makes-feedback-rail.js`.
10. **Duplicar `prepararFoto` y la excepción `#fff`.** *Mitigación:* extraer `crearDialogoSubirMake` y `crearVisorMake` dentro de `web/makes.js`; `test_guardas_marca.py` sigue teniendo una sola excepción.
11. **Conflictos en los 5 archivos de guardas entre PR 4 y PR 6.** *Mitigación:* PR 4 integra primero (agrega `makes.html` y `colecciones.html` faltante); luego Ola 4 corre PR 5 y PR 6 en paralelo **sin archivos compartidos**.

**Alternativa descartada:** incrustar `calidad/index.html` dentro de un `<iframe>` del App Shell o duplicar un `shell-calidad.js`. Se descartó por accesibilidad (foco/scroll/diálogos), sincronización de tema/idioma y costo de mantenimiento.

---

## 5. Fases y pruebas

| PR | Qué entra | Specs (ID) | Test automático por criterio | Prueba a mano | Modelo |
|---|---|---|---|---|---|
| **1** | `tailwind.config.js` (+ 5 rutas Etapa 2), `tools/tailwind/input.css` (tintes semánticos `color-mix()`), `web/i18n.js` (claves ES/EN `nav.makes*`, `makespage.*`, `qa.releases_*`), specs `pendiente` (`WEB-039`, `MAK-006`, `CUE-018`, `QA-007`) y actualización de texto de `WEB-033`. | `WEB-039`, `MAK-006`, `CUE-018`, `QA-007` (`pendiente`) · `WEB-033`, `WEB-036`, `WEB-038` | `test_tailwind_sin_colores_ni_tokens_propios`, `test_tailwind_respeta_las_esquinas_de_la_marca`, `test_diccionarios_es_y_en_parejos` (`WEB-038`), `spec_matrix.py --strict`. | `npm ci && python tools/build_site.py --out _site` sin warnings de Tailwind. | **opus** |
| **2** | `web/makes.js` (`datos.listarTodos`, `crearDialogoSubirMake` con `selectorHerramienta`, `crearVisorMake` con `mostrarLinkGenerador`, exports reutilizables; `montarMakes` delega sin cambiar los 10 generadores) y `web/feedback.js` (`motorcito:feedback-cambio`, exports `tipoLabel`, `herrLabel`, `ESPERA_MS`). Tests en `tests/web/test_makes.py` y `tests/web/test_web.py`. | `MAK-001..005`, `CUE-008`, `CUE-017` | **CA2/CA3 (base):** tests en `test_makes.py` verificando `datos.listarTodos()` multi-herramienta (con filtro de ocultos por rol) y `crearDialogoSubirMake({ selectorHerramienta: true })` sin EXIF ni tope roto; test en `test_web.py` verificando que el evento `motorcito:feedback-cambio` se dispara al enviar/votar. | Verificar que en `medallas.html` subir, ver grande, votar y borrar siguen igual. | **opus** |
| **3** | `web/shell.js` (`resolverHrefShell` automático por profundidad, `corregirLinksModales` post-`applyI18n`, `ctaI18nKey`, `aria-describedby` condicional, enlaces `nav-makes`/`drawer-makes`/`bottom-makes` con `aria-current="page"`, bottom bar `grid-cols-5` `>= 44 px`, íconos SVG inline nuevos). Tests en `test_portada_catalogo.py`, `test_i18n.py`. | `WEB-033`, `WEB-037`, `WEB-039` (`pendiente` hasta PR 6) | **CA1 (shell):** asserts en `test_portada_catalogo.py` de `nav-makes`/`drawer-makes`/`bottom-makes`, `cta-nuevo` `href="logo.html"` en raíz, bottom bar 5 ítems `>= 44 px` y sin overflow en `390×844` (ES/EN), más unit check de `resolverHrefShell` desde subcarpeta. **CA5:** `test_i18n.py` (`nav-makes` ES/EN). | Probar en `390×844` y `768×1024` que los 5 botones inferiores entran en ES y EN sin truncarse mal. | **sonnet** |
| **4** | `web/makes.html`, `web/makes-pagina.js` (feed público multi-herramienta, filtros reales por herramienta/impresora/orden/búsqueda, `Ver más`, nota EXIF/5 día, `+ Subir mi Make` eligiendo herramienta, lightbox con link `Abrir base →` + `registrarReciente`, votos `>= 44 px`, estados `sin-cuentas`/`error`+`Reintentar`/`vacio`, `onLang`). Guardas de la **16.ª página**: `test_paginas_marca.py`, `test_contraste_paginas.py`, `test_esquinas.py`, `test_cuentas.py`, `test_i18n.py`, `test_web.py` (`PAGINAS_MARCA` + `colecciones.html` y `makes.html`) + `tests/web/test_makes_pagina.py`. | `MAK-006` → `activa` · `IDV-006`, `IDV-007`, `IDV-013`, `WEB-037` | **CA2 (feed):** `test_makes_pagina.py` (visitante ve makes públicos, filtros herramienta/impresora/orden/búsqueda, `Ver más`, `Abrir base →` registra reciente, error + `Reintentar` + `onLang`). **CA3:** subir foto con GPS eligiendo herramienta, verificar EXIF borrado y límite 5/día. **CA5:** contraste AA, esquinas, `>= 44 px` en `390×844`, overflow 0 en `390/768/1280`, 16 páginas en `test_paginas_marca.py`. | Recorrer `makes.html` como visitante y usuario en claro/oscuro, `390px` y `1280px`; subir una foto real de prueba y abrir el generador origen. | **sonnet** |
| **5** | `web/makes-feedback-rail.js` + montaje en `web/makes.html` / `web/makes-pagina.js` (rail `fb-rail`, `sin-cuentas` oculto, `visitante` pide ingresar, `autenticado` lista + `orden` votadas/recientes + tags reales `abierto`/`resuelto` + voto `Me sumo` `>= 44 px` + `Publicar` abriendo `abrirFeedback()` + sync por `motorcito:feedback-cambio` + timeout `Reintentar` + `onLang`). Tests en `tests/web/test_makes_pagina.py`. | `CUE-018` → `activa` · `CUE-008`, `CUE-017` | **CA2 (feedback):** tests de rail oculto en `sin-cuentas`, prompt `fb-rail-ingresar` en `visitante`, voto `Me sumo` interactivo, publicación desde modal reflejada en el rail, timeout + `Reintentar` y cambio ES/EN. | Votar una idea en el rail, abrir modal con `Publicar`, crear una idea y verla aparecer sin recargar. | **sonnet** |
| **6** | `web/calidad/index.html`, `web/calidad/calidad.js`, `web/calidad/calidad.css` (App Shell + `../tailwind.css`, entrada única sin script inline, `q-main`/`q-denegado` `hidden` inicial, no fetchea `data.json` si denegado, 6 KPIs reales + `q-releases` real desde `DATA.historial`, `⌘K` ↔ `#f-q`, filtros `>= 44 px` en móvil, i18n ES/EN). Migración: `test_marca_generadores.py`, `test_paginas_marca.py`, `test_contraste_paginas.py`, `test_esquinas.py`, `test_cuentas.py`, `test_web.py`. | `QA-007` y `WEB-039` → `activa` · `QA-002`, `CUE-005`, `IDV-006`, `IDV-007`, `IDV-013`, `WEB-037` | **CA1 (subcarpeta):** desde `calidad/`, links del shell (`Explorar`, `Colecciones`, `Makes`, `modal-planes` → `licencia.html`) resuelven sin 404. **CA4:** `test_calidad_solo_admin` (`q-denegado` en no-admin, cero fetch `data.json`), `q-gate`, 6 KPIs, `q-historial`, `q-releases`, `q-matriz`, `spec-*`, `q-tests`, `⌘K`. **CA5:** contraste AA con `data.json` mock, esquinas, `>= 44 px` en `390×844`, `test_i18n.py` (`calidad/`). | Entrar como usuario (ver `q-denegado` dentro del shell) y como admin (ver tablero, buscar con `⌘K`, abrir fila de spec, navegar a `Makes` y `Explorar`, probar en `390px` y oscuro). | **sonnet** |
| **7** | Actualizar `README.md`, `PRODUCT.md` y nota de novedades de Etapa 2 (#75) (solo docs → CI corto). | Ninguna | `python tools/equipo_check.py` y `control-docs` en CI. | Lectura rápida de textos orientados al maker. | **haiku** |

**Orden de integración y paralelismo:**
- **Ola 1 (en paralelo, cero archivos en común):** **PR 1** (`opus`) y **PR 2** (`opus`).
- **Ola 2 (secuencial, requiere PR 1):** **PR 3** (`sonnet`). Puede correr apenas se integre PR 1.
- **Ola 3 (secuencial, requiere PR 2 y PR 3):** **PR 4** (`sonnet`). Actualiza las guardas compartidas para `makes.html` (16.ª página) y `colecciones.html` en `test_web.py`.
- **Ola 4 (en paralelo, cero archivos en común, requiere PR 4):** **PR 5** (`sonnet`, solo `makes-feedback-rail.js`, `makes.html`, `makes-pagina.js`, `test_makes_pagina.py`, `specs/cuentas.yml`) y **PR 6** (`sonnet`, solo `web/calidad/*`, `specs/calidad.yml`, `specs/web.yml` y guardas de `calidad/`).
- **Ola 5 (secuencial, requiere PR 5 y PR 6):** **PR 7** (`haiku`).

**Criterio de tamaño:** cada PR queda estimado en ~60–360 líneas propias (la separación de PR 4 y PR 5 evita pasar las 400 líneas en Makes + Feedback).

**Mostrá el rojo (obligatorio en cada PR):**
- PR 1: inyectar un `bg-red-500` o `#123456` en `tools/tailwind/input.css` (o quitar una clave en `DICT.en`) y mostrar en rojo `test_guardas_marca.py` / `test_i18n.py`.
- PR 2: quitar el filtro de `oculto` en `listarTodos` (o no emitir `motorcito:feedback-cambio`) y mostrar el rojo en `test_makes.py` / `test_web.py`.
- PR 3: omitir `resolverHrefShell` en `nav-explorar` (o devolver URL absoluta en `cta-nuevo`) y mostrar el rojo en el test de subcarpeta / `test_portada_catalogo.py:115`.
- PR 4: quitar la limpieza de EXIF o permitir subir sin `selectorHerramienta` / bajar altura de pill a `32px` y mostrar el rojo en `test_makes_pagina.py`.
- PR 5: llamar `fbDatos.listar()` en `visitante` (o quitar el `Reintentar` del timeout) y mostrar el rojo en `test_makes_pagina.py`.
- PR 6: fetchear `data.json` antes de chequear `perms.admin` o quitar `q-denegado` y mostrar el rojo en `CUE-005` (`test_web.py` / `test_calidad`).

---

## 6. Impacto en el usuario

- **Nueva vista «Makes de la comunidad» (`makes.html`):** cualquier visitante puede explorar las fotos reales que imprimió la comunidad en los 10 generadores, filtrar por herramienta o impresora, buscar, ordenar, abrir la herramienta origen en un clic y (con cuenta) subir su propia foto sin datos EXIF/GPS (máx. 5/día) eligiendo la herramienta.
- **Feedback e Ideas integrado:** quienes tengan sesión ven el rail de Feedback e Ideas al lado del feed de Makes para sumarse con `Me sumo` o publicar una nueva idea/reporte desde el diálogo completo sin perder el contexto.
- **Tablero de Calidad integrado (solo admin):** los administradores acceden al mismo tablero con sus KPIs, gráfico, historial real de ejecuciones y matriz de trazabilidad dentro del App Shell unificado, con búsqueda `⌘K`, tema claro/oscuro e idioma ES/EN. Quienes no son admin siguen viendo `Sólo administradores`.
- **Navegación móvil:** la barra inferior suma el acceso directo a `Makes` (5 ítems: `Explorar`, `Colecciones`, `Makes`, `Planes`, `Ayuda`).
- **Docs y aviso al dueño:** PR 7 actualiza `README.md`, `PRODUCT.md` y novedades (paso 9 del ciclo). Pendiente confirmación no bloqueante de **P1** (comentarios sin foto solo en generadores) y **P2** (mantener `feedback` solo para cuentas con sesión según RLS).
