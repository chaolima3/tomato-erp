// 移动端视口回归：在真实浏览器里逐个视口测量，不依赖静态分析。
//
// 为什么要有这个：
// check-mobile.mjs 只能守「源码里不该出现的写法」，它证明不了布局。
// 2026-12-02 就出现过两种只有实测才能发现的退化：
//   1. 只测「页面默认视图」时表格为空，误判达标（数据没种子，表格根本
//      没渲染，tables=0 是假证据）；
//   2. 只测竖屏 390px 时横屏手机（844×390）走桌面分支，14 个页面出现
//      104~754px 横向滚动表格，顶部 chip 仅 31px。
//
// 用法（需要先启动后端按 test-mobile.sh 的说明准备演示库与 Chromium）：
//   node scripts/mobile-viewports.mjs
//   node scripts/mobile-viewports.mjs --only 844x390
//   node scripts/mobile-viewports.mjs --base http://127.0.0.1:8011 --port 9223
//
// 判定标准（任一不满足即退出码 1）：
//   overflow   页面级横向溢出          必须为 0
//   hScroll    表格横向滚动距离         ≤24px（极窄的 4 列小表可接受）
//   tiny       正文 < 12px 的元素数     必须为 0
//   smallCount 可见按钮高度 < 40px 的数量 必须为 0
//
// 注意：必须显式开启触摸模拟（setTouchEmulationEnabled），
// 否则 any-pointer: coarse 不成立，横屏的触屏规则不会命中，
// 测出来的 11px 小字是「没有触摸的模拟桌面」而非真实手机横屏。

import { writeFileSync, readFileSync, unlinkSync } from 'node:fs'
import os from 'node:os'

// ---------- 单实例锁 ----------
// 这些脚本都通过 CDP 操作**同一个** Chromium 标签页：两个进程并行跑时，
// 一个进程切视口/导航，另一个正在测的页面就被改掉 —— 实测出现 26 处「不达标」，
// 逐个单独重跑后全部通过。这不是布局缺陷，而是测量互相踩踏。
// 用独占锁文件 + PID 存活检测：锁持有者已退出则回收，否则直接退出。
const LOCK = os.tmpdir() + '/.mobile-cdp.lock'
function acquireLock(tag) {
  try {
    const prev = Number(readFileSync(LOCK, 'utf8'))
    if (prev) {
      process.kill(prev, 0)          // 不抛 = 进程还活着
      console.error(
        `另一个移动端回归进程正在运行（PID ${prev}，共享同一个 CDP 标签页）。\n` +
        `并行测量会互相踩踏、产生假的「不达标」。等它结束，或用 --port 指向另一个 Chromium。`
      )
      process.exit(2)
    }
  } catch { /* 锁不存在 / 持锁进程已死，都继续 */ }
  writeFileSync(LOCK, String(process.pid))
  const release = () => { try { if (readFileSync(LOCK, 'utf8') === String(process.pid)) unlinkSync(LOCK) } catch {} }
  process.on('exit', release)
  process.on('SIGINT', () => { release(); process.exit(130) })
  process.on('SIGTERM', () => { release(); process.exit(143) })
}
acquireLock('mobile')

const args = process.argv.slice(2)
const arg = name => {
  const i = args.indexOf(name)
  return i >= 0 ? args[i + 1] : undefined
}

const PORT = +(arg('--port') || 9223)
const BASE = arg('--base') || 'http://127.0.0.1:8011'
const FARM = arg('--farm') || 'a1b2c3d4e5f6478990a1b2c3d4e5f647'
const USER = arg('--user') || process.env.TOMATO_AUDIT_USER || ''
const PASS = arg('--pass') || process.env.TOMATO_AUDIT_PASS || ''
if (!USER || !PASS) {
  console.error('缺少登录凭据：请用 --user/--pass 或 TOMATO_AUDIT_USER/TOMATO_AUDIT_PASS 提供（不要在脚本里硬编码）')
  process.exit(2)
}

// 覆盖三类真实设备形态：
//   竖屏极小屏 / 竖屏常见 / 竖屏大屏 / 横屏手机（这次补上的盲区）
const VIEWPORTS = [
  { w: 390, h: 844, label: '390×844 竖屏（主目标）' },
  { w: 320, h: 568, label: '320×568 竖屏（极小屏）' },
  { w: 414, h: 896, label: '414×896 竖屏（大屏）' },
  { w: 844, h: 390, label: '844×390 横屏（触屏）' },
  { w: 812, h: 375, label: '812×375 横屏（触屏）' },
  { w: 896, h: 414, label: '896×414 横屏（触屏）' },
]

