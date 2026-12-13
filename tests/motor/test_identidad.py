# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Identidad visual El Motorcito: la tabla de contraste de DESIGN.md cumple WCAG AA y está
al día con los colores del frontmatter (IDV-002), y las tipografías de marca están en el repo,
con licencia y dentro del presupuesto (IDV-003). El logo está en todas sus variantes, con los colores
de la tabla Logo y sin redibujar (IDV-005)."""
import os
import re
import xml.etree.ElementTree as ET

import pytest
import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DESIGN = os.path.join(ROOT, "DESIGN.md")
WEB = os.path.join(ROOT, "web")

FUENTES = {
    "plus-jakarta-sans-latin-wght-normal.woff2": "LICENSE-PlusJakartaSans.txt",
    "jetbrains-mono-latin-wght-normal.woff2": "LICENSE-JetBrainsMono.txt",
}
TOPE_ARCHIVO = 80 * 1024
TOPE_TOTAL = 150 * 1024

TEMAS = ("claro", "oscuro")
MINIMO = {"texto": 4.5, "no-texto": 3.0}
SUPERFICIES = ("canvas", "panel", "input", "hover")
TEXTOS = ("text", "text-muted", "primary-text", "success-text", "warning-text", "error-text", "info-text")
# (primer plano, fondo, tipo): los 39 pares obligatorios de cada tema (diseño 043, parte 2).
OBLIGATORIOS = (
    [(fg, bg, "texto") for fg in TEXTOS for bg in SUPERFICIES]
    + [("on-primary", bg, "texto") for bg in ("primary", "primary-hover", "primary-pressed")]
    + [("on-status", bg, "texto") for bg in ("success", "warning", "error", "info")]
    + [("focus", bg, "no-texto") for bg in SUPERFICIES]
)


def _luminancia(hexa):
    c = [int(hexa.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contraste(a, b):
    """Relación de contraste WCAG 2.x entre dos colores #RRGGBB."""
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _design():
    return open(DESIGN, encoding="utf-8").read().replace("\r\n", "\n")


def colores():
    """Colores del frontmatter de DESIGN.md por tema: la clave <k>-dark es el valor de <k> en
    oscuro; una clave sin pareja -dark vale lo mismo en los dos temas."""
    texto = _design()
    assert texto.startswith("---\n"), "DESIGN.md sin frontmatter"
    colors = yaml.safe_load(texto.split("---\n", 2)[1])["colors"]
    claro = {k: v for k, v in colors.items() if not k.endswith("-dark")}
    oscuro = dict(claro, **{k[:-len("-dark")]: v for k, v in colors.items() if k.endswith("-dark")})
    return {"claro": claro, "oscuro": oscuro}


def tabla():
    """Filas (tema, primer plano, fondo, tipo, relación) de la sección "## Contraste"."""
    texto = _design()
    m = re.search(r"^## Contraste\n(.*?)(?=^## )", texto, re.S | re.M)
    assert m, 'DESIGN.md no tiene la sección "## Contraste"'
    filas = []
    for linea in m.group(1).splitlines():
        celdas = [c.strip().strip("`") for c in linea.strip().strip("|").split("|")]
        if len(celdas) == 5 and celdas[0] in TEMAS:
            tema, fg, bg, tipo, rel = celdas
            filas.append((tema, fg, bg, tipo, float(rel.replace(",", "."))))
    return filas


