async function request(path, { method = "GET", body, token } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["X-Admin-Token"] = token;

  const resp = await fetch(path, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try {
    data = await resp.json();
  } catch {
    data = null;
  }
  if (!resp.ok) {
    throw new Error(data?.erro || `Erro ${resp.status} ao acessar ${path}`);
  }
  return data;
}

export const api = {
  listarEventos: () => request("/api/eventos/"),
  listarTodosEventos: () => request("/api/eventos/?todos=1"),
  criarEvento: (dados, token) => request("/api/eventos/", { method: "POST", body: dados, token }),
  inscricoesDoEvento: (id, token) => request(`/api/eventos/${id}/inscricoes/`, { token }),
  inscrever: (dados) => request("/api/inscricoes/", { method: "POST", body: dados }),
  buscarInscricao: (id) => request(`/api/inscricoes/${encodeURIComponent(id)}/`),
  cancelarInscricao: (id) => request(`/api/inscricoes/${encodeURIComponent(id)}/cancelar/`, { method: "POST", body: {} }),
  confirmarPresenca: (id, token) =>
    request(`/api/inscricoes/${encodeURIComponent(id)}/presenca/`, { method: "POST", body: {}, token }),
  relatorios: (token) => request("/api/relatorios/", { token }),
  validarCertificado: (codigo) => request(`/api/certificados/${encodeURIComponent(codigo)}/`),
  urlImpressao: (codigo) => `/api/certificados/${encodeURIComponent(codigo)}/imprimir/`,
};

export const formatarData = (iso) =>
  new Date(iso).toLocaleString("pt-BR", { dateStyle: "medium", timeStyle: "short" });

export const formatarMoeda = (valor) =>
  Number(valor).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

export const formatarPreco = (valor) => (Number(valor) === 0 ? "Gratuito" : formatarMoeda(valor));

// guarda as inscrições feitas neste navegador
const CHAVE = "minhas-inscricoes";
export const inscricoesSalvas = {
  listar() {
    try {
      return JSON.parse(localStorage.getItem(CHAVE)) || [];
    } catch {
      return [];
    }
  },
  adicionar(inscricao) {
    try {
      const atual = this.listar().filter((i) => i.id !== inscricao.id);
      atual.unshift({ id: inscricao.id, evento: inscricao.evento.titulo });
      localStorage.setItem(CHAVE, JSON.stringify(atual.slice(0, 20)));
    } catch {
      /* sem localStorage */
    }
  },
};
