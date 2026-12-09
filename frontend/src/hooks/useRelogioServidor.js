import { useEffect, useState } from "react";
import { api } from "../api.js";

const FUSO = "America/Sao_Paulo";

// Relógio que segue a hora do SERVIDOR (mesma que vai para a marcação).
export function useRelogioServidor() {
  const [diferenca, setDiferenca] = useState(0);
  const [jornada, setJornada] = useState(null);
  const [agora, setAgora] = useState(() => new Date());

  useEffect(() => {
    const inicio = Date.now();
    api.get("/publico/info")
      .then((info) => {
        const latencia = (Date.now() - inicio) / 2;
        setDiferenca(new Date(info.agora).getTime() + latencia - Date.now());
        setJornada(info.jornada);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const id = setInterval(() => setAgora(new Date(Date.now() + diferenca)), 1000);
    setAgora(new Date(Date.now() + diferenca));
    return () => clearInterval(id);
  }, [diferenca]);

  const partes = Object.fromEntries(
    new Intl.DateTimeFormat("pt-BR", {
      timeZone: FUSO, hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
    }).formatToParts(agora).map((p) => [p.type, p.value])
  );
  const dataLonga = new Intl.DateTimeFormat("pt-BR", {
    timeZone: FUSO, weekday: "long", day: "2-digit", month: "long",
  }).format(agora).replace("-feira", "");

  return { hora: `${partes.hour}:${partes.minute}`, segundos: partes.second, dataLonga, jornada };
}
