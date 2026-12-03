<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { useI18n } from 'vue-i18n'
import client from '../api/client'
import { csvRow } from '../utils/csv'

const { t, te, locale } = useI18n()
const meta = ref(null)
const model = ref('tomgro')
const params = ref({})
const running = ref(false)
const result = ref(null)
const dirty = ref(false)
const activeSeries = ref([])
const hover = ref(null)

// label 存 i18n 子 key，展示时经 series computed 翻译（pg.series.*）
const SERIES = {
  tomgro: [
    { key: 'LAI', label: 'LAI', color: '#2f7d4f', axis: 2 },
    { key: 'N', label: 'N', color: '#8b5cf6', axis: 2 },
    { key: 'Wleaf', label: 'Wleaf', color: '#16a34a', axis: 1 },
    { key: 'Wstem', label: 'Wstem', color: '#a16207', axis: 1 },
    { key: 'Wfruit', label: 'Wfruit', color: '#dc2626', axis: 1 },
    { key: 'WfruitRipe', label: 'WfruitRipe', color: '#ea580c', axis: 1 },
    { key: 'DMtotal', label: 'DMtotal', color: '#1d4ed8', axis: 1 }
  ],
  tomsim: [
    { key: 'LAI', label: 'LAI', color: '#2f7d4f', axis: 2 },
    { key: 'trusses', label: 'trusses', color: '#8b5cf6', axis: 2 },
    { key: 'growingFruits', label: 'growingFruits', color: '#b45309', axis: 2 },
    { key: 'DMleaf', label: 'DMleaf', color: '#16a34a', axis: 1 },
    { key: 'DMstem', label: 'DMstem', color: '#a16207', axis: 1 },
    { key: 'DMfruit', label: 'DMfruit', color: '#dc2626', axis: 1 },
    { key: 'DMripe', label: 'DMripe', color: '#ea580c', axis: 1 },
    { key: 'fruitFraction', label: 'fruitFraction', color: '#0e7490', axis: 2 }
  ],
  aquacrop: [
    { key: 'CC', label: 'CC', color: '#2f7d4f', axis: 2 },
    { key: 'Tr', label: 'Tr', color: '#0ea5e9', axis: 2 },
    { key: 'Ks_sto', label: 'Ks_sto', color: '#f59e0b', axis: 2 },
    { key: 'Dr', label: 'Dr', color: '#92400e', axis: 1 },
    { key: 'Biomass', label: 'Biomass', color: '#1d4ed8', axis: 1 },
    { key: 'HI', label: 'HI', color: '#8b5cf6', axis: 2 },
    { key: 'Yield', label: 'Yield', color: '#dc2626', axis: 1 }
  ]
}
const series = computed(() => (SERIES[model.value] || []).map(s => ({ ...s, label: t('pg.series.' + s.label) })))
const active = computed(() => {
  const names = activeSeries.value.length ? activeSeries.value : defaultSeries()
  return series.value.filter(s => names.includes(s.key))
})
function defaultSeries() {
  if (model.value === 'aquacrop') return ['CC', 'Biomass', 'Yield']
  return model.value === 'tomgro' ? ['LAI', 'DMtotal', 'Wfruit'] : ['LAI', 'DMripe', 'DMfruit']
}

// label 存 i18n 完整 key，模板里 $t(sc.label)
const SCENARIOS = [
  { key: 'base', label: 'pg.scenario.base', env: null },
  { key: 'winter', label: 'pg.scenario.winter', env: { temp_mean: 15, radiation: 6, co2: 400 } },
  { key: 'co2', label: 'pg.scenario.co2', env: { temp_mean: 21, radiation: 14, co2: 800 } },
  { key: 'summer', label: 'pg.scenario.summer', env: { temp_mean: 28, radiation: 22, co2: 400 } }
]
const activeScenario = ref('base')
function applyScenario(sc) {
  activeScenario.value = sc.key
  if (sc.env) Object.assign(params.value, sc.env)
}