@pytest.mark.spec("IDV-002")
def test_formula_wcag():
    assert contraste("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert round(contraste("#0095F6", "#FFFFFF"), 2) == 3.17
    assert contraste("#FFFFFF", "#0095F6") == contraste("#0095F6", "#FFFFFF")


@pytest.mark.spec("IDV-002")
def test_contraste_de_la_tabla():
    """Cada fila de la tabla de Contraste cumple el mínimo, coincide con el cálculo y están todos los pares."""
    pal = colores()
    filas = tabla()
    vistos = set()
    errores = []
    for tema, fg, bg, tipo, anotada in filas:
        clave = (tema, fg, bg)
        if clave in vistos:
            errores.append("fila repetida: %s %s sobre %s" % clave)
        vistos.add(clave)
        if tipo not in MINIMO:
            errores.append("%s %s sobre %s: tipo desconocido %r" % (tema, fg, bg, tipo))
            continue
        if fg not in pal[tema] or bg not in pal[tema]:
            errores.append("%s %s sobre %s: color que no está en el frontmatter" % clave)
            continue
        calc = contraste(pal[tema][fg], pal[tema][bg])
        if calc < MINIMO[tipo]:
            errores.append("%s %s sobre %s: %.2f no llega a %s (%s)" % (tema, fg, bg, calc, MINIMO[tipo], tipo))
        if abs(anotada - calc) >= 0.01:
            errores.append("%s %s sobre %s: anotada %.2f, calculada %.2f" % (tema, fg, bg, anotada, calc))
    tipos = {(t, fg, bg): tipo for t, fg, bg, tipo, _ in filas}
    for tema in TEMAS:
        for fg, bg, tipo in OBLIGATORIOS:
            if (tema, fg, bg) not in tipos:
                errores.append("falta el par obligatorio %s %s sobre %s" % (tema, fg, bg))
            elif tipos[(tema, fg, bg)] != tipo:
                errores.append("%s %s sobre %s debe ser %s" % (tema, fg, bg, tipo))
    assert not errores, "\n".join(errores)
    assert len(OBLIGATORIOS) == 39


@pytest.mark.spec("IDV-003")
def test_fuentes_de_marca():
    total = 0
    for woff2, licencia in FUENTES.items():
        ruta = os.path.join(WEB, "fonts", woff2)
        assert os.path.isfile(ruta), woff2
        with open(ruta, "rb") as f:
            datos = f.read()
        assert datos[:4] == b"wOF2", woff2 + ": no es un woff2"
        assert len(datos) <= TOPE_ARCHIVO, "%s pesa %d bytes (tope %d)" % (woff2, len(datos), TOPE_ARCHIVO)
        total += len(datos)
        ruta_lic = os.path.join(WEB, "fonts", licencia)
        assert os.path.isfile(ruta_lic), "falta " + licencia
        with open(ruta_lic, encoding="utf-8") as f:
            assert "SIL OPEN FONT LICENSE" in f.read().upper(), licencia
    assert total <= TOPE_TOTAL, "las dos fuentes suman %d bytes (tope %d)" % (total, TOPE_TOTAL)

    with open(os.path.join(WEB, "tokens.css"), encoding="utf-8") as f:
        css = f.read()
    css_sin_comentarios = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    bloques = re.findall(r"@font-face\s*\{(.*?)\}", css_sin_comentarios, flags=re.S)
    assert len(bloques) == len(FUENTES), "se esperan %d @font-face" % len(FUENTES)
    usados = set()
    for bloque in bloques:
        assert re.search(r"font-display\s*:\s*swap\s*;", bloque), "@font-face sin font-display: swap"
        urls = re.findall(r"url\(\s*['\"]?([^'\")]+?)['\"]?\s*\)", bloque)
        assert urls, "@font-face sin url()"
        for u in urls:
            assert not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|/)", u, flags=re.I), "url absoluta: " + u
            assert os.path.isfile(os.path.join(WEB, u)), "no existe " + u
            usados.add(os.path.basename(u))
    assert usados == set(FUENTES), usados
    # Sin @import ni direcciones absolutas de ningún tipo (un @import "https://..." no usa url()).
    assert "@import" not in css_sin_comentarios, "tokens.css no debe usar @import"
    assert not re.search(r"(?:https?:)?//", css_sin_comentarios), "tokens.css tiene una dirección absoluta"
    # Ninguna url() de todo el archivo es absoluta (sin CDN).
    for u in re.findall(r"url\(\s*['\"]?([^'\")]+?)['\"]?\s*\)", css_sin_comentarios):
        assert not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|/)", u, flags=re.I), "url absoluta: " + u


