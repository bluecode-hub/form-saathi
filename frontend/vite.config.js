import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In local mode the browser calls /api on the Vite server,
// which passes the request on to FastAPI on port 8000.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
});
