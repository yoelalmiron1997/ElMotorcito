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


@pytest.mark.spec("LOG-015")
def test_relieve_sin_paredes_finitas(browser, base_url, tmp_path):
    ctx, pg, errores = abrir4(browser, base_url)
    # el criterio, sobre un campo armado a mano (celda de 0,1 mm): línea de 0,4 mm y cuadrado de 3 mm
    r = pg.evaluate("""async () => {
      const M = await import('./logo-motor.js');
      const N = 100, m = new Float32Array(N * N).fill(-1);
      for (let y = 10; y < 90; y++) for (let x = 10; x < 14; x++) m[y * N + x] = 1;      // línea 0,4 mm
      for (let y = 30; y < 60; y++) for (let x = 50; x < 80; x++) m[y * N + x] = 1;      // cuadrado 3 mm
      const [alto, bajo] = M.partirRelieve(m, N, 0.1);
      const en = (f, x, y) => f && f[y * N + x] > 0;
      return { ancho: M.ANCHO_RELIEVE, cuadrado: en(alto, 65, 45), borde: en(alto, 50, 45), linea: en(alto, 12, 50),
               lineaAbajo: en(bajo, 12, 50), cuadradoAbajo: en(bajo, 65, 45) };
    }""")
    assert r["ancho"] == 1.0
    assert r["cuadrado"] and r["borde"] and not r["linea"], r
    assert r["lineaAbajo"] and not r["cuadradoAbajo"], r

    # con la insignia en relieve: lo fino queda al ras y lo que sube tiene al menos 1 mm de ancho
    subir4(pg, insignia(tmp_path / "insignia.jpg", barra=True))
    pg.locator(T % "inp-usuario4").fill("hola.mundo")
    listo(pg)
    ir(pg, 2)
    pg.locator(T % "modo-relieve").click()
    listo(pg)
    assert pg.evaluate(W + ".summary.modo") == "relieve"
    res = pg.evaluate("""async () => {
      const M = await import('./logo-motor.js'), st = window.__logo, o = { ...st.builtOpts, cell: 0.1 };
      const r = M.generate(st.prep, o), out = [];
      const z0 = r.parts.find(p => p.name === 'nucleo').mesh.v.reduce((m, v, i) => i % 3 === 2 ? Math.max(m, v) : m, -1e9);
      for (const p of r.parts) {
        if (!p.name.startsWith('frente')) continue;
        let zmax = -1e9; for (let i = 2; i < p.mesh.v.length; i += 3) zmax = Math.max(zmax, p.mesh.v[i]);
        // ancho mínimo de lo que sube: se rasteriza el polígono a 0,05 mm y se mide su distancia interior
        out.push({ name: p.name, sube: zmax > z0 + o.tColor + 0.01, alto: zmax - z0, t: p.mesh.t.length });
      }
      return { out, tColor: o.tColor, relieve: o.relieve };
    }""")
    partes = {p["name"]: p for p in res["out"]}
    ras = [p for p in res["out"] if p["name"].endswith("_ras")]
    medio = [p for p in res["out"] if p["name"].endswith("_medio")]
    assert ras or medio, partes                                          # hay detalles finos aparte
    for p in ras:
        assert not p["sube"] and abs(p["alto"] - res["tColor"]) < 0.01, p
    for p in medio:                                                      # lo de 0,3 a 1 mm sube poco
        assert p["sube"] and p["alto"] - res["tColor"] <= 0.6 + 0.01, p
    assert any(p["sube"] for p in res["out"]), partes
    revisar_mallas(pg.evaluate(MALLAS))
    # lo que sube, abierto otra vez con el mismo radio, no pierde nada: no tiene partes de menos de 1 mm
    resto = pg.evaluate("""async () => {
      const M = await import('./logo-motor.js'), st = window.__logo;
      const r = M.generate(st.prep, { ...st.builtOpts, cell: 0.1 });
      const zs = r.parts.filter(p => p.name.startsWith('frente') && !p.name.endsWith('_ras') && !p.name.endsWith('_medio'));
      let peor = 0;
      for (const p of zs) {
        // se rasteriza la tapa de arriba a 0,1 mm y se vuelve a partir: lo que cae al ras tiene que ser casi nada
        const v = p.mesh.v; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, zt = -1e9;
        for (let i = 0; i < v.length; i += 3) { x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); y0 = Math.min(y0, v[i + 1]); y1 = Math.max(y1, v[i + 1]); zt = Math.max(zt, v[i + 2]); }
        if (zt <= 0) continue;
        const c = 0.1, N = Math.ceil(Math.max(x1 - x0, y1 - y0) / c) + 4, m = new Float32Array(N * N).fill(-1);
        const t = p.mesh.t;
        for (let i = 0; i < t.length; i += 3) {
          const a = t[i] * 3, b = t[i + 1] * 3, d = t[i + 2] * 3;
          if (Math.abs(v[a + 2] - zt) > 1e-4 || Math.abs(v[b + 2] - zt) > 1e-4 || Math.abs(v[d + 2] - zt) > 1e-4) continue;
          const ax = v[a], ay = v[a + 1], bx = v[b], by = v[b + 1], dx = v[d], dy = v[d + 1];
          const area = (bx - ax) * (dy - ay) - (dx - ax) * (by - ay); if (Math.abs(area) < 1e-12) continue;
          const gx0 = Math.floor((Math.min(ax, bx, dx) - x0) / c), gx1 = Math.ceil((Math.max(ax, bx, dx) - x0) / c);
          const gy0 = Math.floor((Math.min(ay, by, dy) - y0) / c), gy1 = Math.ceil((Math.max(ay, by, dy) - y0) / c);
          for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) {
            const px = x0 + (gx + 0.5) * c, py = y0 + (gy + 0.5) * c;
            const w1 = ((bx - px) * (dy - py) - (dx - px) * (by - py)) / area, w2 = ((dx - px) * (ay - py) - (ax - px) * (dy - py)) / area;
            if (w1 >= 0 && w2 >= 0 && w1 + w2 <= 1) m[(gy + 2) * N + gx + 2] = 1;
          }
        }
        const [, bajo] = M.partirRelieve(m, N, c);
        let tot = 0, fino = 0;
        for (let i = 0; i < m.length; i++) { if (m[i] > 0) tot++; if (bajo && bajo[i] > 0) fino++; }
        if (tot) peor = Math.max(peor, fino / tot);
      }
      return peor;
    }""")
    assert resto < 0.03, resto
    assert not errores, errores
    ctx.close()


