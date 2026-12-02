const ROTULOS = {
  PENDENTE: "Pendente",
  CONFIRMADA: "Confirmada",
  PAGAMENTO_RECUSADO: "Pagamento recusado",
  CANCELADA: "Cancelada",
  CONCLUIDA: "Concluída",
};

export function StatusBadge({ status }) {
  return <span className={`badge badge-${status.toLowerCase()}`}>{ROTULOS[status] || status}</span>;
}

export function Alerta({ tipo = "erro", children }) {
  if (!children) return null;
  return <div className={`alerta alerta-${tipo}`}>{children}</div>;
}

export function Historico({ itens }) {
  if (!itens?.length) return null;
  return (
    <ol className="historico">
      {itens.map((h, i) => (
        <li key={i} className={`passo passo-${h.resultado.toLowerCase()}`}>
          <strong>{h.etapa}</strong> · {h.resultado}
          {h.detalhe && <span className="detalhe">: {h.detalhe}</span>}
          <time>{new Date(h.criado_em).toLocaleString("pt-BR")}</time>
        </li>
      ))}
    </ol>
  );
}
