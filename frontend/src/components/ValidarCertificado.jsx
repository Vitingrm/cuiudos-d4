import { useState } from "react";
import { api, formatarData } from "../api.js";
import { Alerta } from "./Comuns.jsx";

export default function ValidarCertificado() {
  const [codigo, setCodigo] = useState("");
  const [resultado, setResultado] = useState(null);
  const [erro, setErro] = useState("");

  async function validar(e) {
    e.preventDefault();
    setErro("");
    setResultado(null);
    try {
      setResultado(await api.validarCertificado(codigo.trim()));
    } catch (ex) {
      setErro(ex.message);
    }
  }

  return (
    <section>
      <h2>Validar certificado</h2>
      <form className="busca" onSubmit={validar}>
        <input required placeholder="Código de validação" value={codigo} onChange={(e) => setCodigo(e.target.value)} />
        <button type="submit">Validar</button>
      </form>
      <Alerta>{erro}</Alerta>
      {resultado?.valido && (
        <article className="painel">
          <Alerta tipo="sucesso">Certificado válido.</Alerta>
          <dl className="dados">
            <dt>Participante</dt>
            <dd>{resultado.participante_nome}</dd>
            <dt>Evento</dt>
            <dd>{resultado.evento_titulo}</dd>
            <dt>Data</dt>
            <dd>{new Date(resultado.data_evento + "T12:00:00").toLocaleDateString("pt-BR")}</dd>
            <dt>Carga horária</dt>
            <dd>{resultado.carga_horaria}h</dd>
            <dt>Emitido em</dt>
            <dd>{formatarData(resultado.emitido_em)}</dd>
          </dl>
          <a href={api.urlImpressao(resultado.codigo)} target="_blank" rel="noreferrer">
            Visualizar / imprimir
          </a>
        </article>
      )}
    </section>
  );
}
