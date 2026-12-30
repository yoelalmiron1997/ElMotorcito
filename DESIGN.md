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
  primary-pressed: "#38BDF8"
  on-primary: "#082A4D"
  primary-text: "#0061A3"
  focus: "#0061A3"
  canvas-dark: "#041527"
  panel-dark: "#08223D"
  input-dark: "#0F3154"
  hover-dark: "#113659"
  border-dark: "#1E3A5F"
  text-dark: "#F1F5F9"
  text-muted-dark: "#94A3B8"
  primary-dark: "#00A8FF"
  primary-hover-dark: "#38BDF8"
  primary-pressed-dark: "#0088D1"
  on-primary-dark: "#041527"
  primary-text-dark: "#00A8FF"
  focus-dark: "#00A8FF"
  success: "#10B981"
  warning: "#F59E0B"
  error: "#EF4444"
  info: "#818CF8"
  on-status: "#041527"
  success-text: "#065F46"
  warning-text: "#92400E"
  error-text: "#B91C1C"
  info-text: "#4F46E5"
  success-text-dark: "#34D399"
  warning-text-dark: "#FBBF24"
  error-text-dark: "#FCA5A5"
  info-text-dark: "#A5B4FC"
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
    textColor: "{colors.primary-text}"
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

Las 14 páginas del sitio usan este sistema (encargo 044): los colores salen de `web/tokens.css`, la interfaz va en Plus Jakarta Sans y los datos en JetBrains Mono, y el logo es el isotipo de la marca. Dos guardas de la batería lo cuidan: ningún color de interfaz fuera de `tokens.css` (los de la pieza 3D, el visor, el botón de Google y las paletas de las imágenes de perfil están en la tabla `EXCEPCIONES` de `tests/motor/test_guardas_marca.py`) y el contraste AA de las 14 páginas (`tests/web/test_contraste_paginas.py`). Las formas también lo cumplen: los radios (4 / 8 / 12 px y la píldora) salen de `--radius-sm`, `-md`, `-lg` y `-full` de `web/tokens.css`, no queda ningún `clip-path` ni radio de 2 px (`tests/motor/test_esquinas_marca.py`, `tests/web/test_esquinas.py`), y las cuatro imágenes de perfil que estaban en lima (oso, mate, gato y engranaje) van en azul. La autoridad es este documento.

