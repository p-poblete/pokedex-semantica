import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const API = "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/especies": API, "/equipos": API, "/consultas": API, "/procedencia": API, "/razonamiento": API } },
});
