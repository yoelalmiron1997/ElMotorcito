# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Topper para tortas en la web (TOP-005, TOP-007, TOP-011, TOP-013..015, EXP-003, EXP-005)."""
import json
import re
import time

import pytest

from web_helpers import READY_MS

T = "[data-testid=%s]"


def abrir(browser, base_url, adelanto=False):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    if adelanto:                  # el 3MF adelantado (EXP-005) sólo en los tests que lo miden
        ctx.add_init_script("window.__EDEN_ADELANTO = true;")
    pg = ctx.new_page()
    pg.console_errors = []
    pg.on("console", lambda m: pg.console_errors.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: pg.console_errors.append(str(e)))
    pg.goto(base_url + "topper.html")
    pg.wait_for_function("window.__topper && window.__topper.builds >= 1 && !window.__topper.busy", timeout=READY_MS)
    return pg


def esperar(pg, n):
    pg.wait_for_function("(n) => window.__topper.builds > n && !window.__topper.busy", arg=n, timeout=READY_MS)


@pytest.mark.spec("TOP-005")
def test_topper_en_la_web(browser, base_url):
    pg = abrir(browser, base_url)
    s = pg.evaluate("window.__topper.summary")
    assert s["valid"] and [l["texto"] for l in s["lineas"]] == ["Feliz", "Cumpleaños"]
    assert {l["fuente"] for l in s["lineas"]} == {"great_vibes"}
    v = pg.evaluate("window.__topper.viewer")
    assert v["meshes"] == ["TOPPER"] and v["torta"] and v["parado"]
    assert "sí" in pg.locator(T % "f-unida").inner_text()
    assert pg.locator(T % "sel-fuente-1" + " option").count() == 16
    # nombre en la línea 3
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "linea-3").fill("Sofi")
    esperar(pg, b)
    assert [l["texto"] for l in pg.evaluate("window.__topper.summary.lineas")] == ["Feliz", "Cumpleaños", "Sofi"]
    # dos colores: base + letras
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "sel-estilo").select_option("doble")
    esperar(pg, b)
    assert pg.evaluate("window.__topper.viewer.meshes") == ["TOPPER", "LETRAS"]
    assert pg.locator(T % "btn-stl-letras").is_visible() and pg.locator(T % "sl-letras").is_visible()
    assert pg.evaluate("window.__topper.viewer.numero") == ["NUMERO", "NUMERO_LETRAS"]
    assert "cambiá el filamento" in pg.locator(T % "f-colores").inner_text()
    # misma altura (AMS)
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "sel-estilo").select_option("ams")
    esperar(pg, b)
    assert "AMS" in pg.locator(T % "f-colores").inner_text()
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "sel-estilo").select_option("doble")
    esperar(pg, b)
    # marco
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "sel-marco").select_option("corazon")
    esperar(pg, b)
    assert pg.evaluate("window.__topper.summary.marco") == "corazon"
    # plano (como se imprime) y de vuelta en la torta
    pg.locator(T % "chk-torta").uncheck()
    v = pg.evaluate("window.__topper.viewer")
    assert not v["torta"] and not v["parado"]
    pg.locator(T % "chk-torta").check()
    assert pg.evaluate("window.__topper.viewer.parado")
    # descargas
    for btn, fin in (("btn-stl", "_TOPPER.stl"), ("btn-stl-letras", "_LETRAS.stl"), ("btn-3mf", "-1.3mf")):
        with pg.expect_download(timeout=READY_MS) as dl:
            pg.locator(T % btn).click()
        assert dl.value.suggested_filename.startswith("Topper-Feliz-Cumpleanos-Sofi")
        assert dl.value.suggested_filename.endswith(fin)
    for btn, nombre in (("btn-stl-numero", "Numero-1_NUMERO.stl"), ("btn-stl-numero-letras", "Numero-1_NUMERO_LETRAS.stl")):
        with pg.expect_download(timeout=READY_MS) as dl:
            pg.locator(T % btn).click()
        assert dl.value.suggested_filename == nombre
    # un carácter que la tipografía no tiene: error en español, sin romper la página
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "linea-3").fill("Sofi ☃")
    esperar(pg, b)
    assert "no están en la tipografía" in pg.locator(T % "estado").inner_text()
    assert not pg.console_errors, pg.console_errors
    pg.context.close()


