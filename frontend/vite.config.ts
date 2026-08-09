import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // During `npm run dev`, forward API calls to the FastAPI service
      // (docker-compose publishes it on 8001). In production the built
      // static files are served by FastAPI itself, so /api is same-origin.
      '/api': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
    },
  },
})
