import { writeFileSync, readFileSync, unlinkSync } from 'node:fs'
import os from 'node:os'
// 英文界面移动端回归：英文文案通常比中文长 30~60%，是最容易撑破布局的场景。
//
// 为什么单独跑：中文 2~4 个字能塞进一个卡片格的位置，英文常要 6~10 个词。
// 之前所有 390/844 实测都在 locale=zh 下做，英文界面从未验证过宽度与换行。
//
// 判定与中文回归一致：0 溢出、表格横滚 ≤24px、0 个 <12px 正文、0 个 <40px 触控。
//
// 用法：node scripts/mobile-locale.mjs [--locale en] [--only 844x390]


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
const arg = n => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : undefined }

const PORT = +(arg('--port') || 9223)
const BASE = arg('--base') || 'http://127.0.0.1:8011'
const FARM = arg('--farm') || 'a1b2c3d4e5f6478990a1b2c3d4e5f647'
const USER = arg('--user') || process.env.TOMATO_AUDIT_USER || ''
const PASS = arg('--pass') || process.env.TOMATO_AUDIT_PASS || ''
if (!USER || !PASS) {
  console.error('缺少登录凭据：请用 --user/--pass 或 TOMATO_AUDIT_USER/TOMATO_AUDIT_PASS 提供（不要在脚本里硬编码）')
  process.exit(2)
}
const LOCALE = arg('--locale') || 'en'

// 各页面的「已加载」标志（英文文案），用于确认页面确实渲染完成
const ROUTES = {
  en: [
    ['/dashboard', 'Overview'], ['/expenses', 'Expenses'], ['/income', 'Income'],
    ['/purchase', 'Purchase'], ['/reports', 'Reports'], ['/inventory', 'Inventory'],
    ['/plots', 'Plots'], ['/forecast', 'Forecast'], ['/price', 'Price'],
    ['/playground', 'Model'], ['/contacts', 'Contacts'], ['/members', 'Members'],
    ['/audit', 'Audit'], ['/fertigation', 'Fertigation'], ['/spraycalc', 'Spray'],
    ['/environment', 'Environment'], ['/pests', 'Pest'], ['/harvest', 'Harvest'],
    ['/tasks', 'Task'], ['/schedule', 'Scheduling'], ['/myday', 'Today'],
    ['/breeding', 'Breeding'], ['/experiments', 'Experiment'], ['/fertilizer', 'Fertilizer'],
    ['/pesticides', 'Pesticide'], ['/handover', 'Handover'],
  ],
}

const VIEWPORTS = [
  { w: 390, h: 844, label: '390×844 竖屏' },
  { w: 320, h: 568, label: '320×568 竖屏（极小屏，英文最危险）' },
  { w: 844, h: 390, label: '844×390 横屏' },
]

class CDP {
  constructor(ws) { this.ws = ws; this.id = 0; this.p = new Map()
    ws.onmessage = m => { const d = JSON.parse(m.data)
      if (d.id && this.p.has(d.id)) { const q = this.p.get(d.id); this.p.delete(d.id)
        d.error ? q.reject(new Error(JSON.stringify(d.error))) : q.resolve(d.result) } } }
  send(m, pa = {}) { const id = ++this.id
    return new Promise((res, rej) => { this.p.set(id, { resolve: res, reject: rej })
      this.ws.send(JSON.stringify({ id, method: m, params: pa })) }) }
}
const sleep = ms => new Promise(r => setTimeout(r, ms))

const PROBE = `(() => {
  const vw = innerWidth, doc = document.documentElement
  const sw = Math.max(doc.scrollWidth, document.body.scrollWidth)
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 }
  const tables = [...document.querySelectorAll('.el-table')].filter(vis).length
  const hs = [...document.querySelectorAll('.el-scrollbar__wrap')].filter(vis)
    .filter(w => w.scrollWidth > w.clientWidth + 2)

  const tiny = [], small = []
  for (const el of document.querySelectorAll('*')) {
    if (el.children.length) continue
    const t = (el.innerText || '').trim(); if (!t) continue
    if (!vis(el)) continue
    const fs = parseFloat(getComputedStyle(el).fontSize)
    if (fs < 12) tiny.push(fs + 'px:' + t.slice(0, 16) + ' @' + String(el.className || '').split(' ')[0])
  }
  for (const el of document.querySelectorAll('button, .el-button, .cat-chip, .mtab, a, .el-switch, .el-checkbox, [role=button]')) {
    if (!vis(el)) continue
    const r = el.getBoundingClientRect()
    if (r.height < 40) small.push(Math.round(r.height) + 'px:' + (el.innerText || '').trim().slice(0, 14))
  }

  // 英文特有风险：单词被硬切断（overflow-wrap 没生效）或单词撑出容器
  const longWords = []
  for (const el of document.querySelectorAll('*')) {
    if (el.children.length) continue
    const t = (el.innerText || '').trim(); if (!t || t.length < 2) continue
    if (!vis(el)) continue
    if (el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0) {
      const cs = getComputedStyle(el)
      if (cs.overflowX !== 'hidden' && cs.overflow !== 'hidden') {
        longWords.push(t.slice(0, 20) + ' (' + el.scrollWidth + '>' + el.clientWidth + ')')
      }
    }
  }

  return JSON.stringify({
    vw, lw: matchMedia('(any-pointer:coarse)').matches,
    overflow: Math.max(0, sw - vw),
    tables,
    hScrollMax: hs.length ? Math.max(...hs.map(w => w.scrollWidth - w.clientWidth)) : 0,
    cards: document.querySelectorAll('.m-card').length,
    tiny, small, smallN: small.length,
    longWords: longWords.slice(0, 4), longWordN: longWords.length,
    // 英文特有的 CJK 残留检查：英文本不该出现中日韩字符
    cjk: [...(document.body.innerText || '')].filter(c => /[\\u4e00-\\u9fa5]/.test(c)).length,
  })
})()`