**Mecanismo del tema (decidido, encargo 043):** atributo `data-theme="light" | "dark"` en `<html>`, como ya hace la web (`web/theme.js`, el script previo al pintado de cada página, `web/home.css`, `web/style.css`, `web/calidad/calidad.css`). `html.dark` (clase en `<html>`, Tailwind `darkMode: "class"`) queda solo como notación de los mockups del handoff (`Proposals/FRONTEND_HANDOFF.md`): Tailwind v3.4.17 se compila en el build (`_site/tailwind.css`, sin CDN ni preflight, `darkMode: ["selector", '[data-theme="dark"]']`) consumiendo exclusivamente los tokens de `web/tokens.css` (encargo 075, decisión D2). En los tokens, `:root, [data-theme="light"]` es el claro y `[data-theme="dark"]` el oscuro (sin `:root`, para que una sección pueda forzar un tema); sin atributo manda el claro. Qué tema ve quien entra por primera vez lo decide el script previo al pintado: el del dispositivo (`prefers-color-scheme`) y después lo que elija con el selector (decisión D6, se aplica en #44).

## Overview

**Creative North Star: "El Estudio en el Navegador"**

El Motorcito es una app con una sola página de presentación: la home (`index.html`) cuenta qué es y cómo funciona en tres pasos y lleva al catálogo (`herramientas.html`); de ahí en adelante es una caja de herramientas de fabricación digital que se abre y se usa. La interfaz es un shell persistente (rail lateral, barra superior, contenido) pensado para entrar directo al catálogo, a las colecciones, a los Makes de la comunidad y al tablero de calidad. El protagonista siempre es el modelo 3D (el visor interactivo, la pieza lista para imprimir); la UI lo acompaña sin competir con él.

La identidad viene del isotipo: una "M" isométrica (estructura, precisión, soporte) con un cubo flotante (la pieza generada). De ahí sale el azul: el azul marino de las paredes de la M (`#082A4D`) es la tinta de los textos, el azul vibrante de la parte superior de la M y de la cara iluminada del cubo (`#00A8FF`) es el color de acción en oscuro y el hover en claro, y el azul profundo de la cara en sombra (`#0061A3`) es el azul de texto. El relleno de los botones en claro (`#0095F6`) es de la misma familia, pero no aparece en el logo. Sobre fondo oscuro, las paredes pasan a casi blanco para que la M no se pierda (ver "Logo").

Dos temas con las mismas reglas: **claro** (principal, lienzo blanco con planos de luz) y **oscuro** (estudio nocturno para sesiones largas, donde las piezas iluminadas destacan). Cambian sólo los valores de los tokens, nunca la estructura.

Pilares: precisión sin fricción (controles claros, textos cortos, secciones plegables, mobile-first y a la vez escritorio tipo estudio 3D); el modelo 3D como protagonista; confianza técnica ("listo para imprimir"); comunidad y evolución (cuentas, colecciones, Makes, feedback, tablero de calidad transparente).

**Key Characteristics:**
- App Shell persistente: rail de 240px, barra superior de 56px y, en el celular, barra inferior fija.
- Azul como único color de marca; semánticos (verde, ámbar, rojo, índigo) sólo para estado.
- Separación por contraste tonal entre superficies y bordes de 1px; elevación mínima.
- Plus Jakarta Sans para la interfaz y JetBrains Mono con cifras tabulares para todo dato técnico.
- Radios medidos (4 / 8 / 12px, pills de 9999px sólo en filtros): piezas con chaflán suave, no cápsulas por todos lados.

## Colors

Una rampa neutra azulada con un solo azul de acción. La paleta es la del briefing y del handoff, ajustada donde no cumplía contraste (encargo 043, ver "Desvíos del briefing"). La autoridad es el frontmatter de este documento: si un valor cambia, cambia acá, en la tabla de "Contraste" y en `web/tokens.css` en el mismo PR.

### Tema claro (principal)
- **Canvas** (`#F7F9FB`): fondo de la app.
- **Panel** (`#FFFFFF`): rail, barra superior, tarjetas, modales.
- **Input** (`#ECEEF0`): inputs, pills inactivas, fondo del visor, bloques secundarios.
- **Hover** (`#E6E8EA`): hover de filas, ítems y controles.
- **Borde** (`#BFC7D4`): bordes y divisores de 1px.
- **Texto** (`#082A4D`): azul marino de marca, títulos y texto principal.
- **Texto secundario** (`#3F4752`): labels, subtítulos, placeholders.
- **Primario** (`#0095F6`): relleno de CTA y de pill activa. **Hover** `#00A8FF`. **Pressed** `#38BDF8`. Texto sobre el relleno: **on-primary** `#082A4D`.
- **Azul de texto** (`primary-text`, `#0061A3`): azul usado como texto (enlaces, ítem activo del rail, IDs de spec).
- **Foco** (`focus`, `#0061A3`): anillo de foco.

### Tema oscuro
- **Canvas** `#041527`, **Panel** `#08223D`, **Input / hover de controles** `#0F3154`, **Hover** `#113659`, **Borde** `#1E3A5F`.
- **Texto** `#F1F5F9`, **Texto secundario** `#94A3B8`.
- **Primario** `#00A8FF`, **Hover** `#38BDF8`, **Pressed** `#0088D1`, **on-primary** `#041527`.
- **Azul de texto** `#00A8FF`, **Foco** `#00A8FF`.

### Semánticos (ambos temas)
Los rellenos son iguales en los dos temas; el texto sobre un relleno de estado es **on-status** `#041527`. Para texto o ícono de estado sobre una superficie (canvas, panel, input, hover) se usan las variantes `-text`, que sí cambian con el tema.
- **Éxito** `#10B981`: listo para imprimir, test OK, specs en verde. Texto: `#065F46` claro, `#34D399` oscuro.
- **Advertencia** `#F59E0B`: pared fina, revisar holgura, cuota por agotarse. Texto: `#92400E` claro, `#FBBF24` oscuro.
- **Error** `#EF4444`: malla abierta, límite alcanzado, fallo. Texto: `#B91C1C` claro, `#FCA5A5` oscuro.
- **Info** `#818CF8` (índigo): avisos informativos. Texto: `#4F46E5` claro, `#A5B4FC` oscuro. Es índigo y no azul por la Regla del Azul Único: un "info" azul se confundiría con un enlace o un botón.

### Desvíos del briefing
Todos salen de calcular el contraste (ver "Contraste"):
- **primary-pressed** claro: `#0061A3` → `#38BDF8`. Con texto `#082A4D` (decisión del dueño: azul marino sobre el azul, no blanco), ningún azul más oscuro que `#0095F6` llega a 4,5 (`#0061A3` daba 2,24). El pressed se aclara: junto con el `scale(0.98)` se lee como una tecla que se ilumina. El `#0061A3` pasa a `primary-text` y `focus`.
- **primary-pressed** oscuro: `#0077CC` → `#0088D1` (con `#041527`, `#0077CC` daba 3,95).
- **hover** oscuro: `#133B63` → `#113659` (con el original, el texto secundario daba 4,47 y el azul de texto 4,39 en filas con hover).
- **Nuevos**: `primary-text`, `focus`, `info`, `on-status` y las variantes `-text`. Los semánticos del briefing no sirven como texto en claro (`#10B981` da 2,54 y `#F59E0B` 2,15 sobre blanco); sobre relleno de estado el texto es `#041527` (con `#082A4D` el rojo daba 3,85).

### Named Rules
**Regla del Azul Único.** El azul primario es acción y estado activo: CTA, ítem activo del rail, pill activa, foco, enlaces de acción. No se usa para decorar grandes superficies ni como fondo de secciones.

**Regla del Estado.** Verde, ámbar, rojo e índigo sólo comunican estado (con ícono o texto además del color, nunca sólo color). No se usan como acento de marca.

**Regla del Doble Tema.** Todo componente se escribe con tokens, nunca con hex sueltos. Cada clave de `colors:` del frontmatter es una custom property `--color-<clave>` (`--color-canvas`, `--color-primary`, `--color-on-primary`…). Las claves con sufijo `-dark` no generan nombre propio: son el valor de `--color-<clave sin -dark>` bajo el tema oscuro (`primary: "#0095F6"` y `primary-dark: "#00A8FF"` → `--color-primary` vale `#0095F6` en claro y `#00A8FF` en oscuro); las claves sin pareja `-dark` valen lo mismo en los dos temas. Las tipografías son `--font-ui` y `--font-mono`, con el `fontFamily` de `typography`. Se definen **solo** en `web/tokens.css`, con `:root, [data-theme="light"]` para el claro y `[data-theme="dark"]` para el oscuro; ningún otro CSS los redefine.

Equivalencias con los nombres del handoff y de los mockups (para leerlos; en el código se usan los de la derecha):

| Handoff / mockups | Token |
|---|---|
| `--bg-canvas` | `--color-canvas` |
| `--bg-panel` | `--color-panel` |
| `--bg-input` | `--color-input` |
| `--bg-hover` | `--color-hover` |
| `--border-subtle` | `--color-border` |
| `--text-primary` | `--color-text` |
| `--text-secondary` | `--color-text-muted` |
| `--brand-primary` | `--color-primary` (relleno); como texto, `--color-primary-text`; como anillo, `--color-focus` |
| `--brand-hover` | `--color-primary-hover` |
| `--brand-pressed` | `--color-primary-pressed` (relleno); como texto, `--color-primary-text` |
| `--on-primary` | `--color-on-primary` |
| `--status-ok` | `--color-success` (relleno); como texto, `--color-success-text` |

## Contraste

Relaciones de contraste WCAG 2.x de cada par que usa la paleta, en los dos temas, calculadas con la fórmula de luminancia relativa sobre los HEX del frontmatter (no medidas en pantalla) y redondeadas a dos decimales. Mínimos: **4,5** para `texto` (ningún texto de la UI llega a "texto grande") y **3** para `no-texto` (anillo de foco, WCAG 1.4.11). El test de IDV-002 (`tests/motor/test_identidad.py`) recalcula cada fila desde el frontmatter y falla si un valor no coincide, no llega al mínimo o falta un par obligatorio: si se cambia un HEX, se actualiza esta tabla en el mismo PR.

Superficies: `canvas`, `panel`, `input` y `hover`. El botón primario usa el mismo relleno en reposo y con foco (el foco agrega el anillo, no cambia el relleno), así que `on-primary` sobre `primary` cubre los dos estados.

| Tema | Primer plano | Fondo | Tipo | Relación |
|---|---|---|---|---|
| claro | text | canvas | texto | 13,74 |
| claro | text | panel | texto | 14,50 |
| claro | text | input | texto | 12,46 |
| claro | text | hover | texto | 11,80 |
| claro | text-muted | canvas | texto | 8,91 |
| claro | text-muted | panel | texto | 9,40 |
| claro | text-muted | input | texto | 8,08 |
| claro | text-muted | hover | texto | 7,65 |
| claro | primary-text | canvas | texto | 6,14 |
| claro | primary-text | panel | texto | 6,48 |
| claro | primary-text | input | texto | 5,57 |
| claro | primary-text | hover | texto | 5,28 |
| claro | success-text | canvas | texto | 7,28 |
| claro | success-text | panel | texto | 7,68 |
| claro | success-text | input | texto | 6,61 |
| claro | success-text | hover | texto | 6,26 |
| claro | warning-text | canvas | texto | 6,72 |
| claro | warning-text | panel | texto | 7,09 |
| claro | warning-text | input | texto | 6,10 |
| claro | warning-text | hover | texto | 5,77 |
| claro | error-text | canvas | texto | 6,13 |
| claro | error-text | panel | texto | 6,47 |
| claro | error-text | input | texto | 5,56 |
| claro | error-text | hover | texto | 5,27 |
| claro | info-text | canvas | texto | 5,96 |
| claro | info-text | panel | texto | 6,29 |
| claro | info-text | input | texto | 5,41 |
| claro | info-text | hover | texto | 5,12 |
| claro | on-primary | primary | texto | 4,58 |
| claro | on-primary | primary-hover | texto | 5,55 |
| claro | on-primary | primary-pressed | texto | 6,77 |
| claro | on-status | success | texto | 7,25 |
| claro | on-status | warning | texto | 8,56 |
| claro | on-status | error | texto | 4,89 |
| claro | on-status | info | texto | 6,17 |
| claro | focus | canvas | no-texto | 6,14 |
| claro | focus | panel | no-texto | 6,48 |
| claro | focus | input | no-texto | 5,57 |
| claro | focus | hover | no-texto | 5,28 |
| oscuro | text | canvas | texto | 16,79 |
| oscuro | text | panel | texto | 14,67 |
| oscuro | text | input | texto | 12,07 |
| oscuro | text | hover | texto | 11,30 |
| oscuro | text-muted | canvas | texto | 7,17 |
| oscuro | text-muted | panel | texto | 6,27 |
| oscuro | text-muted | input | texto | 5,16 |
| oscuro | text-muted | hover | texto | 4,83 |
| oscuro | primary-text | canvas | texto | 7,05 |
| oscuro | primary-text | panel | texto | 6,16 |
| oscuro | primary-text | input | texto | 5,07 |
| oscuro | primary-text | hover | texto | 4,74 |
| oscuro | success-text | canvas | texto | 9,57 |
| oscuro | success-text | panel | texto | 8,36 |
| oscuro | success-text | input | texto | 6,88 |
| oscuro | success-text | hover | texto | 6,44 |
| oscuro | warning-text | canvas | texto | 11,02 |
| oscuro | warning-text | panel | texto | 9,63 |
| oscuro | warning-text | input | texto | 7,92 |
| oscuro | warning-text | hover | texto | 7,42 |
| oscuro | error-text | canvas | texto | 9,69 |
| oscuro | error-text | panel | texto | 8,47 |
| oscuro | error-text | input | texto | 6,97 |
| oscuro | error-text | hover | texto | 6,52 |
| oscuro | info-text | canvas | texto | 9,23 |
| oscuro | info-text | panel | texto | 8,06 |
| oscuro | info-text | input | texto | 6,63 |
| oscuro | info-text | hover | texto | 6,21 |
| oscuro | on-primary | primary | texto | 7,05 |
| oscuro | on-primary | primary-hover | texto | 8,59 |
| oscuro | on-primary | primary-pressed | texto | 4,77 |
| oscuro | on-status | success | texto | 7,25 |
| oscuro | on-status | warning | texto | 8,56 |
| oscuro | on-status | error | texto | 4,89 |
| oscuro | on-status | info | texto | 6,17 |
| oscuro | focus | canvas | no-texto | 7,05 |
| oscuro | focus | panel | no-texto | 6,16 |
| oscuro | focus | input | no-texto | 5,07 |
| oscuro | focus | hover | no-texto | 4,74 |

Pares que quedan fuera de la tabla, a propósito:
- **`border`**: es decorativo. Los controles se identifican por su relleno y su rótulo, no por el borde de 1px.
- **Rellenos de estado y `primary` como gráfico**: siempre van con texto o ícono además del color (Regla del Estado), y ese texto sí está en la tabla (`on-status`, `on-primary`, variantes `-text`).
- **Controles deshabilitados**: exentos de contraste en WCAG.

## Logo

Los archivos del dueño están en `tools/marca/originales/`: mismo dibujo, sin los metadatos de Adobe (el repo es público y traían un identificador y un enlace al historial del archivo). Las variantes están en `web/assets/marca/`. Las genera `python tools/marca_exportar.py` leyendo la tabla de acá abajo: si cambia un color, se cambia en la tabla, se vuelve a exportar y se commitean las salidas en el mismo PR. Los tests de IDV-005 comparan los SVG con la tabla y con los originales.

**Regla del Logo.** Recolorear, solo con los colores de esta tabla; redibujar, no. Los trazos son los del original: lo único permitido es mover y escalar el isotipo o el nombre enteros. Cada forma de los SVG lleva `data-pieza` con su clave. "Claro" y "oscuro" nombran el fondo sobre el que va la variante.

| Pieza | Claro | Oscuro |
|---|---|---|
| `m-tapa`: parte superior de la M | `#00A8FF` | `#00A8FF` |
| `m-pared`: las dos paredes de la M | `#082A4D` | `#F1F5F9` |
| `cubo-tapa`: cara superior del cubo | `#E6E8EA` | `#F1F5F9` |
| `cubo-izq`: cara del cubo con luz | `#00A8FF` | `#38BDF8` |
| `cubo-der`: cara del cubo con sombra | `#0061A3` | `#0077CC` |
| `nombre-el`: "El" | `#082A4D` | `#F1F5F9` |
| `nombre-motorcito`: "Motorcito", con el punto de la i | `#0061A3` | `#00A8FF` |
| `nombre-barra`: barra de abajo del nombre | `#00A8FF` | `#38BDF8` |

`#0077CC` es exclusivo del logo: no es un token ni se usa en la interfaz.

**Contraste del logo.** WCAG 1.4.11 exceptúa los logotipos del mínimo de 3:1, así que estos colores no están en la tabla de "Contraste". En claro, sobre `#F7F9FB`, `m-tapa`, `cubo-izq` y `nombre-barra` dan 2,47:1 y `cubo-tapa` 1,16:1 contra el fondo: se aceptó con la opción de color A (decisión del dueño, D8 del encargo 043). En oscuro, sobre `#041527`, todas las piezas pasan 3:1. Las dos caras del cubo se separan al menos 2:1 entre sí (2,48 en claro y 2,17 en oscuro).

**Variantes** (todas con prefijo `elmotorcito-`, salvo `favicon.ico`):

| Archivo | Qué es | Cuándo se usa |
|---|---|---|
| `principal-{claro,oscuro}.svg` | Isotipo arriba del nombre | Portadas y piezas con lugar en alto |
| `horizontal-{claro,oscuro}.svg` | Isotipo a la izquierda del nombre | Cabeceras y pies anchos |
| `logotipo-{claro,oscuro}.svg` | Solo el nombre | Donde el isotipo ya está cerca |
| `isotipo-{claro,oscuro}.svg` | Solo la M con el cubo | Rail, barra superior y espacios chicos, desde 16px |
| `isotipo-tinta.svg`, `isotipo-blanco.svg` | Un solo color (`#082A4D` para fondo claro, `#FFFFFF` para fondo oscuro); las caras se separan por opacidad | Grabado, sellos e impresión a una tinta |
| `isotipo-{claro,oscuro}-{512,192,32}.png` | Isotipo en lienzo cuadrado transparente | Donde no se acepta SVG |
| `favicon.svg`, `favicon.ico` (16, 32 y 48) | Ícono de pestaña; el SVG cambia solo a los colores de fondo oscuro | Todas las páginas |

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

La profundidad es tonal: `canvas` detrás, `panel` encima, `input` hundido, separados por bordes de 1px (`--color-border`) en ambos temas. Las tarjetas y controles no ganan sombra ni se levantan al hover: responden con cambio de fondo (`--color-hover`) o de borde.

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
- **Primario:** fondo `--color-primary`, texto `--color-on-primary` en todos los estados (ver la Regla del Contraste), 8px de radio, 36px de alto en la barra superior (44px en celular), hover `--color-primary-hover`, pressed `--color-primary-pressed`. Uno por región de vista ("Nuevo diseño", "Abrir", "Descargar .3MF").
- **Secundario:** fondo `--color-panel`, borde de 1px, texto `--color-text`; hover `--color-hover`.
- **Foco:** anillo de 2px en `--color-focus` con 2px de separación, visible en todo elemento enfocable.

### Pills y tabs de filtro
Pills de 32px, 9999px de radio, `--color-input` en reposo y `--color-primary` con texto `--color-on-primary` cuando están activas (`aria-pressed` o `aria-selected`). Una sola activa por grupo (Todos, Hogar y Jardín, Eventos, Mascotas, Lotes y Negocio; en Makes: Más votados, Bambu Lab, Multicolor AMS, PLA Matte, PETG).

### Tarjeta de generador
Panel de 12px de radio y borde de 1px. Miniatura isométrica o render real del propio generador (4:3), título, descripción de una línea, tags técnicos en mono y botón "Abrir". Los diez generadores reales: Macetas, Mate con hueco, Sopa de letras 3D, Topper para tortas, Chapitas, Trofeos, Banda de recibida, Llaveros con nombre, Medallas y Llavero desde tu logo. Los renders de cada herramienta viven en `web/assets/herramientas/`; no se usan imágenes de los mockups.

### Rail y navegación
Ítem de 8px de radio, ícono Material Symbols más texto; el activo lleva fondo `--color-input`, texto en `--color-primary-text`, `font-weight` 600, borde sutil y el símbolo con `FILL` 1. En celular, la barra inferior repite las cuatro rutas con ícono y rótulo corto.

### Widget de plan
Anclado al pie del rail. Plan gratis: barra de progreso de la cuota diaria (5 descargas por día por herramienta), enlace a Premium. Plan Premium: badge "Premium · sin límite de descargas". Sin precios (no existen). El texto exacto se define con el dueño del producto.

### Buscador, selector de impresora y toggle de tema
Buscador de 36px con ícono, `--color-input`, atajo `⌘K` en mono. Selector de impresora con punto de estado y valor en mono. El toggle Claro/Oscuro es un botón con `aria-pressed` y nombre accesible; cambia el atributo `data-theme` de `<html>` y guarda la elección (ver Estado).

### KPI y tablas
Tarjetas KPI de 12px de radio con el valor en JetBrains Mono. Tablas de Colecciones y de Trazabilidad: encabezado en `label-sm`, filas separadas por bordes de 1px, hover `--color-hover`, IDs de spec (`AUT-001`, `WEB-004`) en mono y en el azul de texto (`--color-primary-text`), badge `PASS` con relleno `--color-success` y texto `--color-on-status` (el texto, además del color).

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
- **Do** mantener contraste WCAG AA en ambos temas, foco visible en cada control, `prefers-reduced-motion` respetado y cero scroll horizontal en 390px. **Regla del Contraste** (relaciones calculadas con la fórmula WCAG, no medidas en pantalla): el blanco sobre `#0095F6` da ~3,2:1 y sobre `#00A8FF` ~2,6:1, así que **no se usa texto blanco sobre el azul de marca** en ningún tamaño de la UI (para WCAG, "texto grande" empieza en 18,66px en negrita o 24px; ningún botón ni pill llega). Sobre un relleno azul el texto es `--color-on-primary` en reposo, hover, pressed y foco: `#082A4D` en claro (4,58:1 sobre `#0095F6`, el piso: por eso el pressed se aclara a `#38BDF8`) y `#041527` en oscuro (7,05:1 sobre `#00A8FF`). El azul usado como texto (enlaces, ítem activo, IDs de spec) es `--color-primary-text` (`#0061A3` en claro, 6,48:1 sobre blanco; `#00A8FF` en oscuro), nunca `#0095F6` en claro (3,17:1). El texto o ícono de estado sobre una superficie usa las variantes `-text`, y sobre un relleno de estado, `--color-on-status`. Los mockups usan blanco sobre azul: no se copia (decisión del dueño, D4 del encargo 043). Todas las relaciones están en la tabla de "Contraste".
- **Do** conservar HTML, JS con módulos ES sin framework (con Tailwind v3 compilado en el build, sin CDN ni preflight, sobre `web/tokens.css`; decisión D2 del encargo 075), y los `data-testid` existentes, que son contrato con los tests.
- **Do** usar el isotipo "M" isométrica con cubo flotante, sin redibujar y solo con los colores de la tabla "Logo", en la versión que corresponde al fondo.

### Don't:
- **Don't** reutilizar la estética TecnoBear: lima, biseles de 45°, cuadrícula técnica, Barlow Condensed en mayúsculas, radios de 2px.
- **Don't** diseñar la home como landing promocional: la entrada es el catálogo dentro del shell.
- **Don't** usar píldoras en tarjetas o botones; la pill de 9999px es para filtros, avatares y puntos de estado.
- **Don't** agregar glows, neón, backdrop blur ni sombras en tarjetas en reposo.
- **Don't** escribir hex sueltos ni mezclar variantes de tokens de los mockups (`#0f1c23`, `Public Sans`, `#191C1E` como texto principal): se unifica todo bajo los tokens de este documento.
- **Don't** copiar del mockup datos de ejemplo (usuarios, cifras de specs, imágenes de Stitch): los datos salen de Supabase y de los reportes de calidad reales.
- **Don't** depender del CDN de Tailwind en producción; los mockups lo usan sólo como prototipo.
