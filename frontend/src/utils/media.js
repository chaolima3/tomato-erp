/* 媒体 URL 统一构造：
   - 只用 media token（12h、仅媒体权限），绝不回退到 access token；
   - 只接受服务端生成的 /media/... 相对路径，防止把 token 发给外站。 */
import { useAuthStore } from '../stores/auth'

export function mediaUrl(path) {
  const p = String(path || '')
  if (!p.startsWith('/media/')) return ''
  const auth = useAuthStore()
  if (!auth.mediaToken) return ''
  return p + '?t=' + encodeURIComponent(auth.mediaToken)
}
