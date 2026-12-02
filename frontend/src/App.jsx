import { useState } from "react";
import Eventos from "./components/Eventos.jsx";
import MinhaInscricao from "./components/MinhaInscricao.jsx";
import ValidarCertificado from "./components/ValidarCertificado.jsx";
import Coordenacao from "./components/Coordenacao.jsx";

const ABAS = [
  { id: "eventos", rotulo: "Eventos" },
  { id: "inscricao", rotulo: "Minha inscrição" },
  { id: "certificado", rotulo: "Validar certificado" },
  { id: "coordenacao", rotulo: "Coordenação" },
];

export default function App() {
  const [aba, setAba] = useState("eventos");
  const [inscricaoId, setInscricaoId] = useState("");

  function abrirInscricao(id) {
    setInscricaoId(id);
    setAba("inscricao");
  }

  return (
    <>
      <header className="topo">
        <div className="container">
          <h1>Eventos Acadêmicos</h1>
          <nav>
            {ABAS.map((a) => (
              <button
                key={a.id}
                className={aba === a.id ? "aba ativa" : "aba"}
                onClick={() => setAba(a.id)}
              >
                {a.rotulo}
              </button>
            ))}
          </nav>
        </div>
      </header>
      <main className="container">
        {aba === "eventos" && <Eventos onInscrito={abrirInscricao} />}
        {aba === "inscricao" && <MinhaInscricao idInicial={inscricaoId} />}
        {aba === "certificado" && <ValidarCertificado />}
        {aba === "coordenacao" && <Coordenacao />}
      </main>
      <footer className="container rodape">Nerds04 · D4 Eventos acadêmicos · T4 Docker Compose</footer>
    </>
  );
}
