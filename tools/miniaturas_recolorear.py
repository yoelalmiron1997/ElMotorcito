# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Pasa el verde lima de la marca vieja al azul de El Motorcito en las miniaturas de las
herramientas (web/assets/herramientas/miniaturas/*.webp), sin tocar los productos.

    python tools/miniaturas_recolorear.py            # reescribe las 20 miniaturas y la huella
    python tools/miniaturas_recolorear.py --lamina DIR   # ademas, antes.png y despues.png con las 10 tarjetas
    python tools/miniaturas_recolorear.py --originales DIR   # originales ya sacados de git (sin git en la PC)

  * parte SIEMPRE de los originales en git (commit BASE de tools/marca/miniaturas.json), nunca
    del archivo que hay en disco: se puede repetir sin acumular recolores;
  * recolorea solo dentro de las regiones del JSON (cartel, esquina y, en macetas, el icono de
    capas), con coordenadas sobre 1200x675 (las _600 usan la mitad);
  * guarda en el JSON la huella de cada original (media de cada celda de una grilla de 16x9, solo con los pixeles a mas de 8 px de las regiones, sobre el original recomprimido sin recolorear) que
    usa tests/motor/test_miniaturas.py para comprobar que fuera de las regiones no cambio nada.

Usa Pillow y numpy (requirements-dev.txt). No corre en el CI: se corre a mano si cambia una foto
o una region, y se commitean las miniaturas y el JSON."""
import argparse
import io
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON = os.path.join(RAIZ, "tools", "marca", "miniaturas.json")
CARPETA = "web/assets/herramientas/miniaturas"
ANCHO, ALTO = 1200, 675
CALIDAD = 90

LIMA = np.array([197.0, 240.0, 91.0])   # #C5F05B, el verde de la marca vieja
AZUL_CARTEL = np.array([0.0, 168.0, 255.0])   # #00A8FF
AZUL_ESQUINA = np.array([0.0, 149.0, 246.0])  # #0095F6
LUZ_CARTEL = 212.0
LUZ_ESQUINA = 170.0


def ss(a, b, v):
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cargar():
    with open(JSON, encoding="utf-8") as f:
        return json.load(f)


def original(base, nombre, carpeta=None):
    """Bytes del original en git (o de una carpeta con los originales ya sacados de git con
    "git show BASE:ruta"): nunca de una imagen ya recoloreada."""
    if carpeta:
        with open(os.path.join(carpeta, nombre + ".webp"), "rb") as f:
            return f.read()
    ruta = "%s/%s.webp" % (CARPETA, nombre)
    return subprocess.run(["git", "show", "%s:%s" % (base, ruta)], cwd=RAIZ, check=True,
                          capture_output=True).stdout


def decodificar(datos):
    return np.asarray(Image.open(io.BytesIO(datos)).convert("RGB"), dtype=np.float64)


def _coords(w, h):
    """Coordenadas de cada pixel sobre el lienzo de 1200x675."""
    s = ANCHO / w
    xs = (np.arange(w) + 0.5) * s - 0.5
    ys = (np.arange(h) + 0.5) * s - 0.5
    return np.meshgrid(xs, ys)


def _curva(X, Y, esq):
    """(dist, t): distancia con signo a la curva de la esquina (positiva del lado de la esquina)
    y posicion a lo largo de ella (0 en el borde de abajo, 1 en el borde derecho), en px/largo."""
    x0, y0, flecha = esq["x"], esq["y"], esq["flecha"]
    ux, uy = ANCHO - x0, y0 - ALTO
    largo = np.hypot(ux, uy)
    t = ((X - x0) * ux + (Y - ALTO) * uy) / (largo * largo)
    perp = (-(X - x0) * uy + (Y - ALTO) * ux) / largo
    return perp - flecha * 4 * t * (1 - t), t, largo


def _pildora(X, Y, caja, margen=0.0):
    x0, y0, x1, y1 = caja
    r = (y1 - y0) / 2
    cy = (y0 + y1) / 2
    cx = np.clip(X, x0 + r, x1 - r)
    return np.clip(r + 2.5 + margen - np.hypot(X - cx, Y - cy), 0, 1)


def zonas(reg, w, h, margen=0.0):
    """(cartel, esquina, cajas): tres mascaras booleanas de donde se puede tocar el pixel.
    margen agranda las zonas (en px sobre 1200) para dejar de lado el borde en las pruebas."""
    X, Y = _coords(w, h)
    cartel = _pildora(X, Y, reg["cartel"], margen) > 0
    esquina = np.zeros((h, w), bool)
    esq = reg.get("esquina")
    if esq:
        halo = esq.get("halo", 0)
        d, t, largo = _curva(X, Y, esq)
        pasa = (halo + 20 + margen) / largo
        esquina = (d > -16 - halo - margen) & (t > -pasa) & (t < 1 + pasa)
    cajas = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in reg.get("cajas", []):
        cajas |= (X >= x0 - margen) & (X <= x1 + margen) & (Y >= y0 - margen) & (Y <= y1 + margen)
    return cartel, esquina, cajas


def recolorear(rgb, reg):
    """rgb: matriz HxWx3 (float, 0-255) del original. Devuelve (matriz recoloreada, peso)."""
    h, w, _ = rgb.shape
    X, Y = _coords(w, h)
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    M = rgb.max(axis=2)
    N = rgb.min(axis=2)
    dd = M - N
    gris = dd < 6
    y = 0.299 * R + 0.587 * G + 0.114 * B
    out = rgb.copy()
    peso = np.zeros((h, w))

    en_cartel, en_esq, en_caja = zonas(reg, w, h)
    pild = _pildora(X, Y, reg["cartel"])

    # Cartel: tono 38-115 grados con saturacion, a #00A8FF conservando la luz.
    with np.errstate(divide="ignore", invalid="ignore"):
        ddn = np.where(dd == 0, 1, dd)
        h6 = np.where(M == R, ((G - B) / ddn) % 6, np.where(M == G, (B - R) / ddn + 2, (R - G) / ddn + 4))
        sat = dd / np.where(M == 0, 1, M)
    tono = h6 * 60
    wc = ss(38, 58, tono) * (1 - ss(95, 115, tono)) * ss(0.08, 0.45, sat) * pild
    wc = np.where(gris | en_esq | en_caja, 0, wc)
    t = y / LUZ_CARTEL
    claro_c = np.where(t[..., None] <= 1, AZUL_CARTEL * t[..., None],
                       AZUL_CARTEL + (255 - AZUL_CARTEL) * np.minimum(1, (t[..., None] - 1) / 0.2))
    out = out * (1 - wc[..., None]) + claro_c * wc[..., None]
    peso = np.maximum(peso, wc)

    # Icono de capas (macetas): se suma a x (azul - lima) donde hay verde/amarillo saturado.
    if en_caja.any():
        a = np.clip((np.minimum(R, G) - B - 14) / 92, 0, 1)
        a = np.where(en_caja & ~gris & ~en_esq, a, 0)
        out = out + a[..., None] * (AZUL_CARTEL - LIMA)
        peso = np.maximum(peso, a)

    # Esquina: lo que queda bajo la curva, a #0095F6 conservando la luz. En el borde y en el halo
    # (la luz lima que tiñe la madera) se le resta lima y se le suma azul en proporcion a cuanto
    # lima hay, que es lo que hay de mezcla: no se pinta, se desmezcla.
    esq = reg.get("esquina")
    if esq:
        halo = esq.get("halo", 0)
        dist, t, largo = _curva(X, Y, esq)
        fin = ss(1.0, 1.03, t)                      # la punta de la curva termina en el borde derecho
        dentro = ss(-5, -1, dist) * (1 - fin) * ss(-0.03, 0.0, t)
        verde = (G - np.maximum(B, 0.8 * R)) / np.maximum(G, 1)
        qi = np.where(en_esq & ~gris, dentro * ss(0.26, 0.33, verde), 0)
        tt = y / LUZ_ESQUINA
        col = np.where(tt[..., None] <= 1, AZUL_ESQUINA * tt[..., None],
                       AZUL_ESQUINA + (255 - AZUL_ESQUINA) * np.minimum(1, (tt[..., None] - 1) * 0.8))
        # Los numeros de abajo (0,55, 32/40, 0,3/0,5, el radio 3) se ajustaron a ojo, mirando las 20.
        # cuanto lima hay: por el exceso de verde sobre el rojo y, en la madera, por el tono amarillado
        lima = np.maximum(np.clip((G - 0.80 * R) / (240 - 0.80 * 197), 0, 1),
                          0.55 * np.clip((tono - 32) / 40, 0, 1) * ss(0.3, 0.5, sat))
        borde = ss(-14, -8, dist) * ss(100, 140, y) * (1 - fin)
        a = lima * borde
        if halo:
            sale = (1 - ss(1.0, 1.0 + (halo + 20) / largo, t)) * ss(-(halo + 20) / largo, 0.0, t)
            a = np.maximum(a, lima * ss(-halo - 30, -halo * 0.4, dist) * sale)
        a = np.where(en_esq & ~gris, a, 0)
        a = suavizar(a, 3.0 * w / ANCHO) * en_esq   # sin grano, y sin salirse de la zona
        out = out + a[..., None] * (AZUL_ESQUINA - LIMA)
        out = np.where((qi > 0)[..., None], out * (1 - qi[..., None]) + col * qi[..., None], out)
        peso = np.maximum(peso, np.maximum(a, qi))
    return out, peso


def suavizar(m, radio):
    """Desenfoque gaussiano de una matriz 2D de 0 a 1."""
    im = Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radio))
    return np.asarray(im, dtype=np.float64) / 255


def a_imagen(m):
    return Image.fromarray(np.clip(np.rint(m), 0, 255).astype(np.uint8), "RGB")


MARGEN_HUELLA = 8       # px (sobre 1200) que se dejan de lado alrededor de las regiones
MINIMO_FUERA = 0.15     # una celda con menos de esta fraccion de pixeles afuera no se compara


def fuera_de_regiones(reg, w, h):
    """Pixeles a mas de MARGEN_HUELLA de cualquier region."""
    return ~np.logical_or.reduce(zonas(reg, w, h, MARGEN_HUELLA))


def huella(rgb, celdas, fuera):
    """Media de cada celda de una grilla (columnas, filas), canal por canal, a 0,1, solo con los
    pixeles de fuera. Una celda con menos de MINIMO_FUERA afuera da None: no se compara."""
    cols, filas = celdas
    h, w, _ = rgb.shape
    out = []
    for j in range(filas):
        for i in range(cols):
            sl = (slice(j * h // filas, (j + 1) * h // filas), slice(i * w // cols, (i + 1) * w // cols))
            m = fuera[sl]
            if m.mean() < MINIMO_FUERA:
                out.append(None)
            else:
                out.append([round(float(v), 1) for v in rgb[sl][m].mean(axis=0)])
    return out


def cerca_de_lima(rgb, cerca=22):
    """Pixeles a menos de `cerca` niveles de #C5F05B en los tres canales."""
    return np.all(np.abs(rgb - LIMA) < cerca, axis=2)


def codificar(img):
    b = io.BytesIO()
    img.save(b, "WEBP", quality=CALIDAD)
    return b.getvalue()


def procesar(cfg, nombre, reg, carpeta=None, escribir=True):
    datos = original(cfg["base"], nombre, carpeta)
    rgb = decodificar(datos)
    out, _ = recolorear(rgb, reg)
    nuevo = codificar(a_imagen(out))
    # La huella sale del original recomprimido con los mismos ajustes, sin recolorear: asi el ruido
    # propio de WebP (el paso RGB-YUV) no cuenta como cambio.
    recomprimido = decodificar(codificar(a_imagen(rgb)))
    info = {"bytes": len(datos), "tam": [rgb.shape[1], rgb.shape[0]],
            "huella": huella(recomprimido, cfg["grilla"], fuera_de_regiones(reg, rgb.shape[1], rgb.shape[0])),
            "lima": int((cerca_de_lima(rgb) & np.logical_or.reduce(zonas(reg, rgb.shape[1], rgb.shape[0]))).sum())}
    if escribir:
        with open(os.path.join(RAIZ, CARPETA, nombre + ".webp"), "wb") as f:
            f.write(nuevo)
    return datos, nuevo, info


def guardar(cfg):
    """Escribe el JSON legible: una linea por miniatura y, en las huellas, una por imagen."""
    j = lambda v: json.dumps(v, ensure_ascii=False)
    lineas = ["{", " \"base\": %s," % j(cfg["base"]), " \"grilla\": %s," % j(cfg["grilla"]), " \"miniaturas\": {"]
    items = list(cfg["miniaturas"].items())
    for i, (n, r) in enumerate(items):
        lineas.append("  %s: %s%s" % (j(n), j(r), "," if i < len(items) - 1 else ""))
    lineas += [" },", " \"huellas\": {"]
    items = list(cfg["huellas"].items())
    for i, (n, r) in enumerate(items):
        lineas.append("  %s: %s%s" % (j(n), j(r), "," if i < len(items) - 1 else ""))
    lineas += [" }", "}"]
    with open(JSON, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lamina", metavar="DIR", help="deja antes.png y despues.png en DIR")
    ap.add_argument("--originales", metavar="DIR", help="leer los originales de DIR en vez de git (sin git en la PC)")
    args = ap.parse_args()
    cfg = cargar()
    antes, despues, total = {}, {}, [0, 0]
    for base, reg in cfg["miniaturas"].items():
        for suf in ("", "_600"):
            nombre = base + suf
            datos, nuevo, info = procesar(cfg, nombre, reg, args.originales)
            cfg["huellas"][nombre] = info
            antes[nombre], despues[nombre] = datos, nuevo
            total[0] += len(datos)
            total[1] += len(nuevo)
            print("%-14s %7d -> %7d bytes" % (nombre, len(datos), len(nuevo)))
    print("total %d -> %d bytes (%+.1f %%)" % (total[0], total[1], 100.0 * (total[1] - total[0]) / total[0]))
    guardar(cfg)
    if args.lamina:
        os.makedirs(args.lamina, exist_ok=True)
        for nombre_png, fuente in (("antes.png", antes), ("despues.png", despues)):
            lamina(fuente, cfg["miniaturas"]).save(os.path.join(args.lamina, nombre_png))


def lamina(webps, regs):
    """Hoja de 2 columnas x 5 filas con las 10 tarjetas (las _600), con su nombre."""
    from PIL import ImageDraw
    nombres = list(regs)
    w, h, pad = 600, 338, 12
    hoja = Image.new("RGB", (2 * w + 3 * pad, 5 * (h + 22) + pad), (30, 30, 30))
    d = ImageDraw.Draw(hoja)
    for i, n in enumerate(nombres):
        x = pad + (i % 2) * (w + pad)
        y = pad + (i // 2) * (h + 22)
        d.text((x, y), n, fill=(230, 230, 230))
        hoja.paste(Image.open(io.BytesIO(webps[n + "_600"])).convert("RGB"), (x, y + 14))
    return hoja


if __name__ == "__main__":
    main()
