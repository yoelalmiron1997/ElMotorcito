# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Identidad visual El Motorcito: la tabla de contraste de DESIGN.md cumple WCAG AA y está
al día con los colores del frontmatter (IDV-002), y las tipografías de marca están en el repo,
con licencia y dentro del presupuesto (IDV-003)."""
import os
import re

import pytest
import yaml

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
    # Ninguna url() de todo el archivo es absoluta (sin CDN).
    for u in re.findall(r"url\(\s*['\"]?([^'\")]+?)['\"]?\s*\)", css_sin_comentarios):
        assert not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|/)", u, flags=re.I), "url absoluta: " + u
