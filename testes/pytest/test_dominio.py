from datetime import datetime, timedelta
import pytest
from app import dominio
from app.dominio import ErroNegocio

def test_itens_vazios():
    with pytest.raises(ErroNegocio):
        dominio.validar_itens([])

def test_quantidade_negativa():
    with pytest.raises(ErroNegocio) as erro:
        dominio.validar_itens([{"produto_id": 1, "quantidade": -1}])
    assert erro.value.status == 422

def test_quantidade_texto():
    with pytest.raises(ErroNegocio):
        dominio.validar_itens([{"produto_id": 1, "quantidade": "2"}])

def test_desconto_ate_10_atendente():
    dominio.validar_desconto(10, "ATENDENTE")

def test_desconto_11_atendente():
    with pytest.raises(ErroNegocio) as erro:
        dominio.validar_desconto(11, "ATENDENTE")
    assert erro.value.status == 403

def test_desconto_gerente():
    dominio.validar_desconto(30, "GERENTE")

def test_desconto_invalido():
    with pytest.raises(ErroNegocio):
        dominio.validar_desconto(150, "GERENTE")

def test_calcular_total():
    assert dominio.calcular_total(100, 10) == 90

def test_pontos_sem_adesao():
    assert dominio.calcular_pontos(50, False) == 0

def test_pontos_com_adesao():
    assert dominio.calcular_pontos(50.9, True) == 50

def test_produto_sazonal_fora_do_periodo():
    produto = {"ativo": 1, "inicio": "2026-06-01", "fim": "2026-06-30"}
    assert not dominio.produto_disponivel(produto, "2026-07-10")
    assert dominio.produto_disponivel(produto, "2026-06-15")

def test_produto_inativo():
    assert not dominio.produto_disponivel({"ativo": 0, "inicio": None, "fim": None}, "2026-01-01")

def test_rn01_reserva_vence_em_15_minutos():
    criado = datetime(2026, 1, 1, 8, 0)
    assert not dominio.reserva_vencida(criado, criado + timedelta(minutes=15))
    assert dominio.reserva_vencida(criado, criado + timedelta(minutes=16))

def test_codigo_retirada():
    codigo = dominio.gerar_codigo_retirada()
    assert len(codigo) == 6
    assert codigo.isalnum()
