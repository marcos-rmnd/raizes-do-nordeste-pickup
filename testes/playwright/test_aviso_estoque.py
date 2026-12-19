import pytest
pytest.importorskip("playwright")

def test_aviso_de_estoque_no_cardapio_e_no_carrinho(servidor, page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(servidor)
    page.select_option("#unidade", "2")
    page.wait_for_selector("button[data-produto='3']")
    assert page.inner_text(".produto .ultimas") == "ÚLTIMA UNIDADE"
    assert page.locator(".limite").count() == 0
    page.click("button[data-produto='3']")
    assert page.inner_text(".limite") == "Máximo disponível nesta unidade: 1."
    assert page.is_disabled(".item .mais")

def test_sem_aviso_quando_tem_estoque(servidor, page):
    page.goto(servidor)
    page.select_option("#unidade", "1")
    page.wait_for_selector("button[data-produto='1']")
    page.click("button[data-produto='1']")
    assert page.locator(".ultimas").count() == 0
    assert page.locator(".limite").count() == 0