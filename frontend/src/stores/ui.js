import { defineStore } from 'pinia'

/* 页面顶部动作区：页面在 onMounted 里注册按钮，布局负责渲染 */
export const useUiStore = defineStore('ui', {
  state: () => ({ action: null }),
  actions: {
    setAction(a) { this.action = a }
  }
})
