import { describe, it, expect } from 'vitest'
import { tempStatus, worstStatus, TEMP_BANDS, TOMATO_TEMP } from '../temp.js'
import zhEnv from '../../i18n/locales/zh/env.js'
import enEnv from '../../i18n/locales/en/env.js'

/* temp.js 把棚内温度翻译成“等级 + 严重度”，页面据此决定放风/保温/告警颜色。
   阈值边界差 0.1℃ 就会让 35℃ 的“花粉失活”降级成“高温警戒”，
   所以每个分档区间都取边界值两侧各断言一次。 */

describe('tempStatus 分档', () => {
  it('空值/非数字返回 null（无记录时不误报警）', () => {
    expect(tempStatus(null)).toBeNull()
    expect(tempStatus(undefined)).toBeNull()
    expect(tempStatus('')).toBeNull()
    expect(tempStatus('abc')).toBeNull()
    expect(tempStatus({})).toBeNull()
    // 布尔与数组以前会走隐式转换：+true === 1 → 判成冻害、+[] === 0 → 判成冻害，
    // 在告警卡片上出现没来由的红色。现在一律视为「没有数据」。
    expect(tempStatus(true)).toBeNull()
    expect(tempStatus(false)).toBeNull()
    expect(tempStatus([])).toBeNull()
    expect(tempStatus([20])).toBeNull()
  })

  it('数字字符串按数值处理（温湿度接口有时回传字符串）', () => {
    expect(tempStatus('20')).toEqual({ level: 'ok', severity: 0, band: 'optimal', short: '20~25℃' })
  })

  it('< 5℃：冻害风险，最高 severity', () => {
    expect(tempStatus(4.9)).toMatchObject({ band: 'freezeRisk', level: 'danger', severity: 7 })
    expect(tempStatus(0)).toMatchObject({ band: 'freezeRisk', severity: 7 })
    expect(tempStatus(-5)).toMatchObject({ band: 'freezeRisk', severity: 7 })
  })

  it('5℃ 起进入低温胁迫（边界含 5，不含 10）', () => {
    expect(tempStatus(5)).toMatchObject({ band: 'lowStress', level: 'danger', severity: 6 })
    expect(tempStatus(9.9)).toMatchObject({ band: 'lowStress', severity: 6 })
  })

  it('10~13℃：花粉不能正常发育（边界含 10，不含 13）', () => {
    expect(tempStatus(10)).toMatchObject({ band: 'lowLimit', severity: 5 })
    expect(tempStatus(12.9)).toMatchObject({ band: 'lowLimit', severity: 5 })
    // 13 落入下一档
    expect(tempStatus(13).band).toBe('lowWarn')
  })

  it('13~15℃：低温警戒', () => {
    expect(tempStatus(13)).toMatchObject({ band: 'lowWarn', level: 'warn', severity: 4 })
    expect(tempStatus(14.9)).toMatchObject({ band: 'lowWarn', severity: 4 })
  })

  it('15~20℃：适宜（夜间）', () => {
    expect(tempStatus(15)).toMatchObject({ band: 'okNight', level: 'ok', severity: 0 })
    expect(tempStatus(19.9)).toMatchObject({ band: 'okNight', severity: 0 })
  })

  it('20~25℃：最适', () => {
    expect(tempStatus(20)).toMatchObject({ band: 'optimal', level: 'ok', severity: 0 })
    expect(tempStatus(25)).toMatchObject({ band: 'optimal', severity: 0 })
  })

  it('25~30℃：适宜偏高（30 仍算 okHigh）', () => {
    expect(tempStatus(25.1)).toMatchObject({ band: 'okHigh', severity: 0 })
    // 30 是闭区间上界：实现用 v > pollenHighWarn 判定，30 不进 highInfo
    expect(tempStatus(30)).toMatchObject({ band: 'okHigh', severity: 0 })
  })

  it('30~32℃：偏高（info，花粉活力开始下降）', () => {
    expect(tempStatus(30.1)).toMatchObject({ band: 'highInfo', level: 'info', severity: 2 })
    expect(tempStatus(31.9)).toMatchObject({ band: 'highInfo', severity: 2 })
  })

  it('32~35℃：高温警戒（32 是闭区间下界）', () => {
    expect(tempStatus(32)).toMatchObject({ band: 'highWarn', level: 'warn', severity: 4 })
    expect(tempStatus(34.9)).toMatchObject({ band: 'highWarn', severity: 4 })
  })

  it('≥35℃：高温胁迫/花粉基本失活', () => {
    expect(tempStatus(35)).toMatchObject({ band: 'fatalHigh', level: 'danger', severity: 6 })
    expect(tempStatus(40)).toMatchObject({ band: 'fatalHigh', severity: 6 })
  })

  it('每个分档都带非空 short 温度区间符号（模板直接渲染）', () => {
    for (const t of [0, 6, 11, 14, 17, 22, 27, 31, 33, 36]) {
      const s = tempStatus(t)
      expect(s.short).toBeTruthy()
      expect(s.short).toContain('℃')
    }
  })
})

