import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { fmtMoney, today, addDays } from '../fmt.js'

/* fmt.js 是账单/利润这类金额的唯一展示出口：一旦输出 NaN、丢负号或小数位爆量，
   页面上会出现“¥NaN”“¥0.30000000000000004”这种财务上无法解释的数字。
   所以这里把真实踩过的坑逐个钉死。 */

describe('fmtMoney', () => {
  it('零值输出 ¥0，不带多余小数位', () => {
    expect(fmtMoney(0)).toBe('¥0')
    expect(fmtMoney(-0)).toBe('¥0')
  })

  it('非法/空值全部兜底为 ¥0，不出现 NaN', () => {
    // 后端字段缺失或用户清空输入框时会传 null/undefined/空串
    expect(fmtMoney(null)).toBe('¥0')
    expect(fmtMoney(undefined)).toBe('¥0')
    expect(fmtMoney('')).toBe('¥0')
    expect(fmtMoney('abc')).toBe('¥0')
    expect(fmtMoney(NaN)).toBe('¥0')
    expect(fmtMoney({})).toBe('¥0')
  })

  it('负号在 ¥ 之前（不是 ¥-5）', () => {
    expect(fmtMoney(-5)).toBe('-¥5')
    expect(fmtMoney(-1234.5)).toBe('-¥1,234.5')
  })

  it('正数带千分位，字符串数字也能识别', () => {
    expect(fmtMoney(1234.5)).toBe('¥1,234.5')
    expect(fmtMoney('1234.5')).toBe('¥1,234.5')
    expect(fmtMoney(' 12 ')).toBe('¥12')
    expect(fmtMoney(1234567.891)).toBe('¥1,234,567.89')
  })

  it('浮点误差只保留最多 2 位小数，不暴露 0.30000000000000004', () => {
    expect(fmtMoney(0.1 + 0.2)).toBe('¥0.3')
    expect(fmtMoney(1.005)).toBe('¥1.01')
    // 四舍五入到分位：0.006 → 0.01
    expect(fmtMoney(0.006)).toBe('¥0.01')
  })

  it('极小负数舍入到 0 时仍然保留负号（负号来自原始符号而非四舍五入结果）', () => {
    // 这是当前实现的既有行为：-0.001 显示为 -¥0。断言它，是为了避免有人
    // “顺手”改成先取整再加符号，导致 -0.5 元这类记账符号被悄悄丢掉。
    expect(fmtMoney(-0.001)).toBe('-¥0')
  })
})

describe('addDays', () => {
  it('非闰年 2 月末跨月', () => {
    expect(addDays('2026-02-28', 1)).toBe('2026-03-01')
  })

  it('闰年 2 月末正确进位（2024 是闰年）', () => {
    expect(addDays('2024-02-28', 1)).toBe('2024-02-29')
    expect(addDays('2024-02-29', 1)).toBe('2024-03-01')
  })

  it('跨年', () => {
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01')
  })

  it('负向跨月', () => {
    expect(addDays('2026-03-01', -1)).toBe('2026-02-28')
    expect(addDays('2024-03-01', -1)).toBe('2024-02-29')
  })

  it('n 为 0 / 缺省时原样返回', () => {
    expect(addDays('2026-12-31', 0)).toBe('2026-12-31')
    expect(addDays('2026-12-31')).toBe('2026-12-31')
    expect(addDays('2026-12-31', null)).toBe('2026-12-31')
  })

  it('字符串形式的 n 也能加（表单/查询参数常常是字符串）', () => {
    expect(addDays('2026-03-01', '2')).toBe('2026-03-03')
  })

  it('非法日期返回空串，不再产出 NaN-NaN-NaN', () => {
    // 以前 addDays('abc', 1) 会返回 "NaN-NaN-NaN" 并可能被直接渲染到界面；
    // 现在返回空串，调用方按「没有日期」处理。
    expect(addDays('abc', 1)).toBe('')
    expect(addDays('', 1)).toBe('')
    expect(addDays(null, 1)).toBe('')
    expect(addDays(undefined, 1)).toBe('')
    expect(addDays('2026-13-01', 1)).toBe('')
  })
})

describe('today', () => {
  const FORMAT = /^\d{4}-\d{2}-\d{2}$/

  beforeEach(() => {
    vi.useFakeTimers()
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('返回 YYYY-MM-DD 格式', () => {
    vi.setSystemTime(new Date('2026-06-15T08:30:00+08:00'))
    expect(today()).toMatch(FORMAT)
    expect(today()).toBe('2026-06-15')
  })

  it('用本地时区而非 UTC：东八区凌晨不会退回前一天', () => {
    // 北京时间 2026-03-01 00:30 == UTC 2026-02-28 16:30。
    // 若实现改成 toISOString().slice(0,10)，这里会拿到 2026-02-28（少一天）。
    vi.setSystemTime(new Date('2026-03-01T00:30:00+08:00'))
    expect(today()).toBe('2026-03-01')
  })

  it('本地零点整仍算当天（最容易被 UTC 实现推回前一天的时刻）', () => {
    // 北京时间 2026-03-01 00:00 == UTC 2026-02-28 16:00。
    // 用 toISOString 会输出 2-28，这里断言必须是 3-1。
    vi.setSystemTime(new Date('2026-03-01T00:00:00+08:00'))
    expect(today()).toBe('2026-03-01')
  })

  it('同一天内任意小时都返回同一日期（本地实现不随时刻漂移）', () => {
    for (const hh of ['00', '06', '12', '23']) {
      vi.setSystemTime(new Date(`2026-03-01T${hh}:59:00+08:00`))
      expect(today()).toBe('2026-03-01')
    }
  })
})
