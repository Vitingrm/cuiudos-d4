import { formatarMoeda } from "../api.js";

export default function Relatorio({ dados }) {
  return (
    <div className="painel">
      <h3>Relatório</h3>
      <div className="indicadores">
        <div>
          <strong>{dados.totais.inscricoes_ativas}</strong>
          <span>inscrições ativas</span>
        </div>
        <div>
          <strong>{dados.totais.certificados}</strong>
          <span>certificados emitidos</span>
        </div>
        <div>
          <strong>{formatarMoeda(dados.totais.receita)}</strong>
          <span>receita confirmada</span>
        </div>
      </div>
      <div className="tabela-rolavel">
        <table>
          <thead>
            <tr>
              <th>Evento</th>
              <th>Ocupação</th>
              <th>Confirmadas</th>
              <th>Concluídas</th>
              <th>Presentes</th>
              <th>Canceladas</th>
              <th>Recusadas</th>
              <th>Receita</th>
            </tr>
          </thead>
          <tbody>
            {dados.eventos.map((e) => (
              <tr key={e.evento_id}>
                <td>{e.titulo}</td>
                <td>
                  {e.inscricoes_ativas}/{e.vagas} ({e.ocupacao_percentual.toLocaleString("pt-BR")}%)
                </td>
                <td>{e.confirmadas}</td>
                <td>{e.concluidas}</td>
                <td>{e.presentes}</td>
                <td>{e.canceladas}</td>
                <td>{e.pagamentos_recusados}</td>
                <td>{formatarMoeda(e.receita)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
