// 农药详情英文化映射层。
//
// 背景（2026-12-02 英文界面实测）：/pesticides 在 en 下残留 4129 个汉字。
// 后端 app/agro.py 的 PESTICIDES 是中文源，85 条的 moa / brands / background /
// usage / rotate 共约 1.5 万字，没有任何前端映射 —— 页面靠 $t() 翻的只有标题和
// 标签，正文全是中文。
//
// 架构与病虫害百科一致（PestsView.vue 的 pestdetail 方案）：
//   · key 用稳定 ASCII slug（取自 en 字段），中文不进 key 路径
//   · 后端新增农药未命中 slug 时，整块回退接口返回的中文原文，
//     绝不渲染裸 key、也不显示空白
//   · 译文分 3 个分片文件维护（每片 ~28 条），避免单文件过长
import t1 from './locales/en/pesticideT1'
import t2 from './locales/en/pesticideT2'
import t3 from './locales/en/pesticideT3'
import slugByName from './locales/pesticideSlug'

// 英文详情：三片合并，slug → { name, moa, brands, background, usage, rotate }
export const detailEn = { ...t1, ...t2, ...t3 }

// 中文农药名 → slug（静态表，构建时确定；避免运行期遍历）
export const slugOf = name => slugByName[name] || null

// 毒性等级的完整英文。后端的有毒说明是自由文本（「低毒（对鱼/蜂高毒）」这类），
// 共 9 种实际变体；页面原先只翻「低毒 / 中等毒 / 无毒」三个前缀，
// 括号里的重要安全信息在英文界面直接消失。这里逐条对照，未命中回退中文原文。
const TOX_EN = {
  '中等毒': 'Moderate toxicity',
  '中等毒（对蜂/水生高毒）': 'Moderate toxicity (highly toxic to bees / aquatic life)',
  '低毒': 'Low toxicity',
  '低毒（原药高毒，制剂低毒）': 'Low toxicity (technical material highly toxic; formulated product low)',
  '低毒（对犬猫高毒，防误食）': 'Low toxicity (highly toxic to dogs and cats; prevent ingestion)',
  '低毒（对蜂高毒）': 'Low toxicity (highly toxic to bees)',
  '低毒（对鱼/蜂有毒）': 'Low toxicity (toxic to fish / bees)',
  '低毒（对鱼/蜂高毒）': 'Low toxicity (highly toxic to fish / bees)',
  '无毒': 'Non-toxic',
}

export const toxOf = (text, locale) =>
  (locale === 'en' ? (TOX_EN[text] || text || '') : (text || ''))

/**
 * 按语言取一条农药的展示文案。
 * @param {object} p        接口返回的农药对象（中文源）
 * @param {string} locale   'zh' | 'en'
 * @returns {{name:string, moa:string, brands:string, background:string,
 *            usage:string, rotate:string}}
 *
 * 任何字段英文缺失都单独回退中文原文 —— 不会因为某条只翻了一半就整条变中文，
 * 也不会出现 undefined / 空字符串。
 */
export function detailOf(p, locale) {
  const pick = (key) => {
    if (locale !== 'en') return p[key] ?? ''
    const slug = slugOf(p.name)
    const pack = slug && detailEn[slug]
    return (pack && pack[key]) || p[key] || ''
  }
  return {
    name: locale === 'en' ? (p.en || pick('name') || p.name) : p.name,
    moa: pick('moa'),
    brands: pick('brands'),
    background: pick('background'),
    usage: pick('usage'),
    rotate: pick('rotate'),
  }
}