def _tokens():
    """Declaraciones --color-*/--font-* de web/tokens.css por tema: {"claro": {...}, "oscuro": {...}}."""
    with open(os.path.join(WEB, "tokens.css"), encoding="utf-8") as f:
        css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
    css = re.sub(r"@font-face\s*\{.*?\}", "", css, flags=re.S)
    # Los dos bloques de tema van sueltos: sin @media ni otra regla que los envuelva (el tema lo
    # decide el atributo data-theme, no el sistema).
    assert "@" not in css, "tokens.css tiene una regla @ (por ejemplo @media) fuera de @font-face"
    temas = {}
    for selector, cuerpo in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        selector = " ".join(selector.split())
        tema = {':root, [data-theme="light"]': "claro", '[data-theme="dark"]': "oscuro"}.get(selector)
        assert tema, "selector inesperado en tokens.css: %r" % selector
        assert tema not in temas, "bloque repetido: " + selector
        assert cuerpo.rstrip().endswith(";"), "la última declaración de %s no termina en ;" % selector
        decls = re.findall(r"(--[\w-]+)\s*:\s*([^;]+?)\s*;", cuerpo)
        assert not [n for n, v in decls if ":" in v], "falta un ; en " + selector
        esquema = re.findall(r"(?<![\w-])color-scheme\s*:\s*([\w -]+?)\s*;", cuerpo)
        assert esquema == [{"claro": "light", "oscuro": "dark"}[tema]], \
            "color-scheme de %s: %r (se espera %s)" % (selector, esquema, "light" if tema == "claro" else "dark")
        nombres = [n for n, _ in decls]
        assert len(nombres) == len(set(nombres)), "variable repetida en " + selector
        temas[tema] = dict(decls)
    assert set(temas) == set(TEMAS), "faltan bloques de tema: %s" % sorted(temas)
    return temas


def _familia(texto):
    """Lista de familias sin comillas ni espacios de más, para comparar --font-* con fontFamily."""
    return [p.strip().strip("'\"").strip() for p in texto.split(",")]


@pytest.mark.spec("IDV-001")
def test_tokens_igual_a_design():
    """web/tokens.css repite DESIGN.md: cada clave de colors es --color-<clave> (claro, y oscuro con
    su -dark), sin variables de más ni de menos; --font-* son los fontFamily de typography."""
    esperado = colores()
    temas = _tokens()
    errores = []
    for tema in TEMAS:
        hechos = {n: v for n, v in temas[tema].items() if n.startswith("--color-")}
        for clave, valor in esperado[tema].items():
            nombre = "--color-" + clave
            if nombre not in hechos:
                errores.append("%s: falta %s" % (tema, nombre))
            elif hechos[nombre].upper() != valor.upper():
                errores.append("%s: %s vale %s y DESIGN.md dice %s" % (tema, nombre, hechos[nombre], valor))
        for nombre in hechos:
            if nombre[len("--color-"):] not in esperado[tema]:
                errores.append("%s: %s no está en DESIGN.md" % (tema, nombre))

    tipografia = yaml.safe_load(_design().split("---\n", 2)[1])["typography"]
    familias = {"--font-ui": tipografia["headline-lg"]["fontFamily"], "--font-mono": tipografia["label-lg"]["fontFamily"]}
    for estilo, datos in tipografia.items():
        if datos["fontFamily"] not in familias.values():
            errores.append("typography.%s usa una familia sin token: %s" % (estilo, datos["fontFamily"]))
    claro = {n: v for n, v in temas["claro"].items() if n.startswith("--font-")}
    for nombre, familia in familias.items():
        if nombre not in claro:
            errores.append("falta %s" % nombre)
        elif _familia(claro[nombre]) != _familia(familia):
            errores.append("%s vale %s y DESIGN.md dice %s" % (nombre, claro[nombre], familia))
    for nombre in claro:
        if nombre not in familias:
            errores.append("%s no está en DESIGN.md" % nombre)
    assert not [n for n in temas["oscuro"] if n.startswith("--font-")], "--font-* va solo en el bloque claro"
    assert not errores, "\n".join(errores)


