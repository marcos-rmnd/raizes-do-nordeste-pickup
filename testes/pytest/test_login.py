def test_login_correto(cliente):
    resposta = cliente.post("/login", json={"login": "atendente", "senha": "senha123"})
    assert resposta.status_code == 200
    assert resposta.json["token"]

def test_ct11_bloqueio_apos_5_senhas_erradas(cliente, banco):
    for _ in range(5):
        resposta = cliente.post("/login", json={"login": "cliente", "senha": "errada"})
        assert resposta.status_code == 401
        assert resposta.json["erro"] == "Usuário ou senha inválidos."
    resposta = cliente.post("/login", json={"login": "cliente", "senha": "senha123"})
    assert resposta.status_code == 401
    assert resposta.json["erro"] == "Usuário ou senha inválidos."
    usuario = banco.execute("SELECT bloqueado_ate FROM usuarios WHERE login = 'cliente'").fetchone()
    assert usuario["bloqueado_ate"] is not None

def test_ct11_usuario_inexistente_tem_mesma_mensagem(cliente):
    resposta = cliente.post("/login", json={"login": "naoexiste", "senha": "x"})
    assert resposta.status_code == 401
    assert resposta.json["erro"] == "Usuário ou senha inválidos."