<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import client from '../api/client'
import { useUiStore } from '../stores/ui'
import TrendChart from '../components/charts/TrendChart.vue'
// 菜价品名来自上游中文源（后端/上游不可改），这里按当前语言做显示层映射；
// 未命中的品名降级显示中文原文，避免出现裸 key 或空白。
import priceItemZh from '../i18n/locales/zh/priceItem'
import priceItemEn from '../i18n/locales/en/priceItem'

const { t, locale } = useI18n()
const priceItemMap = computed(() => (locale.value === 'en' ? priceItemEn : priceItemZh))
const priceItemLabel = name => (name == null ? '' : (priceItemMap.value[name] ?? name))

const ui = useUiStore()
const menu = ref([])
const curCode = ref(localStorage.getItem('price_code') || 'E000005')
const cur = ref(null)
const loading = ref(false)
const lastRefresh = ref(0)
const overview = ref([])
const overviewLoading = ref(true)

async function loadMenu() {
  try {
    const r = await client.get('/price/menu')
    menu.value = (r.data || []).filter(m => m.type === 'Vegetables')
  } catch { menu.value = [] }
}

async function loadOverview() {
  overviewLoading.value = true
  try {
    const r = await client.get('/price/overview', { _silent: true })
    overview.value = r.data || []
  } catch { overview.value = [] } finally { overviewLoading.value = false }
}

const ovByCode = computed(() => {
  const m = {}
  overview.value.forEach(o => { m[o.code] = o })
  return m
})
const ov = code => ovByCode.value[code] || null
const chipCls = code => {
  const o = ov(code)
  if (!o || o.change == null || o.change === 0) return 'flat'
  return o.change > 0 ? 'up' : 'down'
}
const chipTip = code => {
  const o = ov(code)
  if (!o || o.change == null) return t('price.tip.noChange')
  const pct = o.pct == null ? '' : ` (${o.pct > 0 ? '+' : ''}${o.pct}%)`
  return t('price.tip.change', { price: o.wholesale, change: (o.change > 0 ? '+' : '') + o.change, pct })
}
const upCount = computed(() => overview.value.filter(o => o.change > 0).length)
const downCount = computed(() => overview.value.filter(o => o.change < 0).length)

async function loadPrice(code, force) {
  loading.value = true
  try {
    const r = await client.get('/price/' + code + (force ? '?force=1' : ''))
    cur.value = r.data
    curCode.value = code
    localStorage.setItem('price_code', code)
    return r.data
  } catch (e) {
    ElMessage.warning(e.response?.data?.detail || t('price.msg.loadFailed'))
    return null
  } finally { loading.value = false }
}

async function refreshPrice() {
  if (Date.now() - lastRefresh.value < 60000) {
    ElMessage.warning(t('price.msg.tooFrequent'))
    return
  }
  lastRefresh.value = Date.now()
  await loadMenu()
  const d = await loadPrice(curCode.value, true)
  loadOverview()
  if (!d) return
  if (d.throttled) ElMessage.warning(t('price.msg.justRefreshed'))
  else if (d.stale) ElMessage.warning(t('price.msg.stale', { date: d.fetched_date || '' }))
  else ElMessage.success(t('price.msg.refreshed'))
}

function selectPrice(code) {
  loadPrice(code)
}

const latest = computed(() => cur.value?.latest || {})
const prevDay = computed(() => {
  const trend = (cur.value?.trend || []).filter(t => t.wholesale != null)
  return trend.length >= 2 ? trend[trend.length - 2] : null
})
function deltaOf(key) {
  const p = prevDay.value
  const v = latest.value[key]
  if (!p || p[key] == null || v == null) return null
  const change = +(v - p[key]).toFixed(3)
  if (!change) return null
  return { change, pct: p[key] ? +(change / p[key] * 100).toFixed(2) : null }
}
const cards = computed(() => [
  { label: t('price.card.wholesale'), val: latest.value.wholesale, cls: 'red', delta: deltaOf('wholesale') },
  { label: t('price.card.market'), val: latest.value.market, cls: 'green', delta: deltaOf('market') },
  { label: t('price.card.supermarket'), val: latest.value.supermarket, cls: 'blue', delta: deltaOf('supermarket') }
])

/* 30 天批发价走势（共享 TrendChart） */
const trendRows = computed(() => cur.value?.trend || [])
const trendSeries = computed(() => {
  const values = trendRows.value.map(t => (t.wholesale == null ? null : +t.wholesale))
  const valid = values.filter(v => v != null)
  if (valid.length < 2) return []
  // 缺测日保留为 null：图表按连续段断开，不把缺口连成直线
  return [{ values, color: '#16a34a', width: 2.5, smooth: true, dots: true }]
})
const trendLabels = computed(() => trendRows.value.map(t => String(t.date || '').slice(5)))
const trendGridLabel = (f, [min, max]) => (min + (max - min) * f).toFixed(1)


