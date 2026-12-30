# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Home de presentación (index.html) antes del catálogo (WEB-040)."""
import json

import pytest

T = "[data-testid=%s]"


def abrir(browser, base_url, ruta="", ancho=1366, alto=900, idioma="es"):
    ctx = browser.new_context(viewport={"width": ancho, "height": alto}, reduced_motion="reduce")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s; try { localStorage.setItem('tb-idioma', '%s'); } catch (e) {}"
                        % (json.dumps({"role": "visitante"}), idioma))
    pg = ctx.new_page()
    pg.errores, pg.pedidos = [], []
    pg.on("console", lambda m: pg.errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: pg.errores.append(str(e)))
    pg.on("request", lambda r: pg.pedidos.append(r.url))
    pg.goto(base_url + ruta)
    return ctx, pg


@pytest.mark.spec("WEB-040")
def test_home_explica_y_lleva_al_catalogo(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    pg.wait_for_selector(T % "inicio-titulo")
    assert "sin saber modelar" in pg.locator(T % "inicio-titulo").inner_text()
    for i in (1, 2, 3):
        assert pg.locator(T % f"paso-{i}").is_visible()
        assert pg.locator(T % f"paso-{i}" + " h3").inner_text().strip()
    for k in ("imprimible", "navegador", "gratis"):
        assert pg.locator(T % f"razon-{k}").is_visible()
    n = pg.evaluate("import('./herramientas.js').then((m) => m.HERRAMIENTAS.length)")
    assert pg.locator(T % "inicio-contador").inner_text() == str(n)
    assert pg.locator(T % "inicio-cta").get_attribute("href") == "herramientas.html"
    assert pg.locator(T % "inicio-cta-final").get_attribute("href") == "herramientas.html"
    assert pg.locator(T % "nav-explorar").get_attribute("href") == "herramientas.html"
    assert pg.locator(T % "nav-explorar").get_attribute("aria-current") is None
    # sin motor ni 3D en la home
    assert not any("pyodide" in u or "worker" in u for u in pg.pedidos), pg.pedidos
    assert pg.evaluate("document.querySelectorAll('canvas').length") == 0

    pg.locator(T % "inicio-cta").click()
    pg.wait_for_url("**/herramientas.html")
    pg.wait_for_selector(T % "card-logo")
    assert pg.locator(T % "nav-explorar").get_attribute("aria-current") == "page"
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-040")
def test_buscador_y_links_viejos_van_al_catalogo(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    pg.wait_for_selector(T % "buscar")
    pg.locator(T % "buscar").fill("maceta")
    pg.locator(T % "buscar").press("Enter")
    pg.wait_for_url("**/herramientas.html?q=maceta")
    pg.wait_for_selector(T % "card-macetas")
    assert pg.locator(T % "card-macetas").is_visible()

    pg.goto(base_url + "index.html?q=topper")
    pg.wait_for_url("**/herramientas.html?q=topper")
    pg.wait_for_selector(T % "card-topper")
    for ancla in ("herramientas", "productos", "categorias"):
        pg.goto(base_url + "index.html#" + ancla)
        pg.wait_for_url("**/herramientas.html#" + ancla)
    # la home se sigue viendo con otros anclas (los modales del shell)
    pg.goto(base_url + "#pasos")
    assert pg.locator(T % "inicio-titulo").is_visible()
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-040")
@pytest.mark.parametrize("idioma,texto", [("es", "Probar un generador gratis"), ("en", "Try a generator for free")])
def test_home_en_celular_y_en_los_dos_idiomas(browser, base_url, idioma, texto):
    ctx, pg = abrir(browser, base_url, ancho=390, alto=844, idioma=idioma)
    pg.wait_for_selector(T % "inicio-cta")
    assert pg.locator(T % "inicio-cta").inner_text().strip() == texto
    caja = pg.locator(T % "inicio-cta").bounding_box()
    assert caja["height"] >= 44 and caja["width"] >= 300
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
    vacios = pg.evaluate("""() => [...document.querySelectorAll('main [data-i18n], main [data-i18n-html]')]
        .filter((e) => !e.textContent.trim() || /^inicio\\./.test(e.textContent.trim()))
        .map((e) => e.dataset.i18n || e.dataset.i18nHtml)""")
    assert vacios == []
    assert pg.locator("html").get_attribute("lang") == idioma
    assert not pg.errores, pg.errores
    ctx.close()
