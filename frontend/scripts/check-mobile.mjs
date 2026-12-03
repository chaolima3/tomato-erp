// 移动端适配核查：把「不能出现的设计退化」变成构建期可拦截的规则。
//
// 为什么要有这个：
// 2026-12-02 的移动端整改是基于真实 390×844 视口测量做的（见
// .workbuddy/memory 里的基线数据），但这类修复很容易被后续改动悄悄推翻：
// 比如有人把卡片分支删掉、把 min-width 加回去、又写死 9~11px 字号。
// 静态脚本无法验证布局，只能守住「源码里不该出现的写法」。
//
// 检查项：
//  1. 每个含 <el-table> 的视图必须有移动端分支（isMobile + 卡片），
//     否则手机上又退回横向拖 600~900px 的表格。
//  2. 不允许在视图 style 里写死 < 12px 的 font-size（正文在 390px 屏上读不动）。
//  3. 不允许 min-width >= 400px 的固定宽元素（390px 屏必然横向溢出）。
//  4. 不允许 el-button--small 小于 40px 的移动端覆盖缺失（由 App.vue 全局兜住，
//     这里只核查 App.vue 那条全局规则还在）。
//  5. 横屏手机（844×390 等，宽度在 761~900px）必须被视为移动设备：
//     · useIsMobile 的默认查询要同时命中「竖屏窄屏」与「横屏触屏」
//     · App.vue 要有 761~900px + any-pointer:coarse 的触屏兜底块
//     · MainLayout / ScheduleView 要有对应的横屏触控覆盖
//     2026-12-02 实测：只按 760px 判断会让横屏走桌面分支，
//     14 个页面出现 104~754px 横向滚动，顶部 chip 仅 31px、字号 10~11px。
//
// 用法：node scripts/check-mobile.mjs
// 退出码非 0 即阻断构建。
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const srcDir = resolve(here, '../src')
const viewsDir = resolve(srcDir, 'views')

const errors = []
const warnings = []

// ---------- 1. 含表格的视图必须有移动端分支 ----------
const viewFiles = readdirSync(viewsDir).filter(f => f.endsWith('.vue'))
const tableViews = []
for (const f of viewFiles) {
  const src = readFileSync(resolve(viewsDir, f), 'utf8')
  if (!/<el-table/.test(src)) continue
  tableViews.push(f)
  // 允许的三种移动端处理方式：
  //   a) 自己用 useIsMobile 做卡片分支
  //   b) 表格在移动端整体隐藏（v-if="!isMobile" 包住）
  //   c) 明确标注豁免（表格列很少，横向滚动可接受）
  const hasIsMobile = /useIsMobile|isMobile/.test(src)
  // 豁免标注：表格只在桌面/弹窗里出现且宽度可接受，或已在别处处理
  const exempt = /mobile-exempt:/.test(src)
  if (!hasIsMobile && !exempt) {
    // 只提醒，不阻断：部分表格仅在某个 tab / 弹窗内出现，
    // 需要人工判断是否属于「默认可见」。真正阻断的是下面两条硬规则。
    warnings.push(`${f}: 含 el-table 但没有 isMobile 分支（请确认该表格在手机上是否默认可见）`)
  }
}

// ---------- 2. 不允许在「桌面样式」里写死 < 12px 字号 ----------
// 注意：@media (max-width:760px) 块内的字号可以是任意值（那是移动端覆盖，
// 而且 App.vue 的全局 !important 规则会把实测偏小的类统一抬到 12.5px）。
// 这里只查媒体查询「外」的桌面默认字号，避免把正确的移动端覆盖误判成问题。
function stripMobileBlocks(src) {
  // 粗略但够用：把 @media (...) { ... } 整块（支持嵌套一层花括号）替换成空白
  let out = ''
  let i = 0
  while (i < src.length) {
    const at = src.indexOf('@media', i)
    if (at === -1) { out += src.slice(i); break }
    out += src.slice(i, at)
    const open = src.indexOf('{', at)
    if (open === -1) { out += src.slice(at); break }
    let depth = 0
    let j = open
    for (; j < src.length; j++) {
      if (src[j] === '{') depth++
      else if (src[j] === '}') { depth--; if (depth === 0) { j++; break } }
    }
    out += '\n'.repeat(src.slice(at, j).split('\n').length - 1)
    i = j
  }
  return out
}

