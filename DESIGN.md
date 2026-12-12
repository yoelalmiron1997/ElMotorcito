---
name: El Motorcito
description: Plataforma App-first de generadores 3D paramétricos para impresión 3D, en azul, con tema claro y oscuro.
colors:
  canvas: "#F7F9FB"
  panel: "#FFFFFF"
  input: "#ECEEF0"
  hover: "#E6E8EA"
  border: "#BFC7D4"
  text: "#082A4D"
  text-muted: "#3F4752"
  primary: "#0095F6"
  primary-hover: "#00A8FF"
  primary-pressed: "#0061A3"
  on-primary: "#082A4D"
  canvas-dark: "#041527"
  panel-dark: "#08223D"
  input-dark: "#0F3154"
  hover-dark: "#133B63"
  border-dark: "#1E3A5F"
  text-dark: "#F1F5F9"
  text-muted-dark: "#94A3B8"
  primary-dark: "#00A8FF"
  primary-hover-dark: "#38BDF8"
  primary-pressed-dark: "#0077CC"
  on-primary-dark: "#041527"
  success: "#10B981"
  warning: "#F59E0B"
  error: "#EF4444"
typography:
  headline-lg:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "32px"
    fontWeight: 700
    lineHeight: "40px"
    letterSpacing: "-0.02em"
  headline-md:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "24px"
    fontWeight: 600
    lineHeight: "32px"
    letterSpacing: "-0.01em"
  headline-sm:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: "28px"
  body-lg:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: "24px"
  body-md:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: "20px"
  body-sm:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: "16px"
  label-lg:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: "20px"
    fontFeature: "\"tnum\""
  label-md:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: "16px"
    fontFeature: "\"tnum\""
  label-sm:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "11px"
    fontWeight: 500
    lineHeight: "14px"
    fontFeature: "\"tnum\""
rounded:
  sm: "4px"
  md: "8px"
  lg: "12px"
  full: "9999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  gutter: "16px"
  margin: "24px"
  rail-width: "240px"
  topbar-height: "56px"
  right-rail: "300px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
    padding: "0 14px"
    height: "36px"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-primary-pressed:
    backgroundColor: "{colors.primary-pressed}"
  button-secondary:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "36px"
  filter-pill:
    backgroundColor: "{colors.input}"
    textColor: "{colors.text-muted}"
    typography: "{typography.label-md}"
    rounded: "{rounded.full}"
    padding: "0 12px"
    height: "32px"
  filter-pill-active:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
  search-input:
    backgroundColor: "{colors.input}"
    textColor: "{colors.text}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.md}"
    padding: "0 12px 0 36px"
    height: "36px"
  nav-rail:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text-muted}"
    width: "{spacing.rail-width}"
  nav-item-active:
    backgroundColor: "{colors.input}"
    textColor: "{colors.primary-pressed}"
    rounded: "{rounded.md}"
  top-bar:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
    height: "{spacing.topbar-height}"
  generator-card:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
    padding: "16px"
  tag:
    backgroundColor: "{colors.input}"
    textColor: "{colors.text-muted}"
    typography: "{typography.label-sm}"
    rounded: "{rounded.sm}"
    padding: "2px 6px"
  modal:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
---

# Design System: El Motorcito

## Estado

El sitio publicado todavía usa el sistema anterior (TecnoBear: verde lima sobre fondo oscuro industrial, Barlow Condensed e Inter), que vive en `web/style.css` y `web/home.css`. Este documento describe el sistema objetivo de El Motorcito (azul, App-first, claro y oscuro). Hasta que se haga el refactor App-first, el sitio no lo cumple; para trabajo nuevo, la autoridad es este documento y no esos CSS.

Pendiente, a definir por arquitectura: cómo se activa el tema oscuro. El handoff (`Proposals/FRONTEND_HANDOFF.md`) pide `html.dark` (clase en `<html>`, como en los mockups con Tailwind `darkMode: "class"`); la web actual usa `html[data-theme="light"]` (`web/theme.js`, `web/home.css`, `web/style.css`, `web/calidad/calidad.css`). Este documento usa `html.dark` como notación, pero la decisión final (y la migración de `theme.js` y del selector de tema) no está tomada.

