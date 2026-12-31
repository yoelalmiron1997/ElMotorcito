# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Llavero desde tu logo en la web (LOG-001..004)."""
import io
import json
import re
import zipfile

import pytest

from web_helpers import READY_MS

T = "[data-testid=%s]"
W = "window.__logo"


def ir(pg, n):
    """Paso del editor guiado: 1 Tu logo · 2 Personalizá · 3 Descargá."""
    pg.locator(T % ("paso-logo", "paso-personaliza", "paso-descarga")[n - 1]).click()
    pg.wait_for_function("(n) => document.querySelector('.lg-editor').dataset.paso === String(n)", arg=n)


def ajustes(pg):
    """Paso 2 con "Ajustes de impresión" abierto: ahí siguen los controles finos de siempre."""
    ir(pg, 2)
    if not pg.locator(T % "ajustes").evaluate("d => d.open"):
        pg.locator(T % "ajustes" + " > summary").click()


def esperar(pg, n):
    pg.wait_for_function("(n) => window.__logo.builds > n && !window.__logo.busy", arg=n, timeout=READY_MS)


def abrir(browser, base_url, descargas=False):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=descargas)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "logo.html")
    pg.wait_for_function(W + " && " + W + ".ready", timeout=READY_MS)
    esperar(pg, 0)                                   # el ejemplo se arma solo al entrar (LOG-009)
    ajustes(pg)
    return ctx, pg, errores


def partes_3mf(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    cfg = z.read("Metadata/model_settings.config").decode()
    nombres = re.findall(r'<part id="\d+" subtype="normal_part">\s*<metadata key="name" value="([^"]+)"/>', cfg)
    ext = re.findall(r'<part id="\d+"[\s\S]*?key="extruder" value="(\d)"', cfg)
    modelo = z.read("3D/Objects/object_1.model").decode()
    zs = []
    for o in re.finditer(r"<object id=\"\d+\".*?</object>", modelo):
        z_ = [float(v) for v in re.findall(r' z="([-\d.]+)"', o.group(0))]
        zs.append((min(z_), max(z_)))
    return nombres, ext, zs


@pytest.mark.spec("LOG-001", "LOG-002", "LOG-004", "EXP-003")
def test_llavero_desde_el_ejemplo(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, descargas=True)
    s = pg.evaluate(W + ".summary")
    assert s["valid"] and s["dos"] and len(s["filamentos"]) == 4
    # los filamentos van por ranura del AMS (LOG-008): el negro en A2, un solo fondo
    roles = {f["ext"]: f["rol"] for f in s["filamentos"]}
    assert roles[2] == "contorno y núcleo" and list(roles.values()).count("fondo") == 1, roles
    assert pg.evaluate(W + ".viewer.meshes") == ["COLOR1", "COLOR2", "COLOR3", "COLOR4"]
    # el agujero no toca el dibujo: el frente se achica, el dorso no
    assert 0.6 < s["escalas"][0] < 1 and s["escalas"][1] == 1
    assert not s["warnings"]
    # bajar el agujero agranda el dibujo del frente
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "sl-bajar").fill("2")
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.escalas[0]") <= s["escalas"][0]
    # descargas (sin cuentas configuradas, libres)
    ir(pg, 3)
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename == "llavero_logo_60mm_plano.3mf"
    # el modal "Generando el 3MF" (EXP-003) termina en ¡Listo! con el nombre y se cierra solo
    assert "llavero_logo_60mm_plano.3mf" in pg.locator("[data-testid=exportando-msg]").inner_text()
    pg.wait_for_function("!document.querySelector('[data-testid=exportando]').open", timeout=5000)
    nombres, ext, zs = partes_3mf(open(dl.value.path(), "rb").read())
    modelo = zipfile.ZipFile(dl.value.path()).read("3D/3dmodel.model").decode()
    assert '<metadata name="Title">Llavero El Motorcito</metadata>' in modelo, "el 3MF del logo lleva el nombre de la marca"
    assert "TecnoBear" not in modelo and "Eden3D" not in modelo
    assert nombres[0] == "nucleo" and ext[0] == "2"
    assert {n.split("_")[0] for n in nombres[1:]} == {"dorso", "frente"}
    assert max(z[1] for z in zs) == pytest.approx(3.0, abs=1e-3)
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-stl").click()
    z = zipfile.ZipFile(dl.value.path())
    assert len(z.namelist()) == 4 and all(n.endswith(".stl") for n in z.namelist())
    # la ayuda de ChatGPT con sus ejemplos (en "Tu logo")
    ir(pg, 1)
    pg.locator(T % "ayuda-chatgpt" + " summary").click()
    assert "ChatGPT" in pg.locator(T % "ayuda-chatgpt").inner_text()
    assert "aro negro" in pg.locator(T % "prompt-frente").input_value()
    assert "dorso" in pg.locator(T % "prompt-dorso").input_value()
    assert not errores, errores
    ctx.close()


# contraste del cartel que se dibuja en el lienzo ("Esperando el logo"): el texto del lienzo contra su fondo
CARTEL = """(id) => {
  const cv = document.getElementById(id), cx = cv.getContext('2d', { willReadFrequently: true });
  const rgba = (c) => { const t = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    t.fillStyle = '#000'; t.fillStyle = c; t.fillRect(0, 0, 1, 1); const d = t.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2]]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; };
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const d = cx.getImageData(0, 0, cv.width, cv.height).data;
  let o = 0, mejor = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > mejor) { mejor = d[i]; o = i - 3; }
  if (!mejor) return { k: 0, sin_texto: true };
  const fondo = rgba(getComputedStyle(cv).backgroundColor), a = mejor / 255;
  const letra = [0, 1, 2].map((i) => d[o + i] * a + fondo[i] * (1 - a));
  const x = lum(letra), y = lum(fondo);
  return { k: (Math.max(x, y) + .05) / (Math.min(x, y) + .05), alfa: mejor };
}"""


