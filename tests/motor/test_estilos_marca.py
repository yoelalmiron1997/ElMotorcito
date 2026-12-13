# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Los estilos de los generadores salen de los tokens (IDV-007, diseño 044 parte 3.1): un solo bloque de
alias, sin los nombres de la marca vieja y sin usar una variable que nadie define (--danger estuvo años así)."""
import glob
import os
import re

import pytest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "web")
DEFINE = re.compile(r"(?<![\w-])(--[a-z][\w-]*)\s*:")
VIEJAS = {"--lima", "--lima-hover", "--lima-ink", "--green", "--green-2", "--logo", "--accent", "--danger", "--grid"}


def _leer(*ruta):
    with open(os.path.join(WEB, *ruta), encoding="utf-8") as fh:
        return re.sub(r"/\*.*?\*/", "", fh.read(), flags=re.S)


def _usos(texto):
    return set(re.findall(r"var\((--[\w-]+)", texto))


@pytest.mark.spec("IDV-007")
@pytest.mark.parametrize("archivo", ["style.css", "calidad/calidad.css"])
def test_un_solo_bloque_de_alias_que_apunta_a_los_tokens(archivo):
    css = _leer(*archivo.split("/"))
    assert len(re.findall(r":root", css)) == 1, "los colores se corrigen en tokens.css, no con otro :root"
    assert "prefers-color-scheme" not in css
    bloque = re.search(r":root\s*\{(.*?)\}", css, re.S).group(1)
    for nombre, valor in re.findall(r"(--[\w-]+):\s*([^;]+);", bloque):
        if nombre not in ("--radius", "--shadow"):
            assert "var(--color-" in valor, (nombre, valor)


@pytest.mark.spec("IDV-007")
def test_ninguna_variable_sin_definir_ni_con_nombre_de_la_marca_vieja():
    css = _leer("tokens.css") + _leer("style.css") + _leer("calidad", "calidad.css")
    definidas = set(DEFINE.findall(css))
    js = {os.path.basename(f): _usos(_leer(os.path.basename(f))) for f in glob.glob(os.path.join(WEB, "*.js"))}
    usadas = set().union(_usos(css), *js.values())
    assert not usadas & VIEJAS and not definidas & VIEJAS, sorted((usadas | definidas) & VIEJAS)
    assert usadas - definidas <= {"--max"}, sorted(usadas - definidas)          # --max: lo puede poner la página
    assert not re.search(r"Barlow|Inter\b|Segoe", css)


@pytest.mark.spec("IDV-007")
def test_con_movimiento_reducido_la_pantalla_de_carga_queda_quieta():
    """La regla estaba cortada (".carga-carrete, .carga-gota, }") y el navegador la descartaba."""
    css = _leer("style.css")
    assert css.count("{") == css.count("}") and not re.search(r",\s*\}", css)
    reducido = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n\}", css, re.S).group(1)
    for parte in re.findall(r"(\.carga-[\w-]+)[^{};]*\{[^}]*animation: carga-", css):
        assert re.search(re.escape(parte) + r"\b[^{}]*\{ animation: none;", reducido), parte


@pytest.mark.spec("IDV-008")
def test_la_portada_no_define_alias_con_nombre_de_la_marca_vieja():
    """--tb-lima, --tb-lima-ink y --tb-acento (y la clase .tb-btn-lima) eran alias de --color-primary, --color-on-primary y --color-primary-text
    con el nombre de TecnoBear: los tokens se usan directo. Tampoco vuelve ninguno de los otros nombres que mienten."""
    # variables (--tb-lima, --green…) y la clase .tb-btn-lima, que se llama ahora .tb-btn-primario
    mienten = re.compile(r"--(?:tb-)?(?:lima(?:-hover|-ink)?|green(?:-2)?|logo|accent|acento|danger)(?![\w-])|(?<![\w-])tb-btn-lima(?![\w-])")
    culpables = {}
    for base, _, nombres in os.walk(WEB):
        for n in sorted(nombres):
            if n.endswith((".css", ".js", ".html")):
                ruta = os.path.join(base, n)
                with open(ruta, encoding="utf-8") as fh:
                    hallados = set(mienten.findall(re.sub(r"/\*.*?\*/", "", fh.read(), flags=re.S)))
                if hallados:
                    culpables[os.path.relpath(ruta, WEB).replace(os.sep, "/")] = sorted(hallados)
    assert not culpables, culpables
