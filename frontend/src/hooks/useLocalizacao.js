import { useCallback, useEffect, useState } from "react";

// estado: "pedindo" | "ok" | "negado" | "indisponivel" | "timeout" | "sem_suporte" | "inseguro"
export function useLocalizacao({ automatico = true } = {}) {
  const [estado, setEstado] = useState("pedindo");
  const [coords, setCoords] = useState(null);

  const pedir = useCallback(() => {
    if (!window.isSecureContext) {
      setEstado("inseguro"); // celular só libera GPS em HTTPS
      return;
    }
    if (!("geolocation" in navigator)) {
      setEstado("sem_suporte");
      return;
    }
    setEstado("pedindo");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
          precisao: Math.round(pos.coords.accuracy),
        });
        setEstado("ok");
      },
      (erro) => {
        setCoords(null);
        setEstado(
          erro.code === erro.PERMISSION_DENIED ? "negado"
            : erro.code === erro.TIMEOUT ? "timeout" : "indisponivel"
        );
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 }
    );
  }, []);

  useEffect(() => {
    if (automatico) pedir();
  }, [automatico, pedir]);

  return { estado, coords, pedir };
}
