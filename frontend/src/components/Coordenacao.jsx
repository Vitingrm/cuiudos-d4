import { useCallback, useEffect, useState } from "react";
import { api, formatarData } from "../api.js";
import { Alerta, StatusBadge } from "./Comuns.jsx";
import Relatorio from "./Relatorio.jsx";

const CHAVE_TOKEN = "token-coordenacao";

function lerToken() {
  try {
    return sessionStorage.getItem(CHAVE_TOKEN) || "";
  } catch {
    return "";
  }
}

export default function Coordenacao() {
  const [token, setToken] = useState(lerToken);
  const [rascunho, setRascunho] = useState("");

  function entrar(e) {
    e.preventDefault();
    try {
      sessionStorage.setItem(CHAVE_TOKEN, rascunho);
    } catch {
      /* ignorar */
    }
    setToken(rascunho);
  }

  function sair() {
    try {
      sessionStorage.removeItem(CHAVE_TOKEN);
    } catch {
      /* ignorar */
    }
    setToken("");
  }

  if (!token) {
    return (
      <section>
        <h2>Coordenação</h2>
        <form className="busca" onSubmit={entrar}>
          <input
            required
            type="password"
            placeholder="Token de coordenação"
            value={rascunho}
            onChange={(e) => setRascunho(e.target.value)}
          />
          <button type="submit">Entrar</button>
        </form>
      </section>
    );
  }

  return <PainelCoordenacao token={token} onSair={sair} />;
}

function PainelCoordenacao({ token, onSair }) {
  const [eventos, setEventos] = useState([]);
  const [relatorio, setRelatorio] = useState(null);
  const [eventoId, setEventoId] = useState("");
  const [erro, setErro] = useState("");

  const recarregar = useCallback(async () => {
    setErro("");
    try {
      const [ev, rel] = await Promise.all([api.listarTodosEventos(), api.relatorios(token)]);
      setEventos(ev.resultados);
      setRelatorio(rel);
    } catch (e) {
      setErro(e.message);
    }
  }, [token]);

  useEffect(() => {
    recarregar();
  }, [recarregar]);

  return (
    <section>
      <div className="cabecalho-secao">
        <h2>Coordenação</h2>
        <button className="link" onClick={onSair}>
          Sair
        </button>
      </div>
      <Alerta>{erro}</Alerta>

      {relatorio && <Relatorio dados={relatorio} />}

      <div className="duas-colunas">
        <NovoEvento token={token} onCriado={recarregar} />
        <div className="painel">
          <h3>Inscrições por evento</h3>
          <select value={eventoId} onChange={(e) => setEventoId(e.target.value)}>
            <option value="">Selecione um evento…</option>
            {eventos.map((e) => (
              <option key={e.id} value={e.id}>
                {e.titulo} ({formatarData(e.data_inicio)})
              </option>
            ))}
          </select>
          {eventoId && <ListaInscricoes key={eventoId} eventoId={eventoId} token={token} onAlterado={recarregar} />}
        </div>
      </div>
    </section>
  );
}

const EVENTO_VAZIO = { titulo: "", descricao: "", local: "", data_inicio: "", carga_horaria: 4, preco: "0", vagas: 50 };

function NovoEvento({ token, onCriado }) {
  const [form, setForm] = useState(EVENTO_VAZIO);
  const [erro, setErro] = useState("");
  const [ok, setOk] = useState("");
  const alterar = (campo) => (e) => setForm({ ...form, [campo]: e.target.value });

  async function enviar(e) {
    e.preventDefault();
    setErro("");
    setOk("");
    try {
      const evento = await api.criarEvento(form, token);
      setOk(`Evento "${evento.titulo}" criado.`);
      setForm(EVENTO_VAZIO);
      onCriado();
    } catch (ex) {
      setErro(ex.message);
    }
  }

  return (
    <form className="painel formulario" onSubmit={enviar}>
      <h3>Novo evento</h3>
      <label>
        Título
        <input required maxLength={200} value={form.titulo} onChange={alterar("titulo")} />
      </label>
      <label>
        Descrição
        <textarea rows={3} value={form.descricao} onChange={alterar("descricao")} />
      </label>
      <label>
        Local
        <input maxLength={200} value={form.local} onChange={alterar("local")} />
      </label>
      <label>
        Início
        <input required type="datetime-local" value={form.data_inicio} onChange={alterar("data_inicio")} />
      </label>
      <div className="linha">
        <label>
          Carga horária (h)
          <input required type="number" min="1" value={form.carga_horaria} onChange={alterar("carga_horaria")} />
        </label>
        <label>
          Preço (R$)
          <input required type="number" min="0" step="0.01" value={form.preco} onChange={alterar("preco")} />
        </label>
        <label>
          Vagas
          <input required type="number" min="1" value={form.vagas} onChange={alterar("vagas")} />
        </label>
      </div>
      <Alerta>{erro}</Alerta>
      <Alerta tipo="sucesso">{ok}</Alerta>
      <button type="submit">Criar evento</button>
    </form>
  );
}

function ListaInscricoes({ eventoId, token, onAlterado }) {
  const [inscricoes, setInscricoes] = useState(null);
  const [erro, setErro] = useState("");
  const [processando, setProcessando] = useState("");

  const carregar = useCallback(() => {
    api
      .inscricoesDoEvento(eventoId, token)
      .then((d) => setInscricoes(d.resultados))
      .catch((e) => setErro(e.message));
  }, [eventoId, token]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  async function presenca(id) {
    setErro("");
    setProcessando(id);
    try {
      const atualizada = await api.confirmarPresenca(id, token);
      if (atualizada.status !== "CONCLUIDA" && atualizada.motivo) setErro(atualizada.motivo);
      carregar();
      onAlterado();
    } catch (e) {
      setErro(e.message);
    } finally {
      setProcessando("");
    }
  }

  if (!inscricoes) return erro ? <Alerta>{erro}</Alerta> : <p>Carregando…</p>;

  return (
    <>
      <Alerta>{erro}</Alerta>
      {inscricoes.length === 0 && <p className="meta">Nenhuma inscrição.</p>}
      <ul className="lista">
        {inscricoes.map((i) => (
          <li key={i.id}>
            <div>
              <strong>{i.nome}</strong> <StatusBadge status={i.status} />
              <div className="meta">{i.email}</div>
              {i.certificado_codigo && (
                <div className="meta">
                  Certificado: <code>{i.certificado_codigo}</code>
                </div>
              )}
            </div>
            {i.status === "CONFIRMADA" && (
              <button onClick={() => presenca(i.id)} disabled={processando === i.id}>
                {i.presenca_confirmada ? "Reemitir certificado" : "Confirmar presença"}
              </button>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}
