# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Decide si el CI corre las baterías de tests (docs/disenos/ci-mas-rapido.md 3.5, spec QA-005).

Escribe `baterias=true|false` en $GITHUB_OUTPUT (y lo imprime). Solo stdlib.
Ante la duda, true. Reglas en orden:

1. Evento distinto de pull_request (push, workflow_dispatch, ...): true (D2).
2. pull_request con base main: true (D2).
3. Archivos = git diff --name-only --no-renames -z HEAD^1 HEAD (el commit de merge que arma
   GitHub; sin renombres, así cuenta origen y destino). Si falla o queda vacío: true.
4. Es «doc» lo que empieza con docs/ o Proposals/, o termina en .md; salvo si empieza con
   specs/ o .github/ (D1), o con engine/ o web/ (D5), o si es de MD_DEL_PRODUCTO (D7).
5. false solo si todos son «doc».

Uso: python tools/ci_cambios.py   (lee GITHUB_EVENT_NAME, GITHUB_BASE_REF, GITHUB_OUTPUT)
"""
import os
import subprocess
import sys

NO_DOC = ("specs/", ".github/", "engine/", "web/")
# D7: .md que leen los tests o el armado de la web (rutas exactas desde la raíz); un test de
# tests/motor/test_ci_cambios.py controla que no falte ninguno
MD_DEL_PRODUCTO = ("DESIGN.md",)
DOC = ("docs/", "Proposals/")


def es_doc(ruta):
    r = ruta.strip().replace("\\", "/")
    if r.startswith("./"):
        r = r[2:]
    if not r or r.startswith(NO_DOC) or r in MD_DEL_PRODUCTO:
        return False
    return r.startswith(DOC) or r.endswith(".md")


def decidir(evento, base, archivos):
    """True si hay que correr las baterías. `archivos` puede ser None (git falló)."""
    if evento != "pull_request":
        return True
    if (base or "").strip() in ("main", ""):       # sin base conocida, ante la duda
        return True
    if not archivos:
        return True
    return not all(es_doc(a) for a in archivos)


def archivos_cambiados():
    try:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", "-z", "HEAD^1", "HEAD"],
            stderr=subprocess.DEVNULL).decode("utf-8")
    except Exception:
        return None
    return [r for r in out.split("\0") if r.strip()]     # -z: rutas tal cual, sin comillas


def main():
    evento = os.environ.get("GITHUB_EVENT_NAME", "")
    base = os.environ.get("GITHUB_BASE_REF", "")
    archivos = archivos_cambiados() if evento == "pull_request" and base != "main" else None
    corre = decidir(evento, base, archivos)
    linea = "baterias=%s" % ("true" if corre else "false")
    print("%s (evento=%s base=%s archivos=%s)" % (linea, evento, base,
                                                  "-" if archivos is None else len(archivos)))
    for a in archivos or []:
        print("  %s %s" % ("doc" if es_doc(a) else "CODIGO", a))
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:
        with open(salida, "a", encoding="utf-8") as fh:
            fh.write(linea + "\n")


if __name__ == "__main__":
    sys.exit(main())
