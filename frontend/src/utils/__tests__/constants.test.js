import { describe, it, expect } from 'vitest'
import {
  EXP_CAT, LOG_TYPES, TASK_TYPES, ENV_SLOTS, HARVEST_GRADES, FERT_KINDS,
  FERT_METHODS, FERT_TYPES, SOIL_MOISTURE, WATER_UNITS, SEVERITIES, INV_CAT, CHEMICALS
} from '../constants.js'
import zhEnum from '../../i18n/locales/zh/enum.js'
import enEnum from '../../i18n/locales/en/enum.js'

/* constants.js 里的枚举值会原样存进 SQLite、再直接参与字符串比较：
   - EXP_CAT 的键是支出分类，后端按 key 聚合，键变了历史数据会被分到「其他」；
   - SEVERITIES 的顺序被用作 select 下拉与排序权重，顺序错会让「重」排到「轻」前面；
   - LOG_TYPES / TASK_TYPES 是同一套农事动作，两边不一致时农事日志与任务会对不上。
   所以这里锁定「取值、顺序、集合完整性」，而不只是断言“是个数组”。 */

describe('EXP_CAT 支出分类', () => {
  it('分类键集合完整且顺序固定', () => {
    expect(Object.keys(EXP_CAT)).toEqual([
      '地租', '棚膜/骨架', '种苗', '化肥', '农药',
      '灌溉', '人工', '水电', '工具耗材', '其他'
    ])
  })

  it('每个分类都有合法十六进制颜色且互不重复（图表配色不能撞色）', () => {
    const colors = Object.values(EXP_CAT)
    for (const c of colors) expect(c).toMatch(/^#[0-9a-f]{6}$/i)
    expect(new Set(colors).size).toBe(colors.length)
  })

  it('「其他」是兜底分类，颜色与主分类不同', () => {
    expect(EXP_CAT['其他']).toBeDefined()
    expect(EXP_CAT['其他']).not.toBe(EXP_CAT['地租'])
  })

  it('EXP_CAT 的键必须全部有中英文枚举翻译（否则界面显示裸 key）', () => {
    const keys = Object.keys(EXP_CAT)
    expect(Object.keys(zhEnum.expCat)).toEqual(expect.arrayContaining(keys))
    expect(Object.keys(enEnum.expCat)).toEqual(expect.arrayContaining(keys))
    expect(Object.keys(zhEnum.expCat)).toHaveLength(keys.length)
    expect(Object.keys(enEnum.expCat)).toHaveLength(keys.length)
  })
})

describe('动作/时段/品类枚举', () => {
  it('LOG_TYPES 与 TASK_TYPES 完全一致（日志与任务共用同一套动作）', () => {
    expect(TASK_TYPES).toEqual(LOG_TYPES)
  })

  it('LOG_TYPES 取值为固定的 10 种农事动作', () => {
    expect(LOG_TYPES).toEqual([
      '定植', '浇水', '施肥', '打药', '整枝', '蘸花', '疏果', '放风', '采收', '其他'
    ])
  })

  it('ENV_SLOTS 顺序是早→中→晚（温湿度记录按此顺序展示）', () => {
    expect(ENV_SLOTS).toEqual(['早', '中', '晚'])
  })

  it('HARVEST_GRADES 为精品/统货/次果（价格从高到低）', () => {
    expect(HARVEST_GRADES).toEqual(['精品', '统货', '次果'])
  })

  it('灌溉方式与品类集合与后端契约定值', () => {
    expect(FERT_KINDS).toEqual(['浇水', '施肥', '基肥', '追肥', '水肥一体', '叶面肥'])
    expect(FERT_METHODS).toEqual(['滴灌', '沟灌', '漫灌', '喷施', '撒施'])
    expect(FERT_TYPES).toEqual(['复合肥', '水溶肥', '有机肥', '生物菌肥', '叶面肥', '其他'])
    expect(SOIL_MOISTURE).toEqual(['干', '适中', '湿'])
    expect(WATER_UNITS).toEqual(['m³', 'L', '桶(20L)'])
    expect(INV_CAT).toEqual(['肥料', '农药', '农膜', '种子/种苗', '工具', '其他'])
  })

  it('这些枚举值都有中英文翻译（新增/改名时必须同步 enum 字典）', () => {
    const pairs = [
      ['logType', LOG_TYPES], ['envSlot', ENV_SLOTS], ['grade', HARVEST_GRADES],
      ['fertKind', FERT_KINDS], ['fertMethod', FERT_METHODS], ['fertType', FERT_TYPES],
      ['soilMoisture', SOIL_MOISTURE], ['invCat', INV_CAT], ['severity', SEVERITIES]
    ]
    for (const [domain, values] of pairs) {
      for (const v of values) {
        expect(zhEnum[domain], `zh enum.${domain} 缺失`).toHaveProperty([v])
        expect(enEnum[domain], `en enum.${domain} 缺失`).toHaveProperty([v])
      }
    }
  })
})

describe('SEVERITIES 病虫害严重度', () => {
  it('顺序是 轻 → 中 → 重（下拉与排序依赖该顺序）', () => {
    expect(SEVERITIES).toEqual(['轻', '中', '重'])
  })

  it('恰好 3 档，无重复', () => {
    expect(SEVERITIES).toHaveLength(3)
    expect(new Set(SEVERITIES).size).toBe(3)
  })
})

describe('CHEMICALS 药剂安全间隔期', () => {
  it('每条都有非空药名与正整数间隔期（间隔期被用来算最早采收日）', () => {
    expect(CHEMICALS.length).toBeGreaterThan(0)
    for (const c of CHEMICALS) {
      expect(c.name).toBeTruthy()
      expect(typeof c.name).toBe('string')
      expect(Number.isInteger(c.interval)).toBe(true)
      expect(c.interval).toBeGreaterThan(0)
      expect(c.interval).toBeLessThanOrEqual(30)
    }
  })

  it('药名不重复（下拉选项重复会让用户选错同名项）', () => {
    const names = CHEMICALS.map(c => c.name)
    expect(new Set(names).size).toBe(names.length)
  })

  it('常见药剂默认值与标签一致（抽查几个有代表性的）', () => {
    const byName = Object.fromEntries(CHEMICALS.map(c => [c.name, c.interval]))
    expect(byName['腐霉利']).toBe(7)
    expect(byName['百菌清']).toBe(10)
    expect(byName['代森锰锌']).toBe(15)
    expect(byName['嘧霉胺']).toBe(3)
  })
})

describe('常量集合整体完整性', () => {
  it('所有枚举数组非空，且不含空串/重复项', () => {
    const lists = {
      LOG_TYPES, TASK_TYPES, ENV_SLOTS, HARVEST_GRADES, FERT_KINDS,
      FERT_METHODS, FERT_TYPES, SOIL_MOISTURE, WATER_UNITS, SEVERITIES, INV_CAT
    }
    for (const [name, list] of Object.entries(lists)) {
      expect(Array.isArray(list), `${name} 应为数组`).toBe(true)
      expect(list.length, `${name} 不应为空`).toBeGreaterThan(0)
      for (const v of list) expect(String(v).trim(), `${name} 含空值`).not.toBe('')
      expect(new Set(list).size, `${name} 含重复值`).toBe(list.length)
    }
  })
})
