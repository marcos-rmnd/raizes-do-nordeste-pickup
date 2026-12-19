import jwt
from flask import Blueprint, current_app, request
from app import servicos
from app.banco import conectar

bp = Blueprint("api", __name__)

def usuario_logado():
    cabecalho = request.headers.get("Authorization", "")
    if not cabecalho.startswith("Bearer "):
        return None
    try:
        return jwt.decode(cabecalho[7:], current_app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None

@bp.get("/")
def inicio():
    return current_app.send_static_file("index.html")

@bp.get("/unidades/<int:unidade_id>/cardapio")
def cardapio(unidade_id):
    return {"produtos": servicos.listar_cardapio(conectar(), unidade_id)}

@bp.post("/pedidos")
def criar_pedido():
    dados = request.get_json(silent=True) or {}
    chave = request.headers.get("Idempotency-Key")
    pedido, status = servicos.criar_pedido(conectar(), dados, usuario_logado(), chave)
    return pedido, status

@bp.get("/pedidos/<int:pedido_id>")
def ver_pedido(pedido_id):
    return servicos.buscar_pedido(conectar(), pedido_id)

@bp.post("/pedidos/<int:pedido_id>/pagamento")
def pagar(pedido_id):
    dados = request.get_json(silent=True) or {}
    forma = dados.get("forma")
    cenario = dados.get("simular", "APROVADO")
    chave = request.headers.get("Idempotency-Key")
    pedido, status = servicos.pagar_pedido(conectar(), pedido_id, forma, cenario, chave)
    if status == 202:
        pedido["mensagem"] = "Pagamento em análise. Você não será cobrado de novo."
    return pedido, status

@bp.post("/fidelidade/cancelar")
def cancelar_fidelidade():
    dados = request.get_json(silent=True) or {}
    total = servicos.cancelar_fidelidade(conectar(), dados.get("telefone"))
    return {"mensagem": "Participação no programa de fidelidade cancelada.", "pedidos_atualizados": total}

@bp.post("/login")
def login():
    dados = request.get_json(silent=True) or {}
    token = servicos.fazer_login(conectar(), dados.get("login"), dados.get("senha"), current_app.config["SECRET_KEY"])
    return {"token": token}