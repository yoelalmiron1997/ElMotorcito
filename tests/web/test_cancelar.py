# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Cancelar una generación en curso (WEB-042)."""
import pytest

from web_helpers import READY_MS

T = "[data-testid=%s]"
CASOS = [("topper", "__topper"), ("mate", "__mate"), ("trofeo", "__trofeo"), ("banda", "__banda")]


@pytest.mark.spec("WEB-042")
@pytest.mark.parametrize("herramienta,estado", CASOS, ids=[c[0] for c in CASOS])
def test_cancelar_corta_y_deja_la_pieza_anterior(browser, base_url, herramienta, estado):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'};")
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + herramienta + ".html")
    W = "window." + estado
    pg.wait_for_function("(w) => window[w] && window[w].builds >= 1 && !window[w].busy", arg=estado, timeout=READY_MS)
    assert pg.locator(T % "cancelar-generacion").is_hidden()          # sin nada en curso, no aparece
    antes = pg.evaluate(W + ".builds")
    sku = pg.evaluate(W + ".summary.sku")
    # un motor que se cuelga: el pedido nunca vuelve (como una pieza muy pesada)
    pg.evaluate("""() => { const m = window.__motorActual, real = m.w;
      m.w = { postMessage() {}, terminate() { real.terminate(); }, addEventListener() {}, removeEventListener() {},
              dispatchEvent() { return true; }, set onmessage(f) {}, set onerror(f) {} }; }""")
    pg.locator("#build").click()
    boton = pg.locator(T % "cancelar-generacion")
    boton.wait_for(state="visible", timeout=10_000)
    assert pg.evaluate(W + ".busy")
    caja = boton.bounding_box()
    assert caja["height"] >= 32
    boton.click()
    pg.wait_for_function("(w) => !window[w].busy", arg=estado, timeout=10_000)
    assert "cancelada" in pg.locator(T % "estado").inner_text().lower()
    assert "err" not in (pg.locator(T % "estado").get_attribute("class") or "")
    assert pg.evaluate(W + ".summary.sku") == sku                    # la pieza anterior sigue
    assert pg.evaluate("window.__motorActual.cancelados") == 1
    # el motor nuevo arranca solo y la próxima generación anda
    pg.locator("#build").click()
    pg.wait_for_function("([w, n]) => window[w].builds > n && !window[w].busy && window[w].summary.valid",
                         arg=[estado, antes], timeout=READY_MS)
    assert pg.locator(T % "cancelar-generacion").is_hidden()
    assert not errores, errores
    ctx.close()
