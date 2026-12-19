# Raízes do Nordeste - Pedido pick-up

API mínima da feature escolhida no Projeto Multidisciplinar (Qualidade de Software - UNINTER):
pedido Pick-up com reserva de estoque e pagamento simulado (mock).

Não é o sistema completo, só o necessário para executar os testes CT01 a CT12 e NF01 a NF04
e gerar as evidências.

## Links

- **Tela do pick-up funcionando:** https://raizes-do-nordeste-pickup.onrender.com/ (no plano gratuito o servidor dorme sem uso; o primeiro acesso pode levar até 1 minuto)
- **Testes automáticos:** [aba Actions](https://github.com/marcos-rmnd/raizes-do-nordeste-pickup/actions)

Relatórios online:

- [Relatório do Pytest](https://marcos-rmnd.github.io/raizes-do-nordeste-pickup/testes/pytest/evidencias/relatorio_pytest.html)
- [Cobertura](https://marcos-rmnd.github.io/raizes-do-nordeste-pickup/testes/pytest/evidencias/cobertura/index.html)
- [NF04 no celular (Playwright)](https://marcos-rmnd.github.io/raizes-do-nordeste-pickup/testes/playwright/evidencias/relatorio_nf04.html)
- [OWASP ZAP](https://marcos-rmnd.github.io/raizes-do-nordeste-pickup/testes/owasp_zap/evidencias/zap_relatorio_execucao3.html)

## Telas

No computador:

<img src="testes/manual/evidencias/tela_computador.png" alt="Tela do Pick-up no computador" width="700">

No celular (390 px), antes e depois de confirmar o pedido:

<img src="testes/manual/evidencias/tela_celular.png" alt="Tela do Pick-up no celular" width="260"> <img src="testes/playwright/evidencias/nf04_confirmacao_390px.png" alt="Pedido confirmado no celular" width="260">

## Estrutura

```
app/
  rotas.py           API (Flask): rotas, login JWT, código de rastreamento, chave contra duplicidade
  servicos.py        casos de uso: criar pedido, pagar, login, liberar reservas
  dominio.py         regras de negócio (estoque, estados, desconto, fidelidade)
  banco.py           SQLite e dados de teste
  mascaramento.py    mascaramento de CPF, e-mail e telefone nos logs
  pagamento_mock.py  pagamento falso: APROVADO, RECUSADO ou TIMEOUT
  mensagens_mock.py  aviso de status por SMS/WhatsApp (só registra no log)
  static/index.html  tela do Pick-up no celular
  static/fontes/     fontes Archivo Black e Montserrat (locais, sem depender da internet)
testes/              uma pasta por ferramenta, cada uma com os testes e a pasta evidencias/
  pytest/            testes Pytest (CT01-CT12, NF03 e unitários) e cobertura
  playwright/        testes no navegador (NF04 e contraste)
  k6/                scripts de carga (NF01) e pico (NF02)
  owasp_zap/         varredura de segurança (NF03)
  python/            varredura dos logs (NF03)
  manual/            prints tirados à mão (LGPD e telas)
  conftest.py        dados e servidor usados pelo Pytest e pelo Playwright
.github/workflows/   GitHub Actions: roda os testes e a cobertura a cada envio
.gitattributes       marca os relatórios das pastas evidencias/ como gerados, para não contarem na barra de linguagens do GitHub
```

## Pré-requisitos

- **Python 3.10 ou mais novo**: roda a API e os testes Pytest e Playwright. As bibliotecas são instaladas pelo `requirements.txt`.
- **k6**: necessário só para os testes de carga e pico (NF01 e NF02). No Windows: `winget install k6 --source winget`. Depois de instalar, feche e abra o terminal (ou a IDE) para o comando `k6` ser reconhecido.
- **OWASP ZAP**: necessário só para a varredura de segurança (NF03). Download em https://www.zaproxy.org/download/. O `zap.bat` fica na pasta de instalação do ZAP, então rode o comando de dentro dela ou use o caminho completo.

## Como rodar

Precisa de Python 3.10 ou mais novo.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
python run.py
```

Se o PowerShell bloquear a ativação do `.venv` com um erro de execução de scripts, rode este comando uma vez, responda **S** e ative de novo:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

A tela fica em http://127.0.0.1:5000.

## Dados de teste

- Unidade 1 (Recife): tapioca de queijo com carne seca (estoque 15), suco de manga (16), café com leite (23), cuscuz (0)
- Unidade 2 (Caruaru): tapioca de frango (estoque 10), suco de seriguela (8), bolo de macaxeira (1)
- Juninos, só de 1 a 30 de junho: canjica e pamonha (Recife), mungunzá (Caruaru), estoque 20 cada
- Os estoques 0 e 1 são de propósito: testam produto esgotado e última unidade
- Usuários: `atendente`, `gerente` e `cliente`, todos com a senha `senha123`

## Endpoints

| Método | Rota                    | O que faz                                                            |
| ------ | ----------------------- | -------------------------------------------------------------------- |
| GET    | /unidades/{id}/cardapio | cardápio da unidade                                                  |
| POST   | /pedidos                | cria o pedido e reserva o estoque                                    |
| GET    | /pedidos/{id}           | consulta o pedido                                                    |
| POST   | /pedidos/{id}/pagamento | paga o pedido (`{"simular": "APROVADO" \| "RECUSADO" \| "TIMEOUT"}`) |
| POST   | /fidelidade/cancelar    | cancela a participação na fidelidade (`{"telefone": "..."}`)         |
| POST   | /login                  | devolve o token JWT                                                  |

Exemplo de pedido:

```json
{
  "canal": "PICKUP",
  "unidade_id": 1,
  "telefone": "(81) 99999-8888",
  "itens": [{ "produto_id": 1, "quantidade": 2 }]
}
```

## Gerando as evidências

Relatório dos testes (EVID-02, 05, 08, 09 e 10) 'relatório do Pytest', salvo em [testes/pytest/evidencias/](testes/pytest/evidencias/):

```
pytest -v testes/pytest --html=testes/pytest/evidencias/relatorio_pytest.html --self-contained-html
```

Cobertura (EVID-07), salva em [testes/pytest/evidencias/cobertura/](testes/pytest/evidencias/cobertura/):

```
pytest testes/pytest --cov=app --cov-report=term --cov-report=html:testes/pytest/evidencias/cobertura
```

Prints do celular e das telas de 360 a 1280 px (EVID-04), salvos em [testes/playwright/evidencias/](testes/playwright/evidencias/):

```
pytest testes/playwright -v --html=testes/playwright/evidencias/relatorio_nf04.html --self-contained-html
```

Carga e pico com k6 (EVID-01 e EVID-06), salvos em [testes/k6/evidencias/](testes/k6/evidencias/). Apagar o `raizes.db` antes e subir a API com bastante estoque:

```
$env:ESTOQUE_TAPIOCA=1000000
waitress-serve --threads=32 --backlog=2048 --connection-limit=1000 --port=5000 run:app
k6 run --summary-export=testes/k6/evidencias/k6_carga_execucao2.json testes/k6/carga.js
k6 run --summary-export=testes/k6/evidencias/k6_pico_execucao3.json testes/k6/pico.js
```

Logs (EVID-03): o teste `test_nf03_logs_sem_dados_pessoais`, em [testes/pytest/test_logs.py](testes/pytest/test_logs.py), verifica o arquivo de log. A varredura completa
envia 100 pedidos com CPF, e-mail e telefone e procura esses dados no log. O resultado fica em [testes/python/evidencias/](testes/python/evidencias/):

```
python testes/python/varrer_logs.py > testes/python/evidencias/nf03_varredura_logs.txt
```

A varredura do OWASP ZAP é feita com a API rodando. Os relatórios ficam em [testes/owasp_zap/evidencias/](testes/owasp_zap/evidencias/):

```
zap.bat -cmd -quickurl http://127.0.0.1:5000 -quickout testes/owasp_zap/evidencias/zap_relatorio_execucao3.html
```

Contraste das cores (WCAG 2.1 AA): [testes/playwright/test_contraste.py](testes/playwright/test_contraste.py) mede cada texto da tela e salva
[testes/playwright/evidencias/contraste_wcag.txt](testes/playwright/evidencias/contraste_wcag.txt).

Prints tirados à mão (LGPD e telas): [testes/manual/evidencias/](testes/manual/evidencias/).

## Mapa dos testes

Os testes Pytest ficam em [testes/pytest/](testes/pytest/). Os outros caminhos são a partir da pasta [testes/](testes/).

| Cenário | Teste                                                                                                                                                                             |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CT01    | [test_pedidos.py](testes/pytest/test_pedidos.py)::test_ct01_criar_pedido_pickup                                                                                                   |
| CT02    | [test_pedidos.py](testes/pytest/test_pedidos.py)::test_ct02_produto_sem_estoque                                                                                                   |
| CT03    | [test_pedidos.py](testes/pytest/test_pedidos.py)::test_ct03_quantidade_zero                                                                                                       |
| CT04    | [test_pagamento.py](testes/pytest/test_pagamento.py)::test_ct04_pagamento_aprovado                                                                                                |
| CT05    | [test_pagamento.py](testes/pytest/test_pagamento.py)::test_ct05_pagamento_recusado                                                                                                |
| CT06    | [test_pagamento.py](testes/pytest/test_pagamento.py)::test_ct06_servico_de_pagamento_sem_resposta                                                                                 |
| CT07    | [test_pedidos.py](testes/pytest/test_pedidos.py)::test_ct07_mesma_chave_de_idempotencia                                                                                           |
| CT08    | [test_pedidos.py](testes/pytest/test_pedidos.py)::test_ct08_dois_pedidos_ao_mesmo_tempo                                                                                           |
| CT09    | [test_pedidos.py](testes/pytest/test_pedidos.py)::test_ct09_pedido_no_totem_sem_dados_pessoais                                                                                    |
| CT10    | [test_pedidos.py](testes/pytest/test_pedidos.py)::test_ct10_atendente_desconto_acima_do_limite                                                                                    |
| CT11    | [test_login.py](testes/pytest/test_login.py)::test_ct11_bloqueio_apos_5_senhas_erradas                                                                                            |
| CT12    | [test_pagamento.py](testes/pytest/test_pagamento.py)::test_ct12_sem_adesao_a_fidelidade                                                                                           |
| NF01    | [k6/carga.js](testes/k6/carga.js)                                                                                                                                                 |
| NF02    | [k6/pico.js](testes/k6/pico.js)                                                                                                                                                   |
| NF03    | [test_logs.py](testes/pytest/test_logs.py)::test_nf03_logs_sem_dados_pessoais + [python/varrer_logs.py](testes/python/varrer_logs.py) + [OWASP ZAP](testes/owasp_zap/evidencias/) |
| NF04    | [playwright/test_nf04_celular.py](testes/playwright/test_nf04_celular.py)                                                                                                         |

## Limitações

- O pagamento é simulado, nenhum dado de cartão passa pelo sistema.
- Roda com SQLite e servidor local, sem HTTPS (em produção ficaria atrás de um proxy com HTTPS).
- Os testes de desempenho rodam na máquina local, então os números servem de referência.
