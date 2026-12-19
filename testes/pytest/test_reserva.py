from datetime import datetime, timedelta
from app import servicos
from app.banco import conectar
from conftest import pedido_tapioca

def test_rn01_reserva_vencida_devolve_estoque(app, cliente, banco):
    cliente.post("/pedidos", json=pedido_tapioca(3))
    assert banco.execute("SELECT estoque FROM produtos WHERE id = 1").fetchone()[0] == 12
    with app.app_context():
        servicos.liberar_reservas_vencidas(conectar(), datetime.now() + timedelta(minutes=16))
    assert banco.execute("SELECT estoque FROM produtos WHERE id = 1").fetchone()[0] == 15
    assert banco.execute("SELECT status FROM pedidos").fetchone()[0] == "CANCELADO"

def test_rf06_cancelamento_registrado_na_auditoria(app, cliente, banco):
    pedido_id = cliente.post("/pedidos", json=pedido_tapioca(1)).json["id"]
    with app.app_context():
        servicos.liberar_reservas_vencidas(conectar(), datetime.now() + timedelta(minutes=16))
    auditoria = banco.execute("SELECT usuario, acao, motivo FROM auditoria WHERE acao = 'CANCELAMENTO'").fetchone()
    assert auditoria["usuario"] == "SISTEMA"
    assert auditoria["motivo"] == f"Pedido {pedido_id} cancelado: reserva vencida"