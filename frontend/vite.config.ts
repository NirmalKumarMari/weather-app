import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Design decision: in development Vite proxies /api to FastAPI, so the browser
// talks to a single origin (no CORS setup needed and no hard-coded backend URL
// in the code). For a separate deployment, set VITE_API_BASE instead.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: process.env.VITE_PROXY_TARGET ?? 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
})
