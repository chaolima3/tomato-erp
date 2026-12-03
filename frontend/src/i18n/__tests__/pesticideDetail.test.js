import { describe, it, expect } from 'vitest'
import { detailOf, toxOf, detailEn } from '../pesticideDetail.js'
import slugByName from '../locales/pesticideSlug.js'

/* 2026-12-02 英文界面实测事故：
   /pesticides 在 en 下残留 4129 个汉字 —— 85 条农药的 moa / brands /
   background / usage / rotate 共约 1.5 万字全部是后端中文，页面只翻了标题和标签。
   这里把「映射层必须覆盖全部条目」钉成断言，防止有人新增农药却漏翻。 */

const N = 85 // backend/app/agro.py 的 PESTICIDES 条数

describe('农药中文名 → slug 映射', () => {
  it(`覆盖全部 ${N} 条`, () => {
    expect(Object.keys(slugByName)).toHaveLength(N)
  })

  it('slug 都是稳定 ASCII（不含中文与标点）', () => {
    for (const slug of Object.values(slugByName)) {
      expect(slug).toMatch(/^[a-z0-9_]+$/)
    }
  })

  it('slug 互不重复', () => {
    expect(new Set(Object.values(slugByName)).size).toBe(N)
  })
})

describe('英文详情数据', () => {
  it(`三片合并后正好 ${N} 条，无重复覆盖`, () => {
    expect(Object.keys(detailEn)).toHaveLength(N)
  })

  it('每条的 5 个长字段都存在且非空', () => {
    const fields = ['name', 'moa', 'brands', 'background', 'usage', 'rotate']
    for (const [slug, pack] of Object.entries(detailEn)) {
      for (const f of fields) {
        expect(pack[f], `${slug}.${f} 为空`).toBeTruthy()
        expect(String(pack[f]).trim(), `${slug}.${f} 是空白`).not.toBe('')
      }
    }
  })

  it('译文里不残留汉字（这是本轮的原始缺陷）', () => {
    for (const [slug, pack] of Object.entries(detailEn)) {
      for (const [f, v] of Object.entries(pack)) {
        expect(String(v), `${slug}.${f} 含汉字: ${v}`).not.toMatch(/[\u4e00-\u9fa5]/)
      }
    }
  })
})

describe('detailOf', () => {
  const sample = {
    name: '嘧霉胺',
    en: 'pyrimethanil',
    moa: 'FRAC 9 · 苯胺基嘧啶类',
    brands: '施佳乐（40% SC）',
    background: '1990 年代上市',
    usage: '40% SC 800~1500 倍',
    rotate: '连用不超过 2 次',
  }

  it('中文界面原样返回中文源', () => {
    const d = detailOf(sample, 'zh')
    expect(d.name).toBe('嘧霉胺')
    expect(d.moa).toBe(sample.moa)
    expect(d.brands).toBe(sample.brands)
  })

  it('英文界面走映射层，不再返回中文正文', () => {
    const d = detailOf(sample, 'en')
    expect(d.name).toBe('pyrimethanil')
    expect(d.background).not.toBe(sample.background)
    expect(d.background).not.toMatch(/[\u4e00-\u9fa5]/)
    expect(d.usage).not.toMatch(/[\u4e00-\u9fa5]/)
  })

  it('后端新增、映射层未收录时整块回退中文原文（不出现空值/裸 key）', () => {
    const unknown = { ...sample, name: '某种未来新药', en: 'future-drug' }
    const d = detailOf(unknown, 'en')
    // 名称优先用接口的 en；正文回退中文，绝不空白
    expect(d.name).toBe('future-drug')
    expect(d.background).toBe(sample.background)
    expect(d.usage).toBe(sample.usage)
  })

  it('字段缺失时回退为空串而不是 undefined', () => {
    const d = detailOf({ name: '未知药' }, 'en')
    expect(d.moa).toBe('')
    expect(d.rotate).toBe('')
  })
})

describe('toxOf', () => {
  it('翻出括号里的安全信息（原先只翻前缀，括注会消失）', () => {
    expect(toxOf('低毒（对鱼/蜂高毒）', 'en'))
      .toBe('Low toxicity (highly toxic to fish / bees)')
  })

  it('9 种实际变体全部有英文', () => {
    const variants = [
      '中等毒', '中等毒（对蜂/水生高毒）', '低毒',
      '低毒（原药高毒，制剂低毒）', '低毒（对犬猫高毒，防误食）',
      '低毒（对蜂高毒）', '低毒（对鱼/蜂有毒）', '低毒（对鱼/蜂高毒）', '无毒',
    ]
    for (const v of variants) {
      expect(toxOf(v, 'en'), `缺少毒性译法: ${v}`).not.toMatch(/[\u4e00-\u9fa5]/)
    }
  })

  it('中文界面原样返回', () => {
    expect(toxOf('低毒（对蜂高毒）', 'zh')).toBe('低毒（对蜂高毒）')
  })

  it('未知毒性描述回退原文，不吞掉信息', () => {
    expect(toxOf('极高毒（新分类）', 'en')).toBe('极高毒（新分类）')
  })
})
