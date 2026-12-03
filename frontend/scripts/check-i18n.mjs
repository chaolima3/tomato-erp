// i18n 核查：确保语言包「不缺键、不空引、占位符一致」。
//
// 为什么要有这个：vue-i18n 在生产模式下缺键不会报错，只会把原始 key
// （如 audit.action.refresh）直接渲染到界面上。2026-12-02 的翻译补漏里就出现过
// 页面文案全走 $t()、但对应 namespace 忘了注册，中文界面靠 fallback 看不出问题、
// 英文界面才炸的情况。这里把三类静默故障提前到构建期：
//   1. zh / en 键集合必须完全一致（含按需 mergeLocaleMessage 注册的 namespace）
//   2. 源码里引用的每个 key 都必须真的存在
//   3. 同一条文案的中英占位符（{name} 等）必须一致，否则英文界面会显示 undefined
//
// 用法：npm run check:i18n（依赖 node，需要先能 esbuild 打包 —— 用 vite 的依赖即可）
import { readFileSync, readdirSync, existsSync } from 'node:fs'
import { dirname, resolve, basename } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createRequire } from 'node:module'

const here = dirname(fileURLToPath(import.meta.url))
const srcDir = resolve(here, '../src')
const localeDir = resolve(srcDir, 'i18n/locales')

// locale 文件是 ESM + 中文，交给 esbuild 转译后动态 import
const require = createRequire(import.meta.url)
const esbuild = require('esbuild')

const outDir = resolve(here, '../node_modules/.cache/i18n-check')

function loadModule(file) {
  const out = resolve(outDir, basename(file).replace(/\.js$/, '') + '-' + Math.random().toString(36).slice(2) + '.mjs')
  esbuild.buildSync({ entryPoints: [file], bundle: true, platform: 'node', format: 'esm', outfile: out, logLevel: 'error' })
  return import('file://' + out)
}

const flat = (o, p = '') => Object.entries(o || {}).flatMap(([k, v]) =>
  (v && typeof v === 'object') ? flat(v, p + k + '.') : [[p + k, String(v)]])

// 惰性注册：某些视图用 i18n.global.mergeLocaleMessage('zh', { ns: mod })
function lazyNamespaces() {
  const found = { zh: {}, en: {} }
  const walk = dir => {
    for (const name of readdirSync(dir, { withFileTypes: true })) {
      const p = resolve(dir, name.name)
      if (name.isDirectory()) { walk(p); continue }
      if (!/\.(vue|js)$/.test(name.name)) continue
      const text = readFileSync(p, 'utf-8')
      for (const m of text.matchAll(/mergeLocaleMessage\(\s*'([^']+)'\s*,\s*\{\s*([\w-]+)\s*:\s*(\w+)\s*\}/g)) {
        const [, lang, ns, varName] = m
        const imp = text.match(new RegExp(`import\\s+${varName}\\s+from\\s+'([^']+)'`))
        if (!imp) continue
        const target = resolve(dirname(p), imp[1])
        const file = [target, target + '.js'].find(x => existsSync(x))
        if (!file) continue
        found[lang][ns] = file
      }
    }
  }
  walk(srcDir)
  return found
}

const errors = []

const zhFile = resolve(localeDir, 'zh.js')
const enFile = resolve(localeDir, 'en.js')
const zhMod = await loadModule(zhFile)
const enMod = await loadModule(enFile)
const lazy = lazyNamespaces()

const M = { zh: { ...zhMod.default }, en: { ...enMod.default } }
for (const lang of ['zh', 'en']) {
  for (const [ns, file] of Object.entries(lazy[lang])) {
    const mod = await loadModule(file)
    M[lang][ns] = mod.default
  }
}

const K = { zh: new Map(flat(M.zh)), en: new Map(flat(M.en)) }

// 1) 键集合一致
const onlyZh = [...K.zh.keys()].filter(k => !K.en.has(k))
const onlyEn = [...K.en.keys()].filter(k => !K.zh.has(k))
if (onlyZh.length) errors.push(`只在 zh 存在（${onlyZh.length}）：${onlyZh.slice(0, 8).join(', ')}`)
if (onlyEn.length) errors.push(`只在 en 存在（${onlyEn.length}）：${onlyEn.slice(0, 8).join(', ')}`)

// 2) 源码引用必须存在
const files = []
const walkSrc = dir => {
  for (const name of readdirSync(dir, { withFileTypes: true })) {
    if (name.name === 'i18n' || name.name === 'node_modules') continue
    const p = resolve(dir, name.name)
    if (name.isDirectory()) { walkSrc(p); continue }
    if (/\.(vue|js)$/.test(name.name)) files.push(p)
  }
}
walkSrc(srcDir)

const refRe = /(?:\$t|\bt)\(\s*'([^']{3,})'/g
const enumRe = /enumLabel\(\s*'([^']+)'\s*,\s*'([^']*)'/g
let refCount = 0
for (const f of files) {
  const text = readFileSync(f, 'utf-8')
  const rel = f.replace(srcDir, '').replace(/\\/g, '/')
  for (const m of text.matchAll(refRe)) {
    const key = m[1]
    if (!key.includes('.') || key.endsWith('.') || key.includes(' ')) continue
    refCount += 1
    for (const lang of ['zh', 'en']) {
      if (!K[lang].has(key)) errors.push(`${rel}: 引用了不存在的 key "${key}"（${lang}）`)
    }
  }
  for (const m of text.matchAll(enumRe)) {
    const key = `enum.${m[1]}.${m[2]}`
    refCount += 1
    for (const lang of ['zh', 'en']) {
      if (!K[lang].has(key)) errors.push(`${rel}: 引用了不存在的枚举 key "${key}"（${lang}）`)
    }
  }
}

// 3) 占位符一致
const ph = s => (s.match(/\{\s*(\w+)\s*\}/g) || []).map(x => x.replace(/[{} ]/g, '')).sort().join(',')
for (const [key, zhText] of K.zh) {
  if (!K.en.has(key)) continue
  const a = ph(zhText)
  const b = ph(K.en.get(key))
  if (a !== b) errors.push(`占位符不一致 "${key}"：zh {${a}} vs en {${b}}`)
}

const stats = `zh ${K.zh.size} 键 / en ${K.en.size} 键 / 源码引用 ${refCount} 处 / 惰性命名空间 ${Object.keys(lazy.zh).length} 个`

if (errors.length) {
  console.error(`i18n 核查失败（${errors.length} 项）：\n`)
  for (const e of errors.slice(0, 40)) console.error('  ✗ ' + e)
  if (errors.length > 40) console.error(`  … 另有 ${errors.length - 40} 项`)
  console.error(`\n${stats}`)
  process.exit(1)
}

console.log(`i18n 核查通过 ✓\n${stats}`)
