import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the API runs separately, started with `make serve`.
const api = "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/ask": api, "/repos": api } },
});
