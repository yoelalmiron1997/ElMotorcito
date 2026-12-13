# Diseño: la marca El Motorcito en todas las páginas

Encargo: `docs/encargos/044-marca-en-las-paginas.md` (issue #44) · Autor: Arquitecto · Fecha: 2026-12-13
Base medida: `71074dc`. Sigue a `docs/disenos/043-marca-logo-y-paleta.md`.

## 1. Requerimiento

**Problema.** Las 12 páginas se ven y se nombran TecnoBear. La marca nueva está en el repo
(`web/tokens.css`, `web/assets/marca/elmotorcito-*`) y solo la usa la lámina.

**Decisiones del dueño que se respetan.** D1 (los enlaces a `@tecnobearr` no cambian), D2 (el lema
sale y no se reemplaza), D3 (miniaturas al azul; el dueño las aprueba antes), D4 (marca de agua: #72),
D5 (logo imprimible: #71), D6 (dominio y repo: #73). Del encargo 043: D3 (este encargo no cambia la
estructura), D4 (texto marino sobre azul) y D6 (en la primera visita, el tema del dispositivo).

**Supuestos.** S1 y S2 del encargo, más:
- S3: `web/calidad/index.html` y `licencia.html` (la genera `tools/build_site.py`) también cambian.
- S4: son 20 miniaturas, no 10: cada una tiene su `_600` (tarjeta) y la de 1200 px (pop-up y pantallas densas).
- S5: cuatro motores (macetas, mate, sopa, topper) firman "Eden3D" en los metadatos, no "TecnoBear".
  CA9 pide que digan El Motorcito, así que cambian los dos nombres.

**Fuera de alcance.** Lo que lista el encargo. Además: el texto de `LICENSE` (es legal y nombra la marca
grabada: va con #72), el prefijo `Eden3D-` de los archivos de macetas (pregunta P3) y `.impeccable/`.

**Criterios.** CA1 a CA10 del encargo, sin cambios. La parte 5 dice qué test cubre cada uno.

### Preguntas para el dueño: contestadas el 2026-12-13, las tres con la opción 1

P1 y P2 van en el PR 8; P3 va en #72. Queda el texto original de cada pregunta.

- **P1. Esquinas cortadas en diagonal y bordes casi rectos.** `DESIGN.md` los prohíbe (son de TecnoBear),
  pero el encargo no cambia formas. (Quedan como están.)
  1. *Recomendada:* pasarlas a las esquinas redondeadas de la marca, en un PR chico al final (PR 8).
  2. Dejarlas hasta el rediseño de pantallas.
- **P2. Imágenes de perfil en verde lima** (oso, mate, gato y engranaje). Puede haber usuarios que ya las
  eligieron. (Quedan como están, anotadas como excepción.)
  1. *Recomendada:* mismos dibujos, en azul. Quien ya eligió una la ve en azul.
  2. Dejarlas en verde.
- **P3. Los archivos de macetas se bajan como `Eden3D-ROMBO-S-….3mf`.** (Quedan como están.)
  1. *Recomendada:* cambiarlo en #72, junto con la marca grabada, que es el mismo nombre.
  2. Cambiarlo ahora (un PR más: toca motor, servidor y varios tests).

## 2. Dominio y contratos

**No se rompe:**
- `data-testid`: ninguno cambia de nombre ni se quita. `logo-nav` y `logo-hero` pasan de `<img>` a
  `<span>` (parte 3); los tests que leen su `src` cambian en el mismo PR.
- Colores de pieza: los 117 `<option value="#…">` de las páginas, los `viewer.mats.*` y lo que se exporta (CA6).
- Geometría: en el motor solo cambian textos de metadatos y los 80 bytes de cabecera del STL (CA9).
- `tb-tema` y `tecnobear.cotizador` (`web/cotizador.js:92`) son claves de `localStorage`. No se
  renombran: se perderían el tema elegido y los precios guardados por cada usuario.
- SKU y nombres de archivo, `eden_*`, `EDEN3D_*`, `__EDEN_AUTH_MOCK`, cabeceras de copyright.
- `IDV-001`: solo `web/tokens.css` declara `--color-*` y `--font-*`.

**Contratos nuevos:**
1. **Todo color de interfaz sale de un token.** `web/style.css` conserva un único bloque `:root` de alias
   semánticos (parte 3); no hay reglas `[data-theme="light"]` para corregir colores.
2. **Excepciones explícitas:** una tabla `EXCEPCIONES` en el test, con archivo, colores y motivo. Sale de 3.1 y 3.4.
3. **Tema siempre resuelto:** el script previo al pintado deja siempre `data-theme` en `light` o `dark`.
   Nadie vuelve a suponer "sin atributo = oscuro".

## 3. Diseño técnico

### 3.1 Mapa de variables viejas a tokens

Medido en un prototipo fuera del repo (parte 4, "Qué se midió"). El contraste es el peor caso de cada uso.

**Bloque único de alias.** Reemplaza los cinco `:root` de `web/style.css` (líneas 2–32 y 371–396) y los
`@font-face` de 364–369. Estos nombres describen una función y se quedan hasta el rediseño de pantallas:

```css
:root {
  --bg: var(--color-canvas); --surface: var(--color-panel); --surface-2: var(--color-input);
  --ink: var(--color-text); --muted: var(--color-text-muted);
  --line: var(--color-border); --line-2: var(--color-border);
  --warn-bg: color-mix(in srgb, var(--color-warning) 12%, var(--color-panel)); --warn-ink: var(--color-warning-text);
  --err-bg: color-mix(in srgb, var(--color-error) 12%, var(--color-panel)); --err-ink: var(--color-error-text);
  --err-line: color-mix(in srgb, var(--color-error) 45%, var(--color-panel));
  --ok-bg: color-mix(in srgb, var(--color-success) 12%, var(--color-panel)); --ok-ink: var(--color-success-text);
  --stage: radial-gradient(120% 90% at 55% 25%, var(--color-panel) 0%, var(--color-input) 100%);
  --radius: 2px; --shadow: 0 1px 2px rgba(0, 0, 0, .06), 0 12px 24px -12px rgba(0, 0, 0, .25);
}
```

| Variable vieja | Pasa a | Contraste claro / oscuro (par) |
|---|---|---|
| `--bg`, `--tb-bg` | alias de `canvas` | 13,74 / 16,79 (`text`) |
| `--surface`, `--tb-surf` | alias de `panel` | 14,50 / 14,67 (`text`) |
| `--surface-2`, `--tb-surf-2` | alias de `input` | 12,46 / 12,07 (`text`) |
| `--ink`, `--tb-txt` | alias de `text` | 12,46 / 12,07 (sobre `input`) |
| `--muted`, `--tb-muted` | alias de `text-muted` | 8,08 / 5,16 (sobre `input`) |
| `--line`, `--line-2`, `--tb-line`, `--tb-line-2` | alias de `border` | decorativo, sin mínimo |
| `--lima`, `--green-2`, `--tb-lima` (relleno, filete, `accent-color`) | `--color-primary`, sin alias | 4,58 / 7,05 (con `on-primary`) |
| `--lima-hover`, `#d6f784` | `--color-primary-hover`, sin alias | 5,55 / 8,59 (con `on-primary`) |
| `--lima-ink`, `--tb-lima-ink` | `--color-on-primary`, sin alias | ídem |
| `--green`, `--accent`, `--tb-acento`, `--tb-logo` (texto, ícono, trazo, borde) | `--color-primary-text`, sin alias | 5,28 / 4,74 (sobre `hover`, el peor) |
| `--logo` (fondo de "Pro" y de la etiqueta "comentario") | fondo `--color-hover`, texto `--color-primary-text`, borde `--line` | 5,28 / 4,74 |
| `--warn-bg` + `--warn-ink` | alias con mezcla al 12 % | 6,47 / 8,02 |
| `--err-bg` + `--err-ink` | alias con mezcla al 12 % | 5,53 / 7,78 |
| `--ok-bg` + `--ok-ink` | alias con mezcla al 12 % | 6,86 / 6,86 |
| `--danger` (nunca se definió: 5 usos caen en `#e5484d`) | texto: `--color-error-text`; fondo de `.make-marca`: `--color-error` con `--color-on-status` | `on-status`: 4,89 / 4,89 |
| `--grid`, `--tb-grid` y los `background-image` de cuadrícula | se borran (`DESIGN.md`: sin cuadrícula técnica) | — |
| `--stage` | alias: degradé de `panel` a `input` | los de esas dos superficies |
| foco (`outline … var(--lima)`, también en `.tb`) | `--color-focus` | mínimo 3; lo verifica el test |

Los nombres que mienten (`--lima*`, `--green*`, `--logo`, `--accent`, `--tb-lima*`, `--tb-acento`, `--tb-logo`)
**no sobreviven como alias**: se reemplazan en el mismo PR que toca cada archivo. Fuera de los CSS hay un
solo uso (`var(--green)` en `web/cotizador.js:131`). En `home.css` los demás `--tb-*` quedan en `body.tb`
apuntando a los tokens, y se borran las redefiniciones de `--bg`, `--ink`, `--green`… y el bloque claro.
**Excepción de orden:** el PR 4 dejó `--tb-lima`, `--tb-lima-ink` y `--tb-acento` en `home.css`. Los saca el PR 8,
que ya edita ese archivo, y no el 7: así dos obreros no tocan las mismas líneas. La regla no cambia.

**HEX sueltos dentro de reglas** (unos 90 en `style.css` fuera de los bloques de variables):

| HEX | Pasa a |
|---|---|
| `#2f4f2e` de fondo o borde, con `#fff` | `--color-primary` + `--color-on-primary` |
| `#3d6340` | `--color-primary-hover` |
| `#fde8e4` · `#8a2614`, `#b3361d`, `#b3261e`, `#ff9b85` · `#f2b8aa` | `--err-bg` · `--err-ink` · `--err-line` |
| `#e6f2e4`, `#bcd9b6` · `#24502a` | `--ok-bg` · `--ok-ink` |
| `#fff1d6` · `#7a5300`, `#1a1b05` · `#f1d49a` | `--color-hover` · `--color-primary-text` · `--line` |
| `#c47052` (etiqueta del pop-up) | `--color-primary-text` |
| `#cfe3cb`, `#33480e`, `#111` (texto sobre lima) | `--color-on-primary` |
| `.sopa-tabla.sol td.w` `#f6c7b4` / `#7a2410` | `--color-hover` / `--color-primary-text` |
| palabra marcada de la sopa `#e8562a` con `#fff` (hoy 3,62:1) | `--color-primary` / `--color-on-primary`; el naranja de la pieza 3D no cambia |
| `.lg-caras canvas` `#888` | `--color-text-muted` |
| valores de reserva de `var(--x, #…)` | se borran |
| `.btn-social` `#fff`, `#1f1f1f`, `#d0d0d0`, `#f4f4f4` | **quedan**: botón de Google, excepción |
| `home.css`: `#090e0f`, `#eef1ec` en `html` | `--color-canvas` |
| `home.css` `.modal-x` | `--color-panel` / `--color-text` / `--color-border` |
| `home.css` `.tb-card-3d` `#f6f8f6` (ícono sobre la foto) | se borra: nadie usa la clase (buscado en HTML y JS de `web/`) |
| `calidad.css` líneas 2–4 | un `:root`: `--ok`/`--bad`/`--warn` a las variantes `-text`, `--pend: text-muted`, `--chart: primary-text` |

Además, en `style.css`:
- Se borran las 6 reglas `:root[data-theme="light"] .x` que ponían blanco sobre verde (602, 615, 619, 629, 651, 667).
- `button.primary:active` usa `--color-primary-pressed`.
- Se agrega `::placeholder { color: var(--muted); opacity: 1 }`. El gris del navegador da 3,96 y 2,87 sobre `input`.
- Se arregla la regla rota de la línea 546 (`.carga-carrete, .carga-gota, }`), que con movimiento reducido
  no apaga la animación: `{ animation: none; }`.

### 3.2 Tipografías

- `"Barlow Condensed"` e `"Inter"` pasan a `var(--font-ui)`. Van a `var(--font-mono)` con cifras tabulares los datos:
  `.slider output`, `.report dd`, `.report h2` (SKU), `.stepper output`, `.tb-cuenta-res output`, `.kpi .v`, `.id`.
- Se van `text-transform: uppercase` y el `letter-spacing` positivo (15 reglas en `style.css`, 12 en
  `home.css`): eran parte de Barlow. `h1`, `h2` y `h3` llevan `-0.01em`.
- **Jakarta es más ancha que Barlow: copiar los tamaños desborda.** Regla: de 20 px para arriba, × 0,8; de
  15 a 19 px, × 0,85 (mínimo 12); menos de 15 px, 1 px menos (mínimo 10,5). Peso 600. Excepciones:
  título de ventana 24/32; `.report h2` 14; `.brand-tb` 18 (16 hasta 640 px); hero
  `clamp(2rem, 4.4vw, 3.25rem)`/1.1 con `max-width: 16ch` (en celular `clamp(2rem, 9.5vw, 2.5rem)`);
  títulos de sección `clamp(1.5rem, 2.6vw, 2rem)`; título de tarjeta 20/28.
- La mono también es más ancha: `.slider output` a 11 px y `.panel .slider` a
  `86px 1fr minmax(44px, max-content)`. Con la columna fija de 44 px se corta "del modelo" (visto en el
  mate). En `logo` y `llaveros` esos valores ya se cortan hoy.
- **Peso y carga.** De 93.008 a 67.752 bytes (las tres viejas contra las dos nuevas; medido en disco). Cada
  página hace `preload` solo de Jakarta; la mono entra con `swap`. Las viejas se borran en el PR 7.

### 3.3 Cabecera de cada página (12 páginas, `calidad/index.html` y la plantilla de `licencia.html`)

- **Orden del `<head>`:** charset → las dos metas `theme-color` → script del tema → viewport → `title` y metas → íconos → preload de
  Jakarta → `tokens.css` → `style.css` → (`home.css` o `calidad.css`).
- **Script del tema**, idéntico en las 14 (lo verifica un test):
  `<script>var t;try{t=localStorage.getItem("tb-tema")}catch(e){}t=t==="light"||t==="dark"?t:matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=t;for(var m=document.querySelectorAll('meta[name=theme-color]'),i=0;i<m.length;i++)m[i].content=t==="dark"?"#041527":"#F7F9FB"</script>`
- **Qué pasa con el tema ya elegido:** se respeta. Quien nunca tocó el botón pasa de oscuro fijo al tema
  de su dispositivo. `getTheme()` de `web/theme.js` lee `document.documentElement.dataset.theme`; solo
  `setTheme()` guarda. Si el dispositivo cambia con la página abierta, se ve al recargar.
- **`theme-color`:** dos `<meta>` con `media="(prefers-color-scheme: light|dark)"` y el HEX de `canvas`.
  El script del tema pone en las dos, desde la carga, el `canvas` del tema resuelto (por eso las metas van antes del script, y también cubre `licencia.html`); `setTheme()` las actualiza al tocar el botón. El test los compara con `DESIGN.md`.
- **Título:** `<Herramienta> · El Motorcito`; en la portada, `Herramientas de El Motorcito`. `copyright`,
  pie y `aria-label` dicen El Motorcito.
- **`og:*`** (hoy no hay ninguno): `og:site_name`, `og:type`, `og:locale` (`es_AR`), `og:title` y
  `og:description` iguales a `title` y `description`, y `og:image` con la dirección absoluta de Pages de
  `elmotorcito-isotipo-claro-512.png` (el dominio no cambia, D6). Van en las 10 herramientas y la portada.
- **Íconos:** `favicon.ico` y `elmotorcito-favicon.svg`, como en la lámina.
- **Logo claro y oscuro:** `<span class="marca-iso" data-testid="…">` con `background-image`:
  `elmotorcito-isotipo-claro.svg`, y `-oscuro.svg` bajo `[data-theme="dark"]`. Así manda el tema elegido, sin
  parpadeo, y baja un solo archivo (medido). Conserva las clases `brand-logo`, `tb-iso` y `tb-iso-hero`,
  que ya dan tamaño y animación, sin `border-radius`. Es decorativo: el nombre va al lado, en texto.
- **Lema (CA7):** salen `.tb-lema`, `.tb-pie-lema` y el texto del anillo de la portada. En el anillo va
  `EL MOTORCITO · ` siete veces con `textLength="985"`: es el nombre, no un lema, y sin él
  queda una banda vacía. El hueco de `.tb-lema` no se nota (visto a 1360 y 390 px).

### 3.4 HEX del JS y del HTML: qué es interfaz y qué no

Revisados los 19 archivos JS con colores: **ningún HEX del JS es de interfaz.** Todos son excepción, con este motivo:

| Archivo | Colores | Qué son |
|---|---|---|
| `banda.js`, `chapita.js`, `llaveros.js`, `medallas.js`, `sopa.js`, `topper.js`, `trofeo.js`, `logo.js` | `viewer.mats.*`, `#e8562a`, `#fff` y gris del lienzo | pieza 3D y su vista previa |
| `viewer.js`, `torta.js`, `mate-cebado.js`, `banda-escena.js`, `impresora3d.js`, `slicer.js`, `patitas.js`, `llavero.js` | materiales, luces, fondos de escena | visor |
| `makes.js` | `#fff` | fondo de una foto con transparencia |
| `auth-ui.js` | 4 de `G_LOGO` | logo oficial de Google |
| `avatares.js` | paletas de los dibujos | imagen que eligió el usuario (P2) |

Lo único de marca en el JS son **colores RGB escritos como números**, que un test de HEX no ve: los PDF.
`web/guia.js` (`VERDE`, `GRIS`, `TINTA`, `226,220,207`) y `web/guia-impresion.js` (`LIMA`, `GRIS`,
`TINTA`, `9,14,15`, `197,240,91`, `246,248,246`, `52,67,70`, `181,193,190`). El PDF no tiene tema ni CSS, y el
servidor lo arma en Node: `guia.js` exporta `PDF_MARCA` con los valores del tema claro de `DESIGN.md`
(`tinta` = `text`, `gris` = `text-muted`, `azul` = `primary-text`, `linea` = `border`, `claro` = `panel`) más
`acento` `#38BDF8`, solo sobre `tinta` (6,77:1), y `guia-impresion.js` los importa de ahí. No va en un
archivo nuevo porque `server/Dockerfile` copia una lista fija de archivos de `web/`.

En el HTML: los `<option value="#…">` son de la pieza; el único HEX de interfaz es `theme-color`.

### 3.5 Nombre en textos, archivos y servidor

- **Textos de interfaz:** las 12 páginas, `calidad/`, `licencia.html` y el resumen de `tools/spec_matrix.py:200`. El
  ejemplo del relieve del mate (`mate.html:82`, `mate.js:23`) y el de cobertura (`admin.html:55`) pasan
  a "El Motorcito".
- **Siguen diciendo "Eden3D"** lo que describe la marca grabada: campo `brand` de macetas y mate y el
  párrafo de `admin.html:39` (#72).
- **Motor** (9 `*_web.py`, `eden_core.py`, `web/logo-motor.js:1147`): `LICENSE_NOTE`, `Designer`,
  `Copyright`, `Application` y el nombre del STL. El agregado `| Eden3D motor x` de `write_stl` queda
  `| motor x`. La cabecera es ASCII de 80 bytes y no puede empezar con `solid`. Se cambian los textos en su
  lugar, sin módulo común: cada worker carga una lista fija de archivos y habría que tocar las nueve.
- **Servidor** (`server/api.py:328,335,420`): nombre por defecto `ElMotorcito` y `server_version`
  `ElMotorcito`. El usuario y la imagen de Docker no cambian.
- **Fuera del repo** (lo cambia quien tenga acceso; no verificado qué dicen hoy):
  - *Supabase → Auth → Emails:* remitente `El Motorcito`; asuntos `Confirmá tu cuenta de El Motorcito`,
    `Cambiá tu contraseña de El Motorcito`, `Confirmá tu nuevo email en El Motorcito`, y los de enlace de
    ingreso e invitación si se usan; en los cuerpos, toda mención de TecnoBear o Eden3D pasa a El
    Motorcito. La `Site URL` no cambia.
  - *Google Cloud → pantalla de consentimiento:* nombre `El Motorcito` y logo
    `elmotorcito-isotipo-claro-512.png`. Cambiar el logo puede disparar una verificación de Google.

### 3.6 Miniaturas

Herramienta `tools/miniaturas_recolorear.py`, con Pillow y numpy, que ya están en `requirements-dev.txt`. Toma
los originales con `git show 71074dc:…`, así siempre parte del archivo sin tocar y se puede repetir. No corre en el CI.
Recolorea **solo dentro de regiones** (coordenadas sobre 1200×675; en las `_600`, la mitad):

| Miniatura | Cartel (x0,y0,x1,y1) | Esquina (x abajo, y derecha, flecha) | Halo px |
|---|---|---|---|
| banda | 32,23,361,123 | 1024, 567, 16 | 60 |
| chapita | 32,25,379,127 | 1056, 588, 6 | — |
| llaveros, logo | 32,25,359,121 | — | — |
| medallas | 32,25,359,122 | — | — |
| macetas | 32,14,482,112 | 1112, 598, 8 | 45 |
| mate | 36,8,505,109 | 1062, 559, 14 | — |
| sopa | 32,12,559,103 | 1174, 653, 0 | — |
| topper | 20,23,535,125 | 1112, 600, 6 | — |
| trofeo | 14,22,364,128 | 1152, 637, 0 | 50 |

- **Cartel:** máscara de píldora con borde suave de 2,5 px y, adentro, los píxeles de tono 38°–115° con
  saturación. Pasan a `#00A8FF` conservando la luz (`Y / 212`). La tinta del texto no cambia.
- **Esquina:** todo lo que queda bajo la curva, a `#0095F6` conservando la luz (`Y / 170`). En las tres con
  halo, al verde que tiñe la madera se le resta lima y se le suma azul en proporción al exceso de verde.
- **Ícono de capas de macetas** (caja 970,294,1142,408): `a = (min(R,G) − B − 14) / 92`, y se suma
  `a × (azul − lima)`. El blanco y el fondo dan `a = 0`.
- La suculenta, las medallas doradas y las hojas quedan fuera de las regiones. WebP calidad 90.

**Prueba hecha sobre las 20**, en Chromium y con este método: 0 píxeles tocados fuera de las regiones antes
de comprimir; 3,7 a 8,6 % de la imagen tocada; después de recomprimir, fuera de las regiones, PSNR de 37,0 a
44,8 dB; peso total de 1.299.800 a 1.488.708 bytes (+14,5 %). Miradas una por una: el producto se ve igual.
Falta pulir el halo de macetas, que deja un borde azulado algo duro. El dueño aprueba la hoja con las 10 antes
de integrar. Pillow puede dar bytes distintos a los de Chromium: el PR repite la medición.

### 3.7 Cómo no dejar `Mantra-Development` a medio cambiar

**Se trabaja sobre una rama de integración, `integracion/44-marca`**, que la Coordinadora corta de
`Mantra-Development`. Todos los PR apuntan ahí, y al final **un solo PR** la lleva a `Mantra-Development`. Hoy está
abierto el PR #70 a `main`: cualquier cosa que entre a `Mantra-Development` sale con él.

**CI, leído en `calidad.yml`:** `pull_request` no filtra ramas; el filtro (`branches: [main]`) está solo en `push`.
- PR a `integracion/44-marca`: corren los 9 jobs, igual que contra `Mantra-Development`. No hay que tocar el workflow.
- Merge a la rama de integración: no corre nada. El árbol combinado se prueba en el PR siguiente y, completo,
  en el PR final.
- Con el #70 abierto, cada merge a `Mantra-Development` le relanza 9 jobs. Con la rama, eso pasa una vez y no siete.
- El #63 (PR de solo docs) saltea baterías mirando archivos, no la rama de destino. No molesta.

**Reglas de la rama:** valen PASA y CI verde por SHA, como siempre. El segundo PR de una pareja en paralelo
no necesita traer la base si `git diff --name-only` muestra que no comparten archivos. Antes del PR final se trae
`Mantra-Development` con merge (sin rebase). En el PR final corre todo, y el Analista revisa el
conjunto y los conflictos, no línea por línea otra vez. Mientras la rama viva, ningún otro
encargo toca `web/style.css`, `web/home.css` ni los `<head>`: #39 y #40 esperan.

### 3.8 Convivencia con #39 (inglés y español)

#39 parte de los textos ya renombrados, por eso va después. El nombre "El Motorcito" no se traduce. No se
adelanta ningún sistema de textos acá.

## 4. Riesgos y alternativas

**Qué se midió.** Prototipo en el scratchpad con el mapa de 3.1 a 3.3 sobre las 14 páginas, motor real, en claro y
oscuro, a 1360 y 390 px, más ingreso, feedback, Premium, pop-up y menú de cuenta: **9.258 textos, ninguno
bajo 4,5:1, sin desborde horizontal y sin botones ni valores cortados**. Sobre degradés, el contraste es
aproximado. Antes de ajustar el prototipo aparecieron los desbordes y cortes que 3.2 y el PR 1 resuelven.
**No se midió:** estados hover y apretado, diálogos de colección, makes y perfil, textos dibujados en el visor,
Firefox y Safari, cómo muestra `og:*` cada red, la batería de pytest (esta PC no tiene CPython) ni el tiempo
de CI de los tests nuevos.

**Desbordes que ya existen a 390 px** y CA5 obliga a arreglar: `admin.html` (473 px) y `licencia.html` (502 px).
Arreglo probado (admin en el PR 3, licencia en el PR 1): hasta 640 px, los enlaces `.top .nav > a` y la
etiqueta `.role-admin` no se muestran (hay que dejar una salida al inicio: el logo ya enlaza); `#panel` y `.admin-main` con `grid-template-columns: minmax(0, 1fr)`, y en la licencia
`main` con `width: 100%; min-width: 0; box-sizing: border-box` y `overflow-wrap: anywhere` en el texto.

| Riesgo | Cómo se cubre |
|---|---|
| Los e2e pasan a correr en claro (Playwright informa `light`) | El test de contraste fuerza los dos temas; buscado en `tests/web`, solo `test_modo_claro_y_oscuro` depende del oscuro |
| `on-primary` sobre `primary` en claro está en el piso (4,58) | Texto del botón en peso 600 y test sobre el color calculado |
| Se promueve `Mantra-Development` a mitad de camino | No pasa nada: ahí no hay nada del encargo hasta el PR final |
| La rama de integración se aleja de la base | Dura 4 olas; merge de la base antes del PR final y al empezar cada ola si hubo cambios en `web/` |
| Alguien agrega un HEX o "TecnoBear" durante el encargo | Las guardas (PR 7) corren sobre el árbol completo antes del PR final |
| `color-mix` en navegadores viejos | Ya se usa en producción (`style.css:102`, `home.css:106`); no sube el mínimo |
| Cambia la foto de una miniatura en el futuro | El test compara con la huella: el PR que la cambie regenera el JSON |

**Alternativas descartadas.**
- PR directo a `Mantra-Development` en orden: quedan páginas mezcladas durante días y relanza el CI del #70 en cada merge.
- Un solo PR gigante: más de 1.000 líneas, imposible de revisar bien.
- Interruptor (`html[data-marca]`) para tener las dos marcas: duplica el CSS y hay que sacarlo después.
- Alias `--lima` apuntando al azul "por un tiempo": el nombre miente y nadie lo limpia. Reemplazarlo cuesta unas 50 líneas.
- `@import "tokens.css"` dentro de `style.css`: evita tocar las páginas, pero encadena descargas y demora el primer pintado.
- Dos `<img>` de logo, una por tema: duplica `data-testid` y baja los dos archivos.
- `<picture>` con `prefers-color-scheme`: ignora el tema elegido con el botón.
- Leer los tokens desde el PDF con `getComputedStyle`: en el servidor no hay CSS.
- Tapar el cartel de las miniaturas con HTML: el verde de la esquina y del ícono quedaría, y en los pop-ups también.
- Cambiar el tono de toda la miniatura: se pone azul la suculenta.
- Miniatura `_600` a partir de la de 1200 ya recoloreada: se aleja más del archivo actual (33 a 38 dB contra 37 a 43).
- Regenerar las fotos con IA: cambia el producto.
- Guardar huellas exactas de la geometría de los 9 motores: cada mejora futura obligaría a regenerarlas.

**Dependencias nuevas: ninguna.** No cambian el esquema de Supabase ni el formato de exportación: solo el texto de los metadatos.

## 5. Fases y pruebas

Specs nuevas en `specs/identidad.yml` (las crea el PR 1 en `pendiente`; cada PR activa las suyas):

| ID | Título | Nivel | Activa |
|---|---|---|---|
| IDV-006 | Cada página se presenta como El Motorcito: título, descripción, `og:*`, íconos, logo, pie y tema | web | PR 1 |
| IDV-007 | Los generadores, admin, calidad y licencia usan los colores y las tipografías de la marca | web | PR 3 |
| IDV-008 | La portada usa la marca y no muestra el lema viejo | web | PR 4 |
| IDV-009 | Los colores que se eligen para la pieza no dependen de la marca | web | PR 3 |
| IDV-010 | Los PDF usan el nombre y los colores de la marca | web | PR 6 |
| IDV-011 | No hay colores de interfaz fuera de `tokens.css` | web | PR 7 |
| IDV-012 | El nombre TecnoBear solo queda en los enlaces a las redes | web | PR 7 |
| IDV-013 | Los textos cumplen AA en los dos temas y ninguna página desborda a 390 px | web | PR 7 |
| MIN-001 | Las miniaturas no tienen el verde de la marca vieja y muestran el mismo producto | web | PR 2 |

`MIN-001` va en un archivo propio, `specs/miniaturas.yml` (área Miniaturas, prefijo `MIN`), y la crea el PR 2: así
la ola A no comparte archivos.

Specs que cambian de criterio: `WEB-012`, `WEB-013` (sin elegir nada, el tema del dispositivo), `WEB-014` (logo, sin
"acentos lima") y `mate.yml:95` en el PR 1; `LIC-002` y la de descargas de `banda`, `chapita` y `trofeo` (dicen
"licencia de TecnoBear") en el PR 5.

| PR | Qué entra y qué archivos toca | Specs | Test automático por criterio | Prueba a mano | Modelo |
|---|---|---|---|---|---|
| 1 | **Cabecera, nombre, logo y tema** (3.3). Las 12 páginas, `calidad/index.html`, plantilla de `licencia.html` en `build_site.py` (con su desborde), `spec_matrix.py:200`, `theme.js`, lema y anillo de `index.html`, textos de ejemplo de `mate.js` y admin. En `style.css` y `home.css`, solo las reglas del logo. Specs nuevas. | IDV-006, WEB-012/013/014 | **CA4** `tests/motor/test_paginas_marca.py`: por página, título, metas, `og:*`, íconos que existen, pie, `theme-color` = `canvas`, script de tema idéntico, `tokens.css` antes de `style.css`. **CA7** en el mismo archivo: "despertá" no aparece. **CA1 (logo)** en `test_web.py`, abajo. | Primera visita con el equipo en claro y en oscuro; tema ya guardado | sonnet |
| 2 | **Miniaturas** (3.6). `tools/miniaturas_recolorear.py`, `tools/marca/miniaturas.json` (regiones y huella), 20 WebP, `specs/miniaturas.yml`. | MIN-001 | **CA8** `tests/motor/test_miniaturas.py`: dentro de las regiones no hay píxeles a menos de 22 de `#C5F05B`; fuera, la media de cada celda de una grilla de 16×9 difiere 2 niveles o menos de la huella del original; tamaño y peso (+20 % como tope). | El dueño aprueba la hoja de 10 antes y después | sonnet |
| 3 | **Colores y tipografías de los generadores, admin, calidad y licencia** (3.1, 3.2 y el desborde de admin). `style.css`, `calidad/calidad.css`, la línea 131 de `cotizador.js`, `tests/motor/colores_pieza.json`. | IDV-007, IDV-009 | **CA1** `tests/web/test_marca_generadores.py`: por página y tema, fondo, texto, botón primario, foco y familia calculados = `DESIGN.md`. **CA6** `tests/motor/test_colores_pieza.py`: opciones y colores por defecto iguales a la foto tomada de `71074dc`. | Capturas de las 10 páginas, admin y calidad | opus |
| 4 | **Portada** (3.1, 3.2). `home.css`. | IDV-008 | **CA1/CA7** `tests/web/test_marca_portada.py`: colores y familia por tema; sin lema en el texto ni en el anillo; hero sin solaparse a 1360 y 390 px. | Capturas de portada, pop-ups e ingreso | sonnet |
| 5 | **Archivos descargados y servidor** (3.5). 9 `engine/*_web.py`, `eden_core.py`, `logo-motor.js`, `server/api.py`, y sus specs y tests. | LIC-002 y las de 3 motores | **CA9** `tests/motor/test_autoria_archivos.py`, un caso por motor: `Designer` y `Copyright` dicen El Motorcito y nada dice TecnoBear; fuera del SKU, tampoco Eden3D; STL de `84 + 50 n` bytes con la cabecera nueva. | Evidencia en el PR: por motor, sha256 de los bytes desde el 80 del STL y de cada `<mesh>` del 3MF, en `71074dc` y en el SHA del PR: iguales. El Analista lo repite | sonnet |
| 6 | **PDF** (3.4). `guia.js`, `guia-impresion.js`. | IDV-010 | **CA1/CA3** `tests/motor/test_pdf_marca.py`: arma los dos PDF con `server/pdf.mjs`, dicen El Motorcito y `PDF_MARCA` = `DESIGN.md`. | Abrir un PDF de cada tipo | sonnet |
| 7 | **Guardas, limpieza y cierre.** Borra los logos y fuentes viejos que ya nadie use (`logo-tecnobear*`, `assets/tecnobear.svg`, `assets/icon.svg`, Inter, Barlow y sus licencias). README, `PRODUCT.md`, "Estado" de `DESIGN.md`, memoria `marca-en-transicion`. | IDV-011/012/013 | **CA2** `tests/motor/test_guardas_marca.py`: HEX, y `rgb()` que no sea negro o blanco con alfa, en CSS, HTML y JS de `web/` contra `EXCEPCIONES`; falla también si una excepción sobra. **CA3** ídem con `tecnobear` sin distinguir mayúsculas: solo redes, la clave del cotizador y líneas de copyright. **CA5** `tests/web/test_contraste_paginas.py`: las 14 páginas, dos temas, 1360 y 390 px, y diálogos; incluye placeholders. | Recorrido de las 14 páginas; mostrar cada guarda en rojo | sonnet |
| 8 | Radios 4/8/12 y sin `clip-path`, en `style.css` y `home.css` (P1). Los cuatro dibujos en lima de `avatares.js`, en azul, sin cambiar sus identificadores guardados, y fuera de `EXCEPCIONES` (P2). En `home.css`, `--tb-lima`, `--tb-lima-ink` y `--tb-acento` se reemplazan por `--color-primary`, `--color-on-primary` y `--color-primary-text`, y se borran sus definiciones (3.1). | IDV-007 | Ningún `clip-path: polygon` ni radio de 2 px en `web/`; ningún `--tb-lima*`, `--tb-acento` ni `--tb-logo` en `web/` | Capturas | sonnet |

CA10: capturas de antes y después en los dos temas, en la descripción de los PR 1, 2, 3, 4, 6 y 8 y del PR final.

**El test de contraste (PR 7)** mide sin esperar al motor donde alcance con el HTML; en macetas, llaveros y mate
espera el resultado (reporte, placas y relieve). Excluye lo deshabilitado, como WCAG, y el visor.

### Tests actuales que fijan la marca vieja

| Test | Qué fija | PR |
|---|---|---|
| `test_web.py::test_modo_claro_y_oscuro` | oscuro por defecto y `rgb(9, 14, 15)` | 1: con `color_scheme` claro y oscuro, y comparando los dos temas de la misma página, sin HEX |
| `test_web.py:688–691` (portada) | `src` de `logo-nav` y `logo-hero` | 1: `background-image` según el tema; la animación sigue |
| `test_web.py:741–752` (encabezado de las herramientas) | `src` del logo en `link-home` | 1: ídem |
| `test_web.py:73` y `:83` (descargas) | "Eden3D" en el 3MF y en la cabecera del STL | 5 |
| `tests/motor/`: `test_web_bridge.py:72,79`, `test_topper.py:158`, `test_banda.py:154`, `test_chapita.py:128`, `test_llaveros.py:176`, `test_trofeo.py:191` | nombre en los metadatos | 5: comparan el valor de `Copyright` y `Designer`, no "está en algún lado" (el SKU ya trae "Eden3D") |

No cambian: los enlaces a redes (`test_web.py:701,709,710,814`), los textos "TecnoBear" que el test escribe como
dato de usuario, la marca de agua, ni el nombre `test_home_tecnobear` (lo usa `tests/duraciones.json`).

### Orden, dependencias y paralelo

| Ola | PR en paralelo | Por qué no chocan |
|---|---|---|
| A | 1 y 2 | el 2 solo agrega archivos nuevos y los WebP |
| B (necesita el 1) | 3 y 4 | `style.css` y `home.css`, cada uno con su archivo de test |
| C (necesita el 1) | 5 y 6 | motor y servidor contra dos JS; `test_web.py` lo toca solo el 5 |
| D (necesita todos) | 7, y después el 8 si va | guardas sobre el árbol completo |
| Final | `integracion/44-marca` → `Mantra-Development` | batería completa |

De a dos como máximo: son 18 jobs. La ola C puede adelantarse a la B; no depende de ella. `test_web.py` lo tocan
solo los PR 1 y 5, nunca a la vez. Única excepción a "no comparten archivos": en `specs/identidad.yml` los PR 3,
4 y 6 cambian el `estado` de sus propias specs. El segundo en integrar trae la base si hay conflicto.
Tamaño estimado en líneas: PR 1, 380; 2, 250 más binarios; 3, 400 (el CSS del prototipo da 139 altas y 190
bajas); 4, 220 (45 y 96 en el prototipo); 5, 200; 6, 120; 7, 400; 8, 80.

## 6. Impacto en el usuario

- Toda la web pasa a azul, con el logo y el nombre El Motorcito. Nadie pierde su cuenta, su tema, sus
  diseños ni sus precios guardados.
- **Aviso para el dueño:** quien nunca eligió tema y tiene el equipo en claro va a ver la web clara; hoy la ve
  oscura. Es la decisión D6 del encargo 043.
- README: la nota "Antes se llamaba…" y el enlace a las issues, en el PR 7. No hay una página de Novedades
  en `web/` (buscado): el anuncio va en el PR a `main`.
- Para quien tenga acceso: los textos de Supabase y Google de 3.5, el mismo día en que se publica.
