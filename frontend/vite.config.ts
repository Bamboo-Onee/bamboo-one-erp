import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Alvo do proxy: dentro do Docker usa o nome do serviço do backend
// (ex.: http://backend:8000); fora, cai no localhost.
const apiTarget = process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
    // Proxy: o frontend chama caminhos relativos (/api/...) e o dev server
    // repassa para o backend. Sem cross-origin, sem depender de CORS.
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true
      }
    },
    // Polling: hot reload não funciona com bind mount no Docker (Windows/macOS)
    // sem forçar a sondagem dos arquivos.
    watch: {
      usePolling: true,
      interval: 300
    },
    // Porta que o navegador usa para conectar no HMR (porta publicada no host).
    hmr: {
      clientPort: Number(process.env.FRONTEND_PORT) || 5173
    }
  },
  // Mesmo proxy no modo preview (build servido pelo Vite).
  preview: {
    proxy: {
      '/api': { target: apiTarget, changeOrigin: true }
    }
  }
});
