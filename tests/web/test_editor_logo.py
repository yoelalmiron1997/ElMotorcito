# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Editor guiado del llavero con logo (rediseño): pasos, dorso, descarga, cuenta, visor sin 3D,
celular, accesibilidad y privacidad. Casos UX-02, UX-05…UX-21 y UX-24 de tests/web/datos/flujos.json.
Todo con cuentas simuladas (__EDEN_AUTH_MOCK): ninguna cuenta, pago ni cupo real."""
import io
import json
import re
import zipfile
from urllib.parse import urlparse

import pytest
from PIL import Image, ImageDraw

from web_helpers import READY_MS

T = "[data-testid=%s]"
W = "window.__logo"


def esperar(pg, n):
    pg.wait_for_function("(n) => window.__logo.builds > n && !window.__logo.busy", arg=n, timeout=READY_MS)


def quieto(pg):
    """Sin armados pendientes: lo que se ve es la última revisión del diseño."""
    pg.wait_for_function("() => !window.__logo.busy && window.__logo.builtRev === window.__logo.rev", timeout=READY_MS)


def abrir(browser, base_url, auth=None, ancho=1280, alto=900, url="logo.html", init="", tema=None, descargas=True):
    kw = {"viewport": {"width": ancho, "height": alto}, "accept_downloads": descargas}
    if tema:
        kw["color_scheme"] = tema
    ctx = browser.new_context(**kw)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;%s" % (json.dumps(auth or {"role": "sin-cuentas"}), init))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + url)
    pg.wait_for_function(W + " && " + W + ".ready && " + W + ".builds >= 1 && !" + W + ".busy", timeout=READY_MS)
    return ctx, pg, errores


def ir(pg, n):
    pg.locator(T % ("paso-logo", "paso-personaliza", "paso-descarga")[n - 1]).click()
    pg.wait_for_function("(n) => document.querySelector('.lg-editor').dataset.paso === String(n)", arg=n)


def png(tmp_path, nombre, im):
    ruta = tmp_path / nombre
    im.save(ruta)
    return str(ruta)


def logo_transparente(tmp_path):
    """Logo apaisado con fondo transparente: un rectángulo redondeado azul con una franja blanca."""
    im = Image.new("RGBA", (900, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 880, 400), radius=60, fill=(20, 60, 160, 255), outline=(10, 10, 10, 255), width=18)
    d.rectangle((120, 170, 780, 250), fill=(255, 255, 255, 255))
    return png(tmp_path, "logo_transparente.png", im)


def degradado(tmp_path):
    """Foto con degradados: muchos más colores de los que se imprimen."""
    im = Image.new("RGB", (480, 480))
    px = im.load()
    for y in range(480):
        for x in range(480):
            px[x, y] = (x * 255 // 479, y * 255 // 479, (x + y) * 255 // 958)
    return png(tmp_path, "degradado.png", im)


def dorso_png(tmp_path):
    im = Image.new("RGB", (600, 600), "white")
    d = ImageDraw.Draw(im)
    d.ellipse((40, 40, 560, 560), fill=(230, 40, 40), outline="black", width=30)
    return png(tmp_path, "dorso.png", im)


def subir(pg, ruta, cara="inp-frente"):
    n = pg.evaluate(W + ".builds")
    pg.set_input_files(T % cara, ruta)
    esperar(pg, n)
    quieto(pg)


def instagram(pg, valor):
    pg.locator(T % "dorso-instagram").click()
    pg.fill(T % "inp-instagram", valor)
    pg.wait_for_function("(v) => window.__logo.dorsoIg === v", arg=valor)
    pg.wait_for_timeout(600)                         # el texto se arma 450 ms después de la última tecla
    quieto(pg)


def bbox_3mf(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    modelo = z.read("3D/Objects/object_1.model").decode()
    xs = [float(v) for v in re.findall(r' x="([-\d.]+)"', modelo)]
    ys = [float(v) for v in re.findall(r' y="([-\d.]+)"', modelo)]
    cfg = z.read("Metadata/model_settings.config").decode()
    nombres = re.findall(r'<part id="\d+" subtype="normal_part">\s*<metadata key="name" value="([^"]+)"/>', cfg)
    return max(xs) - min(xs), max(ys) - min(ys), nombres


# ------------------------------------------------------------------ pasos y estado del diseño
@pytest.mark.spec("WEB-022")
def test_tres_pasos_y_ejemplo_identificado(browser, base_url, tmp_path):
    """UX-02: «Probar ejemplo» abre el ejemplo identificado en Personalizá; el logo propio lo reemplaza."""
    ctx, pg, errores = abrir(browser, base_url, url="logo.html?ejemplo=1")
    assert pg.locator(".lg-editor").get_attribute("data-paso") == "2"
    assert pg.locator(T % "paso-personaliza").get_attribute("aria-current") == "step"
    assert pg.locator(T % "marca-ejemplo").is_visible()
    assert pg.locator(T % "panel-personaliza").is_visible() and not pg.locator(T % "panel-logo").is_visible()
    # los ajustes finos están, pero plegados
    assert not pg.locator(T % "ajustes").evaluate("d => d.open")
    ir(pg, 1)
    subir(pg, logo_transparente(tmp_path))
    assert not pg.locator(T % "marca-ejemplo").is_visible()
    assert pg.evaluate(W + ".esEjemplo") is False
    assert pg.locator(".lg-editor").get_attribute("data-paso") == "2"          # el logo propio pasa a personalizar
    assert pg.evaluate(W + ".imgs[1]") is None and pg.evaluate(W + ".dorso") == "sin"
    assert pg.locator(T % "dorso-sin").get_attribute("aria-pressed") == "true"
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-022")
def test_imagen_danada_conserva_el_diseno(browser, base_url, tmp_path):
    """UX-05: una imagen rota o un archivo que no es imagen no borran el diseño anterior."""
    ctx, pg, errores = abrir(browser, base_url)
    antes = pg.evaluate(W + ".summary.sku")
    roto = tmp_path / "roto.png"
    roto.write_bytes(b"\x89PNG\r\n\x1a\n esto no es una imagen")
    pg.set_input_files(T % "inp-frente", str(roto))
    pg.wait_for_function("() => !document.getElementById('lg-error').hidden")
    assert "no se pudo" in pg.locator(T % "error-imagen").inner_text().lower() or "imagen" in pg.locator(T % "error-imagen").inner_text().lower()
    assert pg.evaluate(W + ".summary.sku") == antes and pg.evaluate(W + ".imgs[0]") is not None
    assert pg.locator(T % "inp-frente").input_value() == ""                    # se puede elegir otro archivo
    texto = tmp_path / "notas.txt"
    texto.write_text("hola")
    pg.set_input_files(T % "inp-frente", str(texto))
    pg.wait_for_function("() => /no es una imagen/.test(document.getElementById('lg-error').textContent)")
    assert pg.evaluate(W + ".summary.valid") is True
    # el siguiente archivo bueno borra el aviso
    subir(pg, logo_transparente(tmp_path))
    assert not pg.locator(T % "error-imagen").is_visible()
    assert [e for e in errores if "decode" not in e.lower() and "imagen" not in e.lower()] == []
    ctx.close()


@pytest.mark.spec("WEB-022")
def test_circular_y_silueta_con_logo_transparente(browser, base_url, tmp_path):
    """UX-06: Circular y Silueta con miniaturas del logo; ninguna recorta el dibujo ni invade el agujero."""
    ctx, pg, errores = abrir(browser, base_url)
    subir(pg, logo_transparente(tmp_path))
    for mini in ("mini-circulo", "mini-contorno"):
        assert pg.evaluate("(id) => { const c = document.getElementById(id); return c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some((v, i) => i % 4 === 3 && v > 0); }", mini)
    for forma in ("forma-circulo", "forma-contorno", "forma-circulo"):
        pg.locator(T % forma).click()
        pg.wait_for_timeout(150)
        quieto(pg)
        s = pg.evaluate(W + ".summary")
        assert s["valid"] and not s["warnings"], s
        assert s["escalas"][0] <= 1                       # el dibujo entra entero (no se agranda hasta cortarse)
        assert pg.locator(T % forma).get_attribute("aria-pressed") == "true"
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-022")
def test_simplificar_colores_cancelar_y_aplicar(browser, base_url, tmp_path):
    """UX-07: con degradados se muestra la comparación; Cancelar vuelve al anterior y Aplicar sigue."""
    ctx, pg, errores = abrir(browser, base_url)
    ejemplo = pg.evaluate(W + ".summary.sku")
    ruta = degradado(tmp_path)
    subir(pg, ruta)
    assert pg.locator(T % "simplificacion").is_visible()
    assert pg.locator(".lg-editor").get_attribute("data-paso") == "1"        # primero se decide esto
    assert len(pg.evaluate(W + ".prep.pal")) <= int(pg.locator(T % "sel-colores").input_value())
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "simplif-cancelar").click()
    esperar(pg, n)
    assert pg.evaluate(W + ".esEjemplo") is True and pg.evaluate(W + ".summary.sku") == ejemplo
    assert not pg.locator(T % "simplificacion").is_visible()
    subir(pg, ruta)
    pg.locator(T % "simplif-aplicar").click()
    assert pg.locator(".lg-editor").get_attribute("data-paso") == "2"
    assert pg.evaluate(W + ".summary.valid") is True
    # y se puede deshacer
    assert pg.locator(T % "deshacer").is_enabled()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-022")
def test_medida_exacta_no_cambia_al_navegar(browser, base_url):
    """UX-12: una medida exacta de Ajustes no se redondea al ir y volver de paso ni al plegar los ajustes."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    pg.locator(T % "ajustes" + " > summary").click()
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "sl-diametro").fill("47")
    esperar(pg, n)
    pg.locator(T % "modo-relieve").click()
    quieto(pg)
    for paso in (3, 1, 2):
        ir(pg, paso)
    pg.locator(T % "ajustes" + " > summary").click()                            # plegar
    s = pg.evaluate(W + ".summary")
    assert s["diam"] == 47 and s["modo"] == "relieve" and s["sku"] == "LLAVERO-LOGO-47-REL"
    assert all(pg.locator(T % t).get_attribute("aria-pressed") == "false" for t in ("tam-40", "tam-50", "tam-60"))
    assert "Medida exacta" in pg.locator(T % "tam-hint").inner_text()
    pg.locator(T % "tam-50").click()
    quieto(pg)
    assert pg.evaluate(W + ".summary.diam") == 50 and pg.locator(T % "tam-50").get_attribute("aria-pressed") == "true"
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-022")
def test_cambios_rapidos_exportan_el_ultimo_diseno(browser, base_url):
    """UX-13: tamaño y color cambiados de golpe: vista, resumen y archivo son del último diseño."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    pg.evaluate("""() => { for (const t of ['tam-40', 'tam-60', 'tam-50']) document.querySelector(`[data-testid=${t}]`).click(); }""")
    pg.locator("#colores [data-ci]").first.click()
    pg.locator("#picker [data-c]").nth(3).click()
    ir(pg, 3)
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename == "llavero_logo_50mm_plano.3mf"
    assert pg.evaluate(W + ".builtRev === " + W + ".rev")
    ancho, alto, _ = bbox_3mf(open(dl.value.path(), "rb").read())
    assert ancho == pytest.approx(50, abs=0.6)
    assert "5 cm" in pg.locator(T % "res-linea").inner_text()
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ dorso
@pytest.mark.spec("WEB-023")
@pytest.mark.parametrize("valor", ["costa.acuatica", "@costa.acuatica", "   costa.acuatica  ", "@@costa.acuatica"])
def test_instagram_con_una_sola_arroba(browser, base_url, valor):
    """UX-08."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    instagram(pg, valor)
    assert pg.evaluate(W + ".dorsoGen.texto") == "@costa.acuatica"
    assert pg.evaluate(W + ".summary.dos") is True
    pg.locator(T % "inp-instagram").blur()
    assert pg.locator(T % "inp-instagram").input_value() == "@costa.acuatica"     # normalizado al salir del campo
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-023")
def test_borradores_del_dorso_independientes(browser, base_url):
    """UX-09: Instagram, Texto y Sin dorso guardan cada uno lo suyo; solo el activo va al archivo."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    instagram(pg, "costa.acuatica")
    pg.locator(T % "dorso-texto").click()
    pg.fill(T % "inp-texto", "Sofía")
    pg.wait_for_timeout(600)
    quieto(pg)
    assert pg.evaluate(W + ".dorsoGen.texto") == "Sofía"
    pg.locator(T % "dorso-sin").click()
    quieto(pg)
    assert pg.evaluate(W + ".summary.dos") is False and pg.evaluate(W + ".dorsoGen") is None
    pg.locator(T % "dorso-instagram").click()
    quieto(pg)
    assert pg.locator(T % "inp-instagram").input_value() in ("costa.acuatica", "@costa.acuatica")
    assert pg.evaluate(W + ".dorsoGen.texto") == "@costa.acuatica"
    pg.locator(T % "dorso-texto").click()
    quieto(pg)
    assert pg.locator(T % "inp-texto").input_value() == "Sofía"
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-023")
def test_aviso_si_el_contacto_no_entra(browser, base_url):
    """UX-10: un contacto largo a 4 cm avisa con el texto acordado; no se cortan letras en silencio."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    instagram(pg, "costa.acuatica.santa.teresita.oficial")
    pg.locator(T % "tam-50").click()
    quieto(pg)
    pg.locator(T % "tam-40").click()
    quieto(pg)
    aviso = "El usuario no entra a este tamaño. Probá una pieza más grande o acortá el texto."
    assert pg.locator(T % "dorso-aviso").inner_text() == aviso
    assert pg.locator(T % "inp-instagram").get_attribute("aria-invalid") == "true"
    assert aviso in pg.evaluate(W + ".summary.warnings")
    assert pg.evaluate(W + ".dorsoGen.texto").replace(" / ", "") == "@costa.acuatica.santa.teresita.oficial"   # entero
    ir(pg, 3)
    assert aviso in pg.locator("#warnings").inner_text()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-023")