## Overview

**Creative North Star: "El Estudio en el Navegador"**

El Motorcito es una app, no una landing: una caja de herramientas de fabricación digital que se abre y se usa. La interfaz es un shell persistente (rail lateral, barra superior, contenido) pensado para entrar directo al catálogo, a las colecciones, a los Makes de la comunidad y al tablero de calidad. El protagonista siempre es el modelo 3D (el visor interactivo, la pieza lista para imprimir); la UI lo acompaña sin competir con él.

La identidad viene del isotipo: una "M" isométrica (estructura, precisión, soporte) con un cubo flotante (la pieza generada). De ahí sale el azul: el azul marino profundo de las paredes de la M como tinta y fondo oscuro, el azul vibrante de la cara iluminada del cubo como color de acción y el cian eléctrico de la cara superior como acento.

Dos temas con las mismas reglas: **claro** (principal, lienzo blanco con planos de luz) y **oscuro** (estudio nocturno para sesiones largas, donde las piezas iluminadas destacan). Cambian sólo los valores de los tokens, nunca la estructura.

Pilares: precisión sin fricción (controles claros, textos cortos, secciones plegables, mobile-first y a la vez escritorio tipo estudio 3D); el modelo 3D como protagonista; confianza técnica ("listo para imprimir"); comunidad y evolución (cuentas, colecciones, Makes, feedback, tablero de calidad transparente).

**Key Characteristics:**
- App Shell persistente: rail de 240px, barra superior de 56px y, en el celular, barra inferior fija.
- Azul como único color de marca; semánticos (verde, ámbar, rojo) sólo para estado.
- Separación por contraste tonal entre superficies y bordes de 1px; elevación mínima.
- Plus Jakarta Sans para la interfaz y JetBrains Mono con cifras tabulares para todo dato técnico.
- Radios medidos (4 / 8 / 12px, pills de 9999px sólo en filtros): piezas con chaflán suave, no cápsulas por todos lados.

## Colors

Una rampa neutra azulada con un solo azul de acción. Los hex son los del briefing y del handoff; en caso de duda manda `Proposals/FRONTEND_HANDOFF.md`, sección 2.

### Tema claro (principal)
- **Canvas** (`#F7F9FB`): fondo de la app.
- **Panel** (`#FFFFFF`): rail, barra superior, tarjetas, modales.
- **Input** (`#ECEEF0`): inputs, pills inactivas, fondo del visor, bloques secundarios.
- **Hover** (`#E6E8EA`): hover de filas, ítems y controles.
- **Borde** (`#BFC7D4`): bordes y divisores de 1px.
- **Texto** (`#082A4D`): azul marino de marca, títulos y texto principal.
- **Texto secundario** (`#3F4752`): labels, subtítulos, placeholders.
- **Primario** (`#0095F6`): CTA, estados activos, foco. **Hover** `#00A8FF`. **Pressed** `#0061A3`.

### Tema oscuro
- **Canvas** `#041527`, **Panel** `#08223D`, **Input / hover de controles** `#0F3154`, **Hover** `#133B63`, **Borde** `#1E3A5F`.
- **Texto** `#F1F5F9`, **Texto secundario** `#94A3B8`.
- **Primario** `#00A8FF`, **Hover** `#38BDF8`, **Pressed** `#0077CC`.

### Semánticos (ambos temas)
- **Éxito** `#10B981`: listo para imprimir, test OK, specs en verde.
- **Advertencia** `#F59E0B`: pared fina, revisar holgura, cuota por agotarse.
- **Error** `#EF4444`: malla abierta, límite alcanzado, fallo.

### Named Rules
**Regla del Azul Único.** El azul primario es acción y estado activo: CTA, ítem activo del rail, pill activa, foco, enlaces de acción. No se usa para decorar grandes superficies ni como fondo de secciones.

**Regla del Estado.** Verde, ámbar y rojo sólo comunican estado (con ícono o texto además del color, nunca sólo color). No se usan como acento de marca.