@pytest.mark.spec("IDV-013")
def test_el_cartel_de_las_caras_se_lee_en_los_dos_temas(browser, base_url):
    """"Esperando el logo" (y "Sin dorso") se dibuja con el texto del tema, no con un gris fijo que daba 2,1:1 en
    claro y 2,7:1 en oscuro; y al cambiar de tema se vuelve a dibujar."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, color_scheme="light")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    pg = ctx.new_page()
    pg.goto(base_url + "logo.html")
    pg.wait_for_function(W + " && " + W + ".ready", timeout=READY_MS)
    esperar(pg, 0)                                   # se arma el ejemplo (LOG-009): se quitan las dos imágenes
    ir(pg, 2)
    pg.locator(T % "quitar-dorso").click()
    ir(pg, 1)
    pg.locator(T % "quitar-frente").click()
    pg.wait_for_function(W + ".prep === null && !" + W + ".busy")
    for tema in ("light", "dark"):
        pg.evaluate("(t) => { document.documentElement.dataset.theme = t; document.dispatchEvent(new CustomEvent('tema', { detail: t })); }", tema)
        r = pg.evaluate(CARTEL, "cv0")
        assert not r.get("sin_texto") and r["alfa"] == 255, (tema, r)
        assert r["k"] >= 4.5, (tema, r)
    ctx.close()


@pytest.mark.spec("LOG-003")
def test_misma_capa_o_relieve(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url)
    plano = pg.evaluate(W + ".summary.alto")
    assert not pg.locator("#relieve-row").is_visible()
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "modo-relieve").click()
    esperar(pg, b)
    assert pg.locator("#relieve-row").is_visible()
    assert pg.evaluate(W + ".summary.alto") == pytest.approx(plano + 0.8, abs=1e-6)
    assert "relieve" in pg.locator(T % "f-estilo").text_content().lower()
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "sl-relieve").fill("1.4")
    esperar(pg, b)
    assert pg.evaluate(W + ".summary.alto") == pytest.approx(plano + 1.4, abs=1e-6)
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-001")
def test_solo_frente(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url)
    b = pg.evaluate(W + ".builds")
    pg.locator(T % "quitar-dorso").click()
    esperar(pg, b)
    s = pg.evaluate(W + ".summary")
    assert not s["dos"] and len(s["escalas"]) == 1
    ir(pg, 3)
    assert "Solo frente" in pg.locator(T % "f-caras").inner_text()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-004")
def test_tarjeta_logo_en_el_inicio(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script("try { localStorage.setItem('tb-popup-macetas', '1') } catch (e) {}")
    pg.goto(base_url + "herramientas.html")
    card = pg.locator(T % "tool-logo")
    assert card.is_visible() and "Llavero desde tu logo" in card.inner_text()
    pg.wait_for_function("document.querySelector('[data-testid=tool-imagen-logo]').naturalWidth > 0")
    card.click()
    assert pg.locator(T % "popup-logo").is_visible()
    assert pg.locator(T % "abrir-logo").get_attribute("href") == "logo.html"
    ctx.close()


MEDIR = """async () => {
  const M = await import('./logo-motor.js');
  const st = window.__logo;
  const r = M.generate(st.prep, { ...st.builtOpts, cell: 0.1 });
  const out = [];
  for (const pt of r.parts) {
    const v = pt.mesh.v, t = pt.mesh.t;
    const E = new Map();
    for (let i = 0; i < t.length; i += 3) for (let e = 0; e < 3; e++) {
      const a = t[i + e], b = t[i + (e + 1) % 3]; const k = a < b ? a + '_' + b : b + '_' + a; E.set(k, (E.get(k) || 0) + 1);
    }
    let cerrada = true; for (const n of E.values()) if (n !== 2) { cerrada = false; break; }
    let zmax = -1e9, zmin = 1e9; for (let i = 2; i < v.length; i += 3) { zmax = Math.max(zmax, v[i]); zmin = Math.min(zmin, v[i]); }
    // bordes de la cara de arriba (contornos), quiebres > 20° y área de la cara de abajo
    const B = new Map();
    let area = 0;
    for (let i = 0; i < t.length; i += 3) {
      const tri = [t[i], t[i + 1], t[i + 2]];
      if (tri.every(k => Math.abs(v[k * 3 + 2] - zmin) < 1e-6)) {
        const [a, b, c] = tri.map(k => k * 3);
        area += Math.abs((v[b] - v[a]) * (v[c + 1] - v[a + 1]) - (v[b + 1] - v[a + 1]) * (v[c] - v[a])) / 2;
      }
      if (!tri.every(k => Math.abs(v[k * 3 + 2] - zmax) < 1e-6)) continue;
      for (let e = 0; e < 3; e++) { const a = tri[e], b = tri[(e + 1) % 3]; const k = a < b ? a + '_' + b : b + '_' + a; B.set(k, (B.get(k) || 0) + 1); }
    }
    const adj = new Map();
    for (const [k, n] of B) if (n === 1) { const [a, b] = k.split('_').map(Number); (adj.get(a) || adj.set(a, []).get(a)).push(b); (adj.get(b) || adj.set(b, []).get(b)).push(a); }
    // recorrer cada lazo en orden y medir el giro con signo en cada vértice. Un escalón de la
    // grilla es un zigzag: un quiebre de más de 20° y enseguida (a menos de 0,4 mm) otro de más
    // de 20° para el otro lado. Una curva lisa gira siempre para el mismo lado.
    const visto = new Set();
    let quiebres = 0, escalones = 0, total = 0, largo = 0;
    for (const s0 of adj.keys()) {
      if (visto.has(s0)) continue;
      const L = []; let prev = -1, cur = s0;
      while (!visto.has(cur)) { visto.add(cur); L.push(cur); const nx = adj.get(cur).find(x => x !== prev && !visto.has(x)); if (nx === undefined) break; prev = cur; cur = nx; }
      const n = L.length; if (n < 3) continue;
      const giro = [], tramo = [];
      for (let q = 0; q < n; q++) {
        const a = L[(q - 1 + n) % n], b = L[q], c = L[(q + 1) % n];
        const ux = v[b * 3] - v[a * 3], uy = v[b * 3 + 1] - v[a * 3 + 1], wx = v[c * 3] - v[b * 3], wy = v[c * 3 + 1] - v[b * 3 + 1];
        giro.push(Math.atan2(ux * wy - uy * wx, ux * wx + uy * wy));
        tramo.push(Math.hypot(wx, wy));
      }
      for (let q = 0; q < n; q++) {
        total++; largo += tramo[q];
        const g0 = giro[q], g1 = giro[(q + 1) % n];
        if (Math.abs(g0) > 0.35) quiebres++;
        if (Math.abs(g0) > 0.35 && Math.abs(g1) > 0.35 && g0 * g1 < 0 && tramo[q] < 0.4) escalones++;
      }
    }
    out.push({ name: pt.name, cerrada, quiebres, escalones, total, area, tramo: largo / Math.max(1, total) });
  }
  return { out, disco: Math.PI * r.G.R ** 2 - Math.PI * r.G.ro ** 2 };
}"""


@pytest.mark.spec("LOG-005")
def test_bordes_lisos_sin_escalones(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url)
    r = pg.evaluate(MEDIR)
    caras = {}
    for p in r["out"]:
        assert p["cerrada"], p["name"]
        if p["name"] == "nucleo":
            assert p["quiebres"] == 0 and p["total"] > 500
            continue
        # antes: entre el 66 % y el 88 % de los vértices eran zigzag de la grilla (ahora ~1 %)
        assert p["escalones"] < 0.05 * p["total"], p
        assert p["tramo"] > 0.3, p                          # antes 0,23 mm de promedio
        cara = p["name"].split("_")[0]
        caras[cara] = caras.get(cara, 0) + p["area"]
    assert set(caras) == {"frente", "dorso"}
    for cara, a in caras.items():
        assert abs(a - r["disco"]) < 0.001 * r["disco"], (cara, a, r["disco"])
    assert not errores, errores
    ctx.close()


# ---------------------------------------------------------------- dibujos que no son redondos
def sticker_apaisado(tmp_path):
    """Un sticker inventado, apaisado (3:2), en blanco y negro con antialias: una placa negra
    redondeada con un texto blanco adentro y arriba una lengüeta con el agujero dibujado."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 820
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.ellipse((510, 40, 690, 220), fill="black")                     # la lengüeta de arriba
    d.ellipse((568, 98, 632, 162), fill="white")                     # su agujero (Ø 64 px)
    d.rounded_rectangle((60, 170, 1140, 780), radius=140, fill="black")
    d.rounded_rectangle((110, 220, 1090, 730), radius=100, fill="white")
    d.rounded_rectangle((150, 260, 1050, 690), radius=70, fill="black")
    try:
        f = ImageFont.truetype("DejaVuSans-Bold.ttf", 150)
    except OSError:
        f = ImageFont.load_default()
    d.text((600, 475), "HOLA", fill="white", font=f, anchor="mm")
    im = im.resize((W // 2, H // 2), Image.LANCZOS)                 # bordes suavizados (grises)
    p = tmp_path / "sticker.png"
    im.save(p)
    return str(p), (1140 - 60) / (780 - 40)                          # proporción ancho/alto del dibujo


def subir(pg, ruta):
    n = pg.evaluate(W + ".builds")
    pg.set_input_files(T % "inp-frente", ruta)
    esperar(pg, n)
    ajustes(pg)


def abrir_vacio(browser, base_url, descargas=False):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=descargas)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "usuario"}))
    pg = ctx.new_page()
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "logo.html")
    pg.wait_for_function(W + " && " + W + ".ready", timeout=READY_MS)
    esperar(pg, 0)                                   # primero se arma el ejemplo; después se sube el dibujo
    ajustes(pg)
    return ctx, pg, errores


