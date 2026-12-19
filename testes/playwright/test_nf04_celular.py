from pathlib import Path
import pytest
pytest.importorskip("playwright")

EVIDENCIAS = Path(__file__).resolve().parent / "evidencias"

def test_nf04_fluxo_completo_no_celular(servidor, page):
    EVIDENCIAS.mkdir(exist_ok=True)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(servidor)

    # no celular, a lista de unidades precisa de 2 toques: abrir e escolher
    page.select_option("#unidade", "1")
    toques_cardapio = 2
    page.wait_for_selector("button[data-produto='1']")
    page.click("button[data-produto='1']")
    toques_cardapio += 1
    page.screenshot(path=str(EVIDENCIAS / "nf04_carrinho_390px.png"), full_page=True)
    toques_carrinho = 0
    page.click("#telefone")
    toques_carrinho += 1
    numeros = "81900000000"
    page.keyboard.type(numeros)
    page.click("#confirmar")
    toques_carrinho += 1
    page.wait_for_selector("#resultado:not(.escondido)")
    page.screenshot(path=str(EVIDENCIAS / "nf04_confirmacao_390px.png"), full_page=True)
    print(f"Do carrinho até a confirmação: {toques_carrinho} toques, mais {len(numeros)} números digitados")
    print(f"Fluxo completo, da escolha da unidade: {toques_cardapio + toques_carrinho} toques")
    assert toques_cardapio + toques_carrinho <= 5
    assert page.input_value("#telefone") == "(81) 90000-0000"
    assert page.inner_text("#titulo-resultado") == "PAGAMENTO APROVADO"
    assert page.inner_text("#resumo") == "Pix • R$ 12,00"
    assert len(page.inner_text("#codigo")) == 6
    assert not page.is_checked("#fidelidade")

@pytest.mark.parametrize("largura", [360, 390, 768, 1280])
def test_nf04_layout_sem_quebra(servidor, page, largura):
    EVIDENCIAS.mkdir(exist_ok=True)
    page.set_viewport_size({"width": largura, "height": 800})
    page.goto(servidor)
    page.select_option("#unidade", "1")
    page.wait_for_selector("button[data-produto='1']")
    sobra_horizontal = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    page.screenshot(path=str(EVIDENCIAS / f"nf04_tela_{largura}px.png"), full_page=True)
    assert not sobra_horizontal