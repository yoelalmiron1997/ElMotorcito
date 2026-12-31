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


@pytest.mark.spec("WEB-044", "WEB-046")
@pytest.mark.parametrize("rol,con_barra", [("visitante", False), ("sin-cuentas", True), ("free", True), ("pro", True)])
def test_la_barra_lateral_de_la_home_es_solo_con_sesion(browser, base_url, rol, con_barra):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    mock = {"role": rol}
    if rol in ("free", "pro"):
        mock["email"] = rol + "@eden3d.test"
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps(mock))
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url)
    pg.wait_for_selector(T % "inicio-titulo")
    pg.wait_for_timeout(600)
    assert pg.locator(T % "shell-rail").is_visible() == con_barra
    marca = pg.locator(T % "topbar-marca")
    assert marca.is_visible() != con_barra                       # sin barra, el logo va arriba
    if not con_barra:
        assert "El Motorcito" in marca.inner_text()
        assert pg.locator("main").bounding_box()["x"] < 200        # el contenido usa todo el ancho
    # en el catálogo es igual (WEB-046)
    pg.goto(base_url + "herramientas.html")
    pg.wait_for_selector(T % "card-logo")
    pg.wait_for_timeout(600)
    assert pg.locator(T % "shell-rail").is_visible() == con_barra
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-046")
@pytest.mark.parametrize("ruta", ["", "herramientas.html", "colecciones.html", "makes.html"])
def test_sin_sesion_no_hay_navegacion_y_se_recomienda_ingresar(browser, base_url, ruta):
    for ancho, alto in ((1440, 900), (390, 844)):
        ctx = browser.new_context(viewport={"width": ancho, "height": alto})
        ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'visitante'};")
        pg = ctx.new_page()
        errores = []
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.goto(base_url + ruta)
        aviso = pg.locator(T % "aviso-cuenta")
        aviso.wait_for()
        assert "Ingresá gratis" in aviso.inner_text() and "colecciones" in aviso.inner_text()
        for nav in ("shell-rail", "shell-bottom", "btn-menu"):
            assert pg.locator(T % nav).is_hidden(), (nav, ancho)
        assert pg.locator(T % "topbar-marca").is_visible()
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        pg.locator(T % "aviso-crear").click()
        pg.locator("dialog[open]").wait_for()
        assert not errores, errores
        ctx.close()


@pytest.mark.spec("WEB-046")
@pytest.mark.parametrize("herramienta,estado", [("llaveros", "__llaveros"), ("topper", "__topper")])
def test_sin_sesion_los_generadores_andan_y_recomiendan_ingresar(browser, base_url, herramienta, estado):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'visitante'};")
    pg = ctx.new_page()
    pg.goto(base_url + herramienta + ".html")
    pg.wait_for_function("(w) => window[w] && window[w].builds >= 1 && !window[w].busy && window[w].summary.valid",
                         arg=estado, timeout=180_000)
    aviso = pg.locator(T % "aviso-cuenta")
    assert aviso.is_visible()
    assert aviso.bounding_box()["y"] < pg.locator("main").bounding_box()["y"]   # abajo de la barra de arriba
    ctx.close()
    # con sesión no aparece
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'free', email: 'free@eden3d.test'};")
    pg = ctx.new_page()
    pg.goto(base_url + herramienta + ".html")
    pg.wait_for_selector(T % "btn-cuenta", timeout=30_000)
    assert pg.locator(T % "aviso-cuenta").count() == 0
    ctx.close()


@pytest.mark.spec("WEB-045")
def test_las_fotos_rotan_entre_los_generadores_y_llevan_a_cada_uno(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'visitante'};")
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url)
    pg.wait_for_function("window.__inicio && window.__inicio.mosaico")
    mosaico = pg.evaluate("window.__inicio.mosaico")
    assert len(mosaico) == 4 and sorted(sum(mosaico, [])) == sorted(
        ["logo", "macetas", "topper", "trofeo", "llaveros", "mate", "medallas", "banda", "chapita", "sopa"])
    for i in range(4):
        foto = pg.locator(T % f"in-foto-{i}")
        assert foto.get_attribute("href") == mosaico[i][0] + ".html"
        assert foto.locator(".in-foto-nombre").inner_text().strip()
    antes = pg.locator(T % "in-foto-0").get_attribute("href")
    pg.wait_for_function("window.__inicio.cambios >= 4", timeout=15_000)      # rotaron las cuatro
    despues = pg.locator(T % "in-foto-0").get_attribute("href")
    assert despues != antes and despues[:-5] in mosaico[0]
    vista = pg.locator(T % "in-foto-0").locator(".in-capa.activa")
    assert vista.count() == 1 and vista.evaluate("(i) => i.complete && i.naturalWidth > 0")
    pg.locator(T % "in-foto-1").hover(force=True)          # con el puntero encima no rota (flota: nunca está «quieta»)
    pg.wait_for_timeout(1200)
    destino = pg.locator(T % "in-foto-1").get_attribute("href")
    pg.wait_for_timeout(4000)
    assert pg.locator(T % "in-foto-1").get_attribute("href") == destino
    pg.locator(T % "in-foto-1").click(force=True)
    pg.wait_for_url("**/" + destino, wait_until="commit")
    assert destino[:-5] in mosaico[1]
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-045")
def test_con_reducir_movimiento_las_fotos_quedan_quietas(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'visitante'};")
    pg = ctx.new_page()
    pg.goto(base_url)
    pg.wait_for_function("window.__inicio && window.__inicio.mosaico")
    pg.wait_for_timeout(6500)
    assert pg.evaluate("window.__inicio.cambios") == 0
    assert pg.locator(T % "in-foto-0").evaluate("(a) => getComputedStyle(a).animationName") == "none"
    ctx.close()