# medidas de lo que se armó: mallas cerradas, área del núcleo y de los colores de la cara de
# arriba, huecos del núcleo y caja del dibujo (lo que no es fondo) en la cara del frente
MALLAS = """async () => {
  const M = await import('./logo-motor.js');
  const st = window.__logo;
  const r = M.generate(st.prep, { ...st.builtOpts, cell: 0.1 });
  const res = { partes: [], G: { ancho: r.G.ancho, alto: r.G.alto, hole: r.G.hole } };
  for (const pt of r.parts) {
    const v = pt.mesh.v, t = pt.mesh.t, E = new Map();
    for (let i = 0; i < t.length; i += 3) for (let e = 0; e < 3; e++) {
      const a = t[i + e], b = t[i + (e + 1) % 3]; const k = a < b ? a + '_' + b : b + '_' + a; E.set(k, (E.get(k) || 0) + 1);
    }
    let cerrada = t.length > 0; for (const n of E.values()) if (n !== 2) { cerrada = false; break; }
    let zmin = 1e9; for (let i = 2; i < v.length; i += 3) zmin = Math.min(zmin, v[i]);
    let area = 0;
    for (let i = 0; i < t.length; i += 3) {
      const [a, b, c] = [t[i] * 3, t[i + 1] * 3, t[i + 2] * 3];
      if ([a, b, c].every(k => Math.abs(v[k + 2] - zmin) < 1e-6))
        area += Math.abs((v[b] - v[a]) * (v[c + 1] - v[a + 1]) - (v[b + 1] - v[a + 1]) * (v[c] - v[a])) / 2;
    }
    res.partes.push({ name: pt.name, cerrada, area, volumen: M.volumen(pt.mesh) });
  }
  // caja del dibujo en la grilla del frente: celdas que no son del color de fondo
  const G = r.G, N = G.N, g = G.grids[0], bg = st.prep.sides[0].info.bg;
  let x0 = N, x1 = -1, y0 = N, y1 = -1;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const c = g[j * N + i];
    const x = G.org + (i + .5) * G.cell, y = G.org + (j + .5) * G.cell;
    // en el círculo no cuentan el aro ni el borde del agujero (son del disco, no del dibujo)
    const delDisco = G.forma === 'circulo' && (Math.hypot(x, y) > G.Rin - 0.3 || (G.rim > 0 && Math.hypot(x - G.hole.x, y - G.hole.y) < G.rim + 0.3));
    if (c >= 0 && c !== bg && !delDisco) {
      if (i < x0) x0 = i; if (i > x1) x1 = i; if (j < y0) y0 = j; if (j > y1) y1 = j;
    }
  }
  res.dibujo = { ancho: (x1 - x0 + 1) * G.cell, alto: (y1 - y0 + 1) * G.cell };
  return res;
}"""


