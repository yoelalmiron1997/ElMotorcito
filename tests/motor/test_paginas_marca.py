# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Cada página se presenta como El Motorcito (IDV-006, diseño 044 parte 3.3): título, descripción,
og:*, íconos, logo, pie, theme-color y el script del tema, en las 14 páginas (las 12 de web/, el
tablero de calidad y licencia.html, que arma tools/build_site.py). Sin el lema viejo en la portada."""
import os
import re
import sys
from html.parser import HTMLParser

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
SITE = os.path.join(ROOT, "_site")
GENERADOS = {"tailwind.css"}
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_site  # noqa: E402

HERRAMIENTAS = ["macetas", "mate", "sopa", "topper", "chapita", "trofeo", "banda", "llaveros", "medallas", "logo"]
PAGINAS = [p + ".html" for p in HERRAMIENTAS] + ["index.html", "herramientas.html", "colecciones.html", "makes.html", "admin.html", "calidad/index.html", "licencia.html"]
CON_OG = [p + ".html" for p in HERRAMIENTAS] + ["index.html", "herramientas.html", "colecciones.html", "makes.html"]
TITULOS = {"index.html": "El Motorcito: generadores 3D para tu impresora", "herramientas.html": "Herramientas de El Motorcito", "colecciones.html": "Mis Colecciones · El Motorcito",
           "makes.html": "Makes de la comunidad · El Motorcito",
           "admin.html": "Administración · El Motorcito",
           "calidad/index.html": "Calidad · El Motorcito", "licencia.html": "Licencia · El Motorcito"}
COPYRIGHT = "© El Motorcito — Yoel Almirón. Todos los derechos reservados."
OG_IMAGEN = "https://yoelalmiron1997.github.io/ElMotorcito/assets/marca/elmotorcito-isotipo-claro-512.png"
# idéntico en las 14 páginas: lo guardado y, si no hay nada, el tema del dispositivo (siempre light o dark)
SCRIPT_TEMA = ('var t;try{t=localStorage.getItem("tb-tema")}catch(e){}t=t==="light"||t==="dark"?t:'
               'matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=t;'
               "for(var m=document.querySelectorAll('meta[name=theme-color]'),i=0;i<m.length;i++)"
               'm[i].content=t==="dark"?"#041527":"#F7F9FB"')


class _Pagina(HTMLParser):
    """Lo mínimo de una página: las etiquetas del <head> en orden, el título y el texto visible."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.head = []          # (etiqueta, atributos) en orden de aparición, dentro del <head>
        self.scripts = []       # texto de los <script> sin src, en orden
        self.titulo = ""
        self.texto = []         # texto visible (sin <script>, <style> ni atributos)
        self._en = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "head":
            self._en = ["head"]
        elif tag == "body":
            self._en = ["body"]
        elif self._en and self._en[0] == "head":
            self.head.append((tag, a))
        self._ultima = tag

    def handle_data(self, data):
        t = getattr(self, "_ultima", "")
        if t == "title":
            self.titulo += data
        elif t == "script":
            if data.strip():
                self.scripts.append(data)
        elif t != "style":
            self.texto.append(data)

    def handle_endtag(self, tag):
        self._ultima = ""


def _fuente(pagina):
    if pagina == "licencia.html":
        return build_site.licencia_html("Texto de ejemplo.")
    with open(os.path.join(WEB, pagina), encoding="utf-8") as fh:
        return fh.read()


def _leer(pagina):
    p = _Pagina()
    p.feed(_fuente(pagina))
    return p


def _metas(p, **filtro):
    return [a for t, a in p.head if t == "meta" and all(a.get(k) == v for k, v in filtro.items())]


def _contenido(p, **filtro):
    m = _metas(p, **filtro)
    assert len(m) == 1, (filtro, m)
    return m[0]["content"]


def _enlaces(p, rel):
    return [a for t, a in p.head if t == "link" and a.get("rel") == rel]


def _existe(pagina, href):
    """El archivo al que apunta href, relativo a la página (o generado en _site/)."""
    if href.rsplit("/", 1)[-1] in GENERADOS:
        assert os.path.isfile(os.path.join(ROOT, "tools", "tailwind", "input.css"))
        assert os.path.isfile(os.path.join(ROOT, "tailwind.config.js"))
        en_site = os.path.normpath(os.path.join(SITE, os.path.dirname(pagina), href))
        return os.path.isfile(en_site) if os.path.isdir(SITE) else True
    destino = os.path.normpath(os.path.join(WEB, os.path.dirname(pagina), href))
    return os.path.isfile(destino)


