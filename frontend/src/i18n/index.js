import { createI18n } from 'vue-i18n'
import zh from './locales/zh'
import en from './locales/en'

// 需求 2026-12-01：中英文切换——语言偏好存 localStorage('locale')，默认中文。
// legacy:false 使用 Composition API；globalInjection 让模板里可直接用 $t。
const saved = localStorage.getItem('locale') || 'zh'

export const i18n = createI18n({
  legacy: false,
  globalInjection: true,
  locale: saved,
  fallbackLocale: 'zh',
  messages: { zh, en }
})

// 切换语言：更新 i18n 实例 + 持久化 + html lang 属性（element-plus locale 在
// App.vue 里按 i18n.global.locale 联动）
export function setLocale(lng) {
  i18n.global.locale.value = lng
  localStorage.setItem('locale', lng)
  document.documentElement.lang = lng === 'en' ? 'en' : 'zh-CN'
}
// 需求 2026-12-01 阶段 3：显示层枚举映射——数据库存的枚举值（grade '精品'、
// settle '现结'、INV_CAT '肥料' 等）按当前语言显示；字典未命中的值（用户自定义
// 分类、后端新增枚举）原样返回，不显示裸 key。
export function enumLabel(domain, value) {
  if (value === null || value === undefined || value === '') return value
  const key = `enum.${domain}.${value}`
  const g = i18n.global
  return g.te(key, g.locale.value) ? g.t(key) : value
}