# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Makers de Argentina con impresora 3D (FDM, PLA), de principiante a intermedia, y también
emprendedores y gente que fabrica por encargo (toppers, llaveros, chapitas, trofeos). Quieren
un archivo listo para imprimir sin aprender CAD. Entran desde el celular o la computadora,
eligen un generador, lo personalizan en el navegador y bajan el 3MF o STL. Parte de la
comunidad viene del canal de YouTube de la marca anterior (TecnoBear).

## Product Purpose
El Motorcito es una plataforma de generadores 3D paramétricos para impresión 3D: elegís el
modelo, lo personalizás, lo ves en 3D y bajás el archivo listo para la impresora, sin
instalar nada. El éxito es que la persona encuentre el generador, lo abra y se lleve un
3MF/STL que imprime bien a la primera. Evoluciona desde TecnoBear / Eden3D Studio: el nombre
"El Motorcito" es un motor compacto que corre en el navegador.

## Positioning
Cada generador tiene un motor paramétrico propio que corre en el navegador (Pyodide, en un
Web Worker) y garantiza piezas imprimibles: mallas cerradas, encastres con holgura, todo
unido en una pieza. No son plantillas sueltas: el archivo sale calculado para lo que
pediste. Y es transparente: el tablero de calidad muestra cada requisito y los tests que lo
verifican. Al entrar hay una home corta (qué es y cómo funciona en tres pasos, con un botón
"Probar un generador gratis"); el resto es App-first: el catálogo y cada generador se usan como una app.

## Operating Context
Sitio estático en GitHub Pages (`web/`, armado con `tools/build_site.py`, que compila
Tailwind CSS v3 en `_site/tailwind.css` sin CDN en runtime). Páginas de generadores:
`macetas.html`, `mate.html`, `sopa.html`, `topper.html`, `chapita.html`, `trofeo.html`,
`banda.html`, `llaveros.html`, `medallas.html` y `logo.html`; además `index.html` (Inicio, la home), `herramientas.html` (Explorar),
`colecciones.html` (Mis Colecciones), `makes.html` (Makes de la comunidad), `admin.html`,
`calidad/` (`calidad/index.html`) y `licencia.html` (16 páginas con la marca). App Shell
compartido (`web/shell.js`) para Explorar, Mis Colecciones, Makes de la comunidad y Tablero de
Calidad (con resolución relativa de rutas para subcarpetas), con menú lateral en escritorio,
barra superior (`⌘K`, impresora local, feedback, tema, idioma **ES / EN** y cuenta) y barra
inferior fija de 5 accesos en celular (Explorar, Colecciones, Makes, Planes, Ayuda); modales para Planes (`#planes`) y Ayuda (`#ayuda` / `#como-funciona`).
Cuentas con Supabase (`auth.js`, `auth-ui.js`; esquema y permisos en `supabase/esquema.sql`):
roles usuario, Pro/Premium y admin; si no hay cuentas configuradas, todo es libre. Modo claro
y oscuro (`theme.js`) e internacionalización ES/EN (`i18n.js`). Tests: pytest para los motores,
Playwright e2e para la web, y specs con ID en `specs/` (Spec-Driven Development); el gate de
CI falla si una spec activa no tiene tests. Repositorio: `yoelalmiron1997/ElMotorcito`.

## Capabilities and Constraints
- Diez generadores: Macetas (autorriego, plantas y patitas), Mate con hueco, Sopa de letras
  3D, Topper para tortas, Chapitas (collares para perros y gatos), Trofeos (de dos piezas),
  Banda de recibida (collar de cuentas), Llaveros con nombre (por cantidad), Medallas (por
  cantidad) y Llavero desde tu logo (a partir de una imagen). No se inventan ni se quitan
  generadores sin decisión del dueño.
- Explorar App-first (`herramientas.html`, `home.js`; la home es `index.html` con `inicio.js`): buscador en tiempo real con `⌘K` / `Ctrl+K`,
  filtros por necesidad, ordenamiento (relevancia, A–Z, Z–A, categoría) y acceso a los
  últimos 3 generadores usados (`Recientes` en `localStorage`, `impresoras.js`).
- Cuentas: registro con email o con Google. Plan gratis: 5 descargas por día en cada
  herramienta. Premium: sin límite y con colecciones de hasta 5 diseños guardados por
  herramienta en las 9 herramientas con colección (tope actual `n / 45`; `logo.html` aún no
  tiene colección). En `colecciones.html` se ven los diseños guardados de todas las herramientas
  con KPIs reales (guardados, herramientas usadas y descargas de hoy), filtros, orden,
  reapertura directa en el estudio (`?diseno=1`) y borrado en dos toques; los ex-Pro conservan
  acceso para ver, abrir y borrar lo ya guardado. Los límites los controla la base de datos, no
  la web. No hay precio ni pago online definidos: no inventarlos.
