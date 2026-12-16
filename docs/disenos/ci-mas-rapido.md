# Diseño: CI más rápido sin perder cobertura

Encargo: [`docs/encargos/ci-mas-rapido.md`](../encargos/ci-mas-rapido.md) · Autor: Arquitecto · Fecha: 2026-12-12

## 1. Requerimiento

**Problema.** `.github/workflows/calidad.yml` es un solo job de 54 min (motor 742 s + e2e 2441 s
en serie) que corre completo en todo PR, también en los de solo docs. Con varios obreros en
paralelo, el CI es el cuello de botella del equipo, y un e2e inestable lo vuelve a frenar.

**Decisiones cerradas (del dueño, en la idea).**
- D1: «solo docs» = cambios solo en `docs/`, `Proposals/` y `*.md` de cualquier carpeta, salvo `specs/` y `.github/`.
- D2: batería completa siempre en el PR `Mantra-Development` → `main` y en `main`. Sin nocturna.
- D3: se pueden mover chequeos de web a motor si cada spec sigue cubierta y la web conserva un recorrido por herramienta.
- D4: `test_coleccion_guardar_abrir_y_borrar` se arregla en este encargo.
- D5 (P5 de la idea, propuesta por el Arquitecto al diseñar, decidida por el dueño): un `.md` dentro de `engine/` o `web/` es parte del producto y corre la batería completa.
- D6 (P6 de la idea, surgió durante la implementación, decidida por el dueño): PER-005 (`test_la_maceta_por_defecto_arma_rapido`) se estabiliza en este encargo, sin cambiar el límite de producto de 1,5 s.
- D7 (P7 de la idea, decidida por el dueño el 2026-12-13): `DESIGN.md`, y cualquier `.md` que lean los tests o el armado de la web, corre la batería completa (precisa D1, amplía D5).

**Supuestos (medidos o reportados).**
- Runners `ubuntu-24.04` estándar; repo público: minutos sin costo, tope de 20 jobs simultáneos por cuenta (documentado por GitHub, no medido).
- Duración por test: artefactos de la corrida 48993621629 (`main`, verde; bajados y medidos).
  La preparación (checkout + Python + Node + `npm ci` + pip + Chromium) tarda 46 s; `build_site.py` menos de 1 s.
- La falla del inestable (corrida 49005576306, medida en su `web.json`/junit): `TimeoutError` de
  `wait_for_function` de 30 s en `tests/web/test_planes.py:130` (la espera del historial).

**Fuera de alcance.** Qué se publica en Pages y cómo; comportamiento de web o motor; reglas de
protección de ramas.

**Criterios.** CA1–CA11 del encargo, sin cambios. Cómo se prueba cada uno: parte 5.

## 2. Dominio y contratos

Contratos que este diseño toca o no puede romper:

| Contrato | Hoy | Después |
|---|---|---|
| Reporte de pytest (`--resultados x.json`, escrito por `conftest.py`) | `{suite, started, seconds, python, tests[]}` | Igual + bloque `reparto` (ver 3.2). Compatible: el gate acepta reportes sin `reparto`. |
| Gate `tools/spec_matrix.py --strict` | Falla por spec activa sin tests, spec inexistente, test sin spec, test fallado. **Un `--resultados` que no existe no lo hace fallar** (solo lo anota como `missing`). | Las 4 reglas de hoy + reporte faltante, shard faltante o repetido, colección distinta entre shards, test elegido sin resultado, error de colección (QA-003). |
| `_site/calidad/data.json` (tablero, QA-002) | `suites` = una entrada por archivo de reporte | **Mismo contenido lógico** en las claves de hoy: el gate suma los shards de una suite en una sola entrada de `suites` (`motor`, `web`). Se agrega la clave `shards` (detalle por reporte), que el tablero no lee. El tablero no cambia (fuera de alcance tocarlo). |
| Specs | QA-001, QA-002 activas | Nuevas QA-003, QA-004, QA-005, QA-006 (parte 5). Ningún ID existente cambia. |
| Nodeids de tests | 709 motor + 105 web | Iguales hasta el PR 6, que parametriza 3 tests de `test_web.py` por herramienta: 105 − 3 + 25 = **127 web**. Ninguno desaparece sin reemplazo. |
| `data-testid`, esquema Supabase, formato 3MF/STL | — | **No se tocan.** |
| Pages | Sale solo de `push` a `main`; se publica aunque los tests estén en rojo (el tablero muestra la falla) | Igual. |

Invariantes:
- **I1.** Cada test coleccionado corre en exactamente un shard (partición exacta y disjunta).
- **I2.** Todos los shards de una suite calculan la misma partición sin hablarse (determinista: mismo árbol, mismo archivo de duraciones → mismo reparto).
- **I3.** Un CI con algún shard ausente, caído o en rojo nunca termina en verde.
- **I4.** Lo que no es «solo docs» según D1 corre la batería completa; ante la duda, completa.

## 3. Diseño técnico

### 3.1 Forma del workflow (después del PR 4 y el PR 5)

