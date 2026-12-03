/* SVG 图表用字符串拼接后经 v-html 渲染，任何来自数据库的文本都必须转义，
   否则编辑角色可以往 date/名称里塞标记，在农场主浏览器里被当作 HTML 解析。 */
export function escapeHtml(v) {
  return String(v == null ? '' : v)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}
