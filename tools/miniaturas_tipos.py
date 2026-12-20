# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Miniaturas de los "tipos" de cada generador (web/assets/tipos/<herramienta>/<id>.webp),
hechas con el mismo generador: se abre la página armada (_site), se elige cada tipo, y se
dibuja sólo la pieza (sin mesa, escenario ni sombra) sobre fondo transparente.

    python tools/build_site.py --out _site
    python tools/miniaturas_tipos.py --site _site [--solo macetas,mate]

Usa Playwright (Chromium) y Pillow, que ya están en requirements-dev.txt."""
import argparse
import base64
import functools
import http.server
import io
import json
import os
import threading

from PIL import Image
from playwright.sync_api import sync_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LADO = 240
READY_MS = 180000

# herramienta: página, estado global, cómo se elige cada tipo, dirección de la cámara
GENERADORES = {
    "macetas": {"pagina": "macetas.html", "estado": "__eden", "visor": "__edenViewer",
                "select": "#design", "dir": [-0.45, 0.42, 1]},
    "mate": {"pagina": "mate.html", "estado": "__mate", "visor": "__mateViewer",
             "select": "#tipo", "dir": [-0.45, 0.35, 1]},
    "medallas": {"pagina": "medallas.html", "estado": "__medallas", "visor": "__medallasViewer",
                 "select": "#modelo", "dir": [-0.15, 1.3, 0.85]},
    "chapita": {"pagina": "chapita.html", "estado": "__chapita", "visor": "__chapitaViewer",
                "botones": "[data-forma]", "atributo": "data-forma", "dir": [-0.2, 0.9, 1]},
    "trofeo": {"pagina": "trofeo.html", "estado": "__trofeo", "visor": "__trofeoViewer",
               "botones": "[data-figura]", "atributo": "data-figura", "dir": [-0.35, 0.3, 1]},
}

FOTO = r"""
([visor, dir, lado]) => {
  const v = window[visor];
  const THREE = v.THREE || window.THREE;
  const r = v.renderer, sc = v.scene;
  // sólo la pieza: se esconde todo lo que no es el modelo ni una luz
  const tieneLuz = (o) => { let s = false; o.traverse((x) => { if (x.isLight) s = true; }); return s; };
  const escondidos = [];
  for (const o of sc.children) {
    if (o === v.model || o.isLight || o.isCamera || !o.visible || tieneLuz(o)) continue;
    o.visible = false; escondidos.push(o);
  }
  const bg = sc.background; sc.background = null;
  const prevSize = r.getSize(new v.camera.position.constructor());
  const prevPR = r.getPixelRatio(), prevAspect = v.camera.aspect;
  const prevPos = v.camera.position.clone(), prevTarget = v.controls.target.clone();
  const L = lado * 3;
  r.setPixelRatio(1); r.setSize(L, L, false);
  v.camera.aspect = 1; v.camera.updateProjectionMatrix();
  const d = v.camera.position.clone().set(dir[0], dir[1], dir[2]);
  v.fit(null, d);
  const prevClear = r.getClearAlpha(); r.setClearAlpha(0);
  // si el visor pasó a "bajos recursos" (sin reflejos), para la foto se vuelven a encender
  const prevEnv = sc.environment;
  const mats = () => sc.traverse((o) => { if (o.material) for (const m of [].concat(o.material)) m.needsUpdate = true; });
  if (!sc.environment && v.envTex) { sc.environment = v.envTex; mats(); }
  r.render(sc, v.camera);
  if (sc.environment !== prevEnv) { sc.environment = prevEnv; mats(); }
  const url = r.domElement.toDataURL("image/png");
  r.setClearAlpha(prevClear);
  for (const o of escondidos) o.visible = true;
  sc.background = bg;
  r.setPixelRatio(prevPR); r.setSize(prevSize.x, prevSize.y, false);
  v.camera.aspect = prevAspect; v.camera.updateProjectionMatrix();
  v.camera.position.copy(prevPos); v.controls.target.copy(prevTarget); v.controls.update();
  return url;
}"""


def recortar(png):
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    caja = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if caja:
        im = im.crop(caja)
    k = (LADO * 0.92) / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    out.alpha_composite(im, ((LADO - im.width) // 2, (LADO - im.height) // 2))
    return out


def servir(site):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=site)
    h.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, "http://127.0.0.1:%d/" % s.server_address[1]


def esperar(pg, estado, n):
    pg.wait_for_function("([e, n]) => window[e] && window[e].builds > n && !window[e].busy",
                         arg=[estado, n], timeout=READY_MS)
    pg.wait_for_timeout(250)


def hacer(pg, base, nombre, G):
    pg.goto(base + G["pagina"])
    esperar(pg, G["estado"], 0)
    if "select" in G:
        ids = pg.eval_on_selector(G["select"], "s => [...s.options].map(o => o.value)")
    else:
        ids = pg.eval_on_selector_all(G["botones"], "(bs, a) => bs.map(b => b.getAttribute(a))", G["atributo"])
    carpeta = os.path.join(RAIZ, "web", "assets", "tipos", nombre)
    os.makedirs(carpeta, exist_ok=True)
    for i in ids:
        n = pg.evaluate("(e) => window[e].builds", G["estado"])
        if "select" in G:
            actual = pg.eval_on_selector(G["select"], "s => s.value")
            if actual != i:
                pg.eval_on_selector(G["select"], "(s, v) => { s.value = v; s.dispatchEvent(new Event('change', { bubbles: true })); }", i)
                esperar(pg, G["estado"], n)
        else:
            b = pg.locator('button[%s="%s"]' % (G["atributo"], i))
            if b.get_attribute("aria-pressed") != "true":
                b.click()
                esperar(pg, G["estado"], n)
        url = pg.evaluate(FOTO, [G["visor"], G["dir"], LADO])
        img = recortar(base64.b64decode(url.split(",", 1)[1]))
        img.save(os.path.join(carpeta, "%s.webp" % i), "WEBP", quality=88, method=6)
        print(nombre, i, flush=True)
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=os.path.join(RAIZ, "_site"))
    ap.add_argument("--solo", default="")
    a = ap.parse_args()
    solo = [s for s in a.solo.split(",") if s]
    srv, base = servir(a.site)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
        pg = ctx.new_page()
        for nombre, G in GENERADORES.items():
            if solo and nombre not in solo:
                continue
            hacer(pg, base, nombre, G)
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
