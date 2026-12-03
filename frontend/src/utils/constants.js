/* 共享常量 */
export const EXP_CAT = {
  '地租': '#f97316', '棚膜/骨架': '#0ea5e9', '种苗': '#84cc16',
  '化肥': '#22c55e', '农药': '#e11d48', '灌溉': '#06b6d4',
  '人工': '#8b5cf6', '水电': '#f59e0b', '工具耗材': '#64748b', '其他': '#94a3b8'
}
export const LOG_TYPES = ['定植', '浇水', '施肥', '打药', '整枝', '蘸花', '疏果', '放风', '采收', '其他']
export const TASK_TYPES = ['定植', '浇水', '施肥', '打药', '整枝', '蘸花', '疏果', '放风', '采收', '其他']
export const ENV_SLOTS = ['早', '中', '晚']
export const HARVEST_GRADES = ['精品', '统货', '次果']
export const FERT_KINDS = ['浇水', '施肥', '基肥', '追肥', '水肥一体', '叶面肥']
export const FERT_METHODS = ['滴灌', '沟灌', '漫灌', '喷施', '撒施']
export const FERT_TYPES = ['复合肥', '水溶肥', '有机肥', '生物菌肥', '叶面肥', '其他']
export const SOIL_MOISTURE = ['干', '适中', '湿']
export const WATER_UNITS = ['m³', 'L', '桶(20L)']
export const SEVERITIES = ['轻', '中', '重']
export const INV_CAT = ['肥料', '农药', '农膜', '种子/种苗', '工具', '其他']

// 常见药剂的安全间隔期仅作默认值，实际必须以药剂标签为准
export const CHEMICALS = [
  { name: '腐霉利', interval: 7 },
  { name: '嘧霉胺', interval: 3 },
  { name: '百菌清', interval: 10 },
  { name: '代森锰锌', interval: 15 },
  { name: '苯醚甲环唑', interval: 7 },
  { name: '烯酰吗啉', interval: 3 },
  { name: '霜脲·锰锌', interval: 7 },
  { name: '吡虫啉', interval: 7 },
  { name: '啶虫脒', interval: 7 },
  { name: '阿维菌素', interval: 7 },
  { name: '高效氯氟氰菊酯', interval: 10 },
  { name: '甲维盐', interval: 7 }
]
