export function fmtMoney(n) {
  n = +n || 0
  const sign = n < 0 ? '-' : ''
  return sign + '¥' + Math.abs(n).toLocaleString('zh-CN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })
}

export function today() {
  const d = new Date()
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
}

/* 给本地日期加 n 天，返回 YYYY-MM-DD（不要用 toISOString：它按 UTC，中国时区会少一天）
 *
 * 非法输入（空串 / 非日期串 / 2026-13-01）以前会返回 "NaN-NaN-NaN" 并直接渲染到界面。
 * 现在返回空串，让调用方按"没有日期"处理，而不是显示一串 NaN。
 */
export function addDays(dateStr, n) {
  const d = new Date(String(dateStr ?? '') + 'T00:00:00')
  if (Number.isNaN(d.getTime())) return ''
  d.setDate(d.getDate() + Number(n || 0))
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
}