ZONAS = """async () => {
  const L = await import('./logo4.js');
  const hacer = (dibujar) => { const c = document.createElement('canvas'); c.width = c.height = 600;
    const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 600, 600); dibujar(x);
    // ruido de foto: cada píxel ± 14
    const d = x.getImageData(0, 0, 600, 600);
    for (let i = 0; i < d.data.length; i += 4) { const r = ((i * 2654435761) >>> 0) % 29 - 14;
      for (let j = 0; j < 3; j++) d.data[i + j] = Math.max(0, Math.min(255, d.data[i + j] + r)); }
    x.putImageData(d, 0, 0); return { canvas: c }; };
  const celeste = 'rgb(60,200,245)';
  // 1) fondo celeste con aro negro y letras negras
  const a = hacer((x) => { x.fillStyle = '#000'; x.beginPath(); x.arc(300, 300, 280, 0, 7); x.fill();
    x.fillStyle = celeste; x.beginPath(); x.arc(300, 300, 255, 0, 7); x.fill();
    x.fillStyle = '#000'; x.font = 'bold 120px sans-serif'; x.textAlign = 'center'; x.fillText('AB', 300, 340); });
  // 2) disco celeste con letras blancas sin borde
  const b = hacer((x) => { x.fillStyle = celeste; x.beginPath(); x.arc(300, 300, 280, 0, 7); x.fill();
    x.fillStyle = '#fff'; x.fillRect(150, 260, 300, 80); });
  const cuenta = async (img, x0, y0, x1, y1) => {
    const r = await L.estilizar4(img, { barra: 'sin' }), d = r.data, W = d.width, n = [0, 0, 0, 0];
    const k = W / 600;
    for (let y = Math.round(y0 * k); y < Math.round(y1 * k); y++) for (let x = Math.round(x0 * k); x < Math.round(x1 * k); x++) {
      const i = (y * W + x) * 4, p = [d.data[i], d.data[i + 1], d.data[i + 2]];
      const j = L.PALETA4.findIndex((c) => c[0] === p[0] && c[1] === p[1] && c[2] === p[2]); if (j >= 0) n[j]++; }
    return n;
  };
  // 3) una "O" chica negra sobre celeste: su hueco (≈ 110 px) es celeste rodeado de negro
  const o = hacer((x) => { x.fillStyle = celeste; x.fillRect(0, 0, 600, 600);
    x.fillStyle = '#000'; x.beginPath(); x.arc(300, 300, 14, 0, 7); x.fill();
    x.fillStyle = celeste; x.beginPath(); x.arc(300, 300, 6, 0, 7); x.fill(); });
  return {
    hueco: await cuenta(o, 297, 297, 303, 303),
    celesteA: await cuenta(a, 120, 120, 200, 200),     // zona celeste, lejos de las letras
    celesteB: await cuenta(b, 120, 380, 480, 460),     // zona celeste del disco
    letrasB: await cuenta(b, 170, 275, 430, 325),      // adentro de la franja blanca
  };
}"""


