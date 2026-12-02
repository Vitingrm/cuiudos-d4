import { useEffect, useState } from "react";
import { api, inscricoesSalvas } from "../api.js";
import { Alerta, Historico, StatusBadge } from "./Comuns.jsx";

export default function MinhaInscricao({ idInicial }) {
  const [id, setId] = useState(idInicial || "");
  const [inscricao, setInscricao] = useState(null);
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const salvas = inscricoesSalvas.listar();

  async function buscar(alvo) {
    const valor = (alvo ?? id).trim();
    if (!valor) return;
    setId(valor);
    setErro("");
    setOcupado(true);
    try {
      setInscricao(await api.buscarInscricao(valor));
    } catch (e) {
      setInscricao(null);
      setErro(e.message);
    } finally {
      setOcupado(false);
    }
  }

  useEffect(() => {
    if (idInicial) buscar(idInicial);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idInicial]);

  async function cancelar() {
    if (!window.confirm("Cancelar esta inscrição? O pagamento será estornado.")) return;
    setErro("");
    setOcupado(true);
    try {
      setInscricao(await api.cancelarInscricao(inscricao.id));
    } catch (e) {
      setErro(e.message);
    } finally {
      setOcupado(false);
    }
  }

  const podeCancelar = inscricao && ["PENDENTE", "CONFIRMADA"].includes(inscricao.status);

  return (
    <section>
      <h2>Minha inscrição</h2>
      <form
        className="busca"
        onSubmit={(e) => {
          e.preventDefault();
          buscar();
        }}
      >
        <input placeholder="Código da inscrição" value={id} onChange={(e) => setId(e.target.value)} />
        <button type="submit" disabled={ocupado}>
          Consultar
        </button>
      </form>
      {salvas.length > 0 && (
        <p className="meta">
          Inscrições feitas neste navegador:{" "}
          {salvas.map((s) => (
            <button key={s.id} className="link" onClick={() => buscar(s.id)}>
              {s.evento}
            </button>
          ))}
        </p>
      )}
      <Alerta>{erro}</Alerta>

      {inscricao && (
        <article className="painel">
          <h3>
            {inscricao.evento.titulo} <StatusBadge status={inscricao.status} />
          </h3>
          <dl className="dados">
            <dt>Participante</dt>
            <dd>
              {inscricao.nome} ({inscricao.email})
            </dd>
            <dt>Código</dt>
            <dd>
              <code>{inscricao.id}</code>
            </dd>
            <dt>Presença</dt>
            <dd>{inscricao.presenca_confirmada ? "Confirmada" : "Ainda não registrada"}</dd>
          </dl>
          <Alerta tipo="info">{inscricao.motivo}</Alerta>
          {inscricao.certificado_codigo && (
            <p>
              Certificado emitido: <code>{inscricao.certificado_codigo}</code> ·{" "}
              <a href={api.urlImpressao(inscricao.certificado_codigo)} target="_blank" rel="noreferrer">
                Visualizar / imprimir
              </a>
            </p>
          )}
          {podeCancelar && (
            <button className="perigo" onClick={cancelar} disabled={ocupado}>
              Cancelar inscrição
            </button>
          )}
          <h4>Rastreamento da transação</h4>
          <Historico itens={inscricao.historico} />
        </article>
      )}
    </section>
  );
}
