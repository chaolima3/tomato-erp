import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

export default defineConfig({
  plugins: [
    vue(),
    // 审计 2026-11-29 P3-4：按需引入 element-plus。
    // 以前 main.js 整体 app.use(ElementPlus)，把 70+ 个组件全打进一个 940KB 的
    // chunk（vite 一直在报 500KB 告警），而项目实际只用到 28 个。
    // 改成模板组件自动按需引入 + 逐组件样式，JS 与 CSS 都只留用得上的部分。
    Components({
      resolvers: [ElementPlusResolver()],
      dts: false
    })
  ],
  build: {
    // 框架与 UI 库拆成可长期缓存的独立 chunk
    rollupOptions: {
      output: {
        manualChunks: {
          vue: ['vue', 'vue-router', 'pinia'],
          axios: ['axios']
        }
      }
    },
    chunkSizeWarningLimit: 600
  },
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true }
    }
  }
})