- Preferencias locales e idioma: selector de impresora 3D local (`localStorage`) en la barra
  del App Shell y selector **ES / EN** (`i18n.js`) persistido localmente y en el perfil.
- La marca de agua "Eden3D" en las piezas y en el panel de Pro es un nombre interno de la
  marca anterior; su cambio es una decisión pendiente.
- Historial en cada generador (deshacer y rehacer).
- Makes de la comunidad (`makes.html`, `makes-pagina.js`): feed público multi-herramienta con
  fotos reales de los 10 generadores, filtros reales (herramienta, impresora dinámica, búsqueda
  y orden por recientes, más votados o estrellas) y enlace directo al generador origen
  (`Abrir base →`), además de la galería debajo de cada generador. Subir requiere cuenta
  (eligiendo herramienta en `makes.html`), hasta 5 fotos por día en total, se borran EXIF/GPS
  antes de subir y con 3 denuncias se oculta sola y decide el admin.
- Feedback (`feedback.js`, `makes-feedback-rail.js`): botón en el topbar del App Shell y en las
  páginas de los generadores para dejar ideas, avisar errores, votar (`Me sumo`) y responder. En
  `makes.html` incluye además el rail derecho de Feedback e Ideas visible solo con sesión iniciada
  por RLS (`public.feedback` restringido a `authenticated`, D9; los visitantes ven el aviso para
  ingresar y sin cuentas configuradas el rail se oculta).
- Tablero de calidad interno (`calidad/index.html`): migrado al App Shell compartido y Tailwind
  compilado (con `⌘K` sincronizado con la matriz e historial reciente de ejecuciones desde
  `data.json`), manteniendo `solo-admin` con cuentas configuradas (enlazado en el menú y en la
  cuenta únicamente para admins; `q-denegado` para no-admins sin fetchear `data.json`); sin
  cuentas configuradas queda abierto y no muestra los links (`CUE-005`, D4). Muestra los 6 KPIs,
  la matriz specs → tests y su historial.
- HTML/CSS/JS sin framework de interfaz, módulos ES; Tailwind CSS v3 se compila únicamente
  durante el build (`tools/build_site.py` → `tailwind.css`) consumiendo `web/tokens.css`, sin
  CDN ni dependencias nuevas en runtime.
- Los `data-testid` existentes son contrato con los tests.

## Brand Commitments
- Nombre: El Motorcito (antes TecnoBear / Eden3D Studio). Voz: español rioplatense, directa
  y práctica ("Elegís el modelo, lo personalizás, lo ves en 3D y bajás el archivo"); sin
  tecnicismos de más, con datos exactos (mm, capas, holgura) cuando hacen falta. El lema anterior
  "Despertá tu tecnología" era de TecnoBear: salió y no se reemplaza (decisión del dueño, encargo 044).
- Logo: isotipo de una "M" isométrica con un cubo flotante. Las variantes
  están en `web/assets/marca/elmotorcito-*` (claro, oscuro y un color). No se redibuja ni se
  cambia por un emoji o ícono, y sólo se usa con los colores de la tabla "Logo" de `DESIGN.md`,
  en la versión que corresponde al fondo.
- Identidad visual: azul (primario `#0095F6` en claro, `#00A8FF` en oscuro), claro y oscuro,
  App-first. El detalle está en `DESIGN.md`; las 16 páginas lo usan, con las esquinas redondeadas de
  la marca (4, 8 y 12 px) y las imágenes de perfil de la marca en azul.
- Redes: Instagram propio de El Motorcito, https://www.instagram.com/elmotorcito3d/ (@elmotorcito3d), enlazado
  en el pie de todas las páginas, en "Contacto" de la portada y en Premium. YouTube sigue siendo el de TecnoBear,
  https://www.youtube.com/@TecnoBearARG, hasta que haya un canal nuevo (decisión del dueño, encargo 044). No
  inventar otras.

## Evidence on Hand
Imágenes reales de cada herramienta renderizadas por los motores en
`web/assets/herramientas/`. Datos reales del tablero de calidad en `reports/motor.json` y
`reports/web.json`. No hay testimonios, cifras de usuarios, precios ni email de contacto: no
inventarlos. Los mockups de `Proposals/` traen datos de ejemplo (usuarios, cifras) que no son
reales.

## Product Principles
1. El archivo tiene que imprimir bien: la garantía de imprimibilidad es el producto.
2. Todo desde el navegador, sin instalar nada, también en el celular.
3. El modelo 3D es el protagonista; la interfaz lo acompaña.
4. Transparencia: lo que el producto afirma lo verifica el tablero de calidad.
5. Cada generador nuevo entra al catálogo sin rehacer el shell.

## Accessibility & Inclusion
WCAG AA de contraste en ambos temas, navegación por teclado con foco visible,
`prefers-reduced-motion` respetado, sin scroll horizontal en 390 px.
