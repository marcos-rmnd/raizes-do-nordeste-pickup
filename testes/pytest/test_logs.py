from app.mascaramento import mascarar

def test_nf03_logs_sem_dados_pessoais(app, cliente):
    pedido = {
        "canal": "PICKUP",
        "unidade_id": 1,
        "telefone": "(81) 99999-8888",
        "cpf": "123.456.789-09",
        "email": "maria.silva@email.com",
        "itens": [{"produto_id": 1, "quantidade": 1}],
    }
    resposta = cliente.post("/pedidos", json=pedido, headers={"X-Request-ID": "teste-nf03"})
    assert resposta.headers["X-Request-ID"] == "teste-nf03"
    with open(app.config["LOG_ARQUIVO"], encoding="utf-8") as arquivo:
        log = arquivo.read()
    assert "teste-nf03" in log
    assert "123.456.789-09" not in log
    assert "maria.silva@email.com" not in log
    assert "99999-8888" not in log

def test_nf03_dados_digitados_no_nome_e_na_observacao(app, cliente):
    pedido = {
        "canal": "PICKUP",
        "unidade_id": 1,
        "nome_chamada": "Maria maria.silva@email.com",
        "telefone": "(81) 99999-8888",
        "itens": [{"produto_id": 1, "quantidade": 1, "observacao": "CPF na nota: 123.456.789-09"}],
    }
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 201
    with open(app.config["LOG_ARQUIVO"], encoding="utf-8") as arquivo:
        log = arquivo.read()
    assert "CPF na nota: ***.***.***-**" in log
    assert "m***@email.com" in log
    assert "123.456.789-09" not in log
    assert "maria.silva@email.com" not in log

def test_aviso_de_pedido_pago_com_telefone_mascarado(app, cliente):
    pedido = {
        "canal": "PICKUP",
        "unidade_id": 1,
        "telefone": "(81) 99999-8888",
        "itens": [{"produto_id": 1, "quantidade": 1}],
    }
    pedido_id = cliente.post("/pedidos", json=pedido).json["id"]
    pago = cliente.post(f"/pedidos/{pedido_id}/pagamento", json={"forma": "PIX"}).json
    with open(app.config["LOG_ARQUIVO"], encoding="utf-8") as arquivo:
        log = arquivo.read()
    assert f"AVISO para (**) *****-8888: Pedido {pedido_id} pago. Código de retirada: {pago['codigo_retirada']}" in log
    assert "99999-8888" not in log

def test_rq08_toda_resposta_tem_request_id(cliente):
    respostas = [
        cliente.get("/unidades/1/cardapio"),
        cliente.post("/pedidos", json={}),
        cliente.get("/pedidos/999"),
        cliente.post("/login", json={}),
    ]
    for resposta in respostas:
        assert resposta.headers.get("X-Request-ID")

def test_nf03_cabecalhos_de_seguranca(cliente):
    resposta = cliente.get("/")
    assert "default-src 'self'" in resposta.headers["Content-Security-Policy"]
    assert resposta.headers["X-Frame-Options"] == "DENY"
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"

def test_mascarar_cpf():
    assert mascarar("cpf 12345678909") == "cpf ***.***.***-**"

def test_mascarar_email():
    assert mascarar("joao@gmail.com") == "j***@gmail.com"

def test_mascarar_telefone():
    assert mascarar("81 98888-7777") == "(**) *****-7777"
