import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app import criar_app
from app.mascaramento import CPF, EMAIL, TELEFONE

UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

pasta = Path(tempfile.mkdtemp())
arquivo_log = pasta / "app.log"
app = criar_app({"BANCO": str(pasta / "nf03.db"), "LOG_ARQUIVO": str(arquivo_log), "ESTOQUE_TAPIOCA": 1000})
cliente = app.test_client()

ids_ok = 0
for i in range(100):
    cpf = f"{100 + i}.456.789-{i % 100:02d}"
    email = f"cliente{i}@email.com"
    # metade dos pedidos manda os dados em campos extras e a outra metade digitados no nome e na observação
    if i % 2 == 0:
        pedido = {"nome_chamada": f"Cliente {i}", "cpf": cpf, "email": email, "observacao": ""}
    else:
        pedido = {"nome_chamada": f"Cliente {i} {email}", "observacao": f"CPF na nota: {cpf}"}
    pedido.update({
        "canal": "PICKUP",
        "unidade_id": 1,
        "telefone": f"(81) 9{8000 + i}-{1000 + i}",
        "itens": [{"produto_id": 1, "quantidade": 1, "observacao": pedido.pop("observacao")}],
    })
    resposta = cliente.post("/pedidos", json=pedido, headers={"X-Request-ID": f"nf03-{i}"})
    if resposta.headers.get("X-Request-ID") == f"nf03-{i}":
        ids_ok += 1
    if resposta.status_code == 201:
        cliente.post(f"/pedidos/{resposta.json['id']}/pagamento", json={"forma": "PIX"})

log = arquivo_log.read_text(encoding="utf-8")
linhas = log.splitlines()

vazamentos = []
for linha in linhas:
    # o X-Request-ID gerado (uuid) pode ter muitos números seguidos, então ele sai da busca
    linha_sem_id = UUID.sub("", linha)
    if CPF.search(linha_sem_id) or EMAIL.search(linha_sem_id) or TELEFONE.search(linha_sem_id):
        vazamentos.append(linha)

ids_no_log = sum(1 for i in range(100) if f"nf03-{i} " in log)
print("NF03 - varredura dos logs")
print("Pedidos enviados com CPF, e-mail e telefone: 100")
print("  50 com CPF e e-mail em campos extras")
print("  50 com e-mail digitado no nome e CPF digitado na observação")
print("Linhas de log analisadas:", len(linhas))
print("Linhas com CPF, e-mail ou telefone completo:", len(vazamentos))
for linha in vazamentos:
    print("  " + linha)
print(f"Respostas com o mesmo X-Request-ID enviado: {ids_ok}/100")
print(f"X-Request-ID encontrados no log: {ids_no_log}/100")
print()
print("Exemplo do log:")
for linha in linhas[:4]:
    print("  " + linha)
if len(vazamentos) == 0 and ids_no_log == 100:
    print("Resultado: APROVADO")
else:
    print("Resultado: REPROVADO")