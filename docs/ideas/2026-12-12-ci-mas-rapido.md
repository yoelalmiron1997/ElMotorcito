# Idea: CI más rápido sin perder cobertura

Fecha: 2026-12-12 · Origen: pedido de la sesión principal (Coordinadora) · Estado: decidida (D1–D6), pasó a encargo

## 1. Cómo está hoy (medido)

Medido en la corrida [48993621629](https://github.com/yoelalmiron1997/ElMotorcito/actions/runs/48993621629)
de `main`, en verde (tiempos de la API de Actions):

| Paso de `.github/workflows/calidad.yml` | Tiempo |
|---|---|
| Preparación (checkout, Python, Node, dependencias, armar la web) | 49 s |
| Tests del motor (`pytest tests/motor`, 709 tests) | 742 s (12 min 22 s) |
| Tests e2e (`pytest tests/web`, Playwright, 105 tests) | 2441 s (40 min 41 s) |
| Gate de specs + reportes + Pages | 4 s |
| **Total del job** | **54 min** |

- Un solo job (`test`), los pasos uno detrás del otro, sin `pytest-xdist`.
- `tests/web/test_web.py` suma el 52 % del e2e (1260 s). Los más lentos recorren todas las
  herramientas en un solo test: `test_render_y_pdf_solo_premium` (248 s, `test_web.py:793`),
  `test_vista_desde_todos_los_angulos` (167 s, `:866`), `test_pantalla_de_carga_de_cada_motor`
  (97 s, `:756`); y `test_topper.py::test_tortas_con_topper_y_numero` (199 s, `:138`).
- Motor: `test_patitas` 110 s (`test_cadenas_cerradas_y_con_holgura`, 28 s por cada una de las
  3 holguras) y `test_llaveros` 107 s.
- El workflow corre en **todo** `pull_request`, sin filtro de rutas: un PR que solo toca docs
  (por ejemplo, el #47) corre la batería completa, unos 55 min.
- Falla intermitente por timeout en `tests/web/test_planes.py::test_coleccion_guardar_abrir_y_borrar`
  (corrida 49005576306, del PR #47; reportado por la sesión principal).
- El repo es **público**: los minutos de Actions en runners estándar no tienen costo, así que
  repartir en varios jobs no sale plata (sí tiene un tope de jobs simultáneos por cuenta).
- No hay reglas de protección en `Mantra-Development` ni en `main` (API: 404), así que no hay
  checks obligatorios con nombre fijo que romper.
- Trampa ya vista al leer el código: el plugin de trazabilidad (`conftest.py`) junta los
  resultados en memoria del proceso y escribe un solo JSON al final. Con `pytest-xdist` o con
  shards, eso hay que resolverlo, o el gate (`tools/spec_matrix.py`) vería menos tests de los
  que corrieron. El gate ya acepta varios archivos (`--resultados a.json b.json …`).

## 2. Qué se propone

Que la batería completa de un PR tarde **menos de 20 min** y un PR de solo documentación
**menos de 5 min**, sin perder ningún test y con el gate de specs fallando cuando debe.
Palancas a evaluar por arquitectura (no son decisiones del dueño):

1. Motor y web en jobs paralelos.
2. `pytest-xdist` en el motor.
3. e2e repartidos en varios shards que corren a la vez; el gate une los reportes de todos.
4. Partir por herramienta los tests que hoy recorren todas, para poder repartirlos.
5. Filtro por rutas: los PR de solo docs corren el chequeo del equipo y un control de specs,
   sin las baterías.
6. Pasar a `tests/motor` los asserts de e2e que en realidad verifican el motor.

Se mantiene: el deploy a Pages sale solo de `main`; a `main` no entra nada sin el team-leader.

## 3. Qué falta decidir (preguntas al dueño)

**P1. ¿Qué cuenta como «PR de solo documentación» (el que se saltea las baterías)?**
- a) **Cambios solo en `docs/`, `Proposals/` y archivos `.md` de cualquier carpeta, salvo
  `specs/` y `.github/` (recomendada).**
- b) Solo la carpeta `docs/`.
- c) No saltear nunca: todo PR corre todo, solo que más rápido.

