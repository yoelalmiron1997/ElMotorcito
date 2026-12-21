# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Una mano en el celular y vista 3D que falla, en todos los generadores (rediseño, etapa 4)."""
import pytest

from web_helpers import READY_MS

PAGINAS = ["logo.html", "rodillo.html", "llaveros.html", "mate.html", "macetas.html", "topper.html", "chapita.html",
           "trofeo.html", "medallas.html", "banda.html", "sopa.html"]

CHICOS = """() => [...document.querySelectorAll('main button, main select, main summary, main [role=radio], header a.brand, header button,'
  + 'main input[type=text], main input[type=number], main input[type=email], main input[type=search]')]
  .filter((e) => e.offsetParent && !e.closest('.cubo, dialog:not([open]), p, li, footer') && e.getBoundingClientRect().height > 0
    && e.getBoundingClientRect().height < 43.5)
  .map((e) => (e.dataset.testid || e.id || e.textContent.trim().slice(0, 16)) + ': ' + Math.round(e.getBoundingClientRect().height))"""


@pytest.mark.spec("WEB-028")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_objetivos_de_44_px_y_sin_desborde_a_360(browser, base_url, pagina):
    ctx = browser.new_context(viewport={"width": 360, "height": 740}, has_touch=True, is_mobile=True)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'};")
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    pg.wait_for_selector("[data-testid=visor] canvas", timeout=READY_MS)
    # con la pieza armada: también la tabla de diseños y las placas que llegan con el resultado
    pg.wait_for_function("""() => { const s = window.__logo || window.__llaveros || window.__mate || window.__eden || window.__topper
      || window.__chapita || window.__trofeo || window.__medallas || window.__banda || window.__sopa || window.__rodillo;
      return s && s.summary && !s.busy; }""", timeout=READY_MS)
    pg.wait_for_timeout(500)
    assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"), pagina
    chicos = pg.evaluate(CHICOS)
    assert not chicos, chicos
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-025")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_sin_webgl_cada_generador_avisa_y_deja_reintentar(browser, base_url, pagina):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'}; window.__EDEN_SIN_WEBGL = true;")
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    falla = pg.locator("[data-testid=visor-falla]")
    if pagina == "logo.html":                       # el logo sigue en 2D sola; el aviso está en la vista 3D
        pg.wait_for_function("window.__logo && window.__logo.builds >= 1", timeout=READY_MS)
        pg.locator("[data-testid=ver-3d]").click()
    falla.wait_for(state="visible", timeout=READY_MS)
    assert "No pudimos abrir la vista 3D" in falla.inner_text()
    pg.locator("[data-testid=visor-reintentar]").click()
    assert falla.is_visible() and pg.locator("[data-testid=visor] canvas").count() == 1
    assert not errores, errores
    ctx.close()
