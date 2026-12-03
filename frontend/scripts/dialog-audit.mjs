import { readFileSync as fsRead, writeFileSync as fsWrite, unlinkSync as fsUnlink } from 'node:fs'
import os from 'node:os'
// 弹窗全覆盖审计：逐个点开每个页面里「只读/新增」入口，测量弹窗布局后关闭。
//
// 安全约束（重要）：
//  · 只点「打开弹窗」类按钮，不点「保存 / 提交 / 发布 / 删除 / 重置」等会改数据的按钮
//  · 弹窗内出现的确认框（ElMessageBox）一律点「取消 / 关闭」，绝不确认
//  · 弹窗底部的主按钮（primary / 保存）一律不点
//  · 每个弹窗测完即关闭，回到列表再测下一个入口
//
// 判定：弹窗内 0 表格、0 横向滚动、0 个 <12px 正文、0 个 <40px 触控目标、宽度不超视口。
//
// 用法：node scripts/dialog-audit.mjs [--only 844x390]


// ---------- 单实例锁 ----------
// 与其他移动端回归脚本共享同一个 CDP 标签页，并行会互相踩踏（详见
// mobile-viewports.mjs 里的同一段说明）。
const LOCK = os.tmpdir() + '/.mobile-cdp.lock'
function acquireLock() {
  try {
    const prev = Number(fsRead(LOCK, 'utf8'))
    if (prev) {
      process.kill(prev, 0)
      console.error(`另一个移动端回归进程正在运行（PID ${prev}，共享同一个 CDP 标签页）。`)
      process.exit(2)
    }
  } catch {}
  fsWrite(LOCK, String(process.pid))
  const release = () => { try { if (fsRead(LOCK, 'utf8') === String(process.pid)) fsUnlink(LOCK) } catch {} }
  process.on('exit', release)
  process.on('SIGINT', () => { release(); process.exit(130) })
  process.on('SIGTERM', () => { release(); process.exit(143) })
}
acquireLock()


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

const VIEWPORTS = [
  { w: 390, h: 844, label: '390×844 竖屏' },
  { w: 844, h: 390, label: '844×390 横屏' },
]

// 这些字样的按钮会改数据或有破坏性，绝不点
const DANGER = [
  '删', '删除', '移除', '清空', '重置', '回收', '退出', '登出', '注销',
  '发布', '提交', '保存', '确认', '启用', '停用', '归档', '结算', '标记达成',
  '入库', '出库', '领用', '支付', '收款', '回款', '导出', '生成', '反算', '推演',
  '复制清单', '重新生成', '重新预测', '保存并重算', '载入示例', '新建模板',
  '全部加入', '加入清单', '添加设备', '轮换', '切换', '复制',
]

