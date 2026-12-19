import json
import re
from datetime import date, datetime, timedelta, timezone
import jwt
from werkzeug.security import check_password_hash
from app import dominio, mensagens_mock, pagamento_mock
from app.dominio import ErroNegocio
from app.mascaramento import mascarar

def listar_cardapio(db, unidade_id):
    liberar_reservas_vencidas(db, datetime.now())
    hoje = date.today().isoformat()
    produtos = db.execute(
        "SELECT * FROM produtos WHERE unidade_id = ? AND estoque > 0", (unidade_id,)
    ).fetchall()
    return [
        {
            "id": p["id"],
            "nome": p["nome"],
            "descricao": p["descricao"],
            "preco": p["preco"],
            "estoque": p["estoque"],
            "sazonal": p["inicio"] is not None,
        }
        for p in produtos
        if dominio.produto_disponivel(p, hoje)
    ]

def buscar_pedido(db, pedido_id):
    pedido = db.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    if pedido is None:
        raise ErroNegocio("Pedido não encontrado.", 404)
    itens = db.execute(
        "SELECT produto_id, quantidade, preco, observacao FROM itens_pedido WHERE pedido_id = ?", (pedido_id,)
    ).fetchall()
    return {
        "id": pedido["id"],
        "unidade_id": pedido["unidade_id"],
        "canal": pedido["canal"],
        "status": pedido["status"],
        "total": pedido["total"],
        "desconto": pedido["desconto"],
        "nome_chamada": pedido["nome_chamada"],
        "fidelidade": bool(pedido["fidelidade"]),
        "pontos": pedido["pontos"],
        "codigo_retirada": pedido["codigo_retirada"],
        "itens": [dict(item) for item in itens],
    }

def registrar_auditoria(db, usuario, acao, motivo):
    db.execute(
        "INSERT INTO auditoria (usuario, acao, motivo, criado_em) VALUES (?, ?, ?, ?)",
        (usuario, acao, motivo, datetime.now().isoformat()),
    )

