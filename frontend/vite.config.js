import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// mesmo roteamento do nginx, pra rodar com npm run dev
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api/certificados": process.env.CERTIFICADOS_URL || "http://localhost:8003",
      "/api": process.env.INSCRICAO_URL || "http://localhost:8001",
    },
  },
});
