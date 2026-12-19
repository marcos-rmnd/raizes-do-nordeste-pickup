import re
from pathlib import Path
import pytest
pytest.importorskip("playwright")

EVIDENCIAS = Path(__file__).resolve().parent / "evidencias"

TEXTOS = ["h1", "h2", "label", ".aviso", ".produto-nome", ".descricao", ".ultimas", ".item-linha", ".limite", ".total", ".opcao", "#confirmar", "#nome", "#telefone", ".observacao"]

PEGAR_CORES = """
seletor => [...document.querySelectorAll(seletor)].map(el => {
  let fundo = el;
  while (getComputedStyle(fundo).backgroundColor === "rgba(0, 0, 0, 0)") fundo = fundo.parentElement;
  return [getComputedStyle(el).color, getComputedStyle(fundo).backgroundColor];
})
"""

def luminancia(cor):
    canais = []
    for valor in re.findall(r"\d+", cor)[:3]:
        c = int(valor) / 255
        canais.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2]

def contraste(cor1, cor2):
    claro, escuro = sorted([luminancia(cor1), luminancia(cor2)], reverse=True)
    return (claro + 0.05) / (escuro + 0.05)

def test_contraste_minimo_wcag_aa(servidor, page):
    EVIDENCIAS.mkdir(exist_ok=True)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(servidor)
    page.select_option("#unidade", "1")
    page.wait_for_selector("button[data-produto='1']")
    page.click("button[data-produto='1']")
    page.fill("#telefone", "(81) 90000-0000")
    linhas = []
    menor = 21
    for seletor in TEXTOS:
        for cor, fundo in page.evaluate(PEGAR_CORES, seletor):
            razao = contraste(cor, fundo)
            menor = min(menor, razao)
            linhas.append(f"{razao:5.2f}:1  {seletor}  ({cor} sobre {fundo})")
    relatorio = ["Contraste de texto (WCAG 2.1 AA, mínimo 4,5:1)", f"Menor contraste: {menor:.2f}:1", ""] + linhas
    (EVIDENCIAS / "contraste_wcag.txt").write_text("\n".join(relatorio), encoding="utf-8")
    assert menor >= 4.5