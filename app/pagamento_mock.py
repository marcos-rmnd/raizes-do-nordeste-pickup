chamadas = 0
ultima_forma = None

def cobrar(valor, forma, cenario="APROVADO"):
    global chamadas, ultima_forma
    chamadas += 1
    ultima_forma = forma
    if cenario == "TIMEOUT":
        raise TimeoutError("O serviço de pagamento não respondeu em 5 s")
    if cenario == "RECUSADO":
        return "RECUSADO"
    return "APROVADO"