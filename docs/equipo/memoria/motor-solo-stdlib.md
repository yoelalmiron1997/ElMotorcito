---
nombre: motor-solo-stdlib
tipo: trampa
---

El motor (`engine/*.py`) usa solo la biblioteca estándar de Python (math, struct, zipfile, json…):
no importa numpy ni nada de pip.

**Por qué:** el mismo módulo corre en CPython (tests) y en Pyodide dentro de un Web Worker
(navegador). Cada paquete extra se descarga en el navegador del usuario y puede no existir en Pyodide.

**Cómo aplicarlo:** un import nuevo en `engine/` que no sea stdlib necesita decisión escrita del
Arquitecto (parte 4 del diseño) y una prueba e2e que lo cargue en el worker.
