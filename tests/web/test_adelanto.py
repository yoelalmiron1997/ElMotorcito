# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""El 3MF adelantado en todos los generadores con motor en el navegador (EXP-005)."""
import json
import time

import pytest

from web_helpers import READY_MS

PAGINAS = [("macetas.html", "__eden"), ("banda.html", "__banda"), ("chapita.html", "__chapita"),
           ("llaveros.html", "__llaveros"), ("mate.html", "__mate"), ("medallas.html", "__medallas"),
           ("sopa.html", "__sopa"), ("trofeo.html", "__trofeo")]


@pytest.mark.spec("EXP-005")
@pytest.mark.parametrize("pagina,estado", PAGINAS, ids=[p for p, _ in PAGINAS])
def test_3mf_adelantado_en_cada_generador(browser, base_url, pagina, estado):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s; window.__EDEN_ADELANTO = true;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    pg.wait_for_function("(e) => window[e] && window[e].builds >= 1 && !window[e].busy && window[e].summary && window[e].summary.valid",
                         arg=estado, timeout=READY_MS)
    pg.wait_for_function("window.__exportador && window.__exportador.info.hechos >= 1", timeout=READY_MS)
    t0 = time.time()
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator("[data-testid=btn-3mf]").click()
    assert dl.value.suggested_filename.endswith((".3mf", ".zip")), dl.value.suggested_filename
    dt = time.time() - t0
    assert pg.evaluate("window.__exportador.info.usados") == 1     # salió el archivo adelantado
    assert dt < 4.0, dt          # margen para runners lentos (armarlo de cero tarda bastante más)
    assert not errores, errores
    ctx.close()