def revisar_mallas(r):
    for p in r["partes"]:
        assert p["cerrada"] and p["volumen"] > 0, p
    nucleo = [p for p in r["partes"] if p["name"] == "nucleo"][0]
    frente = sum(p["area"] for p in r["partes"] if p["name"].startswith("frente"))
    assert abs(frente - nucleo["area"]) < 0.005 * nucleo["area"], (frente, nucleo["area"])
    return nucleo


@pytest.mark.spec("LOG-006")
def test_contorno_del_dibujo(browser, base_url, tmp_path):
    ruta, prop = sticker_apaisado(tmp_path)
    ctx, pg, errores = abrir_vacio(browser, base_url, descargas=True)
    subir(pg, ruta)
    st = pg.evaluate(W + ".summary")
    assert pg.evaluate(W + ".forma") == "contorno"
    assert pg.locator(T % "forma-contorno").get_attribute("aria-pressed") == "true"
    assert st["forma"] == "contorno" and st["agujeroTipo"] == "dibujo", st
    assert st["sku"] == "LLAVERO-LOGO-60-PLANO-CONTORNO"
    assert st["ancho"] == pytest.approx(60 + 2 * 0.8, abs=1.0)            # el lado pedido + el borde
    assert st["ancho"] / st["largo"] == pytest.approx(prop, rel=0.06)
    assert "del dibujo" in pg.locator(T % "f-agujero").text_content()
    ajustes(pg)
    r = pg.evaluate(MALLAS)
    revisar_mallas(r)
    assert r["G"]["hole"]["tipo"] == "dibujo"
    # el agujero dibujado (Ø 64 px de 1080 px de dibujo, a 60 mm) queda donde estaba: arriba al medio
    assert r["G"]["hole"]["r"] * 2 == pytest.approx(64 / 1080 * 60, rel=0.15)
    assert abs(r["G"]["hole"]["x"]) < 1.0 and r["G"]["hole"]["y"] > 0.3 * st["largo"] / 2

    # una argolla agregada arriba: la pieza crece hacia arriba y el agujero es el elegido
    n = pg.evaluate(W + ".builds")
    pg.select_option(T % "sel-agujero", "argolla")
    esperar(pg, n)
    st2 = pg.evaluate(W + ".summary")
    assert st2["agujeroTipo"] == "argolla" and st2["agujero"] == pytest.approx(3.0)
    assert st2["largo"] > st["largo"] + 2
    revisar_mallas(pg.evaluate(MALLAS))

    # sin agujero
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "chk-agujero").uncheck()
    esperar(pg, n)
    st3 = pg.evaluate(W + ".summary")
    assert st3["agujero"] == 0 and st3["agujeroTipo"] == "no"
    revisar_mallas(pg.evaluate(MALLAS))
    pg.locator(T % "chk-agujero").check()
    esperar(pg, n + 1)

    # en relieve también cierra
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "modo-relieve").click()
    esperar(pg, n)
    revisar_mallas(pg.evaluate(MALLAS))

    ir(pg, 3)
    with pg.expect_download() as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename == "llavero_logo_60mm_relieve_contorno.3mf"
    nombres, ext, zs = partes_3mf(open(dl.value.path(), "rb").read())
    assert nombres[0] == "nucleo" and len(nombres) >= 3
    assert not pg.evaluate(W + ".errors") and not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-007")
