import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

// Dev: Vite sirve en :5173 y la plantilla de Django (django-vite) apunta ahí.
// Producción: `npm run build` escribe en backend/static/vite; collectstatic lo copia y WhiteNoise lo sirve.
export default defineConfig({
  plugins: [vue()],
  base: "/static/vite/",
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    cors: true,
    origin: "http://localhost:5173",
  },
  build: {
    outDir: "../backend/static/vite",
    emptyOutDir: true,
    manifest: "manifest.json",
    rollupOptions: { input: "src/main.ts" },
  },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.ts"],
  },
});
