# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Identidad visual: las tipografías de marca están en el repo, con licencia y dentro del presupuesto (IDV-003)."""
import os
import re

import pytest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "web")
FUENTES = {
    "plus-jakarta-sans-latin-wght-normal.woff2": "LICENSE-PlusJakartaSans.txt",
    "jetbrains-mono-latin-wght-normal.woff2": "LICENSE-JetBrainsMono.txt",
}
TOPE_ARCHIVO = 80 * 1024
TOPE_TOTAL = 150 * 1024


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