def test_dibujo_apaisado_en_el_circulo_sin_deformar(browser, base_url, tmp_path):
    ruta, prop = sticker_apaisado(tmp_path)
    ctx, pg, errores = abrir_vacio(browser, base_url)
    subir(pg, ruta)
    assert pg.evaluate(W + ".prep.redondo") is False
    # blanco y negro con antialias: 2 filamentos aunque el selector diga 4
    assert pg.locator(T % "sel-colores").input_value() == "4"
    assert len(pg.evaluate(W + ".prep.pal")) == 2
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "forma-circulo").click()
    esperar(pg, n)
    st = pg.evaluate(W + ".summary")
    assert st["forma"] == "circulo" and st["sku"] == "LLAVERO-LOGO-60-PLANO" and not st["warnings"], st
    r = pg.evaluate(MALLAS)
    revisar_mallas(r)
    d = r["dibujo"]
    assert d["ancho"] / d["alto"] == pytest.approx(prop, rel=0.06), d     # antes se estiraba a 1:1
    assert d["ancho"] > 0.75 * 60                                       # entra entero y grande
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-006", "LOG-007")
def test_el_ejemplo_redondo_sigue_en_circulo(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url)
    assert pg.evaluate(W + ".prep.redondo") is True
    assert pg.evaluate(W + ".forma") == "circulo"
    assert pg.evaluate(W + ".summary.sku") == "LLAVERO-LOGO-60-PLANO"
    assert len(pg.evaluate(W + ".prep.pal")) == 4
    # también se puede hacer con su contorno (un círculo con borde y una argolla agregada)
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "forma-contorno").click()
    esperar(pg, n)
    st = pg.evaluate(W + ".summary")
    assert st["forma"] == "contorno" and st["agujeroTipo"] == "argolla", st
    revisar_mallas(pg.evaluate(MALLAS))
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-008")
def test_mi_ams_cada_color_en_su_ranura(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, descargas=True)
    pg.evaluate("() => localStorage.removeItem('motorcito-ams')")
    pg.reload()
    pg.wait_for_function(W + " && " + W + ".ready", timeout=READY_MS)
    esperar(pg, 0)
    ajustes(pg)
    st = pg.evaluate("({ams: __logo.ams, ranura: __logo.ranura, prep: {dark: __logo.prep.dark}, summary: {warnings: __logo.summary.warnings}})")
    assert [r["nombre"] for r in st["ams"]] == ["Blanco jade", "Negro", "Rojo", "Cian"]
    ranura = st["ranura"]
    assert sorted(ranura) == [1, 2, 3, 4]                                    # una ranura por color
    assert ranura[st["prep"]["dark"]] == 2                                   # el negro (núcleo) a A2
    assert not st["summary"]["warnings"]

    # el fondo (filamento-1 de la lista) a A3, y en A3 una bobina amarilla
    n = pg.evaluate(W + ".builds")
    pg.select_option(T % "ams-color-3", "#F4EE2A")
    esperar(pg, n)
    n = pg.evaluate(W + ".builds")
    pg.select_option(T % "ranura-1", "3")
    esperar(pg, n)
    bg = pg.evaluate(W + ".prep.sides[0].info.bg")
    assert pg.evaluate(W + ".ranura")[bg] == 3
    assert pg.evaluate("window.__logoViewer.mats.COLOR3.color.getHexString()") == "f4ee2a"
    assert any("misma bobina (A3)" in w for w in pg.evaluate(W + ".summary.warnings"))   # el rojo también estaba en A3
    assert "AMS A3 · Amarillo" in pg.locator("#facts").text_content()

    ir(pg, 3)
    with pg.expect_download() as dl:
        pg.locator(T % "btn-3mf").click()
    data = open(dl.value.path(), "rb").read()
    nombres, ext, zs = partes_3mf(data)
    assert nombres[0] == "nucleo" and ext[0] == "2"
    assert {(n_, e) for n_, e in zip(nombres, ext)} >= {("frente_A3", "3"), ("dorso_A3", "3")}
    assert all(n_ == "nucleo" or n_.endswith("_A" + e) for n_, e in zip(nombres, ext))
    modelo = zipfile.ZipFile(io.BytesIO(data)).read("3D/3dmodel.model").decode()
    assert len(re.findall(r"<item ", modelo)) == 1                           # un solo llavero

    with pg.expect_download() as dl:
        pg.locator(T % "btn-stl").click()
    stls = zipfile.ZipFile(dl.value.path()).namelist()
    assert "llavero_logo_60mm_plano_A3.stl" in stls and "llavero_logo_60mm_plano_A2.stl" in stls

    # el AMS queda guardado
    pg.reload()
    pg.wait_for_function(W + " && " + W + ".ready", timeout=READY_MS)
    assert [r["nombre"] for r in pg.evaluate(W + ".ams")] == ["Blanco jade", "Negro", "Amarillo", "Cian"]
    assert pg.locator(T % "ams-color-3").input_value() == "#F4EE2A"
    assert not pg.evaluate(W + ".errors") and not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-009")
def test_al_entrar_ya_hay_un_llavero_de_ejemplo(browser, base_url, tmp_path):
    ctx, pg, errores = abrir_vacio(browser, base_url)
    st = pg.evaluate("({ej: __logo.ejemploInicial, sku: __logo.summary.sku, n: __logo.builds, fil: __logo.summary.filamentos.length})")
    assert st["sku"] == "LLAVERO-LOGO-60-PLANO" and st["fil"] == 4 and st["n"] >= 1, st
    pg.wait_for_function(W + ".ejemploInicial === true", timeout=READY_MS)
    assert pg.locator("#drop0 img").count() == 1 and pg.locator("#drop1 img").count() == 1
    assert "ejemplo" in pg.locator(T % "estado").inner_text().lower()
    assert len(pg.evaluate(W + ".viewer.meshes")) >= 3                       # se ve en la vista 3D
    # se puede tocar enseguida: cambiar el diámetro rearma el llavero
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "sl-diametro").fill("70")
    esperar(pg, n)
    assert pg.evaluate(W + ".summary.sku") == "LLAVERO-LOGO-70-PLANO"
    # el logo propio reemplaza al ejemplo
    ruta, _ = sticker_apaisado(tmp_path)
    subir(pg, ruta)
    assert pg.evaluate(W + ".forma") == "contorno" and pg.evaluate(W + ".summary.sku").endswith("-CONTORNO")
    assert pg.locator("#drop1 img").count() == 0 and pg.evaluate(W + ".imgs[1]") is None   # sin el dorso del ejemplo
    assert pg.evaluate(W + ".summary.dos") is False
    assert not errores, errores
    ctx.close()


