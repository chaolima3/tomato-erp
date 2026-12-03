// 修复 node_modules/.bin 下的入口没有可执行权限的问题。
//
// 现象：本机 umask 0022 下 npm 装出来的 .bin/* 是 644，
// `npm run lint` 直接报 "sh: 1: eslint: Permission denied"——
// CI 一接上就是红的。postinstall 里自动补一次 chmod，重装依赖也不会复发。
import { chmodSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const binDir = new URL('../node_modules/.bin/', import.meta.url).pathname

try {
  for (const name of readdirSync(binDir)) {
    const p = join(binDir, name)
    if (!statSync(p).isFile()) continue
    // .cmd / .ps1 是 Windows 包装脚本，不需要可执行位
    if (name.endsWith('.cmd') || name.endsWith('.ps1')) continue
    try {
      chmodSync(p, 0o755)
    } catch {
      /* 某些包目录只读，忽略 */
    }
  }
} catch {
  // node_modules 还不存在（首次安装前），忽略
}
