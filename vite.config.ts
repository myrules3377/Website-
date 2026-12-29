import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => ({
  // GitHub Pages serves this repository under /Website-/.
  // Termux serves the built app from /, so use a separate mode name.
  base: mode === "termux" ? "/" : "/Website-/",
  plugins: [react()],
  server: { host: "0.0.0.0" }
}));
