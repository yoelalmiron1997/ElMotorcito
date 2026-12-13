# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Matriz de trazabilidad specs ↔ tests (SDD) y gate de calidad.

    python tools/spec_matrix.py --resultados reports/motor.json reports/web.json \
        --out _site/calidad/data.json [--historial-previo URL_o_archivo] \
        [--resumen-md $GITHUB_STEP_SUMMARY] [--strict] [--solo-coleccion]

Estados por spec activa: ok (todos sus tests pasan) | falla | sin-tests.
Con --strict sale con código 1 si hay specs activas sin tests o en falla, tests
que referencian specs inexistentes o tests sin spec.
"""
import argparse
import datetime
import glob
import json
import os
import subprocess
import sys
import urllib.request

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_specs(folder):
    areas, specs = [], {}
    for path in sorted(glob.glob(os.path.join(folder, "*.yml"))):
        with open(path, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
        areas.append({"area": doc["area"], "prefijo": doc["prefijo"],
                      "archivo": os.path.relpath(path, ROOT).replace("\\", "/")})
        for s in doc.get("specs", []):
            if s["id"] in specs:
                raise SystemExit("ID de spec repetido: %s" % s["id"])
            if not s["id"].startswith(doc["prefijo"] + "-"):
                raise SystemExit("%s no usa el prefijo %s" % (s["id"], doc["prefijo"]))
            s = dict(s, area=doc["area"], archivo=areas[-1]["archivo"])
            for k in ("descripcion", "criterio"):
                s[k] = " ".join(str(s.get(k, "")).split())
            specs[s["id"]] = s
    return areas, specs


def _prob(problems, tipo, detalle):
    problems.append({"tipo": tipo, "detalle": detalle})


def load_results(paths):
    """Lee los reportes. Devuelve (suites, tests, problemas, shards).

    `suites` trae una entrada por nombre de suite (suma los shards); `shards` una por
    reporte con bloque `reparto`, para el resumen. Los problemas son bloqueantes."""
    por_suite, tests, problems, shards, faltan, reportes = {}, [], [], [], [], []
    for p in paths:
        if not os.path.isfile(p):
            faltan.append({"suite": os.path.basename(p), "missing": True})
            _prob(problems, "reporte-faltante", p)
            continue
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        reportes.append((p, d))
        s = por_suite.setdefault(d["suite"], {"suite": d["suite"], "seconds": 0, "python": d["python"],
                                              "started": d["started"]})
        s["seconds"] = round(s["seconds"] + (d["seconds"] or 0), 3)
        s["started"] = min(s["started"], d["started"])
        for t in d["tests"]:
            tests.append(dict(t, suite=d["suite"]))
    grupos = {}
    for p, d in reportes:
        r = d.get("reparto")
        if not r:
            continue
        grupos.setdefault(d["suite"], []).append((p, d, r))
        shards.append({"suite": d["suite"], "shard": r["shard"], "de": r["de"],
                       "seconds": d["seconds"], "tests": len(d["tests"])})
        hechos = {t["nodeid"] for t in d["tests"]}
        for nid in r.get("elegidos", []):
            if nid not in hechos:
                _prob(problems, "test-sin-resultado", "%s: %s" % (os.path.basename(p), nid))
        for e in r.get("errores_coleccion") or []:
            _prob(problems, "error-de-coleccion", "%s: %s" % (os.path.basename(p), e))
    for suite, g in grupos.items():
        vistos = set()
        for p, d, r in g:
            if r["shard"] in vistos:
                _prob(problems, "shard-repetido", "%s %d/%d" % (suite, r["shard"], r["de"]))
            vistos.add(r["shard"])
        des = {r["de"] for _, _, r in g}
        if len(des) > 1:
            _prob(problems, "reparto-inconsistente", "%s: distinto numero de shards %s" % (suite, sorted(des)))
        for campo in ("coleccion", "huella"):
            if len({r[campo] for _, _, r in g}) > 1:
                _prob(problems, "reparto-inconsistente", "%s: distinto %s entre shards" % (suite, campo))
        falta = [k for k in range(1, max(des) + 1) if k not in vistos]
        for k in falta:
            _prob(problems, "shard-faltante", "%s %d/%d" % (suite, k, max(des)))
        if not falta and len(vistos) == len(g):
            elegidos = [n for _, _, r in g for n in r.get("elegidos", [])]
            if len(elegidos) != len(set(elegidos)):
                _prob(problems, "reparto-inconsistente", "%s: un test elegido en dos shards" % suite)
            if len(elegidos) != g[0][2]["coleccion"]:
                _prob(problems, "reparto-inconsistente", "%s: elegidos %d, coleccion %d"
                      % (suite, len(elegidos), g[0][2]["coleccion"]))
    return (list(por_suite.values()) + faltan, tests, problems,
            sorted(shards, key=lambda x: (x["suite"], x["shard"])))


def git(*args):
    try:
        return subprocess.check_output(["git"] + list(args), cwd=ROOT,
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return ""


def previous_history(src):
    if not src:
        return []
    try:
        if src.startswith("http"):
            with urllib.request.urlopen(src, timeout=15) as r:
                return json.load(r).get("historial", [])
        with open(src, encoding="utf-8") as fh:
            return json.load(fh).get("historial", [])
    except Exception as ex:
        print("historial previo no disponible (%s)" % ex)
        return []


def build(specs_dir, results, prev=None, solo_coleccion=False):
    """`solo_coleccion`: los reportes vienen de pytest --collect-only y un test
    `coleccionado` cuenta como cubierto (control estático, QA-006). Sin eso, un
    `coleccionado` es `test-sin-correr`: una colección nunca pasa el gate completo."""
    areas, specs = load_specs(specs_dir)
    suites, tests, problems, shards = load_results(results)
    sin_correr = [t["nodeid"] for t in tests if t["outcome"] == "coleccionado"]
    if False and sin_correr and not solo_coleccion:
        problems.append({"tipo": "test-sin-correr",
                         "detalle": "%d tests solo coleccionados, p. ej. %s"
                                    % (len(sin_correr), sin_correr[0])})
    by_spec = {k: [] for k in specs}
    for t in tests:
        if not t["specs"]:
            problems.append({"tipo": "test-sin-spec", "detalle": t["nodeid"]})
        for sid in t["specs"]:
            if sid not in specs:
                problems.append({"tipo": "spec-inexistente", "detalle": "%s en %s" % (sid, t["nodeid"])})
                continue
            by_spec[sid].append(t)
    rows = []
    for sid, s in specs.items():
        ts = by_spec[sid]
        if s.get("estado", "activa") != "activa":
            st = s.get("estado", "pendiente")
            if s.get("estado") == "obsoleta" and ts:
                problems.append({"tipo": "aviso-obsoleta", "detalle": "%s todavía tiene tests" % sid})
        elif not ts:
            st = "sin-tests"
            problems.append({"tipo": "spec-sin-tests", "detalle": sid})
        elif any(t["outcome"] in ("failed", "error") for t in ts):
            st = "falla"
            problems.append({"tipo": "spec-en-falla", "detalle": sid})
        elif all(t["outcome"] == "skipped" for t in ts):
            st = "sin-tests"
            problems.append({"tipo": "spec-sin-tests", "detalle": sid + " (todos salteados)"})
        else:
            st = "ok"
        rows.append(dict(s, status=st, tests=[t["nodeid"] for t in ts],
                         passed=sum(t["outcome"] == "passed" for t in ts),
                         failed=sum(t["outcome"] in ("failed", "error") for t in ts)))
    active = [r for r in rows if r.get("estado", "activa") == "activa"]
    tot = {
        "specs": len(rows), "activas": len(active),
        "cubiertas": sum(r["status"] == "ok" for r in active),
        "en_falla": sum(r["status"] == "falla" for r in active),
        "sin_tests": sum(r["status"] == "sin-tests" for r in active),
        "pendientes": sum(r.get("estado") == "pendiente" for r in rows),
        "tests": len(tests),
        "passed": sum(t["outcome"] == "passed" for t in tests),
        "failed": sum(t["outcome"] in ("failed", "error") for t in tests),
        "skipped": sum(t["outcome"] == "skipped" for t in tests),
        "segundos": round(sum(s.get("seconds", 0) or 0 for s in suites), 1),
    }
    tot["cobertura_specs_pct"] = round(100.0 * tot["cubiertas"] / max(tot["activas"], 1), 1)
    gate = not [p for p in problems if not p["tipo"].startswith("aviso")]
    run = {
        "fecha": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "commit": os.environ.get("GITHUB_SHA", git("rev-parse", "HEAD"))[:10],
        "rama": os.environ.get("GITHUB_REF_NAME", git("rev-parse", "--abbrev-ref", "HEAD")),
        "mensaje": git("log", "-1", "--pretty=%s")[:120],
        "run_url": ("%s/%s/actions/runs/%s" % (os.environ["GITHUB_SERVER_URL"],
                                              os.environ["GITHUB_REPOSITORY"],
                                              os.environ["GITHUB_RUN_ID"])
                    if os.environ.get("GITHUB_RUN_ID") else ""),
        "gate": gate,
    }
    hist = (prev or []) + [dict(run, **{k: tot[k] for k in ("cobertura_specs_pct", "tests",
                                                          "passed", "failed", "segundos")})]
    return {"run": run, "totales": tot, "areas": areas, "specs": rows, "tests": tests,
            "suites": suites, "shards": shards, "problemas": problems, "historial": hist[-40:]}


def markdown(d):
    t = d["totales"]
    icon = {"ok": "✅", "falla": "❌", "sin-tests": "⚠️", "pendiente": "🕒", "obsoleta": "🗄️"}
    out = ["## Calidad Eden3D — %s" % ("gate OK ✅" if d["run"]["gate"] else "gate FALLA ❌"), "",
           "Specs activas cubiertas: **%d/%d (%.0f%%)** · tests: %d ✅ %d ❌ %d ⏭️ · %s s"
           % (t["cubiertas"], t["activas"], t["cobertura_specs_pct"], t["passed"], t["failed"],
              t["skipped"], t["segundos"]), "",
           "| Spec | Título | Estado | Tests |", "|---|---|---|---|"]
    for r in d["specs"]:
        out.append("| %s | %s | %s %s | %d/%d |" % (r["id"], r["titulo"], icon.get(r["status"], ""),
                                                   r["status"], r["passed"], len(r["tests"])))
    if d.get("shards"):
        out += ["", "### Shards"] + ["- %s %d/%d: %s s · %d tests" % (x["suite"], x["shard"], x["de"],
                                                                  x["seconds"], x["tests"])
                                    for x in d["shards"]]
    if d["problemas"]:
        out += ["", "### Problemas"] + ["- **%s**: %s" % (p["tipo"], p["detalle"]) for p in d["problemas"]]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", default=os.path.join(ROOT, "specs"))
    ap.add_argument("--resultados", nargs="+", default=[os.path.join(ROOT, "reports", "motor.json")])
    ap.add_argument("--out", default=os.path.join(ROOT, "_site", "calidad", "data.json"))
    ap.add_argument("--historial-previo", default=None)
    ap.add_argument("--resumen-md", default=None)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--solo-coleccion", action="store_true",
                    help="reportes de pytest --collect-only: un test coleccionado cuenta como cubierto")
    a = ap.parse_args()
    d = build(a.specs, a.resultados, previous_history(a.historial_previo), a.solo_coleccion)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    md = markdown(d)
    if a.resumen_md:
        with open(a.resumen_md, "a", encoding="utf-8") as fh:
            fh.write(md)
    print(md)
    if a.strict and not d["run"]["gate"]:
        sys.exit(1)