// 后端参数表的中文名/中文说明/中文单位保持原样（后端是源），这里只做显示映射：
// 按参数 key（p[0]，如 temp_mean）取 pg.param.* / pg.paramDesc.*，未命中回退原文，
// 保证新增参数不会显示裸 key、也不会空白。
function paramLabel(p) {
  const key = 'pg.param.' + p[0]
  return te(key) ? t(key) : p[1]
}
function paramDesc(p) {
  const key = 'pg.paramDesc.' + p[0]
  return te(key) ? t(key) : (p[7] || '')
}
// 单位是短符号串（含 / 、空格、℃ 等，不适合直接当 i18n key），单独用一张显示表；
// 表里没有的单位原样显示。
const UNIT_EN = {
  '株/m²': 'plants/m²',
  // 英文标签已含 days/nodes/fruits，单位不再重复显示（中文仍保留 天/节/个）
  '天': '',
  '节': '',
  '个': '',
  '节/天': 'nodes/day',
  '/天': '/day',
  '/天 @25℃': '/day @25℃',
  '℃·d (基点6℃)': '℃·d (base 6℃)',
  '℃·d (基点4℃)': '℃·d (base 4℃)',
  'g DM/个/天': 'g DM/fruit/day'
}
function paramUnit(unit) {
  if (locale.value !== 'en') return unit
  return Object.prototype.hasOwnProperty.call(UNIT_EN, unit) ? UNIT_EN[unit] : unit
}
const modelNotes = computed(() => {
  const key = 'pg.modelNotes.' + model.value
  if (te(key)) return t(key)
  return meta.value?.[model.value]?.notes || ''
})
// 参考文献条目夹有中文注释（如「（dN/dt = Nm·f(T)，5 状态变量）」），按
// 模型+序号覆盖；缺条目回退后端原文。为避免后端条目顺序变化导致串行错译，
// 只有原文与译文的起始词（通常是作者名/机构）一致时才采用译文。
function refText(m, i, raw) {
  const key = 'pg.ref.' + m + '.' + i
  if (!te(key)) return raw
  const tr = t(key)
  const head = s => (String(s).match(/^[\w\u4e00-\u9fff]+/) || [''])[0]
  return head(tr) === head(raw) ? tr : raw
}

const paramGroups = computed(() => {
  const m = meta.value?.[model.value]
  if (!m) return []
  const envKeys = ['temp_mean', 'radiation', 'co2', 'density', 'days']
  return [
    { key: 'env', name: t('pg.group.env'), list: m.params.filter(p => envKeys.includes(p[0])) },
    { key: 'model', name: t('pg.group.model'), list: m.params.filter(p => !envKeys.includes(p[0])) }
  ].filter(g => g.list.length)
})
const decimalsOf = step => (String(step).split('.')[1] || '').length

function switchModel(m) {
  // 共享环境参数带入新模型，其余用新模型默认值（表单与运行 state 永远一致）
  const oldEnv = {}
  for (const k of ['temp_mean', 'radiation', 'co2', 'days']) oldEnv[k] = params.value[k]
  model.value = m
  const def = {}
  meta.value[m].params.forEach(([key, _label, d]) => { def[key] = d })
  for (const k of ['temp_mean', 'radiation', 'co2', 'days']) {
    if (oldEnv[k] != null && def[k] != null) def[k] = oldEnv[k]
  }
  params.value = def
  activeSeries.value = defaultSeries()
  result.value = null
  dirty.value = false
}
function applyDefaults() {
  const def = {}
  meta.value[model.value].params.forEach(([key, _label, d]) => { def[key] = d })
  params.value = def
  activeScenario.value = 'base'
}

watch(params, () => { dirty.value = true }, { deep: true })

async function loadMeta() {
  const r = await client.get('/model_playground/meta')
  meta.value = r.data
  applyDefaults()
  dirty.value = false
}
async function run() {
  running.value = true
  try {
    const r = await client.post('/model_playground/run', { model: model.value, params: params.value })
    result.value = r.data
    activeSeries.value = defaultSeries()
    dirty.value = false
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('pg.msg.runFailed'))
  } finally {
    running.value = false
  }
}
const chartVisible = ref(false)

function openChart() {
  if (!result.value?.daily?.length) { ElMessage.warning(t('pg.msg.runFirst')); return }
  chartVisible.value = true
}
function exportCsv() {
  if (!result.value?.daily?.length) return
  const rows = result.value.daily
  const keys = Object.keys(rows[0])
  const csv = [csvRow(keys)].concat(rows.map(r => csvRow(keys.map(k => r[k])))).join('\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' }))
  a.download = model.value + '_simulation.csv'
  a.click()
  URL.revokeObjectURL(a.href)
}

