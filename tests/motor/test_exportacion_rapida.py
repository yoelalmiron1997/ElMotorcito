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


def _edt_fuerza_bruta(M, nx, ny, objetivo):
    pts = [(i, j) for j in range(ny) for i in range(nx) if M[j][i] == objetivo]
    return [[min(((i - a) ** 2 + (j - b) ** 2 for a, b in pts), default=None) for i in range(nx)]
            for j in range(ny)]


def _componentes_relleno(M, nx, ny):
    """El relleno de siempre (pila, 8 vecinos), para comparar."""
    L = [[0] * nx for _ in range(ny)]
    n, tam = 0, [0]
    for j in range(ny):
        for i in range(nx):
            if M[j][i] and not L[j][i]:
                n += 1
                c, pila = 0, [(i, j)]
                L[j][i] = n
                while pila:
                    a, b = pila.pop()
                    c += 1
                    for bb in (b - 1, b, b + 1):
                        for aa in (a - 1, a, a + 1):
                            if 0 <= aa < nx and 0 <= bb < ny and M[bb][aa] and not L[bb][aa]:
                                L[bb][aa] = n
                                pila.append((aa, bb))
                tam.append(c)
    return L, n, tam


@pytest.mark.spec("EXP-004")
def test_distancia_y_regiones_exactas():
    """La distancia (por filas, con tramos) y las regiones (por tramos) dan lo mismo que el
    cálculo directo, en grillas al azar de varias densidades y como bytearray o lista."""
    rnd = random.Random(7)
    for caso in range(60):
        nx, ny = rnd.randint(1, 40), rnd.randint(1, 30)
        p = rnd.choice((0.0, 0.02, 0.1, 0.4, 0.8, 1.0))
        M = [bytearray(1 if rnd.random() < p else 0 for _ in range(nx)) for _ in range(ny)]
        if caso % 2:
            M = [list(f) for f in M]
        for obj in (1, 0):
            D = tc.edt(M, nx, ny, obj)
            B = _edt_fuerza_bruta(M, nx, ny, obj)
            for j in range(ny):
                for i in range(nx):
                    assert (D[j][i] >= 1e19) if B[j][i] is None else D[j][i] == B[j][i]
        assert tc.componentes(M, nx, ny) == _componentes_relleno(M, nx, ny)


def _huecos_relleno(M, nx, ny):
    """El relleno de siempre desde el borde (4 vecinos), para comparar."""
    afuera = [bytearray(nx) for _ in range(ny)]
    pila = [(i, j) for i in range(nx) for j in (0, ny - 1)] + [(i, j) for j in range(ny) for i in (0, nx - 1)]
    while pila:
        i, j = pila.pop()
        if afuera[j][i] or M[j][i]:
            continue
        afuera[j][i] = 1
        pila += [(a, b) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < nx and 0 <= b < ny]
    for j in range(ny):
        for i in range(nx):
            if not afuera[j][i]:
                M[j][i] = 1


@pytest.mark.spec("EXP-004")
def test_huecos_del_llavero_exactos():
    rnd = random.Random(11)
    for _ in range(200):
        nx, ny = rnd.randint(1, 30), rnd.randint(1, 30)
        p = rnd.choice((0.1, 0.3, 0.5, 0.7, 0.9))
        M = [bytearray(rnd.choice((1, 2)) if rnd.random() < p else 0 for _ in range(nx)) for _ in range(ny)]
        A, B = [bytearray(f) for f in M], [bytearray(f) for f in M]
        _huecos_relleno(A, nx, ny)
        llavero_core._rellenar_huecos(B, nx, ny)
        assert [bytes(1 if x else 0 for x in f) for f in A] == [bytes(1 if x else 0 for x in f) for f in B]


class _G:
    def __init__(self, nx, ny):
        self.nx, self.ny = nx, ny


def _afuera_relleno(M, nx, ny):
    A = [bytearray(nx) for _ in range(ny)]
    pila = [(i, j) for i in range(nx) for j in (0, ny - 1)] + [(i, j) for j in range(ny) for i in (0, nx - 1)]
    while pila:
        i, j = pila.pop()
        if A[j][i] or M[j][i]:
            continue
        A[j][i] = 1
        pila += [(a, b) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < nx and 0 <= b < ny]
    return A


@pytest.mark.spec("EXP-004")
def test_fondo_de_afuera_exacto():
    rnd = random.Random(19)
    for caso in range(200):
        nx, ny = rnd.randint(1, 30), rnd.randint(1, 30)
        p = rnd.choice((0.1, 0.3, 0.5, 0.7, 0.9))
        M = [bytearray(rnd.choice((1, 2)) if rnd.random() < p else 0 for _ in range(nx)) for _ in range(ny)]
        if caso % 2:
            M = [list(f) for f in M]
        assert tc.afuera(M, _G(nx, ny)) == _afuera_relleno(M, nx, ny)


def _sin_fecha(data):
    import io, re, zipfile
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return data
    return b"".join(_sin_fecha(z.read(n)) if n.endswith((".3mf", ".zip")) else
                    re.sub(rb'<metadata name="CreationDate">[^<]*</metadata>', b"", z.read(n))
                    for n in sorted(z.namelist()))


@pytest.mark.spec("EXP-007")
def test_lo_armado_se_reutiliza_con_el_mismo_archivo(monkeypatch):
    """El 3MF y después cada STL (y el número) usan la pieza ya armada: mismos bytes que
    armándola de cero cada vez, y el STL que sigue al 3MF sale al toque."""
    import time
    import topper_web
    o = {"estilo": "ams", "numero": {"activo": True, "numero": "7"}}
    seq = [("3mf", None), ("stl", "TOPPER"), ("stl", "LETRAS"), ("3mf", None)]

    def correr():
        out = []
        for k, p in seq:
            t = time.time()
            r = topper_web.export_3mf(dict(o)) if k == "3mf" else topper_web.export_stl(dict(o), p)
            out.append((_sin_fecha(r[1]), time.time() - t))
        return out

    con = correr()
    monkeypatch.setattr(tc, "construir", tc.construir.__wrapped__)
    monkeypatch.setattr(tc, "construir_numero", tc.construir_numero.__wrapped__)
    sin = correr()
    assert [a for a, _ in con] == [a for a, _ in sin]
    assert con[1][1] < sin[1][1] / 5                 # el STL después del 3MF no se vuelve a armar


@pytest.mark.spec("EXP-007")
def test_cada_generador_guarda_lo_armado():
    import banda_web, chapita_web, eden_web, llavero_web, medalla_web, topper_web, trofeo_web  # noqa: F401
    import banda_core, chapita_core, eden_core, llavero_core, medalla_core, trofeo_core
    for f in (tc.construir, tc.construir_numero, llavero_core.construir, trofeo_core.construir,
              chapita_core.construir, banda_core.construir, medalla_core.construir, eden_core.build_pot):
        assert getattr(f, "_recordada", False), f
