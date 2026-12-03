<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useBatchStore } from '../stores/batch'
import { addDays, fmtMoney, today } from '../utils/fmt'
import { ElMessage } from 'element-plus/es/components/message/index'
import { EXP_CAT } from '../utils/constants'
import StatCard from '../components/StatCard.vue'
import DonutChart from '../components/charts/DonutChart.vue'
import { useI18n } from 'vue-i18n'
import { enumLabel } from '../i18n'

const { t } = useI18n()
const auth = useAuthStore()
const batchStore = useBatchStore()
const exp = ref([])
const inc = ref([])
const inv = ref([])
const tasks = ref([])
const weather = ref(null)
const treatments = ref([])
const forecast = ref(null)
const summary = ref([])

const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const todayPending = computed(() => tasks.value
  .filter(t => !['done', 'skipped'].includes(t.status) && t.due_date <= today())
  .sort((a, b) => String(a.due_date).localeCompare(String(b.due_date))))

async function completeTask(task) {
  // 完成人/完成时间由服务端写入（防止客户端伪造）
  await client.put('/tasks/' + task.id, { status: 'done' })
  task.status = 'done'
  ElMessage.success(t('dash.msg.task_done', { name: task.title }))
}

const safetyRows = computed(() => treatments.value
  .filter(t => t.safe_until && t.safe_until > today())
  .sort((a, b) => String(a.safe_until).localeCompare(String(b.safe_until))))
const topAlerts = computed(() => (weather.value?.alerts || []).slice(0, 4))
const expiringItems = computed(() => {
  const limit = addDays(today(), 30)   // 本地日期，避免 toISOString 的 UTC 偏移
  return inv.value.filter(i => i.expiry_date && i.expiry_date <= limit)
    .sort((a, b) => String(a.expiry_date).localeCompare(String(b.expiry_date)))
})
const daysLeft = s => Math.round((new Date(s + 'T00:00:00') - new Date(today() + 'T00:00:00')) / 86400000)

function sumBy(list, filter, key) {
  return list.filter(filter).reduce((s, e) => s + (+e[key] || 0), 0)
}
function lastMonths(n) {
  const arr = []; const d = new Date()
  for (let i = n - 1; i >= 0; i--) {
    const t = new Date(d.getFullYear(), d.getMonth() - i, 1)
    arr.push(t.getFullYear() + '-' + String(t.getMonth() + 1).padStart(2, '0'))
  }
  return arr
}

/* ---- 统计卡 ---- */
const month = today().slice(0, 7)
const mExp = computed(() => sumBy(exp.value, e => String(e.date).startsWith(month), 'amount'))
const mInc = computed(() => sumBy(inc.value, e => String(e.date).startsWith(month), 'amount'))
const mExpCount = computed(() => exp.value.filter(e => String(e.date).startsWith(month)).length)
const mIncCount = computed(() => inc.value.filter(e => String(e.date).startsWith(month)).length)

/* 当前茬的口径：页面上所有数字都只统计「当前茬」，必须写清楚，
   否则农场主会以为「本月支出」就是全场本月花的钱（差过 4000 元）。 */
const curBatchName = computed(() => batchStore.current?.name || t('dash.cur_batch'))
const curExp = computed(() => sumBy(exp.value, () => true, 'amount'))
const curInc = computed(() => sumBy(inc.value, () => true, 'amount'))
/* 三口径盈亏：用后端 /batches/summary 的唯一结果，不再前端收入−支出自算，
   账面/完全成本/现金的差额由 bridge 桥接行解释。 */
const settle = computed(() => (summary.value || []).find(s => s.id === batchStore.currentId) || null)
const bookProfit = computed(() => settle.value ? settle.value.book_profit : (curInc.value - curExp.value))
const cashProfit = computed(() => settle.value ? settle.value.cash_profit : null)
const bookFoot = computed(() => cashProfit.value == null
  ? t('dash.stats.book_formula')
  : t('dash.stats.cash_foot', { v: fmtMoney(cashProfit.value) }) + (areaLabel.value ? ' · ' + areaLabel.value : ''))
const areaLabel = computed(() => {
  const s = settle.value
  if (!s) return ''
  return s.area_basis === 'batch' ? t('dash.area.by_planted', { n: s.planted_area }) : t('dash.area.by_farm', { n: s.area })
})
const lowStock = computed(() => inv.value.filter(i => (+i.stock) <= (+i.min)))