```
cambios (15 s) ──┬── (baterias=false) ── control-docs (~1,5 min)
                 └── (baterias=true) ──┬── motor ×2 (shards) ──┐
                                       └── web ×6 (shards) ────┴── calidad (gate + tablero + página) ── deploy (solo push a main)
```

- **`cambios`**: decide si corren las baterías (3.5) y corre `tools/equipo_check.py` si existe.
- **`motor` ×2 y `web` ×6**: matriz `shard: [1..N]`, `fail-fast: false`. Cada uno instala lo suyo
  (motor: Python + Node + `npm ci` + pip, porque `test_cuentas.py` y `test_servidor.py` usan
  `node_modules` y arman el sitio; web: lo mismo + Chromium), arma `_site` localmente (menos de 1 s;
  sale del mismo SHA y del mismo `package-lock.json`, así que es el mismo sitio que se publica),
  corre su parte y sube `reports/` como artefacto `shard-<suite>-<k>` (`if: always()`, `overwrite: true`).
  Capturas de fallas aparte: `capturas-web-<k>`.
- **`calidad`**: `needs: [cambios, motor, web]`, `if: ${{ !cancelled() && needs.cambios.outputs.baterias != 'false' }}` (los shards, igual; ver 3.5 por qué `!= 'false'`).
  Baja `shard-*` con `merge-multiple: true`, arma `_site`, corre el gate con la **lista explícita** de
  reportes esperados (`reports/motor-{1..2}.json reports/web-{1..6}.json`), sube `reportes-<run_number>`
  (el artefacto combinado de siempre) y, solo en `push` a `main`, el artefacto de Pages. Último paso
  `Resultado`: rojo si `needs.motor.result`, `needs.web.result` o `needs.cambios.result` no es
  `success`, o si el gate falló; anota cada test en rojo con `tools/fallas_ci.py` sobre todos los junit.
- **`deploy`**: igual que hoy (se publica aunque haya tests en rojo: el tablero muestra la falla),
  `needs: calidad`, `if: always() && needs.calidad.result != 'cancelled' && needs.calidad.result != 'skipped' && github.ref == 'refs/heads/main' && github.event_name != 'pull_request'`.
- **Permisos**: `contents: read` arriba; `pages: write` e `id-token: write` solo en `deploy`.
  `concurrency` queda como está (`pages-${{ github.ref }}`, cancela la corrida vieja del mismo PR).
- **Timeouts**: motor 25 min, web 30 min, calidad 10 min (hoy 90 el job único).

Por qué `!cancelled()` y no `always()`: si se cancela la corrida entera (push nuevo al mismo PR), no
tiene sentido correr el gate; la corrida queda «cancelada», que nunca cuenta como verde. Si se cae
**un** shard (timeout, runner perdido, error), la corrida no está cancelada: `calidad` corre, no
encuentra ese reporte y queda en rojo (I3).

### 3.2 Reparto en shards (plugin propio en `conftest.py`, PR 2)

Opción nueva `--shard K/N` (por defecto `1/1`) y `--duraciones RUTA` (por defecto `tests/duraciones.json`).
En `pytest_collection_modifyitems` con `trylast=True` (después de `-k`/`-m`):

1. **Unidades**: cada test es una unidad, salvo los tests que usan un fixture propio con scope
   `module`, `class` o `package` (hoy `mate_app`, `sopa_app`, `api` de `test_servidor.py`, el de
   `test_planes_sql.py`): esos se agrupan por archivo, para no pagar el arranque del fixture en
   varios shards. Se detecta solo, mirando `item._fixtureinfo.name2fixturedefs` y el scope de cada
   definición cuyo `baseid` esté dentro del repo (los fixtures de Playwright no cuentan).
2. **Peso** de una unidad = suma de duraciones de sus tests según `tests/duraciones.json`; un test
   que no figura pesa el valor `resto` de su suite.
3. **Reparto LPT**: unidades ordenadas por (peso desc, clave asc); cada una va al shard con menos
   carga (empate: el de menor índice). Determinista (I2).
4. Se deseleccionan (`config.hook.pytest_deselected`) las que no son del shard K. **Dentro del
   shard se conserva el orden original de pytest** (los fixtures de módulo y la página `app` de
   sesión dependen del orden).

El reporte suma el bloque:

```json
"reparto": {"shard": 2, "de": 6,
            "coleccion": 105, "huella": "<sha256 de los nodeid coleccionados, ordenados>",
            "elegidos": ["tests/web/…::test_x[chromium]", "…"],
            "errores_coleccion": ["tests/web/test_roto.py: ImportError …"]}
```

`coleccion` y `huella` son de **antes** de partir (todos los shards deben coincidir). Siempre se
escribe, también en una corrida local sin `--shard` (queda `1/1`), así el gate controla lo mismo
en local y en CI. Si a un shard le toca cero tests (N mayor que las unidades), pytest sale con 5:
el plugin lo convierte en 0 y el reporte queda con `elegidos: []` (no es error; el gate lo acepta
si la suma cierra).

