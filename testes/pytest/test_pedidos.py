import threading
from conftest import estoque, pedido_tapioca, token

def test_ct01_criar_pedido_pickup(cliente):
    assert estoque(cliente, 1, "Tapioca de queijo com carne seca") == 15
    resposta = cliente.post("/pedidos", json=pedido_tapioca(2))
    assert resposta.status_code == 201
    assert resposta.json["status"] == "AGUARDANDO_PAGAMENTO"
    assert resposta.json["codigo_retirada"] is None
    assert resposta.headers.get("X-Request-ID")
    assert estoque(cliente, 1, "Tapioca de queijo com carne seca") == 13

def test_ct02_produto_sem_estoque(cliente, banco):
    pedido = {"canal": "APP", "unidade_id": 1, "itens": [{"produto_id": 2, "quantidade": 1}]}
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 409
    assert resposta.json["erro"] == "Cuscuz indisponível nesta unidade."
    assert banco.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0] == 0

def test_ct03_quantidade_zero(cliente):
    pedido = {"canal": "APP", "unidade_id": 1, "itens": [{"produto_id": 1, "quantidade": 0}]}
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 422
    assert resposta.json["erro"] == "A quantidade deve ser maior que zero."
    assert estoque(cliente, 1, "Tapioca de queijo com carne seca") == 15

def test_ct07_mesma_chave_de_idempotencia(cliente, banco):
    cabecalho = {"Idempotency-Key": "pedido-teste-123"}
    primeira = cliente.post("/pedidos", json=pedido_tapioca(2, "APP"), headers=cabecalho)
    segunda = cliente.post("/pedidos", json=pedido_tapioca(2, "APP"), headers=cabecalho)
    assert primeira.status_code == 201
    assert segunda.status_code == 201
    assert primeira.json == segunda.json
    assert banco.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0] == 1
    assert estoque(cliente, 1, "Tapioca de queijo com carne seca") == 13

def test_ct08_dois_pedidos_ao_mesmo_tempo(app, banco):
    pedidos = [
        {"canal": "APP", "unidade_id": 2, "itens": [{"produto_id": 3, "quantidade": 1}]},
        {"canal": "TOTEM", "unidade_id": 2, "itens": [{"produto_id": 3, "quantidade": 1}]},
    ]
    resultados = []
    largada = threading.Barrier(2)
    def enviar(pedido):
        cliente = app.test_client()
        largada.wait()
        resultados.append(cliente.post("/pedidos", json=pedido).status_code)
    threads = [threading.Thread(target=enviar, args=(p,)) for p in pedidos]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(resultados) == [201, 409]
    assert banco.execute("SELECT estoque FROM produtos WHERE id = 3").fetchone()[0] == 0

def test_ct09_pedido_no_totem_sem_dados_pessoais(cliente, banco):
    pedido = {
        "canal": "TOTEM",
        "unidade_id": 1,
        "nome_chamada": "Zé",
        "cpf": "123.456.789-09",
        "itens": [{"produto_id": 1, "quantidade": 1}],
    }
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 201
    salvo = banco.execute("SELECT * FROM pedidos WHERE id = ?", (resposta.json["id"],)).fetchone()
    assert salvo["nome_chamada"] == "Zé"
    assert salvo["telefone"] is None
    assert "cpf" not in salvo.keys()

def test_ct09_totem_sem_nome(cliente):
    pedido = {"canal": "TOTEM", "unidade_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}]}
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 201
    assert resposta.json["nome_chamada"] is None

def test_ct10_atendente_desconto_acima_do_limite(cliente, banco):
    cabecalho = {"Authorization": "Bearer " + token(cliente, "atendente")}
    pedido = {"canal": "BALCAO", "unidade_id": 1, "desconto": 15, "itens": [{"produto_id": 1, "quantidade": 1}]}
    resposta = cliente.post("/pedidos", json=pedido, headers=cabecalho)
    assert resposta.status_code == 403
    assert resposta.json["erro"] == "Desconto acima de 10% exige o gerente."
    auditoria = banco.execute("SELECT * FROM auditoria").fetchall()
    assert len(auditoria) == 1
    assert auditoria[0]["usuario"] == "atendente"
    assert auditoria[0]["acao"] == "DESCONTO_NEGADO"
    assert estoque(cliente, 1, "Tapioca de queijo com carne seca") == 15

def test_ct10_gerente_pode_dar_desconto_maior(cliente):
    cabecalho = {"Authorization": "Bearer " + token(cliente, "gerente")}
    pedido = {"canal": "BALCAO", "unidade_id": 1, "desconto": 15, "itens": [{"produto_id": 1, "quantidade": 1}]}
    resposta = cliente.post("/pedidos", json=pedido, headers=cabecalho)
    assert resposta.status_code == 201
    assert resposta.json["total"] == 10.2

def test_balcao_sem_login(cliente):
    pedido = {"canal": "BALCAO", "unidade_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}]}
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 401

def test_pickup_sem_telefone(cliente):
    pedido = {"canal": "PICKUP", "unidade_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}]}
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 422

def test_pickup_telefone_sem_11_numeros(cliente):
    for telefone in ["(81) 9999-8888", "(81) 99999-88887", "81 abc"]:
        pedido = pedido_tapioca(1)
        pedido["telefone"] = telefone
        resposta = cliente.post("/pedidos", json=pedido)
        assert resposta.status_code == 422
        assert resposta.json["erro"] == "O número para contato deve ter 11 números, com DDD."

def test_canal_invalido(cliente):
    pedido = pedido_tapioca(1, "FAX")
    assert cliente.post("/pedidos", json=pedido).status_code == 422

def test_item_com_observacao(cliente):
    pedido = pedido_tapioca(3)
    pedido["itens"][0]["observacao"] = "Sem queijo"
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 201
    assert resposta.json["itens"][0]["quantidade"] == 3
    assert resposta.json["itens"][0]["observacao"] == "Sem queijo"

def test_observacao_muito_grande(cliente):
    pedido = pedido_tapioca(1)
    pedido["itens"][0]["observacao"] = "a" * 141
    resposta = cliente.post("/pedidos", json=pedido)
    assert resposta.status_code == 422
    assert resposta.json["erro"] == "A observação pode ter no máximo 140 caracteres."

def test_cardapio_marca_produto_sazonal(cliente, banco):
    banco.execute("UPDATE produtos SET inicio = '2000-01-01', fim = '2999-12-31' WHERE id = 4")
    banco.commit()
    produtos = cliente.get("/unidades/1/cardapio").json["produtos"]
    canjica = [p for p in produtos if p["nome"] == "Canjica"][0]
    tapioca = [p for p in produtos if p["nome"] == "Tapioca de queijo com carne seca"][0]
    assert canjica["sazonal"] is True
    assert tapioca["sazonal"] is False

def test_cardapio_mostra_so_produtos_disponiveis(cliente):
    nomes = [p["nome"] for p in cliente.get("/unidades/1/cardapio").json["produtos"]]
    assert nomes == ["Tapioca de queijo com carne seca", "Suco de manga", "Café com leite"]