def _canvas():
    texto = open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8").read().replace("\r\n", "\n")
    c = yaml.safe_load(texto.split("---\n", 2)[1])["colors"]
    return c["canvas"], c["canvas-dark"]


@pytest.mark.spec("IDV-006")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_titulo_descripcion_y_pie_dicen_el_motorcito(pagina):
    p = _leer(pagina)
    titulo = p.titulo.strip()
    esperado = TITULOS.get(pagina)
    if esperado:
        assert titulo == esperado
    else:
        assert re.fullmatch(r".+ · El Motorcito", titulo), titulo
    desc = _contenido(p, name="description")
    assert len(desc) > 30 and "TecnoBear" not in desc and "Eden3D" not in desc
    assert _contenido(p, name="copyright") == COPYRIGHT
    texto = "".join(p.texto)
    assert "TecnoBear" not in texto, "el nombre viejo en un texto de la página"
    assert "El Motorcito" in texto
    for a in re.findall(r'aria-label="([^"]*)"', _fuente(pagina)):      # el nombre accesible del logo y del enlace
        assert "TecnoBear" not in a and "Eden3D" not in a, a
    pies = re.findall(r"©[^\n]{0,80}", texto)       # el pie, donde la página lo tiene
    assert pies or pagina in ("admin.html", "licencia.html"), "sin pie"
    assert all("El Motorcito" in x for x in pies), pies


@pytest.mark.spec("IDV-006")
@pytest.mark.parametrize("pagina", CON_OG)
def test_og_de_las_herramientas_y_la_portada(pagina):
    p = _leer(pagina)
    assert _contenido(p, property="og:site_name") == "El Motorcito"
    assert _contenido(p, property="og:type") == "website"
    assert _contenido(p, property="og:locale") == "es_AR"
    assert _contenido(p, property="og:title") == p.titulo.strip()
    assert _contenido(p, property="og:description") == _contenido(p, name="description")
    img = _contenido(p, property="og:image")
    assert img == OG_IMAGEN
    assert os.path.isfile(os.path.join(WEB, "assets", "marca", img.rsplit("/", 1)[-1])), "la imagen no está en el repo"


@pytest.mark.spec("IDV-006")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_iconos_existen_y_son_los_de_la_marca(pagina):
    p = _leer(pagina)
    iconos = {a["href"].rsplit("/", 1)[-1]: a for a in _enlaces(p, "icon")}
    assert set(iconos) == {"favicon.ico", "elmotorcito-favicon.svg"}, iconos
    assert iconos["elmotorcito-favicon.svg"]["type"] == "image/svg+xml"
    for a in iconos.values():
        assert _existe(pagina, a["href"]), a["href"]
        assert "tecnobear" not in a["href"]
    pre = [a for a in _enlaces(p, "preload")]
    assert [a["href"].rsplit("/", 1)[-1] for a in pre] == ["plus-jakarta-sans-latin-wght-normal.woff2"], pre
    assert all(_existe(pagina, a["href"]) for a in pre)


@pytest.mark.spec("IDV-006")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_theme_color_es_el_canvas_de_cada_tema(pagina):
    claro, oscuro = _canvas()
    p = _leer(pagina)
    tc = {a["media"]: a["content"] for a in _metas(p, name="theme-color")}
    assert tc == {"(prefers-color-scheme: light)": claro, "(prefers-color-scheme: dark)": oscuro}


@pytest.mark.spec("IDV-006", "WEB-013")
def test_el_script_del_tema_es_el_mismo_en_las_14_y_va_antes_de_pintar():
    for pagina in PAGINAS:
        html = _fuente(pagina).replace("\r\n", "\n")
        head = html[: html.index("</head>")]
        scripts = re.findall(r"<script>(.*?)</script>", head, re.S)
        assert scripts and scripts[0] == SCRIPT_TEMA, pagina
        # charset -> metas theme-color (el script las pisa, por eso van antes) -> script del tema -> viewport
        # -> (title, metas, íconos) -> hojas de estilo
        orden = [head.index(x) for x in ('charset="utf-8"', 'name="theme-color"', "tb-tema", 'name="viewport"', 'rel="stylesheet"')]
        assert head.count('name="theme-color"') == 2, pagina
        assert orden == sorted(orden), pagina


