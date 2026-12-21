# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Editor web y descargas del sello de rodillo (ROD-003)."""
import json
import re
import struct
import zipfile

import pytest


@pytest.mark.spec("ROD-002", "ROD-003")
def test_editor_largo_variable_y_descargas(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    page = ctx.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(base_url + "rodillo.html")
    page.wait_for_function("window.__rodillo && __rodillo.ready && __rodillo.builds > 0 && !__rodillo.busy", timeout=60_000)
    assert "60 mm" in page.locator("[data-testid=resumen]").inner_text()
    assert page.get_by_test_id("shell-rail").is_visible()
    assert page.get_by_test_id("buscar").is_visible()
    page.set_viewport_size({"width": 360, "height": 740})
    assert page.get_by_test_id("shell-bottom").is_visible()
    assert page.get_by_test_id("btn-3mf").bounding_box()["y"] < page.locator(".rd-stage").bounding_box()["y"]
    page.set_viewport_size({"width": 1280, "height": 900})

    builds = page.evaluate("__rodillo.builds")
    page.locator("[data-testid=largo-rodillo]").fill("120")
    page.wait_for_function("n => __rodillo.builds > n && !__rodillo.busy", arg=builds, timeout=60_000)
    assert page.evaluate("__rodillo.result.summary.width") == 120
    bridge = page.evaluate("""() => { const p=__rodillo.result.parts.find(p=>p.name==='mango_encastrable').mesh.v;
      const x=[]; for(let i=0;i<p.length;i+=3)x.push(p[i]); return Math.max(...x)-Math.min(...x); }""")
    assert bridge == pytest.approx(129.1)

    with page.expect_download(timeout=60_000) as dl:
        page.locator("[data-testid=btn-stl]").click()
    data = open(dl.value.path(), "rb").read()
    assert dl.value.suggested_filename == "rodillo_logo_D56_L120mm.stl"
    assert len(data) == 84 + int.from_bytes(data[80:84], "little") * 50

    def altura(stl):
        zs = [z for tri in struct.iter_unpack("<12fH", stl[84:]) for z in tri[5:12:3]]
        return min(zs), max(zs)

    assert altura(data) == pytest.approx((0, 120))
    with page.expect_download(timeout=60_000) as dl:
        page.locator("[data-testid=btn-mango]").click()
    assert dl.value.suggested_filename == "mango_encastrable_L120mm.stl"
    assert altura(open(dl.value.path(), "rb").read()) == pytest.approx((0, 12))

    with page.expect_download(timeout=60_000) as dl:
        page.locator("[data-testid=btn-3mf]").click()
    with zipfile.ZipFile(dl.value.path()) as z:
        model = z.read("3D/3dmodel.model").decode()
        cfg = z.read("Metadata/model_settings.config").decode()
        piezas = z.read("3D/Objects/object_1.model").decode()
    assert '<metadata name="Title">Sello de rodillo El Motorcito</metadata>' in model
    assert {"rodillo_logo", "mango_encastrable"} <= set(re.findall(r'key="name" value="([^"]+)"', cfg))
    for eje in "xyz":
        valores = [float(v) for v in re.findall(r' %s="([-.\d]+)"' % eje, piezas)]
        assert min(valores) >= -0.001
        assert max(valores) <= 180
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("ROD-003")
def test_tarjeta_del_catalogo(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.goto(base_url)
    card = page.locator("[data-testid=card-rodillo]")
    assert card.is_visible() and "Sello de rodillo" in card.inner_text()
    assert card.locator("img").first.get_attribute("src").endswith("rodillo_600.jpg")
    page.locator("[data-testid=tool-rodillo]").click()
    assert page.locator("[data-testid=popup-rodillo]").is_visible()
    assert page.locator("[data-testid=abrir-rodillo]").get_attribute("href") == "rodillo.html"
    ctx.close()


@pytest.mark.spec("ROD-001", "ROD-003")
def test_estampa_legible_con_fondo_blanco_o_transparente(browser, base_url):
    ctx = browser.new_context()
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role:'sin-cuentas'}")
    page = ctx.new_page()
    page.goto(base_url + "rodillo.html")
    page.wait_for_function("window.__rodillo?.builds > 0")
    page.locator("#stamp").click()
    assert page.locator("#print").is_visible()
    page.locator("#repeats").fill("3")
    page.wait_for_function("__rodillo.summary?.repeats === 3")
    for bg in ('<rect width="200" height="100" fill="white"/>', ''):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">' + bg +
               '<path d="M20 10H180V25H40V43H120V58H40V90H20Z"/></svg>')
        n = page.evaluate("__rodillo.builds")
        page.locator("#file").set_input_files(dict(name="F.svg", mimeType="image/svg+xml", buffer=svg.encode()))
        page.wait_for_function("n => __rodillo.builds > n", arg=n)
        assert page.evaluate("""() => {
          const {width,arc,logoWidth,logoHeight} = __rodillo.summary;
          const ink = document.querySelector('#ink');
          for (let i=0; i<3; i++) {
            const hit = (x,y) => ink.isPointInFill(new DOMPoint(width/2+(x-.5)*logoWidth,
              arc*(i+.5)+(y-.5)*logoHeight));
            if (!hit(.15,.8) || !hit(.8,.17) || hit(.8,.8) || hit(.02,.02)) return false;
          }
          return logoWidth === 2*logoHeight;
        }""")
    page.locator("#solid").click()
    assert not page.locator("#print").is_visible()
    ctx.close()

@pytest.mark.spec("ROD-001", "ROD-003")
def test_tamano_logo_no_cambia_el_rodillo(browser, base_url):
    ctx = browser.new_context()
    page = ctx.new_page()
    page.goto(base_url + "rodillo.html")
    page.wait_for_function("window.__rodillo?.builds > 0")
    page.locator("#stamp").click()
    size = page.locator("#logo-size")
    measure = "() => document.querySelector('#ink').getBBox().width"
    initial = page.evaluate(measure)
    for percent in [50, 125]:
        size.fill(str(percent))
        page.wait_for_function("n => __rodillo.summary?.percent === n && !__rodillo.busy", arg=percent)
        assert page.evaluate(measure) == pytest.approx(initial * percent / 100, abs=0.4)
        assert page.evaluate("__rodillo.summary.width") == 60
    page.locator("#reset-size").click()
    page.wait_for_function("__rodillo.summary?.percent === 100 && !__rodillo.busy")
    assert page.evaluate(measure) == pytest.approx(initial)
    ctx.close()
