<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { i18n } from '../i18n'
import sprayZh from '../i18n/locales/zh/spray'
import sprayEn from '../i18n/locales/en/spray'

i18n.global.mergeLocaleMessage('zh', { spray: sprayZh })
i18n.global.mergeLocaleMessage('en', { spray: sprayEn })

const route = useRoute()

/* 农药换算器：标签常见四种标注方式互通。
   口径：1 L 水 ≈ 1000 g ≈ 1000 mL（配药惯例）；ppm = mg/L 有效成分；
   含量 c 按质量分数 %；倍数按「1 份药 : N 份水」。
   支持从「农药百科」带参跳入：?mode=ppm&conc=10 (&times=1500 | &ppm=100)。 */

const mode = ref('times')            // times | per_mu | per_mu_ai | ppm
const conc = ref(10)                 // 有效成分含量 %（商品标注，如 10 = 10%）
const times = ref(1000)              // 稀释倍数 N
const perMu = ref(30)                // 商品量 g/亩（或 mL/亩）
const perMuAi = ref(3)               // 有效成分 g/亩
const ppmTarget = ref(100)           // 目标药液有效成分 ppm
const tankL = ref(15)                // 每桶水量 L
const waterPerMu = ref(45)           // 每亩用水 L
const mu = ref(1)                    // 面积 亩

onMounted(() => {
  const q = route.query || {}
  if (['times', 'per_mu', 'per_mu_ai', 'ppm'].includes(String(q.mode))) mode.value = String(q.mode)
  if (q.conc && +q.conc > 0 && +q.conc <= 100) conc.value = +q.conc
  if (q.times && +q.times > 0) times.value = +q.times
  if (q.ppm && +q.ppm > 0) ppmTarget.value = +q.ppm
})

const TANK_PRESETS = [15, 16, 20, 30, 200]
const WATER_PRESETS = [30, 45, 60, 90]

const modeOptions = [
  { key: 'times' },
  { key: 'per_mu' },
  { key: 'per_mu_ai' },
  { key: 'ppm' }
]

const num = v => { const n = +v; return isFinite(n) ? n : 0 }
const concFrac = computed(() => num(conc.value) / 100)

/* 「四模式互通」的真正语义：切换模式时把当前方案的等值参数带入新模式。
   例：ppm=200、含量 10% → 切倍数模式自动带出 N=500，而不是残留旧输入。 */
watch(mode, (nv, ov) => {
  if (!ov) return
  const V = num(tankL.value), W = num(waterPerMu.value), c = num(conc.value)
  if (!V || !W) return
  let gTank = 0   // 旧方案每桶商品量 g
  let gMu = 0     // 旧方案每亩商品量 g
  if (ov === 'times' && num(times.value) > 0) {
    gTank = V * 1000 / num(times.value)
    gMu = W * 1000 / num(times.value)
  } else if (ov === 'per_mu' && num(perMu.value) > 0) {
    gMu = num(perMu.value)
    gTank = gMu * V / W
  } else if (ov === 'per_mu_ai' && c > 0 && num(perMuAi.value) > 0) {
    gMu = num(perMuAi.value) / (c / 100)
    gTank = gMu * V / W
  } else if (ov === 'ppm' && c > 0 && num(ppmTarget.value) > 0) {
    gTank = num(ppmTarget.value) * V / (10 * c)
    gMu = num(ppmTarget.value) * W / (10 * c)
  }
  if (!gTank || !gMu) return
  if (nv === 'times') times.value = Math.max(1, Math.round(V * 1000 / gTank))
  else if (nv === 'per_mu') perMu.value = +gMu.toFixed(2)
  else if (nv === 'per_mu_ai') perMuAi.value = c > 0 ? +(gMu * c / 100).toFixed(2) : num(perMuAi.value)
  else if (nv === 'ppm') ppmTarget.value = c > 0 ? Math.max(1, Math.round(gTank * 10 * c / V)) : num(ppmTarget.value)
})
const needConc = computed(() => mode.value === 'per_mu_ai' || mode.value === 'ppm')
const concValid = computed(() => !needConc.value || (num(conc.value) > 0 && num(conc.value) <= 100))
const valid = computed(() => {
  const V = num(tankL.value), W = num(waterPerMu.value), S = num(mu.value)
  if (V <= 0 || W <= 0 || S <= 0) return false
  if (!concValid.value) return false
  if (mode.value === 'times') return num(times.value) > 0
  if (mode.value === 'per_mu') return num(perMu.value) > 0
  if (mode.value === 'per_mu_ai') return num(perMuAi.value) > 0
  if (mode.value === 'ppm') return num(ppmTarget.value) > 0
  return false
})

