# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Compartir un diseño por WhatsApp: foto + link que abre el mismo diseño (WEB-043)."""
from urllib.parse import parse_qs, urlparse

import pytest

from web_helpers import READY_MS

T = "[data-testid=%s]"
SIN_SHARE = "window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'}; Object.defineProperty(navigator, 'share', {value: undefined});"


def abrir(browser, base_url, ruta, init=SIN_SHARE):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script(init)
    pg = ctx.new_page()
    pg.errores = []
    pg.on("pageerror", lambda e: pg.errores.append(str(e)))
    pg.goto(base_url + ruta)
    return ctx, pg


def listo(pg, st, n=0):
    pg.wait_for_function("([w, n]) => window[w] && window[w].builds > n && !window[w].busy", arg=[st, n], timeout=READY_MS)


@pytest.mark.spec("WEB-043")
def test_el_link_abre_el_mismo_diseno(browser, base_url):
    ctx, pg = abrir(browser, base_url, "topper.html")
    listo(pg, "__topper")
    b = pg.evaluate("window.__topper.builds")
    pg.locator("#linea-3").fill("Sofi")
    pg.locator("#linea-3").dispatch_event("change")
    listo(pg, "__topper", b)
    pg.wait_for_timeout(400)                       # el historial registra el modelo nuevo
    pg.locator(T % "btn-compartir").click()
    dlg = pg.locator(T % "compartir-dialogo")
    dlg.wait_for()
    link = pg.locator(T % "compartir-link").input_value()
    assert "/topper.html#d=z" in link and len(link) < 7000
    assert pg.locator(T % "compartir-foto").get_attribute("src").startswith("data:image/jpeg")
    wa = pg.locator(T % "compartir-whatsapp").get_attribute("href")
    assert wa.startswith("https://wa.me/?text=")
    assert link in parse_qs(urlparse(wa).query)["text"][0]
    with pg.expect_download() as d:
        pg.locator(T % "compartir-bajar").click()
    assert d.value.suggested_filename.endswith(".jpg")
    ctx.close()
    # quien recibe el link ve el mismo diseño, y el link queda limpio
    ctx, pg = abrir(browser, base_url, link.split("/", 3)[3])
    pg.wait_for_function("document.querySelector('#linea-3') && document.querySelector('#linea-3').value === 'Sofi'"
                         " && window.__topper.builds >= 2 && !window.__topper.busy", timeout=READY_MS)
    assert "Sofi" in pg.evaluate("JSON.stringify(window.__topper.summary.lineas)")
    assert "#d=" not in pg.url
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-043")
def test_en_el_celular_usa_el_menu_de_compartir(browser, base_url):
    init = ("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'}; window.__compartido = null;"
            "navigator.canShare = (d) => !!(d && d.files && d.files.length);"
            "navigator.share = async (d) => { window.__compartido = { n: d.files.length, tipo: d.files[0].type, texto: d.text }; };")
    ctx, pg = abrir(browser, base_url, "mate.html", init)
    listo(pg, "__mate")
    pg.wait_for_function("!document.querySelector('[data-testid=btn-compartir]').disabled", timeout=10_000)
    pg.locator(T % "btn-compartir").click()
    pg.wait_for_function("window.__compartido", timeout=10_000)
    c = pg.evaluate("window.__compartido")
    assert c["n"] == 1 and c["tipo"] == "image/jpeg" and "/mate.html#d=" in c["texto"] and "El Motorcito" in c["texto"]
    assert pg.locator(T % "compartir-dialogo").count() == 0
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-043")
def test_un_link_roto_no_rompe_la_pagina(browser, base_url):
    ctx, pg = abrir(browser, base_url, "trofeo.html#d=zNOESUNDISENO")
    listo(pg, "__trofeo")
    assert "#d=" not in pg.url
    assert not pg.errores, pg.errores
    ctx.close()
