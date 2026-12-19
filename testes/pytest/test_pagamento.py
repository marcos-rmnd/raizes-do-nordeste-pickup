from app import pagamento_mock
from conftest import pedido_tapioca

def criar_pedido(cliente, **extra):
    dados = pedido_tapioca(2)
    dados.update(extra)
    return cliente.post("/pedidos", json=dados).json["id"]

def test_ct04_pagamento_aprovado(cliente):
    pedido_id = criar_pedido(cliente)
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX", "simular":"APROVADO"})
    assert resposta.status_code == 200
    assert resposta.json["status"] == "PAGO"
    assert len(resposta.json["codigo_retirada"]) == 6

def test_ct05_pagamento_recusado(cliente):
    pedido_id = criar_pedido(cliente)
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX", "simular":"RECUSADO"})
    assert resposta.status_code == 402
    assert resposta.json["erro"] == "Pagamento recusado. Tente outro meio."
    pedido = cliente.get(f"/pedidos/{pedido_id}").json
    assert pedido["status"] == "AGUARDANDO_PAGAMENTO"
    assert pedido["codigo_retirada"] is None

def test_ct05_tentar_de_novo_depois_de_recusado(cliente):
    pedido_id = criar_pedido(cliente)
    cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX", "simular":"RECUSADO"})
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX", "simular":"APROVADO"})
    assert resposta.json["status"] == "PAGO"

def test_ct06_servico_de_pagamento_sem_resposta(cliente):
    pedido_id = criar_pedido(cliente)
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX", "simular":"TIMEOUT"})
    assert resposta.status_code == 202
    assert resposta.json["status"] == "PAGAMENTO_EM_ANALISE"
    assert pagamento_mock.chamadas == 1
    nova_tentativa = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX", "simular":"APROVADO"})
    assert nova_tentativa.status_code == 409
    assert pagamento_mock.chamadas == 1
    assert cliente.get(f"/pedidos/{pedido_id}").json["status"] == "PAGAMENTO_EM_ANALISE"

def test_pagamento_com_mesma_chave_nao_cobra_duas_vezes(cliente):
    pedido_id = criar_pedido(cliente)
    cabecalho = {"Idempotency-Key": "pagamento-abc"}
    primeira = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"}, headers=cabecalho)
    segunda = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"}, headers=cabecalho)
    assert primeira.status_code == 200
    assert segunda.status_code == 200
    assert primeira.json["codigo_retirada"] == segunda.json["codigo_retirada"]
    assert pagamento_mock.chamadas == 1

def test_pedido_pago_nao_pode_ser_pago_de_novo(cliente):
    pedido_id = criar_pedido(cliente)
    cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"})
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"})
    assert resposta.status_code == 409
    assert pagamento_mock.chamadas == 1

def test_forma_de_pagamento_vai_para_o_mock(cliente, banco):
    pedido_id = criar_pedido(cliente)
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "CREDITO"})
    assert resposta.status_code == 200
    assert pagamento_mock.ultima_forma == "CREDITO"
    assert banco.execute("SELECT forma FROM pagamentos").fetchone()[0] == "CREDITO"

def test_forma_de_pagamento_invalida(cliente):
    pedido_id = criar_pedido(cliente)
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "BOLETO"})
    assert resposta.status_code == 422
    assert resposta.json["erro"] == "Forma de pagamento inválida."
    assert pagamento_mock.chamadas == 0

def test_pagamento_sem_forma(cliente):
    pedido_id = criar_pedido(cliente)
    assert cliente.post(f"/pedidos/{pedido_id}/pagamento", json={}).status_code == 422

def test_pagar_pedido_inexistente(cliente):
    assert cliente.post("/pedidos/999/pagamento", json={"forma": "PIX"}).status_code == 404

def test_ct12_sem_adesao_a_fidelidade(cliente):
    pedido_id = criar_pedido(cliente, canal="APP")
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"})
    assert resposta.json["status"] == "PAGO"
    assert resposta.json["fidelidade"] is False
    assert resposta.json["pontos"] == 0

def test_ct12_com_adesao_ganha_pontos(cliente):
    pedido_id = criar_pedido(cliente, canal="APP", fidelidade=True)
    resposta = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"})
    assert resposta.json["pontos"] == 24