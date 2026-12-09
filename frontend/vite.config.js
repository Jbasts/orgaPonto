import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Em dev o Vite (5173) repassa /api e /health para o Flask (5000): mesma origem,
// então o cookie de sessão e o CSRF funcionam igual à produção.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      "/api": "http://localhost:5000",
      "/health": "http://localhost:5000",
    },
  },
  build: { outDir: "dist", emptyOutDir: true },
});
