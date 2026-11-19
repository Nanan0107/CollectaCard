import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // Polling: el watcher nativo no detecta cambios en rutas con caracteres como «ñ».
  server: { port: 5173, watch: { usePolling: true, interval: 300 } },
});
