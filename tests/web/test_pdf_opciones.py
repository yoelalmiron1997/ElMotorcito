# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Opciones de la guía PDF: material por generador y la marca del usuario (IDV-019)."""
import re
import zlib

import pytest

from web_helpers import READY_MS, open_app

T = "[data-testid=%s]"
PAGINAS = [("banda.html", "__banda"), ("chapita.html", "__chapita"), ("mate.html", "__mate"),
           ("topper.html", "__topper"), ("sopa.html", "__sopa"), ("trofeo.html", "__trofeo"), ("macetas.html", "__eden")]


def textos_pdf(data):
    """Los textos del PDF (jsPDF comprime cada página con deflate)."""
    out = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        d = m.group(1)
        try:
            d = zlib.decompress(d)
        except zlib.error:
            pass
        out += [re.sub(r"\\(.)", r"\1", t) for t in re.findall(r"\(((?:[^()\\]|\\.)*)\) Tj", d.decode("latin-1"))]
    return "\n".join(out)


@pytest.mark.spec("IDV-019")
@pytest.mark.parametrize("path,st", PAGINAS, ids=[p for p, _ in PAGINAS])
def test_el_bloque_esta_arriba_del_boton(browser, base_url, path, st):
    page = open_app(browser, base_url, role="pro", path=path)
    caja = page.locator(T % "pdf-opciones")
    caja.wait_for()
    assert caja.is_visible()
    assert caja.bounding_box()["y"] < page.locator(T % "btn-pdf").bounding_box()["y"]
    opciones = page.eval_on_selector(T % "sel-material", "(s) => [...s.options].map((o) => o.value)")
    assert {"PLA", "PETG", "TPU", "PA", "ABS"} <= set(opciones) and page.locator(T % "sel-material").input_value() == "PLA"
    assert page.locator(T % "inp-marca-pdf").get_attribute("placeholder") == "Sin marca"
    for sel in ("sel-material", "inp-marca-pdf"):
        assert page.locator(T % sel).bounding_box()["height"] >= 44
    page.context.close()


@pytest.mark.spec("IDV-019")
def test_el_pdf_lleva_la_marca_y_el_material(browser, base_url):
    page = open_app(browser, base_url, role="pro", path="chapita.html")
    page.wait_for_function("window.__chapita && window.__chapita.builds >= 1 && !window.__chapita.busy", timeout=READY_MS)
    page.locator(T % "sel-material").select_option("TPU")
    page.locator(T % "inp-marca-pdf").fill("Taller Sofi")
    with page.expect_download(timeout=READY_MS) as dl:
        page.locator(T % "btn-pdf").click()
    txt = textos_pdf(open(dl.value.path(), "rb").read())
    assert "Taller Sofi" in txt and "TPU (flexible)" in txt and "IMPRIMIR EN TPU" in txt, txt[:600]
    assert "El Motorcito" not in txt
    # se recuerda: el material es de este generador, la marca es de todos
    page.reload()
    page.locator(T % "pdf-opciones").wait_for()
    assert page.locator(T % "sel-material").input_value() == "TPU"
    assert page.locator(T % "inp-marca-pdf").input_value() == "Taller Sofi"
    page.goto(base_url + "topper.html")
    page.locator(T % "pdf-opciones").wait_for()
    assert page.locator(T % "sel-material").input_value() == "PLA"
    assert page.locator(T % "inp-marca-pdf").input_value() == "Taller Sofi"
    # sin marca, el PDF sale sin marca
    page.wait_for_function("window.__topper && window.__topper.builds >= 1 && !window.__topper.busy", timeout=READY_MS)
    page.locator(T % "inp-marca-pdf").fill("")
    with page.expect_download(timeout=READY_MS) as dl:
        page.locator(T % "btn-pdf").click()
    txt = textos_pdf(open(dl.value.path(), "rb").read())
    assert "El Motorcito" not in txt and "Taller Sofi" not in txt and "IMPRIMIR EN PLA" in txt
    assert not page.console_errors, page.console_errors
    page.context.close()
