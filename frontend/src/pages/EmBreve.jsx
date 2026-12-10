import BarraAbas from "../components/BarraAbas.jsx";

// Abas que chegam no passo 8 (histórico e justificativas).
export default function EmBreve({ titulo }) {
  return (
    <div className="app-func">
      <main className="conteudo-func" style={{ paddingTop: 28 }}>
        <h1 className="titulo-tela">{titulo}</h1>
        <p className="dica">Esta tela chega no próximo passo.</p>
      </main>
      <BarraAbas />
    </div>
  );
}