@pytest.mark.spec("TOP-005")
def test_tarjeta_topper_en_el_inicio(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script("try { localStorage.setItem('tb-popup-macetas', '1') } catch (e) {}")
    pg.goto(base_url + "herramientas.html")
    card = pg.locator(T % "tool-topper")
    assert card.is_visible() and "Topper para tortas" in card.inner_text()
    pg.wait_for_function("document.querySelector('[data-testid=tool-imagen-topper]').naturalWidth > 0")
    card.click()
    assert pg.locator(T % "popup-topper").is_visible()
    assert pg.locator(T % "abrir-topper").get_attribute("href") == "topper.html"
    ctx.close()


@pytest.mark.spec("TOP-007")
def test_torta_y_modo_cumpleanos(browser, base_url):
    pg = abrir(browser, base_url)
    pg.wait_for_function("!window.__topper.viewer.entrando", timeout=READY_MS)
    m0 = pg.evaluate("window.__topperMedir()")
    assert m0["tortaPiso"] == pytest.approx(0, abs=0.5)
    largo = pg.evaluate("+document.getElementById('largo').value")
    assert m0["topperAbajo"] == pytest.approx(m0["tortaArriba"] - 0.4 * largo, abs=1.0)   # clavado 40 %
    # con el nombre: la torta no se mueve y el topper crece para arriba
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "linea-3").fill("Sofi")
    esperar(pg, b)
    v = pg.evaluate("window.__topper.viewer")
    assert v["entrando"] and v["topperZ"] > v["zFinal"]                    # el topper entra desde arriba
    pg.wait_for_function("!window.__topper.viewer.entrando", timeout=READY_MS)
    m1 = pg.evaluate("window.__topperMedir()")
    assert m1["tortaPiso"] == pytest.approx(m0["tortaPiso"], abs=0.5)
    assert m1["tortaArriba"] == pytest.approx(m0["tortaArriba"], abs=0.5)
    assert m1["topperArriba"] > m0["topperArriba"] + 10
    # modo cumpleaños
    pg.locator(T % "btn-fiesta").click()
    v = pg.evaluate("window.__topper.viewer")
    assert v["fiesta"] and v["llamas"] == 4 and v["rafagas"] == 2 and v["confeti"] >= 400
    pg.wait_for_function("window.__topper.viewer.apoyados > 100", timeout=READY_MS)
    assert pg.evaluate("window.__topperViewer.controls.autoRotate")
    pg.locator(T % "btn-fiesta").click()
    v = pg.evaluate("window.__topper.viewer")
    assert not v["fiesta"] and v["confeti"] == 0 and v["llamas"] == 0
    assert not pg.console_errors, pg.console_errors
    pg.context.close()


