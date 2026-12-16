# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""El gate de trazabilidad (tools/spec_matrix.py) sobre casos armados a mano."""
import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "tools"))
import spec_matrix  # noqa: E402

SPECS = """area: Prueba
prefijo: T
specs:
  - {id: T-001, titulo: uno, criterio: c, prioridad: alta, nivel: motor, estado: activa}
  - {id: T-002, titulo: dos, criterio: c, prioridad: baja, nivel: motor, estado: pendiente}
"""


def _run(tmp_path, tests):
    sd = tmp_path / "specs"
    sd.mkdir()
    (sd / "t.yml").write_text(SPECS, encoding="utf-8")
    res = tmp_path / "r.json"
    res.write_text(json.dumps({"suite": "x", "seconds": 1, "python": "3", "started": 0,
                               "tests": tests}), encoding="utf-8")
    return spec_matrix.build(str(sd), [str(res)])


def T(nodeid, specs, outcome="passed"):
    return {"nodeid": nodeid, "name": nodeid, "file": "f", "doc": "", "specs": specs,
            "outcome": outcome, "duration": 0.1, "message": ""}


@pytest.mark.spec("QA-001")
@pytest.mark.parametrize("tests,ok,tipo", [
    ([T("a", ["T-001"])], True, None),                                   # todo cubierto
    ([], False, "spec-sin-tests"),                                       # activa sin test
    ([T("a", ["T-001"]), T("b", ["T-999"])], False, "spec-inexistente"),
    ([T("a", ["T-001"]), T("b", [])], False, "test-sin-spec"),
    ([T("a", ["T-001"], "failed")], False, "spec-en-falla"),
    ([T("a", ["T-001"], "skipped")], False, "spec-sin-tests"),
])
def test_gate(tmp_path, tests, ok, tipo):
    d = _run(tmp_path, tests)
    assert d["run"]["gate"] is ok
    if tipo:
        assert tipo in [p["tipo"] for p in d["problemas"]]
    pend = [s for s in d["specs"] if s["id"] == "T-002"][0]
    assert pend["status"] == "pendiente"          # las pendientes no rompen el build


@pytest.mark.spec("QA-001")
def test_specs_del_repo_validas():
    """Las specs reales cargan: IDs únicos, prefijo correcto y criterio escrito."""
    areas, specs = spec_matrix.load_specs(os.path.join(REPO, "specs"))
    assert len(areas) >= 7 and len(specs) >= 25
    for s in specs.values():
        assert s["criterio"] and s.get("estado") in ("activa", "pendiente", "obsoleta"), s["id"]
        assert s.get("prioridad") in ("alta", "media", "baja"), s["id"]


# ---- QA-003: reportes repartidos en shards (formato de docs/disenos/ci-mas-rapido.md 3.2) ----

def _rep(suite, k, de, elegidos, coleccion=None, huella="h", errores=None, tests=None, seconds=2):
    """Un reporte de shard armado a mano; `tests` por defecto trae un resultado por elegido."""
    if tests is None:
        tests = [T(n, ["T-001"]) for n in elegidos]
    return {"suite": suite, "started": 100 + k, "seconds": seconds, "python": "3", "tests": tests,
            "reparto": {"shard": k, "de": de,
                        "coleccion": len(elegidos) if coleccion is None else coleccion,
                        "huella": huella, "elegidos": elegidos, "errores_coleccion": errores or []}}


def _gate(tmp_path, reportes, faltantes=()):
    sd = tmp_path / "specs"
    sd.mkdir()
    (sd / "t.yml").write_text(SPECS, encoding="utf-8")
    rutas = []
    for i, r in enumerate(reportes):
        p = tmp_path / ("r%d.json" % i)
        p.write_text(json.dumps(r), encoding="utf-8")
        rutas.append(str(p))
    rutas += [str(tmp_path / f) for f in faltantes]
    return spec_matrix.build(str(sd), rutas)


def _tipos(d):
    return [p["tipo"] for p in d["problemas"]]


def _dos_shards():
    return [_rep("web", 1, 2, ["a", "b"], coleccion=3), _rep("web", 2, 2, ["c"], coleccion=3)]


@pytest.mark.spec("QA-003")
def test_dos_shards_completos_dan_verde(tmp_path):
    d = _gate(tmp_path, _dos_shards())
    assert d["run"]["gate"] is True and d["problemas"] == []
    assert d["totales"]["tests"] == 3


@pytest.mark.spec("QA-003")
def test_suites_agrega_los_shards_en_una_entrada(tmp_path):
    d = _gate(tmp_path, _dos_shards() + [dict(_rep("motor", 1, 1, ["m"]), seconds=5)])
    webs = [s for s in d["suites"] if s["suite"] == "web"]
    assert len(webs) == 1 and webs[0]["seconds"] == 4 and webs[0]["started"] == 101
    assert sorted(s["suite"] for s in d["suites"]) == ["motor", "web"]
    assert {"suite", "seconds", "python", "started"} <= set(webs[0])


@pytest.mark.spec("QA-003")
def test_resumen_con_una_linea_por_shard(tmp_path):
    md = spec_matrix.markdown(_gate(tmp_path, _dos_shards()))
    assert "- web 1/2: 2 s · 2 tests" in md and "- web 2/2: 2 s · 1 tests" in md


@pytest.mark.spec("QA-003")
def test_reporte_viejo_sin_reparto_sigue_andando(tmp_path):
    d = _run(tmp_path, [T("a", ["T-001"])])
    assert d["run"]["gate"] is True and d["shards"] == []
    assert len(d["suites"]) == 1 and d["suites"][0]["suite"] == "x"


@pytest.mark.spec("QA-003")
@pytest.mark.parametrize("caso,tipo", [
    ("reporte-faltante", "reporte-faltante"),
    ("shard-faltante", "shard-faltante"),
    ("shard-repetido", "shard-repetido"),
    ("de-distinto", "reparto-inconsistente"),
    ("coleccion-distinta", "reparto-inconsistente"),
    ("huella-distinta", "reparto-inconsistente"),
    ("suma-no-cierra", "reparto-inconsistente"),
    ("elegido-en-dos", "reparto-inconsistente"),
    ("test-sin-resultado", "test-sin-resultado"),
    ("error-de-coleccion", "error-de-coleccion"),
])
def test_cada_problema_deja_el_gate_en_rojo(tmp_path, caso, tipo):
    a, b = _dos_shards()
    falt = ()
    reps = [a, b]
    if caso == "reporte-faltante":
        falt = ("web-3.json",)
    elif caso == "shard-faltante":
        reps = [a]
    elif caso == "shard-repetido":
        reps = [a, b, json.loads(json.dumps(b))]
    elif caso == "de-distinto":
        b["reparto"]["de"] = 3
    elif caso == "coleccion-distinta":
        b["reparto"]["coleccion"] = 4
    elif caso == "huella-distinta":
        b["reparto"]["huella"] = "otra"
    elif caso == "suma-no-cierra":
        a["reparto"]["coleccion"] = b["reparto"]["coleccion"] = 4
    elif caso == "elegido-en-dos":
        b["reparto"]["elegidos"] = ["b"]
        b["tests"] = [T("b", ["T-001"])]
    elif caso == "test-sin-resultado":
        b["tests"] = []
    else:
        a["reparto"]["errores_coleccion"] = ["tests/web/test_roto.py: ImportError"]
    d = _gate(tmp_path, reps, falt)
    assert d["run"]["gate"] is False
    assert tipo in _tipos(d)
