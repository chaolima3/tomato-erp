// 组件解析核查：确认模板里用到的每一个 <el-xxx> 都真的被打进了产物。
//
// 为什么要有这个：element-plus 从「整体 app.use(ElementPlus)」改成
// 「unplugin-vue-components 按需引入」后，某个组件如果没解析到，
// 构建不会报错、运行时只会静默渲染成空标签。
// 这里用「组件在产物里有注册名」来反查，等于把运行时的告警提前到构建期。
//
// 用法：node scripts/check-components.mjs
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const srcDir = resolve(here, '../src')
const assetsDir = resolve(here, '../dist/assets')

// 收集模板里用到的所有 el-* 标签
const used = new Set()
const walk = dir => {
  for (const name of readdirSync(dir, { withFileTypes: true })) {
    const p = resolve(dir, name.name)
    if (name.isDirectory()) { walk(p); continue }
    if (!/\.(vue|js)$/.test(name.name)) continue
    const text = readFileSync(p, 'utf-8')
    for (const m of text.matchAll(/<el-[a-z0-9-]+/g)) used.add(m[0].slice(1))
  }
}
walk(srcDir)

// 产物里所有 JS 的内容（用来找组件注册名）
const bundle = readdirSync(assetsDir)
  .filter(f => f.endsWith('.js'))
  .map(f => readFileSync(resolve(assetsDir, f), 'utf-8'))
  .join('\n')

// el-form-item → ElFormItem；el-table-column → ElTableColumn
const pascal = tag => tag.split('-').map(p => p[0].toUpperCase() + p.slice(1)).join('')

const missing = []
const found = []
for (const tag of [...used].sort()) {
  const name = pascal(tag)
  // Element Plus 组件定义里带 name: "ElXxx"
  if (bundle.includes('"' + name + '"') || bundle.includes("'" + name + "'") ||
      bundle.includes(name + ':') || bundle.includes(name + ',') || bundle.includes('"' + name)) {
    found.push(tag)
  } else {
    missing.push(tag)
  }
}

console.log('=== element-plus 组件解析核查 ===')
console.log('模板中使用的 el-* 标签 :', used.size)
console.log('产物中已解析           :', found.length, found.length ? '✓' : '✗')
console.log('未解析                 :', missing.length, missing.length ? '✗' : '✓')
if (missing.length) {
  missing.forEach(m => console.log('   ✗', m))
  console.log('\n未解析的组件会在页面上静默渲染成空标签。')
  process.exit(1)
}

// 主题变量必须齐（App.vue 覆盖了 --el-color-primary 等）
const css = readdirSync(assetsDir)
  .filter(f => f.endsWith('.css'))
  .map(f => readFileSync(resolve(assetsDir, f), 'utf-8'))
  .join('\n')
const needVars = ['--el-color-primary', '--el-color-primary-light-3', '--el-color-primary-dark-2',
  '--el-border-radius-base', '--el-text-color-primary', '--el-text-color-regular',
  '--el-fill-color-light', '--el-border-color', '--el-border-color-light', '--el-font-family']
const missVars = needVars.filter(v => !css.includes(v))
console.log('\n=== 主题变量 ===')
console.log('必需变量齐备 :', missVars.length === 0 ? '是 ✓' : '否 ✗ ' + missVars.join(', '))
if (missVars.length) process.exit(1)

console.log('\n组件解析核查通过 ✓')
