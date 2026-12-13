# Diseño: marca El Motorcito, logo y paleta

Encargo: `docs/encargos/043-marca-logo-y-paleta.md` (issue #43) · Autor: Arquitecto · Fecha: 2026-12-12

## 1. Requerimiento

**Problema.** La web publicada habla TecnoBear (lima `#c5f05b`, Barlow Condensed, cinco bloques de
tokens que se pisan en `web/style.css`). `DESIGN.md` ya describe el objetivo El Motorcito, pero le
faltan piezas para que #44 lo pueda aplicar sin inventar: tokens consumibles desde CSS, una paleta
que cumpla contraste en todos los estados, las fuentes en el repo y el logo en formatos de uso.

**Decisiones del dueño que este diseño respeta.** D1 (este encargo va primero), D2 (el archivo del
logo lo trae el dueño; el equipo arma variantes y formatos), D3 (#44 es solo colores, nombre y logo
sobre la estructura actual), D4 (texto azul marino `#082A4D` sobre `#0095F6`, no blanco), D5 (el
dueño trae el isotipo y el logo con el nombre, los dos en SVG), D6 (en la primera visita el tema es el
del dispositivo; después manda el selector; se aplica en #44) y D7 (los archivos ya están en
`../Proposals/Logo/Export/`; la paleta de la web no cambia y **el logo se recolorea** con los colores
del briefing; arquitectura define la correspondencia y el dueño la aprueba mirando la lámina).

**Supuestos.**
- Este encargo **no toca ninguna página existente** (CA6). Todo lo nuevo vive en archivos nuevos
  y solo lo usa la lámina; #44 es quien lo enchufa a las páginas.
- La lámina es una página interna del sitio, sin enlace desde el menú y con `noindex`.
- `DESIGN.md` es la autoridad: si un valor cambia, cambia ahí y en `web/tokens.css` en el mismo PR.

**Fuera de alcance.** Aplicar la marca a páginas y renombrar TecnoBear (#44); estructura App-first
(issue futura, D3); íconos Material Symbols (pesan ~3 MB como fuente; se decide con el App Shell);
idioma (#39); feedback (#35); enlazar favicon/íconos en las páginas (#44).

**Criterios** (del encargo, sin cambios): CA1 contraste de cada par y tabla; CA2 tokens = `DESIGN.md`;
CA3 primario en reposo/hover/pressed/foco; CA4 lámina en claro y oscuro sin errores; CA5 logo en
SVG sin `<text>`, PNG 512/192/32, `favicon.ico`, isotipo legible a 16 px; CA6 sin cambios en páginas.

## 2. Dominio y contratos

**Contratos que no se rompen.**
- `data-testid` existentes: ninguno se toca. En particular `btn-tema` y su `data-tema` (test en
  `tests/web/test_web.py:624-649`) siguen igual: este encargo no toca `web/theme.js`.
- Mecanismo de tema actual: `html[data-theme="light"|"dark"]`, puesto antes del primer pintado por el
  script en línea de las 13 páginas (`web/*.html:5`, `web/calidad/index.html:5`) y por
  `licencia.html` (generado en `tools/build_site.py`), con la clave `tb-tema` en `localStorage`.
- Gate de specs (`tools/spec_matrix.py --strict`): toda spec activa con test, todo test con marker.
  El prefijo `MAR` ya es de la marca de agua (`specs/marca.yml`); esta área usa **`IDV`** (identidad
  visual), archivo nuevo `specs/identidad.yml`.
- Nombres heredados (`eden_*`, `EDEN3D_SITE`, marca de agua "Eden3D") quedan como están.

**Contratos nuevos que crea este encargo** (los consume #44):

1. **Nombres de token.** Cada clave de `colors:` del frontmatter de `DESIGN.md` es un custom
   property `--color-<clave>`. Las claves con sufijo `-dark` no generan nombre propio: son el valor
   de `--color-<clave sin -dark>` bajo el tema oscuro. Ejemplo: `primary: "#0095F6"` y
   `primary-dark: "#00A8FF"` → `--color-primary` vale `#0095F6` en claro y `#00A8FF` en oscuro.
   Las claves sin pareja `-dark` valen lo mismo en los dos temas. Tipografías: `--font-ui` y
   `--font-mono`, con el mismo `fontFamily` que `typography` en `DESIGN.md`.
   Se reemplazan los nombres del handoff (`--bg-canvas`, `--brand-primary`…) que hoy cita la
   "Regla del Doble Tema": `DESIGN.md` pasa a usar `--color-*` y deja una tabla de equivalencias
   para quien lea los mockups.
2. **Selectores de tema** en `web/tokens.css`: `:root, [data-theme="light"]` para claro y
   `[data-theme="dark"]` para oscuro (sin `:root`, a propósito: así una sección puede forzar un
   tema y la lámina muestra los dos a la vez). Sin bloque `@media (prefers-color-scheme)`: el tema
   por defecto lo decide el script previo al pintado, no el CSS (ver parte 3).
3. **Solo `web/tokens.css` define `--color-*` y `--font-*`.** Ningún otro CSS de `web/` los define
   (test). Es la guarda contra el sexto bloque que se pisa.
4. **Tabla de contraste** en `DESIGN.md` (sección nueva "Contraste"): una fila por par, con la
   relación calculada. Un test la recalcula desde el frontmatter y falla si un valor no coincide,
   no llega al mínimo o falta un par obligatorio.

**Paleta definitiva** (cambios contra el `DESIGN.md` actual en negrita).

| Clave | Claro | Oscuro (`-dark`) | Uso |
|---|---|---|---|
| canvas | `#F7F9FB` | `#041527` | fondo de la app |
| panel | `#FFFFFF` | `#08223D` | rail, barra, tarjetas, modales |
| input | `#ECEEF0` | `#0F3154` | inputs, pills inactivas, visor |
| hover | `#E6E8EA` | **`#113659`** (era `#133B63`) | hover de filas y controles |
| border | `#BFC7D4` | `#1E3A5F` | bordes decorativos de 1px |
| text | `#082A4D` | `#F1F5F9` | texto principal |
| text-muted | `#3F4752` | `#94A3B8` | labels, subtítulos |
| primary | `#0095F6` | `#00A8FF` | relleno de CTA y pill activa |
| primary-hover | `#00A8FF` | `#38BDF8` | relleno en hover |
| primary-pressed | **`#38BDF8`** (era `#0061A3`) | **`#0088D1`** (era `#0077CC`) | relleno al apretar |
| on-primary | `#082A4D` | `#041527` | texto sobre relleno azul (D4) |
| **primary-text** (nueva) | `#0061A3` | `#00A8FF` | azul usado como texto: enlaces, ítem activo, IDs de spec |
| **focus** (nueva) | `#0061A3` | `#00A8FF` | anillo de foco |
| success / warning / error | `#10B981` / `#F59E0B` / `#EF4444` | iguales | relleno de badge y punto de estado |
| **info** (nueva) | `#818CF8` | igual | relleno de badge informativo |
| **on-status** (nueva) | `#041527` | igual | texto sobre un relleno de estado |
| **success-text** (nueva) | `#065F46` | `#34D399` | texto o ícono de éxito sobre superficies |
| **warning-text** (nueva) | `#92400E` | `#FBBF24` | ídem advertencia |
| **error-text** (nueva) | `#B91C1C` | `#FCA5A5` | ídem error |
| **info-text** (nueva) | `#4F46E5` | `#A5B4FC` | ídem info |

En `components:` del frontmatter, `nav-item-active.textColor` pasa de `{colors.primary-pressed}` a
`{colors.primary-text}`. En la prosa, "Foco: anillo de 2px en `--brand-primary`" pasa a `--color-focus`.

**Pares obligatorios de la tabla de contraste** (por tema; 39 filas por tema, 78 en total).
Superficies = `canvas`, `panel`, `input`, `hover`.
- `texto` (mín. 4,5): `text`, `text-muted`, `primary-text`, `success-text`, `warning-text`,
  `error-text`, `info-text` sobre cada superficie; `on-primary` sobre `primary`, `primary-hover`,
  `primary-pressed` (CA3: el foco no cambia el relleno, así que reposo = foco); `on-status` sobre
  `success`, `warning`, `error`, `info`.
- `no-texto` (mín. 3, WCAG 1.4.11): `focus` sobre cada superficie.

Relaciones (fórmula WCAG 2.x, dos decimales; calculadas con node sobre estos HEX, no medidas en pantalla):

| Tema | Primer plano | Fondo | Tipo | Relación |
|---|---|---|---|---|
| claro | text | canvas / panel / input / hover | texto | 13,74 / 14,50 / 12,46 / 11,80 |
| claro | text-muted | canvas / panel / input / hover | texto | 8,91 / 9,40 / 8,08 / 7,65 |
| claro | primary-text | canvas / panel / input / hover | texto | 6,14 / 6,48 / 5,57 / 5,28 |
| claro | success-text | canvas / panel / input / hover | texto | 7,28 / 7,68 / 6,61 / 6,26 |
| claro | warning-text | canvas / panel / input / hover | texto | 6,72 / 7,09 / 6,10 / 5,77 |
| claro | error-text | canvas / panel / input / hover | texto | 6,13 / 6,47 / 5,56 / 5,27 |
| claro | info-text | canvas / panel / input / hover | texto | 5,96 / 6,29 / 5,41 / 5,12 |
| claro | on-primary | primary / primary-hover / primary-pressed | texto | 4,58 / 5,55 / 6,77 |
| claro | on-status | success / warning / error / info | texto | 7,25 / 8,56 / 4,89 / 6,17 |
| claro | focus | canvas / panel / input / hover | no-texto | 6,14 / 6,48 / 5,57 / 5,28 |
| oscuro | text | canvas / panel / input / hover | texto | 16,79 / 14,67 / 12,07 / 11,30 |
| oscuro | text-muted | canvas / panel / input / hover | texto | 7,17 / 6,27 / 5,16 / 4,83 |
| oscuro | primary-text | canvas / panel / input / hover | texto | 7,05 / 6,16 / 5,07 / 4,74 |
| oscuro | success-text | canvas / panel / input / hover | texto | 9,57 / 8,36 / 6,88 / 6,44 |
| oscuro | warning-text | canvas / panel / input / hover | texto | 11,02 / 9,63 / 7,92 / 7,42 |
| oscuro | error-text | canvas / panel / input / hover | texto | 9,69 / 8,47 / 6,97 / 6,52 |
| oscuro | info-text | canvas / panel / input / hover | texto | 9,23 / 8,06 / 6,63 / 6,21 |
| oscuro | on-primary | primary / primary-hover / primary-pressed | texto | 7,05 / 8,59 / 4,77 |
| oscuro | on-status | success / warning / error / info | texto | 7,25 / 8,56 / 4,89 / 6,17 |
| oscuro | focus | canvas / panel / input / hover | no-texto | 7,05 / 6,16 / 5,07 / 4,74 |

En `DESIGN.md` la tabla va **una fila por par** (columnas `Tema | Primer plano | Fondo | Tipo |
Relación`), no agrupada como acá, para que el test la lea sin ambigüedad. Coma decimal.

Pares que quedan **fuera** de CA1, con el porqué escrito en `DESIGN.md`: `border` (decorativo; los
controles se identifican por relleno y rótulo), los rellenos de estado y `primary` como gráfico
(siempre van con texto o ícono, Regla del Estado), y los controles deshabilitados (exentos en WCAG).

## 3. Diseño técnico

**Dónde viven los tokens: `web/tokens.css`, archivo aparte.** Solo `@font-face`, `--font-*` y
`--color-*`; ningún selector de elemento. `web/style.css` no se toca en este encargo. Convivencia
en #44 (guía, no se implementa acá): cada página enlaza `tokens.css` **antes** de `style.css`, y los
cinco bloques de `style.css` (líneas 2, 19, 27, 371, 385) se reducen a un único bloque de alias
(`--bg: var(--color-canvas)`, `--ink: var(--color-text)`, `--lima: var(--color-primary)`…) hasta que
cada regla use los nombres nuevos. Como `--color-*` es un espacio de nombres que hoy nadie usa en
`web/` (medido: cero apariciones), enlazar `tokens.css` en una página no cambia nada por sí solo.

**Mecanismo del tema: se confirma `html[data-theme]`; `html.dark` queda solo como notación de los
mockups.** Motivos: lo usan 14 scripts previos al pintado, `theme.js`, `home.css`, `style.css`,
`calidad.css` y un test e2e; no usamos Tailwind (y está prohibido su CDN), que es lo único que
pedía la clase. `DESIGN.md` se corrige en PR 1 (sección Estado y toggle). Tema por defecto: hoy
es oscuro sin preferencia guardada; el briefing pone el claro como principal. En el CSS nuevo, sin
atributo manda el claro; quien entra por primera vez ve el tema de su dispositivo (D6): #44 lee
`prefers-color-scheme` en el script previo y escribe el atributo, así el CSS tiene un solo bloque oscuro.

**Color de "info": índigo** (`#818CF8` relleno, `#4F46E5` / `#A5B4FC` como texto). No es azul de
marca (Regla del Azul Único: un "info" azul se confundiría con un enlace o un botón) y no choca con
verde, ámbar y rojo.

**Pressed del primario (CA3).** Con texto `#082A4D` (D4), ningún azul más oscuro que `#0095F6`
llega a 4,5 (el propio `#0095F6` da 4,58: está en el piso). Por eso en claro el pressed **se aclara**:
`#38BDF8` (6,77), un HEX que ya está en la paleta; junto con el `scale(0.98)` que ya pide
`DESIGN.md`, se lee como "tecla que se ilumina". En oscuro el pressed se oscurece a `#0088D1` (4,77
con `#041527`; el `#0077CC` del briefing daba 3,95). El `#0061A3` no se pierde: pasa a
`primary-text` y `focus`, que es el uso que ya le daba `DESIGN.md` como texto.

**Otros ajustes medidos.** `hover-dark` `#133B63` → `#113659`: con el original, `text-muted` daba
4,47 y `primary-text` 4,39 en filas con hover. Los semánticos del briefing no sirven como texto en
claro (`#10B981` 2,54 y `#F59E0B` 2,15 sobre blanco), de ahí las variantes `-text`; sobre relleno
de estado el texto es `on-status` `#041527` (con `#082A4D` el rojo daba 3,85).

**Fuentes.** Plus Jakarta Sans y JetBrains Mono, variables (eje `wght`), subconjunto latin (cubre
á é í ó ú ñ ü ¿ ¡), woff2 en `web/fonts/` junto con su licencia (SIL OFL 1.1), con el mismo patrón
que Inter: `plus-jakarta-sans-latin-wght-normal.woff2`, `jetbrains-mono-latin-wght-normal.woff2`,
`LICENSE-PlusJakartaSans.txt`, `LICENSE-JetBrainsMono.txt`. Origen: los paquetes de Fontsource
(`@fontsource-variable/plus-jakarta-sans` y `@fontsource-variable/jetbrains-mono`), bajados una vez
con `npm pack` en una carpeta temporal; **no** se agregan a `package.json`. En el PR se anotan
versión y sha256 de cada archivo, y en `tokens.css` un comentario con la versión. `font-display:
swap`. Presupuesto: ≤ 80 KB por archivo y ≤ 150 KB entre los dos (test). Las páginas solo los bajan
cuando usan la familia: en este encargo, únicamente la lámina. Sin `preload` hasta #44. Inter y
Barlow se quedan hasta que #44 deje de usarlos.

**Por qué Plus Jakarta Sans + JetBrains Mono** (y no seguir con Inter): las pide el briefing y
`DESIGN.md`; Jakarta es geométrica y con más carácter que Inter a igual legibilidad en 12–14 px, y
la mono con cifras tabulares es la Regla del Dato Técnico. Ambas OFL, alojables sin CDN.

**Lámina de marca: `web/marca/index.html` + `web/marca/lamina.css`**, publicada en `_site/marca/`
(como `web/calidad/`: `build_site.py` copia `web/` entero, no hay que tocarlo). Sin JS propio, sin
`theme.js` (no escribe `tb-tema`), `<meta name="robots" content="noindex">`, sin enlace en el menú.
Enlaza `../tokens.css` y `lamina.css`; `lamina.css` solo usa `var(--color-*)`/`var(--font-*)`.
Muestra los dos temas a la vez: dos columnas (una sobre otra bajo 900 px), cada una un contenedor
con `data-theme="light"` o `data-theme="dark"`. En cada tema:
- Paleta: una muestra por token, con nombre y HEX escrito (el HEX escrito es texto fijo copiado de
  `DESIGN.md`; el test lo compara con el color calculado).
- Tipografías: muestras de headline-lg … body-sm en Jakarta y label-lg … label-sm en Mono con
  cifras tabulares (`0123456789 mm`).
- Ejemplos: botón primario en reposo, hover, pressed y foco (estados fijos por clase, para verlos sin
  interactuar) y uno secundario; tarjeta de generador (miniatura local
  `../assets/herramientas/miniaturas/macetas_600.webp`, título, una línea, tags en mono, "Abrir");
  barra superior de 56 px (lugar del isotipo, "El Motorcito", buscador con `⌘K`, CTA).
- Logo: hasta PR 5, un recuadro rayado `data-testid="marca-logo-pendiente"`. En PR 5 se reemplaza por
  las variantes de ese tema y una fila de isotipos a 16, 32, 36 y 192 px.

`data-testid` nuevos (contrato nuevo, solo de la lámina): `marca-tema-claro`, `marca-tema-oscuro`,
`marca-muestra` (con `data-token="<clave>"`), `marca-tipografias`, `marca-ejemplo-boton`,
`marca-ejemplo-tarjeta`, `marca-ejemplo-barra`, `marca-logo-pendiente` → `marca-logo` en PR 5.

**Logo (PR 5).** Entrada: los dos SVG del dueño (D7), que PR 5 copia sin cambios a
`tools/marca/originales/` (fuera del sitio) para que la exportación se pueda repetir.

*Regla: recolorear sí, redibujar no.* Solo cambian los rellenos. Los `d` y `points` quedan iguales a
los originales; para componer variantes se permite mover y escalar el isotipo o el nombre enteros.

*Correspondencia de colores: PENDIENTE de la elección del dueño; la recomendada es la A.* Todos los HEX
salen del briefing o de `DESIGN.md`. El reemplazo se hace **por pieza, no por HEX**: en el nombre hay
variantes mínimas del mismo azul que un reemplazo exacto dejaría sin recolorear. Cada forma del SVG
exportado lleva `data-pieza` con la clave de la tabla.

| Pieza (`data-pieza`) | HEX original | A claro | A oscuro | B claro | B oscuro | C claro | C oscuro |
|---|---|---|---|---|---|---|---|
| `m-tapa`: parte superior de la M | `#00B8FE` | `#00A8FF` | `#00A8FF` | `#00A8FF` | `#00A8FF` | `#0095F6` | `#38BDF8` |
| `m-pared`: las dos paredes | `#0D2645` | `#082A4D` | `#F1F5F9` | `#082A4D` | `#0061A3` | `#082A4D` | `#F1F5F9` |
| `cubo-tapa`: cara superior | `#E5E5E7` | `#E6E8EA` | `#F1F5F9` | `#E6E8EA` | `#F1F5F9` | `#E6E8EA` | `#F1F5F9` |
| `cubo-izq`: cara con luz | `#01B9FE` | `#00A8FF` | `#38BDF8` | `#0095F6` | `#00A8FF` | `#0095F6` | `#38BDF8` |
| `cubo-der`: cara con sombra | `#015CBC` | `#0061A3` | `#0077CC` | `#0061A3` | `#0061A3` | `#082A4D` | `#0061A3` |
| `nombre-el`: "El" | `#0D2645` | `#082A4D` | `#F1F5F9` | `#082A4D` | `#F1F5F9` | `#082A4D` | `#F1F5F9` |
| `nombre-motorcito`: "Motorcito", con el punto de la i | `#0155B3`, `#0155B4`, `#0155B5`, `#0154B3` | `#0061A3` | `#00A8FF` | `#0095F6` | `#00A8FF` | `#082A4D` | `#F1F5F9` |
| `nombre-barra`: barra de abajo | `#02B9FE` | `#00A8FF` | `#38BDF8` | `#00A8FF` | `#0061A3` | `#0095F6` | `#38BDF8` |

Contraste (fórmula WCAG sobre los HEX, calculado con node). Fondo claro `#F7F9FB`, oscuro `#041527`.

| Relación | Original (claro / oscuro) | A claro | A oscuro | B claro | B oscuro | C claro | C oscuro |
|---|---|---|---|---|---|---|---|
| cubo-izq / cubo-der | 2,88 | 2,48 | 2,17 | 2,05 | 2,48 | 4,58 | 3,03 |
| cubo-tapa / cubo-izq | 1,78 | 2,12 | 1,96 | 2,58 | 2,38 | 2,58 | 1,96 |
| cubo-tapa / cubo-der | 5,12 | 5,28 | 4,25 | 5,28 | 5,92 | 11,80 | 5,92 |
| m-tapa / m-pared | 6,73 | 5,55 | 2,38 | 5,55 | 2,48 | 4,58 | 1,96 |
| m-tapa / fondo | 2,14 / 8,13 | 2,47 | 7,05 | 2,47 | 7,05 | 3,00 | 8,59 |
| m-pared / fondo | 14,42 / 1,21 | 13,74 | 16,79 | 13,74 | 2,84 | 13,74 | 16,79 |
| cubo-tapa / fondo | 1,19 / 14,62 | 1,16 | 16,79 | 1,16 | 16,79 | 1,16 | 16,79 |
| cubo-izq / fondo | 2,12 / 8,21 | 2,47 | 8,59 | 3,00 | 7,05 | 3,00 | 8,59 |
| cubo-der / fondo | 6,11 / 2,85 | 6,14 | 3,95 | 6,14 | 2,84 | 13,74 | 2,84 |
| nombre-el / fondo | 14,42 / 1,21 | 13,74 | 16,79 | 13,74 | 16,79 | 13,74 | 16,79 |
| nombre-motorcito / fondo | 6,74 / 2,59 | 6,14 | 7,05 | 3,00 | 7,05 | 13,74 | 16,79 |
| nombre-barra / fondo | 2,12 / 8,21 | 2,47 | 8,59 | 2,47 | 2,84 | 3,00 | 8,59 |

- **A (recomendada).** La que más respeta los tonos del original en claro: cubo con luz y sombra, y
  "Motorcito" en azul profundo, legible en los dos fondos. Es la única en la que todas las piezas pasan
  3:1 contra el fondo oscuro. Contras: el `#0095F6` de los botones no aparece, y en oscuro las
  paredes de la M pasan a ser lo más claro del dibujo.
- **B.** La más literal con el briefing (`#0095F6` es "la cara iluminada del cubo") y con el nombre del
  color de los botones. Contras: "Motorcito" da 3,00:1 en claro, y en oscuro las paredes dan 2,84:1.
- **C.** El cubo más marcado y el nombre más legible, en un solo color. Contra: pierde los dos colores
  del nombre, que son parte del original.
- **Descartada:** cara cian a `#00A8FF` y cara azul a `#0095F6` (la lectura directa de la guía de D7).
  Las dos caras quedan a 1,21:1 y el cubo se aplana. Por eso la cara con sombra usa un azul más oscuro
  del briefing.
- `#0077CC` (solo en A oscuro) es el "pressed" del briefing, que la paleta de la web reemplazó. Queda
  como color exclusivo del logo: **no** se agrega a `colors:` ni a `tokens.css`.

*Variantes* en `web/assets/marca/`, con prefijo `elmotorcito-`. La lista anterior tenía un solo isotipo
a color, que no alcanza: las paredes marino dan 1,27:1 sobre `#041527`. Ahora toda variante a color
tiene versión clara y oscura:
- SVG a color, `-{claro,oscuro}`: `principal` (isotipo arriba del nombre), `horizontal` (isotipo a la
  izquierda del nombre), `logotipo` (solo el nombre, como el archivo del dueño) e `isotipo`.
- SVG de un color: `isotipo-tinta` (`#082A4D`, para fondo claro) e `isotipo-blanco` (`#FFFFFF`, para
  fondo oscuro). Con un relleno parejo el cubo sería un hexágono liso, así que las caras se separan con
  `fill-opacity`: paredes y `cubo-der` 1; `m-tapa` y `cubo-izq` 0,65; `cubo-tapa` 0,3.
- PNG con fondo transparente: `isotipo-{claro,oscuro}-{512,192,32}.png`, en lienzo cuadrado y centrado.
- Pestaña del navegador: `favicon.ico` (16, 32 y 48, con los colores de la versión clara) y
  `elmotorcito-favicon.svg`, que cambia a los de la oscura con `@media (prefers-color-scheme: dark)`,
  para que la M no se pierda en pestañas oscuras. #44 enlaza los dos.

"Claro" y "oscuro" nombran el **fondo** sobre el que va la variante. Los SVG van sin `<text>`, `<tspan>`,
`<image>`, `<metadata>` ni `href` externos. Rasterizado con `tools/marca_exportar.py`, que usa lo que ya
está en `requirements-dev.txt`: Playwright/Chromium para pasar SVG a PNG y Pillow para el `.ico`. No
corre en el CI; las salidas se commitean. En la prueba de opciones, el isotipo completo se distingue a
16 px a ojo del Arquitecto, así que no se hace una versión simplificada: sería redibujar, y necesitaría
una decisión del dueño. Los `logo-tecnobear*` no se borran (los usan las páginas hasta #44).

*Cambios en `DESIGN.md`, todos en PR 5 (no antes):*
- La regla "sin redibujar ni recolorear" pasa a: "sin redibujar y solo con los colores de la tabla
  Logo, en la versión que corresponde al fondo". Se quita la aclaración de que el archivo no está.
- Sección nueva "Logo", con la tabla `Pieza | Claro | Oscuro` de la opción elegida (una sola, sin las
  alternativas), la lista de variantes y el uso de cada una. Es la fuente del test.
- El párrafo de identidad (de dónde sale el azul) se ajusta a los colores elegidos.

## 4. Riesgos y alternativas

- **Pressed más claro que el reposo (en claro).** No es lo habitual. Alternativas descartadas: texto
  blanco solo al apretar (rompe D4 y cambia el texto en medio del clic); no cambiar el color y solo
  achicar (con `prefers-reduced-motion` el botón no daría ninguna señal); oscurecer y fallar
  contraste (lo que pasa hoy). El dueño lo ve en la lámina; si no le gusta, se cambia un HEX y la
  tabla, y el test dice si el reemplazo cumple.
- **Desvíos del briefing** (`hover-dark`, `primary-pressed`, `-text`, `info`, `focus`): todos
  salen de medir el contraste. Quedan anotados en `DESIGN.md` con el valor anterior y el porqué.
- **Renombrar los tokens del handoff a `--color-*`.** Alternativa: usar `--bg-canvas`,
  `--brand-primary`… como dice hoy la prosa de `DESIGN.md`. Se descarta porque no tienen una regla
  de nombre que el test pueda verificar contra el frontmatter (`text` sería `--text-primary`,
  `primary` sería `--brand-primary`…) y porque el encargo (CA2) ya habla de `--color-…`. Se deja una
  tabla de equivalencias para leer los mockups.
- **Tabla de contraste en `DESIGN.md` y no en un JSON.** Se lee junto al sistema y es la "tabla" que
  pide CA1; el test impide que se desactualice. Costo: unas 80 líneas más en `DESIGN.md`.
- **Selector `[data-theme="dark"]` sin `:root`.** Permite temas por sección (la lámina). Riesgo: que
  alguien ponga `data-theme` en otro elemento sin querer; hoy no hay ningún otro uso (medido). El
  botón de tema usa `data-tema`, no choca.
- **Fuentes nuevas (assets, no dependencias).** Se bajan una vez de Fontsource; no entran en
  `package.json` ni en el CI. Alternativas: Google Fonts por CDN (prohibido: sin CDN), fuentes
  estáticas por peso (más archivos y más peso que la variable). Riesgo de peso: acotado por test.
- **Logo recoloreado (D7).** Riesgo: que quede una pieza con el color viejo o con el de otra. Lo cubren
  el reemplazo por pieza y el test de HEX. Alternativa: usar los colores originales y sumar una segunda
  familia de azules a la web; D7 la descarta.
- **Paredes de la M en claro sobre fondo oscuro.** Es el cambio más visible contra el original.
  Alternativas: azul profundo (opción B: más parecida en la luz, pero 2,84:1 contra el fondo) o dejar el
  marino (1,27:1, no se ve). Lo decide el dueño al elegir la opción.
- **Originales del dueño en el repo.** Son dos SVG (8 KB). Alternativa: leerlos de fuera del repo; se
  descarta porque nadie más podría repetir la exportación ni comprobar que el dibujo no cambió.
- **"Se distingue a 16 px" no se puede probar del todo con un test.** El test chequea lo medible
  (cuadro de 16 px presente, cobertura de píxeles opacos entre 15 % y 85 %, al menos dos colores
  distintos); la legibilidad y los colores los aprueba el dueño mirando la lámina.
- **CA6.** La evidencia es la batería web existente en verde sin tocar ningún archivo de test
  existente, más que el diff de cada PR solo agregue archivos en `web/tokens.css`, `web/fonts/`,
  `web/marca/` y `web/assets/marca/` de lo que hay en `web/` (lo revisa el Analista).

## 5. Fases y pruebas

Specs nuevas en `specs/identidad.yml` (área "Identidad visual", prefijo `IDV`; se suma la fila a la
tabla de áreas de `specs/README.md`). Nacen `pendiente` en PR 1 y cada PR activa las suyas.

| ID | Título | Nivel | Activa en |
|---|---|---|---|
| IDV-001 | Los tokens de `web/tokens.css` son los de `DESIGN.md` y nadie más los define | web | PR 3 |
| IDV-002 | Cada par de la paleta cumple WCAG AA en los dos temas y está en la tabla | web | PR 1 |
| IDV-003 | Las tipografías de marca están en el repo, con licencia y dentro del presupuesto | rendimiento | PR 2 |
| IDV-004 | La lámina de marca muestra paleta, tipografías y ejemplos en claro y oscuro | web | PR 4 |
| IDV-005 | El logo existe en todas sus variantes y formatos | web | PR 5 |

Tests estáticos (sin navegador) en `tests/motor/test_identidad.py`, como el precedente
`tests/motor/test_historial_paginas.py`; el e2e en `tests/web/test_identidad.py`. El cálculo WCAG
vive en el test (una función de 6 líneas), no en `tools/`.

| PR | Qué entra | Specs (ID) | Test automático por criterio | Prueba a mano | Modelo |
|---|---|---|---|---|---|
| 1 | `DESIGN.md`: paleta definitiva (parte 2), claves nuevas en el frontmatter, `nav-item-active` a `primary-text`, sección "Contraste" con la tabla de 78 filas y los pares excluidos, Regla del Doble Tema con `--color-*` + tabla de equivalencias con el handoff, `data-theme` en vez de `html.dark` (Estado y toggle), Regla del Contraste actualizada. `specs/identidad.yml` (IDV-001…005, pendientes salvo IDV-002), fila en `specs/README.md`. | IDV-002 activa | **CA1/CA3** `test_contraste_de_la_tabla`: lee frontmatter (PyYAML) y tabla; para cada fila recalcula la relación, exige ≥ 4,5 (texto) o ≥ 3 (no-texto) y \|anotada − calculada\| < 0,01; exige que estén todos los pares obligatorios de la parte 2 en los dos temas (incluidos `on-primary` sobre `primary`, `primary-hover` y `primary-pressed`); valida la fórmula con dos valores conocidos (negro/blanco = 21; `#0095F6`/blanco = 3,17). | Romper a propósito: poner `primary-pressed: "#0061A3"` y mostrar el rojo. | opus (cambio de contrato) |
| 2 | Fuentes: dos woff2 + dos licencias en `web/fonts/`; crea `web/tokens.css` con los `@font-face` y `--font-ui` / `--font-mono` (valores de `typography` en `DESIGN.md`). Versión y sha256 en la descripción del PR. | IDV-003 activa | `test_fuentes_de_marca`: existen los dos woff2 con firma `wOF2`, cada uno ≤ 80 KB y suma ≤ 150 KB, existe su `LICENSE-*.txt` con "SIL OPEN FONT LICENSE", cada `@font-face` de `tokens.css` apunta a un archivo existente con `font-display: swap`, y ningún `url(` de `tokens.css` es absoluto (sin CDN). | — | sonnet |
| 3 | `web/tokens.css`: bloques `:root, [data-theme="light"]` y `[data-theme="dark"]` con todos los `--color-*` de la parte 2 y `color-scheme`. | IDV-001 activa | **CA2** `test_tokens_igual_a_design`: por cada clave del frontmatter, `--color-<clave>` en el bloque claro con su valor; por cada `<clave>-dark`, `--color-<clave>` en el bloque oscuro; sin `--color-*` de más ni de menos (HEX sin distinguir mayúsculas); `--font-*` = `fontFamily` de `DESIGN.md`. `test_solo_tokens_define_colores`: ningún otro `.css` ni `<style>` de `web/` declara `--color-` o `--font-`. | Romper: cambiar un HEX en `tokens.css`. | sonnet |
| 4 | Lámina: `web/marca/index.html` + `web/marca/lamina.css` según la parte 3, con lugar marcado para el logo. Línea en el README (sección de marca: dónde están `DESIGN.md`, `tokens.css` y la lámina). | IDV-004 activa | **CA4** `test_lamina_de_marca` (Playwright sobre `_site`, `open_app(..., path="marca/")`): sin errores de consola; existen `marca-tema-claro` y `marca-tema-oscuro`, y en cada uno una `marca-muestra` por token cuyo color calculado (`getComputedStyle`) es igual al HEX escrito y al valor de `DESIGN.md` para ese tema; `marca-tipografias` con `document.fonts.check` verdadero para Jakarta y Mono después de `document.fonts.ready`; los tres `marca-ejemplo-*` visibles en cada tema; el texto del botón primario en pressed tiene color `on-primary`; todas las peticiones son del mismo origen; a 390 px de ancho, sin scroll horizontal. **CA6**: la batería `tests/web` completa en verde, sin tocar archivos de test existentes. | Abrir `_site/marca/` y mirar los dos temas; captura en el PR para el dueño. | sonnet |
| 5 | **Empieza cuando el dueño elige la opción de color (recomendada: A, pendiente).** Primer paso: dejar en la parte 3 solo la correspondencia elegida. Originales en `tools/marca/originales/`, `tools/marca_exportar.py`, variantes y formatos en `web/assets/marca/`; la lámina cambia el lugar marcado por las variantes y la fila de tamaños (16/32/36/192); `DESIGN.md`: sección "Logo", regla de recoloreo y párrafo de identidad (parte 3). Se amplía el criterio de IDV-005 en `specs/identidad.yml` con los colores permitidos y las versiones clara y oscura. | IDV-005 activa | **CA5** `test_logo_variantes`: existen todos los archivos de la parte 3; ningún SVG tiene `<text>`, `<tspan>`, `<image>`, `<metadata>` ni `href` a otro origen; PNG de 512×512, 192×192 y 32×32 con canal alfa (Pillow); `favicon.ico` con cuadros de 16, 32 y 48; el cuadro de 16 tiene entre 15 % y 85 % de píxeles opacos y al menos dos colores distintos. **D7** `test_logo_colores_permitidos`: lee la tabla "Logo" de `DESIGN.md`; en cada SVG a color, toda forma tiene `data-pieza` conocida y un `fill` hexadecimal igual al de su pieza en esa versión (sin distinguir mayúsculas), y no hay otro color en `fill`, `stroke`, `stop-color` ni `style`; los de un color usan solo `#082A4D` o solo `#FFFFFF`; el favicon SVG usa los de claro, y dentro de su `@media` los de oscuro; `cubo-izq` / `cubo-der` ≥ 2:1 en las dos versiones. `test_logo_sin_redibujar`: los `d`, `points` y círculos de cada variante son los de los originales. `test_lamina_de_marca` se actualiza: `marca-logo` visible en los dos temas, imágenes cargadas (`naturalWidth > 0`). | Romper: dejar un `#0155B5` original en el nombre y mostrar el rojo. **El dueño aprueba en la lámina los colores (claro y oscuro) y la fila de 16 px antes de integrar.** | opus |

**Orden de integración.** PR 1 y PR 2 en paralelo (los dos crean `specs/identidad.yml` y
`tests/motor/test_identidad.py`: el segundo en entrar mergea la base y une los dos) → PR 3 (necesita las
claves de PR 1 y el archivo que crea PR 2) → PR 4 → PR 5 (los archivos del logo ya están; espera que el
dueño elija la opción de color).
Los PR 1 a 4 no dependen de esa elección y alcanzan para desbloquear la parte de colores y tipografía de #44;
el logo de #44 espera a PR 5.

Tamaño estimado: PR 1 ~300 líneas (casi todo `DESIGN.md` y la tabla), PR 2 ~80 + binarios,
PR 3 ~150, PR 4 ~350, PR 5 ~350 + binarios y SVG.

## 6. Impacto en el usuario

- **Para quien usa la web: nada cambia en este encargo** (CA6). No va entrada en Novedades: lo
  visible llega con #44, y ahí sí se anuncia.
- README: una línea en PR 4 sobre dónde vive la marca (`DESIGN.md`, `web/tokens.css`, `/marca/`).
- Aviso al dueño: al integrarse PR 4, la Coordinadora le pasa el enlace a la lámina para que la mire
  en claro y oscuro (en especial el botón al apretarlo, el índigo de "info" y los ajustes de la parte 2).
  Antes de que se integre PR 5, aprueba en la lámina los colores del logo y la fila de 16 px.

**Preguntas para el dueño**
1. *Formato del logo.* Cerrada por D5: isotipo y logo con el nombre, los dos en SVG (ya están, D7).
2. *Tema al entrar por primera vez.* Cerrada por D6: el del dispositivo; lo aplica #44.
3. *Colores del logo (abierta, bloquea solo PR 5).* Mirando la imagen de opciones: (a) A, la más
   parecida al original (recomendada); (b) B, con el azul de los botones; (c) C, la de más contraste.