**`tests/duraciones.json`**: lo genera `tools/duraciones.py` desde reportes reales
(`python tools/duraciones.py reports/*.json --out tests/duraciones.json`). Guarda solo los tests de
2 s o más (unos 150) y un `resto` por suite (promedio de los demás). Si queda viejo, el reparto se
despareja pero sigue siendo correcto (I1 no depende de las duraciones). Se regenera a mano cuando
el resumen del gate muestre un shard 30 % más largo que el promedio.

Simulación con las duraciones de la corrida 48993621629 (medida, sin contar el arranque de cada shard):
web en 6 shards → 407 s cada uno; motor en 2 → 368 s. Con las de la 49005576306: web 359 s.

### 3.3 El gate une los shards y detecta lo que falta (PR 3)

`spec_matrix.load_results` / `build` suman problemas **bloqueantes** (no empiezan con `aviso`):

| Tipo | Cuándo |
|---|---|
| `reporte-faltante` | Un archivo pasado en `--resultados` no existe (hoy solo se anota). |
| `shard-faltante` | En una suite, algún índice de 1..`de` no tiene reporte. |
| `shard-repetido` | Dos reportes con la misma suite y el mismo índice. |
| `reparto-inconsistente` | Shards de una suite con distinto `de`, `coleccion` o `huella`; o la suma de `len(elegidos)` no da `coleccion`; o un nodeid elegido en dos shards. |
| `test-sin-resultado` | Un nodeid de `elegidos` que no está en `tests` de ese reporte (se cortó a mitad). |
| `error-de-coleccion` | `errores_coleccion` no vacío. |

Reportes sin `reparto` (formato viejo) se aceptan con las reglas de siempre. `suites` del JSON de
salida se agrega por nombre de suite (suma de `seconds`, `started` el mínimo), así el tablero sigue
mostrando `motor: … s · web: … s`. `data.json` suma además la clave `shards` (una entrada por reporte: `suite`, `shard`, `de`, `seconds`, `tests`), que el tablero hoy no usa; el resumen Markdown suma una línea por shard (segundos y cantidad
de tests) para ver si el reparto se desparejó.

**Cómo queda cubierto CA6 por dos lados:** el YAML le pasa al gate la lista explícita de archivos
esperados (si falta uno: `reporte-faltante`), y cada reporte trae `de`, así que aunque alguien cambie
la matriz sin cambiar la lista, la inconsistencia da rojo (`shard-faltante`), nunca verde. Y el paso
`Resultado` mira `needs.*.result`: un shard caído es rojo aunque su reporte haya llegado.

**CA5** queda garantizado por `reparto-inconsistente` + `test-sin-resultado` (ningún test coleccionado
se pierde en el reparto). En el PR 4 se compara además, una vez, el conjunto de nodeids contra la
corrida 48993621629 (814 iguales).

### 3.4 Sin `pytest-xdist` (decisión)

No se agrega `pytest-xdist` ni `pytest-split`/`pytest-shard` (regla 4: sin dependencias nuevas).
Motivos: (a) el motor partido en 2 shards ya termina antes que la web (≈ 7 min contra ≈ 9), así
que xdist no baja el reloj del CI; (b) con xdist el plugin de trazabilidad tendría que pasar los
resultados de los workers al controlador (la trampa ya vista), y los shards por proceso no la
tienen; (c) los tests de rendimiento (`test_rendimiento_motor.py`, specs PER) miden tiempos y
compartir CPU entre workers los volvería inestables; (d) un solo mecanismo de reparto para motor y
web, con el bloque `reparto` que ningún plugin de terceros escribe. Unas 80 líneas propias contra
una dependencia. Tampoco se usan acciones de terceros (como `dorny/paths-filter`): `git diff` alcanza.

### 3.5 Filtro «solo docs» (PR 5)

`tools/ci_cambios.py` (solo stdlib), corrido por el job `cambios`, escribe `baterias=true|false` en
`$GITHUB_OUTPUT`. Reglas en orden (I4: ante la duda, `true`):

1. Evento `push`, `workflow_dispatch` o cualquier otro que no sea `pull_request` → `true` (D2).
2. `pull_request` con base `main` → `true` (D2: el PR `Mantra-Development` → `main`).
3. Lista de archivos = `git diff --name-only --no-renames -z HEAD^1 HEAD` sobre el commit de merge que
   arma GitHub (checkout con `fetch-depth: 2`; `HEAD^1` es la punta de la base). Así un renombre
   cuenta origen y destino. Con `-z` (separado por NUL) las rutas salen tal cual, sin las comillas
   y escapes octales que `core.quotePath` les pone a las rutas con tildes (que si no se clasificarían
   como código). Si el comando falla o la lista está vacía → `true`.
4. Es «doc» un archivo que empieza con `docs/` o `Proposals/`, o termina en `.md`; salvo si empieza
   con `specs/` o `.github/` (D1), o con `engine/` o `web/` (D5), o si es uno de los archivos de
   `MD_DEL_PRODUCTO` (D7).
5. `false` solo si todos son «doc».

