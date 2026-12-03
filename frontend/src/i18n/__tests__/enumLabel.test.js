import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import { enumLabel, i18n } from '../../i18n/index.js'

/* enumLabel 是“数据库枚举值 → 当前语言文案”的唯一中间层。
   它要满足三条不可退让的契约：
     1. 字典命中 → 返回当前语言的翻译（不是裸 key、不是中文兜底）；
     2. 未命中（用户自定义分类 / 后端新增枚举）→ 原样返回，界面不能显示 enum.xxx.yyy；
     3. 空值 → 返回空值，不能渲染 'null' / 'undefined'。
   一旦它退化成“总是返回 value”，program 不会报错，英文界面全是中文——
   这正是静默故障，所以中英文案都要断言。 */

describe('enumLabel 显示层枚举映射', () => {
  let originalLocale

  beforeEach(() => {
    originalLocale = i18n.global.locale.value
    localStorage.setItem('locale', 'zh')
    i18n.global.locale.value = 'zh'
  })

  afterEach(() => {
    i18n.global.locale.value = originalLocale
    localStorage.setItem('locale', originalLocale)
  })

  it('字典命中：zh 返回中文文案', () => {
    expect(enumLabel('grade', '精品')).toBe('精品')
    expect(enumLabel('settle', '现结')).toBe('现结')
    expect(enumLabel('expCat', '地租')).toBe('地租')
    expect(enumLabel('batchStatus', 'active')).toBe('进行中')
  })

  it('字典命中：en 返回英文文案（不是中文兜底）', () => {
    i18n.global.locale.value = 'en'
    expect(enumLabel('grade', '精品')).toBe('Premium')
    expect(enumLabel('grade', '统货')).toBe('Standard')
    expect(enumLabel('grade', '次果')).toBe('Culls')
    expect(enumLabel('settle', '现结')).toBe('Cash')
    expect(enumLabel('settle', '赊账')).toBe('Credit')
    expect(enumLabel('expCat', '地租')).toBe('Land rent')
    expect(enumLabel('expCat', '农药')).toBe('Pesticides')
    expect(enumLabel('logType', '打药')).toBe('Spraying')
    expect(enumLabel('envSlot', '晚')).toBe('Evening')
    expect(enumLabel('batchStatus', 'active')).toBe('In progress')
    expect(enumLabel('severity', '重')).toBe('Severe')
  })

  it('zh 与 en 对同一存储值给出不同文案（证明真的走了当前 locale）', () => {
    const zh = enumLabel('grade', '精品')
    i18n.global.locale.value = 'en'
    const en = enumLabel('grade', '精品')
    expect(zh).not.toBe(en)
  })

  it('字典未命中：原样返回，不返回裸 key', () => {
    // 用户自定义支出分类 / 后端未来新增枚举，字典里没有，必须原样显示
    expect(enumLabel('expCat', '自建分类')).toBe('自建分类')
    expect(enumLabel('grade', '超特大果')).toBe('超特大果')
    // 未注册的 domain 也不能返回原始 key
    expect(enumLabel('notExistDomain', 'whatever')).toBe('whatever')
  })

  it('未命中的返回值不受 locale 影响', () => {
    i18n.global.locale.value = 'en'
    expect(enumLabel('grade', '自定义等级')).toBe('自定义等级')
  })

  it('空值原样返回：null / undefined / 空串', () => {
    expect(enumLabel('grade', null)).toBeNull()
    expect(enumLabel('grade', undefined)).toBeUndefined()
    expect(enumLabel('grade', '')).toBe('')
    // 空值判断必须在查字典之前，否则会命中 enum.grade. 这种不存在的 key
    i18n.global.locale.value = 'en'
    expect(enumLabel('grade', '')).toBe('')
  })

  it('存含 / 的枚举值（棚膜/骨架）能命中，不把 / 当 key 分隔符', () => {
    expect(enumLabel('expCat', '棚膜/骨架')).toBe('棚膜/骨架')
    i18n.global.locale.value = 'en'
    expect(enumLabel('expCat', '棚膜/骨架')).toBe('Film & frame')
  })
})
