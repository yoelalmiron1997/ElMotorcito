# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Controla que la memoria del equipo no crezca sin control (docs/equipo/README.md).

- cada archivo de docs/equipo/estado/ tiene como mucho TOPE_ESTADO líneas;
- docs/equipo/memoria/INDICE.md tiene como mucho TOPE_INDICE líneas;
- cada memoria (docs/equipo/memoria/*.md) está enlazada desde el índice, y cada enlace del
  índice apunta a un archivo que existe.

Sale con código 1 y explica qué falla. Uso: python tools/equipo_check.py
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EQUIPO = RAIZ / "docs" / "equipo"
TOPE_ESTADO = 60
TOPE_INDICE = 40


def lineas(p):
    return len(p.read_text(encoding="utf-8").splitlines())


def revisar():
    errores = []
    for p in sorted((EQUIPO / "estado").glob("*.md")):
        n = lineas(p)
        if n > TOPE_ESTADO:
            errores.append(f"{p.relative_to(RAIZ)}: {n} líneas (tope {TOPE_ESTADO}); archivá lo cerrado")

    mem = EQUIPO / "memoria"
    indice = mem / "INDICE.md"
    if not indice.exists():
        return errores + [f"falta {indice.relative_to(RAIZ)}"]
    n = lineas(indice)
    if n > TOPE_INDICE:
        errores.append(f"{indice.relative_to(RAIZ)}: {n} líneas (tope {TOPE_INDICE}); agrupá o archivá")

    enlaces = set(re.findall(r"\]\(([^)#]+\.md)\)", indice.read_text(encoding="utf-8")))
    for e in sorted(enlaces):
        if not (mem / e).exists():
            errores.append(f"INDICE.md enlaza {e}, que no existe")
    for p in sorted(mem.glob("*.md")):
        if p.name != "INDICE.md" and p.name not in enlaces:
            errores.append(f"{p.relative_to(RAIZ)} no está en INDICE.md")
    return errores


def main():
    errores = revisar()
    for e in errores:
        print("ERROR:", e)
    if errores:
        return 1
    print("OK: memoria y estado del equipo dentro de los topes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
