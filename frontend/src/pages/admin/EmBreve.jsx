import { TopoAdmin } from "../../components/LayoutAdmin.jsx";

// Telas do admin que chegam nos próximos passos.
export default function EmBreve({ titulo, passo }) {
  return (
    <>
      <TopoAdmin titulo={titulo} />
      <main className="adm-conteudo">
        <div className="adm-painel adm-vazio">Esta tela chega no passo {passo}.</div>
      </main>
    </>
  );
}
