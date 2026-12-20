# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Guardas de la marca (IDV-011, IDV-012; diseño 044, PR 7).

IDV-011: ningún color de interfaz fuera de web/tokens.css. Se buscan, en el CSS, el HTML y el JS de web/ (y en la
plantilla de licencia.html, que arma tools/build_site.py): los HEX (también pegados a otra palabra y escritos %23
en una URL), las funciones rgb(), rgba(), hsl(), hsla(), hwb(), lab(), lch(), oklab(), oklch() y color(), y los
nombres de color de CSS (red, lime…) dentro de una propiedad de color o de un fillStyle. Lo que quede tiene que
estar en EXCEPCIONES, con su motivo, y la lista se mantiene exacta: si una excepción ya no existe, el test falla y
hay que borrarla. Una excepción puede valer solo en un ámbito (AMBITO): el botón de Google en style.css, una línea
en logo.js.
No ve: un color armado en el JS ('#' + x, o un nombre guardado en una variable), los .svg ni los .json de web/.

IDV-012: "TecnoBear" (sin distinguir mayúsculas) solo en los enlaces y nombres de las redes, la clave del
cotizador guardada en el navegador y la línea de copyright de los fuentes."""
import os
import re
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_site  # noqa: E402

# ---------------------------------------------------------------------------------------------- excepciones
# archivo (relativo a web/) -> (colores, motivo). Los colores se escriben como aparecen, en minúsculas. "design":
# todo color del archivo tiene que ser uno de DESIGN.md. Se comparan en las dos direcciones: un color nuevo en el
# archivo, o uno de acá que ya no está, hacen fallar el test.
EXCEPCIONES = {
    # --- la pieza 3D, su vista previa y el visor: no son interfaz y no cambian con la marca (CA6)
    "sopa.js": ("#e8562a", "color de la palabra marcada en la pieza de la sopa"),
    "ams.js": ("#000000 #0056b8 #0086d6 #00ae42 #00b1b7 #0a2989 #3f8e43 #482960 #545454 #5b6579 #5e43b7 #6f5034 #847d48 #8e9089 #9d2235 #9d432c #a6a9aa #becf00 #c12e1f #d1d3d5 #e4bd68 #ec008c #f4ee2a #f55a74 #f7e6de #fec600 #ff6a13 #ff9016 #ffffff", "colores de las bobinas PLA Basic de Bambu Lab para \"Mi AMS\" del llavero de logo: son de la pieza"),
    "logo.js": ("#fff", "fondo blanco del lienzo donde se dibuja el logo que sube la persona (solo esa línea)"),
    "logo-dorso.js": ("#ffffff", "fondo blanco del lienzo del dorso armado con el contacto: es la misma imagen de entrada que una subida"),
    "makes.js": ("#fff", "fondo de la foto cuando trae transparencias (solo esa línea)"),
    "slicer.js": ("#2a2c30", "fondo de la escena de la vista capa por capa"),
    "impresora3d.js": ("#2a2723 rgba(196,160,96) rgba(220,200,160)", "textura de madera de la cama de la impresora 3D"),
    "viewer.js": (
        "#0f0d0b #231d17 #4a3c2c #5c4026 #6b4a2b #6e4c2a #8e6550 #8fc6ee #b3a186 #b88a58 #b9a88f #c49a6c #c8a374 "
        "#cfe6c0 #d8cfc1 #d9cdbb #ddd5c8 #dfd0b2 #e3d6c2 #e9b48a #ece7de #f3ead6 #fbf6ee #ffd9b0 #fffaf0",
        "visor: materiales, luces y fondos de la escena 3D"),
    "torta.js": (
        "#00000033 #0f0c0b #141110 #1a0e08 #1d1918 #1e110a #1f1a19 #24130b #2a170d #2a2524 #2c1810 #2d170c #2f2a28 "
        "#3a2014 #3a2316 #3a3330 #4a2a18 #4a2b1b #4a2c1c #4b2e1c #5a321d #5c3823 #5d3720 #6a4129 #6b3f26 #6e1c0e "
        "#6e4428 #7a1f10 #8a4a1c #8a8580 #8c0a16 #a8361c #b0101f #b23a20 #b6762e #c98a3e #d6d0c6 #d8603c #e2283c "
        "#e2c39a #e3ad62 #e9c48b #ece4d6 #efe6d8 #efe8dc #efe8de #f0c27e #f2ece2 #f2efe8 #f3ece0 #f6d36b #f6d49a "
        "#f7f4ee #fbf3e3 #fbf6ee #fffdf8 #ffffff #ffffff22 rgba(255,220,180)",
        "torta de la maceta (render con texturas): colores de la foto, no de la interfaz"),
    # --- terceros
    "auth-ui.js": ("#1976d2 #4caf50 #ff3d00 #ffc107", "logo oficial de Google del botón de ingreso: no se retoca"),
    "style.css": ("#1f1f1f #d0d0d0 #f4f4f4 #fff", "botón de Google (.btn-social): sus colores los fija la guía de marca de Google; solo dentro de esas reglas"),
    # --- dibujos que eligió la persona
    "avatares.js": (
        "#0061a3 #0095f6 #082a4d #0d2b27 #0e2236 #101719 #121a10 #1e1540 #1e3a5f #38bdf8 #3a1408 #3a2a12 #8fd3c7 "
        "#9cc8f0 #c3b5f2 #e6d3b3 #e9eb9f #f2a48b #f7f9fb",
        "paletas de las imágenes de perfil: son SVG que se guardan como imagen y no leen el CSS. Las cuatro de la "
        "marca (oso, mate, gato y engranaje) usan azules de DESIGN.md (los chequea test_avatares_marca.py); el resto "
        "son pasteles propios, que no son de la marca ni de la interfaz"),
    # --- colores que salen de DESIGN.md pero no pueden leer el CSS
    "guia.js": ("design", "PDF_MARCA: el PDF no tiene CSS ni tema; test_pdf_marca.py los compara con DESIGN.md"),
    "marca/index.html": ("design", "lámina de marca: escribe a la vista el HEX de cada token; IDV-004 lo compara con DESIGN.md"),
}

# Dónde vale la excepción del archivo: el resto del archivo no tiene ninguna. Cada patrón marca los fragmentos donde sí.
AMBITO = {
    "style.css": re.compile(r"^\.btn-social(?::hover)?\s*\{[^{}]*\}", re.M),
    "logo.js": re.compile(r"^[ \t]*cx\.fillStyle = \"#fff\";[ \t]*$", re.M),
    "makes.js": re.compile(r"^[ \t]*g\.fillStyle = \"#fff\";", re.M),
}

# En el HTML, el único color de interfaz es el theme-color (el canvas de cada tema, de DESIGN.md) y el script
# que lo pone; los <option value="#..."> son los colores que elige la persona para su pieza (CA6: los fija
# tests/motor/colores_pieza.json).

HEX = re.compile(r"(?<![&\w])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![\w-])")
HEX_PEGADO = re.compile(r"(?<=\w)(#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}))(?![\w-])")    # solid#c5f05b (un anclaje corto no es un color)
HEX_URL = re.compile(r"%23((?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3}))(?![\w-])")   # data:image/svg+xml,...%23c5f05b
FUNCION = re.compile(r"\b(?:rgba?|hsla?)\(([^)]*)\)", re.I)
FUNCION_OTRA = re.compile(r"\b(hwb|lab|lch|oklab|oklch)\(\s*(?:from\b|none\b|var\(|[\d.%+-])|(?<![\w.-])(color)\((?=\s*(?:srgb|display-p3|rec2020|xyz|a98|prophoto))", re.I)
# el valor de una propiedad de color (CSS, style="" o un objeto de JS) y los colores que se pasan a un lienzo
PROPIEDAD_DE_COLOR = re.compile(
    r"(?<![\w-])(?:color|background(?:-color)?|border(?:-(?:top|right|bottom|left))?(?:-color)?|outline(?:-color)?|fill|stroke|"
    r"accent-color|caret-color|text-shadow|box-shadow|text-decoration-color|scrollbar-color)[\"']?\s*:\s*([^;{}\"\n]*)")
CADENA_DE_COLOR = re.compile(r"(?:fillStyle|strokeStyle|shadowColor)\s*=\s*[\"'`]([A-Za-z]+)[\"'`]|addColorStop\([^,()]*,\s*[\"']([A-Za-z]+)[\"']")
# nombres de color de CSS, sin los que no son un color de la marca (negro, blanco, transparent, currentcolor)
NOMBRES = set("""aliceblue antiquewhite aqua aquamarine azure beige bisque blanchedalmond blue blueviolet brown burlywood cadetblue
chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey
darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray
darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen
fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender
lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey
lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen
magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen
mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange
orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple
rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue
slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat whitesmoke yellow yellowgreen""".split())
OPCION = re.compile(r"(<option\b[^>]*?)\s+value=\"#[0-9a-fA-F]+\"")      # solo el value: un style="" de la opción sí se mira
THEME_COLOR = re.compile(r"<meta\b[^>]*name=\"theme-color\"[^>]*>|<script>(?:(?!</script>).)*theme-color(?:(?!</script>).)*</script>", re.I | re.S)


def _design():
    with open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8") as fh:
        return yaml.safe_load(fh.read().replace("\r\n", "\n").split("---\n", 2)[1])["colors"]


def _leer(ruta):
    with open(os.path.join(WEB, ruta), encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n")


def _archivos(extensiones):
    for base, _, nombres in os.walk(WEB):
        for n in sorted(nombres):
            if n.endswith(extensiones):
                yield os.path.relpath(os.path.join(base, n), WEB).replace(os.sep, "/")


def _fuentes(extensiones):
    """(nombre, texto) de cada archivo de web/ y de la plantilla de la licencia, que no está en web/."""
    for ruta in _archivos(extensiones):
        yield ruta, _leer(ruta)
    if ".html" in extensiones:
        yield "licencia.html (tools/build_site.py)", build_site.licencia_html("Texto de ejemplo.")


def _canal(valor):
    return valor.strip().split("/")[0].replace(",", " ").split()


def colores_de(nombre, texto):
    """Los colores de un fragmento, normalizados: los HEX en minúsculas, las funciones como rgba(r,g,b) y los
    nombres como "red" (el negro y el blanco, con o sin alfa, y transparent no cuentan: son sombras y velos)."""
    if nombre.endswith(".html") or nombre.startswith("licencia.html"):
        canvas = {_design()["canvas"].lower(), _design()["canvas-dark"].lower()}
        texto = OPCION.sub(r"\1", texto)
        for t in THEME_COLOR.findall(texto):
            resto = HEX.sub(lambda m: "" if m.group(0).lower() in canvas else m.group(0), t)
            texto = texto.replace(t, resto)
    encontrados = {m.group(0).lower() for m in HEX.finditer(texto)}
    encontrados |= {m.group(1).lower() for m in HEX_PEGADO.finditer(texto)}
    encontrados |= {"#" + m.group(1).lower() for m in HEX_URL.finditer(texto)}
    for m in FUNCION.finditer(texto):
        canales = _canal(m.group(1))[:3]
        if canales in (["0", "0", "0"], ["255", "255", "255"]):
            continue
        encontrados.add("%s(%s)" % (m.group(0).split("(")[0].lower(), ",".join(canales)))
    for m in FUNCION_OTRA.finditer(texto):
        encontrados.add("%s()" % (m.group(1) or m.group(2)).lower())
    valores = [re.sub(r"(?:var|url)\([^)]*\)", " ", m.group(1)) for m in PROPIEDAD_DE_COLOR.finditer(texto)]
    valores += [a or b for a, b in CADENA_DE_COLOR.findall(texto)]
    for v in valores:
        encontrados |= {w.lower() for w in re.findall(r"[A-Za-z]+", v) if w.lower() in NOMBRES}
    return encontrados


def analizar(nombre, texto):
    """(colores que no pueden estar, colores que sí están donde vale la excepción). Si el archivo tiene un ámbito,
    solo dentro de él valen las excepciones; el resto del archivo no puede tener ningún color."""
    if nombre not in AMBITO:
        presentes = colores_de(nombre, texto)
        return presentes - _permitidos(nombre), presentes
    dentro = "\n".join(m.group(0) for m in AMBITO[nombre].finditer(texto))
    fuera = AMBITO[nombre].sub("", texto)
    presentes = colores_de(nombre, dentro)
    return colores_de(nombre, fuera) | (presentes - _permitidos(nombre)), presentes


def _permitidos(nombre):
    if nombre not in EXCEPCIONES:
        return set()
    colores = EXCEPCIONES[nombre][0]
    if colores == "design":
        return {v.lower() for v in _design().values()}
    return set(colores.split())


@pytest.mark.spec("IDV-011")
def test_ningun_color_de_interfaz_fuera_de_tokens_css():
    """Cada color que aparece en web/ está en EXCEPCIONES, con su motivo. tokens.css es el único que los define."""
    sueltos = {}
    for nombre, texto in _fuentes((".css", ".html", ".js")):
        if nombre == "tokens.css":
            continue
        de_mas, _ = analizar(nombre, texto)
        if de_mas:
            sueltos[nombre] = sorted(de_mas)
    assert not sueltos, "colores fuera de tokens.css y de EXCEPCIONES (usar un token de DESIGN.md): %s" % sueltos


@pytest.mark.spec("IDV-011")
def test_cada_excepcion_de_color_existe_y_tiene_motivo():
    """Si una excepción ya no hace falta (se borró el color o el archivo), hay que sacarla de la lista."""
    fuentes = dict(_fuentes((".css", ".html", ".js")))
    sobran = {}
    for nombre, (colores, motivo) in EXCEPCIONES.items():
        assert len(motivo) >= 20, (nombre, "una excepción sin motivo no es una excepción")
        assert nombre in fuentes, "la excepción apunta a un archivo que no existe: %s" % nombre
        presentes = analizar(nombre, fuentes[nombre])[1]
        if colores == "design":
            assert presentes, (nombre, "no tiene ningún color: la excepción sobra")
            continue
        assert nombre not in AMBITO or presentes, (nombre, "el ámbito de la excepción ya no existe en el archivo")
        falta = set(colores.split()) - presentes
        if falta:
            sobran[nombre] = sorted(falta)
    assert not sobran, "excepciones que ya no existen en el archivo (borrarlas de EXCEPCIONES): %s" % sobran


@pytest.mark.spec("IDV-011")
def test_los_colores_de_design_md_solo_se_escriben_en_tokens_css():
    """tokens.css declara los --color-* y los --font-* (IDV-001) y los valores son los de DESIGN.md."""
    css = _leer("tokens.css")
    for nombre, valor in _design().items():
        assert valor.lower() in css.lower(), "tokens.css no tiene %s (%s)" % (nombre, valor)
    for nombre, texto in _fuentes((".css",)):
        if nombre != "tokens.css":
            assert not re.search(r"(?<![\w-])--(color|font)-[\w-]+\s*:", texto), "%s define un token" % nombre


def _fuentes_tailwind():
    """(nombre, texto) de la config, entrada y salida compilada (si existe) de Tailwind (D2)."""
    rutas = [
        ("tailwind.config.js", os.path.join(ROOT, "tailwind.config.js"), True),
        ("tools/tailwind/input.css", os.path.join(ROOT, "tools", "tailwind", "input.css"), True),
        ("_site/tailwind.css", os.path.join(ROOT, "_site", "tailwind.css"), False),
    ]
    for nombre, ruta, obligatoria in rutas:
        if obligatoria or os.path.isfile(ruta):
            with open(ruta, encoding="utf-8") as fh:
                yield nombre, fh.read().replace("\r\n", "\n")


@pytest.mark.spec("IDV-011", "IDV-001", "WEB-036")
def test_tailwind_sin_colores_ni_tokens_propios():
    """Ni tailwind.config.js, ni input.css ni _site/tailwind.css traen HEX, rgb() de color, oklch(),
    color(), --color-*:/--font-*:, @tailwind base ni CDN."""
    sueltos, tokens, cdn = {}, [], []
    for nombre, texto in _fuentes_tailwind():
        hallados = colores_de(nombre, texto)
        if hallados:
            sueltos[nombre] = sorted(hallados)
        if re.search(r"(?<![\w-])--(color|font)-[\w-]+\s*:", texto):
            tokens.append(nombre)
        if nombre.endswith(".css") and re.search(r"(?:https?:)?//|@import|cdn\.tailwindcss", texto, re.I):
            cdn.append(nombre)
        if nombre == "tools/tailwind/input.css":
            assert not re.search(r"@tailwind\s+base\b", texto), "input.css no debe incluir @tailwind base"
            assert re.search(r"@tailwind\s+components\b", texto), "falta @tailwind components"
            assert re.search(r"@tailwind\s+utilities\b", texto), "falta @tailwind utilities"
        if nombre == "tailwind.config.js":
            assert re.search(r'darkMode\s*:\s*\[\s*["\']selector["\']\s*,\s*[\'"]\[data-theme="dark"\][\'"]\s*\]', texto), \
                "darkMode debe usar data-theme=\"dark\""
            assert re.search(r"preflight\s*:\s*false", texto), "preflight debe estar desactivado"
            assert not re.search(r"\bextend\s*:", texto), "sobrescribir colors/borderRadius/fontFamily sin extend"
    assert not sueltos, "colores sueltos en archivos de Tailwind: %s" % sueltos
    assert not tokens, "tokens --color-*/--font-* redefinidos en Tailwind: %s" % tokens
    assert not cdn, "CDN, @import o URL absoluta en CSS de Tailwind: %s" % cdn


# ---------------------------------------------------------------------------------------------- TecnoBear
# también "Tecno Bear", "Tecno-Bear" y Tecno<b>Bear</b> (un nombre partido por un espacio o por una etiqueta)
TECNOBEAR = re.compile(r"tecno(?:\s|<[^>]*>|&nbsp;|&shy;|[-_.\u00ad\u200b])*bear", re.I)
# (patrón, archivos donde vale; None = en cualquiera). Todo lo demás es la marca vieja.
PERMITIDO = [
    # la cabecera de copyright: la primera línea de un .js, y nada más (no vale como texto de una página)
    (re.compile(r"\A// © 2026 TecnoBear — Yoel Almirón\. Todos los derechos reservados\."), None),
    (re.compile(r"youtube\.com/@TecnoBearARG(?![A-Za-z0-9_])", re.I), {"index.html", "herramientas.js", "shell.js"}),   # canal de YouTube (D1, S1)
    (re.compile(r"usuario: \"@TecnoBearARG\""), {"herramientas.js"}),    # el nombre de usuario que se muestra
    (re.compile(r"\"tecnobear\.cotizador\""), {"cotizador.js"}),   # clave de localStorage: renombrarla borra los precios de cada persona
]
TEXTOS = (".css", ".html", ".js", ".json", ".svg", ".txt", ".md", ".xml", ".webmanifest")


def sin_permitidos(nombre, texto):
    for patron, archivos in PERMITIDO:
        if archivos is None or os.path.basename(nombre) in archivos:
            texto = patron.sub("", texto)
    return texto


def restos_de_tecnobear(nombre, texto):
    resto = sin_permitidos(nombre, texto)
    return [resto[max(0, m.start() - 25):m.end() + 25].replace("\n", " ") for m in TECNOBEAR.finditer(resto)]


@pytest.mark.spec("IDV-012")
def test_tecnobear_solo_en_las_redes_la_clave_del_cotizador_y_el_copyright():
    """Ni en un texto, ni en un atributo, ni en un comentario, ni en un nombre de archivo de web/."""
    restos = {}
    for nombre, texto in _fuentes(TEXTOS):
        r = restos_de_tecnobear(nombre, texto)
        if r:
            restos[nombre] = r
    assert not restos, "TecnoBear fuera de las redes, la clave del cotizador y el copyright: %s" % restos
    nombres = [n for b, _, fs in os.walk(WEB) for n in fs + [os.path.basename(b)] if TECNOBEAR.search(n)]
    assert not nombres, "archivos con el nombre de la marca vieja: %s" % nombres


@pytest.mark.spec("IDV-012")
def test_lo_permitido_de_tecnobear_sigue_existiendo():
    """Los enlaces a las redes y la clave del cotizador no se tocan (D1): si desaparecen, falta una decisión del
    dueño. Y cada patrón permitido tiene que servir para algo, no ser una puerta abierta."""
    usado = [False] * len(PERMITIDO)
    for nombre, texto in _fuentes(TEXTOS):
        for i, (patron, archivos) in enumerate(PERMITIDO):
            if (archivos is None or os.path.basename(nombre) in archivos) and patron.search(texto):
                usado[i] = True
    assert all(usado), [PERMITIDO[i][0].pattern for i, u in enumerate(usado) if not u]


# ---------------------------------------------------------------------------------------------- limpieza
@pytest.mark.spec("IDV-012")
def test_no_quedan_los_logos_de_la_marca_vieja():
    """Los borró el PR 7: ninguna página, JS ni CSS los usa (buscado antes de borrar)."""
    viejos = ["assets/tecnobear.svg", "assets/icon.svg", "assets/marca/logo-tecnobear.svg",
              "assets/marca/logo-tecnobear-original.png"]
    assert [v for v in viejos if os.path.exists(os.path.join(WEB, v))] == []


@pytest.mark.spec("IDV-003")
def test_en_fonts_solo_quedan_las_tipografias_de_la_marca():
    """Plus Jakarta Sans y JetBrains Mono, con su licencia; Inter y Barlow Condensed se fueron con la marca vieja."""
    nombres = sorted(os.listdir(os.path.join(WEB, "fonts")))
    assert nombres == ["LICENSE-JetBrainsMono.txt", "LICENSE-PlusJakartaSans.txt",
                       "jetbrains-mono-latin-wght-normal.woff2", "plus-jakarta-sans-latin-wght-normal.woff2"], nombres