@pytest.mark.spec("LOG-017")
def test_colores_de_afuera_por_zona(browser, base_url):
    ctx, pg, errores = abrir4(browser, base_url)
    r = pg.evaluate(ZONAS)
    bl, ng = 0, 1
    a, b, t = r["celesteA"], r["celesteB"], r["letrasB"]
    assert a[bl] > 0 and a[ng] == 0, r                 # celeste rodeado de negro → blanco, sin puntitos
    assert b[ng] > 0 and b[bl] == 0, r                 # celeste alrededor de blanco → negro, parejo
    assert t[bl] > 0 and t[ng] == 0, r                 # las letras blancas siguen enteras
    assert r["hueco"][bl] > 0 and r["hueco"][ng] == 0, r   # el hueco de una letra chica no se cierra
    # el ejemplo del llavero (fondo celeste) en 4 colores sale válido, con blanco, negro y rojo
    s = pg.evaluate(W + ".summary")
    assert s["valid"] and {f["bobina"] for f in s["filamentos"]} == {"Blanco jade", "Negro", "Rojo"}, s
    revisar_mallas(pg.evaluate(MALLAS))
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-020")
def test_letras_chicas_suben_en_relieve(browser, base_url):
    ctx, pg, errores = abrir4(browser, base_url)
    r = pg.evaluate("""async () => {
      const M = await import('./logo-motor.js');
      const N = 120, c = 0.05, m = new Float32Array(N * N).fill(-1);
      const caja = (x0, x1, y0, y1) => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) m[y * N + x] = 1; };
      caja(10, 20, 10, 110);                // línea de 0,5 mm
      caja(30, 34, 10, 110);                // línea de 0,2 mm
      caja(50, 110, 30, 90);                // cuadrado de 3 mm
      const [alto, resto] = M.partirRelieve(m, N, c);
      const [medio, ras] = M.partirRelieve(resto, N, c, M.ANCHO_MEDIO);
      const en = (f, x, y) => !!f && f[y * N + x] > 0;
      return { medida: [M.ANCHO_MEDIO, M.RELIEVE_MEDIO], cuadrado: en(alto, 80, 60), l5alto: en(alto, 15, 60), l5medio: en(medio, 15, 60),
               l2medio: en(medio, 32, 60), l2ras: en(ras, 32, 60) };
    }""")
    assert r["medida"] == [0.3, 0.6], r
    assert r["cuadrado"] and not r["l5alto"] and r["l5medio"], r
    assert not r["l2medio"] and r["l2ras"], r
    # el ejemplo (Costa Acuática) en relieve: las letras chicas suben un poco, con mallas cerradas
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "estilo-auto").click()
    esperar(pg, n)
    listo(pg)
    ir(pg, 2)
    pg.locator(T % "modo-relieve").click()
    listo(pg)
    partes = pg.evaluate("""async () => { const M = await import('./logo-motor.js'), st = window.__logo;
      const g = M.generate(st.prep, st.builtOpts), o = st.builtOpts;
      const base = g.parts.find(p => p.name === 'nucleo').mesh.v.reduce((m, v, i) => i % 3 === 2 ? Math.max(m, v) : m, -1e9) + o.tColor;
      return g.parts.filter(p => p.name.endsWith('_medio')).map(p => { let z = -1e9; for (let i = 2; i < p.mesh.v.length; i += 3) z = Math.max(z, p.mesh.v[i]); return [p.name, z - base, p.mesh.t.length]; }); }""")
    assert partes and any(t > 300 for _, _, t in partes), partes
    for nombre, sube, _ in partes:
        assert 0.05 < sube <= 0.6 + 1e-6, (nombre, sube)
    revisar_mallas(pg.evaluate(MALLAS))
    assert not errores, errores
    ctx.close()
