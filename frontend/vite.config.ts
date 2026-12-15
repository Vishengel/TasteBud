import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const BACKEND = "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      // The FastAPI sub-apps (/event-scanner-api, /blend-api, ...) and the Spotify OAuth callback
      "^/[a-z-]+-api(/|$)": BACKEND,
      "/auth": BACKEND,
    },
  },
});
