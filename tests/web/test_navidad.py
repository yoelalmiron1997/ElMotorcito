# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Bolitas de Navidad en la web (NAV-007) y en los dos temas y los dos anchos (NAV-008)."""
import json

import pytest

from web_helpers import CONTRASTE, READY_MS

T = "[data-testid=%s]"
W = "window.__navidad"


# el historial guarda cada paso con un reloj de 250 ms: se espera a que el último ya esté guardado (si no, "Deshacer" vuelve de más)
GUARDADO = """(n) => { const h = window.__historial, k = h.claves;
  return window.__navidad.builds > n && !window.__navidad.busy && k.length > 0 && k[h.posicion] === h.capturar().clave; }"""


def esperar(pg, n):
    pg.wait_for_function(GUARDADO, arg=n, timeout=READY_MS)


def abrir(browser, base_url, ancho=1280, alto=900, **kw):
    ctx = browser.new_context(viewport={"width": ancho, "height": alto}, accept_downloads=True, **kw)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "navidad.html")
    pg.wait_for_function(W + " && " + W + ".builds >= 1 && !" + W + ".busy && window.__historial.pasos >= 1", timeout=READY_MS)
    pg.wait_for_selector("[data-testid=carga]", state="detached", timeout=READY_MS)      # la pantalla de carga ya salió del DOM
    return ctx, pg, errores


def slider(pg, id_, valor):
    b = pg.evaluate(W + ".builds")
    pg.evaluate("""([id, v]) => { const e = document.getElementById(id); e.value = v;
        e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }""", [id_, valor])
    esperar(pg, b)


