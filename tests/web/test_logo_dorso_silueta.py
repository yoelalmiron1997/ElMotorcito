# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""El dorso escrito (texto o Instagram) en la forma Silueta llena la pieza, sin el disco (LOG-016)."""
import pytest

from test_logo import MALLAS, T, W, abrir_vacio, esperar, ir, revisar_mallas, subir


def sticker(ruta):
    """Sticker inventado apaisado, no redondo: mancha negra con bultos a los costados, letras blancas y
    un agujero dibujado arriba, sobre fondo blanco."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1500, 1000), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((150, 260, 1350, 900), radius=120, fill=(0, 0, 0))
    for cx, cy, r in ((150, 520, 140), (1350, 520, 140), (450, 260, 150), (1050, 260, 150), (750, 170, 130)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(0, 0, 0))
    d.ellipse((705, 95, 795, 185), fill=(255, 255, 255))           # el agujero dibujado
    try:
        f = ImageFont.truetype("DejaVuSans-Bold.ttf", 300)
    except OSError:
        f = ImageFont.load_default()
    d.text((750, 600), "HOLA", fill=(255, 255, 255), font=f, anchor="mm")
    im.save(ruta)
    return str(ruta)


# celdas del dorso del color del texto, fuera de la franja del borde, y su distancia (mm) al borde de la pieza
TINTA_AL_BORDE = """async () => {
  const M = await import('./logo-motor.js'), st = window.__logo;
  const r = M.generate(st.prep, { ...st.builtOpts, cell: 0.2 }), G = r.G, N = G.N, n = N * N;
  const tinta = st.prep.dark, g = G.grids[1];
  // distancia en celdas al afuera de la pieza (BFS 8-vecinos)
  const D = new Int32Array(n).fill(-1), cola = new Int32Array(n); let a = 0, b = 0;
  for (let k = 0; k < n; k++) if (!G.solid[k]) { D[k] = 0; cola[b++] = k; }
  while (a < b) { const k = cola[a++], x = k % N, y = (k - x) / N;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const X = x + dx, Y = y + dy;
      if (X < 0 || Y < 0 || X >= N || Y >= N) continue; const q = Y * N + X; if (D[q] < 0) { D[q] = D[k] + 1; cola[b++] = q; } } }
  let minimo = 1e9, celdas = 0, fondo = 0;
  for (let k = 0; k < n; k++) {
    if (!G.solid[k] || G.bandaD[k] > 0) continue;
    if (g[k] === tinta) { celdas++; minimo = Math.min(minimo, D[k] * G.cell); } else fondo++;
  }
  return { minimo, celdas, fondo };
}"""


@pytest.mark.spec("LOG-016")
def test_dorso_escrito_llena_la_silueta(browser, base_url, tmp_path):
    ctx, pg, errores = abrir_vacio(browser, base_url)
    subir(pg, sticker(tmp_path / "sticker.png"))
    assert pg.evaluate(W + ".forma") == "contorno"
    ir(pg, 2)
    for modo, campo, valor in (("texto", "inp-texto", "hola"), ("instagram", "inp-instagram", "hola.mundo")):
        n = pg.evaluate(W + ".builds")
        pg.locator(T % ("dorso-" + modo)).click()
        pg.locator(T % campo).fill(valor)
        pg.wait_for_timeout(700)
        pg.wait_for_function(W + ".builtRev === " + W + ".rev && !" + W + ".busy && " + W + ".builds > %d" % n)
        gen = pg.evaluate("({ plano: " + W + ".dorsoGen.plano, esquina: Array.from(" + W + ".dorsoGen.data.data.slice(0, 3)) })")
        assert gen["plano"], gen                                     # del tamaño de la pieza, sin disco
        s = pg.evaluate(W + ".summary")
        assert s["valid"] and s["dos"] and not s["warnings"], s
        r = pg.evaluate(TINTA_AL_BORDE)
        # el texto está, y lejos del borde: nada del color del texto se pega al contorno (antes, el aro del
        # disco asomaba por los costados de la pieza)
        assert r["celdas"] > 50 and r["fondo"] > r["celdas"], (modo, r)
        assert r["minimo"] >= 1.2, (modo, r)
        revisar_mallas(pg.evaluate(MALLAS))
    # en Circular vuelve el disco con su aro
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "forma-circulo").click()
    pg.wait_for_function(W + ".builtRev === " + W + ".rev && !" + W + ".busy && " + W + ".builds > %d" % n)
    assert not pg.evaluate(W + ".dorsoGen.plano")
    assert pg.evaluate(W + ".summary.valid")
    assert not errores, errores
    ctx.close()
