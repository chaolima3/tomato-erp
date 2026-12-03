import axios from 'axios'
import { ElMessage } from 'element-plus/es/components/message/index'
import { useAuthStore } from '../stores/auth'
import { i18n } from '../i18n'

/* 全局提示走 i18n：client.js 不在组件树里，拿不到 useI18n 的 t，
   直接读 i18n.global.t。以前这些文案硬编码中文，英文界面下 401/网络错误
   全弹中文（审计 D_i18n.md C.4）。 */
const tt = (key, args) => i18n.global.t(key, args || {})

const client = axios.create({ baseURL: '/api', timeout: 15000, withCredentials: true })

/* 刷新单飞：并发 401 只发一次 /auth/refresh，其余请求等同一个 Promise。
   以前每个 401 各自刷新，而刷新会轮换 refresh token，
   第 2..N 个请求拿的是已消费的旧 token → 用户被随机踢下线。 */
let refreshPromise = null
let redirecting = false

function doRedirect() {
  if (redirecting) return
  redirecting = true
  if (location.pathname !== '/login') location.href = '/login'
}

function isAuthEndpoint(url) {
  return !!url && (url.includes('/auth/login') || url.includes('/auth/refresh'))
}

function serverDetail(err) {
  return err?.response?.data?.detail || ''
}

/* CSRF 双提交令牌（审计 2026-11-29 P3-6）：
   access token 搬进 HttpOnly Cookie 后，浏览器会自动带上 Cookie，
   跨站伪造的写请求也可能带上来 → 必须校验 CSRF 令牌。
   后端下发非 HttpOnly 的 tomato_csrf Cookie，这里读出来放进 X-CSRF-Token 头；
   跨站脚本读不到别的源的 Cookie，伪造不出这个头。 */
function readCookie(name) {
  const hit = document.cookie.split('; ').find(c => c.startsWith(name + '='))
  if (!hit) return ''
  /* 审计 2026-11-30 L7：损坏的 cookie 值（如非法 % 序列）会让 decodeURIComponent
     抛 URIError → 请求拦截器崩溃 → 所有请求发不出去。失败时视为无 cookie。 */
  try {
    return decodeURIComponent(hit.slice(name.length + 1))
  } catch {
    return ''
  }
}

client.interceptors.request.use(cfg => {
  const auth = useAuthStore()
  if (auth.activeFarmId) cfg.headers['X-Farm-Id'] = auth.activeFarmId
  const method = (cfg.method || 'get').toUpperCase()
  if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS') {
    const csrf = readCookie('tomato_csrf')
    if (csrf) cfg.headers['X-CSRF-Token'] = csrf
  }
  return cfg
})

client.interceptors.response.use(
  r => r,
  async err => {
    const auth = useAuthStore()
    const orig = err.config || {}
    const status = err.response?.status

    // CSRF 令牌缺失或不匹配：会话不可用，清状态回登录页
    if (status === 403 && String(serverDetail(err)).includes('CSRF')) {
      await auth.logout()
      if (!orig._silent) ElMessage.error(tt('appMsg.sessionInvalid'))
      doRedirect()
      return Promise.reject(err)
    }

    if (status === 401 && orig && !orig._retried && !isAuthEndpoint(orig.url)) {
      orig._retried = true
      if (!refreshPromise) {
        // 审计 H10：以前 .catch(() => false) 丢掉原因，随后用「原始请求是否 401」判断
        // 刷新是否被拒——而进入这个分支的前提就是 401，判定恒真，
        // 结果 refresh 网络超时也会把用户踢下线。现在把刷新本身的响应状态带出来。
        // refresh token 现在在 HttpOnly Cookie 里，请求体不再带 token。
        refreshPromise = client
          .post('/auth/refresh', {})
          .then(r => {
            auth.setMediaToken(r.data.media_token)
            return { ok: true, rejected: false }
          })
          .catch(err2 => ({ ok: false, rejected: err2?.response?.status === 401 || err2?.response?.status === 403 }))
          .finally(() => { refreshPromise = null })
      }
      const result = await refreshPromise
      if (result.ok) return client(orig)
      // 只有刷新被服务端明确拒绝（401/403）才说明会话真的失效；
      // 网络超时/断网不能把用户踢下线，否则弱网下丢未保存的表单
      if (result.rejected) {
        await auth.logout()
        if (!orig._silent) ElMessage.error(tt('appMsg.sessionExpired'))
        doRedirect()
      } else if (!orig._silent) {
        ElMessage.error(tt('appMsg.networkUnstable'))
      }
      return Promise.reject(err)
    }

    // 刷新接口本身返回 401（refresh token 失效）：清除失效登录态并跳登录页
    if (status === 401 && auth.isLoggedIn && !orig.url?.includes('/auth/login')) {
      await auth.logout()
      doRedirect()
    }

    if (!err.response) {
      const msg = err.code === 'ECONNABORTED'
        ? tt('appMsg.timeout')
        : tt('appMsg.networkFailed')
      if (!orig._silent) ElMessage.error(msg)
    } else if (!orig._silent) {
      // 以前只提示 403，400/404/409/422/500 全部静默，
      // 后端加了校验以后用户会看到"点了没反应"，这里统一把服务端 detail 带出来
      const detail = serverDetail(err)
      if (detail) {
        ElMessage.error(detail)
      } else if (status >= 500) {
        ElMessage.error(tt('appMsg.serverError'))
      } else if (status === 403) {
        ElMessage.error(tt('appMsg.forbidden'))
      }
    }
    return Promise.reject(err)
  }
)

export default client
