/* 手写图表的几何工具（SVG 环形图 / 平滑曲线） */
import { escapeHtml } from './escape'

export function polar(cx, cy, r, deg) {
  const a = (deg - 90) * Math.PI / 180
  return { x: cx + r * Math.cos(a), y: cy + r * Math.sin(a) }
}

/* 环形图单段弧的 path d（不含颜色/线宽），便于组件按数据渲染 */
export function arcPath(cx, cy, r, a0, a1) {
  if (a1 - a0 >= 359.9) a1 = a0 + 359.9
  const p0 = polar(cx, cy, r, a0), p1 = polar(cx, cy, r, a1)
  const large = (a1 - a0) > 180 ? 1 : 0
  return `M ${p0.x.toFixed(2)} ${p0.y.toFixed(2)} A ${r} ${r} 0 ${large} 1 ${p1.x.toFixed(2)} ${p1.y.toFixed(2)}`
}

export function arcSeg(cx, cy, r, a0, a1, color) {
  return `<path d="${arcPath(cx, cy, r, a0, a1)}" fill="none" stroke="${escapeHtml(color)}" stroke-width="30" stroke-linecap="butt"/>`
}

/*
 * 三次曲线（后续积温/菜价折线复用）
 *
 * 采用 Fritsch–Carlson 单调三次插值：先按弦长加权求各点切线，再把切线限制在
 * 相邻区间斜率的 3 倍以内（并保证同号）。对每个区间 [p1, p2]，贝塞尔控制点
 * 的 y 一定落在 [min(y1,y2), max(y1,y2)] 内，而三次贝塞尔的曲线又落在控制点
 * 的凸包内 —— 因此曲线不会画出数据里不存在的峰谷（原始 Catmull-Rom 均匀参数化
 * 在点间距不均时会过冲，例如 50→120 的台阶会被压到 44.8 / 抬到 125.2）。
 */
export function smoothPath(pts) {
  if (!pts || pts.length < 2) return ''
  const n = pts.length
  const h = new Array(n - 1)
  const s = new Array(n - 1)
  for (let i = 0; i < n - 1; i++) {
    const dx = pts[i + 1].x - pts[i].x
    h[i] = dx
    s[i] = dx ? (pts[i + 1].y - pts[i].y) / dx : 0
  }
  const m = new Array(n)
  m[0] = s[0]
  m[n - 1] = s[n - 2]
  for (let i = 1; i < n - 1; i++) {
    // 极值点（左右斜率异号或为 0）切线取 0，避免在峰谷处继续外冲
    if (s[i - 1] === 0 || s[i] === 0 || s[i - 1] * s[i] < 0) { m[i] = 0; continue }
    const denom = h[i - 1] + h[i]
    // 相邻两点 x 完全重合（h 全为 0）时没有可用弦长权重
    m[i] = denom ? (s[i - 1] * h[i] + s[i] * h[i - 1]) / denom : 0
  }
  // 把每个点的切线限制在它所参与的两个区间允许的范围内
  for (let i = 0; i < n; i++) {
    if (i > 0) m[i] = clampTangent(m[i], s[i - 1])
    if (i < n - 1) m[i] = clampTangent(m[i], s[i])
  }
  let d = 'M ' + pts[0].x.toFixed(1) + ' ' + pts[0].y.toFixed(1)
  for (let i = 0; i < n - 1; i++) {
    const p1 = pts[i]
    const p2 = pts[i + 1]
    const c1x = p1.x + h[i] / 3
    const c1y = p1.y + m[i] * h[i] / 3
    const c2x = p2.x - h[i] / 3
    const c2y = p2.y - m[i + 1] * h[i] / 3
    d += ' C ' + c1x.toFixed(1) + ' ' + c1y.toFixed(1) + ', ' + c2x.toFixed(1) + ' ' + c2y.toFixed(1) + ', ' + p2.x.toFixed(1) + ' ' + p2.y.toFixed(1)
  }
  return d
}

/* 使切线落在区间斜率允许的 [0, 3s]（s>0）或 [3s, 0]（s<0）内，保证控制点不越过端点 */
function clampTangent(m, s) {
  if (s === 0) return 0
  return s > 0
    ? Math.min(3 * s, Math.max(0, m))
    : Math.min(0, Math.max(3 * s, m))
}
