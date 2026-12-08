import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Конфігурація Vite для локальної розробки та production-збірки Chess Hub
// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Проксіювання запитів REST API до локального сервера FastAPI
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      // Проксіювання WebSocket-з'єднань для мультиплеєра (Етап 3)
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true,
        changeOrigin: true,
      },
    },
  },
})
