# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Tests de internacionalización (ES / EN): paridad de diccionarios, detección, cambio y persistencia."""
import json
import os
import subprocess

import pytest

from web_helpers import open_app

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.spec("WEB-038")
def test_diccionarios_es_y_en_parejos():
    """Los diccionarios es y en en web/i18n.js tienen exactamente las mismas claves y sin vacíos."""
    script = """
    import { DICT } from './web/i18n.js';
    const es = Object.keys(DICT.es).sort();
    const en = Object.keys(DICT.en).sort();
    const soloEs = es.filter(k => !(k in DICT.en));
    const soloEn = en.filter(k => !(k in DICT.es));
    const vaciosEs = es.filter(k => !String(DICT.es[k] || '').trim());
    const vaciosEn = en.filter(k => !String(DICT.en[k] || '').trim());
    console.log(JSON.stringify({ totalEs: es.length, totalEn: en.length, soloEs, soloEn, vaciosEs, vaciosEn }));
    """
    out = subprocess.check_output(["node", "--input-type=module", "-e", script], cwd=REPO, text=True)
    res = json.loads(out)
    assert res["soloEs"] == [], f"Claves solo en es: {res['soloEs']}"
    assert res["soloEn"] == [], f"Claves solo en en: {res['soloEn']}"
    assert res["vaciosEs"] == [], f"Claves vacías en es: {res['vaciosEs']}"
    assert res["vaciosEn"] == [], f"Claves vacías en en: {res['vaciosEn']}"
    assert res["totalEs"] > 100


@pytest.mark.spec("WEB-037")
def test_idioma_primera_visita_navegador(browser, base_url):
    """Primera visita: en-US arranca en EN; otro idioma (fr-FR) queda en ES."""
    page_en = open_app(browser, base_url, path="herramientas.html", locale="en-US")
    assert page_en.locator("html").get_attribute("lang") == "en"
    assert page_en.get_by_test_id("btn-idioma").inner_text().strip() == "EN"
    assert "Generator Catalog" in page_en.get_by_test_id("home-titulo").inner_text()
    assert page_en.console_errors == []

    page_fr = open_app(browser, base_url, path="herramientas.html", locale="fr-FR")
    assert page_fr.locator("html").get_attribute("lang") == "es"
    assert page_fr.get_by_test_id("btn-idioma").inner_text().strip() == "ES"
    assert "Catálogo de Generadores" in page_fr.get_by_test_id("home-titulo").inner_text()
    assert page_fr.console_errors == []


@pytest.mark.spec("WEB-037")
def test_cambiar_idioma_y_recordar_en_todas_las_paginas(browser, base_url):
    """Cambiar a EN en la portada, recargar y recorrer generadores, admin, calidad y licencia."""
    page = open_app(browser, base_url, path="herramientas.html", locale="es-AR")
    assert page.locator("html").get_attribute("lang") == "es"
    assert "Catálogo de Generadores" in page.get_by_test_id("home-titulo").inner_text()

    page.get_by_test_id("btn-idioma").click()
    assert page.locator("html").get_attribute("lang") == "en"
    assert page.get_by_test_id("btn-idioma").inner_text().strip() == "EN"
    assert "Generator Catalog" in page.get_by_test_id("home-titulo").inner_text()
    assert "El Motorcito Tools" in page.title()
    assert page.locator('meta[property="og:locale"]').get_attribute("content") == "en_US"
    assert page.get_by_test_id("nav-explorar").inner_text().strip() == "Explore"

    page.reload()
    page.wait_for_selector("[data-testid=btn-idioma]")
    assert page.locator("html").get_attribute("lang") == "en"
    assert "Generator Catalog" in page.get_by_test_id("home-titulo").inner_text()
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    assert page.console_errors == []

    # Todas las páginas mantienen EN, muestran el selector y no tienen errores de consola
    paginas = [
        ("", "3D generators for your printer"),
        ("chapita.html", "Collar pet tags"),
        ("llaveros.html", "Name keychains"),
        ("medallas.html", "Medals"),
        ("trofeo.html", "Event trophies"),
        ("banda.html", "Graduation sash"),
        ("topper.html", "Cake toppers"),
        ("sopa.html", "3D Word Search"),
        ("logo.html", "Keychain from your logo"),
        ("mate.html", "Mate cup with cavity"),
        ("macetas.html", "Planter generator"),
        ("colecciones.html", "My Collections"),
        ("makes.html", "Community Makes"),
        ("admin.html", "Admin"),
        ("calidad/", "Quality"),
        ("licencia.html", "License"),
    ]
    page.route(
        "**/calidad/data.json",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body='{"run":{"commit":"local","rama":"main","fecha":"2026-01-01","gate":true},"totales":{"cobertura_specs_pct":100,"cubiertas":1,"activas":1,"passed":1,"tests":1,"failed":0,"pendientes":0,"segundos":1},"suites":[],"problemas":[],"areas":[],"specs":[],"tests":[],"historial":[]}',
        ),
    )

    for ruta, titulo_en in paginas:
        page.goto(base_url + ruta)
        try:
            page.wait_for_selector("[data-testid=btn-idioma]", timeout=10000)
        except Exception as exc:
            raise AssertionError(f"No apareció btn-idioma en {ruta} (console: {page.console_errors}): {exc}") from exc
        assert page.locator("html").get_attribute("lang") == "en", f"Fallo lang en {ruta}"
        assert page.get_by_test_id("btn-idioma").inner_text().strip() == "EN", f"Fallo btn-idioma en {ruta}"
        assert titulo_en in page.title(), f"Fallo title en {ruta}: {page.title()}"
        assert page.console_errors == [], f"Errores en {ruta}: {page.console_errors}"

    # El texto de la pieza 3D (ejemplo: chapita) no se traduce
    page.goto(base_url + "chapita.html")
    page.wait_for_selector("[data-testid=inp-nombre]")
    assert page.get_by_test_id("inp-nombre").input_value() == "Roma"


