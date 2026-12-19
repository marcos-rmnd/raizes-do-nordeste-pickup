const POUCO_ESTOQUE = 5;
let carrinho = {};
let produtos = [];

function avisoEstoque(estoque) {
  if (estoque > POUCO_ESTOQUE) return "";
  const texto = estoque === 1 ? "Última unidade" : `Últimas ${estoque} unidades`;
  return `<span class="ultimas">${texto}</span>`;
}

function unidadeEscolhida() {
  return Number(document.getElementById("unidade").value);
}

function esconderResultado() {
  limparErro();
  document.getElementById("resultado").classList.add("escondido");
}

async function carregarCardapio() {
  esconderResultado();
  carrinho = {};
  mostrarCarrinho();
  const div = document.getElementById("cardapio");
  if (!unidadeEscolhida()) {
    div.textContent = "Selecione a unidade para visualizar o cardápio.";
    return;
  }
  try {
    const resposta = await fetch(`/unidades/${unidadeEscolhida()}/cardapio`);
    const dados = await resposta.json();
    produtos = dados.produtos;
  } catch (e) {
    div.textContent = "Não foi possível carregar o cardápio.";
    return;
  }
  div.innerHTML = "";
  if (produtos.length === 0) {
    div.textContent = "Nenhum produto disponível nesta unidade.";
    return;
  }
  produtos.forEach(p => {
    const linha = document.createElement("div");
    linha.className = "produto";
    linha.innerHTML = `
      <div class="produto-info">
        <div class="produto-nome">${p.nome} • <span class="preco">${formatar(p.preco)}</span></div>
        <span class="descricao">${p.descricao || ""}</span>
        ${p.sazonal ? '<span class="etiqueta">JUNINO</span>' : ""}
        ${avisoEstoque(p.estoque)}
      </div>
      <button data-produto="${p.id}" aria-label="Adicionar ${p.nome}">+</button>
    `;
    linha.querySelector("button").onclick = () => adicionar(p.id);
    div.appendChild(linha);
  });
}

function adicionar(id) {
  esconderResultado();
  if (carrinho[id]) {
    mudarQuantidade(id, 1);
    return;
  }
  carrinho[id] = { quantidade: 1, observacao: "" };
  mostrarCarrinho();
}

function mudarQuantidade(id, valor) {
  const p = produtos.find(x => x.id == id);
  const nova = carrinho[id].quantidade + valor;
  if (nova > p.estoque) return;
  if (nova <= 0) {
    delete carrinho[id];
  } else {
    carrinho[id].quantidade = nova;
  }
  mostrarCarrinho();
}

function limparErro() {
  document.getElementById("erro").textContent = "";
}

function formatarTelefone() {
  limparErro();
  const campo = document.getElementById("telefone");
  const n = campo.value.replace(/\D/g, "").slice(0, 11);
  if (n.length > 7) {
    campo.value = `(${n.slice(0, 2)}) ${n.slice(2, 7)}-${n.slice(7)}`;
  } else if (n.length > 2) {
    campo.value = `(${n.slice(0, 2)}) ${n.slice(2)}`;
  } else {
    campo.value = n;
  }
}

function formatar(valor) {
  return "R$ " + valor.toFixed(2).replace(".", ",");
}

function mostrarCarrinho() {
  const div = document.getElementById("carrinho");
  const ids = Object.keys(carrinho);
  if (ids.length === 0) {
    div.textContent = "Nenhum item.";
    document.getElementById("confirmar").disabled = true;
    return;
  }
  div.innerHTML = "";
  let total = 0;
  ids.forEach(id => {
    const p = produtos.find(x => x.id == id);
    const item = carrinho[id];
    total += p.preco * item.quantidade;

    const bloco = document.createElement("div");
    bloco.className = "item";
    bloco.innerHTML = `
      <div class="item-linha">
        <span>${p.nome}</span>
        <div class="qtd">
          <button class="menos" aria-label="Diminuir">-</button>
          <span>${item.quantidade}</span>
          <button class="mais" aria-label="Aumentar">+</button>
        </div>
      </div>
      ${item.quantidade >= p.estoque ? `<p class="limite">Máximo disponível nesta unidade: ${p.estoque}.</p>` : ""}
      <input type="text" class="observacao" maxlength="140" aria-label="Observação" placeholder="Observação (ex.: sem queijo, bem passada)">
    `;
    bloco.querySelector(".menos").onclick = () => mudarQuantidade(id, -1);
    bloco.querySelector(".mais").onclick = () => mudarQuantidade(id, 1);
    bloco.querySelector(".mais").disabled = item.quantidade >= p.estoque;
    const observacao = bloco.querySelector(".observacao");
    observacao.value = item.observacao;
    observacao.oninput = () => item.observacao = observacao.value;
    div.appendChild(bloco);
  });
  const linhaTotal = document.createElement("p");
  linhaTotal.className = "total";
  linhaTotal.textContent = "Total: " + formatar(total);
  div.appendChild(linhaTotal);
  document.getElementById("confirmar").disabled = false;
}

async function confirmar() {
  const erro = document.getElementById("erro");
  erro.textContent = "";
  const itens = Object.keys(carrinho).map(id => ({
    produto_id: Number(id),
    quantidade: carrinho[id].quantidade,
    observacao: carrinho[id].observacao.trim()
  }));
  const pedido = {
    canal: "PICKUP",
    unidade_id: unidadeEscolhida(),
    itens: itens,
    nome_chamada: document.getElementById("nome").value,
    telefone: document.getElementById("telefone").value,
    fidelidade: document.getElementById("fidelidade").checked
  };

  const resposta = await fetch("/pedidos", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
    body: JSON.stringify(pedido)
  });
  const criado = await resposta.json();
  if (!resposta.ok) {
    erro.textContent = criado.erro;
    return;
  }

  const pagamento = await fetch(`/pedidos/${criado.id}/pagamento`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
    body: JSON.stringify({
      forma: document.querySelector("input[name=forma]:checked").value,
      simular: "APROVADO"
    })
  });
  const pago = await pagamento.json();
  if (!pagamento.ok && pagamento.status !== 202) {
    erro.textContent = pago.erro;
    return;
  }

  const forma = document.querySelector("input[name=forma]:checked").parentElement.textContent.trim();
  document.getElementById("resumo").textContent = `${forma} • ${formatar(pago.total)}`;

  if (pago.status === "PAGO") {
    document.getElementById("titulo-resultado").textContent = "Pagamento aprovado";
    document.getElementById("codigo").textContent = pago.codigo_retirada;
    document.getElementById("linha-codigo").classList.remove("escondido");
    document.getElementById("mensagem").textContent = "Mostre este código no balcão. Também vamos avisar no número informado.";
  } else {
    document.getElementById("titulo-resultado").textContent = "Pagamento em análise";
    document.getElementById("linha-codigo").classList.add("escondido");
    document.getElementById("mensagem").textContent = "Você não será cobrado de novo. Vamos avisar no número informado quando o pagamento for confirmado.";
  }

  carrinho = {};
  mostrarCarrinho();
  document.getElementById("resultado").classList.remove("escondido");
}

document.getElementById("confirmar").onclick = confirmar;
document.getElementById("unidade").onchange = carregarCardapio;
document.getElementById("telefone").oninput = formatarTelefone;
carregarCardapio();
