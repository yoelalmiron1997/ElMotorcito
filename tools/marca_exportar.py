# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Exporta el logo de El Motorcito a web/assets/marca/ desde los SVG originales del dueño.

    python tools/marca_exportar.py

  * lee tools/marca/originales/{isotipo,logotipo}-elmotorcito.svg y la tabla de la sección
    "Logo" de DESIGN.md (un color por pieza, sobre fondo claro y sobre fondo oscuro). Los originales
    tienen el mismo dibujo que mandó el dueño, sin los metadatos de Adobe: el repo es público;
  * escribe los SVG: solo cambia los rellenos y, para componer, mueve y escala el isotipo o el
    nombre enteros. Nunca toca los trazos;
  * rasteriza los PNG y los cuadros de favicon.ico con Chromium (Playwright) y Pillow, que ya
    están en requirements-dev.txt.

No corre en el CI: se corre a mano si cambian los originales o la tabla, y se commitean las
salidas. Los tests de IDV-005 comprueban el resultado.
"""
import base64
import io
import os
import re
import xml.etree.ElementTree as ET

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGINALES = os.path.join(ROOT, "tools", "marca", "originales")
DESTINO = os.path.join(ROOT, "web", "assets", "marca")
DESIGN = os.path.join(ROOT, "DESIGN.md")
SVG = "{http://www.w3.org/2000/svg}"
FORMAS = {"path": ("d",), "polygon": ("points",), "circle": ("cx", "cy", "r")}

# Relleno original -> pieza, por archivo. Un relleno que no esté acá corta la exportación: en el
# nombre hay cuatro azules casi iguales y ninguno puede quedar sin recolorear.
PIEZAS = {
    "isotipo": {"#00b8fe": "m-tapa", "#0d2645": "m-pared", "#e5e5e7": "cubo-tapa",
                "#01b9fe": "cubo-izq", "#015cbc": "cubo-der"},
    "logotipo": {"#0d2645": "nombre-el", "#02b9fe": "nombre-barra", "#0155b3": "nombre-motorcito",
                 "#0155b4": "nombre-motorcito", "#0155b5": "nombre-motorcito",
                 "#0154b3": "nombre-motorcito"},
}
# Un solo color: las caras se separan con fill-opacity para que el cubo no quede como un hexágono liso.
UN_COLOR = {"tinta": "#082A4D", "blanco": "#FFFFFF"}
OPACIDAD = {"m-tapa": "0.65", "m-pared": "1", "cubo-tapa": "0.3", "cubo-izq": "0.65", "cubo-der": "1"}

PNG = (512, 192, 32)
ICO = (16, 32, 48)


def leer_original(nombre):
    """(ancho, alto, formas) del SVG del dueño; cada forma es (pieza, etiqueta, geometría)."""
    raiz = ET.parse(os.path.join(ORIGINALES, nombre + "-elmotorcito.svg")).getroot()
    x, y, ancho, alto = (float(v) for v in raiz.get("viewBox").split())
    assert (x, y) == (0, 0), nombre + ": el viewBox no arranca en 0 0"
    formas = []
    for e in raiz.iter():
        etiqueta = e.tag.replace(SVG, "")
        if etiqueta in FORMAS:
            pieza = PIEZAS[nombre][e.get("fill").lower()]
            formas.append((pieza, etiqueta, [(a, e.get(a)) for a in FORMAS[etiqueta]]))
    return ancho, alto, formas


def leer_colores():
    """{"claro": {pieza: HEX}, "oscuro": {...}} de la tabla de la sección "Logo" de DESIGN.md."""
    with open(DESIGN, encoding="utf-8") as f:
        texto = f.read().replace("\r\n", "\n")
    seccion = re.search(r"^## Logo\n(.*?)(?=^## )", texto, re.S | re.M).group(1)
    filas = re.findall(r"^\| `([\w-]+)`[^|]*\| `(#[0-9A-F]{6})` \| `(#[0-9A-F]{6})` \|$", seccion, re.M)
    colores = {"claro": {p: c for p, c, _ in filas}, "oscuro": {p: o for p, _, o in filas}}
    piezas = {p for mapa in PIEZAS.values() for p in mapa.values()}
    assert set(colores["claro"]) == piezas and len(filas) == len(piezas), "la tabla Logo no tiene las piezas justas"
    return colores


def num(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def grupo(formas, colores, transform="", opacidad=None):
    """Un <g> con las formas pintadas según su pieza; el transform va en el grupo entero."""
    lineas = ["  <g%s>" % (' transform="%s"' % transform if transform else "")]
    for pieza, etiqueta, geometria in formas:
        atributos = "".join(' %s="%s"' % g for g in geometria)
        extra = ' fill-opacity="%s"' % opacidad[pieza] if opacidad else ""
        lineas.append('    <%s data-pieza="%s"%s fill="%s"%s/>' % (etiqueta, pieza, atributos, colores[pieza], extra))
    return "\n".join(lineas + ["  </g>"])


def svg(ancho, alto, *grupos, y=0.0, estilo=""):
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %s %s %s" role="img" aria-label="El Motorcito">'
        % (num(y), num(ancho), num(alto)),
        "  <!-- Generado por tools/marca_exportar.py: no editar a mano. -->",
        *([estilo] if estilo else []), *grupos, "</svg>", ""])


def armar_svgs():
    """{nombre de archivo: SVG} con todas las variantes."""
    colores = leer_colores()
    iso_an, iso_al, iso = leer_original("isotipo")
    nom_an, nom_al, nom = leer_original("logotipo")
    salidas = {}
    for fondo, pal in colores.items():
        salidas["isotipo-" + fondo] = svg(iso_an, iso_al, grupo(iso, pal))
        salidas["logotipo-" + fondo] = svg(nom_an, nom_al, grupo(nom, pal))
        # Principal: isotipo arriba, centrado, a 1,4 veces su tamaño.
        esc, aire = 1.4, 80
        y_nombre = iso_al * esc + aire
        salidas["principal-" + fondo] = svg(
            nom_an, y_nombre + nom_al,
            grupo(iso, pal, "translate(%s 0) scale(%s)" % (num((nom_an - iso_an * esc) / 2), num(esc))),
            grupo(nom, pal, "translate(0 %s)" % num(y_nombre)))
        # Horizontal: isotipo a la izquierda y el nombre centrado en alto.
        aire = 90
        salidas["horizontal-" + fondo] = svg(
            iso_an + aire + nom_an, iso_al, grupo(iso, pal),
            grupo(nom, pal, "translate(%s %s)" % (num(iso_an + aire), num((iso_al - nom_al) / 2))))
    for nombre, color in UN_COLOR.items():
        salidas["isotipo-" + nombre] = svg(iso_an, iso_al, grupo(iso, dict.fromkeys(OPACIDAD, color), opacidad=OPACIDAD))
    # Ícono de pestaña: cuadrado, con los colores de fondo oscuro si el navegador está en oscuro.
    reglas = "".join(' [data-pieza="%s"] { fill: %s }' % (p, colores["oscuro"][p]) for p in OPACIDAD)
    salidas["favicon"] = svg(iso_an, iso_an, grupo(iso, colores["claro"]), y=(iso_al - iso_an) / 2,
                             estilo="  <style>@media (prefers-color-scheme: dark) {%s }</style>" % reglas)
    return {"elmotorcito-%s.svg" % n: s for n, s in salidas.items()}


def rasterizar(navegador, texto, lado):
    """El SVG centrado en un lienzo cuadrado transparente de lado x lado."""
    page = navegador.new_page(viewport={"width": lado, "height": lado})
    page.set_content(
        '<body style="margin:0"><img style="display:block;width:%dpx;height:%dpx;object-fit:contain" '
        'src="data:image/svg+xml;base64,%s">' % (lado, lado, base64.b64encode(texto.encode("utf-8")).decode("ascii")))
    png = page.screenshot(omit_background=True)
    page.close()
    return Image.open(io.BytesIO(png)).convert("RGBA")


def main():
    svgs = armar_svgs()
    for nombre, texto in svgs.items():
        with open(os.path.join(DESTINO, nombre), "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        for fondo in ("claro", "oscuro"):
            for lado in PNG:
                imagen = rasterizar(navegador, svgs["elmotorcito-isotipo-%s.svg" % fondo], lado)
                imagen.save(os.path.join(DESTINO, "elmotorcito-isotipo-%s-%d.png" % (fondo, lado)), optimize=True)
        cuadros = [rasterizar(navegador, svgs["elmotorcito-isotipo-claro.svg"], lado) for lado in ICO]
        navegador.close()
    cuadros[-1].save(os.path.join(DESTINO, "favicon.ico"), sizes=[(n, n) for n in ICO], append_images=cuadros[:-1])
    print("OK: %d SVG, %d PNG y favicon.ico en %s" % (len(svgs), 2 * len(PNG), os.path.relpath(DESTINO, ROOT)))


if __name__ == "__main__":
    main()
