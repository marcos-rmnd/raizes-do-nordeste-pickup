import sqlite3
import threading
import pytest
from werkzeug.serving import make_server
from app import criar_app, pagamento_mock

@pytest.fixture
def app(tmp_path):
    return criar_app({
        "TESTING": True,
        "BANCO": str(tmp_path / "teste.db"),
        "LOG_ARQUIVO": str(tmp_path / "app.log"),
        "ESTOQUE_TAPIOCA": 15,
    })

@pytest.fixture
def cliente(app):
    pagamento_mock.chamadas = 0
    return app.test_client()

@pytest.fixture
def banco(app):
    conexao = sqlite3.connect(app.config["BANCO"])
    conexao.row_factory = sqlite3.Row
    yield conexao
    conexao.close()

@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("e2e")
    app = criar_app({
        "BANCO": str(pasta / "e2e.db"),
        "LOG_ARQUIVO": str(pasta / "app.log"),
        "ESTOQUE_TAPIOCA": 100,
    })
    servidor = make_server("127.0.0.1", 5055, app, threaded=True)
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    yield "http://127.0.0.1:5055"
    servidor.shutdown()

def estoque(cliente, unidade_id, nome):
    produtos = cliente.get(f"/unidades/{unidade_id}/cardapio").json["produtos"]
    for p in produtos:
        if p["nome"] == nome:
            return p["estoque"]
    return 0

def pedido_tapioca(quantidade=2, canal="PICKUP"):
    return {
        "canal": canal,
        "unidade_id": 1,
        "telefone": "(81) 99999-8888",
        "itens": [{"produto_id": 1, "quantidade": quantidade}],
    }

def token(cliente, login):
    return cliente.post("/login", json={"login": login, "senha": "senha123"}).json["token"]