# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Portada, catálogo y buscador del rediseño (WEB-019, WEB-020, WEB-021).
Los casos de búsqueda vienen de tests/web/datos/busqueda.json (BUS-01…BUS-16)."""
import json
import os

import pytest

T = "[data-testid=%s]"
DATOS = os.path.join(os.path.dirname(__file__), "datos")
CASOS = json.load(open(os.path.join(DATOS, "busqueda.json"), encoding="utf-8"))["casos"]
FILTROS = {"Con mi logo": "logo", "Con nombres": "nombres", "Eventos": "eventos", "Hogar y plantas": "hogar",
           "Mascotas": "mascotas", "Juegos y educación": "juegos"}


def abrir(browser, base_url, ancho=1366, alto=900, rol="visitante"):
    ctx = browser.new_context(viewport={"width": ancho, "height": alto}, reduced_motion="reduce")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": rol}))
    pg = ctx.new_page()
    pg.errores = []
    pg.on("console", lambda m: pg.errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: pg.errores.append(str(e)))
    pg.goto(base_url)
    pg.wait_for_selector(T % "card-logo")
    return ctx, pg


def rutas(pg, ids):
    return pg.evaluate("(ids) => ids.map((id) => window.__buscador.porId[id].ruta)", ids)


@pytest.fixture
def portada(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    yield pg
    ctx.close()


@pytest.mark.spec("WEB-020")
@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_casos_de_busqueda(portada, caso):
    pg = portada
    f = FILTROS.get(caso.get("filtro"), "todos")
    r = pg.evaluate("([q, f]) => window.__buscador.buscar(q, f)", [caso["consulta"], f])
    R, F, S = rutas(pg, r["resultados"]), rutas(pg, r["fuera"]), rutas(pg, r["sugerencias"])
    assert len(set(R)) == len(R), "resultados duplicados"
    for x in caso.get("incluye", []):
        assert x in R, (x, R)
    if "primero" in caso:
        assert R and R[0] == caso["primero"], R
    if "mismoConjuntoQue" in caso:
        otro = next(c for c in CASOS if c["id"] == caso["mismoConjuntoQue"])
        r2 = pg.evaluate("([q, f]) => window.__buscador.buscar(q, f)", [otro["consulta"], FILTROS.get(otro.get("filtro"), "todos")])
        assert sorted(rutas(pg, r2["resultados"])) == sorted(R)
    for x in caso.get("resultadosOSugerenciasIncluyen", []):
        assert x in R or x in S, (x, R, S)
    if "coincidencias" in caso:
        assert len(R) == caso["coincidencias"], R
    if caso.get("mostrarFueraDeFiltro"):
        assert F, "el filtro tapa coincidencias y tienen que poder verse"
    if "primeroAlQuitarFiltro" in caso:
        r3 = pg.evaluate("(q) => window.__buscador.buscar(q, 'todos')", caso["consulta"])
        assert rutas(pg, r3["resultados"])[0] == caso["primeroAlQuitarFiltro"]


def visibles(pg):
    return pg.evaluate("() => [...document.querySelectorAll('.tb-card:not([hidden])')].map((li) => li.dataset.id)")


def buscar_ui(pg, q, filtro="todos"):
    pg.locator(T % ("filtro-" + filtro)).click()
    pg.locator(T % "buscar").fill(q)


@pytest.mark.spec("WEB-020")
def test_buscador_en_la_interfaz(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    buscar_ui(pg, " LLAVEROS  CON  LOGO ")
    assert visibles(pg)[0] == "logo"
    assert pg.locator(T % "contador").inner_text() == str(len(visibles(pg)))
    buscar_ui(pg, "llaveros con nombre")
    assert visibles(pg)[0] == "llaveros"
    buscar_ui(pg, "llavero")
    assert set(visibles(pg)) >= {"logo", "llaveros"}
    # el filtro tapa la coincidencia: se avisa y se puede ver
    buscar_ui(pg, "llaveros con logo", "mascotas")
    assert visibles(pg) == [] and pg.locator(T % "fuera-de-filtro").is_visible()
    pg.locator(T % "ver-fuera-de-filtro").click()
    assert visibles(pg)[0] == "logo"
    assert pg.locator(T % "filtro-todos").get_attribute("aria-pressed") == "true"
    # sugerencias aparte de los resultados
    buscar_ui(pg, "empresa")
    assert pg.locator(T % "sugerencias").is_visible() and pg.locator(T % "sugerencia-logo").is_visible()
    buscar_ui(pg, "souvenir")
    assert pg.locator(T % "sugerencia-logo").is_visible() and pg.locator(T % "sugerencia-llaveros").is_visible()
    # sin coincidencias: ejemplos y limpiar
    buscar_ui(pg, "zzzxq8147", "eventos")
    assert visibles(pg) == [] and pg.locator(T % "sin-resultados").is_visible()
    assert pg.locator(T % "ejemplo-llavero").is_visible()
    pg.locator(T % "limpiar-busqueda").click()
    assert len(visibles(pg)) == 10 and pg.locator(T % "buscar").input_value() == ""
    assert pg.locator(T % "filtro-todos").get_attribute("aria-pressed") == "true"
    pg.locator(T % "buscar").fill("zzzxq8147")
    pg.locator(T % "ejemplo-maceta").click()
    assert visibles(pg)[0] == "macetas"
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-019")
def test_portada_dice_que_hacer(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    assert " ".join(pg.locator(T % "home-titulo").inner_text().split()) == "Creá en 3D sin saber diseñar."
    assert "Subí tu logo o escribí un nombre." in pg.locator(".tb-lead").inner_text()
    assert pg.locator(T % "cta-logo").inner_text().strip() == "Crear llavero con mi logo"
    assert pg.locator(T % "cta-logo").get_attribute("href") == "logo.html"
    assert pg.locator(T % "cta-productos").get_attribute("href") == "#productos"
    assert pg.locator(T % "cta-ejemplo").get_attribute("href") == "logo.html?ejemplo=1"
    assert pg.locator(T % "hero-nota").inner_text() == "Probá sin cuenta. Para descargar, ingresá gratis."
    assert pg.locator(T % "uso-comercial").is_visible() and pg.locator(T % "planes-uso-comercial").count() == 1
    menu = [x.strip() for x in pg.locator("#tb-menu > a:visible").all_inner_texts()]
    assert menu[:4] == ["Productos", "Cómo funciona", "Planes", "Ayuda"], menu
    for img in pg.locator(T % "muestra" + " img").all():
        assert img.get_attribute("width") and img.get_attribute("height")
    # enlaces viejos siguen llegando
    for viejo in ("#herramientas", "#categorias", "#beneficios", "#contacto", "#planes"):
        assert pg.locator(viejo).count() == 1, viejo
    # la portada no inicia el motor 3D
    assert pg.evaluate("() => !window.__edenViewer && !document.querySelector('canvas')")
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-019")
def test_crear_llavero_abre_el_editor_sin_pedir_cuenta(browser, base_url):
    ctx, pg = abrir(browser, base_url, rol="visitante")
    pg.locator(T % "cta-logo").click()
    pg.wait_for_url("**/logo.html")
    pg.wait_for_function("window.__logo && window.__logo.builds >= 1", timeout=60_000)
    assert pg.evaluate("document.querySelectorAll('dialog[open]').length") == 0
    ctx.close()


@pytest.mark.spec("WEB-021")
def test_tarjetas_y_detalles_con_teclado(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    ids = pg.evaluate("Object.keys(window.__buscador.porId)")
    assert len(ids) == 10
    for i in ids:
        assert pg.locator(T % ("accion-" + i)).is_visible() and pg.locator(T % ("tool-" + i)).is_visible()
        assert pg.evaluate("(i) => (window.__buscador.porId[i].necesidades || []).length", i) >= 1, i
        assert pg.locator(T % ("foto-" + i)).get_attribute("href") == pg.locator(T % ("ir-" + i)).get_attribute("href")
    det = pg.locator(T % "tool-mate")
    det.focus()
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#mate-modal[open]")
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.querySelector('#mate-modal').open")
    assert pg.evaluate("document.activeElement.dataset.testid") == "tool-mate"
    pg.keyboard.press("Tab")
    assert pg.evaluate("document.activeElement.dataset.testid") != "tool-mate"
    ctx.close()


@pytest.mark.spec("WEB-021")
def test_volver_del_editor_recupera_busqueda_filtro_y_posicion(browser, base_url):
    ctx, pg = abrir(browser, base_url, ancho=390, alto=800)
    pg.locator(T % "filtro-nombres").click()
    pg.locator(T % "buscar").fill("llavero")
    pg.locator(T % "card-llaveros").scroll_into_view_if_needed()
    pg.mouse.wheel(0, 120)
    pg.wait_for_timeout(400)
    y = pg.evaluate("scrollY")
    pg.locator(T % "ir-llaveros").click()
    pg.wait_for_url("**/llaveros.html")
    pg.go_back()
    pg.wait_for_selector(T % "card-llaveros")
    pg.wait_for_timeout(500)
    assert pg.locator(T % "buscar").input_value() == "llavero"
    assert pg.locator(T % "filtro-nombres").get_attribute("aria-pressed") == "true"
    assert visibles(pg) == ["llaveros"]
    assert abs(pg.evaluate("scrollY") - y) < 80
    assert pg.locator(T % "ir-llaveros").is_visible()
    ctx.close()
