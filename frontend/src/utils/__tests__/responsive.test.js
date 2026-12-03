import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { MOBILE_QUERY } from '../responsive.js'
import { nextTick } from 'vue'

/* 2026-12-02 实测事故：
   只按 max-width:760px 判断「移动端」时，横屏手机（844×390）宽度超过断点，
   走桌面分支 —— 14 个页面出现 104~754px 横向滚动表格，顶部 chip 只有 31px，
   下拉箭头 10px。横屏手机同样是移动设备，必须命中。
   这里把「哪些视口算移动端」钉成断言，防止有人把查询条件改回单条 760px。 */

describe('MOBILE_QUERY', () => {
  it('同时覆盖竖屏窄屏与横屏触屏两个区间', () => {
    expect(MOBILE_QUERY).toBe('(max-width: 760px), (max-width: 900px) and (any-pointer: coarse)')
  })

  it('不是单纯的 760px 断点（横屏 844 必须命中）', () => {
    expect(MOBILE_QUERY).not.toMatch(/^\(max-width:\s*760px\)$/)
    expect(MOBILE_QUERY).toContain('900px')
    expect(MOBILE_QUERY).toContain('any-pointer: coarse')
  })
})

/* useIsMobile 用 matchMedia：这里用一个可控的假 mq 来验证「跟随变化」的契约——
   手机旋转（竖屏 <-> 横屏）时 isMobile 必须跟着翻转，否则布局停留在旧分支。 */
function stubMatchMedia(matches) {
  const listeners = []
  const mq = {
    matches,
    media: MOBILE_QUERY,
    addEventListener: (_ev, fn) => listeners.push(fn),
    removeEventListener: (_ev, fn) => {
      const i = listeners.indexOf(fn)
      if (i >= 0) listeners.splice(i, 1)
    },
    // 测试辅助：模拟设备旋转 / 窗口缩放
    _fire(next) {
      mq.matches = next
      for (const fn of listeners.slice()) fn({ matches: next, media: MOBILE_QUERY })
    },
  }
  vi.stubGlobal('matchMedia', vi.fn(() => mq))
  return mq
}

describe('useIsMobile', () => {
  let mountedHook

  beforeEach(() => {
    mountedHook = null
    // 组件外调用时，onMounted 不会执行；用 mount 太重，这里直接拿 hook 注册函数
    vi.doMock('vue', async () => {
      const actual = await vi.importActual('vue')
      return { ...actual, onMounted: fn => { mountedHook = fn }, onUnmounted: () => {} }
    })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.doUnmock('vue')
    vi.resetModules()
  })

  it('初始值取自 matchMedia.matches', async () => {
    const mq = stubMatchMedia(true)
    vi.resetModules()
    const mod = await import('../responsive.js')
    const isMobile = mod.useIsMobile()
    expect(isMobile.value).toBe(true)
    expect(mq.matches).toBe(true)
  })

  it('竖屏切横屏时 isMobile 跟着翻转（反向亦然）', async () => {
    const mq = stubMatchMedia(true)
    vi.resetModules()
    const mod = await import('../responsive.js')
    const isMobile = mod.useIsMobile()
    mountedHook && mountedHook()
    mq._fire(false)
    await nextTick()
    expect(isMobile.value).toBe(false)
    mq._fire(true)
    await nextTick()
    expect(isMobile.value).toBe(true)
  })

  it('允许传入自定义查询（回归到单条覆盖时不影响组件调用方）', async () => {
    const mq = stubMatchMedia(false)
    vi.resetModules()
    const mod = await import('../responsive.js')
    const isMobile = mod.useIsMobile('(max-width: 760px)')
    expect(isMobile.value).toBe(false)
    expect(mq.matches).toBe(false)
  })
})