def criar_pedido(db, dados, usuario, chave):
    canal = dados.get("canal")
    if canal not in dominio.CANAIS:
        raise ErroNegocio("Canal inválido.", 422)
    itens = dados.get("itens") or []
    dominio.validar_itens(itens)
    telefone = None
    if canal == "PICKUP":
        telefone = dados.get("telefone")
        if not telefone:
            raise ErroNegocio("Informe um telefone para avisarmos sobre a retirada do pedido.", 422)
        if len(so_numeros(telefone)) != 11:
            raise ErroNegocio("O número para contato deve ter 11 números, com DDD.", 422)
    desconto = dados.get("desconto", 0)
    if canal == "BALCAO":
        if usuario is None:
            raise ErroNegocio("Faça login para registrar pedidos no balcão.", 401)
        try:
            dominio.validar_desconto(desconto, usuario["perfil"])
        except ErroNegocio as erro:
            if erro.status == 403:
                registrar_auditoria(db, usuario["login"], "DESCONTO_NEGADO", f"Tentativa de desconto de {desconto}%")
            raise
        if desconto > 0:
            registrar_auditoria(db, usuario["login"], "DESCONTO", f"Desconto de {desconto}%")
    elif desconto:
        raise ErroNegocio("Desconto só pode ser aplicado no balcão.", 422)
    liberar_reservas_vencidas(db, datetime.now())
    hoje = date.today().isoformat()
    db.execute("BEGIN IMMEDIATE")
    try:
        if chave:
            salvo = db.execute("SELECT status, resposta FROM idempotencia WHERE chave = ?", (chave,)).fetchone()
            if salvo:
                db.execute("ROLLBACK")
                return json.loads(salvo["resposta"]), salvo["status"]
        subtotal = 0
        for item in itens:
            produto = db.execute(
                "SELECT * FROM produtos WHERE id = ? AND unidade_id = ?",
                (item["produto_id"], dados.get("unidade_id")),
            ).fetchone()
            if produto is None or not dominio.produto_disponivel(produto, hoje):
                raise ErroNegocio("Produto não encontrado nesta unidade.", 404)
            atualizado = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item["quantidade"], produto["id"], item["quantidade"]),
            )
            if atualizado.rowcount == 0:
                raise ErroNegocio(f"{produto['nome']} indisponível nesta unidade.", 409)
            item["preco"] = produto["preco"]
            subtotal += produto["preco"] * item["quantidade"]

        cursor = db.execute(
            """INSERT INTO pedidos (unidade_id, canal, status, total, desconto, nome_chamada,
               telefone, fidelidade, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                dados.get("unidade_id"),
                canal,
                dominio.AGUARDANDO_PAGAMENTO,
                dominio.calcular_total(subtotal, desconto),
                desconto,
                dados.get("nome_chamada"),
                telefone,
                1 if dados.get("fidelidade") else 0,
                datetime.now().isoformat(),
            ),
        )
        pedido_id = cursor.lastrowid
        for item in itens:
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco, observacao) VALUES (?, ?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], item["preco"], item.get("observacao") or None),
            )
        resposta = buscar_pedido(db, pedido_id)
        if chave:
            db.execute(
                "INSERT INTO idempotencia (chave, status, resposta) VALUES (?, ?, ?)",
                (chave, 201, json.dumps(resposta)),
            )
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise
    return resposta, 201


def pagar_pedido(db, pedido_id, forma, cenario, chave):
    dominio.validar_forma_pagamento(forma)
    pedido = buscar_pedido(db, pedido_id)
    if chave:
        anterior = db.execute("SELECT * FROM pagamentos WHERE chave = ?", (chave,)).fetchone()
        if anterior:
            return pedido, 200
    if pedido["status"] == dominio.PAGAMENTO_EM_ANALISE:
        raise ErroNegocio("Pagamento em análise. Aguarde a confirmação, nenhuma nova cobrança foi feita.", 409)
    if pedido["status"] == dominio.PAGO:
        raise ErroNegocio("Este pedido já está pago.", 409)
    if pedido["status"] != dominio.AGUARDANDO_PAGAMENTO:
        raise ErroNegocio("Este pedido não pode mais ser pago.", 409)
    try:
        resultado = pagamento_mock.cobrar(pedido["total"], forma, cenario)
    except TimeoutError:
        resultado = "TIMEOUT"
    db.execute(
        "INSERT INTO pagamentos (pedido_id, chave, forma, resultado, criado_em) VALUES (?, ?, ?, ?, ?)",
        (pedido_id, chave, forma, resultado, datetime.now().isoformat()),
    )
    if resultado == "RECUSADO":
        raise ErroNegocio("Pagamento recusado. Tente outro meio.", 402)
    if resultado == "TIMEOUT":
        db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (dominio.PAGAMENTO_EM_ANALISE, pedido_id))
        return buscar_pedido(db, pedido_id), 202
    pontos = dominio.calcular_pontos(pedido["total"], pedido["fidelidade"])
    codigo = dominio.gerar_codigo_retirada()
    db.execute(
        "UPDATE pedidos SET status = ?, codigo_retirada = ?, pontos = ? WHERE id = ?",
        (dominio.PAGO, codigo, pontos, pedido_id),
    )
    telefone = db.execute("SELECT telefone FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()[0]
    if telefone:
        mensagens_mock.enviar_aviso(telefone, f"Pedido {pedido_id} pago. Código de retirada: {codigo}")
    return buscar_pedido(db, pedido_id), 200

def liberar_reservas_vencidas(db, agora):
    limite = (agora - timedelta(minutes=dominio.MINUTOS_RESERVA)).isoformat()
    pedidos = db.execute(
        "SELECT id, criado_em FROM pedidos WHERE status = ? AND criado_em < ?",
        (dominio.AGUARDANDO_PAGAMENTO, limite),
    ).fetchall()
    for pedido in pedidos:
        if not dominio.reserva_vencida(datetime.fromisoformat(pedido["criado_em"]), agora):
            continue
        cancelado = db.execute(
            "UPDATE pedidos SET status = ? WHERE id = ? AND status = ?",
            (dominio.CANCELADO, pedido["id"], dominio.AGUARDANDO_PAGAMENTO),
        )
        if cancelado.rowcount == 0:
            continue
        itens = db.execute(
            "SELECT produto_id, quantidade FROM itens_pedido WHERE pedido_id = ?", (pedido["id"],)
        ).fetchall()
        for item in itens:
            db.execute(
                "UPDATE produtos SET estoque = estoque + ? WHERE id = ?", (item["quantidade"], item["produto_id"])
            )
        registrar_auditoria(db, "SISTEMA", "CANCELAMENTO", f"Pedido {pedido['id']} cancelado: reserva vencida")

def so_numeros(texto):
    return re.sub(r"\D", "", texto or "")

def cancelar_fidelidade(db, telefone):
    numero = so_numeros(telefone)
    if len(numero) < 10:
        raise ErroNegocio("Informe o telefone usado nos pedidos.", 422)
    total = 0
    pedidos = db.execute("SELECT id, telefone FROM pedidos WHERE fidelidade = 1").fetchall()
    for pedido in pedidos:
        if so_numeros(pedido["telefone"]) == numero:
            db.execute("UPDATE pedidos SET fidelidade = 0 WHERE id = ?", (pedido["id"],))
            total += 1
    registrar_auditoria(db, "CLIENTE", "FIDELIDADE_CANCELADA", f"Telefone {mascarar(telefone)}")
    return total

def fazer_login(db, login, senha, chave_secreta):
    usuario = db.execute("SELECT * FROM usuarios WHERE login = ?", (login,)).fetchone()
    agora = datetime.now()
    erro = ErroNegocio("Usuário ou senha inválidos.", 401)
    if usuario is None:
        raise erro
    if usuario["bloqueado_ate"] and datetime.fromisoformat(usuario["bloqueado_ate"]) > agora:
        raise erro
    if not check_password_hash(usuario["senha_hash"], senha or ""):
        tentativas = usuario["tentativas"] + 1
        bloqueado_ate = None
        if tentativas >= 5:
            bloqueado_ate = (agora + timedelta(minutes=15)).isoformat()
            tentativas = 0
        db.execute(
            "UPDATE usuarios SET tentativas = ?, bloqueado_ate = ? WHERE id = ?",
            (tentativas, bloqueado_ate, usuario["id"]),
        )
        raise erro

    db.execute("UPDATE usuarios SET tentativas = 0, bloqueado_ate = NULL WHERE id = ?", (usuario["id"],))
    dados = {"login": usuario["login"], "perfil": usuario["perfil"], "exp": datetime.now(timezone.utc) + timedelta(hours=8)}
    return jwt.encode(dados, chave_secreta, algorithm="HS256")