@pytest.mark.spec("IDV-001")
def test_solo_tokens_define_colores():
    """Ningún .css ni <style> de web/ declara --color-* o --font-* fuera de web/tokens.css."""
    declara = re.compile(r"(?<![\w-])--(?:color|font)-[\w-]*\s*:")
    culpables = []
    for base, _, archivos in os.walk(WEB):
        for nombre in archivos:
            ruta = os.path.join(base, nombre)
            rel = os.path.relpath(ruta, WEB).replace(os.sep, "/")
            if rel == "tokens.css" or not nombre.endswith((".css", ".html")):
                continue
            with open(ruta, encoding="utf-8") as f:
                texto = f.read()
            if nombre.endswith(".html"):
                texto = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", texto, flags=re.S | re.I))
            texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
            if declara.search(texto):
                culpables.append(rel)
    assert not culpables, "declaran --color-/--font- fuera de tokens.css: %s" % ", ".join(sorted(culpables))


# --- Logo (IDV-005) ---------------------------------------------------------------------------

MARCA = os.path.join(WEB, "assets", "marca")
ORIGINALES = os.path.join(ROOT, "tools", "marca", "originales")
FONDOS = TEMAS
LADOS = (512, 192, 32)
A_COLOR = ["elmotorcito-%s-%s.svg" % (v, f) for v in ("principal", "horizontal", "logotipo", "isotipo") for f in FONDOS]
UN_COLOR = {"elmotorcito-isotipo-tinta.svg": "#082A4D", "elmotorcito-isotipo-blanco.svg": "#FFFFFF"}
ICONO = "elmotorcito-favicon.svg"
SVGS = A_COLOR + list(UN_COLOR) + [ICONO]
PNGS = {"elmotorcito-isotipo-%s-%d.png" % (f, n): (f, n) for f in FONDOS for n in LADOS}
OPACIDAD = {"m-tapa": 0.65, "m-pared": 1.0, "cubo-tapa": 0.3, "cubo-izq": 0.65, "cubo-der": 1.0}
# Pieza de cada forma de los originales, en el orden en que aparecen.
PIEZAS_ISOTIPO = ["m-tapa", "m-pared", "m-pared", "cubo-tapa", "cubo-der", "cubo-izq"]
PIEZAS_NOMBRE = ["nombre-barra"] + ["nombre-motorcito"] * 5 + ["nombre-el"] * 2 + ["nombre-motorcito"] * 5
GEOMETRIA = {"path": ("d",), "polygon": ("points",), "circle": ("cx", "cy", "r")}
NS = "{http://www.w3.org/2000/svg}"


def _svg(ruta):
    return ET.parse(ruta).getroot()


def _formas(raiz):
    """Todo lo que se dibuja: cualquier elemento que no sea svg, g, style ni metadatos del original."""
    return [e for e in raiz.iter() if e.tag in {NS + t for t in GEOMETRIA}]


def _geometria(e):
    etiqueta = e.tag[len(NS):]
    return (etiqueta,) + tuple(e.get(a) for a in GEOMETRIA[etiqueta])


def _original(nombre, piezas):
    """(ancho, alto, [(pieza, geometría)]) del SVG que mandó el dueño."""
    raiz = _svg(os.path.join(ORIGINALES, nombre + "-elmotorcito.svg"))
    formas = _formas(raiz)
    assert len(formas) == len(piezas), nombre
    _, _, ancho, alto = (float(v) for v in raiz.get("viewBox").split())
    return ancho, alto, list(zip(piezas, map(_geometria, formas)))


def _pixeles(im):
    b = im.convert("RGBA").tobytes()
    return list(zip(b[0::4], b[1::4], b[2::4], b[3::4]))


def _tabla_logo():
    """Colores por fondo y pieza de la sección "## Logo" de DESIGN.md."""
    m = re.search(r"^## Logo\n(.*?)(?=^## )", _design(), re.S | re.M)
    assert m, 'DESIGN.md no tiene la sección "## Logo"'
    filas = re.findall(r"^\| `([\w-]+)`[^|]*\| `(#[0-9A-Fa-f]{6})` \| `(#[0-9A-Fa-f]{6})` \|$", m.group(1), re.M)
    assert sorted(f[0] for f in filas) == sorted(set(PIEZAS_ISOTIPO + PIEZAS_NOMBRE)), filas
    return {"claro": {p: c.upper() for p, c, _ in filas}, "oscuro": {p: o.upper() for p, _, o in filas}}


