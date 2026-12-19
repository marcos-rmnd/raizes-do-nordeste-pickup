import logging
from app.mascaramento import mascarar

logger = logging.getLogger("raizes")

def enviar_aviso(telefone, mensagem):
    logger.info("AVISO para %s: %s", mascarar(telefone), mensagem)