/* ---- 成本构成环形图（共享 DonutChart） ---- */
const donutData = computed(() => {
  const cats = {}
  exp.value.forEach(e => { cats[e.category] = (cats[e.category] || 0) + (+e.amount || 0) })
  return Object.entries(cats).map(([k, v]) => ({ label: k, value: v, color: EXP_CAT[k] || '#94a3b8' })).sort((a, b) => b.value - a.value)
})
const donutTotal = computed(() => donutData.value.reduce((s, d) => s + d.value, 0))
const donutCenterTexts = computed(() => [
  { text: t('dash.donut.center'), y: 86, size: 12, color: '#6b7280' },
  { text: fmtMoney(donutTotal.value), y: 108, size: 16, weight: 700, color: '#1f2937' }
])

/* ---- 月度收支趋势 ---- */
const trendData = computed(() => lastMonths(6).map(m => ({
  m: m.slice(5),
  out: sumBy(exp.value, e => String(e.date).startsWith(m), 'amount'),
  inc: sumBy(inc.value, e => String(e.date).startsWith(m), 'amount')
})))
const trendMax = computed(() => Math.max(1, ...trendData.value.map(d => Math.max(d.out, d.inc))))
const trendHasData = computed(() => trendData.value.some(d => d.out !== 0 || d.inc !== 0))

async function loadAll() {
  await batchStore.load()
  const q = { params: { batch: batchStore.currentId } }
  const [e, i, v, t, w, pt, fc, sm] = await Promise.all([
    client.get('/expenses', q), client.get('/incomes', q), client.get('/inventory'), client.get('/tasks', q),
    client.get('/weather/alerts', q).catch(() => ({ data: null })),
    client.get('/pest_treatments', q),
    client.get('/yield/forecast', q).catch(() => ({ data: null })),
    client.get('/batches/summary').catch(() => ({ data: [] }))
  ])
  exp.value = e.data; inc.value = i.data; inv.value = v.data; tasks.value = t.data
  weather.value = w.data; treatments.value = pt.data; forecast.value = fc.data
  summary.value = sm.data
}

onMounted(loadAll)
// 切换农场/茬期后必须重新取数：以前不监听，会把上一农场的 currentId 结果一直挂在这里（显示 ¥0）
watch(() => batchStore.currentId, loadAll)
</script>

