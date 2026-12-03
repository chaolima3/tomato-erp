// CSV 导出公共工具（审计 2026-12-02 P3-33）。
// Excel/LibreOffice 会把以 = + - @ 开头（或制表符/回车开头）的文本单元格
// 当公式执行（DDE 下载、数据外带钓鱼）。前置单引号使其按纯文本显示；
// 数字类型（number）不受影响，保持原值。
export function csvSafe(v) {
  const s = String(v ?? '')
  return /^[=+\-@\t\r]/.test(s) ? "'" + s : s
}

export function csvRow(cells) {
  return cells.map(c => `"${csvSafe(c).replace(/"/g, '""')}"`).join(',')
}