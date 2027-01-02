# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Política de privacidad y términos, enlazados desde la home, los generadores y el ingreso (IDV-020)."""
import pytest

T = "[data-testid=%s]"


def abrir(browser, base_url, ruta, ancho=1280, alto=900, rol="visitante"):
    ctx = browser.new_context(viewport={"width": ancho, "height": alto})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: '%s'};" % rol)
    pg = ctx.new_page()
    pg.errores = []
    pg.on("pageerror", lambda e: pg.errores.append(str(e)))
    pg.goto(base_url + ruta)
    return ctx, pg


@pytest.mark.spec("IDV-020")
@pytest.mark.parametrize("ruta,testid,debe", [
    ("privacidad.html", "privacidad", ["Política de privacidad", "Google nos comparte tu nombre, tu mail y tu foto",
                                       "No vendemos", "Supabase", "Cloudflare Turnstile", "Ley N° 25.326",
                                       "AGENCIA DE ACCESO A LA INFORMACIÓN PÚBLICA", "borrar"]),
    ("terminos.html", "terminos", ["Términos y condiciones", "Licencia", "Antes de imprimir", "República Argentina"]),
])
def test_las_paginas_legales_se_leen(browser, base_url, ruta, testid, debe):
    for ancho, alto in ((1280, 900), (390, 844)):
        ctx, pg = abrir(browser, base_url, ruta, ancho, alto)
        cuerpo = pg.locator(T % testid)
        cuerpo.wait_for()
        texto = cuerpo.inner_text()
        for d in debe:
            assert d in texto, (ruta, d)
        assert "El Motorcito" in pg.title()
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (ruta, ancho)
        assert pg.locator("header.top a.brand").get_attribute("href") == "./"
        assert not pg.errores, pg.errores
        ctx.close()


@pytest.mark.spec("IDV-020")
@pytest.mark.parametrize("ruta", ["", "herramientas.html", "llaveros.html", "topper.html"])
def test_la_home_y_las_demas_paginas_enlazan_privacidad_y_terminos(browser, base_url, ruta):
    """Google pide que la home enlace la política de privacidad, la misma que va en la pantalla de ingreso."""
    ctx, pg = abrir(browser, base_url, ruta)
    priv = pg.locator("footer a[href='privacidad.html']")
    term = pg.locator("footer a[href='terminos.html']")
    priv.first.wait_for(state="attached")
    assert priv.count() >= 1 and term.count() >= 1
    priv.first.scroll_into_view_if_needed()
    assert priv.first.is_visible()
    with pg.expect_navigation():
        priv.first.click()
    assert pg.url.endswith("privacidad.html")
    ctx.close()


@pytest.mark.spec("IDV-020")
def test_el_ingreso_avisa_los_terminos_y_la_privacidad(browser, base_url):
    ctx, pg = abrir(browser, base_url, "herramientas.html")
    pg.locator(T % "btn-ingresar").click()
    nota = pg.locator("dialog[open] [data-testid=login-legal]")
    nota.wait_for()
    assert nota.locator("a[href='terminos.html']").count() == 1
    assert nota.locator("a[href='privacidad.html']").count() == 1
    ctx.close()
