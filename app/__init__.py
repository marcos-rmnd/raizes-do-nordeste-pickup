import logging
import os
import uuid
from flask import Flask, g, request
from app import banco
from app.dominio import ErroNegocio
from app.mascaramento import mascarar

def criar_app(config=None):
    app = Flask(__name__)
    app.config["BANCO"] = os.environ.get("BANCO", "raizes.db")
    app.config["LOG_ARQUIVO"] = os.environ.get("LOG_ARQUIVO", "logs/app.log")
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "chave-de-desenvolvimento")
    app.config["ESTOQUE_TAPIOCA"] = int(os.environ.get("ESTOQUE_TAPIOCA", 15))
    if config:
        app.config.update(config)
    app.teardown_appcontext(banco.fechar)
    with app.app_context():
        banco.iniciar()
    logger = configurar_log(app.config["LOG_ARQUIVO"])

    @app.before_request
    def antes():
        g.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

    @app.after_request
    def depois(resposta):
        resposta.headers["X-Request-ID"] = g.request_id
        resposta.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
        )
        resposta.headers["X-Frame-Options"] = "DENY"
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        corpo = mascarar(request.get_data(as_text=True))
        logger.info("%s %s %s %s %s", g.request_id, request.method, request.path, resposta.status_code, corpo)
        return resposta

    @app.errorhandler(ErroNegocio)
    def erro_negocio(erro):
        return {"erro": erro.mensagem}, erro.status
    from app.rotas import bp
    app.register_blueprint(bp)
    return app

def configurar_log(arquivo):
    pasta = os.path.dirname(arquivo)
    if pasta:
        os.makedirs(pasta, exist_ok=True)
    logger = logging.getLogger("raizes")
    logger.setLevel(logging.INFO)
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)
    handler = logging.FileHandler(arquivo, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    return logger