**Regla del Doble Tema.** Todo componente se escribe con tokens (`--bg-canvas`, `--bg-panel`, `--bg-input`, `--bg-hover`, `--border-subtle`, `--text-primary`, `--text-secondary`, `--brand-primary`, `--brand-hover`, `--brand-pressed`, `--on-primary`, `--status-ok`), definidos en `:root` y redefinidos bajo el selector del tema oscuro. Prohibido escribir hex sueltos en componentes.

## Typography

**Fuente de interfaz:** Plus Jakarta Sans (400, 500, 600, 700, 800).
**Fuente técnica:** JetBrains Mono (400, 500, 600, 700) con `font-variant-numeric: tabular-nums`.
**Iconos:** Material Symbols Outlined (`opsz` 20, `wght` 400, `FILL` 0; `FILL` 1 en el ítem activo del rail).

**Carácter:** una geométrica limpia y legible en paneles y en el celular, más una monoespaciada para todo lo que se mide.

### Hierarchy
- **Headline LG** (Jakarta 700, 32/40, -0.02em; en celular 24/32): título de página ("Catálogo de Generadores").
- **Headline MD** (600, 24/32, -0.01em): títulos de sección.
- **Headline SM** (600, 20/28): títulos de tarjeta destacada, paneles.
- **Body LG** (400, 16/24): texto corrido.
- **Body MD** (400, 14/20): descripciones de tarjeta, botones, ítems del rail.
- **Body SM** (400, 12/16): notas, subtítulos de lista, input del buscador.
- **Label LG / MD / SM** (JetBrains Mono 500, 14 / 12 / 11): medidas (mm, capas), IDs de spec, contadores, tags (`3MF`, `AMS`, `Sin soportes`, `STL`), atajos (`⌘K`), versión.

### Named Rules
**Regla del Dato Técnico.** Todo número que el maker compara o copia (mm, capas, cantidades, cuotas, IDs, versiones) va en JetBrains Mono con cifras tabulares. El texto de interfaz nunca va en mono.

**Regla de la Voz Corta.** Textos cortos, sin tecnicismos de más; los datos exactos aparecen cuando el maker los necesita. Español rioplatense ("Elegís", "personalizás", "bajás").

## Layout

**App Shell** compartido por todas las vistas:
- **Rail izquierdo** (240px, sticky, visible desde `md`): cabecera de marca (isotipo de 32–36px, "El Motorcito" y badge mono de versión), cuatro rutas (Explorar, Mis Colecciones, Makes de la comunidad, Tablero de Calidad), bloque opcional de Recientes (los últimos 3 diseños) y, anclado abajo, el widget de plan y la fila de perfil (avatar, usuario e impresora configurada).
- **Barra superior** (56px, sticky): a la izquierda, menú hamburguesa en celular y buscador global con atajo `⌘K`; a la derecha, selector de impresora activa, botón Feedback, toggle Claro/Oscuro y el CTA primario de la vista ("Nuevo diseño", "Subir mi Make").
- **Barra inferior móvil** (bajo `md`): fija, con las cuatro rutas.
- **Contenido**: columna principal con padding de 24px (16px en celular). Vistas con panel derecho (Colecciones, Makes) usan un rail de 300px desde `xl`.

**Grillas.** Catálogo de generadores en 4 columnas desde `xl`, 2–3 intermedias, 1 en celular; feed de Makes en 1 / 2 / 3 columnas; KPI en una fila de 3 o 4 tarjetas. Espaciado en pasos de 4 y 8px (4, 8, 16, 24, 32), gutter de 16px.

**Responsive.** Mobile-first. Sin scroll horizontal en 390px; las tablas (colecciones, trazabilidad) pasan a filas apiladas o a un contenedor con scroll propio. Objetivos táctiles de al menos 44px en celular.

**Vistas.** Explorar (catálogo con tabs por categoría, orden y tira de últimos Makes), Mis Colecciones (KPI, tabla de diseños guardados, actividad y feedback), Makes de la comunidad + Feedback (filtros, feed, ideas con voto) y Tablero de Calidad (KPI, matriz de trazabilidad, historial de versiones). El estudio de cada generador (visor 3D más panel de parámetros) reutiliza el mismo shell y tokens.

