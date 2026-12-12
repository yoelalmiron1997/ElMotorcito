# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Arma tests/duraciones.json (lo usa el reparto en shards de conftest.py) desde
reportes reales de pytest (--resultados):

    python tools/duraciones.py reports/*.json --out tests/duraciones.json

Guarda, por suite, los tests que tardaron MINIMO segundos o más y un "resto" con el
promedio de los demás (lo que pesa un test que no figura). Si el archivo queda viejo,
el reparto se despareja pero sigue sin perder ni repetir tests. Solo stdlib."""
import argparse
import json
import os
import sys


def armar(reportes, minimo=2.0, nota=""):
    suites = {}
    for d in reportes:
        s = suites.setdefault(d["suite"], {})
        for t in d.get("tests", []):
            s[t["nodeid"]] = s.get(t["nodeid"], 0.0) + float(t.get("duration") or 0.0)
    out = {"nota": nota, "minimo": minimo, "suites": {}}
    for nombre in sorted(suites):
        durs = suites[nombre]
        largos = {k: round(v, 2) for k, v in sorted(durs.items()) if v >= minimo}
        cortos = [v for v in durs.values() if v < minimo]
        resto = round(sum(cortos) / len(cortos), 3) if cortos else 0.0
        out["suites"][nombre] = {"resto": resto, "tests": largos}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("reportes", nargs="+", help="reportes JSON de pytest (--resultados)")
    ap.add_argument("--out", default=os.path.join("tests", "duraciones.json"))
    ap.add_argument("--minimo", type=float, default=2.0,
                    help="segundos desde los que un test se guarda con nombre (por defecto 2)")
    ap.add_argument("--nota", default="", help="de dónde salen (por ejemplo, la corrida)")
    a = ap.parse_args(argv)
    reportes = []
    for p in a.reportes:
        with open(p, encoding="utf-8") as fh:
            reportes.append(json.load(fh))
    d = armar(reportes, a.minimo, a.nota)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")
    for nombre, s in d["suites"].items():
        print("%s: %d tests de %.0f s o más, resto %.3f s" % (nombre, len(s["tests"]),
                                                              a.minimo, s["resto"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
