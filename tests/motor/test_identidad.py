# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Identidad visual El Motorcito: la tabla de contraste de DESIGN.md cumple WCAG AA y está
al día con los colores del frontmatter (IDV-002)."""
import os
import re

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DESIGN = os.path.join(ROOT, "DESIGN.md")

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
