import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "./api.js";

const SessaoContexto = createContext(null);

export function SessaoProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  const [carregando, setCarregando] = useState(true);

  const recarregar = useCallback(async () => {
    try {
      const dados = await api.get("/sessao");
      setUsuario(dados.usuario);
    } catch {
      setUsuario(null);
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    recarregar();
  }, [recarregar]);

  const sair = useCallback(async () => {
    await api.post("/logout").catch(() => {});
    setUsuario(null);
  }, []);

  return (
    <SessaoContexto.Provider value={{ usuario, setUsuario, carregando, recarregar, sair }}>
      {children}
    </SessaoContexto.Provider>
  );
}

export function useSessao() {
  return useContext(SessaoContexto);
}
