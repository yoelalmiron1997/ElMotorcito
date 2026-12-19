# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Exportar nunca queda clavado (EXP-006): si la base no contesta, el archivo sale igual;
pasado lo estimado el modal cuenta los segundos y ofrece cancelar."""
import json

import pytest

from web_helpers import READY_MS

T = "[data-testid=%s]"


def abrir(browser, base_url, mock, extra=""):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s; %s" % (json.dumps(mock), extra))
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "llaveros.html")
    pg.wait_for_function("window.__llaveros && window.__llaveros.builds >= 1 && !window.__llaveros.busy", timeout=READY_MS)
    return ctx, pg, errores


@pytest.mark.spec("EXP-006")
@pytest.mark.parametrize("colgar", ["cupo", "registrar"])
def test_la_base_colgada_no_traba_la_descarga(browser, base_url, colgar):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "colgar": colgar},
                             "window.__EDEN_ESPERA_BASE_MS = 600;")
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename.endswith(".3mf")
    pg.wait_for_function("document.querySelector('[data-testid=exportando-pct]').textContent === '100 %'")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("EXP-006")
def test_tarda_mas_y_se_puede_cancelar(browser, base_url):
    # estimado muy corto (como si la última vez hubiera tardado medio segundo) y cancelar al segundo
    ctx, pg, errores = abrir(browser, base_url, {"role": "sin-cuentas"},
                             "window.__EDEN_CANCELAR_S = 0.8; try { localStorage.setItem('eden3d:exporta:llaveros:3mf', '0.4'); } catch (e) {}")
    descargas = []
    pg.on("download", lambda d: descargas.append(d))
    pg.locator(T % "btn-3mf").click()
    pg.wait_for_selector(T % "exportando-cancelar" + ":visible", timeout=READY_MS)
    assert "Sigue trabajando" in pg.locator(T % "exportando-msg").inner_text()
    pg.locator(T % "exportando-cancelar").click()
    pg.wait_for_function("!document.querySelector('[data-testid=exportando]').open")
    pg.wait_for_timeout(8000)                       # el motor termina, pero el archivo no baja
    assert descargas == []
    # y se puede volver a exportar
    with pg.expect_download(timeout=READY_MS):
        pg.locator(T % "btn-3mf").click()
    assert not errores, errores
    ctx.close()
