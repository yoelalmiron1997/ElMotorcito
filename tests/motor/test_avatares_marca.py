# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Las imágenes de perfil de la marca en azul (IDV-014; diseño 044, PR 8, decisión D8).

Oso, mate, gato y engranaje estaban en lima. Pasan a azules de DESIGN.md sin cambiar sus identificadores: lo que
la persona eligió se guarda como "av:<id>" y se ve en azul. Se lee web/avatares.js como texto (corre en CPython
y en Pyodide, sin navegador); lo que pinta el navegador a 32 px lo mide tests/web/test_avatares_marca.py."""
import colorsys
import os
import re

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IDS = ["oso", "perro", "gato", "pata", "hueso", "impresora", "cubo", "capas", "planta", "mate", "rayo", "estrella",
       "corazon", "engranaje", "montana", "luna"]            # los 16 de siempre, en su orden: están guardados en los perfiles
DE_LA_MARCA = ["oso", "mate", "gato", "engranaje"]
LIMA = {"#c5f05b", "#0b1204"}


def _js():
    with open(os.path.join(ROOT, "web", "avatares.js"), encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n")


def paletas():
    """{id: (fondo, figura)} de las 16, en minúsculas."""
    js = _js()
    p = {n: (b.lower(), g.lower()) for n, b, g in re.findall(r"(\w+): \[\"(#\w{6})\", \"(#\w{6})\"\]", js)}
    figuras = re.findall(r"\[\"(\w+)\", \"[^\"]+\", \"(\w+)\", \(", js)
    return [(i, p[pal]) for i, pal in figuras]


def _design():
    with open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8") as fh:
        c = yaml.safe_load(fh.read().replace("\r\n", "\n").split("---\n", 2)[1])["colors"]
    return {k: v.lower() for k, v in c.items()}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def luz(h):
    c = [((v / 255) / 12.92 if v / 255 <= .03928 else ((v / 255 + .055) / 1.055) ** 2.4) for v in rgb(h)]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def contraste(a, b):
    x, y = sorted((luz(a), luz(b)), reverse=True)
    return (x + .05) / (y + .05)


def distancia(a, b):
    return sum((p - q) ** 2 for p, q in zip(rgb(a), rgb(b))) ** .5


@pytest.mark.spec("IDV-014")
def test_las_16_imagenes_conservan_su_identificador_y_ya_no_hay_lima():
    assert [i for i, _ in paletas()] == IDS
    js = _js().lower()
    for c in LIMA:
        assert c not in js, "queda el lima de la marca vieja: " + c
    assert re.search(r"/\^av:\[a-z\]\+\$/", _js()), "esAvatar tiene que seguir aceptando av:<id>"


@pytest.mark.spec("IDV-014")
@pytest.mark.parametrize("id_", DE_LA_MARCA)
def test_las_cuatro_de_la_marca_usan_azules_de_design_md(id_):
    fondo, figura = dict(paletas())[id_]
    design = set(_design().values())
    assert fondo in design and figura in design, (id_, fondo, figura, "no son colores de DESIGN.md")
    for c in (fondo, figura):
        r, g, b = (v / 255 for v in rgb(c))
        h, _, s = colorsys.rgb_to_hls(r, g, b)
        assert s < .1 or 190 <= h * 360 <= 215, (id_, c, "no es azul ni casi blanco", round(h * 360))
    assert contraste(fondo, figura) >= 3, (id_, "la figura casi no se separa del fondo", contraste(fondo, figura))
    for lienzo in ("canvas", "panel", "canvas-dark", "panel-dark"):
        k = contraste(fondo, _design()[lienzo])
        assert k >= 1.3, (id_, lienzo, "el fondo se pierde contra la página", round(k, 2))


@pytest.mark.spec("IDV-014")
def test_las_cuatro_se_distinguen_entre_si_y_de_las_otras_doce():
    """Fondo y figura de cada una de las cuatro, contra los de las otras 15: al menos uno de los dos a 60 o más de
    distancia en RGB (las pasteles comparten paleta de a pares y se distinguen por el dibujo; las de la marca, no)."""
    p = paletas()
    parecidas = []
    for i, (b1, g1) in p:
        if i not in DE_LA_MARCA:
            continue
        for j, (b2, g2) in p:
            if j != i and distancia(b1, b2) < 60 and distancia(g1, g2) < 60:
                parecidas.append((i, j))
    assert not parecidas, parecidas