# huecos del color de fondo (componentes que no son la zona grande) en la cara del frente, en mm²
HUECOS = """async () => {
  const M = await import('./logo-motor.js');
  const st = window.__logo;
  const r = M.generate(st.prep, { ...st.builtOpts, cell: 0.08 });
  const G = r.G, N = G.N, g = G.grids[0], bg = st.prep.sides[0].info.bg, vis = new Uint8Array(N * N), areas = [];
  for (let s = 0; s < N * N; s++) {
    if (g[s] !== bg || vis[s]) continue;
    let n = 0; const pila = [s]; vis[s] = 1;
    while (pila.length) { const k = pila.pop(); n++; const x = k % N;
      for (const q of [x > 0 ? k - 1 : -1, x < N - 1 ? k + 1 : -1, k - N, k + N])
        if (q >= 0 && q < N * N && !vis[q] && g[q] === bg) { vis[q] = 1; pila.push(q); } }
    areas.push(n * G.cell * G.cell);
  }
  areas.sort((a, b) => b - a);
  return areas.slice(1);
}"""


@pytest.mark.spec("LOG-010")
def test_letras_chicas_con_sus_huecos(browser, base_url, tmp_path):
    ctx, pg, errores = abrir(browser, base_url)
    huecos = pg.evaluate(HUECOS)
    assert len(huecos) == 4 and min(huecos) >= 0.15, huecos          # las "A" y la "R" de SANTA TERESITA
    revisar_mallas(pg.evaluate(MALLAS))
    # un JPG: el halo oscuro alrededor del rojo no es un color del dibujo
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (900, 700), "white")
    d = ImageDraw.Draw(im)
    d.ellipse((150, 100, 470, 420), fill=(220, 30, 40)); d.ellipse((430, 100, 750, 420), fill=(220, 30, 40))
    d.polygon([(165, 320), (735, 320), (450, 650)], fill=(220, 30, 40))
    ruta = tmp_path / "corazon.jpg"
    im.save(ruta, quality=70)
    subir(pg, str(ruta))
    assert len(pg.evaluate(W + ".prep.pal")) == 2, pg.evaluate(W + ".prep.pal")
    revisar_mallas(pg.evaluate(MALLAS))
    assert not errores, errores
    ctx.close()


TAPA_NEGRA = """async ([cx, cy, r]) => {
  // de la malla del frente, qué parte de un círculo (mm) queda del color oscuro, medido en una grilla fina
  const M = await import('./logo-motor.js'), st = window.__logo;
  const g = M.generate(st.prep, { ...st.builtOpts, cell: 0.08 });
  const pts = []; for (let y = -r; y <= r; y += 0.02) for (let x = -r; x <= r; x += 0.02) if (x * x + y * y <= r * r) pts.push([cx + x, cy + y]);
  const dentro = new Uint8Array(pts.length);
  for (const p of g.parts.filter(p => p.name.startsWith('frente') && p.ci === st.prep.dark)) {
    const v = p.mesh.v, t = p.mesh.t; let zt = -1e9; for (let i = 2; i < v.length; i += 3) zt = Math.max(zt, v[i]);
    for (let i = 0; i < t.length; i += 3) {
      const a = t[i] * 3, b = t[i + 1] * 3, d = t[i + 2] * 3;
      if (Math.abs(v[a + 2] - zt) > 1e-4 || Math.abs(v[b + 2] - zt) > 1e-4 || Math.abs(v[d + 2] - zt) > 1e-4) continue;
      const ar = (v[b] - v[a]) * (v[d + 1] - v[a + 1]) - (v[d] - v[a]) * (v[b + 1] - v[a + 1]); if (Math.abs(ar) < 1e-12) continue;
      pts.forEach(([px, py], k) => { if (dentro[k]) return;
        const w1 = ((v[b] - px) * (v[d + 1] - py) - (v[d] - px) * (v[b + 1] - py)) / ar, w2 = ((v[d] - px) * (v[a + 1] - py) - (v[a] - px) * (v[d + 1] - py)) / ar;
        if (w1 >= 0 && w2 >= 0 && w1 + w2 <= 1) dentro[k] = 1; });
    }
  }
  return dentro.reduce((s, x) => s + x, 0) / pts.length;
}"""


