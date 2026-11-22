import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// La API Flask (backend/) corre en el puerto 5000. Vite reenvía /api y /salud para que el navegador
// vea un solo origen: la cookie de sesión funciona sin CORS (RNF-19).
const API = process.env.VITE_API_URL || 'http://localhost:5000';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Polling: el watcher nativo no detecta cambios en rutas con caracteres como «ñ».
    watch: { usePolling: true, interval: 300 },
    proxy: { '/api': API, '/salud': API },
  },
  preview: { port: 4173, proxy: { '/api': API, '/salud': API } },
});
