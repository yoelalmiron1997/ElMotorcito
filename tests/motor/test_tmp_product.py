# -*- coding: utf-8 -*-


import pytest


@pytest.mark.spec("QA-005")
def test_tmp_lee_product_md():
    open("PRODUCT.md", encoding="utf-8").close()
