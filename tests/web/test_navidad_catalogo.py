# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Bolitas de Navidad: catálogo y cuentas (NAV-010, NAV-011; CA8 y CA9 del encargo 040). La página sale del PR de la
página y la miniatura."""
import base64
import io
import json
import re

import pytest
from PIL import Image

from web_helpers import READY_MS

T = "[data-testid=%s]"
W = "window.__navidad"
# baja un archivo del sitio y lo devuelve en base64 (sirve tanto con Playwright como con el puente de las pruebas locales)
BAJAR = """async (u) => { const b = await (await fetch(u)).blob();
  return await new Promise((r) => { const f = new FileReader(); f.onload = () => r(String(f.result).split(',')[1]); f.readAsDataURL(b); }); }"""


def abrir(browser, base_url, mock, pagina="navidad.html"):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s; window.__EDEN_FEEDBACK_MOCK = [];"
                        "window.__EDEN_MAKES_MOCK = [];" % json.dumps(mock))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    pg.wait_for_function("(e) => window.__navidad && window.__navidad.builds >= 1 && !window.__navidad.busy",
                         timeout=READY_MS)
    return ctx, pg, errores


def esperar(pg, n):
    pg.wait_for_function("(n) => window.__navidad.builds > n && !window.__navidad.busy", arg=n, timeout=READY_MS)


@pytest.mark.spec("NAV-010")
def test_cupo_de_descargas_y_coleccion_premium(browser, base_url):
    # cuenta gratis: con 1 usada quedan 4 de 5; la colección es Premium
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "descargas": {"navidad": 1}})
    pg.wait_for_function("document.querySelector('[data-testid=cupo]')?.textContent.includes('4 de 5')")
    assert pg.locator(T % "btn-coleccion").is_visible()
    assert pg.locator(T % "btn-coleccion" + " .badge-pro").is_visible()
    assert not errores, errores
    ctx.close()
    # cuenta Premium: guarda con nombre, cambia la bolita y al abrir vuelve lo guardado
    ctx, pg, errores = abrir(browser, base_url, {"role": "pro"})
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "inp-nombres").fill("Lucas x2\nSofía")
    pg.locator(T % "sel-motivo").select_option("estrella")
    esperar(pg, n)
    pg.locator(T % "btn-coleccion").click()
    pg.wait_for_selector("[data-testid=coleccion][open]")
    pg.locator(T % "col-nombre").fill("Pedido de Navidad")
    pg.locator(T % "col-guardar").click()
    pg.wait_for_function("document.querySelector('[data-testid=col-conteo]').textContent.includes('1 de 5')")
    assert "Pedido de Navidad" in pg.locator(T % "col-item-0").inner_text()
    pg.keyboard.press("Escape")
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "inp-nombres").fill("Mateo")
    pg.locator(T % "sel-motivo").select_option("rayas")
    esperar(pg, n)
    pg.locator(T % "btn-coleccion").click()
    pg.wait_for_selector("[data-testid=coleccion][open]")
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "col-abrir-0").click()
    esperar(pg, n)
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2\nSofía"
    assert pg.locator(T % "sel-motivo").input_value() == "estrella"
    assert pg.evaluate(W + ".summary.total") == 3
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("NAV-010")
def test_feedback_con_la_herramienta_y_makes_de_las_bolitas(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "email": "ana@ejemplo.test"})
    sec = pg.locator(T % "makes")
    pg.wait_for_selector("[data-testid=makes]:not([hidden])", timeout=READY_MS)
    assert "las bolitas de Navidad" in sec.text_content()
    pg.locator(T % "btn-cuenta").click()
    pg.locator(T % "btn-perfil").click()
    pg.locator(T % "perfil-nombre").fill("Ana")
    pg.locator(T % "perfil-guardar").click()
    pg.locator(T % "btn-feedback").click()
    assert pg.locator(T % "fb-herramienta").input_value() == "navidad"        # preseleccionada
    pg.locator(T % "fb-tipo-idea").click()
    pg.locator(T % "fb-texto").fill("Estaría bueno un motivo de reno.")
    pg.locator(T % "fb-enviar").click()
    pg.wait_for_function("document.querySelectorAll('[data-testid=fb-item]').length === 1")
    assert "Bolitas de Navidad" in pg.locator(T % "fb-item").nth(0).inner_text()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("NAV-011")
def test_tarjeta_pop_up_y_miniatura_en_la_portada(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script("try { localStorage.setItem('tb-popup-macetas', '1') } catch (e) {}")
    pg.goto(base_url)
    assert pg.locator(".tb-card").count() == 11
    # se ve y filtra por Personalización
    pg.locator(T % "filtro-personalizacion").click()
    card = pg.locator(T % "tool-navidad")
    assert card.is_visible() and "Bolitas de Navidad" in card.inner_text()
    pg.locator(T % "filtro-impresion").click()
    assert not card.is_visible()
    pg.locator(T % "filtro-personalizacion").click()
    # la miniatura carga, mide lo que tiene que medir y pesa poco
    pg.wait_for_function("document.querySelector('[data-testid=tool-imagen-navidad]').naturalWidth > 0")
    for archivo, medida, tope in (("navidad.webp", (1200, 675), 200_000), ("navidad_600.webp", (600, 338), 70_000)):
        cuerpo = base64.b64decode(pg.evaluate(BAJAR, base_url + "assets/herramientas/miniaturas/" + archivo))
        assert Image.open(io.BytesIO(cuerpo)).size == medida, archivo
        assert len(cuerpo) < tope, (archivo, len(cuerpo))
    # el texto alternativo dice vista 3D (ni «foto» ni «impres»); la tarjeta y el pop-up, ni «foto», «impresa» ni «probado»
    alt = pg.locator(T % "tool-imagen-navidad").get_attribute("alt")
    assert alt.startswith("Vista 3D") and "foto" not in alt.lower() and "impres" not in alt.lower(), alt
    tarjeta = pg.locator(".tb-card[data-id=navidad]")           # la tarjeta entera: título, descripción y rubros
    visible = tarjeta.inner_text()
    card.click()
    modal = pg.locator(T % "popup-navidad")
    assert modal.is_visible()
    for texto in (visible, modal.inner_text()):
        assert not re.search(r"\bfotos?\b|\bimpresas?\b|probad[oa]s?", texto.lower()), texto
    assert pg.locator(T % "abrir-navidad").get_attribute("href") == "navidad.html"
    ctx.close()
