import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { i18n } from './i18n'

/* 审计 2026-11-29 P3-4：不再整体 app.use(ElementPlus)。
   组件由 unplugin-vue-components 按需自动引入（模板里出现哪个就打包哪个），
   中文语言包在 App.vue 里用 el-config-provider 注入（原来靠 app.use 的 locale 选项）。 */
const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(i18n)
app.mount('#app')