**D7: los `.md` que leen los tests o el armado.** `MD_DEL_PRODUCTO` es una constante explícita en
`tools/ci_cambios.py`, con rutas exactas desde la raíz; hoy `("DESIGN.md",)` (lo leen
`tests/motor/test_identidad.py` y `tests/web/test_identidad.py`). `engine/fuentes/*.md`, que copia
`tools/build_site.py` y leen `test_topper.py` y `test_mate_medallon.py`, ya entra por D5.
Para que la lista no se desactualice, un test (QA-005) la controla solo, sin `git`:
- recorre `tests/**/*.py` y `tools/build_site.py` con `ast` y junta los **literales de texto** que
  son una ruta o un nombre de `.md` (expresión `^[\w./-]+\.md$`); los comentarios no cuentan (la
  mención a este diseño en `tests/motor/test_gate.py` es un comentario, no una lectura);
- cada literal se resuelve contra los `.md` del repo (sin `node_modules/` ni `.git/`): con `/`, la
  ruta exacta; sin `/`, todos los `.md` con ese nombre (ante la duda, de más);
- cada archivo resuelto tiene que dar `es_doc() == False`; si no, el test falla diciendo qué archivo
  sumar a `MD_DEL_PRODUCTO`.

Así, quien agregue un test que lea un `.md` nuevo ve el rojo en su propio PR (que no es de solo docs,
porque toca `tests/`). Además, un caso fijo: `es_doc("DESIGN.md") is False`.

**Las `if:` usan `!= 'false'`**, no `== 'true'`: si `ci_cambios.py` revienta y no escribe la salida,
las baterías corren (I4). `control-docs` sigue con `== 'false'` (corre solo con un «no» explícito).
Si `cambios` falla, el paso `Resultado` de `calidad` ya lo pone en rojo.

**`pull_request` sin `edited` (decisión).** Con `edited`, el CI correría cuando un PR cambia de base
a `main`, pero también en cada edición del título o la descripción, y por `concurrency` cancelaría
la corrida en curso. No hace falta: la promoción a `main` es siempre un PR **nuevo** (evento
`opened`, corre todo), y el push a `main` corre todo igual (D2).

Se elige un job que decide y no `paths-ignore`: `paths-ignore` saltearía el workflow entero (no
habría `equipo_check` ni control de specs, CA2) y no distingue la base `main` (D2).

**Control de specs en un PR de solo docs** (job `control-docs`, QA-006): en un PR así no cambian
tests ni specs (no son docs), así que el control es estático y barato:
`python -m pytest tests/motor tests/web --collect-only -q --resultados reports/coleccion.json --suite coleccion`
+ `python tools/spec_matrix.py --strict --solo-coleccion --resultados reports/coleccion.json --out reports/coleccion-matriz.json`.
En modo `--collect-only` el plugin escribe cada test coleccionado con `outcome: "coleccionado"`. Con
`--solo-coleccion`, el gate trata `coleccionado` como cubierto y aplica las reglas estáticas: spec
activa sin tests, spec inexistente, test sin spec, ID repetido, error de colección. Sin ese flag,
un `coleccionado` es problema `test-sin-correr` (nadie puede hacer pasar el gate completo con una
colección). No publica nada (`--out` a `reports/`, sin historial). Necesita pip (caché), no Node ni Chromium.

`equipo_check` vive en `cambios` (corre en todo PR, docs o no):
`if [ -f tools/equipo_check.py ]; then python tools/equipo_check.py; else echo "::notice::sin tools/equipo_check.py"; fi`.
Hasta que entre el PR 5, el PR 4 lo deja como paso condicional dentro de `calidad`.

### 3.6 D3: no se mueve nada de web a motor (decisión)

Los e2e lentos miden el visor y la página, no la geometría: `test_tortas_con_topper_y_numero`
mide la torta y el topper en three.js (`__topperMedir`), `test_render_y_pdf_solo_premium` el candado
Pro, el diálogo y las descargas, `test_vista_desde_todos_los_angulos` la cámara. La geometría ya la
cubren los tests del motor. Con shards, mover asserts no baja el reloj. CA9 se cumple sin cambios: no
hay chequeos movidos y el PR 6 deja un caso por herramienta en cada recorrido.

### 3.7 D4: el inestable (PR 1)

Hipótesis (a confirmar por el obrero): `web/historial.js` registra un paso cada 250 ms
(`setInterval(vigilar, 250)`) y solo si la versión del modelo cambió desde la última mirada. El test
escribe «Mateo», espera solo a que termine el armado y abre en seguida un diseño guardado: si el
armado de «Mateo» y el de «abrir» caen dentro del mismo tic, el paso «Mateo» nunca se registra y la
condición de la línea 130 (`claves.at(-2)` es «Mateo») no se cumple nunca: timeout. Con la máquina
cargada es más probable. Arreglo en el test: después de `nombres("Mateo")`, esperar a que el
historial tenga «Mateo» como último paso antes de abrir la colección. Si el obrero encuentra que es
un bug del producto (un usuario real puede perder un paso), lo anota para un encargo aparte y el
test igual espera el registro (fuera de alcance cambiar la web).