@pytest.mark.spec("IDV-006")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_tokens_css_va_antes_que_style_css(pagina):
    p = _leer(pagina)
    hojas = [a["href"].rsplit("/", 1)[-1] for a in _enlaces(p, "stylesheet")]
    esperado = {"index.html": ["tokens.css", "style.css", "tailwind.css", "home.css", "inicio.css"],
                "herramientas.html": ["tokens.css", "style.css", "tailwind.css", "home.css"],
                "colecciones.html": ["tokens.css", "style.css", "tailwind.css"],
                "makes.html": ["tokens.css", "style.css", "tailwind.css"],
                "calidad/index.html": ["tokens.css", "style.css", "tailwind.css", "calidad.css"]}
    assert hojas == esperado.get(pagina, ["tokens.css", "style.css"])
    assert all(_existe(pagina, a["href"]) for a in _enlaces(p, "stylesheet"))


@pytest.mark.spec("IDV-006", "WEB-014")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_el_logo_es_el_isotipo_de_la_marca_por_tema(pagina):
    html = _fuente(pagina)
    assert "<img" not in html or "logo-tecnobear" not in html
    assert "logo-tecnobear" not in html
    assert 'class="brand-logo marca-iso"' in html or 'class="tb-iso marca-iso"' in html
    css = open(os.path.join(WEB, "style.css"), encoding="utf-8").read()
    claro = re.search(r"\.marca-iso\s*\{[^}]*url\(\"([^\"]+)\"\)", css)
    oscuro = re.search(r"\[data-theme=\"dark\"\]\s*\.marca-iso\s*\{[^}]*url\(\"([^\"]+)\"\)", css)
    assert claro and claro.group(1).endswith("elmotorcito-isotipo-claro.svg")
    assert oscuro and oscuro.group(1).endswith("elmotorcito-isotipo-oscuro.svg")
    for m in (claro, oscuro):
        assert os.path.isfile(os.path.join(WEB, m.group(1)))


@pytest.mark.spec("IDV-006")
def test_la_portada_no_tiene_el_lema_viejo():
    """CA7: sin 'Despertá tu tecnología' en ningún lado, y logo-nav en el App Shell."""
    html = _fuente("index.html")
    assert not re.search(r"despert[aá] tu tecnolog", html, re.I)
    assert "tb-lema" not in html and "tb-pie-lema" not in html
    css = open(os.path.join(WEB, "home.css"), encoding="utf-8").read()
    assert "tb-lema" not in css and "tb-pie-lema" not in css
    shell = open(os.path.join(WEB, "shell.js"), encoding="utf-8").read()
    assert 'logo-nav' in shell and 'tb-iso' in html


@pytest.mark.spec("IDV-006")
def test_los_ejemplos_y_el_resumen_dicen_el_motorcito():
    assert 'id="deco-txt" data-testid="deco-txt" maxlength="30" value="El Motorcito"' in _fuente("mate.html")
    assert 'texto: "El Motorcito"' in open(os.path.join(WEB, "mate.js"), encoding="utf-8").read()
    assert 'id="cov-text" maxlength="20" value="El Motorcito"' in _fuente("admin.html")
    sm = open(os.path.join(ROOT, "tools", "spec_matrix.py"), encoding="utf-8").read()
    assert "## Calidad El Motorcito" in sm and "## Calidad Eden3D" not in sm
    # la marca grabada en la pieza es El Motorcito (issue #72, MAR-004)
    assert 'id="brand" data-testid="marca-texto" maxlength="20" value="El Motorcito"' in _fuente("macetas.html")


@pytest.mark.spec("WEB-036")
def test_tailwind_es_artefacto_de_build_y_no_vive_en_web():
    """tailwind.css se compila desde tools/tailwind/input.css hacia _site/, nunca se commitea en web/."""
    assert not os.path.exists(os.path.join(WEB, "tailwind.css")), "web/tailwind.css no debe existir en el repo"
    assert _existe("index.html", "tailwind.css"), "falta _site/tailwind.css tras compilar"
    if os.path.isdir(SITE):
        salida = os.path.join(SITE, "tailwind.css")
        assert os.path.getsize(salida) > 0, "_site/tailwind.css está vacío"
