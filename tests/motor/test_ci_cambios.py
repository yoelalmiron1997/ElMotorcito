# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Filtro «solo docs» del CI (tools/ci_cambios.py, spec QA-005) y control de specs por
colección (QA-006). Casos de docs/disenos/ci-mas-rapido.md 3.5 y parte 5."""
import json
import os
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "tools"))
import ci_cambios  # noqa: E402
import spec_matrix  # noqa: E402

PR = "pull_request"
DEV = "Mantra-Development"


@pytest.mark.spec("QA-005")
@pytest.mark.parametrize("evento,base,archivos,corre", [
    # solo docs, PR a Mantra-Development: se saltean
    (PR, DEV, ["docs/equipo/estado/x.md"], False),
    (PR, DEV, ["docs/a.md", "Proposals/b.txt", "README.md"], False),
    (PR, DEV, ["README.md"], False),
    (PR, DEV, ["docs/disenos/x.png"], False),                 # docs/ sea lo que sea
    (PR, DEV, ["algo/otro/LEEME.md"], False),
    # D1: specs/ y .github/ corren todo aunque sean .md
    (PR, DEV, ["specs/README.md"], True),
    (PR, DEV, ["specs/calidad.yml"], True),
    (PR, DEV, [".github/x.md"], True),
    (PR, DEV, [".github/workflows/calidad.yml"], True),
    # D5: un .md de engine/ o web/ es parte del producto
    (PR, DEV, ["engine/fuentes/LICENCIAS.md"], True),
    (PR, DEV, ["web/ayuda.md"], True),
    # un solo archivo de código entre docs corre todo
    (PR, DEV, ["docs/a.md", "tools/spec_matrix.py"], True),
    (PR, DEV, ["docs/a.md", "tests/motor/test_x.py"], True),
    # ante la duda: lista vacía o git que falló
    (PR, DEV, [], True),
    (PR, DEV, None, True),
    # D2: base main, push y workflow_dispatch corren todo, aunque sea solo docs
    (PR, "main", ["docs/a.md"], True),
    ("push", "", ["docs/a.md"], True),
    ("push", "main", ["README.md"], True),
    ("workflow_dispatch", "", ["docs/a.md"], True),
    ("", "", ["docs/a.md"], True),
])
def test_decidir_baterias(evento, base, archivos, corre):
    assert ci_cambios.decidir(evento, base, archivos) is corre


@pytest.mark.spec("QA-005")
def test_es_doc_con_rutas_raras():
    assert ci_cambios.es_doc("docs/a.md")
    assert ci_cambios.es_doc("docs\\a.md")
    assert not ci_cambios.es_doc("")
    assert not ci_cambios.es_doc("documentos/a.py")
    assert not ci_cambios.es_doc("web/ayuda.md")
    assert not ci_cambios.es_doc("specs/README.md")


def _git(cwd, *args):
    subprocess.check_call(["git", "-c", "user.name=t", "-c", "user.email=t@t"] + list(args),
                          cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _escribir(raiz, archivos):
    for ruta, texto in archivos.items():
        p = raiz / ruta
        if texto is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(texto, encoding="utf-8")


def _repo(raiz, base, cambios=None):
    """Repo con un commit base y, si hay `cambios` ({ruta: texto, None = borrar}), otro encima."""
    raiz.mkdir()
    _git(raiz, "init", "-q")
    _escribir(raiz, base)
    _git(raiz, "add", "-A")
    _git(raiz, "commit", "-q", "-m", "base")
    if cambios:
        _escribir(raiz, cambios)
        _git(raiz, "add", "-A")
        _git(raiz, "commit", "-q", "-m", "pr")
    return raiz


def _correr(raiz, evento, base):
    salida = raiz / "gh_output.txt"
    if salida.exists():
        salida.unlink()                    # GITHUB_OUTPUT se agrega al final: arrancar limpio
    env = dict(os.environ, GITHUB_EVENT_NAME=evento, GITHUB_BASE_REF=base, GITHUB_OUTPUT=str(salida))
    subprocess.check_call([sys.executable, os.path.join(REPO, "tools", "ci_cambios.py")],
                          cwd=raiz, env=env, stdout=subprocess.DEVNULL)
    return salida.read_text(encoding="utf-8").strip()


@pytest.mark.spec("QA-005")
def test_el_script_lee_git_y_escribe_la_salida(tmp_path):
    r = _repo(tmp_path / "a", {"docs/a.md": "x\n", "tools/t.py": "x\n"}, {"docs/a.md": "y\n"})
    assert _correr(r, PR, DEV) == "baterias=false"
    assert _correr(r, PR, "main") == "baterias=true"
    assert _correr(r, "push", "") == "baterias=true"
    assert _correr(r, "workflow_dispatch", "") == "baterias=true"


@pytest.mark.spec("QA-005")
def test_un_renombre_de_docs_a_codigo_corre_todo(tmp_path):
    """--no-renames cuenta origen y destino: mover docs/a.md a tools/a.py no es solo docs."""
    texto = "contenido largo para que git lo detecte como renombre\n" * 5
    r = _repo(tmp_path / "r", {"docs/a.md": texto}, {"docs/a.md": None, "tools/a.py": texto})
    assert _correr(r, PR, DEV) == "baterias=true"


@pytest.mark.spec("QA-005")
def test_sin_commit_previo_corre_todo(tmp_path):
    """Si git no puede dar la lista (no hay HEAD^1), ante la duda corre todo."""
    r = _repo(tmp_path / "s", {"docs/a.md": "x\n"})
    assert _correr(r, PR, DEV) == "baterias=true"


# ---------------------------------------------------------------- QA-006

SPECS = """area: Prueba
prefijo: T
specs:
  - {id: T-001, titulo: uno, criterio: c, prioridad: alta, nivel: motor, estado: activa}
  - {id: T-002, titulo: dos, criterio: c, prioridad: alta, nivel: motor, estado: activa}
