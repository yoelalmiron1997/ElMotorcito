# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Los PDF usan los colores de la marca (IDV-010, diseño 044 parte 3.4) y llevan la marca de quien los
arma, no la de El Motorcito, con el material elegido (IDV-019).
Se arman de verdad con server/pdf.mjs (el mismo código que corre en el navegador) y se lee lo que
quedó escrito: los textos, dónde va cada uno, su color y los rellenos y trazos. Hace falta Node y
`npm ci`: sin Node el test se saltea, salvo en CI (variable CI), donde falla."""
import base64
import functools
import io
import json
import os
import re
import shutil
import subprocess
import zlib

import pytest
import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
PDF_MJS = os.path.join(ROOT, "server", "pdf.mjs")
SKU = "Eden3D-ñandú-001"
MARCA = "Taller Ñandú"          # la marca de agua de quien manda el PDF a su cliente
ANIO = __import__("datetime").date.today().year
MM = 72 / 25.4          # puntos por milímetro

# Cada color del PDF es el de DESIGN.md (tema claro: el papel es blanco) para este uso.
# acento es primary-pressed: no pasa AA sobre blanco y por eso solo va sobre tinta.
DE_DESIGN = {"tinta": "text", "gris": "text-muted", "azul": "primary-text", "linea": "border",
             "claro": "panel", "acento": "primary-pressed"}


def _foto():
    """Un JPEG chico, como el que manda la página (data URI), con un fondo que no es el del papel."""
    im = Image.new("RGB", (16, 10), (217, 160, 102))
    im.paste((107, 142, 78), (4, 2, 12, 8))
    b = io.BytesIO()
    im.save(b, "JPEG")
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


GUIA = {"tipo": "guia", "datos": {
    "summary": {"sku": SKU, "bbox_mm": [112, 112, 130], "soil_ml": 640, "drain_holes": 4, "pot_g": 98.4,
                "assembly": {"water_reservoir_ml": 310, "water_min_wet_ml": 120, "thread_turns": 3}},
    "plantas": [{"nombre": "Suculenta ñoña", "cientifico": "Echeveria elegans", "resumen": "Roseta compacta.",
                 "luz": "Sol directo.", "riego": {"primavera_verano": "Cada 10 días.", "otono_invierno": "Cada 3 semanas."},
                 "autorriego": {"consejo": "Cargá poco."}, "sustrato": "Drenante.",
                 "temperatura": {"min": 5, "max": 35, "nota": "No tolera heladas."}, "fertilizante": "Cada mes.",
                 "mascotas": {"toxica": False, "detalle": "No es tóxica."},
                 "senales": [{"sintoma": "Hojas blandas", "causa": "exceso de agua", "solucion": "Dejá secar"}]}],
    "compat": [], "cobertura": {"nombre": "Piedritas blancas", "descripcion": "Cubre la tierra."},
    "selfWatering": True, "layers": {"maceta": 420, "plato": 90}, "fecha": "13/12/2026", "photo": _foto()},
    "marca": MARCA}
CHAPITA = {"tipo": "consideraciones", "herramienta": "chapita", "foto": _foto(), "marca": MARCA, "summary": {
    "sku": SKU, "nombre": "Ñoquis", "linea2": "Añejo", "forma": "hueso", "medidas_mm": [40, 28, 3],
    "texto": "relieve", "relieve_mm": 1, "letra_mm": 9, "agujero_mm": 4, "capa_color_mm": 0, "cambio_mm": 2}}
# Con foto, el título "Armado" caía solo al pie de la página 1 (la lista seguía en la 2).
TROFEO = {"tipo": "consideraciones", "herramienta": "trofeo", "foto": _foto(), "marca": MARCA, "summary": {
    "sku": SKU, "linea1": "CAMPEONES", "linea2": "Liga ñandú 2026", "figura": "numero", "caracter": "1",
    "texto_figura": "", "medidas_mm": [120, 90, 150], "figura_pieza_mm": [100, 80, 150],
    "figura_mm": [100, 80, 6], "base_mm": [120, 60, 20], "base": "redonda", "espiga_mm": [10, 6],
    "ranura_mm": [10.4, 6.4, 8], "colores": "dos", "cambio_mm": 4}}
PEDIDOS = {"guia": GUIA, "chapita": CHAPITA, "trofeo": TROFEO}
ESPERADO = {"guia": "Suculenta ñoña", "chapita": "Ñoquis", "trofeo": "Liga ñandú 2026"}


def _con_sku(pedido, sku):
    p = json.loads(json.dumps(pedido))
    (p["datos"]["summary"] if p["tipo"] == "guia" else p["summary"])["sku"] = sku
    return p


def _hex_a_rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _pdf_marca():
    """PDF_MARCA de web/guia.js, leído del código (no hace falta Node)."""
    src = open(os.path.join(WEB, "guia.js"), encoding="utf-8").read()
    bloque = re.search(r"export const PDF_MARCA = \{(.*?)\};", src, re.S)
    assert bloque, "web/guia.js no exporta PDF_MARCA"
    return {k: [int(n) for n in v.split(",")]
            for k, v in re.findall(r"(\w+): \[([\d, ]+)\]", bloque.group(1))}


def _luminancia(rgb):
    c = [(v / 255) / 12.92 if v / 255 <= 0.03928 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contraste(a, b):
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _hay_node():
    if shutil.which("node"):
        return
    if os.environ.get("CI"):
        pytest.fail("en CI tiene que haber Node para armar los PDF")
    pytest.skip("sin Node no se puede armar el PDF")


@functools.lru_cache(maxsize=None)
def _armar(pedido_json):
    """Arma el PDF con server/pdf.mjs. Devuelve (páginas, completo): el contenido de cada página ya
    descomprimido (latin-1) y todo junto."""
    _hay_node()
    r = subprocess.run(["node", PDF_MJS], input=pedido_json.encode("utf-8"), capture_output=True, timeout=120)
    assert r.returncode == 0 and r.stdout.startswith(b"%PDF"), r.stderr.decode("utf-8", "replace")[-800:]
    paginas = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", r.stdout, re.S):
        datos = m.group(1)
        try:
            datos = zlib.decompress(datos)
        except zlib.error:
            pass
        t = datos.decode("latin-1")
        if "BT" in t:                      # las imágenes también son streams: no tienen texto
            paginas.append(t)
    return paginas, "\n".join(paginas)


def _pdf(nombre):
    return _armar(json.dumps(PEDIDOS[nombre], sort_keys=True))


def _bloques(pagina):
    """Cada texto de la página: (tamaño, fuente, x pt, y pt, texto, color de relleno al escribirlo).
    El PDF guarda WinAnsi (cp1252): la raya larga es 0x97."""
    color = (0, 0, 0)
    salida = []
    for m in re.finditer(r"^(?:([\d.]+) ([\d.]+) ([\d.]+) rg|([\d.]+) g|BT\n(.*?)\nET)$", pagina, re.S | re.M):
        if m.group(1):
            color = tuple(round(float(v) * 255) for v in m.group(1, 2, 3))
        elif m.group(4):
            color = (round(float(m.group(4)) * 255),) * 3
        else:
            b = m.group(5)
            tf = re.search(r"/(F\d) ([\d.]+) Tf", b)
            td = re.search(r"([\d.]+) ([\d.]+) Td", b)
            tj = re.search(r"\(((?:[^()\\]|\\.)*)\) Tj", b)
            if not (tf and td and tj):
                continue
            t = re.sub(r"\\([0-7]{1,3})", lambda x: chr(int(x.group(1), 8)), tj.group(1))
            t = re.sub(r"\\(.)", r"\1", t).encode("latin-1").decode("cp1252", "replace")
            c = re.search(r"^([\d.]+) ([\d.]+) ([\d.]+) rg$", b, re.M)
            g = re.search(r"^([\d.]+) g$", b, re.M)
            if c:
                color = tuple(round(float(v) * 255) for v in c.groups())
            elif g:
                color = (round(float(g.group(1)) * 255),) * 3
            salida.append((float(tf.group(2)), tf.group(1), float(td.group(1)), float(td.group(2)), t, color))
    return salida


def _textos(contenido):
    return [t for p in contenido for *_, t, _ in _bloques(p)]


def _anchos(textos, tamano):
    """Ancho real (mm) de cada texto en Helvetica normal, medido con el mismo jsPDF que arma el PDF."""
    codigo = ('const {jsPDF}=require("jspdf");const d=new jsPDF({unit:"mm"});d.setFont("helvetica","normal");'
              'd.setFontSize(%s);const t=JSON.parse(require("fs").readFileSync(0,"utf8"));'
              'console.log(JSON.stringify(t.map((s)=>d.getTextWidth(s))))' % tamano)
    r = subprocess.run(["node", "-e", codigo], input=json.dumps(textos).encode("utf-8"), capture_output=True,
                       timeout=60, cwd=ROOT)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")[-500:]
    return json.loads(r.stdout)


def _cerca(a, b, tol=2):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def _es(color, rgb):
    return _cerca(color, rgb)


@pytest.mark.spec("IDV-010")
def test_pdf_marca_es_el_tema_claro_de_design():
    """PDF_MARCA repite, uso por uso, los colores de DESIGN.md; el texto pasa AA sobre el papel
    blanco y el acento, sobre la tinta."""
    texto = open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8").read().replace("\r\n", "\n")
    colors = yaml.safe_load(texto.split("---\n", 2)[1])["colors"]
    marca = _pdf_marca()
    assert set(marca) == set(DE_DESIGN)
    for uso, clave in DE_DESIGN.items():
        assert marca[uso] == _hex_a_rgb(colors[clave]), "%s deberia ser %s de DESIGN.md" % (uso, clave)
    for uso in ("tinta", "gris", "azul"):
        assert _contraste(marca[uso], marca["claro"]) >= 4.5, "%s sobre el papel no pasa AA" % uso
    assert _contraste(marca["acento"], marca["tinta"]) >= 4.5


@pytest.mark.spec("IDV-010")
def test_los_colores_se_escriben_una_sola_vez_en_guia_js():
    """Ningún color del PDF queda escrito como número suelto: todos salen de PDF_MARCA, que
    comparten el navegador y el servidor (server/pdf.mjs importa los mismos archivos)."""
    sueltos = []
    for archivo in ("guia.js", "guia-impresion.js"):
        src = open(os.path.join(WEB, archivo), encoding="utf-8").read()
        for n, linea in enumerate(src.splitlines(), 1):
            if re.search(r"set(?:Text|Fill|Draw)Color\(\s*\d", linea):
                sueltos.append("%s:%d %s" % (archivo, n, linea.strip()))
    assert not sueltos, sueltos
    assert "./guia.js" in open(os.path.join(WEB, "guia-impresion.js"), encoding="utf-8").read()
    mjs = open(PDF_MJS, encoding="utf-8").read()
    assert 'mod("guia.js")' in mjs and 'mod("guia-impresion.js")' in mjs


@pytest.mark.spec("IDV-010", "IDV-019")
@pytest.mark.parametrize("nombre", sorted(PEDIDOS))
def test_el_pdf_lleva_la_marca_del_usuario(nombre):
    """El encabezado y el pie llevan la marca de quien arma el PDF, no El Motorcito; ni TecnoBear ni
    Eden3D (salvo el SKU, que es el código de la pieza); los acentos y la eñe salen bien."""
    textos = _textos(_pdf(nombre)[0])
    todo = "\n".join(textos)
    if nombre == "guia":
        assert MARCA + " · Guía de uso" in textos
    else:
        assert MARCA in textos                          # arriba a la derecha, en la banda
    pies = [t for t in textos if "©" in t]
    assert pies and all(t.startswith("%s · %s · © %d %s" % (MARCA, SKU, ANIO, MARCA)) for t in pies), pies
    assert "el motorcito" not in todo.lower() and "tecnobear" not in todo.lower()
    assert "Eden3D" not in todo.replace(SKU, "")
    assert SKU in todo and ESPERADO[nombre] in todo


@pytest.mark.spec("IDV-019")
@pytest.mark.parametrize("nombre", sorted(PEDIDOS))
def test_sin_marca_el_pdf_sale_sin_marca(nombre):
    p = json.loads(json.dumps(PEDIDOS[nombre]))
    p.pop("marca", None)
    textos = _textos(_armar(json.dumps(p, sort_keys=True))[0])
    todo = "\n".join(textos)
    assert "el motorcito" not in todo.lower() and "©" not in todo
    if nombre == "guia":
        assert "Guía de uso" in textos
    assert SKU in textos                               # el pie es sólo el SKU


@pytest.mark.spec("IDV-019")
@pytest.mark.parametrize("nombre,material,esperado", [("chapita", "PA", "Nylon (PA)"), ("trofeo", "TPU", "TPU (flexible)"),
                                                      ("guia", "PETG", "PETG")])
def test_el_material_elegido_va_al_pdf(nombre, material, esperado):
    p = dict(json.loads(json.dumps(PEDIDOS[nombre])), material=material)
    textos = _textos(_armar(json.dumps(p, sort_keys=True))[0])
    todo = "\n".join(textos)
    assert esperado in todo
    if nombre == "guia":
        assert "Cuidado de la maceta (%s)" % esperado in textos and "boquilla" in todo
    else:
        assert "IMPRIMIR EN " + esperado.upper() in textos and "Boquilla" in todo
    # sin material elegido es PLA
    base = _textos(_pdf(nombre)[0])
    assert ("Cuidado de la maceta (PLA)" if nombre == "guia" else "IMPRIMIR EN PLA") in base


@pytest.mark.spec("IDV-010")
@pytest.mark.parametrize("nombre", sorted(PEDIDOS))
def test_el_pdf_usa_cada_color_donde_va(nombre):
    """Dónde va cada color: sobre la banda, texto claro o celeste; sobre el papel, tinta, gris o azul
    (el blanco solo en el número de los círculos); rellenos de tinta solo en la banda, de celeste solo
    en su franja; todo trazo es de línea. Con foto hay marco, y los seis colores están."""
    marca = {k: tuple(v) for k, v in _pdf_marca().items()}
    paginas = _pdf(nombre)[0]
    errores, usados, marcos = [], [], 0
    for i, pagina in enumerate(paginas, 1):
        for tam, _, _, y, t, color in _bloques(pagina):
            usados.append(color)
            en_banda = i == 1 and y > 757      # la banda es solo de la primera página
            if en_banda:
                if not (_es(color, marca["claro"]) or _es(color, marca["acento"])):
                    errores.append("p%d banda: %r en %s" % (i, t, color))
            elif _es(color, marca["claro"]):
                if not re.fullmatch(r"\d{1,2}", t):
                    errores.append("p%d papel: %r en blanco" % (i, t))
            elif not any(_es(color, marca[k]) for k in ("tinta", "gris", "azul")):
                errores.append("p%d papel: %r en %s" % (i, t, color))
        fill, stroke, ultimo_re = (0, 0, 0), (0, 0, 0), None
        for linea in pagina.splitlines():
            m = re.fullmatch(r"([\d.]+) ([\d.]+) ([\d.]+) (rg|RG)", linea)
            g = re.fullmatch(r"([\d.]+) (g|G)", linea)
            if m or g:
                c = tuple(round(float(v) * 255) for v in (m.groups()[:3] if m else (g.group(1),) * 3))
                if (m and m.group(4) == "rg") or (g and g.group(2) == "g"):
                    fill = c
                else:
                    stroke = c
                continue
            r = re.fullmatch(r"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) re", linea)
            if r:
                ultimo_re = tuple(float(v) for v in r.groups())
                continue
            if linea == "f":
                usados.append(fill)
                if _es(fill, marca["tinta"]):
                    if not (ultimo_re and ultimo_re[1] > 740):
                        errores.append("p%d relleno de tinta fuera de la banda %s" % (i, ultimo_re))
                elif _es(fill, marca["acento"]):
                    if not (ultimo_re and 740 < ultimo_re[1] < 760):
                        errores.append("p%d relleno celeste fuera de la franja %s" % (i, ultimo_re))
                elif not _es(fill, marca["azul"]):
                    errores.append("p%d relleno de %s" % (i, fill))
            elif linea == "S":
                usados.append(stroke)
                if not _es(stroke, marca["linea"]):
                    errores.append("p%d trazo de %s" % (i, stroke))
                if ultimo_re:
                    marcos += 1
            if linea in ("f", "S", "n"):
                ultimo_re = None if linea != "S" or ultimo_re is None else ultimo_re
    assert not errores, errores
    assert marcos >= 1, "no se dibujó el marco de la foto"
    for uso, rgb in marca.items():
        assert any(_es(c, rgb) for c in usados), "el PDF no usa %s %s" % (uso, rgb)


# SKU que salen de ajustar el patrón de las macetas (tres ajustes), un nombre largo de topper y uno
# que no entra ni sacando la repetición ("El Motorcito"): va en dos renglones.
LARGOS = ["Eden3D-ROMBO-S-AUTORRIEGO-HOJAS-A12N24D055", "Topper-FELIZ-CUMPLEANOS-MAXIMILIANO-MUNOZ-GOMEZ",
          "Topper-FELIZ-CUMPLEANOS-MAXIMILIANO-MUNOZ-GOMEZ-Y-FAMILIA-DE-LA-PLATA-BUENOS-AIRES"]


@pytest.mark.spec("IDV-010")
@pytest.mark.parametrize("sku", LARGOS)
@pytest.mark.parametrize("nombre", ["guia", "chapita", "trofeo"])
def test_el_pie_entra_antes_del_numero_de_pagina(nombre, sku):
    """En cada página hay un pie, con el SKU y el copyright enteros, que entra en el ancho libre antes
    del número de página (medido con jsPDF) y no pisa el contenido."""
    paginas, _ = _armar(json.dumps(_con_sku(PEDIDOS[nombre], sku), sort_keys=True))
    for i, pagina in enumerate(paginas, 1):
        bl = _bloques(pagina)
        pie = [b for b in bl if b[0] == 8 and b[3] < 70]
        numero = [b for b in pie if b[4] == str(i)]
        renglones = [b for b in pie if b[4] != str(i)]
        assert len(numero) == 1 and renglones, "p%d: pie o número de página" % i
        assert sum("©" in b[4] for b in renglones) == 1, "p%d: un pie por página" % i
        assert all(b[1] == "F1" for b in pie), "p%d: el pie va en letra normal" % i
        anchos = _anchos([b[4] for b in renglones], 8)
        for b, w in zip(renglones, anchos):
            assert (b[2] + w * MM) / MM <= numero[0][2] / MM - 1, "p%d: %r pisa el número" % (i, b[4])
        arriba = max(b[3] for b in pie)
        pisados = [b[4] for b in bl if b[0] != 8 and b[3] < arriba + 8]
        assert not pisados, "p%d: el pie pisa %s" % (i, pisados)
    pie_texto = " ".join(b[4] for p in paginas[:1] for b in _bloques(p) if b[0] == 8 and b[3] < 70)
    assert sku in pie_texto.replace("  ", " ") or sku in "".join(
        b[4] for b in _bloques(paginas[0]) if b[0] == 8 and b[3] < 70), "el SKU se cortó"
    assert "© %d %s" % (ANIO, MARCA) in pie_texto


@pytest.mark.spec("IDV-010")
@pytest.mark.parametrize("nombre", sorted(PEDIDOS))
def test_un_titulo_nunca_queda_solo_al_pie(nombre):
    """El último texto de cada página, sin contar el pie, no es un título (letra en negrita de 12,5 o
    13 pt): su primer renglón va en la misma página."""
    paginas = _pdf(nombre)[0]
    assert len(paginas) >= 1
    for i, pagina in enumerate(paginas[:-1], 1):
        cuerpo = [b for b in _bloques(pagina) if b[0] != 8]
        ultimo = min(cuerpo, key=lambda b: b[3])
        assert ultimo[0] not in (12.5, 13), "p%d termina en el título %r" % (i, ultimo[4])
