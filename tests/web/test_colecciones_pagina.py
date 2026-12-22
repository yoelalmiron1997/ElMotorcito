# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Mis Colecciones (colecciones.html): KPIs reales, filtros por 9 herramientas, orden, búsqueda,
estados sin-cuentas/visitante/free/ex-Pro/pro/vacio/error, borrado en 2 toques, apertura real
<h>.html?diseno=1, i18n y ergonomía móvil/escritorio (PLN-004)."""
import json

import pytest

from web_helpers import READY_MS

T = "[data-testid=%s]"

DISENOS_DEMO = [
    {
        "id": 101,
        "herramienta": "llaveros",
        "nombre": "Pedido Lucas y Sofía",
        "datos": {"c": {"nombres": "Lucas x3\nSofia x2"}, "x": {}},
        "miniatura": "",
        "creado": "2026-12-20T15:00:00Z",
    },
    {
        "id": 102,
        "herramienta": "mate",
        "nombre": "Mate Imperial",
        "datos": {"deco_txt": "El Motorcito"},
        "miniatura": "",
        "creado": "2026-12-19T12:00:00Z",
    },
]


def abrir(browser, base_url, mock, ancho=1280, alto=800):
    ctx = browser.new_context(viewport={"width": ancho, "height": alto})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps(mock))
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "colecciones.html")
    pg.wait_for_selector(T % "col-page-root")
    return ctx, pg, errores


@pytest.mark.spec("PLN-004")
@pytest.mark.parametrize("role,esperado", [
    ("sin-cuentas", "col-sin-cuentas"),
    ("visitante", "col-visitante"),
    ("usuario", "col-free"),
])
def test_estados_sin_coleccion(browser, base_url, role, esperado):
    ctx, pg, errores = abrir(browser, base_url, {"role": role, "disenos": []})
    pg.wait_for_selector(f"{T % esperado}:not([hidden])")
    assert not pg.locator(T % "col-page-lista").is_visible()
    if role == "visitante":
        pg.locator("[data-testid=col-visitante] [data-abrir-modal=planes]").click()
        pg.wait_for_selector("[data-testid=modal-planes][open]")
        pg.keyboard.press("Escape")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-004")
def test_ex_pro_ve_y_borra_en_dos_toques(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {
        "role": "usuario",
        "descargas": {"llaveros": 2, "mate": 1},
        "disenos": list(DISENOS_DEMO),
    })
    pg.wait_for_selector(f"{T % 'col-banner-pro'}:not([hidden])")
    assert "2 / 45" in pg.locator(T % "col-kpi-guardados").inner_text()
    assert "2 / 9" in pg.locator(T % "col-kpi-herramientas").inner_text()
    assert "3" in pg.locator(T % "col-kpi-descargas").inner_text()

    # 1er toque: pide confirmación, no borra todavía
    btn_borrar = pg.locator(T % "col-page-borrar-101")
    btn_borrar.click()
    assert "Seguro" in btn_borrar.inner_text()
    assert pg.locator(T % "col-page-item-101").is_visible()

    # 2do toque: borra y muestra toast
    btn_borrar.click()
    pg.wait_for_selector(f"{T % 'toast'}:not([hidden])")
    assert "borrado" in pg.locator(T % "toast").inner_text().lower()
    assert not pg.locator(T % "col-page-item-101").count()
    assert "1 / 45" in pg.locator(T % "col-kpi-guardados").inner_text()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-004")
def test_pro_kpis_filtros_orden_busqueda_error_y_rail(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {
        "role": "pro",
        "fallar": "disenos",
        "disenos": list(DISENOS_DEMO),
    })
    # Error de red y reintento (incluye cambio de idioma sin perder el estado de error)
    pg.wait_for_selector(f"{T % 'col-page-error'}:not([hidden])")
    assert "No pudimos cargar tus diseños" in pg.locator("#col-error-msg").inner_text()
    pg.evaluate("import('./i18n.js').then(m => m.setLang('en'))")
    pg.wait_for_function("document.querySelector('#col-error-msg').textContent.includes(\"We couldn't load your designs\")")
    assert not pg.locator(T % "col-page-error").evaluate("el => el.hidden")
    assert pg.locator("#col-principal").evaluate("el => el.hidden")
    pg.evaluate("import('./i18n.js').then(m => m.setLang('es'))")
    pg.wait_for_function("document.querySelector('#col-error-msg').textContent.includes('No pudimos cargar tus diseños')")

    pg.evaluate("window.__EDEN_AUTH_MOCK.fallar = null;")
    pg.locator(T % "col-reintentar").click()
    pg.wait_for_selector(T % "col-page-item-101")

    # 3 KPIs reales y 9 filtros de herramientas (sin logo)
    assert "2 / 45" in pg.locator(T % "col-kpi-guardados").inner_text()
    assert "2 / 9" in pg.locator(T % "col-kpi-herramientas").inner_text()
    assert "Ilimitadas" in pg.locator(T % "col-kpi-descargas").inner_text()
    assert pg.locator("#col-filtros [data-filtro]").count() == 10  # Todas + 9 herramientas
    assert pg.locator(T % "col-page-filtro-logo").count() == 0

    # Filtro por herramienta
    pg.locator(T % "col-page-filtro-mate").click()
    assert pg.locator(T % "col-page-item-102").is_visible()
    assert pg.locator(T % "col-page-item-101").count() == 0
    pg.locator(T % "col-page-filtro-todos").click()
    assert pg.locator(T % "col-page-item-101").is_visible()

    # Orden A-Z
    pg.locator(T % "col-page-orden").select_option("az")
    ids = pg.evaluate("[...document.querySelectorAll('#col-lista > li')].map(el => el.dataset.id)")
    assert ids == ["102", "101"], ids  # Mate Imperial antes que Pedido Lucas y Sofía

    # Búsqueda desde el topbar
    pg.locator(T % "buscar").fill("Lucas")
    assert pg.locator(T % "col-page-item-101").is_visible()
    assert pg.locator(T % "col-page-item-102").count() == 0

    # Búsqueda sin resultados -> limpiar
    pg.locator(T % "buscar").fill("inexistente-xyz")
    pg.wait_for_selector(f"{T % 'col-page-vacia'}:not([hidden])")
    pg.locator("#col-limpiar-filtro").click()
    assert pg.locator(T % "col-page-item-101").is_visible()

    # Rail derecho: cupo por herramienta + feedback
    assert "Sin límite" in pg.locator("#col-cupo-lista").inner_text()
    pg.locator("#col-btn-feedback").click()
    pg.wait_for_selector("[data-testid=feedback][open]")
    pg.keyboard.press("Escape")

    # Cambio de idioma (i18n ES/EN) incluyendo copyright del pie
    pie_es = pg.locator("footer").inner_text()
    assert "© 2026 El Motorcito — Yoel Almirón" in pie_es
    assert "home.copy" not in pie_es
    pg.evaluate("import('./i18n.js').then(m => m.setLang('en'))")
    pg.wait_for_function("document.querySelector('[data-testid=col-page-root] h1').textContent.includes('My Collections')")
    assert "Unlimited" in pg.locator(T % "col-kpi-descargas").inner_text()
    pie_en = pg.locator("footer").inner_text()
    assert "© 2026 El Motorcito — Yoel Almirón" in pie_en
    assert "All rights reserved" in pie_en
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-004")
def test_abrir_diseno_en_estudio_real_y_deshacer(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {
        "role": "pro",
        "disenos": [DISENOS_DEMO[0]],
    })
    pg.wait_for_selector(T % "col-page-abrir-101")
    pg.locator(T % "col-page-abrir-101").click()
    pg.wait_for_url("**/llaveros.html*")
    pg.wait_for_function(
        "() => document.querySelector('[data-testid=inp-nombres]')?.value === 'Lucas x3\\nSofia x2'"
        " && window.__llaveros && window.__llaveros.summary?.total === 5 && !window.__llaveros.busy",
        timeout=READY_MS,
    )
    assert "?diseno=1" not in pg.url
    assert pg.evaluate("window.__llaveros.summary.total") == 5
    pg.wait_for_function("() => window.__historial && window.__historial.pasos >= 2 && window.__historial.posicion === window.__historial.pasos - 1", timeout=READY_MS)
    pg.wait_for_timeout(400)
    n = pg.evaluate("window.__llaveros.builds")
    pg.keyboard.press("Control+z")
    pg.wait_for_function("(n) => window.__llaveros.builds > n && !window.__llaveros.busy", arg=n, timeout=READY_MS)
    assert pg.locator(T % "inp-nombres").input_value() != "Lucas x3\nSofia x2"
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-004")
def test_responsive_sin_desborde_y_controles_tactiles_44px(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {
        "role": "pro",
        "disenos": list(DISENOS_DEMO),
    }, ancho=390, alto=844)
    pg.wait_for_selector(T % "col-page-item-101")

    for ancho, alto in ((390, 844), (768, 1024), (1280, 800)):
        pg.set_viewport_size({"width": ancho, "height": alto})
        pg.wait_for_timeout(100)
        ok = pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        assert ok, (ancho, alto, "overflow horizontal")

    # En 390x844 todos los controles interactivos visibles dentro de main y shell-bottom miden >= 44px de alto
    pg.set_viewport_size({"width": 390, "height": 844})
    chicos = pg.evaluate("""() => {
      const malos = [];
      for (const el of document.querySelectorAll('main a, main button, main input, main select, #shell-bottom a, #shell-bottom button')) {
        if (el.closest('[hidden]') || el.offsetParent === null) continue;
        const r = el.getBoundingClientRect();
        if (r.height < 43.5) malos.push(el.tagName + ':' + (el.dataset.testid || el.id || el.textContent.trim().slice(0, 20)) + '=' + Math.round(r.height));
      }
      return malos;
    }""")
    assert not chicos, ("controles < 44px en 390x844", chicos)
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-004")
def test_topbar_ingresar_y_pie_ayuda_44px_en_movil(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "visitante", "disenos": []}, ancho=390, alto=844)
    pg.wait_for_selector(f"{T % 'btn-ingresar'}")
    for sel, nombre in ((T % "btn-ingresar", "btn-ingresar"), ('footer [data-abrir-modal="ayuda"]', "footer-ayuda")):
        box = pg.locator(sel).bounding_box()
        assert box is not None, nombre
        assert box["width"] >= 43.5 and box["height"] >= 43.5, (nombre, box)
    assert not errores, errores
    ctx.close()
