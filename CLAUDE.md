# CLAUDE.md — El Motorcito

Convenciones para toda sesión de Claude que trabaje en este repo. Cómo se organiza el equipo
de agentes (roles, ciclo, ramas, reglas): [docs/equipo/README.md](docs/equipo/README.md).

## Qué es

Plataforma web de generadores 3D paramétricos para impresión 3D (FDM, PLA). Todo corre en
el navegador: motor en Python puro ejecutado con Pyodide en un Web Worker + visor three.js.
Sitio estático publicado en GitHub Pages desde `main`. Detalle de producto: [README.md](README.md),
[PRODUCT.md](PRODUCT.md); sistema visual: [DESIGN.md](DESIGN.md).

## Arquitectura

| Carpeta | Qué hay |
|---|---|
| `engine/` | Motores en Python: `<herramienta>_core.py` (geometría) y `<herramienta>_web.py` (entrada/salida para la web); las macetas usan los `eden_*.py` (`eden_core.py`, `eden_web.py`…). Lo que carga el navegador corre igual en CPython (tests) y en Pyodide, y es solo stdlib; `eden_validate.py`, `eden_preview.py` y los scripts de Rhino son de escritorio. |
| `web/` | HTML/CSS/JS sin framework, módulos ES. Una página por herramienta (`<herramienta>.html` + `.js` + `-worker.js`). |
| `specs/` | Requisitos con ID estable (`CHA-005`, `WEB-004`…). Ver [specs/README.md](specs/README.md). |
| `tests/motor/` | pytest sobre el motor. `tests/web/`: Playwright de punta a punta con el motor real. `tests/servidor/`: API. |
| `tools/` | `build_site.py` (arma `_site`), `spec_matrix.py` (matriz y gate), utilidades. |
| `supabase/` | `esquema.sql`: cuentas, planes, colecciones, makes, feedback y RLS. Los límites los controla la base, no la web. |
| `server/`, `deploy/` | API opcional (PDF) y despliegue Docker. |

## Reglas que no se rompen

1. **Spec-Driven Development.** Todo comportamiento nuevo arranca con una spec en `specs/*.yml`
   (estado `pendiente`), y cada test lleva `@pytest.mark.spec("ID")`. El gate
   (`tools/spec_matrix.py --strict`) falla si una spec activa no tiene tests, si un test no
   tiene marker o referencia un ID inexistente, o si algo falla. Los IDs nunca se reutilizan.
2. **Imprimible siempre.** Mallas cerradas, holguras reales, piezas unidas. Un cambio de
   geometría trae su test de motor.
3. **Los `data-testid` son contrato** con los tests e2e: no se renombran ni se quitan sin
   cambiar el test en el mismo PR.
4. **Sin dependencias nuevas** sin que lo decida el Arquitecto por escrito en el diseño.
5. **Sin secretos ni datos de personas** en código, docs, memorias o PR. Los ejemplos usan datos
   inventados. Las claves de Supabase son variables de Actions, nunca archivos.
6. **Nombres heredados**: `eden_*`, `EDEN3D_SITE`, `__EDEN_AUTH_MOCK` y la marca de agua
   "Eden3D" siguen vivos. No se renombran de pasada: un renombre es un encargo propio.
7. Cabecera de archivos fuente: `# -*- coding: utf-8 -*-` + línea de copyright, como los existentes.

## Cómo se valida

```bash
npm ci && pip install -r requirements-dev.txt && python -m playwright install chromium
python tools/build_site.py --out _site
python -m pytest tests/motor --resultados reports/motor.json --suite motor
EDEN3D_SITE=_site python -m pytest tests/web --resultados reports/web.json --suite web
python tools/spec_matrix.py --strict --resultados reports/motor.json reports/web.json
python tools/equipo_check.py
```

`EDEN3D_TODO=1` corre el motor sobre los 17 diseños (por defecto, una muestra de 4).
La batería que vale para aprobar es la que corre sobre el árbol que se va a integrar, con
instalación limpia.

## Ramas

- `main`: producción (GitHub Pages). **Nosotros nunca mergeamos a `main`.** Para promover, se abre
  un PR **en borrador** `Mantra-Development` → `main`; el **team-leader** lo revisa y hace el merge.
- `Mantra-Development`: desarrollo. Es la única rama donde mergeamos nosotros: entra todo lo
  aprobado (PASA del Analista sobre el SHA exacto + CI en verde sobre ese mismo commit). Integra la Coordinadora.
- Trabajo: una rama por PR, cortada de `Mantra-Development` (`feature/…`, `fix/…`, `docs/…`,
  `equipo/…`), cada obrero en su propio worktree. Los PR apuntan a `Mantra-Development`.

## Estilo

- Español rioplatense, directo, en código, commits, PR y docs. Commits con el qué en el título
  (como `Medallas: misma capa, texto atrás…`).
- "Verificado" quiere decir medido: si no lo corriste, decí "reportado por…" o "no verificado".
- Hacia el dueño: lenguaje de negocio y preguntas cerradas (máx. 4 opciones, la recomendada
  primero). Lo técnico queda "a definir por arquitectura".