@pytest.mark.spec("TOP-011")
def test_tortas_con_topper_y_numero(browser, base_url):
    pg = abrir(browser, base_url)
    assert pg.evaluate("window.__topper.viewer.numero") == ["NUMERO"]          # el número, por defecto
    opciones = pg.locator(T % "sel-torta-tipo" + " option").evaluate_all("os => os.map(o => o.value)")
    assert opciones == ["crema", "chocolate", "chocotorta", "oreo", "pastafrola", "rogel", "frutillas", "selva"]
    largo = pg.evaluate("+document.getElementById('largo').value")
    for tipo in opciones:
        pg.locator(T % "sel-torta-tipo").select_option(tipo)
        pg.wait_for_function("!window.__topper.viewer.entrando", timeout=READY_MS)
        v = pg.evaluate("window.__topper.viewer")
        assert v["tortaTipo"] == tipo and v["clavadas"] == 2
        m = pg.evaluate("window.__topperMedir()")
        prof = min(0.4 * largo, m["tortaArriba"] - 7 - 6)
        assert m["tortaPiso"] == pytest.approx(0, abs=0.5), tipo
        assert m["topperAbajo"] == pytest.approx(m["tortaArriba"] - prof, abs=1.0), tipo
        assert m["numeroAbajo"] == pytest.approx(m["tortaArriba"] - prof, abs=1.0), tipo
        assert m["numeroX"][0] > m["topperX"][1], tipo                        # al lado, sin encimarse
    # el número cambia sólo (no se recalcula el topper)
    b, nb = pg.evaluate("[window.__topper.builds, window.__topper.numBuilds]")
    pg.locator(T % "inp-numero").fill("18")
    esperar(pg, b)
    assert pg.evaluate("window.__topper.summaryNum.numero") == "18"
    assert pg.evaluate("window.__topper.numBuilds") == nb + 1
    # modo cumpleaños en la chocotorta (rectangular): el confeti se apoya
    pg.locator(T % "sel-torta-tipo").select_option("chocotorta")
    pg.locator(T % "btn-fiesta").click()
    pg.wait_for_function("window.__topper.viewer.apoyados > 100", timeout=READY_MS)
    # sin número
    pg.locator(T % "chk-numero").uncheck()
    assert pg.evaluate("window.__topper.viewer.numero") == []
    assert not pg.locator(T % "btn-stl-numero").is_visible()
    assert not pg.console_errors, pg.console_errors
    pg.context.close()


@pytest.mark.spec("TOP-013")
def test_adornos_en_la_web(browser, base_url):
    pg = abrir(browser, base_url)
    ops = pg.locator(T % "sel-adorno" + " option")
    assert ops.count() == 7
    ids = [ops.nth(i).get_attribute("value") for i in range(ops.count())]
    assert ids[0] == "ninguno" and "estrellas" in ids and "globo" in ids
    b = pg.evaluate("window.__topper.builds")
    pg.locator(T % "sel-estilo").select_option("doble")
    esperar(pg, b)
    for a in ids[1:]:
        b = pg.evaluate("window.__topper.builds")
        pg.locator(T % "sel-adorno").select_option(a)
        esperar(pg, b)
        s = pg.evaluate("window.__topper.summary")
        assert s["valid"] and s["adorno"] == a, a
        assert pg.evaluate("window.__topper.viewer.meshes") == ["TOPPER", "LETRAS"]
    assert not pg.console_errors, pg.console_errors


@pytest.mark.spec("TOP-014")
def test_tipos_de_topper(browser, base_url):
    pg = abrir(browser, base_url)
    tipos = pg.locator("[data-testid=tipos] .tipo")
    assert tipos.count() == 8
    # todas las miniaturas cargan
    pg.wait_for_function("[...document.querySelectorAll('#tipos img')].every((i) => i.complete && i.naturalWidth > 0)",
                         timeout=READY_MS)
    for t, adorno, marco, linea1 in (("redondo", "estrellas", "circulo", "Feliz"), ("globo", "globo", "ninguno", "Feliz"),
                                      ("felicidades", "filete", "ninguno", "Felicidades")):
        b = pg.evaluate("window.__topper.builds")
        pg.locator(T % ("tipo-" + t)).click()
        esperar(pg, b)
        s = pg.evaluate("window.__topper.summary")
        assert s["valid"] and s["adorno"] == adorno and s["marco"] == marco, t
        assert s["lineas"][0]["texto"] == linea1
        assert pg.locator(T % ("tipo-" + t)).get_attribute("aria-pressed") == "true"
        assert pg.evaluate("window.__topper.viewer.meshes") == ["TOPPER", "LETRAS"]
    assert pg.evaluate("window.__topper.viewer.letras") == "#f4f1ea"
    assert not pg.console_errors, pg.console_errors