<template>
  <div>
    <!-- 统计口径提示：以前这些数字只算当前茬却不说明，农场主会当成全场本月数 -->
    <div class="scope-bar">
      <span class="scope-tag">{{ $t('dash.scope.tag', { name: curBatchName }) }}</span>
      <span v-if="batchStore.batches.length > 1" class="scope-hint">
        {{ $t('dash.scope.hint') }}
      </span>
    </div>
    <div class="stat-grid">
      <StatCard :label="$t('dash.stats.batch_expense')" :value="curExp" cls="red" :foot="$t('dash.stats.batch_expense_foot', { n: exp.length })" />
      <StatCard :label="$t('dash.stats.batch_income')" :value="curInc" cls="green" :foot="$t('dash.stats.batch_income_foot', { n: inc.length })" />
      <StatCard :label="$t('dash.stats.book_profit')" :value="bookProfit"
                :cls="bookProfit >= 0 ? 'green' : 'red'"
                :foot="bookFoot" />
      <StatCard :label="$t('dash.stats.month_expense')" :value="mExp" cls="red" :foot="$t('dash.stats.month_expense_foot', { n: mExpCount })" />
      <StatCard :label="$t('dash.stats.month_income')" :value="mInc" cls="green" :foot="$t('dash.stats.month_income_foot', { n: mIncCount })" />
      <StatCard :label="$t('dash.stock.title')" :value="lowStock.length" :cls="lowStock.length > 0 ? 'red' : 'green'" :foot="$t('dash.stock.hint')" raw />
    </div>

    <div v-if="safetyRows.length" class="card alert-danger">
      <h3>⛔ {{ $t('dash.safety.title') }} <span class="hint">{{ $t('dash.safety.hint') }}</span></h3>
      <div v-for="t in safetyRows" :key="t.id" class="alert-row">
        <span><b>{{ t.product }}</b> · {{ t.pest_name || $t('dash.unmarked') }}</span>
        <span>{{ $t('dash.safety.harvest_on', { date: t.safe_until }) }}</span>
        <span class="badge warn">{{ $t('dash.safety.days_left', { n: daysLeft(t.safe_until) }) }}</span>
      </div>
    </div>

    <div v-if="topAlerts.length" class="card alert-warn">
      <h3>⛅ {{ $t('dash.weather.title') }} <span class="hint">{{ $t('dash.weather.hint') }}</span></h3>
      <div v-for="(a, idx) in topAlerts" :key="idx" class="alert-row">
        <span><span class="badge" :class="a.level === 'danger' ? 'warn' : ''">{{ a.type }}</span> {{ a.message }}</span>
        <span class="alert-action">{{ a.action }}</span>
        <span class="hint-text">{{ a.date }}</span>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3>{{ $t('dash.donut.title') }} <span class="hint">{{ $t('dash.donut.hint') }}</span></h3>
        <div class="donut-flex">
          <DonutChart :data="donutData" :size="180" :radius="66" :thickness="30"
                      :center-texts="donutCenterTexts" />
          <div class="legend">
            <template v-if="donutData.length">
              <div v-for="d in donutData" :key="d.label" class="item">
                <span class="sw" :style="{ background: d.color }"></span>{{ enumLabel('expCat', d.label) }} · {{ fmtMoney(d.value) }} ({{ donutTotal ? (d.value / donutTotal * 100).toFixed(0) : 0 }}%)
              </div>
            </template>
            <div v-else style="color:#9ca3af">{{ $t('dash.donut.empty') }}</div>
          </div>
        </div>
      </div>
      <div class="card">
        <h3>{{ $t('dash.trend.title') }} <span class="hint">{{ $t('dash.trend.hint') }}</span></h3>
        <div v-if="!trendHasData" class="empty"><div class="big">📉</div>{{ $t('dash.trend.empty') }}</div>
        <template v-else>
          <div class="bars">
            <div v-for="d in trendData" :key="d.m" class="bar-group">
              <div class="bar-pair">
                <div class="bar out" :style="{ height: Math.max(2, d.out / trendMax * 100) + '%' }" :title="$t('dash.trend.out') + ' ' + fmtMoney(d.out)"></div>
                <div class="bar in" :style="{ height: Math.max(2, d.inc / trendMax * 100) + '%' }" :title="$t('dash.trend.in') + ' ' + fmtMoney(d.inc)"></div>
              </div>
              <div class="bar-label">{{ $t('dash.trend.month', { m: d.m }) }}</div>
            </div>
          </div>
          <div class="legend">
            <div class="item"><span class="sw" style="background:var(--red)"></span>{{ $t('dash.trend.out') }}</div>
            <div class="item"><span class="sw" style="background:var(--green)"></span>{{ $t('dash.trend.in') }}</div>
          </div>
        </template>
      </div>
    </div>

    <div class="card">
      <h3>✅ {{ $t('dash.tasks.title') }} <span class="hint">{{ $t('dash.tasks.hint') }}</span></h3>
      <div v-if="!todayPending.length" class="empty">{{ $t('dash.tasks.empty') }}</div>
      <div v-else>
        <div v-for="t in todayPending" :key="t.id" class="dash-task">
          <el-checkbox v-if="canWrite" :model-value="false" @change="completeTask(t)" />
          <span class="tag">{{ t.type }}</span>
          <span class="dash-title">{{ t.title }}</span>
          <span class="dash-date" :class="{ late: t.due_date < today() }">
            {{ t.due_date < today() ? $t('dash.tasks.overdue_date', { date: t.due_date }) : $t('dash.tasks.today') }}
          </span>
        </div>
      </div>
      <el-button size="small" style="margin-top:10px" @click="$router.push('/tasks')">{{ $t('dash.tasks.all') }}</el-button>
    </div>

    <div class="card">
      <h3>📅 {{ $t('dash.forecast.title') }}
        <span class="hint">{{ $t('dash.forecast.hint') }}</span>
        <span v-if="forecast && forecast.confidence === 'none'" class="badge warn" style="margin-left:6px">{{ $t('dash.forecast.no_sample') }}</span>
        <span v-else-if="forecast && forecast.confidence === 'low'" class="badge warn" style="margin-left:6px">{{ $t('dash.forecast.low_sample') }}</span>
      </h3>
      <div v-if="!forecast" class="empty">{{ $t('dash.forecast.empty') }}</div>
      <div v-else class="forecast-row">
        <div class="forecast-item"><div class="f-label">{{ $t('dash.forecast.expected_total') }}</div><div class="f-val">{{ forecast.expected_total_kg.toLocaleString() }} <small>kg</small></div></div>
        <div class="forecast-item"><div class="f-label">{{ $t('dash.forecast.harvested') }}</div><div class="f-val">{{ forecast.harvested_kg.toLocaleString() }} <small>kg</small></div></div>
        <div class="forecast-item"><div class="f-label">{{ $t('dash.forecast.remaining') }}</div><div class="f-val green">{{ forecast.remaining_kg.toLocaleString() }} <small>kg</small></div></div>
        <div class="forecast-item">
          <div class="f-label">{{ $t('dash.forecast.avg_price') }}<small v-if="forecast.price_basis === 'market'">{{ $t('dash.forecast.price_market') }}</small><small v-else-if="forecast.price_basis === 'default'">{{ $t('dash.forecast.price_default') }}</small></div>
          <div class="f-val">{{ forecast.avg_price }} <small>{{ $t('dash.forecast.yuan_per_kg') }}</small></div>
        </div>
      </div>
      <el-button size="small" style="margin-top:10px" @click="$router.push('/forecast')">{{ $t('dash.forecast.weekly_plan') }}</el-button>
    </div>

    <div class="card">
      <h3>{{ $t('dash.stock.title') }} <span class="hint">{{ $t('dash.stock.hint') }}</span></h3>
      <div v-if="!lowStock.length" class="empty">✅ {{ $t('dash.stock.ok') }}</div>
      <div v-else>
        <div v-for="i in lowStock" :key="i.id" class="low-row">
          <span>{{ i.name }} <span class="badge warn">{{ $t('dash.stock.left', { n: i.stock, unit: i.unit }) }}</span></span>
          <span class="money out">{{ $t('dash.stock.min', { n: i.min, unit: i.unit }) }}</span>
        </div>
      </div>
      <template v-if="expiringItems.length">
        <div class="sub-sep">{{ $t('dash.stock.expiring_title') }}</div>
        <div v-for="i in expiringItems" :key="'e' + i.id" class="low-row">
          <span>{{ i.name }} <span class="badge warn">{{ $t('dash.stock.expiry', { date: i.expiry_date }) }}</span></span>
          <span class="hint-text">{{ $t('dash.stock.left', { n: i.stock, unit: i.unit }) }}</span>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.scope-bar {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  margin: 0 0 10px; font-size: 12px; color: var(--muted);
}
.scope-tag {
  background: var(--primary-soft); color: var(--primary-dark);
  padding: 3px 10px; border-radius: 12px;
}
.low-row {
  padding: 8px 0; border-bottom: 1px solid var(--line);
  display: flex; justify-content: space-between;
}
.low-row:last-child { border-bottom: none; }
.dash-task { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; padding: 7px 0; border-bottom: 1px dashed var(--line); font-size: 13px; }
.dash-task:last-child { border-bottom: none; }
.dash-title { font-weight: 600; }
.dash-date { font-size: 12px; color: var(--muted); }
.dash-date.late { color: var(--red); font-weight: 600; }
.alert-danger { border-color: #fca5a5; background: #fff7f7; }
.alert-warn { border-color: #fcd34d; background: #fffbeb; }
.alert-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; padding: 7px 0; border-bottom: 1px dashed var(--line); font-size: 13px; }
.alert-row:last-child { border-bottom: none; }
.alert-action { color: var(--muted); font-size: 12px; flex: 1; min-width: 180px; }
.hint-text { font-size: 12px; color: var(--muted); }
.forecast-row { display: flex; gap: 24px; flex-wrap: wrap; justify-content: space-around; padding: 6px 0; }
.forecast-item { text-align: center; }
.f-label { font-size: 12px; color: var(--muted); }
.f-val { font-size: 22px; font-weight: 700; }
.f-val small { font-size: 12px; color: var(--muted); font-weight: 400; }
.f-val.green { color: var(--green); }
.sub-sep { font-size: 12px; color: var(--muted); margin: 12px 0 4px; padding-top: 10px; border-top: 1px solid var(--line); }
</style>