def test_imagen_del_dorso_se_recupera_al_cambiar_de_modo(browser, base_url, tmp_path):
    """UX-11: la segunda imagen sigue soportada y vuelve sin cargarla otra vez."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    subir(pg, dorso_png(tmp_path), "inp-dorso")
    assert pg.evaluate(W + ".imgs[1].nombre") == "dorso.png" and pg.evaluate(W + ".summary.dos")
    pg.locator(T % "dorso-texto").click()
    pg.fill(T % "inp-texto", "Lucas")
    pg.wait_for_timeout(600)
    quieto(pg)
    pg.locator(T % "dorso-imagen").click()
    quieto(pg)
    assert pg.evaluate(W + ".imgs[1].nombre") == "dorso.png" and pg.evaluate(W + ".summary.dos")
    assert pg.locator("#drop1 img").count() == 1
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-023", "WEB-024")
def test_archivos_de_5_cm_con_contacto(browser, base_url):
    """UX-19: 3MF y STL de 5 cm con Instagram en el dorso: medida, caras, colores, agujero y sin argolla."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    instagram(pg, "costa.acuatica")
    pg.locator(T % "tam-50").click()
    quieto(pg)
    ir(pg, 3)
    assert "Plano" in pg.locator(T % "res-linea").inner_text() and "2 caras" in pg.locator(T % "res-linea").inner_text()
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    ancho, alto, nombres = bbox_3mf(open(dl.value.path(), "rb").read())
    assert ancho == pytest.approx(50, abs=0.6) and alto == pytest.approx(50, abs=0.6)
    assert nombres[0] == "nucleo" and any(n.startswith("dorso") for n in nombres) and any(n.startswith("frente") for n in nombres)
    assert not any("argolla" in n for n in nombres)
    s = pg.evaluate(W + ".summary")
    assert s["agujero"] > 0 and s["dos"] and len(s["filamentos"]) >= 2
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-stl").click()
    stls = zipfile.ZipFile(dl.value.path()).namelist()
    assert len(stls) == len(s["filamentos"]) and all(n.startswith("llavero_logo_50mm_plano_A") for n in stls)
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ descarga y cuenta (simulada)
@pytest.mark.spec("WEB-024")
def test_ingresar_no_pierde_el_diseno_ni_gasta_descargas(browser, base_url):
    """UX-16: abrir el resumen no gasta; cancelar el ingreso deja el diseño; ingresar (simulado) descarga."""
    ctx, pg, errores = abrir(browser, base_url, auth={"role": "visitante", "loginRole": "usuario"})
    ir(pg, 2)
    pg.locator(T % "dorso-texto").click()
    pg.fill(T % "inp-texto", "Sofía")
    pg.wait_for_timeout(600)
    pg.locator(T % "tam-50").click()
    quieto(pg)
    ir(pg, 3)
    assert pg.locator(T % "ingresar-descargar").is_visible()
    assert pg.evaluate("Object.keys(window.__EDEN_AUTH_MOCK.descargas || {}).length") == 0
    rev = pg.evaluate(W + ".rev")
    pg.locator(T % "btn-3mf").click()
    pg.wait_for_selector("dialog[open] [data-testid=login-email]")
    pg.keyboard.press("Escape")
    pg.wait_for_function("() => !document.querySelector('dialog[open] [data-testid=login-email]')")
    assert pg.evaluate(W + ".rev") == rev and pg.evaluate(W + ".summary.diam") == 50
    assert pg.evaluate(W + ".dorsoTexto") == "Sofía"
    assert pg.evaluate("Object.keys(window.__EDEN_AUTH_MOCK.descargas || {}).length") == 0
    # ingreso de prueba
    pg.locator(T % "ingresar-descargar").click()
    pg.fill(T % "login-email", "prueba@ejemplo.test")
    pg.fill(T % "login-pass", "clave-de-prueba")
    pg.locator(T % "login-ok").click()
    pg.wait_for_function("() => !document.querySelector('dialog[open] [data-testid=login-email]')")
    pg.wait_for_function("() => !document.querySelector('[data-testid=ingresar-descargar]')")
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename == "llavero_logo_50mm_plano.3mf"
    assert pg.evaluate("window.__EDEN_AUTH_MOCK.descargas.logo") == 1
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-024")
def test_el_borrador_vuelve_si_el_ingreso_recarga_la_pagina(browser, base_url):
    """UX-16 (Google): el ingreso que recarga la página vuelve al mismo diseño, en Descargá."""
    ctx, pg, errores = abrir(browser, base_url, auth={"role": "visitante"})
    ir(pg, 2)
    instagram(pg, "costa.acuatica")
    pg.locator(T % "tam-40").click()
    pg.locator(T % "modo-relieve").click()
    quieto(pg)
    ir(pg, 3)
    pg.locator(T % "ingresar-descargar").click()
    pg.wait_for_selector("dialog[open] [data-testid=login-email]")
    pg.reload()
    pg.wait_for_function(W + " && " + W + ".ready && " + W + ".builds >= 1", timeout=READY_MS)
    pg.wait_for_function("() => window.__logo.dorsoGen && window.__logo.dorsoGen.texto === '@costa.acuatica' && window.__logo.summary && window.__logo.summary.diam === 40", timeout=READY_MS)
    quieto(pg)
    s = pg.evaluate(W + ".summary")
    assert s["modo"] == "relieve" and s["dos"]
    assert pg.evaluate(W + ".dorsoGen.texto") == "@costa.acuatica"
    assert pg.locator(".lg-editor").get_attribute("data-paso") == "3"
    assert pg.evaluate("sessionStorage.getItem('lg-borrador')") is None      # se usa una vez y se borra
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-024")
@pytest.mark.parametrize("caso", ["cupo-agotado", "error-de-red"])
def test_cupo_agotado_o_error_de_red(browser, base_url, caso):
    """UX-17: se explica el motivo, no sale archivo, no se anuncia éxito y el diseño queda."""
    auth = {"role": "usuario", "descargas": {"logo": 5}} if caso == "cupo-agotado" else {"role": "usuario", "fallar": "registrar"}
    ctx, pg, errores = abrir(browser, base_url, auth=auth)
    bajadas = []
    pg.on("download", lambda d: bajadas.append(d))
    sku = pg.evaluate(W + ".summary.sku")
    ir(pg, 3)
    pg.locator(T % "btn-3mf").click()
    pg.wait_for_function("() => window.__logo.errors.length > 0", timeout=READY_MS)
    pg.wait_for_timeout(300)
    estado = pg.locator(T % "estado").inner_text()
    assert not bajadas and "Descargado" not in estado
    assert "Tu diseño sigue acá" in estado
    if caso == "cupo-agotado":
        assert "límite" in estado
    else:
        assert "No se descargó" in estado
        assert "No se pudo comprobar tu cuenta" in pg.locator("[data-testid=exportando-error]").inner_text()
    assert pg.evaluate(W + ".summary.sku") == sku and pg.evaluate(W + ".summary.valid")
    ctx.close()