/* SVG 折线图：双 y 轴（干重 g/m² 左轴；计数/指数右轴）+ 悬停读值 */
const chart = computed(() => {
  if (!result.value?.daily?.length) return null
  const rows = result.value.daily
  const picks = active.value.filter(s => rows[0][s.key] != null)
  if (!picks.length) return null
  const W = 720, H = 300, padL = 46, padR = 46, padB = 26, padT = 12
  const n = rows.length
  const xs = i => padL + (W - padL - padR) * (i / (n - 1))
  const axes = { 1: { keys: [] }, 2: { keys: [] } }
  picks.forEach(s => axes[s.axis].keys.push(s.key))
  const v = {}
  for (const a of [1, 2]) {
    const vals = rows.flatMap(r => axes[a].keys.map(k2 => +r[k2] || 0)).filter(x => isFinite(x))
    v[a] = Math.max(0.001, ...vals) * 1.08
  }
  const hasAxis2 = axes[2].keys.length > 0
  if (!hasAxis2) v[2] = v[1]   // 无右轴序列时右轴虚位
  const ys = (val, axis) => padT + (H - padT - padB) * (1 - val / v[axis])
  const lines = picks.map(s => ({
    ...s,
    points: rows.map((r, i) => `${xs(i).toFixed(1)},${ys(+r[s.key] || 0, s.axis).toFixed(1)}`).join(' ')
  }))
  const grid = axis => [0, 0.25, 0.5, 0.75, 1].map(f => ({ y: ys(v[axis] * f, axis), v: v[axis] * f }))
  const xticks = [0, Math.floor(n / 4), Math.floor(n / 2), Math.floor(n * 3 / 4), n - 1]
    .map(i => ({ x: xs(i), v: rows[i].day }))
  const fmtTick = axis => (v[axis] >= 10 ? 0 : 2)
  return { W, H, lines, grid1: grid(1), grid2: grid(2), xticks, v, fmt1: fmtTick(1), fmt2: fmtTick(2), xs, ys, rows, hasAxis2 }
})

function onChartMove(evt) {
  if (!chart.value) { hover.value = null; return }
  const svg = evt.currentTarget
  const rect = svg.getBoundingClientRect()
  const scale = chart.value.W / rect.width
  const x = (evt.clientX - rect.left) * scale
  const { padL, padR, rows, xs } = chart.value
  if (x < padL - 6 || x > chart.value.W - padR + 6) { hover.value = null; return }
  const frac = Math.min(1, Math.max(0, (x - padL) / (chart.value.W - padL - padR)))
  const idx = Math.round(frac * (rows.length - 1))
  const picks = active.value.filter(s => rows[0][s.key] != null)
  hover.value = { idx, day: rows[idx].day, x: xs(idx),
                  vals: picks.map(s => ({ label: s.label, color: s.color, v: rows[idx][s.key] })) }
}
const fmtNum = v => (Math.abs(v) >= 100 ? Math.round(v).toLocaleString() : +(+v).toFixed(2))

const SUMMARY_KEYS = ['nodes', 'lai', 'dm_total', 'fruit_dm', 'ripe_dm', 'hi', 'fruit_fresh_gm2',
  'fruit_fresh_tha', 'trusses', 'fruit_dm_on_plant', 'yield_tha', 'cc_final', 'yield_dm']
const summaryRows = computed(() => {
  const s = result.value?.summary
  if (!s) return []
  const hiLabel = model.value === 'tomgro'
    ? t('pg.summary.hi_onplant') : t('pg.summary.hi_harvested')
  return Object.entries(s).map(([k, v]) => ({
    k,
    label: k === 'hi' ? hiLabel : SUMMARY_KEYS.includes(k) ? t('pg.summary.' + k) : k,
    v
  }))
})

onMounted(async () => {
  await loadMeta()
})
</script>

