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
    (PR, DEV, ["DESIGN.md"], True),                            # D7: lo leen los tests de identidad
    (PR, DEV, ["docs/DESIGN.md"], False),                      # solo la ruta exacta de la raíz
    (PR, DEV, ["docs/guía-ñandú.md"], False),                  # tildes en docs/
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
    assert ci_cambios.es_doc("docs/guía.md")
    assert ci_cambios.es_doc("README.md") and not ci_cambios.es_doc("DESIGN.md")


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


@pytest.mark.spec("QA-005")
def test_ruta_con_tildes_en_docs_es_solo_docs(tmp_path):
    """Sin `-z` git escribe "docs/gu\\303\\255a-\\303\\261and\\303\\272.md" entre comillas y la clasificaría
    como código: el script tiene que ver la ruta tal cual."""
    r = _repo(tmp_path / "t", {"docs/a.md": "x\n"}, {"docs/guía-ñandú.md": "y\n"})
    assert _correr(r, PR, DEV) == "baterias=false"


@pytest.mark.spec("QA-005")
def test_si_el_filtro_revienta_corren_las_baterias():
    """Los jobs de baterías corren salvo un «false» explícito; control-docs solo con ese «false»."""
    with open(os.path.join(REPO, ".github", "workflows", "calidad.yml"), encoding="utf-8") as fh:
        ifs = [ln for ln in fh.read().splitlines() if "needs.cambios.outputs.baterias" in ln]
    assert [("!= 'false'" in ln) for ln in ifs].count(True) == 4, ifs      # motor, web, navegadores, calidad
    assert [("== 'false'" in ln) for ln in ifs].count(True) == 1, ifs      # control-docs
    assert not any("== 'true'" in ln for ln in ifs), ifs


# ---- D7: los .md que leen los tests o el armado de la web no pueden ser «solo docs»

import ast  # noqa: E402
import re  # noqa: E402

_MD = re.compile(r"^[\w./-]+\.md$")
_SIN_RECORRER = {"node_modules", ".git", "_site", "reports", "__pycache__", ".claude"}


def _md_del_repo():
    out = []
    for raiz, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in _SIN_RECORRER]
        out += [os.path.relpath(os.path.join(raiz, f), REPO).replace("\\", "/")
                for f in files if f.endswith(".md")]
    return out


def _md_que_leen_los_tests():
    """Literales de texto que son un .md (nombre o ruta) en tests/**/*.py y tools/build_site.py.
    Con ast: los comentarios no cuentan. Este archivo se saltea: sus .md son casos de prueba."""
    yo = os.path.abspath(__file__)
    fuentes = [os.path.join(REPO, "tools", "build_site.py")]
    for raiz, dirs, files in os.walk(os.path.join(REPO, "tests")):
        dirs[:] = [d for d in dirs if d not in _SIN_RECORRER]
        fuentes += [os.path.join(raiz, f) for f in files if f.endswith(".py")]
    literales = {}
    for f in fuentes:
        if os.path.abspath(f) == yo:
            continue
        with open(f, encoding="utf-8") as fh:
            arbol = ast.parse(fh.read(), f)
        for n in ast.walk(arbol):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and _MD.match(n.value):
                literales.setdefault(n.value.removeprefix("./"), set()).add(
                    os.path.relpath(f, REPO).replace("\\", "/"))
    existentes = _md_del_repo()
    leidos = {}
    for lit, quienes in literales.items():
        for md in existentes:
            if (md == lit) if "/" in lit else (md.rsplit("/", 1)[-1] == lit):
                leidos.setdefault(md, set()).update(quienes)
    return leidos


@pytest.mark.spec("QA-005")
def test_design_md_no_es_solo_docs():
    assert ci_cambios.es_doc("DESIGN.md") is False
    assert "DESIGN.md" in ci_cambios.MD_DEL_PRODUCTO


@pytest.mark.spec("QA-005")
def test_todo_md_que_leen_los_tests_corre_la_bateria():
    leidos = _md_que_leen_los_tests()
    assert "DESIGN.md" in leidos, "el control no ve ni DESIGN.md: el recorrido con ast no funciona"
    malos = ["%s (lo leen %s): sumarlo a MD_DEL_PRODUCTO en tools/ci_cambios.py"
             % (md, ", ".join(sorted(q))) for md, q in sorted(leidos.items()) if ci_cambios.es_doc(md)]
    assert not malos, "\n".join(malos)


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
