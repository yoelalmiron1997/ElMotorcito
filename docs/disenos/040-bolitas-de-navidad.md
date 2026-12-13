# Diseño: Bolitas de Navidad (etapa 1)

Encargo: `docs/encargos/040-bolitas-de-navidad.md` (issue #40) · Autor: Arquitecto · Fecha: 2026-12-13
Base medida: `c085ba7` (sale de `f51d439`). Rama de integración: `integracion/40-navidad`.

## 1. Requerimiento

**Problema.** Falta un generador para esta Navidad: una bolita con nombre y motivo, que se imprima sin
soportes, se arme a presión y salga por cantidad.

**Decisiones y supuestos que se respetan.** D1 (solo bolitas, antes que #75), S1 (nombre y motivo; el
calado va en la etapa 2), S2 («Bolitas de Navidad», `navidad.html`, herramienta `navidad`) y S3
(Personalización, «Nuevo»).

**Supuestos técnicos.** Boquilla de 0,4 mm, capa de 0,2 mm, PLA.

**Fuera de alcance.** Lo del encargo. Además: texto en el dorso, dos motivos distintos, elegir la
densidad de la malla y el PDF de consideraciones (Medallas y Llaveros tampoco lo tienen).

**Criterios.** CA1 a CA11 del encargo. La parte 5 dice qué los cubre.

### Lo que el encargo dejaba a definir

| Tema | Decisión |
|---|---|
| Cómo se parte | Por el plano del contorno: un **frente** y un **dorso**, no arriba y abajo. La unión queda de canto y no cruza el nombre. Cada mitad se imprime con la boca en la cama y el polo arriba. |
| Techo de la cúpula | La cavidad no es una esfera: es un **cono a 45°**. El frente termina en un puente redondo plano de 9,4 mm o menos; el dorso llega al eje, sin puente. |
| Argolla | Un anillo plano **apoyado en la cama**, pegado al canto del frente. La bolita cuelga con el nombre mirando adelante. |
| Encastre | El dorso tiene una espiga cilíndrica con cuello a 45° que entra en el frente. La punta de la espiga es lo que apoya en la cama: tampoco necesita soporte. |
| Texto sobre la esfera | Se proyecta derecho desde el frente (no se enrolla): cada punto (x, y) sube hasta la esfera. Paredes verticales, sin voladizos, y de frente se lee sin deformar. |
| «Misma capa» (AMS) | **Se saca.** Sobre una esfera el relieve cruza decenas de capas: no hay una «última capa» común. Quedan «un color» y «dos colores». |
| Miniatura | Vista 3D del propio generador, con un cartel que dice «Vista 3D» (3.6). |

## 2. Dominio y contratos

### 2.1 Geometría (mm)

`R` = radio, `h` = holgura por lado (0,2 por defecto; control de 0,1 a 0,4).

| Nombre | Valor | Para qué |
|---|---|---|
| `ESPESOR` | 2,0 | Pared mínima entre la cavidad y la esfera (la medida mínima está en los polos). |
| `APOYO` | 1,2 | Ancho del canto del frente que toca la cama. |
| `CONO` | 2,6 | Alto y ancho del cono a 45° de la boca. |
| `TRAMO` | 3,0 | Parte cilíndrica que hace presión. |
| `FONDO` | 0,4 | Aire entre la punta de la espiga y el fondo. |
| `H_CONO` | 0,15 | Aire entre conos, medido perpendicular. |
| `ESPIGA` | 2,4 | Pared de la espiga. |
| `CHAFLAN` | 0,5 | En la punta de la espiga, contra la pata de elefante. |
| `RELIEVE` | 0,8 (0,4 a 1,2) | Lo que sobresalen texto y motivo, medido en el radio. |
| `EMBUTIDO` | 0,6 | Lo que el relieve entra en la pared. |
| Argolla | alto 3,0; agujero Ø 5,0; anillo de 2,6; cuello de 11 | Sección del anillo 2,6 × 3,0 = **7,8 mm²**. |

**Perfil del frente** `(r, z)`, boca en z = 0, del polo hacia adentro:
esfera de `(0, R)` a `(R, 0)` → `(R − APOYO, 0)` → `(rs, CONO)` → `(rs, zs)` → `(rb, zt)` → `(0, zt)`.
Con `rs = R − APOYO − CONO`, `zs = CONO + TRAMO + FONDO`, `c = zs + rs`, `e = R − ESPESOR`,
`rb = (c − √(2e² − c²)) / 2`, `zt = c − rb`.

**Perfil del dorso**, ya en su posición de impresión (`p = CONO + TRAMO`, z′ = p − z):
esfera desde `(0, p + R)` hasta cruzar el cono `r + z = k`, `k = R − APOYO − H_CONO·√2` → `(rp, p − (k − rp))`
→ `(rp, CHAFLAN)` → `(rp − CHAFLAN, 0)` → `(ri, 0)` → `(ri, p + R − ESPESOR − ri)` → `(0, p + R − ESPESOR)`.
Con `rp = rs − h`, `ri = rp − ESPIGA`.

En la unión queda una canaleta en V de 1,2 mm: es a propósito, tapa el escalón entre mitades.

**Argolla.** Contorno plano extruido de z 0 a 3, centro en `y = R + 2,5 + 1,6`. El cuello entra en el canto
del frente hasta `r = R − 0,9`; la superficie de adentro está en `r ≤ R − 1,2`, así que no asoma al encastre.
**Va en el frente, con el nombre**: el nombre siempre cuelga derecho aunque el dorso gire.

### 2.2 Invariantes

- **I1.** Cada cáscara es cerrada, tiene volumen positivo y apoya en z = 0.
- **I2.** Ninguna cara que mira abajo pasa de 45° respecto de la vertical, salvo lo apoyado en la cama y un
  solo puente plano redondo de 10 mm o menos.
- **I3.** Armadas, las mitades no se pisan; la distancia entre cilindros es `h` y entre conos 0,15.
- **I4.** Toda cáscara del relieve tiene el piso adentro de la pared, entre `R − ESPESOR` y `R`: nada suelto.
- **I5.** El relieve queda a 0,78·R del eje o menos: no toca el canto ni la argolla y no agranda la caja.
- **I6.** La letra mide **6 mm** de mayúscula o más; ningún trazo de motivo mide menos de 1,2 mm. Si un nombre
  no entra así, no se genera y se dice cuál y qué hacer. Nunca se corta un texto.

### 2.3 Contrato del motor (`navidad_web.py`)

Mismas funciones que `medalla_web.py`: `info`, `build`, `build_placa`, `export_3mf`, `export_stl`, `cotizar`.

| Opción | Valores | Defecto |
|---|---|---|
| `nombres` | lista como en Llaveros; un guion (`- x3`) es una bolita sin texto | `Lucas x2\nSofía` |
| `motivo` | `ninguno`, `copo`, `estrella`, `rayas` | `copo` |
| `fuente` | las 9 de `medalla_core.FUENTES` | `lilita_one` |
| `diametro` | 50 a 100 | 70 |
| `relieve` / `holgura` / `separacion` | 0,4 a 1,2 / 0,1 a 0,4 / 2 a 10 | 0,8 / 0,2 / 4 |
| `colores` | `uno`, `dos` | `dos` |
| `impresora`, `ver`, `placa` | como Medallas | `a1mini`, 0, 0 |

Límites: 24 caracteres por nombre, 30 nombres distintos, cantidad de 1 a 99 y **60 bolitas por tanda**. Lista
vacía, carácter que la tipografía no trae o límite pasado: `ValueError` en español, como Medallas.

`build()["summary"]`: las claves comunes de Medallas (`valid`, `errors`, `warnings`, `sku`, `seconds`, `motor`,
`ver`, `total`, `distintos`, `nombres`, `por_nombre`, `placas`, `cama_mm`, `triangulos`, `actual`) más `motivo`,
`colores`, `diametro_mm`, `relieve_mm`, `holgura_mm`, `capas_color`, `mitades` y `notas`.
`actual` = `{nombre, cantidad, letra_mm, renglones, medidas_mm: [ancho, alto con argolla, fondo]}`.

- `build` devuelve la bolita **armada y colgada** (z hacia arriba, el frente hacia −y). Partes: `FRENTE`,
  `DORSO` y, con dos colores, un solo `RELIEVE` con los dos lados.
- `build_placa` y los archivos van en **posición de impresión**. Cada lugar de una placa es
  `{k, nombre, pieza, x, y, w, h}`: `pieza` es `frente` (k = índice del nombre) o `dorso` (k = cantidad de
  nombres; el dorso es igual para todos). `por_nombre` cuenta frentes. `capas_color` es un entero, o `null` en un color.
- SKU: `Bolita-Lucas-x2`, o `Bolitas-2-nombres-x3`. Una bolita sin nombre se llama «Lisa».
- 3MF: un objeto por mitad (3 bolitas = 6 objetos), el relieve en el filamento 2. STL: `Bolita-Lucas_x2.stl`,
  `Bolita-Lucas_relieve_x2.stl`, `Bolita-dorso_x3.stl`, `Bolita-dorso_relieve_x3.stl`.
- `notas` trae siempre: «El encastre está calculado, pero todavía no se probó con una impresión: hacé una antes de
  toda la tanda.» Se saca cuando alguien la imprima y pase la holgura real.

**Base y cuotas.** `herramienta_valida` y los dos `check` de `public.feedback` suman `'navidad'`. No cambia
ninguna tabla, columna ni política. Los `data-testid` que ya existen no cambian.

## 3. Diseño técnico

### 3.1 Motor (`engine/`, solo biblioteca estándar)

- **Torno:** `torno(perfil, n)` gira el perfil y cierra en el eje. `n` sale de un error de cuerda de 0,01 mm,
  redondeado a múltiplo de 4.
- **Relieve:** contornos → `medalla_core._orientar` (**obligatorio**: las tipografías vienen al revés y sin eso
  las letras desaparecen con la malla cerrada igual; pasó en el prototipo) → agrupar contorno y agujeros →
  `eden_floor.earcut` → partir al medio toda arista mayor a `√(0,24·R)`, compartiendo el punto medio entre
  vecinos → piso en la esfera `R − 0,6`, techo en `R + relieve` y paredes en las aristas sin vecino.
- **Texto:** se prueban los cortes por espacios en 1, 2 o 3 renglones y gana el de letra más grande. Tiene que
  entrar en el círculo `0,78·R` y, en alto, en ±0,36·R con motivo o ±0,70·R sin motivo; mayúscula hasta 0,62·R.
  Cada renglón se centra por su caja, con 0,16 de mayúscula entre uno y otro.
- **Si no llega a 6 mm:** `«María Ángeles Muñoz» no entra legible en 50 mm con el copo: sacá el motivo, acortalo
  o usá una de 66 mm o más.` La medida se calcula, porque la letra crece en proporción al diámetro. Si ni 100 mm
  alcanza, esa parte no se dice.
- **Motivos:** el frente con texto lleva dos chicos (centro a ±0,58·R, radio 0,17·R) o cuatro rayas (±0,50 y ±0,66·R).
  El dorso, y el frente sin texto, llevan uno grande (copo 0,66·R, estrella 0,62·R) o cinco rayas. El copo es **un
  solo contorno**, para que no se pise a sí mismo.
- **Se reutiliza sin tocar:** `llavero_core.leer_nombres`, `acomodar`, `IMPRESORAS`; `llavero_web._3mf`, `_stl`,
  `_pack`, `_limpio`; `medalla_core.FUENTES` y `_orientar`; `topper_core.extruir` y `estrella`; `cotizador`. El error
  de `acomodar` habla de llaveros: se atrapa y se cambia, como en Medallas. El dorso se arma una sola vez.

### 3.2 Página y worker

`navidad.html`, `navidad.js` y `navidad-worker.js` salen de los de Medallas: controles, vistas «La bolita» y «En la
impresora», tabla por nombre con − y +, cotizador, historial, foto Premium. Estado `window.__navidad` y visor
`window.__navidadViewer`. El worker carga los archivos de Medallas más los dos de `navidad`.

`data-testid` nuevos: `inp-nombres`, `sel-motivo`, `sl-holgura`, `modo-bolita`, `f-colores`, `nota-encastre`; el
resto, los mismos que Medallas. Colores de la vista, ya fijados para que los PR 2 y 3 no se esperen:

- Bolita: Rojo `#d8261f`, Verde `#2d6a3f`, Dorado `#d4a017`, Plateado `#b9bdc4`, Blanco `#f4f1ea`, Azul `#1f3fb0`, Negro `#2c2c2c`.
- Relieve: Blanco `#f4f1ea`, Dorado `#d4a017`, Plateado `#b9bdc4`, Rojo `#d8261f`, Verde `#2d6a3f`.
- En `navidad.js`, solo `0xd8261f` y `0xf4f1ea`, en ese orden. La interfaz usa tokens, sin HEX nuevos.

Texto de ayuda de «dos colores»: `Cambia de color en unas N capas: hace falta un sistema multicolor (AMS) y gasta
tiempo y filamento de purga. Sin AMS, elegí un color.` Un cambio a mano en una altura no sirve acá, y se dice.

### 3.3 Base, servidor y permisos

`MODULOS` de `server/api.py` suma `"navidad": "navidad_web"`. `create or replace` y `drop constraint if exists` ya
hacen que `esquema.sql` se pueda correr de nuevo. **Orden al publicar: primero el esquema, después la web**; al
revés, una cuenta no puede bajar ni dejar feedback de `navidad` hasta que se corra.

### 3.4 Errores y concurrencia

Todo corre en el worker y los errores del motor llegan como `valid: false`. `build` arma solo la bolita que se ve y el
plan de placas; la tanda entera se arma recién al descargar o cotizar.

### 3.5 La puerta abierta a la etapa 2

La cavidad ya existe. El calado de una luz es un agujero en el polo del dorso (la pared ahí mide 2 mm) o en el
puente del frente. Reno y pino son dos contornos más en `motivo()`.

### 3.6 Miniatura

1. Con `_site/navidad.html` abierta en un navegador con placa de video: rojo y blanco, «Sofía», copo, 70 mm.
2. `window.__navidadViewer.photo(1200, 675, "image/webp")`. Ya existe y no se toca.
3. En un lienzo se dibuja el cartel «Vista 3D», donde las otras llevan el suyo (caja `[32, 25, 359, 121]`, colores
   de DESIGN.md), y se guardan `navidad.webp` (1200 × 675) y `navidad_600.webp` (600 × 338).
4. El `alt` empieza con «Vista 3D de…». Ni el `alt`, ni la tarjeta, ni el pop-up dicen «foto» o «impresa».

**Cambio pedido por el dueño (2026-12-13):** en lugar de la vista del generador, la miniatura es una escena con tres bolitas armada aparte con mallas del motor, con el mismo cartel «Vista 3D». Los pasos 1 y 2 ya no valen tal cual; el `alt`, el cartel y los pesos siguen.

No entra en `tools/marca/miniaturas.json`: esa lista compara contra originales con lima y acá no hay. No se suma
una herramienta al repo para una sola imagen; el PR describe los pasos. Cuando haya una foto real, se cambia.

## 4. Riesgos y alternativas

### Medido en el prototipo

Descartable, en Pyodide sobre Node en esta PC. **No** es el tiempo del navegador.

| Qué | 50 mm | 80 mm | 100 mm |
|---|---|---|---|
| Mallas cerradas (3 motivos y sin motivo × sin texto, «Sofía», «María Ángeles Muñoz») | 12 de 12 | 12 de 12 | 12 de 12 |
| Armar una bolita | hasta 0,14 s | hasta 0,17 s | hasta 0,19 s |
| 3MF de una bolita | 114 a 360 KB | 185 a 518 KB | 207 a 581 KB |
| STL de una bolita | 0,7 a 1,9 MB | 1,1 a 2,7 MB | 1,4 a 3,1 MB |
| Triángulos | 15 a 39 mil | 23 a 56 mil | 28 a 64 mil |
| Peor voladizo / puente | 45,0° / 9,4 mm | 45,0° / 8,9 mm | 45,0° / 8,8 mm |
| Apoyo en la cama, frente sin argolla / dorso | 184 / 233 mm² | 297 / 412 mm² | 372 / 532 mm² |
| Letra de «Sofía» con copo | 12,3 mm | 19,7 mm | 24,6 mm |
| Peso estimado (2 paredes, 15 %) | 22 g | 63 g | 107 g |
| Capas con dos colores (una placa con frente y dorso) | unas 83 de 153 | unas 111 de 228 | unas 130 de 278 |

- Encastre: de 50 a 100 mm cada 5, con holgura 0,1, 0,2 y 0,4, las mitades no se pisan; con 0,2, la menor distancia
  es 0,15 (los conos).
- Frente, dorso y argolla: 459 cáscaras (cada milímetro de 50 a 100, tres holguras), todas cerradas y con volumen positivo.
- Relieve cerrado con las 9 tipografías, 6 textos con acentos, ñ, números y tres diámetros (162 casos). El área de
  las letras coincide con la del contorno con 0,54 % de diferencia o menos.
- Trazo: con mayúscula de 6 mm, una boquilla de 0,8 mm (dos pasadas) entra en más del 95 % del área de las letras
  en las 9 tipografías. Pacifico y Lobster pierden mucho: quedan afuera.
- Tanda de 30 nombres de 60 mm: 1,8 s de armado, 2,4 s de 3MF, 7,2 MB.
- Placas en la A1 mini: a 50 mm entran 3 bolitas por placa; a 70, dos; a 80, una; a 100, una bolita ocupa dos placas.

### Riesgos

| Riesgo | Qué se hace |
|---|---|
| **Nadie imprimió una.** El encastre depende de la máquina y el filamento. | Control de holgura, aviso visible y una gota de pegamento recomendada. No se dice «probado». Pregunta P1. |
| Dos colores cuesta unas 80 a 130 capas con cambio. | Se informa el número antes de bajar y «un color» está al lado. |
| El frente apoya en un aro de 1,2 mm. | Más la argolla, 184 mm² o más. Ayuda: si la cama no agarra, usar borde (brim). |
| Escalones de capa cerca del polo, donde está el nombre. | Es propio de imprimir una esfera así; el relieve de 0,8 mm lo tapa en parte. Con capa de 0,12 mejora. Va en la ayuda. |
| Relieve y cuerpo se superponen 0,6 mm en dos filamentos. | El laminador tiene que darle ese volumen al relieve, que va último. **Sin verificar** en Bambu Studio: es prueba manual del PR 1. |
| Un nombre largo frena toda la tanda. | El error dice cuál y cómo arreglarlo. Es preferible a entregar algo ilegible. |

### Alternativas descartadas

- **Mitades arriba y abajo:** la unión cruza el nombre y la argolla queda en el polo, donde no apoya.
- **Cúpula esférica:** techo casi horizontal; necesita soportes.
- **Maciza, con relleno del laminador:** más simple, pero le cierra la puerta a la luz y gasta más.
- **Anillo de unión suelto:** tres piezas por bolita y CA6 pide seis mitades para tres.
- **Pestañas o rosca:** más chances de fallar y sin una impresión para ajustarlas.
- **Cara plana para el texto:** dos colores en pocas capas, pero deja de ser una bolita.
- **Texto enrollado en la esfera:** letras deformadas y voladizos en los costados.

## 5. Fases y pruebas

**Tres PR**, todos contra `integracion/40-navidad`, sin archivos en común. Se empiezan los tres a la vez; se integran
**1 → 2 → 3**. El 2 programa contra 2.3 y necesita el 1 para su CI; el 3 necesita el 2 para los tests que abren la
página y para la miniatura. Base, listas y documentación del 3 no esperan a nadie. Cuando entra uno, se mergea
la base en los otros.

| PR | Qué entra | Specs | Test por criterio | Prueba a mano | Modelo |
|---|---|---|---|---|---|
| 1 `feature/40-motor` | Motor, puente, armado del sitio, servidor | NAV-001 a NAV-006 | CA1 a CA7 | Abrir el 3MF en Bambu Studio: 6 objetos, color 2 en el relieve, sin soportes | **opus** |
| 2 `feature/40-pagina` | Página, worker, pantalla de carga | NAV-007, NAV-008 | CA5, CA6 y CA7 en la web, CA11 | Celular, dos temas, 20 bolitas | sonnet |
| 3 `feature/40-catalogo` | Base, planes, colecciones, feedback, makes, portada, miniatura, guardas, documentación | NAV-009 a NAV-011 | CA8 a CA11 | Tarjeta y pop-up en los dos temas; mirar la miniatura | sonnet |

Cada PR tiene su archivo de specs (prefijo `NAV` en los tres), con su `area`: `specs/navidad.yml` («Bolitas de Navidad»),
`specs/navidad_web.yml` («Bolitas de Navidad: página») y `specs/navidad_catalogo.yml` («Bolitas de Navidad: catálogo y
cuentas»). Cada spec entra `pendiente` en el primer commit y queda `activa` con su test.

### PR 1: motor

Archivos: `engine/navidad_core.py` y `engine/navidad_web.py` (nuevos), `tools/build_site.py` (`WEB_MODULES`: si falta, el
navegador no encuentra el motor), `server/api.py` (`MODULOS`), `specs/navidad.yml`, `specs/licencia.yml` y
`tests/motor/test_autoria_archivos.py` (de 9 a 10 generadores), `tests/motor/test_navidad.py`.

| Spec | Qué | Cómo se mide |
|---|---|---|
| NAV-001 | Mallas cerradas y nada suelto (CA1) | Diámetros 50, 63, 80 y 100 × 3 motivos y sin motivo × con y sin texto: cada cáscara cerrada, volumen positivo, z mínimo 0. Por cáscara del relieve, todos los vértices del piso entre `R − 2` y `R`. **El área de las letras coincide con la del contorno rellenado en grilla, ±2 %** (atrapa letras que desaparecen con la malla cerrada). Para `topper_core.Grilla`, corré el origen una fracción: con coordenadas enteras se saltea filas. |
| NAV-002 | Encastre (CA2) | 50 a 100 cada 5, holgura 0,1, 0,2 y 0,4: se sacan los perfiles de las **mallas devueltas**, se pasa el dorso a la posición armada, se muestrea cada 0,1 mm. Ningún punto del dorso adentro del frente; distancia entre cilindros `h` ±0,03 y entre conos 0,15 ±0,03. |
| NAV-003 | Sin soportes (CA3) | Por triángulo de `FRENTE` y `DORSO` que mira abajo, sin los de la cama: ángulo con la vertical de 45,5° o menos. Los horizontales solo pueden ser un disco de Ø 10 o menos. Pared mínima 1,95. Con la argolla, todo apoya en z = 0. |
| NAV-004 | Argolla (CA4) | Agujero de 5,0 ±0,05; corte del anillo por su centro de 7,5 mm² o más; el cuello entra 0,8 mm o más en el canto y ningún vértice pasa de `R − 1,2`. |
| NAV-005 | Texto y motivos (CA5) | Las 9 tipografías con `ÁÉÍÓÚÜÑ`, minúsculas y números: cerradas. Letra de 6 mm o más, o error con el nombre y la medida que sí sirve (y con esa medida, genera). Todo a 0,78·R o menos. Trazo con mayúscula de 6 mm: una abertura de 0,8 mm conserva 95 % o más del área del alfabeto. |
| NAV-006 | Lista, placas y archivos (CA6, CA7) | `Lucas x2` y `Sofía`: 3 frentes y 3 dorsos, adentro de la cama y separados. Tanda de 100 mm en la A1 mini: avisa las placas. 3MF con 6 objetos y el relieve en el extrusor 2. STL con los nombres de 2.3. Autoría y `server.api.generar("navidad", …)`. Guion = sin texto. 61 bolitas = error. Una bolita en menos de 2 s. |

**Mostrar el rojo:** sacar `_orientar` (NAV-001, área); cavidad esférica (NAV-003); `h = 0` (NAV-002); argolla corrida 1,5 mm
hacia afuera (NAV-004); bajar el mínimo de letra a 3 mm (NAV-005).

### PR 2: página

Archivos: `web/navidad.html`, `web/navidad.js`, `web/navidad-worker.js`, `web/cargando.js` (nombre y dibujo),
`specs/navidad_web.yml`, `tests/web/test_navidad.py`. Supera las 400 líneas porque copia la estructura de Medallas;
en la descripción va qué cambia respecto de ella.

- **NAV-007:** arranca con 3 bolitas a 70 mm; cambiar nombre, motivo, diámetro y colores recalcula; − y +; las dos vistas
  (6 piezas en la impresora); la letra que no entra se avisa y apaga las descargas; 3MF y STL bajan; deshacer restaura; la nota
  del encastre y las capas con cambio se ven; sin errores.
- **NAV-008:** dos temas, 1360 y 390 px, sin scroll horizontal y contraste AA con el resultado dibujado (`CONTRASTE` de
  `web_helpers.py`); vista grande con doble clic.

**Mostrar el rojo:** quitar `navidad_core.py` del worker; quitar la nota del encastre.

### PR 3: catálogo, cuentas y documentación

| Grupo | Archivos |
|---|---|
| Web | `web/planes.js`, `web/colecciones.js`, `web/feedback.js`, `web/makes.js`, `web/herramientas.js`, `web/index.html` (pop-up `navidad-modal`) |
| Miniatura | `web/assets/herramientas/miniaturas/navidad.webp` y `navidad_600.webp` |
| Base | `supabase/esquema.sql`: los dos `check` de feedback y `herramienta_valida` |
| Specs | `specs/navidad_catalogo.yml`; `specs/identidad.yml` (de 14 a 15 páginas, de 10 a 11 herramientas, de 117 a 129 colores); `specs/cuentas.yml` (CUE-016) |
| Tests de motor | `test_colores_pieza.py` y `colores_pieza.json` (11 herramientas, 129 colores), `test_paginas_marca.py`, `test_planes_sql.py`, nuevo `test_navidad_catalogo.py` |
| Tests web | `test_web.py` (rutas, cantidad de tarjetas de 10 a 11, encabezado, `ESTADOS`, `VISORES`, `PAGINAS_MARCA`, feedback; afuera de `ESTADOS_PREMIUM`, como Medallas), `test_planes.py`, `test_makes.py`, `test_marca_generadores.py`, `test_contraste_paginas.py`, nuevo `test_navidad_catalogo.py` |
| Documentación | `README.md` (tabla, sección, carpetas, 15 páginas), `PRODUCT.md` (páginas y «Once generadores»), `DESIGN.md` («Estado» y «Tarjeta de generador») |

- **NAV-009 (CA10):** `navidad` está en la web, la base y el servidor, leído de los archivos. En Postgres: se crea la base con
  las listas viejas y una fila en `feedback`, `disenos`, `makes` y `descargas`; se corre el esquema nuevo **dos veces**; las filas
  siguen y `navidad` entra en las cuatro. Los makes y descargas usan un uuid distinto del de los otros tests.
- **NAV-010 (CA8):** cupo «4 de 5», colección con nombre y vuelta a abrir, feedback preseleccionado y makes «las bolitas de Navidad».
- **NAV-011 (CA9):** la tarjeta se ve y filtra por Personalización; la miniatura carga, mide 1200 × 675 y 600 × 338, pesa menos de
  200 y 70 KB; el `alt` empieza con «Vista 3D» y no dice «foto» ni «impres»; el pop-up abre `navidad.html`.

**Mostrar el rojo:** sacar `navidad` de `herramienta_valida`; sacarla de `planes.js`; poner «Foto de» en el `alt`.

### Revisado y no se toca

`viewer.js`, `historial.js`, `premium.js`, `servidor.js`, `cotizador.js`, `motor-carga.js`, `home.js` (arma las tarjetas desde
`herramientas.js`), `tools/marca/miniaturas.json`, `test_miniaturas.py`, `test_guardas_marca.py` (los colores de pieza van en
`<option>` y `0x`, que ya acepta), `test_historial_paginas.py` (tampoco tiene Medallas), `server/pdf.mjs`, `deploy/` y el CI.
`tests/duraciones.json` no se toca: solo balancea shards. Se regenera después, con `tools/duraciones.py` y una corrida real.

## 6. Impacto en el usuario

- Tarjeta nueva en la portada y página propia. README con la sección «Bolitas de Navidad».
- El pop-up cuenta: nombre con acentos, tres motivos o sin motivo, dos mitades que encastran, argolla, sin soportes, por cantidad.
- **Para el dueño al publicar:** correr `supabase/esquema.sql` antes de mergear a `main`.

### Pregunta para el dueño (no frena a los obreros)

**P1. ¿Quién imprime una bolita de prueba de 70 mm antes de publicar?**
1. (Recomendada) El dueño u otra persona con impresora, con el 3MF del PR 1; se ajusta la holgura si hace falta y se saca el aviso.
2. Se publica ya, con el aviso de que el encastre no se probó.
3. Se espera a la prueba para publicar, aunque se pase la fecha.
