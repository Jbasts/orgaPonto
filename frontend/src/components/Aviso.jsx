import Icone from "./Icone.jsx";

const iconePorTom = { ok: "check", warn: "alert", err: "alert", info: "info" };

export default function Aviso({ tom = "info", icone, children, ...resto }) {
  return (
    <div className={`aviso ${tom}`} role={tom === "err" ? "alert" : "status"} {...resto}>
      <Icone nome={icone || iconePorTom[tom]} tamanho={16} />
      <div>{children}</div>
    </div>
  );
}