async function main() {
  const only = arg('--only')
  const targets = only ? VIEWPORTS.filter(v => `${v.w}x${v.h}` === only) : VIEWPORTS
  const routes = ROUTES[LOCALE]
  if (!routes) { console.error('未支持的语言:', LOCALE); process.exit(2) }

  const lr = await fetch(BASE + '/api/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: USER, password: PASS }),
  })
  if (!lr.ok) throw new Error(`登录失败 ${lr.status}`)
  const cookies = []
  for (const sc of lr.headers.getSetCookie()) {
    const [pair] = sc.split(';'); const [n, ...r] = pair.split('=')
    cookies.push({ n: n.trim(), v: r.join('=').trim() })
  }
  const media = (await lr.json()).media_token

  const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()
  const page = list.find(t => t.type === 'page')
  if (!page) throw new Error(`CDP ${PORT} 无可用标签页`)
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej })
  const cdp = new CDP(ws)
  await cdp.send('Page.enable'); await cdp.send('Runtime.enable'); await cdp.send('Network.enable')

  const ev = async (e, ap = false) => {
    const r = await cdp.send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: ap,
      allowUnsafeEvalBlockedByCSP: true, userGesture: true })
    if (r.exceptionDetails) throw new Error('EVAL: ' + ((r.exceptionDetails.exception && r.exceptionDetails.exception.description) || r.exceptionDetails.text))
    return r.result.value
  }
  const setViewport = async (w, h) => {
    await cdp.send('Emulation.clearDeviceMetricsOverride')
    await cdp.send('Page.navigate', { url: 'about:blank' }); await sleep(250)
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: true })
    await cdp.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 })
    for (const c of cookies) await cdp.send('Network.setCookie', { name: c.n, value: c.v, domain: '127.0.0.1', path: '/' }).catch(() => {})
  }
  // 导航等待：必须同时满足「pathname 已切到目标」+「readyState complete」+「正文出现标记」。
  // 只等 readyState/正文会误判：Page.navigate 刚发出时，旧页面仍是 complete、
  // 正文也可能恰好含目标词，于是把上一页的 DOM 当成新页测量
  // （实测 /audit 报 cards=10，其实是 /members 的卡片）。
  const go = async (path, text) => {
    await cdp.send('Page.navigate', { url: BASE + path })
    const t0 = Date.now()
    while (Date.now() - t0 < 12000) {
      await sleep(150)
      try {
        if (await ev('location.pathname') !== path) continue
        if (await ev('document.readyState') !== 'complete') continue
        if (await ev(`document.body ? document.body.innerText.includes(${JSON.stringify(text)}) : false`)) { await sleep(700); return true }
      } catch {}
    }
    return false
  }

  let failures = 0
  for (const vp of targets) {
    await setViewport(vp.w, vp.h)
    // localStorage 属于具体源（origin），about:blank 上读写会抛 SecurityError。
    // 先导航到一个真实页面建立源，再写入偏好；i18n 在应用模块初始化时读
    // localStorage('locale')，所以写完之后必须再导航一次才会生效。
    await go('/login', '')
    await ev(`localStorage.setItem('tomato_farm',${JSON.stringify(FARM)})`)
    await ev(`localStorage.setItem('tomato_media',${JSON.stringify(media)})`)
    await ev(`localStorage.setItem('locale',${JSON.stringify(LOCALE)})`)
    await go('/dashboard', routes[0][1])

    console.log(`\n===== 英文界面 ${vp.label} =====`)
    for (const [path, text] of routes) {
      const landed = await go(path, text)
      let d
      try { d = JSON.parse(await ev(PROBE)) } catch { d = {} }
      const bad = []
      if (!landed) bad.push('LOAD')
      if (d.overflow > 0) bad.push('OVF' + d.overflow)
      if (d.hScrollMax > 24) bad.push('HSCROLL' + d.hScrollMax)
      if (d.tiny && d.tiny.length) bad.push('TINY' + d.tiny.length)
      if (d.smallN > 0) bad.push('SMALLTAP' + d.smallN)
      if (d.longWordN > 0) bad.push('LONGGAP' + d.longWordN)
      if (bad.length) failures++
      console.log(`${path.padEnd(14)} ${bad.length ? '✗ ' + bad.join(' ') : '✓'}  cards=${d.cards ?? '-'} cjk=${d.cjk ?? '-'}`)
      if (bad.length) {
        if (d.tiny && d.tiny.length) console.log('    小字:', JSON.stringify(d.tiny.slice(0, 3)))
        if (d.longWords) console.log('    撑宽文本:', JSON.stringify(d.longWords))
        if (d.smallN) console.log('    小触控:', JSON.stringify(d.small))
      }
    }
  }

  console.log('\n===== 汇总 =====')
  console.log(failures === 0 ? `英文界面 ${targets.length} 个视口全部达标 ✓` : `共 ${failures} 处不达标 ✗`)
  ws.close()
  process.exit(failures === 0 ? 0 : 1)
}

main().catch(e => { console.error('运行失败:', e.message); process.exit(2) })
