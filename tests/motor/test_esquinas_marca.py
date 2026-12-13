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
# border-radius y sus variantes: por esquina física (border-top-left-radius), lógica (border-start-start-radius) y puestas
# desde JS (style.borderRadius = ..., setProperty("border-radius", ...))
RADIO = re.compile(r"border-(?:(?:top|bottom)-(?:left|right)|(?:start|end)-(?:start|end))?-?radius\s*:\s*([^;}]+)", re.I)
RADIO_JS = re.compile(r"""\.(?:borderRadius|clipPath|border(?:Top|Bottom)(?:Left|Right)Radius)\s*=\s*([^;\n]+)|setProperty\(\s*["'](?:border-[\w-]*radius|clip-path)["']\s*,\s*([^)]+)\)""")
# los únicos lugares donde un radio de 0 es lo correcto: las caras del cubo de vistas, que tienen que encajar sin huecos, el
# isotipo (una imagen) y los botones del medio del selector de dos botones (las puntas llevan --radius-md)
CERO = {".marca-iso", ".cubo .cara", ".modo-vista .seg-modo button"}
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
def test_un_radio_de_cero_solo_donde_corresponde():
    """Un `border-radius: 0` suelto deja una pieza con esquinas rectas al lado de las redondeadas: solo se acepta en CERO."""
    flojos = []
    for nombre, texto in _fuentes((".css",)):
        for selector, cuerpo in re.findall(r"([^{}]+)\{([^{}]*)\}", texto):
            for valor in RADIO.findall(cuerpo):
                if valor.strip().split()[0] == "0" and " ".join(selector.split()) not in CERO and not valor.strip().startswith("0 var("):
                    flojos.append((nombre, " ".join(selector.split()), valor.strip()))
    assert not flojos, "radio de 0 fuera de CERO: %s" % flojos


@pytest.mark.spec("IDV-007")
def test_ni_el_js_ni_otro_css_redefinen_los_radios():
    """Nada de `el.style.borderRadius = ...`, `clipPath` o `setProperty("border-radius", ...)` desde el JS (el atributo
    clip-path de un <svg> es otra cosa), ni un `--radius*` redefinido fuera de tokens.css, salvo el alias de style.css."""
    puestos, redefinidos = [], []
    for nombre, texto in _fuentes((".js", ".html")):
        puestos += [(nombre, "".join(m).strip()) for m in RADIO_JS.findall(texto)]
    for nombre, texto in _fuentes((".css", ".html")):
        for m in re.finditer(r"(?<![\w-])(--radius[\w-]*)\s*:\s*([^;}]+)", texto):
            if nombre != "tokens.css" and (nombre, m.group(1), m.group(2).strip()) != ("style.css", "--radius", "var(--radius-md)"):
                redefinidos.append((nombre, m.group(1), m.group(2).strip()))
    assert not puestos, "radios o recortes puestos desde el JS: %s" % puestos
    assert not redefinidos, "--radius redefinido fuera de tokens.css: %s" % redefinidos


@pytest.mark.spec("IDV-007")
def test_las_diagonales_decorativas_de_las_placas_ya_no_estan():
    """La placa del hero y las tarjetas de planes dibujaban con ::before y ::after el filete de la esquina cortada."""
    home = next(t for n, t in _fuentes((".css",)) if n == "home.css")
    assert not re.search(r"\.tb-placa::(?:before|after)|\.tb-plan(?:-premium)?::after|rotate\(45deg\)|1\.4142", home)
    for nombre, texto in _fuentes((".css",)):
        assert not re.search(r"(?<![\w-])--c\s*:", texto), nombre + " todavía define --c (el tamaño del corte)"