### 3.8 D6: PER-005 sin ruido del runner (PR 7)

**Medido.** `test_la_maceta_por_defecto_arma_rapido` arma la maceta por defecto 3 veces y exige
que el mejor tiempo de reloj (`perf_counter`) sea < 1,5 s. Falló sin cambios en el motor en
49009345487 (1,609 s), 49014753646 (1,572) y 49022963293 (1,56) (reportado por la Coordinadora).
En los reportes bajados, el test entero (3 armados) tardó 4,70 s en la 48993621629 y 2,76 s en la
49005576306: el mismo motor anda **1,7 veces más lento según qué máquina toca**. El mejor de N
saca el ruido de otro proceso que roba CPU, no la diferencia de hardware entre runners; por eso
subir los intentos no alcanza: hoy en un runner lento el motor ya está en el límite.

**Diseño: tiempo normalizado a una máquina de referencia.** En el mismo proceso, intercalados
(calibración, armado, calibración, armado… 5 veces cada uno, con `gc.collect()` y `gc.disable()`
durante cada muestra):
- *Calibración*: una carga fija de Python puro, **escrita en el propio archivo de test** (por
  ejemplo, distancia de una grilla de puntos a una lista fija de segmentos, unos 0,3 s). No llama a
  nada de `engine/`: si el motor se vuelve lento, la calibración no se mueve y el rojo no se tapa.
- *Armado*: `eden_web.build({})` con las cachés vaciadas, como hoy.
- `normalizado = min(armados) × CAL_REF / min(calibraciones)` y `assert normalizado < 1.5`
  (el límite de producto no cambia; lo que se fija es en qué máquina vale: la de referencia, que
  queda definida por su tiempo de calibración `CAL_REF`, una constante del test con su origen comentado).
- Guarda: si `min(calibraciones)` está fuera de [CAL_REF/3, 3·CAL_REF], el test falla con «máquina
  fuera de rango» en vez de escalar el límite sin control.
- `record_testsuite_property` deja crudo, calibración y normalizado en el junit, para ver la deriva
  (`record_property` no se escribe con `junit_family=xunit2`, el formato por defecto de pytest).
- La spec PER-005 mantiene ID y límite; su `criterio` agrega «medido en tiempo normalizado a la
  máquina de referencia de CI» (aclaración, no cambio de exigencia).

**Cómo se fija `CAL_REF` (lo mide el obrero, no se supone).** Un commit temporal corre la medición
20 veces por corrida en 5 corridas de CI y otro hace lo mismo con el motor de antes de la
optimización (`engine/` de `7a8db5b^`, el «antes ~2 s» de la spec). Con eso:
1. El cociente armado/calibración tiene que ser estable entre runners (variación ≤ 10 %). Si no lo
   es, la calibración no se parece al motor: se cambia la carga y se vuelve a medir.
2. `CAL_REF` se elige para que el motor actual quede con margen (p95 del normalizado ≤ 1,3 s) y el
   motor viejo en rojo (p5 del normalizado ≥ 1,6 s). Si no existe un `CAL_REF` que cumpla las dos,
   el obrero para y sube la pregunta: no se afloja el límite por cuenta propia.

**Otros tests de tiempo con el mismo patrón** (una sola muestra de reloj contra un límite fijo).
Margen = límite / tiempo del test entero en la corrida lenta (48993621629), así que el margen real es mayor:

| Test | Límite | Test entero (lenta / rápida) | Margen mínimo | Qué se hace |
|---|---|---|---|---|
| `test_rendimiento_motor.py::test_la_maceta_por_defecto_arma_rapido` (PER-005) | 1,5 s c/u | 4,70 / 2,76 s por 3 armados | ≈ 1,0 | PR 7 |
| `test_motor.py::test_tiempos` (PER-001) | 3 s + 5 s | 3,14 / 2,33 s los dos | ≥ 2,5 | Nada: sin fallas registradas. |
| `test_medallas.py::test_misma_capa_al_ras_y_sin_pisarse` (MED-003) | 3 s | 2,21 / 1,30 s | ≥ 1,36 | Vigilar: es el siguiente candidato. Si falla una vez por ruido, usa el mismo helper. |
| `test_medallas.py::test_texto_atras_grabado_y_espejado` (MED-006) | 1,5 s | 0,67 / 0,52 s | ≥ 2,2 | Nada. |
| `test_mate.py::test_rapido` (MAT-007), `test_sopa.py::test_rapido` (SOP-006), MED-002 | 3 / 3 / 2 s | ≤ 1,2 s | ≥ 2,5 | Nada. |

La medición normalizada queda en un helper (`tests/motor/medir.py`), así MED-003 o PER-001 la
pueden usar después sin rediseñar. En este PR solo la usa PER-005 (D6 pide ese test).

## 4. Riesgos y alternativas

