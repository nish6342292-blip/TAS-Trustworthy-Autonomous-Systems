import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      '/health': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    // Keep styles associated with their async route/scene chunks.
    cssCodeSplit: true,
    // Vite 8 uses Rolldown; use its native code-splitting API rather than
    // the deprecated Rollup manualChunks option.
    rolldownOptions: {
      output: {
        codeSplitting: {
          minSize: 20_000,
          groups: [
            {
              name: 'react-vendor',
              test: /node_modules[\\/](react|react-dom|scheduler)[\\/]/,
              priority: 30,
            },
            {
              name: 'three-vendor',
              test: /node_modules[\\/](?:three|three-stdlib|troika-three-[^\\/]+|@react-three)[\\/]/,
              priority: 25,
            },
            {
              name: 'charts-vendor',
              test: /node_modules[\\/](?:recharts|victory-vendor|d3-[^\\/]+)[\\/]/,
              priority: 20,
            },
            {
              name: 'ui-vendor',
              test: /node_modules[\\/](?:lucide-react|framer-motion|motion)[\\/]/,
              priority: 10,
            },
          ],
        },
      },
    },
  },
})