const ROUTES = [
  ['/dashboard', '种植概览'], ['/expenses', '开销'], ['/income', '收入'], ['/purchase', '采购'],
  ['/reports', '报表'], ['/inventory', '库存'], ['/plots', '地块'], ['/forecast', '产销预测'],
  ['/price', '菜价'], ['/playground', '模型'], ['/contacts', '联系人'], ['/members', '成员'],
  ['/audit', '审计'], ['/fertigation', '水肥'], ['/spraycalc', '换算'], ['/environment', '环境记录'],
  ['/pests', '病虫害'], ['/harvest', '采收'], ['/tasks', '任务'], ['/schedule', '排班'],
  ['/batch', '茬'], ['/myday', '今天'], ['/breeding', '育种'], ['/experiments', '试验'],
  ['/fertilizer', '自制肥'], ['/pesticides', '农药'], ['/handover', '交接'],
]

class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.p = new Map()
    ws.onmessage = m => {
      const d = JSON.parse(m.data)
      if (d.id && this.p.has(d.id)) {
        const q = this.p.get(d.id); this.p.delete(d.id)
        d.error ? q.reject(new Error(JSON.stringify(d.error))) : q.resolve(d.result)
      }
    }
  }
  send(m, pa = {}) {
    const id = ++this.id
    return new Promise((res, rej) => {
      this.p.set(id, { resolve: res, reject: rej })
      this.ws.send(JSON.stringify({ id, method: m, params: pa }))
    })
  }
}

const sleep = ms => new Promise(r => setTimeout(r, ms))

const PROBE = `(() => {
  const vw = innerWidth, doc = document.documentElement
  const sw = Math.max(doc.scrollWidth, document.body.scrollWidth)
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 }
  const tables = [...document.querySelectorAll('.el-table')].filter(vis)
  const hscroll = [...document.querySelectorAll('.el-scrollbar__wrap')].filter(vis)
    .filter(w => w.scrollWidth > w.clientWidth + 1)

  // 只统计「可见的叶子文本节点」，避免把容器与隐藏元素算进来
  const tinyList = []
  for (const el of document.querySelectorAll('*')) {
    if (el.children.length) continue
    const tx = (el.innerText || '').trim(); if (!tx) continue
    if (!vis(el)) continue
    const fs = parseFloat(getComputedStyle(el).fontSize)
    if (fs < 12) {
      let path = [], n = el
      for (let i = 0; i < 4 && n; i++) { if (n.className) path.push(String(n.className).split(' ')[0]); n = n.parentElement }
      tinyList.push(fs + 'px:' + tx.slice(0, 10) + ' @' + path.join('<'))
    }
  }

  const smallTop = []
  for (const el of document.querySelectorAll('button, .el-button, .cat-chip, .mtab, a, .el-switch, .el-checkbox, [role=button]')) {
    if (!vis(el)) continue
    const r = el.getBoundingClientRect()
    if (r.height < 40) {
      let path = [], n = el
      for (let i = 0; i < 3 && n; i++) { if (n.className) path.push(String(n.className).split(' ')[0]); n = n.parentElement }
      smallTop.push(Math.round(r.height) + 'px:' + (el.innerText || '').trim().slice(0, 10) + ' @' + path.join('<'))
    }
  }

  return JSON.stringify({
    vw, coarse: matchMedia('(any-pointer:coarse)').matches,
    overflow: Math.max(0, sw - vw),
    visibleTables: tables.length,
    hScrollCount: hscroll.length,
    hScrollMax: hscroll.length ? Math.max(...hscroll.map(w => w.scrollWidth - w.clientWidth)) : 0,
    cards: document.querySelectorAll('.m-card').length,
    tiny: tinyList.length, tinyList: tinyList.slice(0, 5),
    smallCount: smallTop.length, smallTop: smallTop.slice(0, 4),
  })
})()`

