# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Tipos con miniatura en cada generador (WEB-018)."""
import json

import pytest

from web_helpers import READY_MS

# página, estado, galería, botón a tocar, selector (o None si los botones son el control)
CASOS = [
    ("macetas.html", "__eden", "tipos-maceta", "tipos-maceta-OLAS", "#design", "OLAS"),
    ("mate.html", "__mate", "tipos-mate", "tipos-mate-imperial_torpedo", "#tipo", "imperial_torpedo"),
    ("medallas.html", "__medallas", "tipos-medalla", "tipos-medalla-estrella", "#modelo", "estrella"),
    ("chapita.html", "__chapita", "formas", "forma-gato", None, "gato"),
    ("trofeo.html", "__trofeo", "figuras", "figura-copa", None, "copa"),
]


@pytest.mark.spec("WEB-018")
@pytest.mark.parametrize("pagina,estado,gal,boton,select,valor", CASOS, ids=[c[0] for c in CASOS])
def test_tipos_con_miniatura(browser, base_url, pagina, estado, gal, boton, select, valor):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    listo = "(e) => window[e] && window[e].builds >= %d && !window[e].busy"
    pg.wait_for_function(listo % 1, arg=estado, timeout=READY_MS)
    g = pg.locator("[data-testid=%s]" % gal)
    n = g.locator(".tipo").count()
    if select:
        assert n == pg.eval_on_selector(select, "s => s.options.length")
    assert n >= 4
    # todas las miniaturas cargan (se bajan aunque sean lazy)
    pg.evaluate("(t) => document.querySelectorAll(`[data-testid=${t}] img`).forEach(i => i.loading = 'eager')", gal)
    pg.wait_for_function("(t) => [...document.querySelectorAll(`[data-testid=${t}] img`)].every(i => i.complete && i.naturalWidth === 240)",
                         arg=gal, timeout=30000)
    b0 = pg.evaluate("(e) => window[e].builds", estado)
    pg.locator("[data-testid=%s]" % boton).click()
    pg.wait_for_function(listo % (b0 + 1), arg=estado, timeout=READY_MS)
    assert pg.locator("[data-testid=%s]" % boton).get_attribute("aria-pressed") == "true"
    assert g.locator('.tipo[aria-pressed="true"]').count() == 1
    if select:
        assert pg.eval_on_selector(select, "s => s.value") == valor
        # el selector manda: cambiarlo marca la miniatura
        otro = pg.eval_on_selector(select, "(s, v) => [...s.options].map(o => o.value).find(x => x !== v)", valor)
        pg.eval_on_selector(select, "(s, v) => { s.value = v; s.dispatchEvent(new Event('change', { bubbles: true })); }", otro)
        pg.wait_for_function("([t, v]) => document.querySelector(`[data-testid=${t}-${v}]`).getAttribute('aria-pressed') === 'true'",
                             arg=[gal, otro], timeout=5000)
    assert not errores, errores
    ctx.close()
