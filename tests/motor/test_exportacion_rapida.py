# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Exportaciones más rápidas con el mismo archivo (EXP-004)."""
import glob
import hashlib
import os
import random
import re

import pytest

import chapita_core
import llavero_core
import topper_core as tc
import trofeo_core

MOTOR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "engine")


def _huella(piezas):
    return hashlib.md5(repr([(n, [tuple(round(x, 4) for x in v) for v in V], F) for n, V, F in piezas]).encode()).hexdigest()


def _sin_tope(monkeypatch):
    edt = tc.edt
    monkeypatch.setattr(tc, "edt", lambda M, nx, ny, objetivo=1, tope=None: edt(M, nx, ny, objetivo, None))
    campo = tc.campo
    monkeypatch.setattr(tc, "campo", lambda M, g, tope=None: campo(M, g, None))


def _piezas_llavero(r):
    return [p for L in r["llaveros"] for p in L["piezas"]]


CASOS = [
    ("topper", lambda: tc.construir({"calidad": "normal"})["piezas"]),
    ("topper-ams", lambda: tc.construir({"calidad": "normal", "estilo": "ams", "marco": "circulo", "adorno": "estrellas"})["piezas"]),
    ("topper-bloque", lambda: tc.construir({"estilo": "doble", "contorno": 3, "lineas": [{"texto": "Sofi", "fuente": "lilita_one"}]})["piezas"]),
    ("topper-sin-contorno", lambda: tc.construir({"marco": "corazon", "contorno": 0})["piezas"]),
    ("trofeo", lambda: trofeo_core.construir({})["piezas"]),
    ("llavero", lambda: _piezas_llavero(llavero_core.construir({}))),
    ("chapita", lambda: chapita_core.construir({})["piezas"]),
]


@pytest.mark.spec("EXP-004")
@pytest.mark.parametrize("nombre,armar", CASOS, ids=[c[0] for c in CASOS])
def test_mismas_mallas_que_sin_tope(nombre, armar, monkeypatch):
    rapido = _huella(armar())
    _sin_tope(monkeypatch)
    assert _huella(armar()) == rapido, nombre


@pytest.mark.spec("EXP-004")
def test_distancia_con_tope_exacta_hasta_el_tope():
    rnd = random.Random(7)
    for _ in range(40):
        nx, ny = rnd.randint(1, 40), rnd.randint(1, 40)
        M = [bytearray(1 if rnd.random() < 0.08 else 0 for _ in range(nx)) for _ in range(ny)]
        tope = rnd.choice([1.5, 3, 6])
        a, b = tc.edt(M, nx, ny, 1), tc.edt(M, nx, ny, 1, tope)
        for fa, fb in zip(a, b):
            for x, y in zip(fa, fb):
                if x <= tope * tope:
                    assert y == pytest.approx(x)
                else:
                    assert y > tope * tope


@pytest.mark.spec("EXP-004")
def test_los_3mf_comprimen_rapido():
    sueltos = []
    for f in glob.glob(os.path.join(MOTOR, "*.py")):
        for linea in open(f, encoding="utf-8"):
            if "ZIP_DEFLATED" in linea and "ZipFile(" in linea and "compresslevel=1" not in linea:
                sueltos.append(os.path.basename(f))
    assert not sueltos, sueltos
