# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Lámina de marca de El Motorcito (IDV-004): /marca/ muestra paleta, tipografías y ejemplos en
claro y oscuro, con los colores de DESIGN.md."""
import os
import re
from urllib.parse import urlparse

import pytest
import yaml

from web_helpers import open_app

DESIGN = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "DESIGN.md")


def _colores_design():
    """Colores de DESIGN.md por tema ("light"/"dark"): <k>-dark es el valor de <k> en oscuro."""
    with open(DESIGN, encoding="utf-8") as f:
        texto = f.read().replace("\r\n", "\n")
    colors = yaml.safe_load(texto.split("---\n", 2)[1])["colors"]
    claro = {k: v for k, v in colors.items() if not k.endswith("-dark")}
    oscuro = dict(claro, **{k[:-len("-dark")]: v for k, v in colors.items() if k.endswith("-dark")})
    return {"light": claro, "dark": oscuro}


def _rgb(hexa):
    h = hexa.lstrip("#")
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


@pytest.mark.spec("IDV-004")
def test_lamina_de_marca(browser, base_url):
    esperado = _colores_design()
    pedidos = []
    page = open_app(browser, base_url, viewport=(1280, 900), path="marca/")
    page.on("request", lambda r: pedidos.append(r.url))
    page.reload()
    page.evaluate("document.fonts.ready.then(() => true)")
    page.wait_for_load_state("networkidle")
    try:
        assert page.console_errors == [], page.console_errors
        assert page.locator('meta[name="robots"][content="noindex"]').count() == 1
        assert page.locator('[data-testid="marca-logo-pendiente"]').is_visible()

        for tema, testid in (("light", "marca-tema-claro"), ("dark", "marca-tema-oscuro")):
            cont = page.locator('[data-testid="%s"]' % testid)
            assert cont.count() == 1, testid
            assert cont.get_attribute("data-theme") == tema
            muestras = cont.locator('[data-testid="marca-muestra"]')
            filas = muestras.evaluate_all("""els => els.map(e => ({
                token: e.dataset.token,
                hex: e.querySelector('.hex').textContent.trim(),
                color: getComputedStyle(e.querySelector('.chip')).backgroundColor }))""")
            tokens = {f["token"] for f in filas}
            assert len(filas) == len(tokens), "muestras repetidas en " + testid
            assert tokens == set(esperado[tema]), "tokens de más o de menos en %s: %s" % (
                testid, sorted(tokens ^ set(esperado[tema])))
            for f in filas:
                valor = esperado[tema][f["token"]]
                assert f["hex"].upper() == valor.upper(), "%s %s: escrito %s, DESIGN.md %s" % (
                    testid, f["token"], f["hex"], valor)
                assert f["color"] == _rgb(valor), "%s %s: calculado %s, DESIGN.md %s" % (
                    testid, f["token"], f["color"], valor)

            tipos = cont.locator('[data-testid="marca-tipografias"]')
            assert tipos.is_visible()
            for ejemplo in ("marca-ejemplo-boton", "marca-ejemplo-tarjeta", "marca-ejemplo-barra"):
                assert cont.locator('[data-testid="%s"]' % ejemplo).is_visible(), (testid, ejemplo)

            # El botón primario fijado en pressed lleva el texto on-primary del tema.
            boton = cont.locator('[data-testid="marca-ejemplo-boton"] button[data-estado="pressed"]')
            assert boton.count() == 1
            assert boton.evaluate("e => getComputedStyle(e).color") == _rgb(esperado[tema]["on-primary"])
            assert boton.evaluate("e => getComputedStyle(e).backgroundColor") == _rgb(esperado[tema]["primary-pressed"])

        fuentes = page.evaluate("""() => ({
            jakarta: document.fonts.check('700 16px "Plus Jakarta Sans"'),
            mono: document.fonts.check('500 14px "JetBrains Mono"'),
            cargadas: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, ''))})""")
        assert fuentes["jakarta"] and fuentes["mono"], fuentes
        assert "Plus Jakarta Sans" in fuentes["cargadas"] and "JetBrains Mono" in fuentes["cargadas"], fuentes

        origen = urlparse(base_url).netloc
        ajenos = [u for u in pedidos if urlparse(u).netloc != origen and not u.startswith(("data:", "blob:"))]
        assert pedidos and not ajenos, ajenos

        # Celular: sin scroll horizontal.
        page.set_viewport_size({"width": 390, "height": 800})
        page.wait_for_timeout(200)
        ancho = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        assert ancho["sw"] <= ancho["cw"], ancho
    finally:
        page.context.close()
