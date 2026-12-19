from conftest import pedido_tapioca

def pedido_com_fidelidade(cliente):
    pedido = pedido_tapioca(1)
    pedido["fidelidade"] = True
    return cliente.post("/pedidos", json=pedido).json["id"]

def test_rf05_cancelar_fidelidade_a_qualquer_momento(cliente, banco):
    pedido_id = pedido_com_fidelidade(cliente)
    resposta = cliente.post("/fidelidade/cancelar", json={"telefone": "81 99999-8888"})
    assert resposta.status_code == 200
    assert resposta.json["pedidos_atualizados"] == 1
    pago = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"}).json
    assert pago["fidelidade"] is False
    assert pago["pontos"] == 0

def test_rf05_cancelamento_da_fidelidade_fica_na_auditoria_sem_telefone_completo(cliente, banco):
    pedido_com_fidelidade(cliente)
    cliente.post("/fidelidade/cancelar", json={"telefone": "(81) 99999-8888"})
    motivo = banco.execute("SELECT motivo FROM auditoria WHERE acao = 'FIDELIDADE_CANCELADA'").fetchone()[0]
    assert motivo == "Telefone (**) *****-8888"

def test_rf05_cancelar_fidelidade_sem_telefone(cliente):
    resposta = cliente.post("/fidelidade/cancelar", json={})
    assert resposta.status_code == 422
    assert resposta.json["erro"] == "Informe o telefone usado nos pedidos."