@pytest.mark.spec("NAV-007")
def test_bolitas_en_la_web(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url)
    # arranque: Lucas x2 y Sofía, 70 mm, copo, dos colores, el motor de la impresora
    s = pg.evaluate(W + ".summary")
    assert s["valid"] and s["sku"] == "Bolitas-2-nombres-x3" and s["total"] == 3 and s["mitades"] == 6
    assert s["motivo"] == "copo" and s["colores"] == "dos" and s["diametro_mm"] == 70
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2\nSofía"
    assert pg.locator(T % "sel-impresora").input_value() == "a1mini"
    assert sorted(pg.evaluate(W + ".viewer.meshes")) == ["DORSO", "FRENTE", "RELIEVE"]
    assert pg.evaluate(W + ".viewer.color") == "#d8261f" and pg.evaluate(W + ".viewer.relieve") == "#f4f1ea"
    assert pg.locator(T % "sel-ver" + " option").count() == 2
    assert pg.locator(T % "por-diseno" + " tbody tr").count() == 2
    # la nota del encastre y las capas con cambio, a la vista
    assert pg.locator(T % "nota-encastre").is_visible()
    nota = pg.locator(T % "nota-encastre").inner_text()
    assert "se probó en una impresión con holgura de 0,20 mm" in nota and "todavía no" not in nota
    assert str(s["capas_color"]) in pg.locator(T % "f-colores").inner_text()
    assert "Cambia de color en unas %d capas" % s["capas_color"] in pg.locator("#colores-hint").inner_text()
    # nombre, motivo y diámetro recalculan
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "inp-nombres").fill("Lucas x2\nSofía\n-")
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.distintos") == 3 and pg.evaluate(W + ".summary.total") == 4
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "sel-motivo").select_option("estrella")
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.motivo") == "estrella"
    slider(pg, "diametro", "80")
    assert pg.evaluate(W + ".summary.diametro_mm") == 80 and pg.locator("#o-diametro").inner_text() == "80 mm"
    slider(pg, "holgura", "0.3")
    assert pg.evaluate(W + ".summary.holgura_mm") == 0.3
    # un color: sin relieve aparte y sin capas con cambio
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "sel-colores").select_option("uno")
    esperar(pg, b)
    assert sorted(pg.evaluate(W + ".viewer.meshes")) == ["DORSO", "FRENTE"]
    assert pg.evaluate(W + ".summary.capas_color") is None and "Un color" in pg.locator(T % "f-colores").locator("xpath=..").inner_text()
    assert not pg.locator(T % "sel-color-letras").is_visible()
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "sel-colores").select_option("dos")
    esperar(pg, b)
    assert pg.locator(T % "sel-color-letras").is_visible()
    pg.locator(T % "sel-color-letras").select_option("#d4a017")
    assert pg.evaluate(W + ".viewer.relieve") == "#d4a017"
    # − y +
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "mas-0").click()
    esperar(pg, b)
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x3\nSofía\n-"
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "menos-0").click()
    esperar(pg, b)
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2\nSofía\n-"
    # una bolita sin texto («Lisa») sigue sin texto al tocar − y +: en la lista queda el guion
    assert "Lisa" in pg.locator(T % "por-diseno").inner_text()
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "mas-2").click()
    esperar(pg, b)
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2\nSofía\n- x2"
    assert pg.evaluate(W + ".summary.nombres[2].nombre") == "-" and pg.evaluate(W + ".summary.total") == 5
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "menos-2").click()
    esperar(pg, b)
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2\nSofía\n-"
    # deshacer restaura el paso anterior (el de la Lisa con +)
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "btn-deshacer").click()
    esperar(pg, b)
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x2\nSofía\n- x2"
    # tanda chica: las dos vistas y los archivos
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "inp-nombres").fill("Lucas x2\nSofía")
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.mitades") == 6
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "modo-placa").click()
    esperar(pg, b)
    assert sum(len(p) for p in pg.evaluate(W + ".summary.placas")) == 6
    assert pg.evaluate(W + ".placaInfo.instancias") >= 1
    assert pg.locator(T % "placa-ant").is_visible() and pg.locator(T % "placa-actual").is_visible()
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "modo-bolita").click()
    esperar(pg, b)
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename.endswith((".3mf", ".zip"))   # varias placas: un zip con un 3MF por placa
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-stl").click()
    assert dl.value.suggested_filename.endswith((".stl", ".zip"))
    # un cambio que llega mientras se arma la descarga no se pierde
    b = pg.evaluate(W + ".builds")
    with pg.expect_download(timeout=READY_MS):
        pg.locator(T % "btn-3mf").click()
        pg.locator(T % "sel-motivo").select_option("rayas")
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.motivo") == "rayas"
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("NAV-007")
def test_la_letra_que_no_entra_se_avisa(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url)
    slider(pg, "diametro", "50")
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "inp-nombres").fill("María Ángeles Muñoz")
    esperar(pg, b)
    assert not pg.evaluate(W + ".summary.valid")
    assert "Muñoz" in pg.locator(T % "avisos").inner_text()
    assert pg.locator(T % "btn-3mf").is_disabled() and pg.locator(T % "btn-stl").is_disabled()
    assert not pg.locator(T % "nota-encastre").is_visible()
    # con un nombre corto vuelve todo
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "inp-nombres").fill("Ana")
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.valid") and pg.locator(T % "btn-3mf").is_enabled()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("NAV-008")
def test_dos_temas_dos_anchos_y_vista_grande(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, 1360, 900, color_scheme="light")
    # se lee el color final: sin transiciones ni apariciones
    pg.evaluate("""() => { document.head.insertAdjacentHTML('beforeend',
        '<style>* { transition: none !important; animation-duration: 0s !important } .tb-entra { opacity: 1 !important; translate: none !important }</style>'); }""")
    pg.locator(T % "modo-placa").click()                       # también las placas dibujadas
    pg.wait_for_function("() => window.__navidad.placaInfo && !window.__navidad.busy", timeout=READY_MS)
    pg.locator(T % "modo-bolita").click()
    pg.wait_for_function("() => window.__navidad.modo === 'bolita' && !window.__navidad.busy", timeout=READY_MS)
    for ancho, alto in ((1360, 900), (390, 844)):
        pg.set_viewport_size({"width": ancho, "height": alto})
        pg.wait_for_timeout(150)
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), (ancho, "scroll horizontal")
        for t in ("light", "dark"):
            pg.evaluate("(t) => { document.documentElement.dataset.theme = t; }", t)
            r = pg.evaluate(CONTRASTE, ["body", True])
            assert r["n"] > 0 and r["min"] >= 4.5, (ancho, t, r["bajos"])
            assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), (ancho, t, "scroll horizontal")
    # vista grande con doble clic
    pg.set_viewport_size({"width": 1280, "height": 900})
    pg.wait_for_timeout(300)
    chico = pg.locator("#viewer canvas").bounding_box()
    pg.locator("#viewer").dblclick(position={"x": 200, "y": 200})
    pg.wait_for_function("document.querySelector('.stage').classList.contains('grande')")
    pg.wait_for_timeout(400)
    grande = pg.locator("#viewer canvas").bounding_box()
    assert grande["width"] > chico["width"] and grande["height"] > chico["height"]
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.querySelector('.stage').classList.contains('grande')")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("NAV-007")
def test_el_cotizador_muestra_el_nombre_como_texto(browser, base_url):
    """Un nombre con HTML se ve tal cual en la cotización y no se ejecuta."""
    ctx, pg, errores = abrir(browser, base_url)
    pg.evaluate("window._x = undefined")
    slider(pg, "diametro", "100")
    b = pg.evaluate(W + ".builds")
    malo = "<img src=x onerror=_x=1>"
    assert len(malo) <= 24
    pg.locator(T % "inp-nombres").fill(malo)
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.valid"), pg.evaluate(W + ".summary.errors")
    assert "renglónes" not in pg.locator(T % "f-letra").inner_text()
    pg.locator(T % "btn-cotizar").click()
    pg.wait_for_selector(T % "cot-gramos", timeout=READY_MS)
    res = pg.locator(T % "cot-resultado")
    assert malo in res.inner_text()
    assert res.locator("img, b#_x").count() == 0
    pg.wait_for_timeout(500)
    assert pg.evaluate("window._x") is None
    ctx.close()


@pytest.mark.spec("NAV-007")
def test_ayudas_de_impresion(browser, base_url):
    """Pegamento, borde y capa fina: lo que hace falta para que la bolita salga bien."""
    ctx, pg, errores = abrir(browser, base_url)
    ayuda = pg.locator(T % "ayuda-impresion").inner_text()
    assert "gota de pegamento" in ayuda and "borde (brim)" in ayuda and "0,12" in ayuda
    assert pg.locator(T % "ayuda-impresion").is_visible()
    ctx.close()
