# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Prueba de humo por navegador (WEB-041): en la batería corre en Chromium (la base de Chrome,
Edge, Brave y Opera) y el job «Navegadores» de la CI la repite en Firefox, Edge y Chrome reales.
Cada generador tiene que cargar el motor, armar la primera pieza y descargar el archivo."""
import json
import os

import pytest

from web_helpers import READY_MS

# en el job de navegadores se corta antes: si no carga en 2 min, que diga por qué y siga con el próximo
ESPERA = int(os.environ.get("NAV_ESPERA_MS", READY_MS))
DIAG = """() => { const s = window.__logo || window.__llaveros || window.__mate || window.__eden || window.__topper
  || window.__chapita || window.__trofeo || window.__medallas || window.__banda || window.__sopa || {};
  const c = document.querySelector('[data-testid=carga]');
  return { ready: s.ready, busy: s.busy, builds: s.builds, errores: s.errors, paso: c && c.dataset.paso,
    estado: (document.querySelector('[data-testid=estado]') || {}).textContent,
    canvas: !!document.querySelector('[data-testid=visor] canvas'), wasm: typeof WebAssembly,
    webgl: (() => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch (e) { return String(e); } })(),
    ua: navigator.userAgent }; }"""


def esperar(pg, fn, que, **kw):
    try:
        if fn.startswith("["):
            pg.wait_for_selector(fn, timeout=ESPERA)
        else:
            pg.wait_for_function(fn, timeout=ESPERA, **kw)
    except Exception as e:                                   # el diagnóstico va en el error
        raise AssertionError("%s: %s\nestado: %s\nconsola: %s\nerrores: %s" % (
            que, str(e).splitlines()[0], pg.evaluate(DIAG), pg.consola[-25:], pg.errores)) from None

GENERADORES = ["logo", "llaveros", "mate", "macetas", "topper", "chapita", "trofeo", "medallas", "banda", "sopa"]
LISTO = """() => { const s = window.__logo || window.__llaveros || window.__mate || window.__eden || window.__topper
  || window.__chapita || window.__trofeo || window.__medallas || window.__banda || window.__sopa;
  return !!(s && s.summary && !s.busy); }"""


def abrir(browser, base_url, ruta):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860}, accept_downloads=True)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    pg.errores, pg.consola = [], []
    pg.on("pageerror", lambda e: pg.errores.append(str(e)))
    pg.on("console", lambda m: pg.consola.append("%s: %s" % (m.type, m.text[:300])))
    pg.goto(base_url + ruta)
    return ctx, pg


@pytest.mark.spec("WEB-041")
@pytest.mark.parametrize("herramienta", GENERADORES)
def test_el_generador_carga_arma_y_descarga(browser, base_url, herramienta):
    ctx, pg = abrir(browser, base_url, herramienta + ".html")
    esperar(pg, LISTO, "el motor no llegó a la primera pieza")
    # la vista 3D: con WebGL se ve; sin WebGL (placa de video o aceleración apagada) avisa y se descarga igual
    webgl = pg.evaluate("(() => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch (e) { return false; } })()")
    if herramienta == "logo":
        pg.locator("[data-testid=ver-3d]").click()
    if webgl:
        esperar(pg, "[data-testid=visor] canvas", "sin visor 3D")
    else:
        esperar(pg, "[data-testid=visor-falla]", "sin WebGL y sin aviso")
        assert "aceleración por hardware" in pg.locator("[data-testid=visor-falla]").inner_text()
    assert not pg.locator("[data-testid=motor-no-carga]").is_visible()
    if herramienta == "logo":                       # editor guiado: las descargas están en el paso 3
        pg.locator("[data-testid=paso-descarga]").click()
    boton = pg.locator("[data-testid=btn-3mf]")
    if not boton.count() or not boton.first.is_visible():
        boton = pg.locator("[data-testid=btn-stl]")
    pg.wait_for_function("(b) => b && !b.disabled", arg=boton.first.element_handle(), timeout=READY_MS)
    with pg.expect_download(timeout=READY_MS) as d:
        boton.first.click()
    nombre = d.value.suggested_filename
    assert nombre.endswith((".3mf", ".stl", ".zip")), nombre
    assert d.value.path() and open(d.value.path(), "rb").read(4)
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-041")
@pytest.mark.parametrize("ruta,listo", [("", "[data-testid=inicio-titulo]"), ("herramientas.html", "[data-testid=card-logo]"),
                                         ("colecciones.html", "[data-testid=nav-colecciones]"),
                                         ("makes.html", "[data-testid=nav-makes]"),
                                         ("taller.html", "() => [...document.querySelectorAll('canvas, [data-testid=visor-falla]')]"
                                                         ".some((e) => e.offsetParent !== null)")])
def test_las_paginas_abren_sin_errores(browser, base_url, ruta, listo):
    ctx, pg = abrir(browser, base_url, ruta)
    if listo.startswith("()"):
        pg.wait_for_function(listo, timeout=60_000)
    else:
        pg.wait_for_selector(listo, timeout=60_000)
    pg.wait_for_timeout(800)
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-041")
def test_si_el_navegador_bloquea_el_motor_lo_dice(browser, base_url):
    """Sin WebAssembly (Edge con «seguridad mejorada», por ejemplo) no se queda cargando: avisa qué revisar."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'}; window.WebAssembly = undefined;")
    pg = ctx.new_page()
    pg.goto(base_url + "mate.html")
    aviso = pg.locator("[data-testid=motor-no-carga]")
    aviso.wait_for(timeout=30_000)
    assert "WebAssembly" in pg.locator(".carga-titulo").inner_text()
    assert "Edge" in aviso.inner_text() and pg.locator("[data-testid=motor-reintentar]").is_visible()
    ctx.close()


@pytest.mark.spec("WEB-041")
def test_si_tarda_mucho_ofrece_reintentar(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'}; window.__CARGA_LENTA_MS = 1500;")
    ctx.route("**/pyodide.asm.wasm", lambda r: None)            # nunca responde: Python no termina de cargar
    pg = ctx.new_page()
    pg.goto(base_url + "topper.html")
    pg.locator("[data-testid=motor-no-carga]").wait_for(timeout=30_000)
    assert "más de lo normal" in pg.locator("[data-testid=motor-no-carga]").inner_text()
    with pg.expect_navigation():
        pg.locator("[data-testid=motor-reintentar]").click()
    ctx.close()