## Elevation & Depth

La profundidad es tonal: `canvas` detrás, `panel` encima, `input` hundido, separados por bordes de 1px (`--border-subtle`) en ambos temas. Las tarjetas y controles no ganan sombra ni se levantan al hover: responden con cambio de fondo (`--bg-hover`) o de borde.

Sombras sólo en capas flotantes: modales, menús desplegables, toasts y el panel del menú móvil, suaves y cortas. Sin glows, sin halos de neón. Un blur de fondo no se usa.

### Named Rules
**Regla de Plano y Borde.** Si algo se distingue del fondo, se distingue por tono y borde de 1px; si hace falta una sombra, es porque flota sobre el contenido.

## Shapes

Geometría semi-redondeada, como una pieza impresa con chaflán suave:
- **4px** (`sm`): tags, badges, checkboxes.
- **8px** (`md`): botones, inputs, ítems del rail, miniaturas de lista.
- **12px** (`lg`): tarjetas, paneles, modales, contenedores del visor.
- **9999px** (`full`): pills de filtro, avatares, indicadores de estado (puntos).

El isotipo se usa a 32–36px con radio 8px en el rail; sin recortes en diagonal ni biseles.

## Components

### Botones
- **Primario:** fondo `--brand-primary`, texto `--on-primary` (ver la Regla del Contraste), 8px de radio, 36px de alto en la barra superior (44px en celular), hover `--brand-hover`, pressed `--brand-pressed`. Uno por región de vista ("Nuevo diseño", "Abrir", "Descargar .3MF").
- **Secundario:** fondo `--bg-panel`, borde de 1px, texto `--text-primary`; hover `--bg-hover`.
- **Foco:** anillo de 2px en `--brand-primary` con 2px de separación, visible en todo elemento enfocable.

### Pills y tabs de filtro
Pills de 32px, 9999px de radio, `--bg-input` en reposo y `--brand-primary` con texto `--on-primary` cuando están activas (`aria-pressed` o `aria-selected`). Una sola activa por grupo (Todos, Hogar y Jardín, Eventos, Mascotas, Lotes y Negocio; en Makes: Más votados, Bambu Lab, Multicolor AMS, PLA Matte, PETG).

### Tarjeta de generador
Panel de 12px de radio y borde de 1px. Miniatura isométrica o render real del propio generador (4:3), título, descripción de una línea, tags técnicos en mono y botón "Abrir". Los diez generadores reales: Macetas, Mate con hueco, Sopa de letras 3D, Topper para tortas, Chapitas, Trofeos, Banda de recibida, Llaveros con nombre, Medallas y Llavero desde tu logo. Los renders de cada herramienta viven en `web/assets/herramientas/`; no se usan imágenes de los mockups.

### Rail y navegación
Ítem de 8px de radio, ícono Material Symbols más texto; el activo lleva fondo `--bg-input`, texto en `--brand-pressed` en claro y `--brand-primary` en oscuro, `font-weight` 600, borde sutil y el símbolo con `FILL` 1. En celular, la barra inferior repite las cuatro rutas con ícono y rótulo corto.

### Widget de plan
Anclado al pie del rail. Plan gratis: barra de progreso de la cuota diaria (5 descargas por día por herramienta), enlace a Premium. Plan Premium: badge "Premium · sin límite de descargas". Sin precios (no existen). El texto exacto se define con el dueño del producto.

### Buscador, selector de impresora y toggle de tema
Buscador de 36px con ícono, `--bg-input`, atajo `⌘K` en mono. Selector de impresora con punto de estado y valor en mono. El toggle Claro/Oscuro es un botón con `aria-pressed` y nombre accesible; su mecanismo (clase o atributo) está pendiente (ver Estado).

### KPI y tablas
Tarjetas KPI de 12px de radio con el valor en JetBrains Mono. Tablas de Colecciones y de Trazabilidad: encabezado en `label-sm`, filas separadas por bordes de 1px, hover `--bg-hover`, IDs de spec (`AUT-001`, `WEB-004`) en mono y en el azul de texto (`--brand-pressed` en claro, `--brand-primary` en oscuro), badge `PASS` en `--status-ok` con texto además del color.