@pytest.mark.spec("LOG-018")
def test_letras_chicas_con_su_forma(browser, base_url, tmp_path):
    """Una "O" de 2,4 mm (trazo de 0,6 mm) en un logo de 60 mm: el hueco sigue abierto y el trazo
    tiene su ancho (el borde entre colores se mide adentro de cada celda, no en la escalera)."""
    from PIL import Image, ImageDraw
    S = 1000                                                    # 1000 px ≈ 60 mm → 16,7 px/mm
    im = Image.new("RGB", (S, S), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, S - 1, S - 1), fill=(0, 0, 0))
    d.ellipse((40, 40, S - 41, S - 41), fill=(255, 255, 255))
    c, ro, ri = S // 2, 20, 10                                  # O de 2,4 mm con hueco de 1,2 mm
    d.ellipse((c - ro, c - ro, c + ro, c + ro), fill=(0, 0, 0))
    d.ellipse((c - ri, c - ri, c + ri, c + ri), fill=(255, 255, 255))
    ruta = tmp_path / "o.png"
    im.save(ruta)
    ctx, pg, errores = abrir_vacio(browser, base_url)
    subir(pg, str(ruta))
    s = pg.evaluate(W + ".summary")
    assert s["valid"] and s["forma"] == "circulo", s
    mm = s["ancho"] / S                                         # mm por px del dibujo
    hueco = pg.evaluate(TAPA_NEGRA, [0, 0, ri * mm * 0.6])
    trazo = pg.evaluate(TAPA_NEGRA, [0, 0, ro * mm])
    ideal = 1 - (ri / ro) ** 2                                  # parte negra del círculo de afuera
    assert hueco < 0.1, hueco                                   # el hueco de la O sigue abierto
    assert abs(trazo - ideal) < 0.18, (trazo, ideal)            # y el trazo tiene su grosor
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-019")
def test_contorno_a_la_vista(browser, base_url):
    ctx, pg, errores = abrir_vacio(browser, base_url)
    pg.wait_for_function(W + ".builds >= 1 && !" + W + ".busy", timeout=READY_MS)
    ir(pg, 2)
    assert pg.locator(T % "contorno-normal").get_attribute("aria-pressed") == "true"
    assert pg.locator(T % "sl-contorno").is_visible()                 # a la vista, sin abrir Ajustes
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "contorno-grueso").click()
    esperar(pg, n)
    G = pg.evaluate("(async () => { const M = await import('./logo-motor.js'), st = window.__logo; const g = M.generate(st.prep, st.builtOpts).G; return [g.R, g.Rin]; })()")
    assert abs(G[0] - G[1] - 1.2) < 1e-6, G
    assert pg.locator(T % "contorno-grueso").get_attribute("aria-pressed") == "true"
    n = pg.evaluate(W + ".builds")
    pg.evaluate("() => { const s = document.querySelector('#outline'); s.value = 1.0; s.dispatchEvent(new Event('input')); s.dispatchEvent(new Event('change')); }")
    esperar(pg, n)
    assert pg.evaluate(W + ".builtOpts.outline") == 1.0
    assert all(pg.locator(T % k).get_attribute("aria-pressed") == "false" for k in ("contorno-fino", "contorno-normal", "contorno-grueso", "contorno-extra"))
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "deshacer").click()
    esperar(pg, n)
    assert pg.evaluate(W + ".builtOpts.outline") == 1.2
    assert pg.locator(T % "contorno-grueso").get_attribute("aria-pressed") == "true"
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-019")
def test_huecos_finos_entre_letras(browser, base_url, tmp_path):
    """Un hueco de 0,2 mm entre dos barras negras y una línea de 0,2 mm siguen en el archivo."""
    from PIL import Image, ImageDraw
    S = 1000
    im = Image.new("RGB", (S, S), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, S - 1, S - 1), fill=(0, 0, 0))
    d.ellipse((30, 30, S - 31, S - 31), fill=(255, 255, 255))
    ctx, pg, errores = abrir_vacio(browser, base_url)
    ruta = tmp_path / "barras.png"
    # se dibuja en mm del llavero: se mide la escala del dibujo con un primer intento y se rehace
    im.save(ruta)
    subir(pg, str(ruta))
    mm = pg.evaluate("(async () => { const M = await import('./logo-motor.js'), st = window.__logo; const g = M.generate(st.prep, st.builtOpts).G; return g.Rin * st.builtOpts.scales[0] / (" + str(S) + " / 2); })()")
    px = 1 / mm                                                   # px del dibujo por mm del llavero
    c = S // 2
    hueco, linea = 0.15 * px, 0.15 * px
    d.rectangle((c - 200, c - 120, c - hueco / 2, c - 60), fill=(0, 0, 0))
    d.rectangle((c + hueco / 2, c - 120, c + 200, c - 60), fill=(0, 0, 0))
    d.rectangle((c - linea / 2, c + 40, c + linea / 2, c + 160), fill=(0, 0, 0))
    ruta2 = tmp_path / "barras2.png"
    im.save(ruta2)
    subir(pg, str(ruta2))
    celda = pg.evaluate(W + ".celdas.archivo")
    assert celda <= 0.06
    def oscuro(x, y):
        return pg.evaluate("""async ([x, y, celda]) => { const M = await import('./logo-motor.js'), st = window.__logo;
          const g = M.generate(st.prep, { ...st.builtOpts, cell: celda });
          for (const p of g.parts.filter(p => p.name.startsWith('frente') && p.ci === st.prep.dark)) {
            const v = p.mesh.v, t = p.mesh.t; let zt = -1e9; for (let i = 2; i < v.length; i += 3) zt = Math.max(zt, v[i]);
            for (let i = 0; i < t.length; i += 3) { const a = t[i]*3, b = t[i+1]*3, d = t[i+2]*3;
              if (Math.abs(v[a+2]-zt) > 1e-4 || Math.abs(v[b+2]-zt) > 1e-4 || Math.abs(v[d+2]-zt) > 1e-4) continue;
              const ar = (v[b]-v[a])*(v[d+1]-v[a+1])-(v[d]-v[a])*(v[b+1]-v[a+1]); if (Math.abs(ar) < 1e-12) continue;
              const w1 = ((v[b]-x)*(v[d+1]-y)-(v[d]-x)*(v[b+1]-y))/ar, w2 = ((v[d]-x)*(v[a+1]-y)-(v[a]-x)*(v[d+1]-y))/ar;
              if (w1 >= 0 && w2 >= 0 && w1 + w2 <= 1) return true; } }
          return false; }""", [x, y, celda])
    yb = 90 * mm                                                  # centro de las barras (y hacia arriba)
    assert oscuro(-1.0, yb) and oscuro(1.0, yb)                   # las barras están
    assert not oscuro(0, yb)                                      # y el hueco de 0,2 mm sigue abierto
    assert oscuro(0, -100 * mm)                                   # la línea de 0,2 mm está
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-021")
def test_curvas_lisas(browser, base_url, tmp_path):
    from PIL import Image, ImageDraw
    S, W = 4, 400                                              # se dibuja grande y se achica: antialias real
    im = Image.new("RGB", (W * S, W * S), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, W * S - 1, W * S - 1), fill=(0, 0, 0))
    d.ellipse((12 * S, 12 * S, (W - 12) * S, (W - 12) * S), fill=(255, 255, 255))
    c, r = W * S / 2, 110 * S
    d.ellipse((c - r, c - r, c + r, c + r), fill=(220, 30, 30))
    ruta = tmp_path / "disco.png"
    im.resize((W, W), Image.LANCZOS).save(ruta)
    ctx, pg, errores = abrir_vacio(browser, base_url)
    subir(pg, str(ruta))
    m = pg.evaluate("""async () => { const M = await import('./logo-motor.js'), st = window.__logo;
      const g = M.generate(st.prep, { ...st.builtOpts, cell: st.celdas.archivo });
      const rojo = st.prep.pal.findIndex(c => c[0] > 150 && c[1] < 100);
      const p = g.parts.find(p => p.name.startsWith('frente') && p.ci === rojo);
      const v = p.mesh.v; let zt = -1e9; for (let i = 2; i < v.length; i += 3) zt = Math.max(zt, v[i]);
      const R = []; for (let i = 0; i < v.length; i += 3) if (Math.abs(v[i + 2] - zt) < 1e-4) R.push(Math.hypot(v[i], v[i + 1]));
      const mu = R.reduce((a, b) => a + b, 0) / R.length, sd = Math.sqrt(R.reduce((a, b) => a + (b - mu) ** 2, 0) / R.length);
      return { SRC: M.SRC, n: R.length, sd, rango: Math.max(...R) - Math.min(...R) }; }""")
    assert m["SRC"] >= 1600 and m["n"] > 100, m
    assert m["sd"] < 0.017 and m["rango"] < 0.085, m
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-022")
def test_fondo_negro_y_lineas_finas(browser, base_url, tmp_path):
    from PIL import Image, ImageDraw
    L = 400
    im = Image.new("RGB", (L, L), (0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((60, 220, 200, 300), fill=(230, 70, 70))           # un bloque
    d.rectangle((0, 300, 120, 399), fill=(230, 70, 70))            # llega al borde de la imagen
    d.line((300, 80, 300, 330), fill=(230, 70, 70), width=1)        # el hilo: 1 px
    ruta = tmp_path / "negro.png"
    im.save(ruta)
    ctx, pg, errores = abrir_vacio(browser, base_url)
    subir(pg, str(ruta))
    prep = pg.evaluate("(() => { const p = window.__logo.prep; return { pal: p.pal, redondo: p.redondo }; })()")
    assert len(prep["pal"]) == 2 and all(max(c) < 250 for c in prep["pal"]), prep   # sin blanco
    assert not prep["redondo"]
    ir(pg, 2)
    if pg.evaluate(W + ".forma") != "circulo":
        n = pg.evaluate(W + ".builds")
        pg.locator("[data-forma=circulo]").first.click()
        esperar(pg, n)
    # el hilo: en el archivo, entero de punta a punta y de 0,3 mm o más
    r = pg.evaluate("""async () => { const M = await import('./logo-motor.js'), st = window.__logo;
      const g = M.generate(st.prep, { ...st.builtOpts, cell: st.celdas.archivo }), G = g.G;
      const rojo = st.prep.pal.findIndex(c => c[0] > 150), grid = G.grids[0];
      // columnas con rojo a la derecha del bloque: la del hilo
      const cols = new Map();
      for (let j = 0; j < G.N; j++) for (let i = 0; i < G.N; i++) {
        const x = G.org + (i + 0.5) * G.cell; if (x < 4) continue;
        if (grid[j * G.N + i] === rojo) { const c = cols.get(i) || []; c.push(j); cols.set(i, c); }
      }
      const ancho = cols.size * G.cell;
      let hueco = 0;
      for (const js of cols.values()) { js.sort((a, b) => a - b); for (let k = 1; k < js.length; k++) hueco = Math.max(hueco, js[k] - js[k - 1] - 1); }
      const largo = Math.max(...[...cols.values()].map(js => js.length)) * G.cell;
      return { ancho, hueco, largo }; }""")
    assert r["ancho"] >= 0.3 and r["largo"] > 20 and r["hueco"] == 0, r
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("LOG-023")
def test_prompt_para_preparar_cualquier_imagen(browser, base_url):
    """El primer texto para ChatGPT sirve con cualquier imagen: pide lo que el motor necesita."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'};")
    pg = ctx.new_page()
    pg.goto(base_url + "logo.html")
    pg.locator(T % "ayuda-chatgpt").locator("summary").click()
    caja = pg.locator(T % "prompt-adaptar")
    assert caja.is_visible()
    texto = caja.input_value()
    for pide in ("adjunto una imagen", "sin cambiar el diseño", "letra por letra", "Máximo 4 colores planos",
                 "sin degradados", "contorno negro grueso", "1,5 %", "una sola pieza", "fondo blanco liso",
                 "Imagen cuadrada", "Devolveme sólo la imagen"):
        assert pide.lower() in texto.lower(), pide
    assert "[" not in texto                        # no hay nada para completar: va tal cual
    # es el primero, antes de los de armar un logo de cero
    assert caja.bounding_box()["y"] < pg.locator(T % "prompt-frente").bounding_box()["y"]
    pg.locator(T % "copiar-adaptar").click()
    pg.wait_for_function("(t) => navigator.clipboard.readText().then((c) => c === t)", arg=texto, timeout=5000)
    ctx.close()
