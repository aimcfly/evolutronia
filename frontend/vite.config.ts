import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// El proxy evita CORS en desarrollo: el frontend llama a /api y Vite lo
// reenvía al backend FastAPI (puerto 8000).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
  },
})
