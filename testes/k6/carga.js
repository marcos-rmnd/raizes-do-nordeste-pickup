import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: 50,
  duration: "5m",
  thresholds: {
    http_req_duration: ["p(95)<2000"],
  },
};

const URL = __ENV.URL || "http://127.0.0.1:5000";

export default function () {
  const pedido = JSON.stringify({
    canal: "PICKUP",
    unidade_id: 1,
    telefone: "(81) 90000-0000",
    itens: [{ produto_id: 1, quantidade: 1 }],
  });
  const resposta = http.post(`${URL}/pedidos`, pedido, {
    headers: { "Content-Type": "application/json" },
  });
  check(resposta, {
    "pedido criado": (r) => r.status === 201,
    "tem X-Request-ID": (r) => r.headers["X-Request-Id"] !== undefined,
  });
  sleep(1);
}