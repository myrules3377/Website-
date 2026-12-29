import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => ({
  // GitHub Pages serves this repository under /Website-/.
  // The Termux local server serves the built app from /, so use a local mode.
  base: mode === "local" ? "/" : "/Website-/",
  plugins: [react()],
  server: { host: "0.0.0.0" }
}));
