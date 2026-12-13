# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Las esquinas de la marca (IDV-007; diseño 044, PR 8, decisión D7).

DESIGN.md pide radios de 4, 8 y 12 px y píldoras de 9999 px, sin recortes en diagonal. Los radios se escriben una
sola vez, en web/tokens.css (--radius-sm, -md, -lg y -full), y todo border-radius de los CSS y del JS de web/ sale
de ahí (o es 0 o 50%: los círculos y las caras del cubo de vistas, que tienen que encajar)."""
import os
import re

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
RADIO = re.compile(r"border-(?:(?:top|bottom)-(?:left|right)-)?radius\s*:\s*([^;}]+)", re.I)
PERMITIDO = re.compile(r"^(?:var\(--radius(?:-sm|-md|-lg|-full)?\)|0|50%|inherit)(?: (?:var\(--radius(?:-sm|-md|-lg|-full)?\)|0))*$")
# la lámina de la marca escribe los valores de DESIGN.md a la vista: ahí se comparan con DESIGN.md
LAMINA = "marca/lamina.css"


def _rounded():
    with open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8") as fh:
        return yaml.safe_load(fh.read().replace("\r\n", "\n").split("---\n", 2)[1])["rounded"]


def _fuentes(extensiones):
    for base, _, nombres in os.walk(WEB):
        for n in sorted(nombres):
            if n.endswith(extensiones):
                ruta = os.path.join(base, n)
                with open(ruta, encoding="utf-8") as fh:
                    yield os.path.relpath(ruta, WEB).replace(os.sep, "/"), re.sub(r"/\*.*?\*/", "", fh.read(), flags=re.S)


@pytest.mark.spec("IDV-007")
def test_tokens_css_define_los_radios_de_design_md():
    css = dict(re.findall(r"(--radius-[a-z]+)\s*:\s*([^;]+);", next(t for n, t in _fuentes((".css",)) if n == "tokens.css")))
    esperado = {"--radius-" + k: v for k, v in _rounded().items()}
    assert css == esperado, (css, esperado)
    style = next(t for n, t in _fuentes((".css",)) if n == "style.css")
    assert re.search(r"--radius:\s*var\(--radius-md\)", style), "--radius (el alias de style.css) tiene que ser el de 8 px"


@pytest.mark.spec("IDV-007")
def test_ningun_clip_path_ni_radio_suelto_en_web():
    """Sin esquinas cortadas (clip-path: polygon), sin radios de 2 px ni de 10, 14 o 18: todo es un --radius-*."""
    sueltos, recortes, permitidos = [], [], set(_rounded().values())
    for nombre, texto in _fuentes((".css", ".js", ".html")):
        if re.search(r"clip-path\s*:", texto):
            recortes.append(nombre)
        for valor in RADIO.findall(texto):
            valor = valor.strip().rstrip("\\'\"`").replace(" !important", "")
            if nombre == LAMINA and valor in permitidos:
                continue
            if not PERMITIDO.match(valor):
                sueltos.append((nombre, valor))
    assert not recortes, "clip-path (esquinas cortadas) en: %s" % recortes
    assert not sueltos, "radios fuera de los --radius-* de tokens.css: %s" % sueltos


@pytest.mark.spec("IDV-007")
def test_las_diagonales_decorativas_de_las_placas_ya_no_estan():
    """La placa del hero y las tarjetas de planes dibujaban con ::before y ::after el filete de la esquina cortada."""
    home = next(t for n, t in _fuentes((".css",)) if n == "home.css")
    assert not re.search(r"\.tb-placa::(?:before|after)|\.tb-plan(?:-premium)?::after|rotate\(45deg\)|1\.4142", home)
    for nombre, texto in _fuentes((".css",)):
        assert not re.search(r"(?<![\w-])--c\s*:", texto), nombre + " todavía define --c (el tamaño del corte)"
