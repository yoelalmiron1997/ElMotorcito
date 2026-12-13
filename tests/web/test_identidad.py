# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Lámina de marca de El Motorcito (IDV-004): /marca/ muestra logo, paleta, tipografías y ejemplos
en claro y oscuro, con los colores de DESIGN.md."""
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
    with open(DESIGN, encoding="utf-8") as f:
        tipografia = yaml.safe_load(f.read().replace("\r\n", "\n").split("---\n", 2)[1])["typography"]
    pedidos = []
    page = open_app(browser, base_url, viewport=(1280, 900), path="marca/")
    page.on("request", lambda r: pedidos.append(r.url))
    page.reload()
    page.evaluate("document.fonts.ready.then(() => true)")
    page.wait_for_load_state("networkidle")
    try:
        assert page.console_errors == [], page.console_errors
        assert page.locator('meta[name="robots"][content="noindex"]').count() == 1
        assert page.locator('[data-testid="marca-logo-pendiente"]').count() == 0

        # Ícono de pestaña: los dos archivos de la marca, y los dos se sirven.
        iconos = page.evaluate("""() => Promise.all([...document.querySelectorAll('link[rel="icon"]')].map(
            async l => [l.getAttribute('href'), (await fetch(l.href)).status]))""")
        assert iconos == [["../assets/marca/favicon.ico", 200], ["../assets/marca/elmotorcito-favicon.svg", 200]], iconos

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

            # Logo: las variantes de este fondo (y ninguna del otro) y el isotipo en sus cuatro tamaños.
            logo = cont.locator('[data-testid="marca-logo"]')
            assert logo.count() == 1 and logo.is_visible(), testid
            fondo, un_color = ("claro", "tinta") if tema == "light" else ("oscuro", "blanco")
            imagenes = logo.locator("img").evaluate_all("""els => els.map(e => {
                const r = e.getBoundingClientRect();
                return {archivo: e.getAttribute('src').split('/').pop(), tamano: e.dataset.tamano || null,
                        ancho: r.width, alto: r.height}})""")
            variantes = ["principal-" + fondo, "horizontal-" + fondo, "logotipo-" + fondo, "isotipo-" + fondo,
                         "isotipo-" + un_color]
            assert [i["archivo"] for i in imagenes if not i["tamano"]] == ["elmotorcito-%s.svg" % v for v in variantes]
            assert all(i["ancho"] >= 90 and i["alto"] >= 40 for i in imagenes if not i["tamano"]), imagenes
            assert [(i["archivo"], i["ancho"], i["alto"]) for i in imagenes if i["tamano"]] == [
                ("elmotorcito-isotipo-%s.svg" % fondo, n, n) for n in (16, 32, 36, 192)], imagenes

            # Todas las imágenes cargan de verdad. Las lazy se piden recién al acercarse: se lleva cada una a la
            # vista y se espera, así el resultado no depende del navegador.
            rotas = cont.locator("img").evaluate_all("""async els => {
                const rotas = []
                for (const e of els) {
                    e.scrollIntoView()
                    for (let i = 0; i < 100 && !e.complete; i++) await new Promise(r => setTimeout(r, 50))
                    if (!e.complete || !(e.naturalWidth > 0)) rotas.push(e.getAttribute('src'))
                }
                return rotas
            }""")
            assert not rotas, "imágenes que no cargan en %s: %s" % (testid, rotas)

            # Todas las muestras se ven (no hay una paleta oculta con los colores bien puestos).
            ocultas = muestras.evaluate_all("""els => els.filter(e => {
                const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                for (let p = e.querySelector('.chip'); p; p = p.parentElement)
                    if (getComputedStyle(p).opacity !== '1') return true;
                return r.width < 20 || r.height < 20 || s.visibility !== 'visible' || s.display === 'none'
            }).map(e => e.dataset.token)""")
            assert not ocultas, "muestras que no se ven en %s: %s" % (testid, ocultas)

            tipos = cont.locator('[data-testid="marca-tipografias"]')
            assert tipos.is_visible()
            # Un ejemplo por estilo de typography, con su familia, su tamaño y cifras tabulares en Mono.
            ejemplos = tipos.evaluate_all("""els => els.flatMap(b => [...b.querySelectorAll('.t')].map(e => {
                const s = getComputedStyle(e), r = e.getBoundingClientRect();
                return {estilo: [...e.classList].find(c => c.startsWith('t-')).slice(2),
                        texto: e.textContent.trim().length - (e.querySelector('.et')?.textContent.trim().length || 0),
                        visible: r.width > 0 && r.height > 0,
                        familia: s.fontFamily, tam: s.fontSize, tnum: s.fontFeatureSettings}
            }))""")
            assert {e["estilo"] for e in ejemplos} == set(tipografia), [e["estilo"] for e in ejemplos]
            for e in ejemplos:
                datos = tipografia[e["estilo"]]
                assert e["texto"] > 0 and e["visible"], "ejemplo vacío u oculto: " + e["estilo"]
                primera = e["familia"].split(",")[0].strip().strip('"\'')
                assert primera == datos["fontFamily"].split(",")[0].strip(), (e["estilo"], e["familia"])
                assert e["tam"] == datos["fontSize"], (e["estilo"], e["tam"])
                if e["estilo"].startswith("label-"):
                    assert "tnum" in e["tnum"], (e["estilo"], e["tnum"])
            for ejemplo in ("marca-ejemplo-boton", "marca-ejemplo-tarjeta", "marca-ejemplo-barra"):
                assert cont.locator('[data-testid="%s"]' % ejemplo).is_visible(), (testid, ejemplo)

            # El botón primario fijado en pressed lleva el texto on-primary del tema.
            def estilo(estado, prop):
                return cont.locator('[data-testid="marca-ejemplo-boton"] button[data-estado="%s"]' % estado).evaluate(
                    "e => getComputedStyle(e)." + prop)
            colores = esperado[tema]
            assert estilo("reposo", "backgroundColor") == _rgb(colores["primary"])
            assert estilo("hover", "backgroundColor") == _rgb(colores["primary-hover"])
            assert estilo("hover", "backgroundColor") != estilo("reposo", "backgroundColor")
            assert estilo("foco", "outlineStyle") == "solid"
            assert estilo("foco", "outlineWidth") == "2px"
            assert estilo("foco", "outlineColor") == _rgb(colores["focus"])
            assert estilo("reposo", "outlineStyle") in ("none", "hidden")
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
        # Nada de lo que se pidió en el camino (imágenes lazy, íconos) dejó errores.
        assert page.console_errors == [], page.console_errors
    finally:
        page.context.close()