@pytest.mark.spec("TOP-015")
def test_normales_con_pliegue(browser, base_url):
    pg = abrir(browser, base_url)
    r = pg.evaluate("""() => { const v = window.__topperViewer; let ok = 0, n = 0;
      v.model.traverse((o) => { if (o.isMesh && /^(TOPPER|LETRAS|NUMERO)/.test(o.name)) { n++;
        if (!o.geometry.index && o.geometry.attributes.normal) ok++; } });
      return [ok, n]; }""")
    assert r[1] >= 1 and r[0] == r[1]


@pytest.mark.spec("EXP-003")
def test_modal_al_exportar(browser, base_url):
    pg = abrir(browser, base_url)
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
        m = pg.locator(T % "exportando")
        m.wait_for(state="visible")
        assert "Generando el 3MF" in pg.locator(T % "exportando-titulo").inner_text()
        assert pg.evaluate("document.querySelector('[data-testid=exportando-previa]').src.startsWith('data:image/jpeg')")
        assert pg.evaluate("document.querySelector('[data-testid=exportando]').open")
    nombre = dl.value.suggested_filename
    pg.wait_for_function("document.querySelector('[data-testid=exportando-pct]').textContent === '100 %'")
    assert "¡Listo!" in pg.locator(T % "exportando-titulo").inner_text()
    assert nombre in pg.locator(T % "exportando-msg").inner_text()
    pg.wait_for_function("!document.querySelector('[data-testid=exportando]').open", timeout=5000)
    assert not pg.console_errors, pg.console_errors


def _modelo(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        x = z.read("3D/3dmodel.model").decode()
    return re.sub(r'<metadata name="CreationDate">[^<]*</metadata>', "", x)


@pytest.mark.spec("EXP-005")
def test_3mf_adelantado(browser, base_url, tmp_path):
    pg = abrir(browser, base_url, adelanto=True)
    pg.wait_for_function("window.__exportador && window.__exportador.info.hechos >= 1", timeout=READY_MS)
    t0 = time.time()
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    rapido = time.time() - t0
    pg.wait_for_function("document.querySelector('[data-testid=exportando-pct]').textContent === '100 %'")
    assert "¡Listo!" in pg.locator(T % "exportando-titulo").inner_text()
    assert pg.evaluate("window.__exportador.info.usados") == 1
    assert rapido < 1.5, rapido
    adelantado = tmp_path / "a.3mf"
    dl.value.save_as(adelantado)
    # el mismo archivo que arma el motor de la página
    normal = pg.evaluate("""async () => {
      const w = new Worker('topper-worker.js'); let id = 0; const pend = {};
      w.onmessage = (e) => pend[e.data.id] && pend[e.data.id](e.data);
      const call = (type, o) => new Promise((r) => { const i = ++id; pend[i] = r; w.postMessage({ id: i, type, ...o }); });
      await call('init', {});
      const r = await call('3mf', { opts: window.__topper.builtOpts });
      return Array.from(new Uint8Array(r.result.data));
    }""")
    (tmp_path / "b.3mf").write_bytes(bytes(normal))
    assert _modelo(adelantado) == _modelo(tmp_path / "b.3mf")
    assert not pg.console_errors, pg.console_errors


@pytest.mark.spec("EXP-005")
def test_3mf_adelantado_cambia_con_el_texto(browser, base_url):
    pg = abrir(browser, base_url, adelanto=True)
    pg.wait_for_function("window.__exportador && window.__exportador.info.hechos >= 1", timeout=READY_MS)
    n = pg.evaluate("window.__topper.builds")
    pg.locator(T % "linea-3").fill("Sofi")
    esperar(pg, n)
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert "Sofi" in dl.value.suggested_filename or pg.evaluate("window.__exportador.info.usados") == 0
    assert pg.evaluate("window.__exportador.info.usados") == 0     # lo viejo no sirve: se armó de nuevo