**P2. Cuando un PR de solo docs se saltea las baterías, ¿qué red de seguridad queda?**
- a) **La batería completa corre igual en el PR en borrador `Mantra-Development` → `main` y en
  `main` antes de publicar (recomendada).**
- b) Además, una vez por noche sobre `Mantra-Development`.
- c) Ninguna extra.

**P3. ¿Se pueden mover chequeos de la web a los tests del motor, si verifican lo mismo?**
- a) **Sí, siempre que cada spec siga cubierta y la web conserve al menos un recorrido por
  herramienta (recomendada).**
- b) No: los e2e quedan como están; solo se reparten.

**P4. El test que falla a veces (`test_coleccion_guardar_abrir_y_borrar`), ¿entra en este encargo?**
- a) **Sí, se arregla acá: con shards en paralelo, un test inestable frena más seguido (recomendada).**
- b) No, va a un encargo aparte.

**P5 (propuesta por el Arquitecto al diseñar; la respondió el dueño).** Hay `.md` que son parte del
producto (`engine/fuentes/LICENCIAS.md`, que leen los tests; los `.md` de `web/`, que se publican).
¿Cuentan como «solo docs»?
- a) **No: un `.md` dentro de `engine/` o `web/` corre la batería completa (recomendada).**
- b) Sí: todo `.md` es docs, como D1 al pie de la letra.

**P6 (surgió durante la implementación; la respondió el dueño).** El test de rendimiento PER-005
falla por lentitud del runner sin cambios en el motor y frena los PR del encargo. ¿Qué hacemos?
- a) **Estabilizarlo en este encargo, con el mismo límite de producto (recomendada).**
- b) Re-correr cuando falle.
- c) Encargo aparte.

**P7 (surgió en la revisión del PR 5; la respondió el dueño).** `DESIGN.md` (raíz) cuenta como «solo docs»
por D1, pero lo leen 9 tests de identidad de marca (IDV-001 a IDV-005). ¿Qué hacemos?
- a) **Corre todo: `DESIGN.md`, y cualquier `.md` que lean los tests o el armado de la web, es producto (recomendada).**
- b) Aceptar el riesgo; aparece en el próximo PR de código o en la promoción a `main`.

## Decisiones

Relevadas el 2026-12-12 (el dueño eligió entre las opciones; no son citas textuales).
En los siete casos eligió la recomendada.

- **D1 (P1):** «Solo docs» = cambios solo en `docs/`, `Proposals/` y archivos `.md` de cualquier
  carpeta, salvo `specs/` y `.github/`.
- **D2 (P2):** Red de seguridad: la batería completa corre igual en el PR en borrador
  `Mantra-Development` → `main` y en `main` antes de publicar. Sin corrida nocturna.
- **D3 (P3):** Se pueden mover chequeos de la web al motor si cada spec sigue cubierta y la web
  conserva al menos un recorrido por herramienta.
- **D4 (P4):** El test inestable `test_coleccion_guardar_abrir_y_borrar` se arregla en este encargo.
- **D5 (P5, propuesta por el Arquitecto, decidida por el dueño):** Un `.md` dentro de `engine/` o `web/` es parte del producto: corre la batería completa.
- **D6 (P6, decidida por el dueño):** El test de rendimiento `test_rendimiento_motor.py::test_la_maceta_por_defecto_arma_rapido` (PER-005) falló por ruido del runner en 3 corridas sin cambios en el motor (49009345487, 49014753646, 49022963293). Se estabiliza en este encargo, con el mismo límite de producto.
- **D7 (P7, decidida por el dueño el 2026-12-13):** `DESIGN.md`, y cualquier `.md` que lean los tests o el armado de la web, no es «solo docs»: corre la batería completa. Precisa D1 y amplía D5.

Pasa a encargo: [`docs/encargos/ci-mas-rapido.md`](../encargos/ci-mas-rapido.md).