| Riesgo | Mitigación |
|---|---|
| Tests acoplados por orden o por la página `app` de sesión que, al repartirse, fallan. | El reparto conserva el orden relativo. El PR 4 lo prueba en corridas reales; si aparece un acople, se arregla el test en ese PR (es solo test). |
| Un shard se cae sin reporte y el resto cubre todas las specs: hoy el gate daría verde. | `reporte-faltante`, `shard-faltante`, `test-sin-resultado` y `Resultado` sobre `needs.*` (3.3). Se rompe a propósito en el PR 4. |
| Cola de jobs: 8 shards por corrida; con 3 PR a la vez son 24, más que el tope de 20. | Se aceptan unos minutos de cola; `concurrency` ya cancela corridas viejas del mismo PR. Si molesta, bajar web a 5 shards (≈ 8 min de tests). |
| El arranque de cada shard (setup ≈ 50 s + primer Pyodide en Chromium) no se reparte. | Contado en la estimación (ver «Estimación de reloj» en la parte 4). |
| `tests/duraciones.json` envejece. | Solo afecta el balance, no la corrección; la línea por shard del resumen avisa. |
| Un PR de solo docs rompe algo que lee un `.md` (los tests leen `DESIGN.md` y `engine/fuentes/LICENCIAS.md`; `build_site.py` copia `web/` y `engine/fuentes/*.md`). | D5 cubre `engine/` y `web/`; D7 cubre `DESIGN.md` y cualquier `.md` que lea un test o el armado, con `MD_DEL_PRODUCTO` y el test que la controla con `ast` (3.5). Lo que se escape (una ruta armada en tiempo de ejecución, sin literal) lo agarra la red de D2 en el PR a `main`. |
| Re-correr solo los jobs fallidos mezcla artefactos de dos intentos. | Mismo SHA, así que son válidos; `overwrite: true` en cada subida. |
| PER-005 normalizado tapa una lentitud real del motor. | La calibración no usa `engine/`; el rojo con el motor de antes y con un armado al doble se muestra en el PR 7; `CAL_REF` queda fijo en el test y solo se cambia con medición nueva en el PR que lo toque. |
| `concurrency` + `!cancelled()`: una corrida cancelada no muestra gate. | Cancelado nunca es verde; el CI que vale es el del SHA final. |
| Conflicto con el PR #47, que agrega `equipo_check` a `calidad.yml`. | El PR 4 mergea la base (`Mantra-Development`) en su rama, sin rebase ni force-push, y conserva el paso (condicional); el PR 5 lo mueve a `cambios`. |

**Alternativas descartadas:** `pytest-xdist` (3.4); `pytest-split` (dependencia, y igual habría que
escribir el bloque `reparto`); reparto por archivo (`test_web.py` solo son 1260 s: no entra en un
shard parejo); armar `_site` una vez y compartirlo por artefacto (Pyodide pesa decenas de MB; subir y
bajar tarda más que armarlo, que es menos de 1 s); `paths-ignore` (3.5); xdist en la web (Chromium
con WebGL por software ya usa la CPU entera).

### Estimación de reloj (PR de código, después del PR 4)

| Tramo | Estimado |
|---|---|
| `cambios` | 0,3 min |
| Shard web más largo: arranque + instalación ≈ 1 min, tests ≈ 7 min (407 s), arranque de páginas que hoy paga un solo test ≈ 0,5–1 min | ≈ 9 min |
| `calidad` (setup, `npm ci`, armar, gate, subir) | ≈ 1,2 min |
| **Total** | **≈ 11 min** (con +30 % de variación entre runners: ≈ 14 min; meta < 20) |
| PR de solo docs: `cambios` + `control-docs` (pip desde caché + colección) | **≈ 2 min** (meta < 5) |

Hasta el PR 4 los PR del encargo corren con el CI de hoy (≈ 55 min); desde el PR 4, ≈ 11 min.

## 5. Fases y pruebas

Specs nuevas en `specs/calidad.yml` (nivel `motor`, prioridad alta). Cada una entra como
`pendiente` en el primer commit de su PR y pasa a `activa` con sus tests, en el mismo PR:

- **QA-003** — El gate falla si falta un reporte, un shard o el resultado de un test elegido, o si los shards no coleccionaron lo mismo.
- **QA-004** — El reparto en shards es una partición exacta, disjunta y determinista, y agrupa los tests que comparten un fixture de módulo.
- **QA-005** — El filtro de cambios saltea las baterías solo en PR de solo docs (D1) y nunca en `main` ni en PR hacia `main` (D2).
- **QA-006** — El control de specs por colección detecta spec activa sin tests, spec inexistente y test sin spec, y no puede hacer pasar el gate completo.

