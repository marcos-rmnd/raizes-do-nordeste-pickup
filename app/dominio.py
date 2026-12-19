import random
import string
from datetime import timedelta

AGUARDANDO_PAGAMENTO = "AGUARDANDO_PAGAMENTO"
PAGO = "PAGO"
PAGAMENTO_EM_ANALISE = "PAGAMENTO_EM_ANALISE"
CANCELADO = "CANCELADO"
CANAIS = ["APP", "TOTEM", "BALCAO", "PICKUP", "WEB"]
FORMAS_PAGAMENTO = ["PIX", "CREDITO", "DEBITO"]
LIMITE_DESCONTO = 10
MINUTOS_RESERVA = 15
LIMITE_OBSERVACAO = 140

class ErroNegocio(Exception):
    def __init__(self, mensagem, status):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status

def validar_itens(itens):
    if not itens:
        raise ErroNegocio("O pedido precisa ter pelo menos um item.", 422)
    for item in itens:
        if "produto_id" not in item:
            raise ErroNegocio("Informe o produto.", 422)
        quantidade = item.get("quantidade")
        if not isinstance(quantidade, int) or quantidade <= 0:
            raise ErroNegocio("A quantidade deve ser maior que zero.", 422)
        observacao = item.get("observacao") or ""
        if not isinstance(observacao, str) or len(observacao) > LIMITE_OBSERVACAO:
            raise ErroNegocio("A observação pode ter no máximo 140 caracteres.", 422)

def validar_desconto(desconto, perfil):
    if not isinstance(desconto, int) or desconto < 0 or desconto > 100:
        raise ErroNegocio("Desconto inválido.", 422)
    if desconto > LIMITE_DESCONTO and perfil != "GERENTE":
        raise ErroNegocio("Desconto acima de 10% exige o gerente.", 403)

def validar_forma_pagamento(forma):
    if forma not in FORMAS_PAGAMENTO:
        raise ErroNegocio("Forma de pagamento inválida.", 422)

def produto_disponivel(produto, hoje):
    if not produto["ativo"]:
        return False
    if produto["inicio"] and hoje < produto["inicio"]:
        return False
    if produto["fim"] and hoje > produto["fim"]:
        return False
    return True

def calcular_total(subtotal, desconto):
    return round(subtotal * (100 - desconto) / 100, 2)

def calcular_pontos(total, aderiu_fidelidade):
    if not aderiu_fidelidade:
        return 0
    return int(total)

def reserva_vencida(criado_em, agora):
    return agora - criado_em > timedelta(minutes=MINUTOS_RESERVA)

def gerar_codigo_retirada():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))