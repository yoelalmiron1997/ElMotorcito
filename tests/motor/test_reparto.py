# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Reparto de la batería en shards (--shard K/N del plugin de conftest.py raíz):
primero con ítems de mentira, después con la colección real de tests/web."""
import importlib.util
import json
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_spec = importlib.util.spec_from_file_location("conftest_raiz_reparto",
                                               os.path.join(REPO, "conftest.py"))
plugin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(plugin)


def _fixture_del_repo():
    pass


def FX(scope, baseid="tests/web", func=_fixture_del_repo):
    return SimpleNamespace(scope=scope, baseid=baseid, func=func)


def IT(nodeid, **fixtures):
    """Ítem de mentira: nodeid y los fixtures que usa ({nombre: FX(...)})."""
    return SimpleNamespace(nodeid=nodeid, _fixtureinfo=SimpleNamespace(
        name2fixturedefs={k: [v] for k, v in fixtures.items()}))


def _ids(partes):
    return [[it.nodeid for it in p] for p in partes]


def _coleccion():
    """Unos 40 tests en 6 archivos, con pesos desparejos y dos archivos con fixture de módulo."""
    items = []
    for a in range(6):
        for t in range(7):
            fx = {"mate_app": FX("module")} if a in (1, 4) and t % 2 == 0 else {}
            items.append(IT("tests/x/test_%d.py::test_%d[chromium]" % (a, t), **fx))
    pesos = {it.nodeid: float((i * 7) % 11) for i, it in enumerate(items) if i % 3}
    return items, pesos


@pytest.mark.spec("QA-004")
@pytest.mark.parametrize("n", [1, 2, 3, 6, 7])
def test_particion_exacta_disjunta_y_en_orden(n):
    """La unión de los N shards es la colección entera, sin repetidos, y cada shard
    conserva el orden original de pytest."""
    items, pesos = _coleccion()
    partes = _ids(plugin.repartir(items, n, pesos, 0.5, REPO))
    assert len(partes) == n
    todos = [nid for p in partes for nid in p]
    assert sorted(todos) == sorted(it.nodeid for it in items)      # no falta ninguno
    assert len(todos) == len(set(todos))                            # ninguno repetido
    orden = {it.nodeid: i for i, it in enumerate(items)}
    for p in partes:
        assert [orden[x] for x in p] == sorted(orden[x] for x in p)
    if n > 1:
        assert all(partes)                                          # todos reciben algo


@pytest.mark.spec("QA-004")
def test_determinista():
    """Dos colecciones iguales (objetos distintos) dan el mismo reparto."""
    a, pesos = _coleccion()
    b, _ = _coleccion()
    assert _ids(plugin.repartir(a, 6, pesos, 0.5, REPO)) == \
        _ids(plugin.repartir(b, 6, dict(reversed(list(pesos.items()))), 0.5, REPO))


@pytest.mark.spec("QA-004")
def test_agrupa_los_que_comparten_fixture_de_modulo():
    """Los tests de un archivo con un fixture propio de scope module van al mismo shard;
    uno de sesión, o uno de módulo que viene de un plugin instalado, no agrupa."""
    mod = {"mate_app": FX("module")}
    items = [IT("tests/web/test_mate.py::test_%d" % i, **mod) for i in range(4)]
    items += [IT("tests/web/test_mate.py::test_suelto")]
    items += [IT("tests/web/test_web.py::test_%d" % i, app=FX("session")) for i in range(4)]
    items += [IT("tests/web/test_otro.py::test_%d" % i,
                 browser=FX("module", baseid="", func=json.dumps)) for i in range(4)]
    items += [IT("tests/web/test_clase.py::C::test_%d" % i, cls=FX("class", baseid=""))
              for i in range(2)]
    pesos = {it.nodeid: 10.0 for it in items}
    partes = _ids(plugin.repartir(items, 4, pesos, 1.0, REPO))
    donde = {nid: k for k, p in enumerate(partes) for nid in p}
    assert len({donde["tests/web/test_mate.py::test_%d" % i] for i in range(4)}) == 1
    assert len({donde["tests/web/test_clase.py::C::test_%d" % i] for i in range(2)}) == 1
    assert len({donde["tests/web/test_web.py::test_%d" % i] for i in range(4)}) > 1
    assert len({donde["tests/web/test_otro.py::test_%d" % i] for i in range(4)}) > 1
    assert plugin.clave_unidad(items[0], REPO) == "tests/web/test_mate.py"
    assert plugin.clave_unidad(items[4], REPO) == items[4].nodeid


@pytest.mark.spec("QA-004")
def test_desconocido_pesa_el_resto_de_su_suite(tmp_path):
    """Un test que no figura en las duraciones pesa el «resto» de su suite."""
    f = tmp_path / "d.json"
    f.write_text(json.dumps({"suites": {
        "web": {"resto": 10.0, "tests": {"w::a": 5.0}},
        "motor": {"resto": 2.0, "tests": {"m::x": 3.0}}}}), encoding="utf-8")
    pesos, resto = plugin.leer_duraciones(str(f), "web")
    assert resto == 10.0 and pesos["w::a"] == 5.0 and pesos["m::x"] == 3.0
    assert plugin.leer_duraciones(str(f), "otra")[1] == 6.0        # promedio de los restos
    assert plugin.leer_duraciones(str(tmp_path / "no.json"), "web") == ({}, 1.0)
    # LPT: b (10) -> 0, c (10) -> 1, a (5) -> 0. Si b y c pesaran menos que a, a iría solo.
    items = [IT("w::a"), IT("w::b"), IT("w::c")]
    assert _ids(plugin.repartir(items, 2, pesos, resto, REPO)) == [["w::a", "w::b"], ["w::c"]]
    assert _ids(plugin.repartir(items, 2, pesos, 1.0, REPO)) == [["w::a"], ["w::b", "w::c"]]


@pytest.mark.spec("QA-004")
def test_mas_shards_que_unidades():
    """Con N mayor que las unidades sobran shards vacíos y la partición sigue exacta."""
    items = [IT("a.py::t1", m=FX("module")), IT("a.py::t2", m=FX("module")), IT("b.py::t")]
    partes = _ids(plugin.repartir(items, 5, {}, 1.0, REPO))
    assert sorted(x for p in partes for x in p) == ["a.py::t1", "a.py::t2", "b.py::t"]
    assert sum(1 for p in partes if not p) == 3
    assert ["a.py::t1", "a.py::t2"] in partes


@pytest.mark.spec("QA-004")
@pytest.mark.parametrize("texto,ok", [("1/1", (1, 1)), ("3/6", (3, 6)), (" 6/6 ", (6, 6)),
                                      ("0/6", None), ("7/6", None), ("2", None), ("a/b", None)])
def test_leer_shard(texto, ok):
    if ok:
        assert plugin.leer_shard(texto) == ok
    else:
        with pytest.raises(pytest.UsageError):
            plugin.leer_shard(texto)


def _coleccionar(tmp_path, destino, shard):
    out = tmp_path / ("r-%s.json" % shard.replace("/", "-"))
    p = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q",
                        "-p", "no:cacheprovider", destino, "--shard", shard,
                        "--suite", "web", "--resultados", str(out)],
                       cwd=REPO, capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8"))["reparto"]


@pytest.mark.spec("QA-004")
def test_coleccion_real_de_la_web_en_6_shards(tmp_path):
    """pytest --collect-only tests/web --shard k/6 (k = 1..6, en procesos aparte) da
    la colección entera sin repetir, con la misma huella en cada shard, y los tests
    del Mate que comparten la página (mate_app) en un mismo shard."""
    todo = _coleccionar(tmp_path, "tests/web", "1/1")
    assert todo["shard"] == 1 and todo["de"] == 1 and todo["errores_coleccion"] == []
    assert todo["coleccion"] == len(todo["elegidos"]) > 0
    partes = [_coleccionar(tmp_path, "tests/web", "%d/6" % k) for k in range(1, 7)]
    for k, r in enumerate(partes, 1):
        assert (r["shard"], r["de"]) == (k, 6)
        assert (r["coleccion"], r["huella"]) == (todo["coleccion"], todo["huella"])
        assert r["errores_coleccion"] == []
    elegidos = [nid for r in partes for nid in r["elegidos"]]
    assert len(elegidos) == len(set(elegidos))                      # ninguno repetido
    assert sorted(elegidos) == sorted(todo["elegidos"])             # no falta ninguno
    assert plugin.huella(elegidos) == todo["huella"]
    # los que piden mate_app (scope module); los otros del archivo abren su propia página
    con_mate_app = ("test_carga_y_muestra_el_mate", "test_cambiar_modelo_e_inserto",
                    "test_descarga_stl", "test_sube_stl_propio",
                    "test_nombres_de_insertos_en_la_web")
    mate = {nid: k for k, r in enumerate(partes) for nid in r["elegidos"]
            if nid.startswith("tests/web/test_mate.py::")
            and nid.split("::")[1].split("[")[0] in con_mate_app}
    assert len(mate) == len(con_mate_app) and len(set(mate.values())) == 1, mate


@pytest.mark.spec("QA-004")
def test_shard_vacio_termina_bien(tmp_path):
    """Un shard al que no le toca nada sale con 0 (no con el 5 de pytest) y lo reporta."""
    r = _coleccionar(tmp_path, "tests/motor/test_gate.py", "60/60")
    assert r["elegidos"] == [] and r["coleccion"] > 0


@pytest.mark.spec("QA-004")
def test_reporta_errores_de_coleccion(tmp_path):
    """Un archivo que no se puede importar queda en errores_coleccion del reporte."""
    d = tmp_path / "suite"
    d.mkdir()
    (d / "test_bien.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
    (d / "test_roto.py").write_text("import modulo_que_no_existe\n", encoding="utf-8")
    out = tmp_path / "r.json"
    env = dict(os.environ, PYTHONPATH=REPO + os.pathsep + os.environ.get("PYTHONPATH", ""))
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        "-p", "conftest", "--rootdir", str(d), str(d),
                        "--resultados", str(out)],
                       cwd=str(tmp_path), env=env, capture_output=True, text=True, timeout=300)
    assert p.returncode != 0
    r = json.loads(out.read_text(encoding="utf-8"))["reparto"]
    assert len(r["errores_coleccion"]) == 1
    assert "test_roto.py" in r["errores_coleccion"][0]
    assert "modulo_que_no_existe" in r["errores_coleccion"][0]
