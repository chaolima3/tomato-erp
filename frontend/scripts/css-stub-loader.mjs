// Node ESM 加载器钩子：把 .css 导入变成空模块。
//
// Vite 构建产物里，chunk 会 `import './LoginView-xxx.css'`。
// 浏览器里这行由 Vite 的 preload 助手翻译成 <link rel="stylesheet"> 注入，
// 但 Node 的 ESM 加载器不认识 .css 扩展名 → 动态 import 直接 reject。
// 这个钩子只短路 CSS 导入，不影响 JS 行为。
export async function load(url, context, nextLoad) {
  if (url.endsWith('.css') || url.includes('.css?')) {
    return { format: 'module', source: 'export default {}', shortCircuit: true }
  }
  return nextLoad(url, context)
}
