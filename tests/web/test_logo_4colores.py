# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Llavero desde tu logo en 4 colores fijos y la barra de Instagram rehecha (LOG-011, LOG-012)."""
import json
import math

import pytest

from web_helpers import READY_MS
from test_logo import MALLAS, T, W, esperar, ir, partes_3mf, revisar_mallas

# los 4 de PLA Basic (ams.js): blanco jade, negro, rojo y amarillo girasol
FIJOS = {"Blanco jade", "Negro", "Rojo", "Amarillo girasol"}


def insignia(ruta, barra=True):
    """Insignia inventada: aro rojo con degradé, estrellas amarillas con brillo, texto negro, fondo
    gris con sombra y, si se pide, una barra abajo con un ícono en degradé y un usuario en gris."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    W_, H_ = 900, 1000
    im = Image.new("RGB", (W_, H_), (178, 180, 184))
    sombra = Image.new("L", (W_, H_), 0)
    ds = ImageDraw.Draw(sombra)
    ds.ellipse((120, 80, 800, 760), fill=150)
    if barra:
        ds.rounded_rectangle((210, 740, 710, 880), radius=60, fill=150)
    im.paste((110, 112, 116), (14, 18), sombra.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im)
    for i in range(40):                                              # aro rojo con degradé de luz
        d.ellipse((100 + i, 60 + i, 780 - i, 740 - i), fill=(150 + i * 2, 20 + i // 3, 25 + i // 3))
    d.ellipse((190, 150, 690, 650), fill=(245, 244, 240))
    d.ellipse((215, 175, 665, 625), fill=(252, 252, 250))
    for cx in (270, 610):                                            # estrellas amarillas con brillo
        pts = []
        for k in range(10):
            r = 55 if k % 2 == 0 else 24
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((cx + r * math.cos(a), 400 + r * math.sin(a)))
        d.polygon(pts, fill=(250, 190, 20))
        d.ellipse((cx - 14, 370, cx - 2, 382), fill=(255, 235, 150))
    try:
        f, f2 = ImageFont.truetype("DejaVuSans-Bold.ttf", 120), ImageFont.truetype("DejaVuSans-Bold.ttf", 46)
    except OSError:
        f = f2 = ImageFont.load_default()
    d.text((440, 400), "HO", fill=(25, 22, 22), font=f, anchor="mm")
    if barra:
        d.rounded_rectangle((200, 730, 700, 870), radius=60, fill=(200, 35, 35))
        d.rounded_rectangle((218, 748, 682, 852), radius=46, fill=(250, 250, 250))
        for i in range(70):                                          # ícono en degradé
            d.line((250 + i, 765, 250 + i, 835), fill=(250 - i * 2, 80 + i, 120 + i * 2))
        d.text((480, 800), "@cualquiera", fill=(60, 60, 62), font=f2, anchor="mm")
    im.save(ruta, quality=88)
    return str(ruta)


def abrir4(browser, base_url, descargas=False):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=descargas)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "logo.html?estilo=4")
    pg.wait_for_function(W + " && " + W + ".ready", timeout=READY_MS)
    esperar(pg, 0)
    return ctx, pg, errores


def listo(pg):
    """Espera a que el último cambio (incluido el usuario, que espera 450 ms) quede armado."""
    pg.wait_for_timeout(700)
    pg.wait_for_function(W + ".builtRev === " + W + ".rev && !" + W + ".busy", timeout=READY_MS)


def subir4(pg, ruta):
    n = pg.evaluate(W + ".builds")
    pg.set_input_files(T % "inp-frente", ruta)
    esperar(pg, n)
    ir(pg, 1)


def proporcion(pg):
    return pg.evaluate("(%s.summary.largo / %s.summary.ancho)" % (W, W))


@pytest.mark.spec("LOG-011")
def test_logo_en_4_colores_fijos(browser, base_url, tmp_path):
    ctx, pg, errores = abrir4(browser, base_url)
    assert pg.locator(T % "estilo-4").get_attribute("aria-checked") == "true"
    assert pg.locator(T % "panel-4colores").is_visible()
    subir4(pg, insignia(tmp_path / "insignia.jpg", barra=False))
    s = pg.evaluate(W + ".summary")
    assert s["valid"], s
    bobinas = [f["bobina"] for f in s["filamentos"]]
    assert 2 <= len(bobinas) <= 4 and set(bobinas) <= FIJOS, bobinas
    pal = pg.evaluate(W + ".prep.pal")
    fijos = pg.evaluate("async () => (await import('./logo4.js')).PALETA4")
    assert len(pal) <= 4 and all(c in fijos for c in pal), pal
    # el núcleo es del color del borde: el rojo del aro
    nucleo = pg.evaluate(W + ".prep.nucleo")
    assert pal[nucleo] == fijos[2], (pal, nucleo)
    nuc = [f for f in s["filamentos"] if f["bobina"] == "Rojo"]
    assert nuc and "núcleo" in nuc[0]["rol"], s["filamentos"]
    revisar_mallas(pg.evaluate(MALLAS))
    # el AMS queda con los 4
    ams = pg.evaluate(W + ".ams.map(r => r.nombre)")
    assert FIJOS <= set(ams), ams

    # volver a "Los de mi logo": los colores salen otra vez de la imagen, y la URL lo dice
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "estilo-auto").click()
    esperar(pg, n)
    listo(pg)
    assert "estilo=4" not in pg.url
    assert not pg.locator(T % "panel-4colores").is_visible()
    pal2 = pg.evaluate(W + ".prep.pal")
    assert any(c not in fijos for c in pal2), pal2
    # deshacer vuelve al modo de 4 colores
    pg.locator(T % "deshacer").click()
    listo(pg)
    assert pg.evaluate(W + ".estilo4") is True
    assert "estilo=4" in pg.url
    assert all(c in fijos for c in pg.evaluate(W + ".prep.pal"))
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-012")
def test_barra_de_instagram_rehecha(browser, base_url, tmp_path):
    ctx, pg, errores = abrir4(browser, base_url, descargas=True)
    subir4(pg, insignia(tmp_path / "con_barra.jpg", barra=True))
    pg.locator(T % "inp-usuario4").fill("@hola.mundo")
    listo(pg)
    info = pg.evaluate(W + ".info4")
    assert info["barraHallada"] and info["barra"] == "rehacer", info
    assert info["texto"]["texto"] == "HOLA.MUNDO" and info["texto"]["cabe"], info
    assert "HOLA.MUNDO" in pg.locator(T % "lg4-info").inner_text()
    con = proporcion(pg)

    # sin barra: el llavero queda más corto (más redondo)
    pg.locator(T % "barra-sin").click()
    listo(pg)
    assert not pg.locator(T % "inp-usuario4").is_visible()
    assert proporcion(pg) < con - 0.05, (proporcion(pg), con)

    # dejarla de la imagen: también en 4 colores
    pg.locator(T % "barra-imagen").click()
    listo(pg)
    assert pg.evaluate(W + ".info4.barra") == "imagen"
    assert all(c in pg.evaluate("async () => (await import('./logo4.js')).PALETA4") for c in pg.evaluate(W + ".prep.pal"))

    # una imagen sin barra: con el usuario escrito se agrega una abajo
    pg.locator(T % "barra-rehacer").click()
    listo(pg)
    subir4(pg, insignia(tmp_path / "sin_barra.jpg", barra=False))
    listo(pg)
    assert pg.evaluate(W + ".info4.barra") == "agregar"
    largo_con = proporcion(pg)
    pg.locator(T % "inp-usuario4").fill("")
    listo(pg)
    assert pg.evaluate(W + ".info4.barra") == "sin"
    assert proporcion(pg) < largo_con - 0.05
    pg.locator(T % "inp-usuario4").fill("hola.mundo")
    listo(pg)

    # el 3MF trae a lo sumo 4 filamentos, de los 4 fijos
    s = pg.evaluate(W + ".summary")
    assert s["valid"] and len(s["filamentos"]) <= 4 and {f["bobina"] for f in s["filamentos"]} <= FIJOS
    ir(pg, 3)
    with pg.expect_download() as dl:
        pg.locator(T % "btn-3mf").click()
    _, ext, _ = partes_3mf(open(dl.value.path(), "rb").read())
    assert 2 <= len(set(ext)) <= 4, ext
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-013")
def test_con_o_sin_argolla(browser, base_url, tmp_path):
    ctx, pg, errores = abrir4(browser, base_url)
    subir4(pg, insignia(tmp_path / "insignia.jpg", barra=False))
    listo(pg)
    # en 4 colores es un logo: de entrada sin argolla
    sin = pg.evaluate(W + ".summary")
    assert sin["valid"] and sin["agujero"] == 0 and sin["agujeroTipo"] == "no", sin
    ir(pg, 2)
    assert pg.locator(T % "argolla-sin").get_attribute("aria-pressed") == "true"
    assert not pg.locator(T % "chk-agujero").is_checked()
    assert pg.locator(T % "argolla-hint").inner_text()
    revisar_mallas(pg.evaluate(MALLAS))
    pg.locator(T % "argolla-con").click()
    listo(pg)
    con = pg.evaluate(W + ".summary")
    assert con["agujero"] > 0 and con["largo"] > sin["largo"] + 2, (con, sin)
    assert pg.locator(T % "argolla-con").get_attribute("aria-pressed") == "true"
    assert pg.locator(T % "chk-agujero").is_checked()
    # deshacer la vuelve a sacar; y el botón también
    pg.locator(T % "deshacer").click()
    listo(pg)
    assert pg.evaluate(W + ".summary.agujero") == 0
    assert pg.locator(T % "argolla-sin").get_attribute("aria-pressed") == "true"
    pg.locator(T % "argolla-con").click()
    listo(pg)
    pg.locator(T % "argolla-sin").click()
    listo(pg)
    assert pg.evaluate(W + ".summary.agujero") == 0 and not pg.locator(T % "chk-agujero").is_checked()
    revisar_mallas(pg.evaluate(MALLAS))
    assert not errores, errores
    ctx.close()


def colores_de(pg):
    """Cuántos píxeles de cada uno de los 4 hay en la vista de la ventana de ajustes."""
    return pg.evaluate("""() => { const c = document.querySelector('#dlg4-cv'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      const n = {}; for (let i = 0; i < d.length; i += 4) { const k = d[i] + ',' + d[i + 1] + ',' + d[i + 2]; n[k] = (n[k] || 0) + 1; } return n; }""")


@pytest.mark.spec("LOG-014")
def test_ajustar_deteccion(browser, base_url, tmp_path):
    ctx, pg, errores = abrir4(browser, base_url)
    subir4(pg, insignia(tmp_path / "insignia.jpg", barra=True))
    listo(pg)
    antes = pg.evaluate(W + ".prep.pal")
    pg.locator(T % "btn-ajustar4").click()
    dlg = pg.locator(T % "dlg-ajustes4")
    assert dlg.is_visible()
    pg.wait_for_function("document.querySelector('#dlg4-cv').dataset.listo", timeout=30000)
    fijos = pg.evaluate("async () => (await import('./logo4.js')).PALETA4")
    clave = lambda c: ",".join(map(str, c))
    base = colores_de(pg)
    assert set(base) <= {clave(c) for c in fijos}, list(base)[:8]        # la vista ya está en los 4
    negro0 = base.get(clave(fijos[1]), 0)

    def mover(k, v):
        n = pg.evaluate("+document.querySelector('#dlg4-cv').dataset.listo")
        pg.locator(T % ("aj4-" + k)).fill(str(v))
        pg.wait_for_function("(n) => +document.querySelector('#dlg4-cv').dataset.listo > n", arg=n, timeout=30000)

    # más sombras a negro: hay más negro en la vista, y el valor se ve al lado del control
    mover("negro", 0.2)
    assert colores_de(pg).get(clave(fijos[1]), 0) > negro0 * 1.05
    assert "20" in pg.locator("#o-aj4-negro").inner_text()
    # ver el original y volver
    n = pg.evaluate("+document.querySelector('#dlg4-cv').dataset.listo")
    pg.locator(T % "dlg4-original").click()
    pg.wait_for_function("(n) => +document.querySelector('#dlg4-cv').dataset.listo > n", arg=n, timeout=30000)
    assert len(colores_de(pg)) > 50                                      # la foto tiene muchos colores
    pg.locator(T % "dlg4-original").click()
    # cerrar con la × no cambia nada
    pg.locator("#dlg4 [data-close]").click()
    assert not dlg.is_visible()
    assert pg.evaluate(W + ".ajustes4.negro") == 0
    # restablecer, mover y aplicar: se vuelve a armar con los ajustes nuevos, y deshacer los saca
    pg.locator(T % "btn-ajustar4").click()
    assert pg.locator(T % "aj4-negro").input_value() == "0"
    mover("negro", 0.2)
    pg.locator(T % "aj4-reset").click()
    assert pg.locator(T % "aj4-negro").input_value() == "0"
    mover("fondo", 1.4)
    mover("negro", 0.12)
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "aj4-listo").click()
    esperar(pg, n)
    listo(pg)
    a = pg.evaluate(W + ".ajustes4")
    assert a["negro"] == 0.12 and a["fondo"] == 1.4, a
    s = pg.evaluate(W + ".summary")
    assert s["valid"] and len(s["filamentos"]) <= 4
    assert all(c in fijos for c in pg.evaluate(W + ".prep.pal"))
    pg.locator(T % "deshacer").click()
    listo(pg)
    assert pg.evaluate(W + ".ajustes4.negro") == 0
    assert pg.evaluate(W + ".prep.pal") == antes
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-014")
def test_muchos_colores_ofrece_4_fijos(browser, base_url, tmp_path):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    pg.goto(base_url + "logo.html")
    pg.wait_for_function(W + " && " + W + ".ready", timeout=READY_MS)
    esperar(pg, 0)
    subir4(pg, insignia(tmp_path / "foto.jpg", barra=True))
    listo(pg)
    assert pg.evaluate(W + ".estilo4") is False
    assert pg.locator(T % "simplificacion").is_visible()
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "simplif-4").click()
    esperar(pg, n)
    listo(pg)
    assert pg.evaluate(W + ".estilo4") is True and "estilo=4" in pg.url
    assert not pg.locator(T % "simplificacion").is_visible()
    s = pg.evaluate(W + ".summary")
    assert s["valid"] and s["agujero"] == 0 and {f["bobina"] for f in s["filamentos"]} <= FIJOS, s
    ctx.close()
