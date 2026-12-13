# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Las imágenes de perfil en azul, tal como las pinta el navegador a 32 px (IDV-014; diseño 044, PR 8, decisión D8).

La paleta y los identificadores los mira tests/motor/test_avatares_marca.py; acá se dibuja cada SVG en un lienzo de
32 x 32 y se miden los píxeles: que la figura se vea (ni vacía ni tapando todo), que el fondo pintado sea el de la
paleta y que se separe del fondo real de la página en los dos temas."""
import pytest

IDS = ["oso", "perro", "gato", "pata", "hueso", "impresora", "cubo", "capas", "planta", "mate", "rayo", "estrella",
       "corazon", "engranaje", "montana", "luna"]
AZULES = {"oso": "#0095f6", "mate": "#0061a3", "gato": "#1e3a5f", "engranaje": "#38bdf8"}

PINTAR = """async () => {
  const { AVATARES, srcCara, esAvatar } = await import('/avatares.js');
  const cs = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const px = (c) => { const x = document.createElement('canvas').getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 1, 1);
    return [...x.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const out = { ids: AVATARES.map((a) => a.id), guardados: AVATARES.every((a) => esAvatar('av:' + a.id)), fotos: {} };
  for (const a of AVATARES) {
    const img = new Image(); img.src = srcCara('av:' + a.id); await img.decode();
    const cv = document.createElement('canvas'); cv.width = cv.height = 32;
    const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0, 32, 32);
    const d = cx.getImageData(0, 0, 32, 32).data, fondo = [d[0], d[1], d[2]];
    let otros = 0; const cuenta = {};
    for (let i = 0; i < d.length; i += 4) {
      if (Math.abs(d[i] - fondo[0]) + Math.abs(d[i + 1] - fondo[1]) + Math.abs(d[i + 2] - fondo[2]) > 60) otros++;
      const k = d[i] + ',' + d[i + 1] + ',' + d[i + 2]; cuenta[k] = (cuenta[k] || 0) + 1; }
    const fig = Object.entries(cuenta).filter(([k]) => k !== fondo.join(',')).sort((p, q) => q[1] - p[1])[0];
    out.fotos[a.id] = { fondo, otros: otros / 1024, figura: fig ? fig[0].split(',').map(Number) : null };
  }
  out.lienzos = {};
  for (const t of ['light', 'dark']) { document.documentElement.dataset.theme = t;
    out.lienzos[t] = [px(cs('--color-canvas')), px(cs('--color-panel'))]; }
  return out;
}"""


def lum(c):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (f(v / 255) for v in c)
    return .2126 * r + .7152 * g + .0722 * b


def contraste(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


@pytest.mark.spec("IDV-014")
def test_las_cuatro_imagenes_azules_se_ven_a_32_px_sobre_los_dos_temas(browser, base_url):
    ctx = browser.new_context(viewport={"width": 390, "height": 600}, color_scheme="light")
    page = ctx.new_page()
    page.goto(base_url + "licencia.html")                       # la página más liviana que carga los tokens
    r = page.evaluate(PINTAR)
    assert r["ids"] == IDS and r["guardados"], r["ids"]
    for id_, azul in AZULES.items():
        f = r["fotos"][id_]
        # el navegador pinta el fondo de la paleta (a 32 px el borde de la figura se mezcla, pero la esquina no)
        assert all(abs(a - b) <= 2 for a, b in zip(f["fondo"], rgb(azul))), (id_, f["fondo"], azul)
        assert .08 <= f["otros"] <= .60, (id_, "la figura no se ve o tapa todo el fondo", f["otros"])
        assert f["figura"] and contraste(f["fondo"], f["figura"]) >= 3, (id_, "la figura casi no se separa del fondo", f)
        for t, lienzos in r["lienzos"].items():
            for lienzo in lienzos:
                assert contraste(f["fondo"], lienzo) >= 1.3, (id_, t, "el fondo se pierde contra la página", lienzo)
    azules = [tuple(r["fotos"][i]["fondo"]) for i in AZULES]
    assert len(set(azules)) == 4, "las cuatro tienen el mismo fondo que otra"
    ctx.close()
