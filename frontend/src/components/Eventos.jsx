import { useEffect, useState } from "react";
import { api, formatarData, formatarPreco, inscricoesSalvas } from "../api.js";
import { Alerta } from "./Comuns.jsx";

export default function Eventos({ onInscrito }) {
  const [eventos, setEventos] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState("");
  const [selecionado, setSelecionado] = useState(null);

  useEffect(() => {
    api
      .listarEventos()
      .then((d) => setEventos(d.resultados))
      .catch((e) => setErro(e.message))
      .finally(() => setCarregando(false));
  }, []);

  if (selecionado) {
    return (
      <FormularioInscricao
        evento={selecionado}
        onVoltar={() => setSelecionado(null)}
        onConcluido={(inscricao) => {
          inscricoesSalvas.adicionar(inscricao);
          onInscrito(inscricao.id);
        }}
      />
    );
  }

  return (
    <section>
      <h2>Próximos eventos</h2>
      <Alerta>{erro}</Alerta>
      {carregando && <p>Carregando…</p>}
      {!carregando && !erro && eventos.length === 0 && <p>Nenhum evento disponível no momento.</p>}
      <div className="grade">
        {eventos.map((e) => (
          <article key={e.id} className="cartao">
            <h3>{e.titulo}</h3>
            <p className="meta">
              {formatarData(e.data_inicio)}
              {e.local && ` · ${e.local}`}
            </p>
            {e.descricao && <p>{e.descricao}</p>}
            <p className="meta">
              {e.carga_horaria}h · {formatarPreco(e.preco)} · {e.vagas_disponiveis} de {e.vagas} vagas
            </p>
            <button disabled={e.vagas_disponiveis === 0} onClick={() => setSelecionado(e)}>
              {e.vagas_disponiveis === 0 ? "Esgotado" : "Inscrever-se"}
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}

function FormularioInscricao({ evento, onVoltar, onConcluido }) {
  const pago = Number(evento.preco) > 0;
  const [form, setForm] = useState({ nome: "", email: "", documento: "", metodo: "CARTAO", cartao: "" });
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");

  const alterar = (campo) => (ev) => setForm({ ...form, [campo]: ev.target.value });

  async function enviar(ev) {
    ev.preventDefault();
    setErro("");
    setEnviando(true);
    try {
      const inscricao = await api.inscrever({
        evento_id: evento.id,
        nome: form.nome,
        email: form.email,
        documento: form.documento,
        pagamento: pago ? { metodo: form.metodo, cartao_numero: form.cartao } : null,
      });
      onConcluido(inscricao);
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="painel">
      <button className="link" onClick={onVoltar}>
        ← Voltar
      </button>
      <h2>Inscrição: {evento.titulo}</h2>
      <p className="meta">
        {formatarData(evento.data_inicio)} · {formatarPreco(evento.preco)}
      </p>
      <form onSubmit={enviar} className="formulario">
        <label>
          Nome completo
          <input required maxLength={200} value={form.nome} onChange={alterar("nome")} />
        </label>
        <label>
          E-mail
          <input required type="email" value={form.email} onChange={alterar("email")} />
        </label>
        <label>
          Documento (opcional)
          <input maxLength={20} value={form.documento} onChange={alterar("documento")} />
        </label>
        {pago && (
          <fieldset>
            <legend>Pagamento</legend>
            <label className="inline">
              <input type="radio" checked={form.metodo === "CARTAO"} onChange={() => setForm({ ...form, metodo: "CARTAO" })} />
              Cartão de crédito
            </label>
            <label className="inline">
              <input type="radio" checked={form.metodo === "PIX"} onChange={() => setForm({ ...form, metodo: "PIX" })} />
              Pix
            </label>
            {form.metodo === "CARTAO" && (
              <label>
                Número do cartão
                <input
                  required
                  inputMode="numeric"
                  placeholder="4111 1111 1111 1111"
                  value={form.cartao}
                  onChange={alterar("cartao")}
                />
                <small>Ambiente de testes: 4111 1111 1111 1111 aprova, 4000 0000 0000 0002 é recusado.</small>
              </label>
            )}
          </fieldset>
        )}
        <Alerta>{erro}</Alerta>
        <button type="submit" disabled={enviando}>
          {enviando ? "Processando…" : pago ? "Inscrever e pagar" : "Confirmar inscrição"}
        </button>
      </form>
    </section>
  );
}