const PAGES = [
  '/dashboard', '/expenses', '/income', '/purchase', '/reports', '/inventory',
  '/plots', '/forecast', '/price', '/contacts', '/members', '/audit',
  '/fertigation', '/environment', '/pests', '/harvest', '/tasks', '/schedule',
  '/batchdetail', '/myday', '/breeding', '/experiments', '/fertilizer',
  '/pesticides', '/handover', '/spraycalc', '/playground',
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

const DIALOG_PROBE = `(() => {
  const panel = document.querySelector('.el-dialog, .el-drawer')
  if (!panel) return JSON.stringify({ open: false })
  const pr = panel.getBoundingClientRect()
  if (pr.width <= 0 || pr.height <= 0) return JSON.stringify({ open: false })

  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 }

  const tables = [...panel.querySelectorAll('.el-table')].filter(vis).length
  const hs = [...panel.querySelectorAll('.el-scrollbar__wrap')].filter(vis)
    .filter(w => w.scrollWidth > w.clientWidth + 2)
  const hScrollMax = hs.length ? Math.max(...hs.map(w => w.scrollWidth - w.clientWidth)) : 0

  const smallFont = []
  for (const el of panel.querySelectorAll('*')) {
    if (el.children.length) continue
    const t = (el.innerText || '').trim(); if (!t) continue
    if (!vis(el)) continue
    const fs = parseFloat(getComputedStyle(el).fontSize)
    if (fs < 12) smallFont.push(fs + 'px:' + t.slice(0, 12) + ' @' + String(el.className || '').split(' ')[0])
  }

  const smallTap = []
  for (const el of panel.querySelectorAll('button, a, .el-switch, .el-checkbox, [role=button]')) {
    if (!vis(el)) continue
    const r = el.getBoundingClientRect()
    if (r.height < 40) {
      // 记录足够定位的信息：自身与最近三层父级类名 + 自身文本 + 尺寸
      const chain = []
      let n = el
      for (let i = 0; i < 3 && n; i++) { chain.push(String(n.className || '').split(' ')[0] || n.tagName.toLowerCase()); n = n.parentElement }
      smallTap.push(Math.round(r.height) + 'px ' + Math.round(r.width) + 'w [' + chain.join('<') + '] "' + (el.innerText || '').trim().slice(0, 10) + '"')
    }
  }

  const body = panel.querySelector('.el-dialog__body')
  return JSON.stringify({
    open: true,
    title: (panel.querySelector('.el-dialog__title') || {}).innerText || '',
    w: Math.round(pr.width), vw: innerWidth,
    fitsWidth: pr.width <= innerWidth,
    overflowX: Math.max(0, Math.max(panel.scrollWidth, panel.getBoundingClientRect().width) - innerWidth),
    tables, hScrollMax,
    canScroll: body ? body.scrollHeight > body.clientHeight : null,
    bodyH: body ? Math.round(body.clientHeight) : 0,
    bodySH: body ? Math.round(body.scrollHeight) : 0,
    cards: panel.querySelectorAll('.m-card').length,
    smallFontN: smallFont.length, smallFont: smallFont.slice(0, 4),
    smallTapN: smallTap.length, smallTap: smallTap.slice(0, 4),
  })
})()`

async function main() {
  const only = arg('--only')
  const targets = only ? VIEWPORTS.filter(v => `${v.w}x${v.h}` === only) : VIEWPORTS

  const lr = await fetch(BASE + '/api/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: USER, password: PASS }),
  })
  if (!lr.ok) throw new Error(`登录失败 ${lr.status}：请先用演示库启动后端`)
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
  const go = async (path, text) => {
    await cdp.send('Page.navigate', { url: BASE + path })
    const t0 = Date.now()
    while (Date.now() - t0 < 12000) {
      await sleep(150)
      try {
        if (await ev('document.readyState') !== 'complete') continue
        if (await ev(`document.body ? document.body.innerText.includes(${JSON.stringify(text)}) : false`)) { await sleep(700); return true }
      } catch {}
    }
    return false
  }

  // 取消任何确认框（ElMessageBox），绝不点确认
  const dismissConfirm = async () => {
    for (let i = 0; i < 3; i++) {
      const r = await ev(`(() => {
        const boxes = [...document.querySelectorAll('.el-message-box')].filter(b => b.getBoundingClientRect().width > 0)
        if (!boxes.length) return 'none'
        const cancel = [...boxes[0].querySelectorAll('button')].find(b => {
          const t = (b.textContent || '').trim()
          return t === '取消' || t === 'Cancel' || t === '关闭' || t === 'Close'
        })
        if (cancel) { cancel.click(); return 'cancel' }
        return 'stuck'
      })()`)
      if (r === 'none') return
      await sleep(600)
    }
  }

  const closeDialog = async () => {
    await dismissConfirm()
    for (let i = 0; i < 3; i++) {
      const r = await ev(`(() => {
        const btns = [...document.querySelectorAll('.el-dialog__headerbtn, .el-drawer__close-btn')]
          .filter(b => b.getBoundingClientRect().width > 0)
        if (btns.length) { btns[0].click(); return 'x' }
        const foot = [...document.querySelectorAll('.el-dialog__footer button')]
          .filter(b => b.getBoundingClientRect().width > 0)
        const close = foot.find(b => ['关闭', '取消', 'Close', 'Cancel'].includes((b.textContent || '').trim()))
        if (close) { close.click(); return 'foot' }
        return 'none'
      })()`)
      if (r === 'none') break
      await sleep(500)
    }
    await dismissConfirm()
  }

  // 逐个尝试页面上可点且安全的入口。
  //
  // 三次迭代的教训（2026-12-02）：
  //   ① 数组下标 → 两次查询之间 v-for 重渲染，下标指向别的元素 → 点错弹窗（误报 2 次）
  //   ② 「文本 + 类名」精确匹配 → 元素重建后文本相同也点不中 → 覆盖从 29 掉到 5（漏测）
  //   ③ 给元素打 data 标记 → 任何一次重渲染都把所有标记抹掉 → 覆盖掉到 1/56（最糟）
  // 最终方案：把「查找 + 点击」合并成一次 Runtime.evaluate（无中间态），
  // 用挂在 window 上的 __auditTried 记录已点过的「文本+类名」去重。
  // 重渲染不影响 window 变量，因此既不重复点击、也不因重建而漏测。
  const resetTried = () => ev(`(() => { window.__auditTried = Object.create(null); return 'ok' })()`)

  const clickNextUntried = () => ev(`(() => {
    const danger = ${JSON.stringify(DANGER)}
    if (!window.__auditTried) window.__auditTried = Object.create(null)
    const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 }
    // 排除「全局导航」类入口。注意：页面级操作按钮（「＋ 记一笔开销」「＋ 新建成员
    // 账号」「重新预测」）就在 .topbar 里，不能整块排除 —— 那样 /expenses
    // 的入口数会变成 0（实测过一次）。
    // 真正要排除的只有：侧栏/底部 tab、茬次切换 chip、账号下拉。
    const inChrome = el => !!el.closest('aside, .side-foot, .mobile-tabs, .mtabs, .el-dropdown, .batch-tag')
    for (const el of document.querySelectorAll('button, .el-button, a, .el-radio-button, .cat-chip')) {
      if (!vis(el) || inChrome(el)) continue
      const text = (el.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 24)
      const cls = String(el.className || '').slice(0, 40)
      if (!text && !cls.includes('el-button')) continue
      if (danger.some(d => text.includes(d))) continue
      if (cls.includes('mtab') || cls.includes('nav-item') || cls.includes('el-tabs__item')) continue
      const key = text + '|' + cls
      if (window.__auditTried[key]) continue
      window.__auditTried[key] = 1
      el.click()
      return JSON.stringify({ clicked: true, text, cls })
    }
    return JSON.stringify({ clicked: false })
  })()`)

  // 页面上可见入口的总数（用于报告覆盖率：打开 X / 可点 Y）
  const countEntries = () => ev(`(() => {
    const danger = ${JSON.stringify(DANGER)}
    const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 }
    let n = 0
    const inChrome = el => !!el.closest('aside, .side-foot, .mobile-tabs, .mtabs, .el-dropdown, .batch-tag')
    for (const el of document.querySelectorAll('button, .el-button, a, .el-radio-button, .cat-chip')) {
      if (!vis(el) || inChrome(el)) continue
      const text = (el.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 24)
      const cls = String(el.className || '').slice(0, 40)
      if (!text && !cls.includes('el-button')) continue
      if (danger.some(d => text.includes(d))) continue
      if (cls.includes('mtab') || cls.includes('nav-item') || cls.includes('el-tabs__item')) continue
      n++
    }
    return n
  })()`)

  const results = []
  let failures = 0

  for (const vp of targets) {
    await setViewport(vp.w, vp.h)
    await go('/login', '登录')
    await ev(`localStorage.setItem('tomato_farm',${JSON.stringify(FARM)})`)
    await ev(`localStorage.setItem('tomato_media',${JSON.stringify(media)})`)
    await ev(`localStorage.setItem('locale','zh')`)
    await go('/dashboard', '种植概览')

    console.log(`\n===== ${vp.label} 弹窗审计 =====`)
    for (const path of PAGES) {
      await go(path, '')
      await sleep(300)

      await resetTried()
      const entryCount = await countEntries()
      let opened = 0, attempts = 0
      while (attempts++ < entryCount * 3) {
        // 每次点击前确保没有残留弹窗挡路
        const hasDlg = await ev(`!!document.querySelector('.el-dialog, .el-drawer')`)
        if (hasDlg) { await closeDialog(); await sleep(400) }

        let r
        try { r = JSON.parse(await clickNextUntried()) } catch { break }
        if (!r.clicked) break
        await sleep(900)

        // 点击可能触发了路由跳转（「回到今天」这类），离开本页就重新导航回来
        const stillHere = await ev(`location.pathname`)
        if (stillHere !== path) {
          await go(path, '')
          await sleep(800)
          await resetTried()
          continue
        }

        // 确认框（危险操作的前置）一律取消
        await dismissConfirm()

        let probe
        try { probe = JSON.parse(await ev(DIALOG_PROBE)) } catch { probe = { open: false } }
        if (!probe.open) continue

        opened++
        const bad = []
        if (!probe.fitsWidth) bad.push('WIDTH' + probe.w + '/' + probe.vw)
        if (probe.overflowX > 0) bad.push('OVFX' + probe.overflowX)
        if (probe.tables > 0) bad.push('TABLE' + probe.tables)
        if (probe.hScrollMax > 24) bad.push('HSCROLL' + probe.hScrollMax)
        if (probe.smallFontN > 0) bad.push('TINY' + probe.smallFontN)
        if (probe.smallTapN > 0) bad.push('SMALLTAP' + probe.smallTapN)

        results.push({ vp: `${vp.w}x${vp.h}`, path, entry: r.text, ...probe, bad })
        if (bad.length) {
          failures++
          console.log(`  ${path.padEnd(14)} [${r.text.slice(0, 16)}] ✗ ${bad.join(' ')}`)
          console.log(`      表${probe.tables} 横滚${probe.hScrollMax} 小字${probe.smallFontN} 小触控${probe.smallTapN} ${JSON.stringify(probe.smallFont.slice(0,2))} ${JSON.stringify(probe.smallTap.slice(0,2))}`)
        }
        await closeDialog()
        await sleep(500)
      }
      console.log(`${path.padEnd(15)} 打开 ${opened}/${entryCount} 个弹窗`)
    }
  }

  console.log('\n===== 汇总 =====')
  console.log(`共测弹窗 ${results.length} 个，不达标 ${failures} 个`)
  const badResults = results.filter(r => r.bad.length)
  if (badResults.length) {
    console.log('\n不达标明细:')
    for (const r of badResults) console.log(`  ${r.vp} ${r.path} [${r.entry}] ${r.bad.join(' ')}`)
  } else {
    console.log('全部弹窗达标 ✓')
  }
  ws.close()
  process.exit(failures === 0 ? 0 : 1)
}

main().catch(e => { console.error('运行失败:', e.message); process.exit(2) })