// 统一先算「每亩商品量 M（g）」和「每桶商品量 m（g）」，其余全部派生
const perMuGrams = computed(() => {
  if (!valid.value) return 0
  const V = num(tankL.value), W = num(waterPerMu.value)
  if (mode.value === 'times') return V * 1000 / num(times.value) * (W / V)   // = W*1000/N
  if (mode.value === 'per_mu') return num(perMu.value)
  if (mode.value === 'per_mu_ai') return num(perMuAi.value) / concFrac.value
  if (mode.value === 'ppm') return num(ppmTarget.value) * W / (10 * num(conc.value))
  return 0
})
const perTankGrams = computed(() => {
  if (!valid.value) return 0
  if (mode.value === 'times') return num(tankL.value) * 1000 / num(times.value)
  if (mode.value === 'ppm') return num(ppmTarget.value) * num(tankL.value) / (10 * num(conc.value))
  return perMuGrams.value * num(tankL.value) / num(waterPerMu.value)
})
// 每桶药液有效成分 ppm（有含量时才有意义）
const tankPpm = computed(() => {
  if (!valid.value || num(conc.value) <= 0) return null
  return perTankGrams.value * 1000 * concFrac.value / num(tankL.value)
})
// 反推稀释倍数（每亩水 g ÷ 每亩商品量 g）
const backTimes = computed(() => (valid.value && perMuGrams.value > 0)
  ? num(waterPerMu.value) * 1000 / perMuGrams.value : null)
const tanksPerMu = computed(() => (valid.value ? num(waterPerMu.value) / num(tankL.value) : 0))
const totalWater = computed(() => (valid.value ? num(waterPerMu.value) * num(mu.value) : 0))
const totalTanks = computed(() => (valid.value ? totalWater.value / num(tankL.value) : 0))
const totalGrams = computed(() => (valid.value ? perMuGrams.value * num(mu.value) : 0))

const fmtDose = v => {
  if (!isFinite(v) || v <= 0) return '—'
  if (v >= 100) return v.toFixed(0)
  if (v >= 10) return v.toFixed(1)
  return v.toFixed(2)
}
const fmtGen = (v, d = 1) => (!isFinite(v) || v <= 0 ? '—' : v >= 100 ? v.toFixed(0) : v.toFixed(d))
</script>