describe('worstStatus', () => {
  it('多时段取 severity 最大的那条（早/中/晚一天里最热的时段决定告警）', () => {
    // 20℃(0) / 32℃(4) / 12.5℃(5) → 取 12.5℃ 的 lowLimit
    const w = worstStatus([20, 32, 12.5])
    expect(w).toMatchObject({ band: 'lowLimit', severity: 5 })
  })

  it('冻害比普通低温更严重', () => {
    expect(worstStatus([20, 4]).band).toBe('freezeRisk')
  })

  it('过滤空值；全空返回 null', () => {
    expect(worstStatus(['x', null, ''])).toBeNull()
    expect(worstStatus([])).toBeNull()
  })

  it('不修改入参数组（排序在副本上做）', () => {
    const list = [20, 35, 12]
    const snapshot = [...list]
    worstStatus(list)
    expect(list).toEqual(snapshot)
  })
})

describe('阈值常量与图例', () => {
  it('阈值常量取值正确（这些数字直接参与上面的比较）', () => {
    expect(TOMATO_TEMP.optimalMin).toBe(20)
    expect(TOMATO_TEMP.optimalMax).toBe(25)
    expect(TOMATO_TEMP.pollenHighWarn).toBe(30)
    expect(TOMATO_TEMP.pollenHighCritical).toBe(32)
    expect(TOMATO_TEMP.pollenHighFatal).toBe(35)
    expect(TOMATO_TEMP.pollenLowWarn).toBe(15)
    expect(TOMATO_TEMP.pollenLowCritical).toBe(13)
    expect(TOMATO_TEMP.pollenLowFatal).toBe(10)
    expect(TOMATO_TEMP.stopGrow).toBe(5)
  })

  it('图例 10 档且区间连续覆盖（顺序错会让图例与判定对不上）', () => {
    expect(TEMP_BANDS).toHaveLength(10)
    expect(TEMP_BANDS.map(b => b.range)).toEqual([
      '<5℃', '5~10℃', '10~13℃', '13~15℃', '15~20℃',
      '20~25℃', '25~30℃', '30~32℃', '32~35℃', '≥35℃'
    ])
    // level 必须只落在三种颜色语义里
    for (const b of TEMP_BANDS) expect(['ok', 'info', 'warn', 'danger']).toContain(b.level)
  })

  it('图例 band code 与 tempStatus 的 band 有交集语义（code 是稳定 key，不能改名）', () => {
    // 关键 band 必须真实存在于 tempStatus 输出中，否则 i18n 图例会显示裸 key
    const produced = new Set(
      [0, 6, 11, 14, 17, 22, 27, 31, 33, 36].map(t => tempStatus(t).band)
    )
    for (const band of ['freezeRisk', 'lowStress', 'lowLimit', 'lowWarn', 'okNight', 'optimal', 'okHigh', 'highInfo', 'highWarn', 'fatalHigh']) {
      expect(produced.has(band)).toBe(true)
    }
  })

  /* 真实故障模式：tempStatus 返回 { band: 'highInfo' }，模板拼
     $t('env.tempVerdict.highInfo.label')；若字典漏了这条，vue-i18n 会把裸 key
     直接渲染到温度卡片上——中文靠 fallback 看不出来，英文界面才炸。
     所以把「所有可能被 render 的 band」和字典键对齐作为契约测试。 */
  it('tempStatus 所有分档的 band 都有中英文 tempVerdict 文案', () => {
    const bands = [0, 6, 11, 14, 17, 22, 27, 31, 33, 36].map(t => tempStatus(t).band)
    for (const band of new Set(bands)) {
      expect(zhEnv.tempVerdict, `zh 缺 tempVerdict.${band}`).toHaveProperty([band, 'label'])
      expect(zhEnv.tempVerdict).toHaveProperty([band, 'advice'])
      expect(enEnv.tempVerdict, `en 缺 tempVerdict.${band}`).toHaveProperty([band, 'label'])
      expect(enEnv.tempVerdict).toHaveProperty([band, 'advice'])
    }
  })

  it('图例 TEMP_BANDS 的每个 band 都有中英文 env.band 文案', () => {
    for (const b of TEMP_BANDS) {
      expect(zhEnv.band, `zh 缺 band.${b.band}`).toHaveProperty([b.band, 'label'])
      expect(enEnv.band, `en 缺 band.${b.band}`).toHaveProperty([b.band, 'label'])
    }
  })
})
