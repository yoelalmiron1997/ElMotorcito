# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Miniaturas de las herramientas: sin el verde lima de la marca vieja dentro de las regiones
recoloreadas y el mismo producto fuera de ellas (MIN-001). Las regiones y la huella de cada
original salen de tools/marca/miniaturas.json; la geometría, de tools/miniaturas_recolorear.py."""
import importlib.util
import json
import os

import numpy as np
import pytest
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARPETA = os.path.join(ROOT, "web", "assets", "herramientas", "miniaturas")
CERCA = 22          # niveles por canal
# Niveles de diferencia de la media de cada celda. Solo recomprimir ya mueve la media hasta 2 niveles
# en las de 1200 y hasta 4 en las _600 (el paso RGB-YUV de WebP, medido con Pillow en las 20 sin
# recolorear nada): el diseño decia 2 para todas; un recoloreo que se escapa mueve la celda decenas.
TOLERANCIA = {"": 2.5, "_600": 4.5}
MARGEN = 40         # px sobre 1200 que se dejan de lado alrededor de las regiones
TOPE_PESO = 1.20

_spec = importlib.util.spec_from_file_location(
    "miniaturas_recolorear", os.path.join(ROOT, "tools", "miniaturas_recolorear.py"))
herramienta = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(herramienta)
CFG = json.load(open(herramienta.JSON, encoding="utf-8"))
NOMBRES = [b + s for b in CFG["miniaturas"] for s in ("", "_600")]


def _cargar(nombre):
    return np.asarray(Image.open(os.path.join(CARPETA, nombre + ".webp")).convert("RGB"), dtype=np.float64)


def _region(nombre):
    return CFG["miniaturas"][nombre.replace("_600", "")]


def _cerca_de_lima(rgb):
    return herramienta.cerca_de_lima(rgb, CERCA)


@pytest.mark.spec("MIN-001")
def test_hay_20_miniaturas_con_huella():
    assert len(NOMBRES) == 20
    assert set(CFG["huellas"]) == set(NOMBRES)
    for n in NOMBRES:
        assert os.path.exists(os.path.join(CARPETA, n + ".webp")), n


@pytest.mark.spec("MIN-001")
@pytest.mark.parametrize("nombre", NOMBRES)
def test_sin_verde_lima_en_las_regiones(nombre):
    rgb = _cargar(nombre)
    h, w, _ = rgb.shape
    zona = np.logical_or.reduce(herramienta.zonas(_region(nombre), w, h))
    assert zona.any()
    assert not (_cerca_de_lima(rgb) & zona).any(), "queda verde lima dentro de las regiones"
    # La prueba tiene que poder fallar: el original (huella en el JSON) sí tenía lima ahí.
    assert CFG["huellas"][nombre]["lima"] > 50


@pytest.mark.spec("MIN-001")
@pytest.mark.parametrize("nombre", NOMBRES)
def test_fuera_de_las_regiones_es_el_mismo_producto(nombre):
    rgb = _cargar(nombre)
    h, w, _ = rgb.shape
    info = CFG["huellas"][nombre]
    assert [w, h] == info["tam"]
    zona = np.logical_or.reduce(herramienta.zonas(_region(nombre), w, h, margen=MARGEN))
    cols, filas = CFG["grilla"]
    huella = np.array(info["huella"])
    comparadas = 0
    for j in range(filas):
        for i in range(cols):
            sl = (slice(j * h // filas, (j + 1) * h // filas), slice(i * w // cols, (i + 1) * w // cols))
            if zona[sl].any():
                continue
            comparadas += 1
            media = rgb[sl].reshape(-1, 3).mean(axis=0)
            dif = np.abs(media - huella[j * cols + i]).max()
            assert dif <= TOLERANCIA["_600" if nombre.endswith("_600") else ""], "celda %d,%d de %s: difiere %.1f niveles" % (i, j, nombre, dif)
    assert comparadas >= cols * filas // 2


@pytest.mark.spec("MIN-001")
def test_el_peso_total_no_sube_mas_del_20_por_ciento():
    antes = sum(CFG["huellas"][n]["bytes"] for n in NOMBRES)
    despues = sum(os.path.getsize(os.path.join(CARPETA, n + ".webp")) for n in NOMBRES)
    assert despues <= antes * TOPE_PESO, "%d bytes contra %d" % (despues, antes)
