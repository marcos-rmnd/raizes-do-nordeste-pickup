import re

CPF = re.compile(r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}")
EMAIL = re.compile(r"([A-Za-z0-9])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+)")
TELEFONE = re.compile(r"\(?\d{2}\)?\s?9?\d{4}-?(\d{4})")

def mascarar(texto):
    if not texto:
        return ""
    texto = CPF.sub("***.***.***-**", texto)
    texto = EMAIL.sub(r"\1***@\2", texto)
    texto = TELEFONE.sub(r"(**) *****-\1", texto)
    return texto