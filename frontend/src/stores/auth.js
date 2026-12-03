import { defineStore } from 'pinia'
import client from '../api/client'

/* 令牌存放策略（审计 2026-11-29 P3-6）：
   - access / refresh token 已由后端改为 HttpOnly + SameSite=Strict Cookie，
     JS 读不到，XSS 也偷不走；
   - media token 仍然需要拼进 <img src="?t=...">，只能留在 JS 侧，
     它只授权读取图片视频、12 小时过期，风险面被限制在"读媒体"这一件事；
   - CSRF 双提交令牌从 document.cookie 读取（它本来就是给 JS 读的）。 */
export const useAuthStore = defineStore('auth', {
  state: () => ({
    mediaToken: localStorage.getItem('tomato_media') || '',
    user: null,
    farms: [],
    activeFarmId: localStorage.getItem('tomato_farm') || ''
  }),
  getters: {
    // 登录态由 HttpOnly Cookie 持有，前端拿不到 access token，
    // 只用「是否已取到用户信息」判断，避免刷新页面后误判未登录。
    isLoggedIn: s => !!s.user,
    isAdmin: s => s.user?.role === 'admin',
    activeFarm: s => s.farms.find(f => f.id === s.activeFarmId) || s.farms[0] || null
  },
  actions: {
    setMediaToken(media) {
      this.mediaToken = media || ''
      if (media) localStorage.setItem('tomato_media', media)
      else localStorage.removeItem('tomato_media')
    },
    async login(username, password) {
      const r = await client.post('/auth/login', { username, password })
      this._afterAuth(r.data)
    },
    _afterAuth(data) {
      this.setMediaToken(data.media_token)
      this.user = data.user
      this.farms = data.farms || []
      this._ensureFarm()
    },
    async fetchMe() {
      const r = await client.get('/auth/me')
      this.user = { id: r.data.id, username: r.data.username, role: r.data.role || 'worker' }
      this.farms = r.data.farms || []
      this._ensureFarm()
    },
    _ensureFarm() {
      if (!this.farms.find(f => f.id === this.activeFarmId)) {
        this.setActiveFarm(this.farms[0]?.id || '')
      }
    },
    setActiveFarm(id) {
      this.activeFarmId = id
      localStorage.setItem('tomato_farm', id)
    },
    async logout() {
      // 让服务端清掉 HttpOnly Cookie——只清前端内存的话 Cookie 还在，
      // 重新打开页面就自动登录了。
      try {
        await client.post('/auth/logout', null, { _silent: true })
      } catch {
        /* 服务端不可达时也要清本地状态 */
      }
      this.mediaToken = ''
      this.user = null
      this.farms = []
      // 清掉选中农场，否则下次登录会带着上一个账号的 farmId 发请求（403）
      this.activeFarmId = ''
      localStorage.removeItem('tomato_media')
      localStorage.removeItem('tomato_farm')
    }
  }
})
