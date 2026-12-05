import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        // Separa las librerías de terceros del código propio: cambian poco y el
        // navegador las guarda en caché entre versiones de la aplicación.
        manualChunks(id) {
          if (!id.includes('node_modules')) return

          if (id.includes('@clerk')) return 'clerk'
          if (/node_modules\/(react|react-dom|scheduler)\//.test(id)) return 'react'
        },
      },
    },
  },
})
