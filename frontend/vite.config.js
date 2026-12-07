import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run dev` serves the app on :5173 and forwards API calls to the FastAPI server on :8000.
// `npm run build` writes dist/, which FastAPI serves at http://localhost:8000/ (no Node needed to run).
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    proxy: { "/api": "http://localhost:8000", "/media": "http://localhost:8000" },
  },
  build: { outDir: "dist", emptyOutDir: true },
});
