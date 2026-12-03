export default {
  title: '农药换算器',
  titleHint: '倍数 / 每亩用量 / 有效成分 / ppm 互通 · 按桶取药',
  mode: {
    times: { label: '按稀释倍数', hint: '标签写「稀释 1000 倍」' },
    per_mu: { label: '按商品量/亩', hint: '标签写「制剂量 30 克/亩」' },
    per_mu_ai: { label: '按有效成分/亩', hint: '标签写「有效成分 3 克/亩」' },
    ppm: { label: '按药液 ppm', hint: '标签写「有效浓度 100 ppm」' }
  },
  field: {
    conc: '有效成分含量',
    concRequired: '（本模式必填）',
    concOptional: '（选填，用于显示 ppm）',
    times: '稀释倍数（几倍液）',
    perMu: '制剂量（克或毫升 / 亩）',
    perMuAi: '有效成分（克 / 亩）',
    ppm: '目标有效成分浓度（ppm = mg/L）',
    tankL: '每桶水量（L）',
    waterPerMu: '每亩用水量（L/亩）',
    mu: '面积（亩）'
  },
  stat: {
    perTank: '每桶取药（{tankL}L 水）',
    gramUnit: 'g（液体读作 mL）',
    perTankFoot: '二次稀释：先加半桶水化开药剂再补足水',
    ppm: '药液有效成分浓度',
    ppmFoot: '需要填写有效成分含量',
    tanksPerMu: '每亩用桶数',
    tankUnit: '桶',
    perMuFoot: '每亩商品量 {grams} g',
    backTimes: '反推稀释倍数',
    timesUnit: '倍',
    backTimesFoot: '按 {water} L/亩 用水折算'
  },
  total: {
    waterLabel: '全田 {mu} 亩：总水量',
    waterTail: '（{tanks} 桶）',
    gramsLabel: '总商品量',
    gramMlUnit: 'g（液体≈mL）'
  },
  tips: {
    line1: '口径：1 L 水 ≈ 1000 g；ppm = mg/L 有效成分；倍数 = 1 份药 : N 份水（体积/重量通用惯例）。',
    line2: '倍数与 ppm 换算：ppm ≈ 10000 × 含量% ÷ 倍数（如 10% 药 1000 倍 = 100 ppm）。',
    line3: '有效成分 g/亩 → 制剂量 = 有效成分 ÷ 含量%（3 g/亩 有效成分、10% 含量 = 30 g 制剂）。',
    warnPre: '用药后请到',
    pestsLink: '病虫害预警',
    warnPost: '登记用药，系统会按用药日期+安全间隔期自动锁定可采收日，采收拦截以此为准。'
  }
}