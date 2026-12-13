# Encargo: la marca El Motorcito en todas las páginas

Fecha: 2026-12-13 · Pedido por: dueño del producto · Estado: en curso
Issue de origen: #44 (depende de #43, ya integrado en `Mantra-Development`)

## Cómo está hoy (medido sobre `71074dc`)
- Las 12 páginas (`web/*.html`) usan la marca TecnoBear. La nueva solo se ve en la lámina `web/marca/`.
- `web/tokens.css` ya tiene los 22 colores por tema, pero ninguna otra página lo carga.
- `web/style.css` define sus variables en varios bloques `:root` que se pisan (líneas 2, 19, 27, 371
  y 385) y tiene 172 HEX. `web/home.css` tiene 31, y cada generador entre 1 y 23 en su HTML.
- También hay HEX en JS. Una parte son colores de la pieza o del visor (`torta.js`, `viewer.js`,
  `avatares.js`): hay que separar los que son de marca de los que no.
- "TecnoBear" aparece en las 12 páginas (18 líneas en la portada) y en varios JS.
- Las páginas usan `assets/marca/logo-tecnobear.svg`; un test fija esa ruta y otros fijan textos y enlaces.
- Las 10 miniaturas `web/assets/herramientas/miniaturas/*_600.webp` tienen el cartel y la esquina verde
  lima pintados en la imagen.
- Los archivos que se descargan llevan "TecnoBear" en sus metadatos (`engine/*_web.py`) y el servidor
  lo usa en el nombre por defecto (`server/api.py`). Hay specs y tests que lo fijan.
- El tablero `web/calidad/` dice "Eden3D".

## Decisiones del dueño (2026-12-13)
- D1: **Instagram.** Los enlaces siguen a `@tecnobearr` hasta que haya una cuenta nueva.
- D2: **Lema.** "Despertá tu tecnología" se saca. No se reemplaza por otro.
- D3: **Miniaturas.** El verde lima pintado pasa al azul de la marca, sin tocar los productos. El dueño
  ve las 10 antes de publicarlas.
- D4: **Marca de agua "Eden3D"** de las piezas: no entra acá. Es la issue #72, después de este encargo.
- D5: **Logo imprimible en 3D:** no entra acá. Es la issue #71.
- D6: **Dominio y repositorio:** quedan como están. Se evalúa en la issue #73.
- D7: **Esquinas** (P1 del diseño): las cortadas en diagonal pasan a las redondeadas de la marca, en un PR al final.
- D8: **Imágenes de perfil** (P2): mismos dibujos, en azul. Quien ya eligió una la ve en azul.
- D9: **Archivos `Eden3D-…` de macetas** (P3): el nombre cambia en la issue #72, con la marca de agua.
- D10: **Pantallas nuevas** de `../Proposals/`: no entran acá. Van después, en la issue #75.

## Supuestos de la Coordinadora (se le informan al dueño)
- S1: el canal de YouTube `@TecnoBearARG` se trata igual que Instagram: el enlace no cambia. El texto
  que lo rodea habla de El Motorcito.
- S2: los metadatos de los archivos descargados pasan a "El Motorcito". No cambian la geometría.

## Propuesta por etapas
El Arquitecto la parte en PR chicos. Orden sugerido: base de colores → portada → generadores → admin,
calidad y diálogos → nombre en archivos y servidor → miniaturas.
`Mantra-Development` se puede promover en cualquier momento: no puede quedar con páginas a medio cambiar
que se lean mal. Si hace falta, se trabaja sobre una rama de integración del encargo.

## Criterios de aceptación
- **CA1.** Dada cualquiera de las 12 páginas, cuando se abre en tema claro u oscuro, entonces usa los
  colores, las tipografías y el logo de El Motorcito según `DESIGN.md`.
- **CA2.** Dado el código de `web/`, cuando corre la batería, entonces un test falla si hay un color HEX
  de interfaz fuera de `tokens.css`. Los colores de las piezas 3D y otras excepciones van en una lista
  explícita y justificada.
- **CA3.** Dado el código de `web/`, cuando corre la batería, entonces un test falla si aparece
  "TecnoBear" fuera de los enlaces a las redes (D1, S1).
- **CA4.** Dada cualquier página, entonces título, descripción, `og:*`, favicon y pie dicen El Motorcito.
- **CA5.** Dados botones, enlaces, textos suaves, avisos y diálogos reales, cuando se mide el contraste
  en los dos temas, entonces cumplen AA. Se mide también a 390 px de ancho, sin desbordes.
- **CA6.** Dados los colores que elige el usuario para su pieza, entonces no cambian: ni las opciones, ni
  los valores por defecto, ni lo que se exporta.
- **CA7.** Dada la portada, entonces no aparece el lema viejo y no queda un hueco en su lugar.
- **CA8.** Dadas las 10 miniaturas, entonces no queda verde lima de la marca vieja y el producto se ve
  igual que antes. El dueño las aprobó.
- **CA9.** Dado un archivo descargado (STL, 3MF), entonces sus metadatos dicen El Motorcito y la
  geometría es la misma que antes.
- **CA10.** Cada PR con cambios visibles trae capturas de antes y después, en los dos temas.

Cada criterio termina en una spec y al menos un test. CA8 y CA10 además los mira una persona.

## Fuera de alcance
- Marca de agua (#72), logo imprimible (#71), dominio y repositorio (#73).
- Nombres internos `eden_*`, `EDEN3D_*`, `__EDEN_AUTH_MOCK` y cabeceras de copyright.
- Rediseñar pantallas o cambiar su estructura (#75): acá cambian color, tipografía, logo, nombre y la
  forma de las esquinas (D7).
- La configuración de Supabase y de Google (nombre en los mails y en el ingreso): no está en el repo.
  El diseño deja la lista exacta de textos para que los cambie quien tiene acceso.

## A definir por arquitectura
- Cómo se pasa de las variables viejas (`--green` y otras) a los tokens, y si los nombres viejos
  sobreviven un tiempo como alias.
- Qué hace cada página con el tema que el usuario ya eligió.
- Qué HEX del JS son de marca y cuáles son de la pieza o del visor.
- Cómo se recolorean las miniaturas sin dependencias nuevas en el repo y sin perder calidad.
- Peso y velocidad de carga de las tipografías en los generadores.
- Convivencia con #39 (inglés y español), que después toca los mismos textos.
