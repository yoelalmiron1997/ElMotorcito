# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Optimizaciones del motor que no pueden cambiar el resultado (PER-005) y arranque de
los generadores (PER-004, la parte que se ve en los archivos)."""
import gc
import math
import os
import random
import re

import pytest

import eden_font
import medir
import topper_core

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(REPO, "web")


def _campo_fuerza_bruta(segs, hw, res, x0, y0, nx, ny):
    return [[hw - min(eden_font._dist_seg(x0 + i * res, y0 + j * res, s) for s in segs) for j in range(ny)]
            for i in range(nx)]


@pytest.mark.spec("PER-005")
@pytest.mark.parametrize("texto", ["Eden3D", "Rocío Ñandú", "TecnoBear 2026", "Il"])
def test_campo_del_texto_igual_al_de_fuerza_bruta(texto):
    cap = 6.0
    segs, width = eden_font.strokes(texto, cap)
    hw = cap * 0.17 / 2.0
    res = max(0.06, min(0.14, hw / 4.0)) * 2          # más grueso: el de fuerza bruta es lento
    pad = hw + 3 * res
    ylo, yhi = eden_font.extents(segs, cap)
    x0, y0 = -width / 2.0 - pad, ylo - pad
    nx = int(math.ceil((width + 2 * pad) / res)) + 1
    ny = int(math.ceil((yhi - ylo + 2 * pad) / res)) + 1
    rapido = eden_font._campo(segs, hw, res, x0, y0, nx, ny)
    lento = _campo_fuerza_bruta(segs, hw, res, x0, y0, nx, ny)
    for i in range(nx):
        for j in range(ny):
            # cerca del trazo (lo que usa el contorno) el valor es exactamente el mismo;
            # lejos alcanza con que diga "afuera"
            if lento[i][j] > -2 * res:
                assert rapido[i][j] == lento[i][j], (i, j)
            else:
                assert rapido[i][j] < 0


@pytest.mark.spec("PER-005")
def test_contorno_espejado_es_el_normal_invertido():
    eden_font._CACHE.clear()
    eden_font._LOOPS.clear()
    normal = eden_font.outlines("Roma", 5.0, mirror=False)[0]
    espejo = eden_font.outlines("Roma", 5.0, mirror=True)[0]
    assert len(eden_font._LOOPS) == 1, "el campo se calcula una sola vez"
    invertir = lambda L: sorted((round(-x, 9), round(y, 9)) for x, y in L)
    assert sorted(sorted((round(x, 9), round(y, 9)) for x, y in ext) for ext, _ in espejo) == \
        sorted(invertir(ext) for ext, _ in normal)


@pytest.mark.spec("PER-005")
def test_pasada_binaria_igual_a_felzenszwalb():
    rnd = random.Random(7)
    INF = 1e20
    for n in (1, 2, 5, 40, 333):
        for _ in range(30):
            es = [rnd.random() < rnd.choice((0.02, 0.2, 0.7)) for _ in range(n)]
            if not any(es):
                assert topper_core._edt1_bin(es, n, INF) == [INF] * n
                continue
            assert topper_core._edt1_bin(es, n, INF) == topper_core._edt1([0.0 if e else INF for e in es], n)


# --- tiempo normalizado (PER-005): ver tests/motor/medir.py ---------------------------------

# Calibración: carga fija de Python puro que NO toca engine/ (si el motor se pone lento, esto no
# se mueve y el rojo no se tapa). Distancia de una grilla de puntos a una lista fija de segmentos.
_SEGS_CAL = [(math.cos(k * 0.37) * 9.0, math.sin(k * 0.53) * 4.0,
              math.cos(k * 0.37 + 1.1) * 9.0, math.sin(k * 0.53 + 0.7) * 4.0) for k in range(48)]


def _dist_cal(px, py, s):
    ax, ay, bx, by = s
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
    dx, dy = px - ax - t * vx, py - ay - t * vy
    return math.sqrt(dx * dx + dy * dy)


def _calibracion(nx=150, ny=90):
    segs = _SEGS_CAL
    return [[min(_dist_cal(-10.0 + i * 0.22, -5.0 + j * 0.2, s) for s in segs) for j in range(ny)]
            for i in range(nx)]


# Lo que tarda _calibracion en la máquina de referencia de CI (s): define esa máquina.
# Origen (PR 7 del diseño ci-mas-rapido, corrida 49034173264): 5 runners ubuntu-24.04, 20
# mediciones de 5 muestras por runner con el motor actual y 20 con el engine/ de 7a8db5b^.
# Cociente armado/calibración: actual p95 2,899 (máx. 2,997), viejo p5 4,773 (mín. 4,721);
# entre runners la mediana del cociente varía 5,6 % (el crudo, el doble). Con 0,39 el actual
# queda en p95 1,13 s (≤ 1,3) y el viejo en p5 1,86 s (≥ 1,6). Se cambia solo con medición nueva.
CAL_REF = 0.39


def _vaciar_caches():
    # _LOOPS no existe en el motor de antes de la optimización (7a8db5b^): con getattr el test
    # corre igual sobre ese motor y se puede mostrar su rojo
    for nombre in ("_CACHE", "_LOOPS", "_PLACE"):
        cache = getattr(eden_font, nombre, None)
        if cache is not None:
            cache.clear()


@pytest.mark.spec("PER-005")
def test_la_maceta_por_defecto_arma_rapido(record_testsuite_property):
    import eden_web
    m = medir.medir(lambda: eden_web.build({}), _calibracion, CAL_REF, veces=5, preparar=_vaciar_caches)
    # al junit, para ver la deriva entre runners (record_property no se escribe con xunit2,
    # el formato por defecto de pytest; las propiedades de la suite sí)
    for clave in ("crudo", "calibracion", "normalizado"):
        record_testsuite_property("PER-005_" + clave, "%.4f" % m[clave])
    assert m["normalizado"] < 1.5, "normalizado %.3f s (crudo %.3f s, calibración %.3f s, referencia %.3f s)" % (
        m["normalizado"], m["crudo"], m["calibracion"], CAL_REF)


@pytest.mark.spec("PER-005")
def test_normalizado_escala_con_la_maquina():
    # misma tarea en la máquina de referencia y en una 1,7 veces más lenta: mismo normalizado
    ref = medir.normalizar([1.3, 1.1, 1.2], [0.31, 0.30, 0.33], cal_ref=0.30)
    lenta = medir.normalizar([2.21, 1.87, 2.04], [0.527, 0.51, 0.56], cal_ref=0.30)
    assert ref[:2] == (1.1, 0.30) and ref[2] == pytest.approx(1.1)
    assert lenta[:2] == (1.87, 0.51) and lenta[2] == pytest.approx(1.1)
    # el motor al doble en la misma máquina da el doble
    assert medir.normalizar([2.2], [0.30], cal_ref=0.30)[2] == pytest.approx(2.2)


@pytest.mark.spec("PER-005")
@pytest.mark.parametrize("cal", [0.099, 0.91, 5.0])
def test_maquina_fuera_de_rango_falla(cal):
    with pytest.raises(medir.MaquinaFueraDeRango, match="máquina fuera de rango"):
        medir.normalizar([1.0], [cal], cal_ref=0.30)


@pytest.mark.spec("PER-005")
@pytest.mark.parametrize("cal", [0.101, 0.89])
def test_maquina_en_el_borde_del_rango_se_acepta(cal):
    assert medir.normalizar([1.0], [cal], cal_ref=0.30)[2] == pytest.approx(0.30 / cal)


@pytest.mark.spec("PER-005")
def test_medir_intercala_y_prepara_fuera_del_tiempo():
    orden, ahora = [], [0.0]
    duracion = {"cal": 0.5, "prep": 7.0, "tarea": 1.0}

    def paso(nombre):
        def f():
            orden.append(nombre)
            ahora[0] += duracion[nombre]
            if nombre != "prep":
                assert not gc.isenabled(), "el gc se apaga durante cada muestra"
        return f

    m = medir.medir(paso("tarea"), paso("cal"), cal_ref=0.25, veces=3, preparar=paso("prep"),
                    reloj=lambda: ahora[0])
    assert orden == ["cal", "prep", "tarea"] * 3
    assert m["tareas"] == [1.0] * 3 and m["calibraciones"] == [0.5] * 3   # la preparación no cuenta
    assert m["normalizado"] == pytest.approx(0.5)
    assert gc.isenabled()


@pytest.mark.spec("PER-004")
def test_el_motor_arranca_desde_el_head():
    paginas = {"macetas": "worker.js", "banda": "banda-worker.js", "chapita": "chapita-worker.js",
               "mate": "mate-worker.js", "sopa": "sopa-worker.js", "topper": "topper-worker.js",
               "trofeo": "trofeo-worker.js"}
    for pag, worker in paginas.items():
        html = open(os.path.join(WEB, pag + ".html"), encoding="utf-8").read()
        head = html.split("</head>")[0]
        assert 'new Worker("%s")' % worker in head, pag
        assert head.index("new Worker") < head.index('type="importmap"'), pag
        js = open(os.path.join(WEB, "app.js" if pag == "macetas" else pag + ".js"), encoding="utf-8").read()
        assert 'tomarWorker("%s")' % worker in js and "new Worker(" not in js, pag
    for pag in ("banda", "chapita", "mate", "sopa", "topper", "trofeo"):
        w = open(os.path.join(WEB, pag + "-worker.js"), encoding="utf-8").read()
        assert "motor-carga.js" in w and "cargarMotor(" in w, pag
        assert not re.search(r"for \(const f of manifest", w), "los archivos se bajan todos a la vez"
