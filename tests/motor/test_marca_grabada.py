# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""La marca grabada es El Motorcito (MAR-004)."""
import pytest

import eden_core
import eden_web
import mate_core
import mate_web


@pytest.mark.spec("MAR-004")
def test_la_marca_de_la_casa_es_el_motorcito():
    assert eden_core.MARCA_CASA == "El Motorcito"
    assert mate_core.MARCA_DEFECTO == "El Motorcito"
    assert eden_web.info()["brand"] == "El Motorcito"
    s = mate_web.build({})
    s = s.get("summary", s)
    assert s["valid"] and s["marca"]["texto"] == "El Motorcito"


@pytest.mark.spec("MAR-004")
@pytest.mark.parametrize("size", ["S", "M"])
@pytest.mark.parametrize("mode", ["saucer", "screw_dish_sw"])
def test_macetas_chicas_igual_llevan_la_marca(size, mode):
    s = eden_web.build({"size": size, "mode": mode})
    s = s.get("summary", s)
    assert s["valid"]
    assert s["brand"]["pieces"]["MACETA"] is not None, s["brand"]
    assert s["sku"].startswith("Eden3D-")                     # el SKU conserva su prefijo (issue #73)