| PR | Qué entra | Specs (ID) | Test automático por criterio | Mostrar el rojo (se rompe a propósito; qué queda en rojo) | Prueba a mano | Modelo |
|---|---|---|---|---|---|---|
| 1 `fix/coleccion-inestable` | Arreglo del test (3.7) con la causa explicada en el PR. Solo `tests/web/test_planes.py`. | PLN-002 (sin cambio) | CA10: el propio test en verde en la batería del PR (49031351345) y repetido 15 veces en verde (49031357997, commit temporal revertido). | Rojo aislado (ver la aceptación de abajo): rama sobre `ac35a85` **sin** la espera nueva y con el historial a 10 s → `TimeoutError` de 30 s, la misma falla de la corrida real (49044659866); con la espera, en verde (49031374252). | — | sonnet |
| 2 `feature/ci-reparto` | `--shard`/`--duraciones` y bloque `reparto` en `conftest.py`; modo `--collect-only` **no** (va en el PR 5); `tools/duraciones.py`; `tests/duraciones.json` generado con la 48993621629; `tests/motor/test_reparto.py`. El workflow no cambia (todo corre `1/1`). | QA-004 | Con ítems de mentira: unión = todo, sin repetidos, mismo resultado dos veces, agrupación por fixture de módulo, test desconocido pesa `resto`, N mayor que las unidades. Uno real: `pytest --collect-only tests/web --shard k/6` para k=1..6 (subproceso) da la colección entera sin repetir. | Hacer que el último shard se saltee su última unidad: `test_reparto` en rojo (falta 1 nodeid). Quitar el agrupado: rojo el caso de fixture de módulo. | Correr local con `--shard 1/2` y `2/2`: los dos `reports/*.json` suman la colección. | **opus** |
| 3 `feature/ci-gate-reportes` | Reglas nuevas del gate y `suites` agregado por suite (3.3), línea por shard en el resumen. `tools/spec_matrix.py`, `tests/motor/test_gate.py`. Se puede hacer en paralelo con el 2 (usa el formato de 3.2 con reportes armados a mano). | QA-003 (QA-001 sigue) | Un caso por tipo de la tabla de 3.3 (cada uno da `gate: false` con su tipo) + reporte viejo sin `reparto` sigue andando + dos shards completos dan verde + `suites` agrega `web` en una entrada. | Volver a la línea de hoy que solo anota `missing`: rojo el caso `reporte-faltante`. Sacar el control de suma: rojo `reparto-inconsistente`. | Ver en el resumen del CI del PR que el tablero quedó igual. | sonnet |
| 4 `feature/ci-paralelo` | Workflow de 3.1 sin `cambios` ni `control-docs` (todo PR corre todo): jobs `motor` ×2, `web` ×6, `calidad`, `deploy`; permisos por job; `equipo_check` condicional en `calidad`. Solo `.github/workflows/calidad.yml`. Depende de 2 y 3. | — (QA-003/004 ya activas) | CA1, CA5, CA6, CA7, CA8 en corridas reales del propio PR (links en el PR): reloj < 20 min; totales 709 + 105 y nodeids iguales a la 48993621629; Pages saltado en el PR. | Commits temporales, uno por corrida, después revertidos: (a) el shard web 2 sale con `exit 1` antes de pytest → `web` y `calidad` en rojo con `reporte-faltante`; (b) `timeout-minutes: 1` en el shard web 3 → rojo (shard caído); (c) un `assert False` en un test del motor → rojo con la spec en `falla` (CA7); (d) una spec activa nueva sin tests → rojo `spec-sin-tests` (CA7). La corrida final, limpia, en verde. | Mirar en Actions que los 8 shards corren a la vez. CA8 en `main`: se verifica en la primera promoción (Pages publicado con el tablero de todos los shards). | **opus** |
| 5 `feature/ci-solo-docs` | `tools/ci_cambios.py`, jobs `cambios` y `control-docs`, modo colección en el plugin y `--solo-coleccion` en el gate; `equipo_check` pasa a `cambios`; README sección «Calidad». Depende de 4. | QA-005, QA-006 | CA2–CA4: tabla de casos de `ci_cambios` (solo `docs/`; `README.md`; `specs/README.md` → todo; `.github/x.md` → todo; `engine/fuentes/LICENCIAS.md` → todo (D5); `DESIGN.md` → todo (D7); ruta con tildes en `docs/` → doc; `ci_cambios.py` que revienta → baterías corren; renombre docs → código; lista vacía; base `main`; `push`; `workflow_dispatch`). QA-006: colección con spec sin tests / test sin spec → rojo; `coleccionado` sin `--solo-coleccion` → rojo `test-sin-correr`. | Sacar la excepción de `specs/`: rojo el caso `specs/README.md`. Sacar `DESIGN.md` de `MD_DEL_PRODUCTO`: rojo el caso fijo y el control por `ast`. Un test temporal que lea `PRODUCT.md`: rojo el control por `ast` (pide sumarlo). Sacar la regla de base `main`: rojo el caso D2. En real: PR descartable (borrador, base = rama del PR 5) con solo un `.md` en `docs/` → < 5 min, baterías saltadas; otro con solo `specs/README.md` → batería completa; si `equipo_check.py` ya está, uno con un estado de 61 líneas → `cambios` en rojo. Se cierran sin mergear. | — | sonnet |
| 6 `test/web-por-herramienta` | `@pytest.mark.parametrize` por herramienta en `test_pantalla_de_carga_de_cada_motor` (9), `test_render_y_pdf_solo_premium` (7) y `test_vista_desde_todos_los_angulos` (9), mismos asserts; `tests/duraciones.json` regenerado con su propia corrida. Depende de 4. | WEB-015, WEB-016, WEB-017 (sin cambio) | CA5: el gate ve 709 + 127 y WEB-015/016/017 con todos sus casos verdes. CA9: un caso por herramienta en cada recorrido. | `assert False` temporal solo para `banda.html` en WEB-016: queda en rojo **solo** ese caso y los otros 6 verdes (hoy el loop cortaba en la primera falla). | — | sonnet |
| 7 `fix/per-005-estable` | Medición normalizada de 3.8: `tests/motor/medir.py` (calibración + intercalado + guarda) y `test_la_maceta_por_defecto_arma_rapido` usándola; `CAL_REF` con su origen; criterio de PER-005 aclarado. Solo tests y `specs/rendimiento.yml`. | PER-005 (mismo ID y límite) | CA11: el test en verde en la batería completa sobre el SHA final del PR (junit con crudo y normalizado), más una corrida de repetición: el test nuevo 100 veces repartido en 5 runners, sin fallas, al lado del viejo con sus fallas contadas; y en verde en el resto del encargo; tests del helper con tiempos de mentira (escala bien, guarda «fuera de rango» en rojo). | Commits temporales, después revertidos: (a) `engine/` de `7a8db5b^` (motor sin la optimización) → PER-005 en rojo; (b) `eden_web.build` llamado dos veces por muestra (motor al doble) → rojo; (c) la versión vieja del test, repetida 20 veces en una corrida, al lado de la nueva repetida 20 veces: se informa cuántas fallan de cada una (la nueva, ninguna). Links a cada corrida. | — | **opus** |

