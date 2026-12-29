import { fileURLToPath, URL } from "node:url";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

// changeOrigin: false нужен, чтобы Django видел тот же адрес, что и браузер, иначе он отклонит запросы (CSRF).
const django = { target: process.env.CODECLASS_API || "http://127.0.0.1:8000", changeOrigin: false };

export default defineConfig(({ command }) => ({
  plugins: [vue()],
  base: command === "build" ? "/static/" : "/",     // собранные файлы раздаёт Django
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: { port: 5173, proxy: { "/api": django, "/static": django } },
}));
