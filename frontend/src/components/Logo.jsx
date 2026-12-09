import { useState } from "react";

// Usa public/img/logo.png quando existir; senão mostra as iniciais "OT".
export default function Logo() {
  const [semImagem, setSemImagem] = useState(false);
  return (
    <div className="logo">
      <div className="logo-marca">
        {semImagem ? <b>OT</b> : <img src="/img/logo.png" alt="" onError={() => setSemImagem(true)} />}
      </div>
      <div className="logo-txt">
        Orga Ponto<small>Orga Tecnologia</small>
      </div>
    </div>
  );
}