@pytest.mark.spec("WEB-037")
def test_idioma_se_guarda_en_perfil_con_cuenta(browser, base_url):
    """Con cuenta iniciada, el idioma elegido se guarda en user_metadata.idioma y se restaura."""
    ctx = browser.new_context(viewport={"width": 1360, "height": 900}, locale="es-AR")
    ctx.add_init_script(
        'window.__EDEN_AUTH_MOCK = { role: "usuario", email: "u@eden3d.test", user_metadata: { idioma: "en" } };'
    )
    page = ctx.new_page()
    page.goto(base_url + "herramientas.html")
    page.wait_for_selector("[data-testid=btn-cuenta]")
    assert page.locator("html").get_attribute("lang") == "en"
    assert "Generator Catalog" in page.get_by_test_id("home-titulo").inner_text()
    ctx.close()


@pytest.mark.spec("WEB-037")
def test_shell_traduce_modales_widget_recientes_y_drawer(browser, base_url):
    """El App Shell (modales Planes/Ayuda, CTA nuevo, impresora, widget plan, recientes, perfil y drawer) cambia entre ES y EN."""
    ctx = browser.new_context(viewport={"width": 1360, "height": 900}, locale="en-US")
    ctx.add_init_script(
        'window.__EDEN_AUTH_MOCK = { role: "usuario", email: "u@eden3d.test" };'
        'localStorage.setItem("tb-recientes", JSON.stringify([{ id: "macetas", ts: 1 }]));'
    )
    page = ctx.new_page()
    page.goto(base_url + "herramientas.html")
    page.wait_for_selector("[data-testid=btn-idioma]")

    assert page.get_by_test_id("cta-nuevo").inner_text().strip() == "New design"
    assert page.locator("[data-testid=selector-impresora] option").first.inner_text().strip() == "Choose printer…"
    assert "Free" in page.get_by_test_id("widget-plan").inner_text()
    assert "per tool" in page.get_by_test_id("widget-plan").inner_text()
    rec_txt = page.get_by_test_id("shell-recientes").inner_text()
    assert "RECENT" in rec_txt.upper() and "Planters" in rec_txt
    assert page.locator("[data-shell-ir-perfil]").inner_text().strip() == "My profile"
    assert page.get_by_test_id("drawer-explorar").text_content().strip() == "Explore"
    assert page.get_by_test_id("nav-makes").inner_text().strip() == "Community Makes"
    assert page.get_by_test_id("drawer-makes").text_content().strip() == "Community Makes"
    assert page.get_by_test_id("bottom-makes").text_content().strip() == "Makes"

    page.get_by_test_id("nav-planes").click()
    assert page.locator("#h-planes").inner_text().strip() == "Free or Premium"
    page.locator("#modal-planes [data-close]").click()

    page.get_by_test_id("nav-ayuda").click()
    assert page.locator("#h-ayuda").inner_text().strip() == "Help & how it works"
    page.locator("#modal-ayuda [data-close]").click()

    # Cambiar a ES en caliente también actualiza todo shell.js
    page.get_by_test_id("btn-idioma").click()
    assert page.get_by_test_id("cta-nuevo").inner_text().strip() == "Nuevo diseño"
    assert page.locator("[data-testid=selector-impresora] option").first.inner_text().strip() == "Elegir impresora…"
    assert "por herramienta" in page.get_by_test_id("widget-plan").inner_text()
    assert "RECIENTES" in page.get_by_test_id("shell-recientes").inner_text().upper()
    assert page.locator("[data-shell-ir-perfil]").inner_text().strip() == "Mi perfil"
    assert page.get_by_test_id("nav-makes").inner_text().strip() == "Makes de la comunidad"
    assert page.get_by_test_id("drawer-makes").text_content().strip() == "Makes de la comunidad"
    assert page.get_by_test_id("bottom-makes").text_content().strip() == "Makes"
    page.get_by_test_id("nav-planes").click()
    assert page.locator("#h-planes").inner_text().strip() == "Gratis o Premium"
    ctx.close()