**Aceptado en el PR 7 (#57), 2026-12-12 (DEBE 1 del Analista).** La fila pedía al menos 5 baterías completas. Se acepta en cambio 1 batería completa verde (49035516033) + 100 repeticiones del test nuevo en 5 runners con 0 fallas (49035542729), contra 7/100 y 26/100 del test viejo. Por qué: lo que hay que probar es que el ruido entre runners no tira el test, y 100 muestras en 5 máquinas lo prueban mucho mejor que 5 baterías (5 muestras, unos 250 min de CI). Lo que no se afloja: la batería completa tiene que estar verde sobre el SHA final (el commit del DEBE 2), como cualquier PR.

**Aceptado en el PR 1 (#52), 2026-12-12.** La fila pedía mostrar el rojo con el `setInterval` del historial estirado a 2 s; medido, a 2 s el rojo no sale siempre, porque la falla es probabilística (depende de que dos armados caigan en el mismo tic). Se acepta en cambio el rojo aislado: una rama sobre `ac35a85` sin la espera nueva y con el historial a 10 s da el `TimeoutError` de 30 s de la falla real (49044659866); con la espera, verde (49031374252); y el test repetido 15 veces, verde (49031357997). Por qué: reproduce la misma falla por la causa explicada y muestra que la espera la evita; es lo que el criterio pedía probar.

**Orden de integración (estado al 2026-12-13).** Ya integrados: 3 (#53), 7 (#57), 1 (#52), 2 (#56) y 4 (#59). Sigue: 5 (#63, con D7 y los cambios de 3.5) y 6. Convención: ante un conflicto se mergea la base en la rama, sin rebase ni force-push; el SHA nuevo necesita veredicto nuevo (`docs/equipo/README.md`, Reglas).
1, 2 y 3 se pueden trabajar a la vez (corren con el CI de hoy, ≈ 55 min cada uno). Desde el 4, el
CI de cada PR baja a ≈ 11 min. Todos los PR tocan algo fuera de D1, así que corren la batería
completa (CA3). CA4 queda probado por los tests de `ci_cambios` y, en real, por la primera
promoción `Mantra-Development` → `main` después del PR 5.

## 6. Impacto en el usuario

- **Web y motor:** ninguno. El tablero de calidad muestra lo mismo (suites agregadas).
- **README** (PR 5, sección «Calidad: specs → tests → tablero»): el CI corre en paralelo (motor en 2
  partes, web en 6), un PR de solo docs corre solo el chequeo del equipo y el control de specs, y
  `main` y la promoción corren todo. En «Correr en local» se agrega `--shard K/N` como opcional.
- **Memoria del equipo:** `docs/equipo/memoria/ci-y-ramas.md` ya cuenta el CI en paralelo y el filtro de docs
  con D2, D5 y D7 (actualizada con D7, 2026-12-13; vale cuando entra el PR 5).
- **Aviso al dueño:** CI de un PR de código ≈ 11 min (antes 54); PR de solo docs ≈ 2 min.

**Preguntas al dueño:** ninguna abierta. La de los `.md` del producto quedó decidida como D5 (P5 de la idea), la de PER-005 como D6 (P6) y la de `DESIGN.md` y los `.md` que leen los tests como D7 (P7).
