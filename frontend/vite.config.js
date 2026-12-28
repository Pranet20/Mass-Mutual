import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react(), {
    name: 'initial-js-budget',
    writeBundle(_, bundle) {
      const visited = new Set()
      function size(file) {
        const chunk = bundle[file]
        if (!chunk || chunk.type !== 'chunk' || visited.has(file)) return 0
        visited.add(file)
        return Buffer.byteLength(chunk.code) +
          chunk.imports.reduce((total, name) => total + size(name), 0)
      }
      const bytes = Object.values(bundle)
        .filter(chunk => chunk.type === 'chunk' && chunk.isEntry)
        .reduce((total, chunk) => total + size(chunk.fileName), 0)
      if (bytes > 300000) this.error(`Initial JS exceeds 300 KB (${bytes} bytes)`)
    }
  }],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      }
    }
  }
})