onMounted(async () => {
  ui.setAction({ label: t('price.action.refresh'), fn: refreshPrice })
  await loadMenu()
  loadOverview()
  await loadPrice(curCode.value)
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div class="card">
      <h3>
        <span>{{ $t('price.title') }} <span class="hint">{{ $t('price.hint') }}</span></span>
        <span v-if="cur" style="font-size:12px;color:var(--muted);font-weight:400">
          {{ priceItemLabel(cur.name) }} {{ $t('price.header.unit', { unit: cur.unit || $t('price.header.unitFallback') }) }} {{ $t('price.header.updatedTo', { date: latest.date || '—' }) }}
          <template v-if="cur.cached"> {{ $t('price.header.cached') }}{{ cur.fetched_date ? $t('price.header.cachedDate', { date: cur.fetched_date }) : '' }}</template>
        </span>
      </h3>
      <div class="cache-hint">
        {{ $t('price.cacheHint1') }}
        <br>{{ $t('price.cacheHint2') }}
      </div>
      <div v-if="cur && cur.stale" class="cache-warn">
        {{ $t('price.staleWarn', { date: cur.fetched_date }) }}
      </div>
      <div v-if="!menu.length" class="empty">{{ $t('price.loadFailedTip') }}</div>
      <template v-else>
        <div class="chip-legend">
          <span>{{ $t('price.legend.prefix') }}</span>
          <span class="legend-dot up">{{ $t('price.legend.up', { n: upCount }) }}</span>
          <span class="legend-dot down">{{ $t('price.legend.down', { n: downCount }) }}</span>
          <span class="legend-dot flat">{{ $t('price.legend.flat') }}</span>
        </div>
        <div style="margin-top:4px">
          <button v-for="m in menu" :key="m.code" class="cat-chip" :class="[chipCls(m.code), { on: m.code === curCode }]"
                  :title="chipTip(m.code)" @click="selectPrice(m.code)">
            {{ priceItemLabel(m.name) }}<span v-if="ov(m.code)?.change != null && ov(m.code).change !== 0" class="chip-delta">
              {{ ov(m.code).change > 0 ? '▲' : '▼' }}{{ ov(m.code).pct == null ? '' : Math.abs(ov(m.code).pct) + '%' }}
            </span>
          </button>
        </div>
      </template>
    </div>

    <div class="card" v-loading="loading">
      <h3 id="priceName">{{ cur ? priceItemLabel(cur.name) : $t('price.loading') }}</h3>
      <div class="stat-grid" style="margin-bottom:8px">
        <div v-for="c in cards" :key="c.label" class="stat">
          <div class="label">{{ c.label }}</div>
          <div class="value" :class="c.cls">
            {{ (c.val == null || c.val === '') ? '—' : (+c.val).toFixed(2) }}
            <span v-if="c.delta" class="delta" :class="c.delta.change > 0 ? 'up' : 'down'">
              {{ c.delta.change > 0 ? '▲' : '▼' }}{{ Math.abs(c.delta.change).toFixed(2) }}
              <em>{{ c.delta.pct == null ? '' : (Math.abs(c.delta.pct)).toFixed(1) + '%' }}</em>
            </span>
          </div>
          <div class="foot">{{ $t('price.footUnit') }}<span v-if="c.val != null && c.val !== ''">{{ $t('price.footKg', { amount: ((+c.val) * 2).toFixed(2) }) }}</span></div>
        </div>
      </div>
      <div v-if="trendSeries.length">
        <div style="font-size:12px;color:var(--muted);margin-bottom:8px">{{ $t('price.trendTitle') }}</div>
        <TrendChart :width="640" :height="220" :padding="{ l: 40, r: 16, t: 16, b: 30 }"
                    :series="trendSeries" :x-labels="trendLabels" :x-tick-count="5" x-grid
                    :grid-fractions="[0.25, 0.5, 0.75]" :grid-label="trendGridLabel" />
      </div>
      <div v-else-if="cur" class="empty">{{ $t('price.noTrend') }}</div>
    </div>
  </div>
</template>

<style scoped>
.cache-hint { font-size: 12px; color: var(--muted); margin-top: 4px; }
.cache-warn {
  font-size: 12px; color: var(--amber); background: var(--amber-soft);
  border-radius: 6px; padding: 6px 10px; margin-top: 8px;
}
.chip-legend { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin: 2px 0 8px; }
.legend-dot { display: inline-flex; align-items: center; gap: 4px; padding: 2px 9px; border-radius: 20px; font-size: 11px; }
.legend-dot::before { content: ''; width: 7px; height: 7px; border-radius: 50%; }
.legend-dot.up { background: #fef2f2; color: #b91c1c; }
.legend-dot.up::before { background: #ef4444; }
.legend-dot.down { background: #f0fdf4; color: #15803d; }
.legend-dot.down::before { background: #22c55e; }
.legend-dot.flat { background: #f8fafc; color: #64748b; }
.legend-dot.flat::before { background: #cbd5e1; }

/* 涨价淡红、降价淡绿、持平中性；选中态只加描边，不覆盖背景色 */
.cat-chip.up { background: #fef2f2; border-color: #fecaca; color: #b91c1c; }
.cat-chip.up:hover { border-color: #ef4444; background: #fee2e2; color: #b91c1c; }
.cat-chip.down { background: #f0fdf4; border-color: #bbf7d0; color: #15803d; }
.cat-chip.down:hover { border-color: #22c55e; background: #dcfce7; color: #15803d; }
.cat-chip.flat { background: #fff; border-color: var(--line); color: var(--text); }
.cat-chip.flat:hover { border-color: var(--primary); color: var(--primary-dark); }
.cat-chip.on { border-color: var(--primary); box-shadow: 0 0 0 2px var(--primary-soft); font-weight: 600; }
.cat-chip.up.on { background: #fee2e2; border-color: #ef4444; color: #b91c1c; box-shadow: 0 0 0 2px #fecaca; }
.cat-chip.down.on { background: #dcfce7; border-color: #22c55e; color: #15803d; box-shadow: 0 0 0 2px #bbf7d0; }
.cat-chip.flat.on { background: var(--primary-soft); border-color: var(--primary); color: var(--primary-dark); box-shadow: 0 0 0 2px var(--primary-soft); }
.chip-delta { margin-left: 4px; font-size: 10px; opacity: .85; }

.stat .value .delta { font-size: 11px; font-weight: 600; margin-left: 4px; }
.stat .value .delta em { font-style: normal; opacity: .8; }
.stat .value .delta.up { color: var(--red); }
.stat .value .delta.down { color: var(--green); }
</style>