"""

TEST_PY = """import pytest


@pytest.mark.spec("T-001")
def test_uno():
    assert False   # no tiene que correr: solo se colecciona


"""

OK_T2 = '@pytest.mark.spec("T-002")\ndef test_dos():\n    assert False\n'


def _coleccionar(tmp_path, extra=""):
    """Proyecto mínimo con el conftest.py raíz del repo, coleccionado con --collect-only."""
    (tmp_path / "specs").mkdir()
    (tmp_path / "specs" / "t.yml").write_text(SPECS, encoding="utf-8")
    with open(os.path.join(REPO, "conftest.py"), encoding="utf-8") as fh:
        (tmp_path / "conftest.py").write_text(fh.read(), encoding="utf-8")
    (tmp_path / "test_x.py").write_text(TEST_PY + extra, encoding="utf-8")
    rep = tmp_path / "reports" / "coleccion.json"
    subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
                    "--resultados", str(rep), "--suite", "coleccion"],
                   cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return str(tmp_path / "specs"), str(rep)


def _tipos(d):
    return {p["tipo"] for p in d["problemas"]}


@pytest.mark.spec("QA-006")
def test_la_coleccion_escribe_coleccionado_sin_correr_nada(tmp_path):
    _, rep = _coleccionar(tmp_path, OK_T2)
    with open(rep, encoding="utf-8") as fh:
        d = json.load(fh)
    assert [(t["name"], t["outcome"], t["specs"]) for t in d["tests"]] == [
        ("test_dos", "coleccionado", ["T-002"]), ("test_uno", "coleccionado", ["T-001"])]
    assert d["reparto"]["coleccion"] == 2 and d["reparto"]["errores_coleccion"] == []


@pytest.mark.spec("QA-006")
def test_coleccion_completa_da_verde_solo_con_solo_coleccion(tmp_path):
    specs, rep = _coleccionar(tmp_path, OK_T2)
    assert spec_matrix.build(specs, [rep], solo_coleccion=True)["run"]["gate"] is True
    d = spec_matrix.build(specs, [rep])                       # sin el flag: no es una corrida
    assert d["run"]["gate"] is False and "test-sin-correr" in _tipos(d)


@pytest.mark.spec("QA-006")
def test_coleccion_spec_activa_sin_tests_da_rojo(tmp_path):
    specs, rep = _coleccionar(tmp_path)                       # T-002 activa y sin test
    d = spec_matrix.build(specs, [rep], solo_coleccion=True)
    assert d["run"]["gate"] is False and "spec-sin-tests" in _tipos(d)


@pytest.mark.spec("QA-006")
def test_coleccion_test_sin_spec_o_spec_inexistente_da_rojo(tmp_path):
    specs, rep = _coleccionar(
        tmp_path, OK_T2 + "\n\ndef test_huerfano():\n    pass\n\n\n"
        '@pytest.mark.spec("T-999")\ndef test_fantasma():\n    pass\n')
    d = spec_matrix.build(specs, [rep], solo_coleccion=True)
    assert d["run"]["gate"] is False
    assert {"test-sin-spec", "spec-inexistente"} <= _tipos(d)


@pytest.mark.spec("QA-006")
def test_coleccion_con_error_de_importacion_da_rojo(tmp_path):
    specs, rep = _coleccionar(tmp_path, OK_T2 + "\nimport modulo_que_no_existe\n")
    d = spec_matrix.build(specs, [rep], solo_coleccion=True)
    assert d["run"]["gate"] is False and "error-de-coleccion" in _tipos(d)


@pytest.mark.spec("QA-006")
def test_el_gate_por_linea_de_comandos(tmp_path):
    specs, rep = _coleccionar(tmp_path, OK_T2)
    base = [sys.executable, os.path.join(REPO, "tools", "spec_matrix.py"), "--strict", "--specs", specs,
            "--resultados", rep, "--out", str(tmp_path / "m.json")]

    def codigo(*extra):
        return subprocess.run(base + list(extra), stdout=subprocess.DEVNULL).returncode

    assert codigo("--solo-coleccion") == 0
    assert codigo() == 1
