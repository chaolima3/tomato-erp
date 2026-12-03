// 构建产物自检：确认每个视图 chunk 都能正常加载、入口无异常。
//
// 为什么要有这个：element-plus 改按需引入后，如果某个组件的深层路径写错
// （比如 element-plus/es/components/message 少了 /index），构建能过、
// 运行时那个 chunk 才炸。构建完立刻把每个 chunk 导一遍，问题当场暴露。
//
// 注意：完整的 DOM 渲染断言需要真实浏览器；本机没有可用浏览器，
// 渲染层面的检查请用 components.mjs（组件解析 + 主题变量）。
//
// 用法：node scripts/check-bundle.mjs
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { register } from 'node:module'

// .css 导入在 Node 里会直接报错（浏览器里由 Vite 注入 <link>），短路掉
register('./css-stub-loader.mjs', import.meta.url)

const here = dirname(fileURLToPath(import.meta.url))
const distDir = resolve(here, '../dist')

let html
try {
  html = readFileSync(resolve(distDir, 'index.html'), 'utf-8')
} catch {
  console.error('FAIL  找不到 dist/index.html，请先 npm run build')
  process.exit(1)
}

// jsdom 只需要提供最基本的全局，够模块加载用
const { JSDOM } = await import('jsdom')
const dom = new JSDOM('<!doctype html><div id="app"></div>', { url: 'http://localhost/' })
const { window } = dom
for (const k of Object.getOwnPropertyNames(window)) {
  if (k in global) continue
  try { global[k] = window[k] } catch { /* 只读全局跳过 */ }
}
global.window = window
global.document = window.document
global.location = window.location
global.history = window.history
global.localStorage = window.localStorage
global.sessionStorage = window.sessionStorage
try { Object.defineProperty(global, 'navigator', { value: window.navigator, configurable: true }) } catch { /* ignore */ }
global.fetch = async () => ({
  ok: true, status: 200,
  headers: { get: () => 'application/json' },
  json: async () => ({}), text: async () => '{}',
  clone() { return this }
})

const assets = readdirSync(resolve(distDir, 'assets'))
const chunks = assets.filter(f => f.endsWith('.js'))

let bad = 0
console.log('=== 构建产物自检 ===')

// 1) 入口
const entryName = html.match(/src="([^"]*?\.js)"/)[1].replace(/^\//, '')
try {
  await import(pathToFileURL(resolve(distDir, entryName)).href)
  console.log('  ✓ 入口 chunk        ' + entryName)
} catch (e) {
  bad++
  console.log('  ✗ 入口 chunk        ' + entryName + ' — ' + String(e.message).slice(0, 140))
}

// 2) 每个视图 chunk 都要能独立加载（按需引入的深层路径写错时这里会炸）
const views = chunks.filter(f => /View-[A-Za-z0-9_-]+\.js$/.test(f))
for (const f of views) {
  try {
    await import(pathToFileURL(resolve(distDir, 'assets', f)).href)
    console.log('  ✓ ' + f)
  } catch (e) {
    bad++
    console.log('  ✗ ' + f + ' — ' + String(e.message).slice(0, 140))
  }
}

console.log('')
console.log('共 ' + chunks.length + ' 个 chunk，' + views.length + ' 个视图，失败 ' + bad + ' 个')
console.log(bad === 0 ? '构建产物自检通过 ✓' : '构建产物自检失败 ✗')
process.exit(bad === 0 ? 0 : 1)