<template>
  <div>
    <div class="card">
      <!-- 需求 2026-11-30：左侧导航已有「模型实验室」，页面内不再重复二级标题，
           副标题说明保留为一行提示文字 -->
      <div class="hint-text" style="margin-bottom:6px">
        {{ $t('pg.subtitle') }}
      </div>
      <div class="mode-chips">
        <button class="cat-chip" :class="{ on: model === 'tomgro' }" @click="switchModel('tomgro')">{{ $t('pg.model.tomgro') }}</button>
        <button class="cat-chip" :class="{ on: model === 'tomsim' }" @click="switchModel('tomsim')">{{ $t('pg.model.tomsim') }}</button>
        <button class="cat-chip" :class="{ on: model === 'aquacrop' }" @click="switchModel('aquacrop')">{{ $t('pg.model.aquacrop') }}</button>
        <span class="hint-text" style="margin-left:6px">{{ $t('pg.scenarioLabel') }}</span>
        <button v-for="sc in SCENARIOS" :key="sc.key" class="cat-chip" :class="{ on: activeScenario === sc.key }"
                @click="applyScenario(sc)">{{ $t(sc.label) }}</button>
        <el-button size="small" text type="primary" @click="applyDefaults">{{ $t('pg.action.resetDefaults') }}</el-button>
      </div>
      <div v-if="meta" class="model-notes">{{ modelNotes }}</div>
    </div>

    <div v-if="meta" class="pg-grid">
      <div class="card">
        <h3>{{ $t('pg.title.params') }}</h3>
        <div v-for="g in paramGroups" :key="g.key">
          <div class="pg-group">{{ g.name }}</div>
          <!-- 需求 2026-11-30：参数列表从纵向改为横向网格 -->
          <div class="param-row">
            <div v-for="p in g.list" :key="p[0]" class="field param-cell">
              <label>{{ paramLabel(p) }} <span v-if="paramUnit(p[6])" class="hint">{{ paramUnit(p[6]) }}</span></label>
              <el-input-number v-model="params[p[0]]" :min="p[3]" :max="p[4]" :step="p[5]"
                               :precision="decimalsOf(p[5])" controls-position="right"
                               style="width:100%" />
              <div v-if="paramDesc(p)" class="hint-text">{{ paramDesc(p) }}</div>
            </div>
          </div>
        </div>
        <div class="param-actions">
          <el-button type="primary" :loading="running" @click="run">{{ $t('pg.action.run') }}</el-button>
          <el-button @click="openChart">{{ $t('pg.action.dailyChart') }}</el-button>
        </div>
      </div>

      <div v-if="result" class="card">
        <h3>{{ $t('pg.title.summary') }} <span class="hint">{{ $t('pg.summaryHint') }}</span></h3>
        <div class="stat-grid">
          <div v-for="row in summaryRows" :key="row.k" class="stat">
            <div class="label">{{ row.label }}</div>
            <div class="value">{{ row.v }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 需求 2026-11-30：逐日曲线从内嵌卡片改为弹出窗口（含导出 CSV 与悬停读值） -->
    <el-dialog v-model="chartVisible" :title="$t('pg.action.dailyChart')" width="min(1100px, 96vw)" top="4vh" class="chart-dialog">
      <div v-if="dirty" class="hint-text" style="margin-bottom:6px;color:#92400e">
        {{ $t('pg.chart.dirty') }}
      </div>
      <div class="legend">
        <button v-for="s in series" :key="s.key" class="lg-chip"
                :class="{ on: active.some(a => a.key === s.key) }"
                :style="{ '--c': s.color }" @click="
                  activeSeries.includes(s.key)
                    ? activeSeries = activeSeries.filter(k => k !== s.key)
                    : activeSeries = [...activeSeries, s.key]">
          {{ s.label }}<template v-if="s.axis === 2"> ⟂</template>
        </button>
      </div>
      <div v-if="chart" class="chart-wrap">
        <svg :viewBox="'0 0 ' + chart.W + ' ' + chart.H" class="chart-svg" @mousemove="onChartMove" @mouseleave="hover = null">
          <g v-for="(g, i) in chart.grid1" :key="'g1' + i">
            <line :x1="46" :y1="g.y" :x2="chart.W - 10" :y2="g.y" stroke="#e5e7eb" stroke-width="1" />
            <text :x="4" :y="g.y + 4" font-size="10" fill="#9ca3af">{{ chart.fmt1 ? Math.round(g.v) : +g.v.toFixed(2) }}</text>
          </g>
          <template v-if="chart.hasAxis2">
            <g v-for="(g, i) in chart.grid2" :key="'g2' + i">
              <text :x="chart.W - 8" :y="g.y + 4" font-size="10" fill="#b45309" text-anchor="end">{{ chart.fmt2 ? Math.round(g.v) : +g.v.toFixed(2) }}</text>
            </g>
          </template>
          <text :x="4" :y="10" font-size="9" fill="#6b7280">g/m²</text>
          <text v-if="chart.hasAxis2" :x="chart.W - 8" :y="10" font-size="9" fill="#b45309" text-anchor="end">{{ $t('pg.chart.axisRight') }}</text>
          <g v-for="t in chart.xticks" :key="'tx' + t.x">
            <text :x="t.x" :y="chart.H - 8" font-size="10" fill="#9ca3af" text-anchor="middle">{{ t.v }}d</text>
          </g>
          <line v-if="hover" :x1="hover.x" :y1="12" :x2="hover.x" :y2="chart.H - 26" stroke="#94a3b8" stroke-dasharray="3,3" />
          <polyline v-for="l in chart.lines" :key="l.key" :points="l.points" fill="none"
                    :stroke="l.color" stroke-width="2" stroke-linejoin="round" />
        </svg>
        <div v-if="hover" class="hover-tip">
          <b>{{ $t('pg.chart.day', { n: hover.day }) }}</b>
          <div v-for="v in hover.vals" :key="v.label">
            <span :style="{ color: v.color, fontWeight: 700 }">●</span> {{ $t('pg.chart.hoverLine', { label: v.label, v: fmtNum(v.v) }) }}
          </div>
        </div>
      </div>
      <div v-else class="empty">{{ $t('pg.chart.empty') }}</div>
      <template #footer>
        <el-button size="small" text type="primary" @click="exportCsv">{{ $t('pg.action.exportCsv') }}</el-button>
        <el-button @click="chartVisible = false">{{ $t('pg.action.close') }}</el-button>
      </template>
    </el-dialog>


    <div v-if="meta" class="card">
      <h3>{{ $t('pg.title.refs') }}</h3>
      <ul class="ref-list">
        <li v-for="(r, i) in meta[model].refs" :key="i">{{ refText(model, i, r) }}</li>
      </ul>
      <div class="hint-text" style="margin-top:8px">
        ⚠ {{ $t('pg.refs.lead1') }}<b>{{ $t('pg.refs.tool') }}</b>{{ $t('pg.refs.lead2') }}<b>{{ $t('pg.refs.potential') }}</b>{{ $t('pg.refs.tail') }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.mode-chips { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 8px; }
.model-notes { margin-top: 10px; font-size: 12.5px; color: var(--muted); background: var(--bg); border-radius: 8px; padding: 8px 10px; line-height: 1.7; }
.pg-grid { display: flex; flex-direction: column; gap: 12px; }
.pg-group { font-size: 12px; font-weight: 700; color: var(--primary-dark, #2f5d3a); margin: 10px 0 4px; }
/* 需求 2026-11-30：参数列表横向网格（auto-fill 自适应列数），替代原 320px 侧栏纵向列表 */
.param-row { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 8px 14px; }
.param-cell { min-width: 0; }
.param-actions { display: flex; gap: 10px; margin-top: 12px; }
/* 逐日曲线弹出窗口：body 限高滚动 */
.chart-dialog :deep(.el-dialog__body) { max-height: 74vh; overflow-y: auto; }
.legend { display: flex; gap: 6px; flex-wrap: wrap; margin: 8px 0; }
.lg-chip {
  font-size: 12px; padding: 2px 9px; border-radius: 10px; cursor: pointer;
  border: 1px solid var(--line); background: #fff; color: var(--muted);
  /* 实测高 25px：图例 chip 也是可点的筛选控件，触屏要有 40px。
     只抬高度、不改行高，避免把 7 个 chip 撑成多行挤掉图表。 */
  min-height: 40px; display: inline-flex; align-items: center;
}
.lg-chip.on { border-color: var(--c); color: var(--c); font-weight: 600; background: color-mix(in srgb, var(--c) 8%, white); }
.chart-wrap { position: relative; overflow-x: auto; }
.chart-svg { width: 100%; height: auto; background: #fcfcfb; border-radius: 8px; display: block; }
.hover-tip {
  position: absolute; top: 8px; left: 56px; pointer-events: none;
  background: rgba(255,255,255,.96); border: 1px solid var(--line); border-radius: 8px;
  padding: 6px 10px; font-size: 12px; line-height: 1.6; box-shadow: 0 2px 8px rgba(0,0,0,.08);
}
.ref-list { margin: 6px 0 0 18px; font-size: 12.5px; color: var(--muted); line-height: 1.8; }


/* 2026-12-02 移动端：viewport 宽 390px 时 SVG 按 viewBox 等比缩放即可，
   不再需要 560px 固定宽度（那会让手机横向拖 170px 才能看全曲线）。 */
@media (max-width: 760px) {
  .chart-svg { min-width: 0 !important; }
}
</style>