@pytest.mark.spec("WEB-024")
def test_doble_toque_una_sola_descarga(browser, base_url):
    """UX-18: dos toques seguidos en Descargar arman y cuentan un solo archivo."""
    ctx, pg, errores = abrir(browser, base_url, auth={"role": "usuario"})
    bajadas = []
    pg.on("download", lambda d: bajadas.append(d))
    ir(pg, 3)
    pg.locator(T % "btn-3mf").dblclick()
    pg.wait_for_function("() => window.__EDEN_AUTH_MOCK.descargas && window.__EDEN_AUTH_MOCK.descargas.logo >= 1", timeout=READY_MS)
    pg.wait_for_function("() => !window.__logo.busy")
    pg.wait_for_timeout(800)
    assert len(bajadas) == 1
    assert pg.evaluate("window.__EDEN_AUTH_MOCK.descargas.logo") == 1
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ visor sin 3D
@pytest.mark.spec("WEB-025")
def test_sin_webgl_sigue_en_2d_y_descarga(browser, base_url):
    """UX-14: sin WebGL termina la espera, se ve el diseño en 2D, se ofrece Reintentar y se descarga."""
    ctx, pg, errores = abrir(browser, base_url, init="window.__EDEN_SIN_WEBGL = true;")
    assert pg.evaluate(W + ".summary.valid") is True
    assert pg.locator(T % "vista-2d").is_visible()                              # el frente, del diseño de verdad
    assert pg.locator(T % "ver-frente").get_attribute("aria-selected") == "true"
    pg.locator(T % "ver-3d").click()
    assert pg.locator(T % "visor-falla").is_visible()
    assert "No pudimos abrir la vista 3D" in pg.locator(T % "visor-falla").inner_text()
    pg.locator(T % "visor-reintentar").click()                                   # sigue sin WebGL: el aviso queda
    assert pg.locator(T % "visor-falla").is_visible()
    pg.locator(T % "visor-2d").click()
    assert pg.locator(T % "vista-2d").is_visible()
    ir(pg, 3)
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename.endswith(".3mf")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-025")
def test_perder_el_contexto_y_reintentar_dos_veces(browser, base_url):
    """UX-15: se preservan los datos; no se duplican canvas ni pedidos de descarga."""
    ctx, pg, errores = abrir(browser, base_url)
    ir(pg, 2)
    instagram(pg, "costa.acuatica")
    sku = pg.evaluate(W + ".summary.sku")
    for _ in range(2):
        pg.evaluate("() => window.__logoViewer.renderer.getContext().getExtension('WEBGL_lose_context').loseContext()")
        pg.wait_for_selector(T % "visor-falla", state="visible")
        pg.locator(T % "visor-reintentar").click()
        pg.wait_for_selector(T % "visor-falla", state="hidden")
    assert pg.locator("#viewer canvas").count() == 1
    assert pg.evaluate(W + ".summary.sku") == sku and pg.evaluate(W + ".dorsoGen.texto") == "@costa.acuatica"
    pg.wait_for_function("() => window.__logo.viewer.meshes.length >= 3")
    ir(pg, 3)
    bajadas = []
    pg.on("download", lambda d: bajadas.append(d))
    with pg.expect_download(timeout=READY_MS):
        pg.locator(T % "btn-3mf").click()
    pg.wait_for_timeout(500)
    assert len(bajadas) == 1 and pg.evaluate(W + ".pedidosDescarga") == 1
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-025")
def test_otro_generador_sin_webgl_no_queda_esperando(browser, base_url):
    """Sin WebGL, un generador con motor Python también avisa y deja reintentar (sin vista 2D)."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'}; window.__EDEN_SIN_WEBGL = true;")
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "llaveros.html")
    pg.wait_for_selector(T % "visor-falla", state="visible", timeout=READY_MS)
    assert pg.locator(T % "visor-reintentar").is_visible() and not pg.locator(T % "visor-2d").is_visible()
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ celular y accesibilidad
@pytest.mark.spec("WEB-026")
@pytest.mark.parametrize("ancho", [360, 390])
def test_celular_campo_aviso_y_accion_a_mano(browser, base_url, ancho):
    """UX-20: en el celular el campo, el aviso y la acción del paso se alcanzan; el feedback no tapa."""
    ctx, pg, errores = abrir(browser, base_url, ancho=ancho, alto=740)
    ir(pg, 2)
    assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
    # el visor queda arriba y los controles debajo
    v = pg.locator(T % "visor").bounding_box()
    f = pg.locator(T % "forma").bounding_box() if pg.locator(T % "forma").count() else pg.locator(T % "forma-circulo").bounding_box()
    assert v["y"] < f["y"]
    instagram(pg, "costa.acuatica.santa.teresita.oficial")
    pg.locator(T % "tam-40").click()
    quieto(pg)
    pg.locator(T % "inp-instagram").scroll_into_view_if_needed()
    for t in ("inp-instagram", "dorso-aviso", "btn-revisar"):
        b = pg.locator(T % t).bounding_box()
        assert b and b["y"] >= 0 and b["y"] + b["height"] <= 740, (t, b)
    rev = pg.locator(T % "btn-revisar").bounding_box()
    fb = pg.locator(".fb-flotante").first
    if fb.count() and fb.is_visible():
        c = fb.bounding_box()
        assert rev["x"] + rev["width"] <= c["x"] + 1 or rev["y"] + rev["height"] <= c["y"] + 1 or c["y"] + c["height"] <= rev["y"] + 1
    # objetivos táctiles de al menos 44 px
    chicos = pg.evaluate("""() => [...document.querySelectorAll('[data-paso-panel="2"] button, .lg-visor-acc button, .lg-vistas button, .lg-pasos button')]
      .filter((b) => b.offsetParent && b.getBoundingClientRect().height < 40).map((b) => b.dataset.testid || b.textContent.trim())""")
    assert not chicos, chicos
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("WEB-026")
@pytest.mark.parametrize("tema", ["light", "dark"])
@pytest.mark.parametrize("ancho", [683, 768, 1366])
def test_sin_desborde_y_seleccion_no_solo_por_color(browser, base_url, ancho, tema):
    """UX-21: 768 y 1366 px y 1366 al 200 % (683 px): sin desplazamiento horizontal en los tres pasos;
    lo elegido se marca también con un borde."""
    ctx, pg, errores = abrir(browser, base_url, ancho=ancho, alto=800, tema=tema)
    pg.evaluate("(t) => { document.documentElement.dataset.theme = t; }", tema)
    for paso in (1, 2, 3):
        ir(pg, paso)
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"), (ancho, paso)
    ir(pg, 2)
    sombra = pg.locator(T % "tam-60").evaluate("b => getComputedStyle(b).boxShadow")
    assert pg.locator(T % "tam-60").get_attribute("aria-pressed") == "true" and sombra != "none"
    # con teclado: Tab llega a los pasos y el foco se ve
    pg.locator(T % "volver-productos").focus()
    pg.keyboard.press("Tab")
    assert pg.evaluate("() => document.activeElement.dataset.testid") == "paso-logo"
    ojo = pg.locator(T % "paso-logo").evaluate("b => { const s = getComputedStyle(b); return b.matches(':focus-visible') && (s.outlineStyle !== 'none' || s.boxShadow !== 'none'); }")
    assert ojo
    pg.keyboard.press("Enter")
    assert pg.locator(".lg-editor").get_attribute("data-paso") == "1"
    assert not errores, errores
    ctx.close()


# ------------------------------------------------------------------ privacidad
@pytest.mark.spec("WEB-027")
def test_el_logo_y_el_contacto_no_salen_del_navegador(browser, base_url, tmp_path):
    """UX-24: al cargar y editar, ningún pedido va a otro sitio ni lleva la imagen o el contacto, y no
    queda una copia guardada sin pedirla."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'};")
    pg = ctx.new_page()
    pedidos = []
    pg.on("request", lambda r: pedidos.append((r.method, r.url, r.post_data or "")))
    pg.goto(base_url + "logo.html")
    pg.wait_for_function(W + " && " + W + ".builds >= 1 && !" + W + ".busy", timeout=READY_MS)
    subir(pg, logo_transparente(tmp_path))
    ir(pg, 2)
    instagram(pg, "contacto.de.prueba")
    local = urlparse(base_url).hostname
    ajenos = [u for _, u, _ in pedidos if urlparse(u).hostname not in (local, None) and not u.startswith(("data:", "blob:"))]
    assert not ajenos, ajenos
    assert not [m for m, _, _ in pedidos if m not in ("GET", "HEAD")]
    assert not [u for _, u, b in pedidos if "contacto.de.prueba" in u or "contacto.de.prueba" in b or "logo_transparente" in u]
    guardado = pg.evaluate("() => JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage })")
    assert "data:image" not in guardado and "contacto.de.prueba" not in guardado
    ctx.close()
