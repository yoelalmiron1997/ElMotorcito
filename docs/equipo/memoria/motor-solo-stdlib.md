---
nombre: motor-solo-stdlib
tipo: trampa
---

Los módulos del motor que **carga el navegador** (los que copian los workers de `web/`:
`*_core.py`, `*_web.py`, `eden_core.py`, `eden_font.py`, `cotizador.py`, etc.) usan solo la
biblioteca estándar de Python. **No todo `engine/` es así**: `eden_validate.py` (numpy, trimesh),
`eden_preview.py` (numpy, matplotlib) y los scripts de Rhino/Grasshopper (`eden_batch.py`,
`eden_render.py`) son herramientas de escritorio y de tests, y nunca llegan al navegador.

**Por qué:** el motor web corre igual en CPython (tests) y en Pyodide dentro de un Web Worker.
Cada paquete extra se descarga en el navegador del usuario y puede no existir en Pyodide.

**Cómo aplicarlo:** antes de agregar un import a un módulo de `engine/`, fijate si lo carga
algún worker de `web/` (buscá el nombre del archivo en `web/*worker*.js` y `web/motor-*.js`).
Si lo carga, solo stdlib, salvo decisión escrita del Arquitecto (parte 4 del diseño) y una
prueba e2e que lo cargue en el worker.
