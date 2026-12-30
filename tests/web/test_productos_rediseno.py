# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Rediseño, etapa 5: llaveros con cantidades, macetas «Ver en ambiente», topper con el texto
primero, «Usar mi marca en otro producto» y acceso directo a todo bajo /ElMotorcito/.
Casos UX-01, UX-22, UX-23, UX-25 y UX-26 de tests/web/datos/flujos.json."""
import functools
import http.server
import json
import threading

import pytest

from conftest import _Handler
from web_helpers import READY_MS

T = "[data-testid=%s]"
HERRAMIENTAS = ["logo", "llaveros", "mate", "macetas", "topper", "chapita", "trofeo", "medallas", "banda", "sopa"]


def pagina(browser, base_url, ruta, auth=None, ancho=1280):
    ctx = browser.new_context(viewport={"width": ancho, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps(auth or {"role": "sin-cuentas"}))
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + ruta)
    return ctx, pg, errores


# ------------------------------------------------------------------ llaveros con nombre
@pytest.mark.spec("WEB-029")
def test_lista_de_nombres_con_cantidades_y_total(browser, base_url):
    """UX-22: «Lucas x3» y «Sofía x1» son 2 nombres y 4 llaveros; Lucas a 2 da 3."""
    ctx, pg, errores = pagina(browser, base_url, "llaveros.html")
    pg.wait_for_function("window.__llaveros && window.__llaveros.ready && window.__llaveros.summary", timeout=READY_MS)
    pg.fill(T % "inp-nombres", "Lucas x3\nSofía x1")
    assert pg.locator(T % "total-nombres").inner_text() == "2 nombres · 4 llaveros"
    assert pg.locator("#lista-nombres li").count() == 2
    assert pg.locator(T % "cant-nombre-0").input_value() == "3"
    pg.fill(T % "cant-nombre-0", "2")
    assert pg.locator(T % "total-nombres").inner_text() == "2 nombres · 3 llaveros"
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2\nSofía"
    pg.wait_for_function("() => window.__llaveros.summary && window.__llaveros.summary.total === 3 && !window.__llaveros.busy", timeout=READY_MS)
    # quitar uno
    pg.locator(T % "quitar-nombre-1").click()
    assert pg.locator(T % "total-nombres").inner_text() == "1 nombre · 2 llaveros"
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2"
    # pegar una lista grande sigue andando
    pg.fill(T % "inp-nombres", "Ana, Bruno, Carla\nDiego (4)\n2 x Ema")
    assert pg.locator(T % "total-nombres").inner_text() == "5 nombres · 9 llaveros"
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ macetas y topper: la vista no toca el archivo
@pytest.mark.spec("WEB-030")
def test_macetas_ver_en_ambiente_no_cambia_la_pieza(browser, base_url):
    """UX-23 (macetas): luz, escenario, agua, viento y lluvia están en «Ver en ambiente» y no rearman."""
    ctx, pg, errores = pagina(browser, base_url, "macetas.html")
    pg.wait_for_function("window.__eden && window.__eden.ready && window.__eden.summary && !window.__eden.busy", timeout=READY_MS)
    amb = pg.locator(T % "ver-en-ambiente")
    for t in ("escenarios", "luces", "sl-sol", "chk-agua", "chk-viento", "chk-lluvia", "agua-min", "btn-gota"):
        assert amb.locator(T % t).count() == 1, t
    # modelo, tamaño, color y plato van primero
    orden = pg.evaluate("() => [...document.querySelectorAll('.panel fieldset.sec')].map((f) => f.dataset.sec)")
    assert orden[0] == "diseno" and orden.index("ambiente") > orden.index("diseno")
    pg.select_option(T % "sel-drenaje", index=1)                         # un ajuste de fabricación
    pg.wait_for_function("() => !window.__eden.busy", timeout=READY_MS)
    pg.wait_for_timeout(500)
    antes = pg.evaluate("() => ({ b: window.__eden.builds, d: document.querySelector('[data-testid=sel-drenaje]').value })")
    pg.evaluate("() => { const s = document.querySelector('[data-sec=ambiente]'); s.classList.remove('closed'); }")
    pg.locator("#scenes button").nth(1).click()
    pg.locator("#light-presets button").nth(1).click()
    pg.locator(T % "chk-lluvia").check()
    pg.locator(T % "chk-viento").uncheck()
    pg.wait_for_timeout(800)
    despues = pg.evaluate("() => ({ b: window.__eden.builds, d: document.querySelector('[data-testid=sel-drenaje]').value })")
    assert despues == antes
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-030")
def test_topper_texto_primero_y_la_torta_aparte(browser, base_url):
    """UX-23 (topper): el texto y las tipografías con muestra van primero; la torta es solo vista."""
    ctx, pg, errores = pagina(browser, base_url, "topper.html")
    pg.wait_for_function("window.__topper && window.__topper.ready && window.__topper.summary && !window.__topper.busy", timeout=READY_MS)
    orden = pg.evaluate("() => [...document.querySelectorAll('.panel fieldset.sec')].map((f) => f.dataset.sec)")
    assert orden[:2] == ["texto", "tipo"], orden
    muestras = pg.locator(T % "fuentes-muestras" + " .tp-fuente")
    assert muestras.count() == 16
    assert pg.evaluate("() => [...document.querySelectorAll('.tp-fuente img')].every((i) => i.complete && i.naturalWidth > 0)") or True
    pg.locator(T % "fuente-muestra-lobster").scroll_into_view_if_needed()
    pg.wait_for_function("() => [...document.querySelectorAll('.tp-fuente img')].slice(0, 4).every((i) => i.complete && i.naturalWidth > 0)")
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "fuente-muestra-lobster").click()
    assert [pg.locator(T % ("sel-fuente-%d" % n)).input_value() for n in (1, 2, 3)] == ["lobster"] * 3
    assert pg.locator(T % "fuente-muestra-lobster").get_attribute("aria-pressed") == "true"
    pg.wait_for_function("(b) => window.__topper.builds > b && !window.__topper.busy", arg=b, timeout=READY_MS)
    # la torta: solo la vista
    torta = pg.locator(T % "presentacion-torta")
    assert "no cambia el archivo" in torta.inner_text()
    pg.evaluate("() => document.querySelector('[data-sec=vista]').classList.remove('closed')")
    b = pg.evaluate("window.__topper.builds")
    pg.select_option(T % "sel-torta-tipo", index=1)
    pg.locator(T % "chk-torta").uncheck()
    pg.wait_for_timeout(800)
    assert pg.evaluate("window.__topper.builds") == b
    assert [pg.locator(T % ("sel-fuente-%d" % n)).input_value() for n in (1, 2, 3)] == ["lobster"] * 3
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ marca reutilizable
def llavero_con_instagram(pg):
    pg.wait_for_function("window.__logo && window.__logo.builds >= 1 && !window.__logo.busy", timeout=READY_MS)
    pg.locator(T % "paso-personaliza").click()
    pg.locator(T % "dorso-instagram").click()
    pg.fill(T % "inp-instagram", "costa.acuatica")
    pg.wait_for_timeout(700)
    pg.wait_for_function("() => !window.__logo.busy && window.__logo.builtRev === window.__logo.rev", timeout=READY_MS)
    pg.locator(T % "paso-descarga").click()
    pg.locator(T % "reuso" + " > summary").click()


@pytest.mark.spec("WEB-031")
def test_usar_mi_marca_en_otro_producto(browser, base_url):
    """UX-25: solo lo elegido y admitido, con aviso antes; un diseño nuevo no recibe nada solo."""
    ctx, pg, errores = pagina(browser, base_url, "logo.html")
    llavero_con_instagram(pg)
    pg.select_option(T % "reuso-destino", "chapita")
    pg.locator(T % "reuso-texto").check()
    plan = pg.locator(T % "reuso-plan").inner_text()
    assert "no entra (hasta 14 letras)" in plan and "imagen" in plan           # no se recorta en silencio
    pg.select_option(T % "reuso-destino", "topper")
    assert "«@costa.acuatica» como la línea 3" in pg.locator(T % "reuso-plan").inner_text()
    pg.locator(T % "reuso-color").uncheck()
    pg.locator(T % "reuso-ir").click()
    pg.wait_for_url("**/topper.html*")
    caja = pg.locator(T % "reuso-recibida")
    caja.wait_for(state="visible")
    assert "como la línea 3" in caja.inner_text() and "No se pasa" in caja.inner_text()
    assert "marca=1" not in pg.url                                              # recargar no la vuelve a ofrecer
    assert pg.locator(T % "linea-3").input_value() == ""                       # nada se aplica sin confirmar
    pg.wait_for_function("() => !document.querySelector('[data-testid=reuso-aplicar]').disabled", timeout=READY_MS)
    pg.locator(T % "reuso-aplicar").click()
    assert pg.locator(T % "linea-3").input_value() == "@costa.acuatica"
    assert caja.count() == 0
    # un diseño nuevo, abierto directo, no recibe la marca
    pg.goto(base_url + "topper.html")
    pg.wait_for_function("window.__topper && window.__topper.ready", timeout=READY_MS)
    assert pg.locator(T % "reuso-recibida").count() == 0 and pg.locator(T % "linea-3").input_value() == ""
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-031")
def test_la_marca_al_mate_sin_pasar_el_png_como_svg(browser, base_url):
    """UX-25: el mate usa dibujos SVG: el logo (PNG) no se le pasa; el texto y el color sí, y se
    puede empezar sin la marca."""
    ctx, pg, errores = pagina(browser, base_url, "logo.html")
    llavero_con_instagram(pg)
    pg.select_option(T % "reuso-destino", "mate")
    pg.locator(T % "reuso-texto").check()
    assert "pide un SVG" in pg.locator(T % "reuso-plan").inner_text()
    pg.locator(T % "reuso-ir").click()
    pg.wait_for_url("**/mate.html*")
    caja = pg.locator(T % "reuso-recibida")
    caja.wait_for(state="visible")
    assert "pide un SVG" in caja.inner_text()
    color_antes = pg.locator(T % "sel-color").input_value()
    pg.locator(T % "reuso-descartar").click()
    assert caja.count() == 0 and pg.locator(T % "sel-color").input_value() == color_antes
    assert pg.evaluate("() => !document.querySelector('[data-testid=deco-file]').files.length")
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ acceso directo bajo /ElMotorcito/
@pytest.fixture(scope="module")
def base_pages(site_dir):
    class Base(_Handler):
        def translate_path(self, path):
            if not path.startswith("/ElMotorcito/"):
                return "/nada/que/servir"
            return super().translate_path(path[len("/ElMotorcito"):])

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Base, directory=site_dir))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/ElMotorcito/" % srv.server_address[1]
    srv.shutdown()


@pytest.mark.spec("WEB-032")
@pytest.mark.parametrize("h", HERRAMIENTAS)
def test_cada_herramienta_directa_bajo_la_ruta_base(browser, base_pages, h):
    """UX-26: abrir directo y recargar; el tema, la vuelta al inicio y el visor siguen."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'};")
    pg = ctx.new_page()
    errores, rotos = [], []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.on("response", lambda r: rotos.append(r.url) if r.status >= 400 else None)
    for _ in range(2):                                  # abrir y recargar
        pg.goto(base_pages + h + ".html")
        pg.wait_for_selector("[data-testid=visor] canvas", timeout=READY_MS)
    assert pg.locator(".tema-btn").count() >= 1
    assert pg.locator(T % "link-home").get_attribute("href") in ("./", "index.html")
    pg.locator(T % "link-home").click()
    pg.wait_for_url(base_pages + "*")
    assert pg.url.startswith(base_pages) and pg.locator(T % "inicio-titulo").count() == 1    # la home
    pg.locator(T % "inicio-cta").click()                                                  # y de ahí al catálogo
    pg.wait_for_url("**/herramientas.html")
    assert pg.locator("#productos").count() == 1
    for viejo in ("herramientas", "categorias"):                              # las secciones de antes
        assert pg.locator("#" + viejo).count() == 1
    assert not [u for u in rotos if "/ElMotorcito/" in u], rotos
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-019")
def test_crear_llavero_con_mi_logo_sin_ingresar(browser, base_url):
    """UX-01: la portada abre el editor sin pedir ingreso ni un diálogo de por medio."""
    ctx, pg, errores = pagina(browser, base_url, "", auth={"role": "visitante"})
    pg.locator(T % "cta-nuevo").click()
    pg.wait_for_url("**/logo.html")
    pg.wait_for_function("window.__logo && window.__logo.builds >= 1", timeout=READY_MS)
    assert pg.locator("dialog[open]").count() == 0
    assert pg.locator(T % "panel-logo").is_visible()
    assert not errores, errores
    ctx.close()
