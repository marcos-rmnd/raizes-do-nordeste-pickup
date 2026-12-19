import sqlite3
from flask import current_app, g
from werkzeug.security import generate_password_hash

TABELAS = """
CREATE TABLE IF NOT EXISTS unidades (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY,
    unidade_id INTEGER NOT NULL,
    nome TEXT NOT NULL,
    descricao TEXT,
    preco REAL NOT NULL,
    estoque INTEGER NOT NULL CHECK (estoque >= 0),
    ativo INTEGER NOT NULL DEFAULT 1,
    inicio TEXT,
    fim TEXT
);

CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    unidade_id INTEGER NOT NULL,
    canal TEXT NOT NULL,
    status TEXT NOT NULL,
    total REAL NOT NULL,
    desconto INTEGER NOT NULL DEFAULT 0,
    nome_chamada TEXT,
    telefone TEXT,
    fidelidade INTEGER NOT NULL DEFAULT 0,
    pontos INTEGER NOT NULL DEFAULT 0,
    codigo_retirada TEXT,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS itens_pedido (
    pedido_id INTEGER NOT NULL,
    produto_id INTEGER NOT NULL,
    quantidade INTEGER NOT NULL,
    preco REAL NOT NULL,
    observacao TEXT
);

CREATE TABLE IF NOT EXISTS pagamentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER NOT NULL,
    chave TEXT UNIQUE,
    forma TEXT,
    resultado TEXT NOT NULL,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS idempotencia (
    chave TEXT PRIMARY KEY,
    status INTEGER NOT NULL,
    resposta TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY,
    login TEXT UNIQUE NOT NULL,
    senha_hash TEXT NOT NULL,
    perfil TEXT NOT NULL,
    tentativas INTEGER NOT NULL DEFAULT 0,
    bloqueado_ate TEXT
);

CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT NOT NULL,
    acao TEXT NOT NULL,
    motivo TEXT,
    criado_em TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_pedidos_status ON pedidos (status, criado_em);
CREATE INDEX IF NOT EXISTS idx_itens_pedido ON itens_pedido (pedido_id);
"""

def conectar():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["BANCO"], timeout=10, isolation_level=None)
        g.db.row_factory = sqlite3.Row
    return g.db

def fechar(erro=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def iniciar():
    db = conectar()
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(TABELAS)
    if db.execute("SELECT COUNT(*) FROM unidades").fetchone()[0] == 0:
        popular(db, current_app.config["ESTOQUE_TAPIOCA"])

def popular(db, estoque_tapioca):
    db.execute("INSERT INTO unidades (id, nome) VALUES (1, 'Recife'), (2, 'Caruaru')")
    db.executemany(
        "INSERT INTO produtos (id, unidade_id, nome, descricao, preco, estoque, inicio, fim) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (1, 1, "Tapioca de queijo com carne seca", "Recheada de queijo com carne seca", 12.0, estoque_tapioca, None, None),
            (2, 1, "Cuscuz", "Cuscuz de milho com manteiga", 10.0, 0, None, None),
            (3, 2, "Bolo de macaxeira", "Fatia de bolo caseiro", 8.0, 1, None, None),
            (4, 1, "Canjica", "Canjica de milho verde com canela", 9.0, 20, "2026-06-01", "2026-06-30"),
            (5, 1, "Suco de manga", "Copo de 300 ml", 7.0, 16, None, None),
            (6, 1, "Café com leite", "Café passado na hora com leite", 5.0, 23, None, None),
            (7, 2, "Tapioca de frango", "Recheada de frango desfiado", 11.0, 10, None, None),
            (8, 2, "Suco de seriguela", "Copo de 300 ml", 7.0, 8, None, None),
            (9, 1, "Pamonha", "Pamonha de milho verde", 8.0, 20, "2026-06-01", "2026-06-30"),
            (10, 2, "Mungunzá", "Mungunzá de milho branco", 9.0, 20, "2026-06-01", "2026-06-30"),
        ],
    )
    db.executemany(
        "INSERT INTO usuarios (login, senha_hash, perfil) VALUES (?, ?, ?)",
        [
            ("atendente", generate_password_hash("senha123"), "ATENDENTE"),
            ("gerente", generate_password_hash("senha123"), "GERENTE"),
            ("cliente", generate_password_hash("senha123"), "CLIENTE"),
        ],
    )