@pytest.mark.spec("IDV-005")
def test_logo_variantes():
    """Están todos los archivos, los SVG son solo trazos y los PNG y el .ico tienen sus tamaños y alfa."""
    hechos = {n for n in os.listdir(MARCA) if n.startswith("elmotorcito-") or n == "favicon.ico"}
    assert hechos == set(SVGS) | set(PNGS) | {"favicon.ico"}, sorted(hechos ^ (set(SVGS) | set(PNGS) | {"favicon.ico"}))

    for nombre in SVGS:
        with open(os.path.join(MARCA, nombre), encoding="utf-8") as f:
            texto = f.read()
        for prohibido in ("<text", "<tspan", "<image", "<metadata", "href", "url(", "@import"):
            assert prohibido not in texto.lower(), "%s tiene %s" % (nombre, prohibido)

    # Tampoco los originales traen los metadatos de Adobe: el repo es público.
    originales = sorted(n for n in os.listdir(ORIGINALES) if n.endswith(".svg"))
    assert originales == ["isotipo-elmotorcito.svg", "logotipo-elmotorcito.svg"]
    for ruta in [os.path.join(ORIGINALES, n) for n in originales] + [os.path.join(MARCA, n) for n in SVGS]:
        with open(ruta, encoding="utf-8") as f:
            texto = f.read().lower()
        for resto in ("<metadata", "xmpmeta", "cai-manifests"):
            assert resto not in texto, "%s tiene metadatos: %s" % (os.path.basename(ruta), resto)

    tabla_logo = _tabla_logo()
    for nombre, (fondo, lado) in PNGS.items():
        with Image.open(os.path.join(MARCA, nombre)) as im:
            assert im.format == "PNG" and im.size == (lado, lado), "%s: %s de %s" % (nombre, im.format, im.size)
            assert im.mode == "RGBA", "%s sin canal alfa (%s)" % (nombre, im.mode)
            alfa = im.getchannel("A")
            assert alfa.getextrema() == (0, 255), "%s: fondo no transparente o dibujo translúcido" % nombre
            cuadro = alfa.getbbox()
            assert cuadro[0] + cuadro[2] == lado and abs(cuadro[1] + cuadro[3] - lado) <= 1, "%s descentrado: %s" % (nombre, cuadro)
            plenos = {p[:3] for p in _pixeles(im) if p[3] == 255}
        for pieza in set(PIEZAS_ISOTIPO):
            hexa = tabla_logo[fondo][pieza]
            assert tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5)) in plenos, "%s sin el color de %s" % (nombre, pieza)

    with Image.open(os.path.join(MARCA, "favicon.ico")) as ico:
        assert ico.format == "ICO"
        assert ico.info["sizes"] == {(16, 16), (32, 32), (48, 48)}, ico.info["sizes"]
        for lado in (16, 32, 48):
            ico.size = (lado, lado)
            ico.load()
            assert ico.size == (lado, lado)
            opacos = [p[:3] for p in _pixeles(ico) if p[3] >= 128]
            assert 0.15 <= len(opacos) / lado ** 2 <= 0.85, "cuadro de %d: %.0f %% opaco" % (lado, 100 * len(opacos) / lado ** 2)
            assert len(set(opacos)) >= 2, "cuadro de %d de un solo color" % lado


