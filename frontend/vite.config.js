import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'

export default defineConfig({
  // frontendRoute drives three things at once: the dev-server banner, the
  // production asset base (/assets/taskrail/frontend/), and where the built
  // index.html is copied to (../taskrail/www/taskrail.html), which is what
  // makes the website_route_rules entry in hooks.py resolve.
  plugins: [
    frappeui({
      frontendRoute: '/taskrail',
      // Explicit paths also work outside a Bench or in a differently named clone.
      buildConfig: {
        outDir: '../taskrail/public/frontend',
        indexHtmlPath: '../taskrail/www/taskrail.html',
        baseUrl: '/assets/taskrail/frontend/',
      },
    }),
    vue(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
})
