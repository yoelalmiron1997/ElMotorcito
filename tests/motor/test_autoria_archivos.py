# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Autoría de los archivos descargados y del servidor (LIC-002, LIC-003; diseño 044, PR 5).

Los 10 generadores firman sus 3MF y sus STL como El Motorcito. Solo cambia el texto de los
metadatos y de los 80 bytes de cabecera del STL: la geometría es la misma."""
import ast
import io
import os
import re
import zipfile

import pytest

import eden_core
import banda_web
import chapita_web
import eden_web
import llavero_web
import mate_web
import medalla_web
import navidad_web
import sopa_web
import topper_web
import trofeo_web

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOMBRE = "El Motorcito"
SKU_EDEN3D = re.compile(r"Eden3D-[\w-]*")      # el SKU de macetas conserva el prefijo (issue #73)

MACETA = {"design": "ROMBO", "size": "S", "mode": "screw_dish_sw", "drain": "leaf", "quality": "preview"}
SOPA = {"palabras": ["sol", "luna", "mar", "mate", "yerba"], "semilla": 1}

# (motor, módulo, opciones). Las opciones son las de los tests de cada motor.
MOTORES = [
    ("macetas", eden_web, MACETA),
    ("mate", mate_web, {}),
    ("sopa", sopa_web, SOPA),
    ("topper", topper_web, {}),
    ("banda", banda_web, {"texto": "ANA", "largo": 70}),
    ("chapita", chapita_web, {"nombre": "Roma"}),
    ("llaveros", llavero_web, {"nombres": "Lucas x2\nSofia", "colores": "ams"}),
    ("medallas", medalla_web, {"colores": "relieve", "centros": "1 x2"}),
    ("navidad", navidad_web, {"nombres": "Lucas"}),
    ("trofeo", trofeo_web, {}),
]
IDS = [m[0] for m in MOTORES]


def _hojas(nombre, datos):
    """Archivos de verdad (.3mf, .stl, .txt) dentro de lo que devuelve el motor, entre ZIP y ZIP."""
    if nombre.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(datos)) as z:
            for n in sorted(z.namelist()):
                yield from _hojas(n, z.read(n))
    else:
        yield nombre, datos


def _metadatos(datos):
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        modelo = z.read("3D/3dmodel.model").decode("utf-8")
    meta = dict(re.findall(r'<metadata name="([^"]+)">(.*?)</metadata>', modelo, re.S))
    return modelo, meta


def _sin_marca_vieja(texto, donde):
    assert "tecnobear" not in texto.lower(), "TecnoBear en %s" % donde
    assert "Eden3D" not in SKU_EDEN3D.sub("", texto), "Eden3D fuera del SKU en %s" % donde


@pytest.mark.spec("LIC-002")
@pytest.mark.parametrize("motor,mod,opts", MOTORES, ids=IDS)
def test_3mf_firmado_por_el_motorcito(motor, mod, opts):
    nombre, datos = mod.export_3mf(dict(opts))
    hojas = [(n, d) for n, d in _hojas(nombre, datos) if n.endswith(".3mf")]
    assert hojas, "el motor %s no devolvió ningún 3MF" % motor
    for n, d in hojas:
        modelo, meta = _metadatos(d)
        assert meta["Designer"] == NOMBRE, n
        assert meta["Copyright"].startswith("© " + NOMBRE + " — Yoel Almirón."), n
        assert NOMBRE in meta["LicenseTerms"] and "uso personal" in meta["LicenseTerms"], n
        if "Application" in meta:
            assert meta["Application"].startswith(NOMBRE + " "), n
        _sin_marca_vieja(modelo, "el 3MF de %s" % motor)


@pytest.mark.spec("LIC-002")
@pytest.mark.parametrize("motor,mod,opts", MOTORES, ids=IDS)
def test_stl_con_la_cabecera_de_el_motorcito(motor, mod, opts):
    nombre, datos = mod.export_stl(dict(opts))
    hojas = [(n, d) for n, d in _hojas(nombre, datos) if n.endswith(".stl")]
    assert hojas, "el motor %s no devolvió ningún STL" % motor
    for n, d in hojas:
        cab = d[:80]
        assert len(cab) == 80
        texto = cab.decode("ascii")                      # ASCII estricto: si hay otro byte, falla
        assert texto.startswith(NOMBRE), n
        assert not texto.lower().startswith("solid"), n  # un STL binario no puede empezar con "solid"
        _sin_marca_vieja(texto, "la cabecera del STL de %s" % motor)
        tri = int.from_bytes(d[80:84], "little")
        assert tri > 0 and len(d) == 84 + 50 * tri, n
    for n, d in _hojas(nombre, datos):                   # los LEEME y demás textos del ZIP
        if n.endswith(".txt"):
            _sin_marca_vieja(d.decode("utf-8"), n)


@pytest.mark.spec("LIC-002")
def test_el_nucleo_de_macetas_tambien_firma(tmp_path):
    V = [(0.0, 0.0, 0.0), (10.0, 0.0, 0.0), (0.0, 10.0, 0.0), (0.0, 0.0, 10.0)]
    F = [(0, 2, 1), (0, 1, 3), (1, 2, 3), (0, 3, 2)]
    stl, mf = tmp_path / "t.stl", tmp_path / "t.3mf"
    eden_core.write_stl(str(stl), V, F, name="Pieza")
    eden_core.write_3mf(str(mf), V, F, name="Pieza")
    d = stl.read_bytes()
    cab = d[:80].decode("ascii")
    assert len(d) == 84 + 50 * 4 and cab.startswith("Pieza | motor ") and "Eden3D" not in cab
    _, meta = _metadatos(mf.read_bytes())
    assert meta["Designer"] == NOMBRE and meta["Copyright"] == "© " + NOMBRE


def _servidor():
    with open(os.path.join(REPO, "server", "api.py"), encoding="utf-8") as fh:
        return ast.parse(fh.read())


@pytest.mark.spec("LIC-003")
def test_el_servidor_se_presenta_como_el_motorcito():
    arbol = _servidor()
    version = [n.value.value for c in ast.walk(arbol) if isinstance(c, ast.ClassDef) and c.name == "Manejador"
               for n in c.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "server_version"]
    assert version == ["ElMotorcito"]
    # el nombre del PDF cuando el pedido no trae SKU: s.get("sku", <defecto>) y el `or <defecto>`
    defectos = [c.args[1].value for c in ast.walk(arbol) if isinstance(c, ast.Call)
                and isinstance(c.func, ast.Attribute) and c.func.attr == "get" and len(c.args) == 2
                and isinstance(c.args[0], ast.Constant) and c.args[0].value == "sku"]
    assert defectos == ["ElMotorcito"]
    o = [v.values[1].value for v in ast.walk(arbol) if isinstance(v, ast.BoolOp) and isinstance(v.op, ast.Or)
         and isinstance(v.values[1], ast.Constant) and v.values[1].value in ("ElMotorcito", "TecnoBear")]
    assert o == ["ElMotorcito"]
    avisos = [c.args[0].left.value for c in ast.walk(arbol) if isinstance(c, ast.Call)
              and getattr(c.func, "id", "") == "print" and c.args and isinstance(c.args[0], ast.BinOp)
              and isinstance(c.args[0].left, ast.Constant) and "API en" in str(c.args[0].left.value)]
    assert len(avisos) == 1 and avisos[0].startswith("El Motorcito API en")