@pytest.mark.spec("IDV-005")
def test_logo_colores_permitidos():
    """Cada forma lleva su data-pieza y el color de esa pieza en la tabla Logo, y no hay otro color."""
    colores_logo = _tabla_logo()
    for fondo in FONDOS:
        assert contraste(colores_logo[fondo]["cubo-izq"], colores_logo[fondo]["cubo-der"]) >= 2, \
            "las caras del cubo se aplanan en " + fondo

    errores = []
    for nombre in SVGS:
        raiz = _svg(os.path.join(MARCA, nombre))
        for e in raiz.iter():
            if not isinstance(e.tag, str):
                continue
            etiqueta = e.tag.replace(NS, "")
            # Lista blanca: lo que no está acá (stroke, style, filtros, degradados…) podría traer otro color.
            permitidos = {"svg": {"viewBox", "role", "aria-label"}, "g": {"transform"}, "style": set()}.get(etiqueta)
            if etiqueta in GEOMETRIA:
                permitidos = {"data-pieza", "fill", *GEOMETRIA[etiqueta]} | ({"fill-opacity"} if nombre in UN_COLOR else set())
            if permitidos is None or (etiqueta == "style" and nombre != ICONO):
                errores.append("%s: elemento <%s> no permitido" % (nombre, etiqueta))
                continue
            for atributo in set(e.keys()) - permitidos:
                errores.append("%s: <%s> con %s" % (nombre, etiqueta, atributo))
            if etiqueta not in GEOMETRIA:
                continue
            pieza, relleno = e.get("data-pieza"), (e.get("fill") or "").upper()
            if pieza not in colores_logo["claro"]:
                errores.append("%s: <%s> con data-pieza %r" % (nombre, etiqueta, pieza))
                continue
            if nombre in UN_COLOR:
                esperado = UN_COLOR[nombre]
                if float(e.get("fill-opacity", "1")) != OPACIDAD[pieza]:
                    errores.append("%s: %s con opacidad %s" % (nombre, pieza, e.get("fill-opacity")))
            else:
                esperado = colores_logo["oscuro" if nombre.endswith("-oscuro.svg") else "claro"][pieza]
            if relleno != esperado:
                errores.append("%s: %s vale %s y corresponde %s" % (nombre, pieza, relleno or "nada", esperado))
    assert not errores, "\n".join(errores)

    # El ícono de pestaña cambia a los colores de fondo oscuro, y solo dentro de su @media.
    estilos = [e.text for e in _svg(os.path.join(MARCA, ICONO)).iter(NS + "style")]
    assert len(estilos) == 1
    m = re.fullmatch(r"\s*@media \(prefers-color-scheme: dark\) \{(.*)\}\s*", estilos[0], re.S)
    assert m, estilos[0]
    regla = r'\[data-pieza="([\w-]+)"\] \{ fill: (#[0-9A-Fa-f]{6}) \}'
    assert not re.sub(regla, "", m.group(1)).strip(), "reglas de más: " + m.group(1)
    assert {p: c.upper() for p, c in re.findall(regla, m.group(1))} == {
        p: colores_logo["oscuro"][p] for p in PIEZAS_ISOTIPO}


@pytest.mark.spec("IDV-005")
def test_logo_sin_redibujar():
    """Los trazos de cada variante son los de los originales, con su pieza; el isotipo y el nombre solo se
    mueven y escalan enteros, y entran completos en el lienzo."""
    isotipo, nombre_ = _original("isotipo", PIEZAS_ISOTIPO), _original("logotipo", PIEZAS_NOMBRE)
    for archivo in SVGS:
        raiz = _svg(os.path.join(MARCA, archivo))
        variante = archivo[len("elmotorcito-"):].split("-")[0].split(".")[0]
        partes = {"principal": [isotipo, nombre_], "horizontal": [isotipo, nombre_], "logotipo": [nombre_]}.get(variante, [isotipo])
        grupos = [e for e in raiz if e.tag == NS + "g"]
        assert len(grupos) == len(partes), archivo
        assert len(_formas(raiz)) == sum(len(g) for g in grupos), archivo + ": hay formas fuera de su grupo"
        x0, y0, an, al = (float(v) for v in raiz.get("viewBox").split())
        for g, (ancho, alto, formas) in zip(grupos, partes):
            assert [(e.get("data-pieza"), _geometria(e)) for e in g] == formas, archivo + ": el dibujo no es el original"
            m = re.fullmatch(r"(?:translate\(([\d.]+) ([\d.]+)\))?(?: scale\(([\d.]+)\))?", g.get("transform") or "")
            assert m, "%s: transform %r" % (archivo, g.get("transform"))
            x, y, escala = float(m.group(1) or 0), float(m.group(2) or 0), float(m.group(3) or 1)
            assert x0 - 0.01 <= x and y0 - 0.01 <= y, archivo + ": se corta arriba o a la izquierda"
            assert x + ancho * escala <= x0 + an + 0.01 and y + alto * escala <= y0 + al + 0.01, archivo + ": se corta"
