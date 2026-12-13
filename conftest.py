# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Plugin de trazabilidad (SDD): cada test declara qué spec verifica con
@pytest.mark.spec("AUT-001", ...) y al final se escribe un JSON con el resultado
de cada test y sus specs, que tools/spec_matrix.py convierte en la matriz.

Reparto en shards (spec QA-004, docs/disenos/ci-mas-rapido.md 3.2): con
--shard K/N este proceso corre solo su parte de la colección. Las unidades (un test,
o todos los tests de un archivo que usan un fixture propio de scope module, class o
package) se reparten por duración (tests/duraciones.json, LPT) de forma determinista:
cada shard calcula el mismo reparto sin hablar con los otros. El reporte suma el
bloque "reparto" (shard, de, coleccion, huella, elegidos, errores_coleccion);
coleccion y huella (sha256 de los nodeid ordenados, unidos con "\\n") son de antes
de partir. Sin --shard es 1/1 y corre todo, como siempre."""
import hashlib
import inspect
import json
import os
import platform
import re
import time

import pytest

_RESULTS = {}
_ERRORES_COLECCION = []
_SCOPES_AGRUPAN = ("module", "class", "package")


def pytest_addoption(parser):
    g = parser.getgroup("eden3d")
    g.addoption("--resultados", default=None,
                help="archivo JSON con el resultado de cada test y sus specs")
    g.addoption("--suite", default="motor", help="nombre de la suite (motor, web)")
    g.addoption("--shard", default="1/1", metavar="K/N",
                help="correr solo la parte K de N de la colección (por defecto 1/1: todo)")
    g.addoption("--duraciones", default=None, metavar="RUTA",
                help="duraciones por test para repartir (por defecto tests/duraciones.json)")


def leer_shard(texto):
    """'K/N' -> (K, N), con 1 <= K <= N."""
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", str(texto or ""))
    if not m or not 1 <= int(m.group(1)) <= int(m.group(2)):
        raise pytest.UsageError("--shard tiene que ser K/N con 1 <= K <= N (vino %r)" % texto)
    return int(m.group(1)), int(m.group(2))


def pytest_configure(config):
    config.addinivalue_line("markers", "spec(*ids): specs (IDs de specs/*.yml) que verifica el test")
    config._eden_t0 = time.time()
    config._eden_shard = leer_shard(config.getoption("--shard"))
    config._eden_reparto = None
    _ERRORES_COLECCION.clear()


def _specs(item):
    ids = []
    for m in item.iter_markers("spec"):
        ids.extend(str(a) for a in m.args)
    return sorted(set(ids))


# ---------------------------------------------------------------- reparto en shards

def leer_duraciones(path, suite):
    """(pesos por nodeid, resto de la suite). Sin archivo: todos pesan 1."""
    if not path or not os.path.isfile(path):
        return {}, 1.0
    with open(path, encoding="utf-8") as fh:
        suites = json.load(fh).get("suites", {})
    pesos = {}
    for s in sorted(suites):
        pesos.update(suites[s].get("tests", {}))
    if suite in suites:
        return pesos, float(suites[suite]["resto"])
    restos = [float(v["resto"]) for v in suites.values() if "resto" in v]
    return pesos, (sum(restos) / len(restos) if restos else 1.0)


def _fixture_propio(fd, raiz):
    """Definido en el repo (conftest o módulo de test), no en un plugin instalado."""
    if getattr(fd, "baseid", ""):
        return True
    try:
        f = inspect.getsourcefile(fd.func)
    except TypeError:
        return False
    if not f:
        return False
    f, raiz = os.path.realpath(f), os.path.realpath(str(raiz))
    try:
        dentro = os.path.commonpath([f, raiz]) == raiz
    except ValueError:                         # otra unidad de disco
        return False
    return dentro and "site-packages" not in f.replace("\\", "/").split("/")


def clave_unidad(item, raiz):
    """El archivo si el test usa un fixture propio de scope module/class/package
    (así el arranque del fixture se paga en un solo shard); si no, el nodeid."""
    info = getattr(item, "_fixtureinfo", None)
    defs = getattr(info, "name2fixturedefs", None) or {}
    for nombre in sorted(defs):
        for fd in defs[nombre]:
            if getattr(fd, "scope", "function") in _SCOPES_AGRUPAN and _fixture_propio(fd, raiz):
                return item.nodeid.split("::")[0]
    return item.nodeid


def repartir(items, n, pesos, resto, raiz):
    """Lista de N listas de ítems: partición exacta y disjunta, determinista (LPT:
    unidades por peso desc y clave asc, cada una al shard con menos carga; empate, el
    de menor índice). Dentro de cada shard se conserva el orden original de pytest."""
    unidades = {}
    for i, it in enumerate(items):
        u = unidades.setdefault(clave_unidad(it, raiz), [0.0, []])
        u[0] += float(pesos.get(it.nodeid, resto))
        u[1].append(i)
    carga = [0.0] * n
    destino = [0] * len(items)
    for _, (peso, indices) in sorted(unidades.items(), key=lambda kv: (-kv[1][0], kv[0])):
        k = min(range(n), key=lambda j: (carga[j], j))
        carga[k] += peso
        for i in indices:
            destino[i] = k
    return [[it for i, it in enumerate(items) if destino[i] == k] for k in range(n)]


def huella(nodeids):
    return hashlib.sha256("\n".join(sorted(nodeids)).encode("utf-8")).hexdigest()


def pytest_collectreport(report):
    if report.failed:
        lineas = [ln.strip() for ln in str(report.longreprtext).splitlines() if ln.strip()]
        msg = re.sub(r"^E\s+", "", lineas[-1]) if lineas else "error"
        _ERRORES_COLECCION.append("%s: %s" % (report.nodeid or ".", msg[:300]))


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(session, config, items):
    k, n = config._eden_shard
    todos = [it.nodeid for it in items]
    if n > 1:
        ruta = config.getoption("--duraciones")
        if ruta and not os.path.isfile(ruta):
            raise pytest.UsageError("--duraciones: no existe %s" % ruta)
        ruta = ruta or os.path.join(str(config.rootpath), "tests", "duraciones.json")
        pesos, resto = leer_duraciones(ruta, config.getoption("--suite"))
        partes = repartir(items, n, pesos, resto, config.rootpath)
        mios = partes[k - 1]
        elegidos = {id(it) for it in mios}
        fuera = [it for it in items if id(it) not in elegidos]
        if fuera:
            config.hook.pytest_deselected(items=fuera)
        items[:] = mios
    config._eden_reparto = {"coleccion": len(todos), "huella": huella(todos),
                            "elegidos": [it.nodeid for it in items]}


# ---------------------------------------------------------------- resultados

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    out = yield
    rep = out.get_result()
    r = _RESULTS.setdefault(item.nodeid, {
        "nodeid": item.nodeid, "name": item.name, "file": item.location[0],
        "doc": (item.function.__doc__ or "").strip().split("\n")[0]
        if getattr(item, "function", None) else "",
        "specs": _specs(item), "outcome": "passed", "duration": 0.0, "message": ""})
    r["duration"] = round(r["duration"] + rep.duration, 3)
    if rep.failed:
        r["outcome"] = "failed" if rep.when == "call" else "error"
        r["message"] = str(rep.longreprtext)[-1500:]
    elif rep.skipped and r["outcome"] == "passed":
        r["outcome"] = "skipped"
        r["message"] = str(rep.longrepr[-1]) if isinstance(rep.longrepr, tuple) else ""


def _registrar_coleccion(session):
    """Con --collect-only no corre ningún test: cada coleccionado queda con outcome
    "coleccionado" (spec QA-006). Solo lo acepta spec_matrix.py --solo-coleccion."""
    for item in session.items:
        _RESULTS.setdefault(item.nodeid, {
            "nodeid": item.nodeid, "name": item.name, "file": item.location[0],
            "doc": (item.function.__doc__ or "").strip().split("\n")[0]
            if getattr(item, "function", None) else "",
            "specs": _specs(item), "outcome": "coleccionado", "duration": 0.0, "message": ""})


def pytest_sessionfinish(session, exitstatus):
    config = session.config
    if False and config.option.collectonly:
        _registrar_coleccion(session)
    k, n = config._eden_shard
    rep = config._eden_reparto or {"coleccion": 0, "huella": huella([]), "elegidos": []}
    # a un shard le tocó cero tests (N mayor que las unidades): no es error
    if exitstatus == pytest.ExitCode.NO_TESTS_COLLECTED and not rep["elegidos"] \
            and rep["coleccion"] > 0:
        session.exitstatus = pytest.ExitCode.OK
    path = config.getoption("--resultados")
    if not path:
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = {
        "suite": config.getoption("--suite"),
        "started": config._eden_t0,
        "seconds": round(time.time() - config._eden_t0, 1),
        "python": platform.python_version(),
        "tests": sorted(_RESULTS.values(), key=lambda r: r["nodeid"]),
        "reparto": {"shard": k, "de": n,
                    "coleccion": rep["coleccion"], "huella": rep["huella"],
                    "elegidos": rep["elegidos"],
                    "errores_coleccion": list(_ERRORES_COLECCION)},
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