### Feed de Makes y Feedback
Tarjeta con foto de la pieza impresa, badge de impresora y filamento en mono, usuario del maker, enlace "Abrir base" al generador de origen y contador de votos. Las fotos se suben sin datos EXIF/GPS (se borran antes de subir) y con límite diario; la nota técnica se muestra en mono. Ideas de Feedback con botón de voto y pill de estado.

### Toast y modal
Toast abajo a la derecha, con `role="status"`; modal en panel de 12px con sombra corta y fondo plano sin blur. Ambos cierran con teclado.

### Motion
Transiciones cortas (120–200 ms) de color y fondo; el único desplazamiento es un `scale(0.98)` al presionar un botón primario. Las animaciones del visor 3D (despiece, giro, agua) son parte del producto. `prefers-reduced-motion` apaga transiciones y animaciones de interfaz, y el visor no arranca animaciones automáticas.

## Do's and Don'ts

### Do:
- **Do** construir toda pantalla nueva sobre el App Shell (rail de 240px, barra de 56px, barra inferior móvil) y sobre los tokens de ambos temas.
- **Do** usar azul sólo para acción y estado activo, y los semánticos sólo para estado, siempre con texto o ícono además del color.
- **Do** componer los datos técnicos (mm, capas, IDs, cuotas) en JetBrains Mono con cifras tabulares.
- **Do** separar superficies por tono y bordes de 1px; sombras sólo en capas flotantes.
- **Do** mantener contraste WCAG AA en ambos temas, foco visible en cada control, `prefers-reduced-motion` respetado y cero scroll horizontal en 390px. **Regla del Contraste** (relaciones calculadas con la fórmula WCAG, no medidas en pantalla): el blanco sobre `#0095F6` da ~3,2:1 y sobre `#00A8FF` ~2,6:1, así que **no se usa texto blanco sobre el azul de marca** en ningún tamaño de la UI (para WCAG, "texto grande" empieza en 18,66px en negrita o 24px; ningún botón ni pill llega). Sobre un relleno azul el texto es `--on-primary`: `#082A4D` en claro (~4,6:1 sobre `#0095F6`) y `#041527` en oscuro (~7,0:1 sobre `#00A8FF`). En tema claro, el azul usado como texto (enlaces, ítem activo, IDs de spec) es `--brand-pressed` (`#0061A3`, ~6,5:1 sobre blanco), nunca `#0095F6` (~3,2:1). Los mockups usan blanco sobre azul: si el dueño prefiere texto blanco, el relleno tiene que pasar a `#0061A3`; queda a decidir.
- **Do** conservar HTML, CSS y JS sin framework y con módulos ES, y los `data-testid` existentes, que son contrato con los tests.
- **Do** usar el isotipo "M" isométrica con cubo flotante, sin redibujar ni recolorear, cuando el archivo del logo esté en el repo (hoy sólo existe `web/assets/marca/logo-tecnobear.svg`, de la marca anterior).

### Don't:
- **Don't** reutilizar la estética TecnoBear: lima, biseles de 45°, cuadrícula técnica, Barlow Condensed en mayúsculas, radios de 2px.
- **Don't** diseñar la home como landing promocional: la entrada es el catálogo dentro del shell.
- **Don't** usar píldoras en tarjetas o botones; la pill de 9999px es para filtros, avatares y puntos de estado.
- **Don't** agregar glows, neón, backdrop blur ni sombras en tarjetas en reposo.
- **Don't** escribir hex sueltos ni mezclar variantes de tokens de los mockups (`#0f1c23`, `Public Sans`, `#191C1E` como texto principal): se unifica todo bajo los tokens de este documento.
- **Don't** copiar del mockup datos de ejemplo (usuarios, cifras de specs, imágenes de Stitch): los datos salen de Supabase y de los reportes de calidad reales.
- **Don't** depender del CDN de Tailwind en producción; los mockups lo usan sólo como prototipo.
