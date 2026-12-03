/* 番茄生长温度与花粉温度阈值
 * 依据（2026-11 联网校准）：
 * - 同化作用最适 20~30℃，白天适温 20~25℃、夜间 15~18℃；15~35℃ 可正常生长，
 *   33℃ 生长受影响、40℃ 停止生长、45℃ 出现高温危害；10℃ 以下生长缓慢、5℃ 停止、-1~-2℃ 冻死。
 * - 花粉：20~25℃ 活力最好；>30℃ 活力开始下降，32℃(日)/26℃(夜) 连续处理显著降低，
 *   ≥35℃ 基本败育；<15℃ 活力显著降低，<13℃ 活力骤降(坐果率不足正常 1/3)，10℃ 几乎停止。
 * - 地温最适 20~23℃，≤12℃ 根系停止生长，6℃ 以下受冻害。
 * 来源：浙江省农科院《不同温度、空气湿度及保存方式对番茄花粉活力的影响》、
 * Plant Cell Environ/PMC 高温花粉研究、中国农科院《高温影响番茄花粉发育的细胞学研究》、
 * 番茄高温障碍/低温障碍条目、各地栽培技术规程。
 */
export const TOMATO_TEMP = {
  optimalMin: 20,
  optimalMax: 25,
  dayMax: 30,
  nightMin: 15,
  nightMax: 18,
  growMin: 15,
  growMax: 35,
  pollenHighWarn: 30,
  pollenHighCritical: 32,
  pollenHighFatal: 35,
  pollenLowWarn: 15,
  pollenLowCritical: 13,
  pollenLowFatal: 10,
  stopGrow: 5,
  soilOptimalMin: 20,
  soilOptimalMax: 23,
  soilStop: 12
}

/* severity 越大越严重，用于多时段取“最严重”的那条。
 * band 为稳定 code，label/advice 文案按语言在 locales/{zh,en}/env.js 的
 * tempVerdict.<band>.* 显示；short 为温度区间符号（通用，不走 i18n）。 */
export function tempStatus(t) {
  // 只接受数字或「能当数字用的字符串」。以前 +true === 1 会把布尔值判成冻害，
  // 数组/对象也会被隐式转换（+[] === 0、+['5'] === 5），在告警卡片上产生假红色。
  if (t == null || t === '' || typeof t === 'boolean') return null
  if (typeof t !== 'number' && typeof t !== 'string') return null
  if (Number.isNaN(+t)) return null
  const v = +t
  const T = TOMATO_TEMP
  if (v >= T.pollenHighFatal) return { level: 'danger', severity: 6, band: 'fatalHigh', short: '≥35℃' }
  if (v >= T.pollenHighCritical) return { level: 'warn', severity: 4, band: 'highWarn', short: '32~35℃' }
  if (v > T.pollenHighWarn) return { level: 'info', severity: 2, band: 'highInfo', short: '30~32℃' }
  if (v > T.optimalMax) return { level: 'ok', severity: 0, band: 'okHigh', short: '25~30℃' }
  if (v >= T.optimalMin) return { level: 'ok', severity: 0, band: 'optimal', short: '20~25℃' }
  if (v >= T.nightMin) return { level: 'ok', severity: 0, band: 'okNight', short: '15~20℃' }
  if (v >= T.pollenLowCritical) return { level: 'warn', severity: 4, band: 'lowWarn', short: '13~15℃' }
  if (v >= T.pollenLowFatal) return { level: 'danger', severity: 5, band: 'lowLimit', short: '10~13℃' }
  if (v >= T.stopGrow) return { level: 'danger', severity: 6, band: 'lowStress', short: '<10℃' }
  return { level: 'danger', severity: 7, band: 'freezeRisk', short: '<5℃' }
}

export function worstStatus(list) {
  const arr = list.map(tempStatus).filter(Boolean)
  if (!arr.length) return null
  return arr.sort((a, b) => b.severity - a.severity)[0]
}

/* 阈值图例：band 为稳定 code（label 文案在 locales/{zh,en}/env.js 的 band.*），
 * range 为温度区间符号（通用，不走 i18n）。 */
export const TEMP_BANDS = [
  { band: 'freeze', range: '<5℃', level: 'danger' },
  { band: 'lowStress', range: '5~10℃', level: 'danger' },
  { band: 'pollenNone', range: '10~13℃', level: 'danger' },
  { band: 'pollenLow', range: '13~15℃', level: 'warn' },
  { band: 'okNight', range: '15~20℃', level: 'ok' },
  { band: 'optimal', range: '20~25℃', level: 'ok' },
  { band: 'okHigh', range: '25~30℃', level: 'ok' },
  { band: 'pollenDrop', range: '30~32℃', level: 'info' },
  { band: 'highWarn', range: '32~35℃', level: 'warn' },
  { band: 'pollenDead', range: '≥35℃', level: 'danger' }
]
