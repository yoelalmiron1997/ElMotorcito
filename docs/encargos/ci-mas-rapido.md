# Encargo: CI más rápido sin perder cobertura

Fecha: 2026-12-12 · Pedido por: dueño del producto · Estado: en curso
Idea de origen: [`docs/ideas/2026-12-12-ci-mas-rapido.md`](../ideas/2026-12-12-ci-mas-rapido.md)

## Cómo está hoy (medido)
Ver la idea de origen (parte 1). En corto: `.github/workflows/calidad.yml` es un solo job de
54 min (motor 742 s + e2e 2441 s, en serie, sin `pytest-xdist`), corre completo en todo PR
(también los de solo docs) y tiene un e2e inestable (`tests/web/test_planes.py::test_coleccion_guardar_abrir_y_borrar`).
El plugin de trazabilidad (`conftest.py`) escribe un solo JSON por proceso; el gate
(`tools/spec_matrix.py --strict`) ya acepta varios `--resultados`.

## Decisiones del dueño
- D1: «Solo docs» = cambios solo en `docs/`, `Proposals/` y `*.md` de cualquier carpeta, salvo `specs/` y `.github/`.
- D2: Red: batería completa en el PR en borrador `Mantra-Development` → `main` y en `main`. Sin nocturna.
- D3: Se pueden mover chequeos de web a motor si cada spec sigue cubierta y la web conserva al menos un recorrido por herramienta.
- D4: El e2e inestable se arregla en este encargo.
- D5: Un `.md` dentro de `engine/` o `web/` no es «solo docs»: corre la batería completa.
- D6: PER-005 (`test_la_maceta_por_defecto_arma_rapido`) se estabiliza en este encargo, sin cambiar el límite de producto.
- D7: `DESIGN.md`, y cualquier `.md` que lean los tests o el armado de la web, corre la batería completa (precisa D1, amplía D5).

## Propuesta por etapas
1. Paralelizar sin cambiar tests: jobs separados para motor y web, shards de e2e, xdist en el
   motor, y que el gate una todos los reportes y falle si falta alguno.
2. Partir los tests que recorren todas las herramientas y mover al motor lo que es del motor (D3),
   para que los shards queden parejos.
3. Filtro por rutas para PR de solo docs (D1, D2).
4. Arreglar el e2e inestable (D4).

El orden y el corte en PR los decide el Arquitecto.

## Criterios de aceptación
- **CA1.** Dado un PR que toca código, cuando corre el CI, entonces termina en **menos de 20 min**
  de reloj (desde que arranca el primer job hasta que termina el último), medido en una corrida real.
- **CA2.** Dado un PR de solo docs (D1), cuando corre el CI, entonces termina en **menos de 5 min**,
  corre `tools/equipo_check.py` (si existe en el árbol) y un control de specs, y no corre las baterías.
- **CA3.** Dado un PR que toca algo fuera de D1 (incluido `specs/` o `.github/`), entonces corre la batería completa.
- **CA4.** Dado el PR `Mantra-Development` → `main` o un push a `main`, entonces corre siempre la
  batería completa, aunque el cambio sea solo docs (D2).
- **CA5.** Dado el CI repartido, cuando termina, entonces el gate ve **la misma cantidad de tests**
  que antes (709 motor + 105 web, o más si se partieron; ninguno menos) y cada spec activa sigue cubierta.
- **CA6.** Dado que un shard falla, se cae, se cancela o no sube su reporte, entonces el gate y el
  CI quedan **en rojo**. Se muestra en una corrida real.
- **CA7.** Dado un test que falla o una spec sin tests en cualquier shard, entonces el gate queda en rojo (como hoy). Se muestra.
- **CA8.** Dado un push a `main`, entonces se publica Pages como hoy (con el tablero de calidad
  armado con todos los reportes); desde un PR nunca se publica.
- **CA9.** Dado un chequeo movido de web a motor (D3), entonces su spec sigue cubierta y la web
  conserva al menos un recorrido por herramienta.
- **CA10.** `test_coleccion_guardar_abrir_y_borrar` deja de fallar por timeout (D4): pasa en todas
  las corridas del encargo, y la causa queda explicada en el PR.

- **CA11.** Dado el runner compartido de GitHub, cuando corre PER-005 sin cambios en el motor, entonces no falla por ruido; y si el motor se vuelve de verdad más lento que el límite, sigue fallando (se muestra el rojo).

## Fuera de alcance
- Cambiar qué se publica en Pages o cómo.
- Cambiar el comportamiento de la web o del motor (solo tests y CI; si un test destapa un bug, va a un encargo aparte).
- Reglas de protección de ramas en GitHub (las configura el team-leader).

## A definir por arquitectura
- Cantidad de shards y cómo repartir (por archivo, por duración, por herramienta).
- Cómo juntar resultados con xdist y con shards sin perder tests (el plugin de `conftest.py` hoy es por proceso).
- Cómo detecta el gate que faltó un shard (cantidad esperada, lista de reportes, etc.).
- Cómo se arma `_site` una vez y se comparte entre shards; caché de dependencias y de Chromium.
- Filtro por rutas: `paths-ignore` vs. un job que decide; qué es «control de specs» sin baterías.
- Dependencias nuevas (`pytest-xdist`, acciones de terceros): solo con justificación escrita.
- Que `tools/equipo_check.py` todavía no está en `Mantra-Development` (llega con el PR #47).