async function main() {
  const only = arg('--only')
  const targets = only
    ? VIEWPORTS.filter(v => `${v.w}x${v.h}` === only)
    : VIEWPORTS
  if (!targets.length) {
    console.error('没有匹配的视口，可选：' + VIEWPORTS.map(v => `${v.w}x${v.h}`).join(' / '))
    process.exit(2)
  }

  const lr = await fetch(BASE + '/api/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: USER, password: PASS }),
  })
  if (!lr.ok) throw new Error(`登录失败 ${lr.status}：请用 test-mobile.sh 准备演示库并启动后端`)
  const cookies = []
  for (const sc of lr.headers.getSetCookie()) {
    const [pair] = sc.split(';'); const [n, ...r] = pair.split('=')
    cookies.push({ n: n.trim(), v: r.join('=').trim() })
  }
  const media = (await lr.json()).media_token

  const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()
  const page = list.find(t => t.type === 'page')
  if (!page) throw new Error(`CDP ${PORT} 没有可用标签页：请先启动 headless Chromium`)
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej })
  const cdp = new CDP(ws)
  await cdp.send('Page.enable'); await cdp.send('Runtime.enable'); await cdp.send('Network.enable')

  const ev = async (e, ap = false) => {
    const r = await cdp.send('Runtime.evaluate', {
      expression: e, returnByValue: true, awaitPromise: ap,
      allowUnsafeEvalBlockedByCSP: true, userGesture: true,
    })
    if (r.exceptionDetails) throw new Error('EVAL 失败: ' + (r.exceptionDetails.text || ''))
    return r.result.value
  }

  // 视口设置的固定顺序：clear → about:blank → override → 再导航。
  // 反过来的话 innerWidth 会停留在 980，所有测量都失真。
  const setViewport = async (w, h) => {
    await cdp.send('Emulation.clearDeviceMetricsOverride')
    await cdp.send('Page.navigate', { url: 'about:blank' }); await sleep(250)
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: true })
    await cdp.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 })
    for (const c of cookies) {
      await cdp.send('Network.setCookie', { name: c.n, value: c.v, domain: '127.0.0.1', path: '/' }).catch(() => {})
    }
  }

  const go = async (path, text) => {
    await cdp.send('Page.navigate', { url: BASE + path })
    const t0 = Date.now()
    while (Date.now() - t0 < 12000) {
      await sleep(150)
      try {
        if (await ev('document.readyState') !== 'complete') continue
        if (await ev(`document.body ? document.body.innerText.includes(${JSON.stringify(text)}) : false`)) {
          await sleep(700); return true
        }
      } catch { /* 页面切换中的瞬时异常 */ }
    }
    return false
  }

  let totalFailures = 0
  const summary = []

  for (const vp of targets) {
    await setViewport(vp.w, vp.h)
    await go('/login', '登录')
    await ev(`localStorage.setItem('tomato_farm',${JSON.stringify(FARM)})`)
    await ev(`localStorage.setItem('tomato_media',${JSON.stringify(media)})`)
    await ev(`localStorage.setItem('locale','zh')`)
    await go('/dashboard', '种植概览')

    console.log(`\n===== ${vp.label} =====`)
    const rows = []
    for (const [path, text] of ROUTES) {
      const landed = await go(path, text)
      let d
      try { d = JSON.parse(await ev(PROBE)) } catch { d = { err: true } }
      rows.push({ path, landed, ...d })
      const bad = []
      if (!landed) bad.push('LOAD')
      if (d.overflow > 0) bad.push('OVF' + d.overflow)
      if (d.hScrollMax > 24) bad.push('HSCROLL' + d.hScrollMax)
      if (d.tiny > 0) bad.push('TINY' + d.tiny)
      if (d.smallCount > 0) bad.push('SMALL' + d.smallCount)
      if (bad.length) totalFailures++
      console.log(`${path.padEnd(14)} ${bad.length ? '✗ ' + bad.join(' ') : '✓'}`)
    }

    const ok = rows.filter(r => r.landed && !(r.overflow > 0) && !(r.hScrollMax > 24) && !(r.tiny > 0) && !(r.smallCount > 0))
    console.log(`--- ${vp.label}: ${ok.length}/${rows.length} 达标 ---`)
    summary.push({ viewport: `${vp.w}x${vp.h}`, label: vp.label, pass: ok.length, total: rows.length, rows })
  }

  writeFileSync(os.tmpdir() + '/mobile-viewports.json', JSON.stringify(summary, null, 1))
  console.log('\n===== 汇总 =====')
  for (const s of summary) console.log(`${s.viewport.padEnd(9)} ${s.label.padEnd(26)} ${s.pass}/${s.total}`)
  console.log(totalFailures === 0 ? '\n全部视口达标 ✓' : `\n共 ${totalFailures} 处不达标 ✗（明细见系统临时目录下的 mobile-viewports.json）`)

  ws.close()
  process.exit(totalFailures === 0 ? 0 : 1)
}

main().catch(err => {
  console.error('运行失败:', err.message)
  process.exit(2)
})