<template>
  <div>
    <div class="card">
      <h3>🧮 {{ $t('spray.title') }} <span class="hint">{{ $t('spray.titleHint') }}</span></h3>
      <div class="mode-chips">
        <button v-for="o in modeOptions" :key="o.key" class="cat-chip" :class="{ on: mode === o.key }"
                :title="$t('spray.mode.' + o.key + '.hint')" @click="mode = o.key">{{ $t('spray.mode.' + o.key + '.label') }}</button>
      </div>
      <div class="hint-text" style="margin: 4px 0 10px">{{ $t('spray.mode.' + mode + '.hint') }}</div>

      <div class="form-grid">
        <div class="field">
          <label>{{ $t('spray.field.conc') }} {{ needConc ? $t('spray.field.concRequired') : $t('spray.field.concOptional') }}</label>
          <el-input-number v-model="conc" :min="0" :max="100" :step="0.5" :precision="2" controls-position="right" style="width:100%" />
        </div>

        <div v-if="mode === 'times'" class="field">
          <label>{{ $t('spray.field.times') }}</label>
          <el-input-number v-model="times" :min="1" :step="100" controls-position="right" style="width:100%" />
        </div>
        <div v-if="mode === 'per_mu'" class="field">
          <label>{{ $t('spray.field.perMu') }}</label>
          <el-input-number v-model="perMu" :min="0" :step="1" :precision="2" controls-position="right" style="width:100%" />
        </div>
        <div v-if="mode === 'per_mu_ai'" class="field">
          <label>{{ $t('spray.field.perMuAi') }}</label>
          <el-input-number v-model="perMuAi" :min="0" :step="0.5" :precision="2" controls-position="right" style="width:100%" />
        </div>
        <div v-if="mode === 'ppm'" class="field">
          <label>{{ $t('spray.field.ppm') }}</label>
          <el-input-number v-model="ppmTarget" :min="0" :step="10" controls-position="right" style="width:100%" />
        </div>

        <div class="field">
          <label>{{ $t('spray.field.tankL') }}</label>
          <el-input-number v-model="tankL" :min="0.5" :step="1" :precision="1" controls-position="right" style="width:100%" />
          <div class="quick-chips">
            <span v-for="t in TANK_PRESETS" :key="t" class="chip" @click="tankL = t">{{ t }}L</span>
          </div>
        </div>
        <div class="field">
          <label>{{ $t('spray.field.waterPerMu') }}</label>
          <el-input-number v-model="waterPerMu" :min="1" :step="5" controls-position="right" style="width:100%" />
          <div class="quick-chips">
            <span v-for="w in WATER_PRESETS" :key="w" class="chip" @click="waterPerMu = w">{{ w }}L</span>
          </div>
        </div>
        <div class="field">
          <label>{{ $t('spray.field.mu') }}</label>
          <el-input-number v-model="mu" :min="0.1" :step="0.5" :precision="2" controls-position="right" style="width:100%" />
        </div>
      </div>
    </div>

    <div class="card">
      <div class="stat-grid">
        <div class="stat hero">
          <div class="label">{{ $t('spray.stat.perTank', { tankL }) }}</div>
          <div class="value green">{{ fmtDose(perTankGrams) }} <small>{{ valid ? $t('spray.stat.gramUnit') : '' }}</small></div>
          <div class="foot">{{ $t('spray.stat.perTankFoot') }}</div>
        </div>
        <div class="stat">
          <div class="label">{{ $t('spray.stat.ppm') }}</div>
          <div class="value">{{ tankPpm == null ? '—' : fmtGen(tankPpm, 0) }} <small>{{ tankPpm == null ? '' : 'ppm' }}</small></div>
          <div class="foot">{{ $t('spray.stat.ppmFoot') }}</div>
        </div>
        <div class="stat">
          <div class="label">{{ $t('spray.stat.tanksPerMu') }}</div>
          <div class="value">{{ fmtGen(tanksPerMu, 2) }} <small>{{ $t('spray.stat.tankUnit') }}</small></div>
          <div class="foot">{{ $t('spray.stat.perMuFoot', { grams: fmtDose(perMuGrams) }) }}</div>
        </div>
        <div class="stat">
          <div class="label">{{ $t('spray.stat.backTimes') }}</div>
          <div class="value">{{ backTimes == null ? '—' : fmtGen(backTimes, 0) }} <small>{{ backTimes == null ? '' : $t('spray.stat.timesUnit') }}</small></div>
          <div class="foot">{{ $t('spray.stat.backTimesFoot', { water: waterPerMu }) }}</div>
        </div>
      </div>

      <div class="total-row">
        <span>{{ $t('spray.total.waterLabel', { mu }) }} <b>{{ fmtGen(totalWater) }} L</b>{{ $t('spray.total.waterTail', { tanks: fmtGen(totalTanks, 1) }) }}</span>
        <span>{{ $t('spray.total.gramsLabel') }} <b class="money out">{{ fmtDose(totalGrams) }} {{ $t('spray.total.gramMlUnit') }}</b></span>
      </div>

      <div class="hint-text calc-tips">
        {{ $t('spray.tips.line1') }}
        {{ $t('spray.tips.line2') }}
        {{ $t('spray.tips.line3') }}
        <br>⚠ {{ $t('spray.tips.warnPre') }} <router-link to="/pests">{{ $t('spray.tips.pestsLink') }}</router-link> {{ $t('spray.tips.warnPost') }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.mode-chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px; }
.quick-chips { display: flex; gap: 6px; margin-top: 6px; flex-wrap: wrap; }
.chip {
  font-size: 12px; padding: 1px 8px; border-radius: 10px; cursor: pointer;
  background: var(--bg); border: 1px solid var(--line); color: var(--muted);
}
.chip:hover { color: var(--primary-dark); border-color: var(--primary); }
.stat.hero .value { font-size: 30px; }
.total-row {
  display: flex; gap: 18px; flex-wrap: wrap; margin-top: 14px; padding-top: 12px;
  border-top: 1px dashed var(--line); font-size: 13.5px; color: var(--text);
}
.calc-tips { margin-top: 12px; line-height: 1.8; }
.calc-tips a { color: var(--primary-dark); }
</style>
