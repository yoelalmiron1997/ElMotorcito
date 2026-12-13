# Encargo 043: marca El Motorcito, logo y paleta (issue #43)

Fecha: 2026-12-12 · Pedido por: dueño del producto · Estado: integrado en `Mantra-Development` (#48, #49, #58, #60 y #61)
Origen: issue #43, `../Proposals/BRAND_BRIEFING.md` y `FRONTEND_HANDOFF.md` (junto al repo), `DESIGN.md`.
Desbloquea: #44 (pasar las páginas a la marca nueva).

## Cómo está hoy (medido)
- La web dice TecnoBear: 118 apariciones en 44 archivos de `web/`. Logo viejo en `web/assets/tecnobear.svg`,
  `web/assets/icon.svg` y `web/assets/marca/logo-tecnobear*.{svg,png}`.
- `web/style.css` tiene cinco bloques de tokens que se pisan (líneas 2, 19, 27, 371 y 385); paleta
  TecnoBear: lima `#c5f05b` y fondo `#090e0f`. El tema se elige con `html[data-theme]` (`web/theme.js`).
- Tipografías alojadas en el repo: Inter y Barlow Condensed (`web/fonts/`). La marca nueva pide
  Plus Jakarta Sans y JetBrains Mono, que todavía no están.
- `DESIGN.md` ya define la paleta objetivo (tokens claro y oscuro, semánticos y `on-primary`) con
  algunas relaciones de contraste calculadas. Faltan el color de "info", la tabla completa de pares
  y que el estado "pressed" del primario cumpla el contraste (hoy da 2,24:1 en claro).
- No hay archivo del logo nuevo: en los mockups es una imagen temporal alojada por Stitch.

## Decisiones del dueño (relevadas, no son citas)
- **D1.** Este encargo va primero; #35 y #39 esperan.
- **D2.** El archivo del logo (isotipo M isométrica + cubo) lo consigue el dueño (export de Stitch o
  del diseñador). El equipo arma las variantes y los formatos a partir de ese archivo.
- **D3.** #44 es solo colores, nombre y logo sobre la estructura actual de las páginas. La
  estructura App-first del handoff va en otra issue, más adelante.
- **D4.** Botones y pills azules: texto azul marino `#082A4D` sobre `#0095F6`, no texto blanco.
- **D5.** El dueño trae el isotipo y el logo con el nombre, los dos en SVG (para el PR 5).
- **D6.** En la primera visita, el tema es el del dispositivo (`prefers-color-scheme`); después
  manda el selector. Se aplica en #44.
- **D7.** Los archivos del dueño están en `../Proposals/Logo/Export/` (`isotipo-elmotorcito.svg`,
  `logotipo-elmotorcito.svg`): vectores sin `<text>` ni imágenes. Sus colores (`#00B8FE`/`#01B9FE`,
  `#0155B3`/`#015CBC`, `#0D2645`, `#E5E5E7`) no son los del briefing. La paleta de la web sigue
  siendo la del briefing, y **el logo se recolorea con los colores del briefing**, no al revés.
  La correspondencia exacta la define arquitectura guiándose por el briefing (cian de la M →
  `#00A8FF`, azul del cubo → `#0095F6`, marino de las paredes → `#082A4D`), y el dueño la aprueba
  mirando la lámina.
- **D8.** Colores del logo: **opción A** de las tres que armó arquitectura (tabla pieza por pieza en
  la parte 3 del diseño). Donde difiere de la guía de D7, manda D8.
- **D9.** Paleta **aprobada** mirando la página de muestra (PR 4), incluidos el botón apretado que se
  aclara en el tema claro y el índigo de "info".
- **D10.** Logo terminado **aprobado** mirando todas las versiones y tamaños, 16 px incluido (PR 5).
- **D11.** Los originales del logo se guardan en el repo **sin los metadatos de Adobe**, porque el repo
  es público. No se rehízo el historial: el commit `c224fd8` los conserva (un identificador y un enlace
  al manifiesto de Adobe, sin nombres ni correos).

## Propuesta por etapas
1. **Paleta y tipografía** (no depende del logo): tokens definitivos para claro y oscuro, tabla de
   contraste de cada par, tipografía elegida con su justificación y las fuentes en el repo.
2. **Lámina de marca**: una página con la paleta, los HEX, las tipografías y ejemplos aplicados
   (botón, tarjeta de generador y barra superior), en claro y oscuro. Lleva un lugar marcado para
   el logo mientras no llegue el archivo.
3. **Logo** (depende de D2): variantes (principal, horizontal, isotipo, un color, fondo claro y
   oscuro), SVG con textos pasados a curvas, PNG 512/192/32 y `favicon.ico`, en `web/assets/marca/`.

## Criterios de aceptación
- **CA1.** Dado cada par texto/fondo e ícono/fondo que usa la paleta, en los dos temas, cuando se
  calcula su relación de contraste WCAG, entonces el texto normal da ≥ 4,5:1, el texto grande y los
  íconos dan ≥ 3:1, y cada relación queda anotada en una tabla.
- **CA2.** Dados los tokens con nombre (`--color-…`), cuando se los compara con `DESIGN.md`,
  entonces coinciden los nombres y los valores.
- **CA3.** Dado un botón primario en reposo, hover, pressed y foco, en los dos temas, cuando se mide
  el contraste de su texto, entonces cumple CA1 (incluido "pressed").
- **CA4.** Dada la lámina de marca, cuando se la abre en el sitio armado en claro y en oscuro,
  entonces muestra la paleta con sus HEX, las tipografías y los tres ejemplos, sin errores de consola.
- **CA5.** Dado el archivo de logo del dueño, cuando se generan las variantes, entonces hay SVG sin
  `<text>`, PNG de 512, 192 y 32 px y `favicon.ico`, y el isotipo se distingue a 16 px.
- **CA6.** Este encargo no cambia ninguna página existente: los tests web siguen como estaban.

## Fuera de alcance
Aplicar la marca a las páginas (#44), renombrar TecnoBear en la web (#44), la estructura App-first,
el idioma (#39) y el feedback (#35).

## A definir por arquitectura
- Dónde viven los tokens para que #44 los consuma (un `tokens.css` aparte o dentro de `style.css`)
  y cómo convivir con los bloques de `style.css` sin romper las páginas actuales.
- Mecanismo del tema: el handoff dice `html.dark`, la web usa `html[data-theme]`. #44 da a entender
  `data-theme`; confirmarlo.
- Color de "info" y el ajuste del primario en "pressed" (CA3).
- Cómo se verifica CA1: un test o un script que calcule los contrastes desde los tokens, con su spec.
- Fuentes nuevas: archivos woff2 alojados en el repo con su licencia (sin CDN) y su peso en la carga.
- Ruta y armado de la lámina (página nueva en `web/` que copia `build_site.py`, o fuera del sitio).
