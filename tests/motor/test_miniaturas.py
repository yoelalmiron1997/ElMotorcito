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
# Niveles de diferencia de la media de cada celda contra la huella (del original recomprimido, sin
# recolorear). Con eso el ruido de WebP queda fuera: las 20 buenas dan menos de 1 y un escape o un
# cambio de brillo de 3 niveles ya lo ve.
TOLERANCIA = 1.5
MINIMO_COMPARADAS = 120   # de 144 celdas; las que tienen casi todo en una region no se comparan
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
    # Misma cuenta que la huella: solo los pixeles a mas de 8 px de las regiones de cada celda.
    fuera = herramienta.fuera_de_regiones(_region(nombre), w, h)
    obtenida = herramienta.huella(rgb, CFG["grilla"], fuera)
    comparadas = 0
    for k, (media, esperada) in enumerate(zip(obtenida, info["huella"])):
        assert (media is None) == (esperada is None), "celda %d de %s: no se compara en una y si en otra" % (k, nombre)
        if esperada is None:
            continue    # casi toda la celda es region: se saltea a proposito
        comparadas += 1
        dif = np.abs(np.array(media) - np.array(esperada)).max()
        assert dif <= TOLERANCIA, "celda %d de %s: difiere %.2f niveles" % (k, nombre, dif)
    assert comparadas >= MINIMO_COMPARADAS, "%s: solo %d celdas comparadas" % (nombre, comparadas)


@pytest.mark.spec("MIN-001")
def test_el_peso_total_no_sube_mas_del_20_por_ciento():
    antes = sum(CFG["huellas"][n]["bytes"] for n in NOMBRES)
    despues = sum(os.path.getsize(os.path.join(CARPETA, n + ".webp")) for n in NOMBRES)
    assert despues <= antes * TOPE_PESO, "%d bytes contra %d" % (despues, antes)