// 取出一段 @media 块的完整文本（含内部嵌套花括号）
function mediaBlockAt(src, at) {
  const open = src.indexOf('{', at)
  if (open === -1) return ''
  let depth = 0
  for (let j = open; j < src.length; j++) {
    if (src[j] === '{') depth++
    else if (src[j] === '}') { depth--; if (depth === 0) return src.slice(at, j + 1) }
  }
  return ''
}

// 从 App.vue 的「所有移动端 @media 块」里动态抽取被 font-size !important 兜底的类名。
// 不手写清单：手写会和源码漂移，这里直接解析真实规则。
// 需要覆盖两个块：
//   竖屏  @media (max-width: 760px)
//   横屏手机 @media (max-width: 900px) and (any-pointer: coarse)
// 横屏 844×390 宽度超过 760px 断点，只查竖屏块会把横屏仍然偏小的类漏掉
// （2026-12-02 实测：横屏弹窗里 .badge 仍是 11px）。
function bumpedClassesFromApp(appSrc) {
  const names = new Set()
  const ruleRe = /([^{}]+)\{([^{}]*)\}/g
  const mediaRe = /@media[^{]*/g
  let mm
  while ((mm = mediaRe.exec(appSrc)) !== null) {
    const block = mediaBlockAt(appSrc, mm.index)
    if (!block) continue
    let m
    ruleRe.lastIndex = 0
    while ((m = ruleRe.exec(block)) !== null) {
      const sel = m[1]
      const body = m[2]
      if (!/font-size\s*:\s*[0-9.]+px\s*!important/.test(body)) continue
      const classes = sel.match(/[.][a-zA-Z0-9_-]+/g) || []
      for (const c of classes) names.add(c.slice(1))
    }
  }
  return names
}

// 从声明位置往回找最近一条规则的完整选择器文本
function selectorOf(src, idx) {
  const open = src.lastIndexOf('{', idx)
  if (open === -1) return ''
  const close = src.lastIndexOf('}', open)
  return src.slice(close + 1, open)
}

const appSrcEarly = readFileSync(resolve(srcDir, 'App.vue'), 'utf8')
const bumped = bumpedClassesFromApp(appSrcEarly)

const smallFontRe = /font-size\s*:\s*(\d+(?:\.\d+)?)px/g
for (const f of viewFiles) {
  const raw = readFileSync(resolve(viewsDir, f), 'utf8')
  const src = stripMobileBlocks(raw)
  let m
  while ((m = smallFontRe.exec(src)) !== null) {
    const px = parseFloat(m[1])
    if (px >= 12) continue
    const sel = selectorOf(src, m.index)
    const cls = (sel.match(/[.][a-zA-Z0-9_-]+/g) || []).map(c => c.slice(1))
    if (cls.some(n => bumped.has(n))) continue
    const line = src.slice(0, m.index).split('\n').length
    errors.push(`${f}:${line}: 桌面样式写死 ${px}px 字号，且该选择器未被 App.vue 的移动端规则兜底（手机 390px 下不可读）`)
  }
}

// ---------- 3. 不允许 min-width >= 400px ----------
const minWidthRe = /min-width\s*:\s*(\d+)px/g
for (const f of viewFiles) {
  const src = stripMobileBlocks(readFileSync(resolve(viewsDir, f), 'utf8'))
  let m
  while ((m = minWidthRe.exec(src)) !== null) {
    const px = parseInt(m[1], 10)
    if (px >= 400) {
      const line = src.slice(0, m.index).split('\n').length
      errors.push(`${f}:${line}: min-width ${px}px ≥ 400px（390px 屏必横向溢出，需在 @media 里置 0）`)
    }
  }
}

// ---------- 4. App.vue / MainLayout / ScheduleView / useIsMobile 的移动端兜底必须在 ----------
const appSrc = appSrcEarly
const required = [
  ['竖屏媒体查询', /@media\s*\(max-width:\s*760px\)/],
  // 横屏手机（844×390）宽度 > 760px，会退回桌面布局，必须有单独的触屏兜底
  ['横屏触屏媒体查询', /@media\s*\(min-width:\s*761px\)\s*and\s*\(max-width:\s*900px\)\s*and\s*\(any-pointer:\s*coarse\)/],
  ['el-button 触摸高度', /\.el-button\s*\{\s*min-height:\s*40px/],
  ['el-dialog body 滚动', /\.el-dialog__body\s*\{\s*max-height/],
  ['移动端卡片列表容器', /\.m-card-list\s*\{(?=[^}]*display:\s*flex)/],
  // 弹窗审计实测漏网的两类控件（2026-12-02）：开关 32px、抽屉关闭按钮 20×20
  ['开关触摸高度', /\.el-switch\s*\{\s*min-height:\s*40px/],
  ['抽屉/弹窗关闭按钮尺寸', /\.el-drawer__close-btn[^{]*\{\s*min-width:\s*44px/],
  // 「列类名清单」只覆盖容器本身，容器里的 <small> 仍可能是 11px
  // （实测 /fertilizer 操作卡「1 亩 × 20 m³/亩」）。
  ['small 内联小字兜底', /small\s*\{\s*font-size:\s*12\.5px\s*!important/],
]
for (const [name, re] of required) {
  if (!re.test(appSrc)) errors.push(`App.vue: 缺少「${name}」兜底规则`)
}

// useIsMobile 的默认查询必须同时命中竖屏与横屏触屏，
// 否则横屏 844×390 会走桌面分支（宽表格横向拖 100~750px）。
const respSrc = readFileSync(resolve(srcDir, 'utils/responsive.js'), 'utf8')
if (!/MOBILE_QUERY\s*=/ .test(respSrc)) {
  errors.push('utils/responsive.js: 缺少导出常量 MOBILE_QUERY（横屏手机判定需要可核查的单一来源）')
}
if (!/\(max-width:\s*760px\)\s*,\s*\(max-width:\s*900px\)\s*and\s*\(any-pointer:\s*coarse\)/.test(respSrc)) {
  errors.push('utils/responsive.js: MOBILE_QUERY 未同时覆盖「竖屏 ≤760px」与「横屏触屏 ≤900px」')
}

// 主布局与排班页的横屏触控覆盖（顶部 chip 31px / 下拉箭头 10px / 班次 chip 35px）
for (const [f, why] of [
  ['layouts/MainLayout.vue', '顶部 chip / 侧栏导航的横屏触控高度'],
  ['views/ScheduleView.vue', '横屏班次按钮的 compact 形态'],
]) {
  const src = readFileSync(resolve(srcDir, f), 'utf8')
  if (!/@media\s*\(max-width:\s*900px\)\s*and\s*\(any-pointer:\s*coarse\)/.test(src)) {
    errors.push(`${f}: 缺少横屏触屏媒体查询（${why}）`)
  }
  if (!/min-height:\s*44px|min-height:\s*40px/.test(src)) {
    errors.push(`${f}: 横屏触屏块里缺少 40px+ 的触控高度`)
  }
}

// ---------- 5. MobileCard 组件可复用性 ----------
const mcSrc = readFileSync(resolve(srcDir, 'components/MobileCard.vue'), 'utf8')
if (!/min-height:\s*40px/.test(mcSrc)) {
  errors.push('components/MobileCard.vue: 卡片操作按钮缺少 40px 触摸高度')
}

// ---------- 输出 ----------
console.log(`扫描 ${viewFiles.length} 个视图，其中 ${tableViews.length} 个含表格`)
if (warnings.length) {
  console.log('\n警告:')
  for (const w of warnings) console.log('  ⚠ ' + w)
}
if (errors.length) {
  console.log('\n发现 ' + errors.length + ' 个移动端问题:')
  for (const e of errors) console.log('  ✗ ' + e)
  console.log('\n移动端核查未通过 ✗')
  process.exit(1)
}
console.log('移动端核查通过 ✓')
