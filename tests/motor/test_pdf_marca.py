# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Los PDF dicen El Motorcito y usan los colores de la marca (IDV-010, diseño 044 parte 3.4).
Se arman de verdad con server/pdf.mjs (el mismo código que corre en el navegador) y se lee lo que
quedó escrito: los textos y los colores de relleno, trazo y letra. Hace falta Node y `npm ci`."""
import json
import os
import re
import shutil
import subprocess
import zlib

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
PDF_MJS = os.path.join(ROOT, "server", "pdf.mjs")
SKU = "Eden3D-ñandú-001"

# Cada color del PDF es el de DESIGN.md (tema claro: el papel es blanco) para este uso.
# acento es primary-pressed: no pasa AA sobre blanco y por eso solo va sobre tinta.
DE_DESIGN = {"tinta": "text", "gris": "text-muted", "azul": "primary-text", "linea": "border",
             "claro": "panel", "acento": "primary-pressed"}

GUIA = {"tipo": "guia", "datos": {
    "summary": {"sku": SKU, "bbox_mm": [112, 112, 130], "soil_ml": 640, "drain_holes": 4, "pot_g": 98.4,
                "assembly": {"water_reservoir_ml": 310, "water_min_wet_ml": 120, "thread_turns": 3}},
    "plantas": [{"nombre": "Suculenta ñoña", "cientifico": "Echeveria elegans", "resumen": "Roseta compacta.",
                 "luz": "Sol directo.", "riego": {"primavera_verano": "Cada 10 días.", "otono_invierno": "Cada 3 semanas."},
                 "autorriego": {"consejo": "Cargá poco."}, "sustrato": "Drenante.",
                 "temperatura": {"min": 5, "max": 35, "nota": "No tolera heladas."}, "fertilizante": "Cada mes.",
                 "mascotas": {"toxica": False, "detalle": "No es tóxica."},
                 "senales": [{"sintoma": "Hojas blandas", "causa": "exceso de agua", "solucion": "Dejá secar"}]}],
    "compat": [], "cobertura": {"nombre": "Piedritas blancas", "descripcion": "Cubre la tierra."},
    "selfWatering": True, "layers": {"maceta": 420, "plato": 90}, "fecha": "13/12/2026"}}
CONSIDERACIONES = {"tipo": "consideraciones", "herramienta": "chapita", "summary": {
    "sku": SKU, "nombre": "Ñoquis", "linea2": "Añejo", "forma": "hueso", "medidas_mm": [40, 28, 3],
    "texto": "relieve", "relieve_mm": 1, "letra_mm": 9, "agujero_mm": 4, "capa_color_mm": 0, "cambio_mm": 2}}
PEDIDOS = {"guia": GUIA, "consideraciones": CONSIDERACIONES}


def _hex_a_rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _pdf_marca():
    """PDF_MARCA de web/guia.js, leído del código (no hace falta Node)."""
    src = open(os.path.join(WEB, "guia.js"), encoding="utf-8").read()
    bloque = re.search(r"export const PDF_MARCA = \{(.*?)\};", src, re.S)
    assert bloque, "web/guia.js no exporta PDF_MARCA"
    return {k: [int(n) for n in v.split(",")]
            for k, v in re.findall(r"(\w+): \[([\d, ]+)\]", bloque.group(1))}


def _luminancia(rgb):
    c = [(v / 255) / 12.92 if v / 255 <= 0.03928 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contraste(a, b):
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.fixture(scope="module")
def pdfs():
    """{nombre: contenido de las páginas ya descomprimido, en latin-1}."""
    if not shutil.which("node"):
        pytest.skip("sin Node no se puede armar el PDF")
    salida = {}
    for nombre, pedido in PEDIDOS.items():
        r = subprocess.run(["node", PDF_MJS], input=json.dumps(pedido).encode("utf-8"),
                           capture_output=True, timeout=120)
        assert r.returncode == 0 and r.stdout.startswith(b"%PDF"), r.stderr.decode("utf-8", "replace")[-800:]
        texto = []
        for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", r.stdout, re.S):
            datos = m.group(1)
            try:
                datos = zlib.decompress(datos)
            except zlib.error:
                pass
            texto.append(datos.decode("latin-1"))
        salida[nombre] = "\n".join(texto)
    return salida


def _textos(contenido):
    """Cada cadena que el PDF dibuja con Tj, con los escapes de PDF resueltos."""
    def desescapar(s):
        s = re.sub(r"\\([0-7]{1,3})", lambda m: chr(int(m.group(1), 8)), s)
        return re.sub(r"\\(.)", r"\1", s)
    # el PDF guarda WinAnsi (cp1252): la raya larga es 0x97
    return [desescapar(t).encode("latin-1").decode("cp1252", "replace")
            for t in re.findall(r"\(((?:[^()\\]|\\.)*)\) Tj", contenido)]


def _colores(contenido):
    """Colores (0-255) de relleno, trazo y letra que usa el PDF: operadores rg, RG, g y G."""
    hallados = set()
    for m in re.finditer(r"^([\d.]+) ([\d.]+) ([\d.]+) (?:rg|RG)$", contenido, re.M):
        hallados.add(tuple(round(float(v) * 255) for v in m.groups()))
    for m in re.finditer(r"^([\d.]+) [gG]$", contenido, re.M):
        hallados.add((round(float(m.group(1)) * 255),) * 3)
    return hallados


def _cerca(a, b, tol=2):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


@pytest.mark.spec("IDV-010")
def test_pdf_marca_es_el_tema_claro_de_design():
    """PDF_MARCA repite, uso por uso, los colores de DESIGN.md; el texto pasa AA sobre el papel
    blanco y el acento, sobre la tinta."""
    texto = open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8").read().replace("\r\n", "\n")
    colors = yaml.safe_load(texto.split("---\n", 2)[1])["colors"]
    marca = _pdf_marca()
    assert set(marca) == set(DE_DESIGN)
    for uso, clave in DE_DESIGN.items():
        assert marca[uso] == _hex_a_rgb(colors[clave]), "%s deberia ser %s de DESIGN.md" % (uso, clave)
    for uso in ("tinta", "gris", "azul"):
        assert _contraste(marca[uso], marca["claro"]) >= 4.5, "%s sobre el papel no pasa AA" % uso
    assert _contraste(marca["acento"], marca["tinta"]) >= 4.5


@pytest.mark.spec("IDV-010")
def test_los_colores_se_escriben_una_sola_vez_en_guia_js():
    """Ningún color del PDF queda escrito como número suelto: todos salen de PDF_MARCA, que
    comparten el navegador y el servidor (server/pdf.mjs importa los mismos archivos)."""
    sueltos = []
    for archivo in ("guia.js", "guia-impresion.js"):
        src = open(os.path.join(WEB, archivo), encoding="utf-8").read()
        for n, linea in enumerate(src.splitlines(), 1):
            if re.search(r"set(?:Text|Fill|Draw)Color\(\s*\d", linea):
                sueltos.append("%s:%d %s" % (archivo, n, linea.strip()))
    assert not sueltos, sueltos
    assert "./guia.js" in open(os.path.join(WEB, "guia-impresion.js"), encoding="utf-8").read()
    mjs = open(PDF_MJS, encoding="utf-8").read()
    assert 'mod("guia.js")' in mjs and 'mod("guia-impresion.js")' in mjs


@pytest.mark.spec("IDV-010")
@pytest.mark.parametrize("nombre", sorted(PEDIDOS))
def test_el_pdf_dice_el_motorcito(pdfs, nombre):
    """El título o el encabezado y el pie dicen El Motorcito; ni TecnoBear ni Eden3D (salvo el SKU,
    que es el código de la pieza); los acentos y la eñe salen bien."""
    textos = _textos(pdfs[nombre])
    todo = "\n".join(textos)
    if nombre == "guia":
        assert "El Motorcito · Guía de uso" in textos
    pies = [t for t in textos if "©" in t]
    assert pies and all(t.startswith("El Motorcito · " + SKU + " · © 2026 El Motorcito — Yoel Almirón.")
                        for t in pies), pies
    assert "tecnobear" not in todo.lower()
    assert "Eden3D" not in todo.replace(SKU, "")
    assert SKU in todo and ("Ñoquis" in todo or "Suculenta ñoña" in todo)


@pytest.mark.spec("IDV-010")
@pytest.mark.parametrize("nombre", sorted(PEDIDOS))
def test_el_pdf_usa_solo_los_colores_de_la_marca(pdfs, nombre):
    """Todo color del PDF es de PDF_MARCA (o el negro que trae jsPDF antes de elegir uno) y están
    los seis: no queda verde ni lima."""
    marca = _pdf_marca()
    usados = _colores(pdfs[nombre])
    permitidos = [tuple(v) for v in marca.values()] + [(0, 0, 0)]
    fuera = [c for c in usados if not any(_cerca(c, p) for p in permitidos)]
    assert not fuera, "colores que no son de la marca: %s" % sorted(fuera)
    for uso, rgb in marca.items():
        assert any(_cerca(c, rgb) for c in usados), "el PDF no usa %s %s" % (uso, rgb)
