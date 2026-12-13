# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Los colores que se eligen para la pieza, los que trae cada herramienta y los del visor no dependen de
la marca (IDV-009, CA6 del encargo 044). colores_pieza.json es la foto tomada de 71074dc, antes de pasar
la interfaz al azul. Si una herramienta cambia sus colores a propósito, se actualiza la foto en el mismo PR
con lo que devuelven opciones() y colores_del_codigo()."""
import json
import os
import re
from html.parser import HTMLParser

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "colores_pieza.json"), encoding="utf-8") as fh:
    FOTO = json.load(fh)
HERRAMIENTAS = ["macetas", "mate", "sopa", "topper", "chapita", "trofeo", "banda", "llaveros", "medallas", "navidad", "logo"]


class _Selects(HTMLParser):
    """Los <select> con colores: sus opciones en orden y la que viene elegida."""

    def __init__(self):
        super().__init__()
        self.todos, self._id, self._opcion = {}, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "select":
            self._id = a.get("id")
        elif tag == "option" and re.fullmatch(r"#[0-9a-fA-F]{6}", a.get("value") or ""):
            s = self.todos.setdefault(self._id, {"opciones": [], "defecto": a["value"]})   # sin selected, la primera
            s["opciones"].append([a["value"], ""])
            self._opcion = s["opciones"][-1]
            if "selected" in a:
                s["defecto"] = a["value"]

    def handle_endtag(self, tag):
        if tag in ("option", "select"):
            self._opcion = None

    def handle_data(self, data):
        if self._opcion is not None:
            self._opcion[1] += data.strip()


def opciones(pagina, web=WEB):
    p = _Selects()
    with open(os.path.join(web, pagina), encoding="utf-8") as fh:
        p.feed(fh.read())
    return p.todos


def colores_del_codigo(archivo, web=WEB):
    """Los colores escritos en un JS (#rrggbb y 0xrrggbb), en orden de aparición."""
    with open(os.path.join(web, archivo), encoding="utf-8") as fh:
        return re.findall(r"#[0-9a-fA-F]{3,8}\b|0x[0-9a-fA-F]{6}\b", fh.read())


@pytest.mark.spec("IDV-009")
@pytest.mark.parametrize("pagina", [h + ".html" for h in HERRAMIENTAS])
def test_las_opciones_de_color_y_la_elegida_son_las_de_siempre(pagina):
    assert opciones(pagina) == FOTO["opciones"].get(pagina, {})


@pytest.mark.spec("IDV-009")
@pytest.mark.parametrize("archivo", sorted(FOTO["codigo"]))
def test_los_colores_de_la_pieza_y_del_visor_son_los_de_siempre(archivo):
    assert colores_del_codigo(archivo) == FOTO["codigo"][archivo]


@pytest.mark.spec("IDV-009")
def test_la_foto_tiene_los_129_colores_para_elegir():
    """La foto no quedó vacía ni cortada: las 117 opciones que había en 71074dc más las 12 de las bolitas de Navidad (siempre sobre la foto original, que no las tenía)."""
    total = sum(len(s["opciones"]) for p in FOTO["opciones"].values() for s in p.values())
    assert total == 129
    assert {h + ".js" for h in HERRAMIENTAS if h not in ("macetas", "mate")} <= set(FOTO["codigo"])
