<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { fmtMoney, today } from '../utils/fmt'
import { csvRow } from '../utils/csv'
import { EXP_CAT, HARVEST_GRADES } from '../utils/constants'
import { enumLabel } from '../i18n'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

const { t } = useI18n()
const ui = useUiStore()
const auth = useAuthStore()
const batchStore = useBatchStore()
const isMobile = useIsMobile()
const exp = ref([])
const inc = ref([])
const harvest = ref([])
const batchSummary = ref([])
const scope = ref('current')

const currentSummary = computed(() => batchSummary.value.find(b => b.id === batchStore.currentId) || null)
const scopeLabel = computed(() => scope.value === 'current' ? t('reports.scope.current') : t('reports.scope.all'))
const scopeProfit = computed(() => {
  if (scope.value === 'current' && currentSummary.value) return currentSummary.value
  if (scope.value === 'all') {
    return batchSummary.value.reduce((s, b) => ({
      expense: (s.expense || 0) + (+b.expense || 0),
      income: (s.income || 0) + (+b.income || 0),
      actual_cost: (s.actual_cost || 0) + (+b.actual_cost || 0),
      profit: (s.profit || 0) + (+b.profit || 0),
      book_profit: (s.book_profit || 0) + (+b.book_profit || 0),
      cash_profit: (s.cash_profit || 0) + (+b.cash_profit || 0),
      receivable_outstanding: (s.receivable_outstanding || 0) + (+b.receivable_outstanding || 0)
    }), {})
  }
  return null
})

function sumBy(list, filter, key) {
  return list.filter(filter).reduce((s, e) => s + (+e[key] || 0), 0)
}

/* 亩均分母与后端 /batches/summary 同口径：
   当前茬优先用「实际种植面积」（planted_area），未填回退农场面积；全部数据档按农场面积。 */
const area = computed(() => {
  const s = currentSummary.value
  if (scope.value === 'current' && s && s.area_basis === 'batch' && +s.planted_area > 0) return +s.planted_area
  return +auth.activeFarm?.area || 1
})
const areaBasisText = computed(() => {
  const s = currentSummary.value
  if (scope.value === 'current' && s && s.area_basis === 'batch') return t('reports.area.batch', { area: s.planted_area })
  return t('reports.area.farm', { area: auth.activeFarm?.area || 1 })
})
const tExp = computed(() => sumBy(exp.value, () => true, 'amount'))
const tInc = computed(() => sumBy(inc.value, () => true, 'amount'))
const kg = computed(() => sumBy(inc.value, () => true, 'weight'))
const harvestKg = computed(() => sumBy(harvest.value, () => true, 'weight'))
const goodKg = computed(() => harvest.value.filter(h => h.grade !== '次果').reduce((s, h) => s + (+h.weight || 0), 0))
const goodRate = computed(() => harvestKg.value ? (goodKg.value / harvestKg.value * 100).toFixed(1) : '—')
const yieldPerMu = computed(() => (harvestKg.value / area.value).toFixed(0))
const gradeRows = computed(() => HARVEST_GRADES.map(g => ({
  grade: g, kg: harvest.value.filter(h => (h.grade || '统货') === g).reduce((s, h) => s + (+h.weight || 0), 0)
})))
const gradeTotal = computed(() => Math.max(1, ...gradeRows.value.map(r => r.kg)))
const harvestDaily = computed(() => {
  const g = {}
  harvest.value.forEach(h => { g[h.date] = (g[h.date] || 0) + (+h.weight || 0) })
  return Object.entries(g).sort((a, b) => a[0].localeCompare(b[0])).slice(-14)
})
const harvestDailyMax = computed(() => Math.max(1, ...harvestDaily.value.map(d => d[1])))

/* 科目汇总 */
const catRows = computed(() => {
  const cats = {}
  exp.value.forEach(e => {
    cats[e.category] = cats[e.category] || { n: 0, s: 0 }
    cats[e.category].n++
    cats[e.category].s += +e.amount || 0
  })
  return Object.entries(cats).sort((a, b) => b[1].s - a[1].s)
})

/* 按月汇总 */
const monthRows = computed(() => {
  const months = {}
  exp.value.forEach(e => {
    const m = String(e.date).slice(0, 7)
    months[m] = months[m] || { out: 0, inc: 0 }
    months[m].out += +e.amount || 0
  })
  inc.value.forEach(e => {
    const m = String(e.date).slice(0, 7)
    months[m] = months[m] || { out: 0, inc: 0 }
    months[m].inc += +e.amount || 0
  })
  return Object.keys(months).sort().map(m => ({ m, ...months[m], bal: months[m].inc - months[m].out }))
})
// 需求 2026-12-01：按月收支汇总加双系列柱状图（最近 12 个月）
const chartMonths = computed(() => monthRows.value.slice(-12))
const chartMax = computed(() => Math.max(1, ...chartMonths.value.map(d => Math.max(+d.out || 0, +d.inc || 0))))
const monthTotalOut = computed(() => monthRows.value.reduce((s, d) => s + (+d.out || 0), 0))
const monthTotalInc = computed(() => monthRows.value.reduce((s, d) => s + (+d.inc || 0), 0))
const fmtShort = v => { const n = +v || 0; return Math.abs(n) >= 10000 ? (n / 10000).toFixed(1) + t('reports.chart.wan') : Math.abs(n) >= 1000 ? (n / 1000).toFixed(1) + 'k' : String(Math.round(n)) }

/* 品种产出 */
const varietyRows = computed(() => {
  const groups = {}
  inc.value.forEach(e => {
    const key = e.variety || t('reports.variety.unlabeled')
    groups[key] = groups[key] || { kg: 0, amount: 0 }
    groups[key].kg += +e.weight || 0
    groups[key].amount += +e.amount || 0
  })
  return Object.entries(groups).sort((a, b) => b[1].amount - a[1].amount)
})

function exportCSV() {
  const rows = [[t('reports.csv.type'), t('reports.csv.date'), t('reports.csv.catVariety'), t('reports.csv.itemChannel'), t('reports.csv.weight'), t('reports.csv.price'), t('reports.csv.amount'), t('reports.csv.note')]]
  exp.value.forEach(e => rows.push([t('reports.csv.expense'), e.date, enumLabel('expCat', e.category), e.item, '', '', e.amount, e.note || '']))
  inc.value.forEach(e => rows.push([t('reports.csv.income'), e.date, e.variety, e.channel || '', e.weight || '', e.price || '', e.amount, '']))
  const csv = rows.map(r => csvRow(r)).join('\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' }))
  a.download = t('reports.csv.filename') + today() + '.csv'
  a.click()
  URL.revokeObjectURL(a.href)
}

async function loadData() {
  if (!batchStore.currentId) return
  const q = scope.value === 'current' ? { params: { batch: batchStore.currentId } } : {}
  const [e, i, s, h] = await Promise.all([
    client.get('/expenses', q), client.get('/incomes', q), client.get('/batches/summary'),
    client.get('/harvests', q)
  ])
  exp.value = e.data
  inc.value = i.data
  batchSummary.value = s.data
  harvest.value = h.data
}

watch(scope, loadData)
// 切换农场/茬期后重取：否则「本茬」口径会停留在上一农场的茬
watch(() => batchStore.currentId, loadData)
onMounted(async () => {
  ui.setAction({ label: t('reports.action.exportCsv'), fn: exportCSV })
  await batchStore.load()
  await loadData()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div style="margin-bottom:14px">
      <button class="cat-chip" :class="{ on: scope === 'current' }" @click="scope = 'current'">{{ $t('reports.scope.current') }}</button>
      <button class="cat-chip" :class="{ on: scope === 'all' }" @click="scope = 'all'">{{ $t('reports.scope.allChip') }}</button>
      <span class="hint-text" style="margin-left:8px">{{ $t('reports.scopeHint', { scope: scopeLabel, area: areaBasisText }) }}</span>
    </div>

    <div class="stat-grid">
      <div class="stat"><div class="label">{{ $t('reports.stat.expense') }}</div><div class="value red">{{ fmtMoney(tExp) }}</div><div class="foot">{{ $t('reports.stat.perMu', { amount: fmtMoney(tExp / area) }) }}</div></div>
      <div class="stat"><div class="label">{{ $t('reports.stat.income') }}</div><div class="value green">{{ fmtMoney(tInc) }}</div><div class="foot">{{ $t('reports.stat.perMu', { amount: fmtMoney(tInc / area) }) }}</div></div>
      <div class="stat"><div class="label">{{ $t('reports.stat.bookProfit') }}</div><div class="value" :class="tInc - tExp >= 0 ? 'green' : 'red'">{{ fmtMoney(tInc - tExp) }}</div><div class="foot">{{ $t('reports.stat.footBook') }}</div></div>
      <div class="stat"><div class="label">{{ $t('reports.stat.ioRatio') }}</div><div class="value" :class="tInc >= tExp ? 'green' : 'red'">{{ tExp > 0 ? (tInc / tExp).toFixed(2) : '—' }}</div><div class="foot">{{ $t('reports.stat.footIo') }}</div></div>
    </div>

    <div v-if="scopeProfit" class="card dual-profit">
      <span>{{ $t('reports.dual.cash') }} <b :class="scopeProfit.cash_profit >= 0 ? 'money in' : 'money out'">{{ fmtMoney(scopeProfit.cash_profit) }}</b></span>
      <span>{{ $t('reports.dual.book') }} <b :class="scopeProfit.book_profit >= 0 ? 'money in' : 'money out'">{{ fmtMoney(scopeProfit.book_profit) }}</b></span>
      <span>{{ $t('reports.dual.fullCost') }} <b :class="scopeProfit.profit >= 0 ? 'money in' : 'money out'">{{ fmtMoney(scopeProfit.profit) }}</b></span>
      <span class="hint-text">
        {{ $t('reports.dual.hint', { amount: fmtMoney(scopeProfit.receivable_outstanding || 0) }) }}
      </span>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3>{{ $t('reports.cat.title') }}</h3>
        <div v-if="isMobile" class="m-card-list">
          <MobileCard v-for="row in catRows" :key="row[0]" :title="enumLabel('expCat', row[0])"
                      :subtitle="fmtMoney(row[1].s)">
            <template #badges>
              <span class="tag" :style="{ background: (EXP_CAT[row[0]] || '#94a3b8') + '22', color: EXP_CAT[row[0]] || '#64748b' }">{{ enumLabel('expCat', row[0]) }}</span>
            </template>
            <dl>
              <div>
                <dt>{{ $t('reports.cat.colCount') }}</dt>
                <dd>{{ row[1].n }}</dd>
              </div>
              <div>
                <dt>{{ $t('reports.cat.colAmount') }}</dt>
                <dd><span class="money out">{{ fmtMoney(row[1].s) }}</span></dd>
              </div>
              <div>
                <dt>{{ $t('reports.cat.colRatio') }}</dt>
                <dd>{{ tExp ? (row[1].s / tExp * 100).toFixed(1) : 0 }}%</dd>
              </div>
            </dl>
          </MobileCard>
          <div v-if="!catRows.length" class="empty">{{ $t('reports.empty') }}</div>
        </div>
        <div v-else class="table-wrap">
          <el-table :data="catRows" size="small">
            <el-table-column :label="$t('reports.cat.colCategory')" width="120">
              <template #default="{ row }">
                <span class="tag" :style="{ background: (EXP_CAT[row[0]] || '#94a3b8') + '22', color: EXP_CAT[row[0]] || '#64748b' }">{{ enumLabel('expCat', row[0]) }}</span>
              </template>
            </el-table-column>
            <el-table-column :label="$t('reports.cat.colCount')" width="70">
              <template #default="{ row }">{{ row[1].n }}</template>
            </el-table-column>
            <el-table-column :label="$t('reports.cat.colAmount')" align="right">
              <template #default="{ row }"><span class="money out">{{ fmtMoney(row[1].s) }}</span></template>
            </el-table-column>
            <el-table-column :label="$t('reports.cat.colRatio')" width="80">
              <template #default="{ row }">{{ tExp ? (row[1].s / tExp * 100).toFixed(1) : 0 }}%</template>
            </el-table-column>
          </el-table>
        </div>
      </div>
      <div class="card">
        <h3>{{ $t('reports.month.title') }} <span class="hint">{{ $t('reports.month.chartHint') }}</span></h3>
        <div v-if="chartMonths.length" class="month-bars">
          <div v-for="d in chartMonths" :key="d.m" class="month-bar">
            <div class="month-vals">
              <span class="mv out">{{ fmtShort(d.out) }}</span>
              <span class="mv in">{{ fmtShort(d.inc) }}</span>
            </div>
            <div class="month-pair">
              <div class="mb out" :style="{ height: Math.max(2, (+d.out || 0) / chartMax * 78) + '%' }"
                   :title="$t('reports.month.barTitleOut', { m: d.m, amount: fmtMoney(d.out) })"></div>
              <div class="mb in" :style="{ height: Math.max(2, (+d.inc || 0) / chartMax * 78) + '%' }"
                   :title="$t('reports.month.barTitleIn', { m: d.m, amount: fmtMoney(d.inc) })"></div>
            </div>
            <div class="month-label">{{ $t('reports.month.monthSuffix', { m: d.m.slice(5) }) }}</div>
          </div>
        </div>
        <div v-if="chartMonths.length" class="hint-text" style="margin:6px 2px 10px">
          {{ $t('reports.month.summaryPrefix', { n: monthRows.length }) }} <b>{{ fmtMoney(monthTotalOut) }}</b> {{ $t('reports.month.summaryMid') }} <b>{{ fmtMoney(monthTotalInc) }}</b> {{ $t('reports.month.summarySuffix') }}
        </div>
        <div v-if="isMobile" class="m-card-list">
          <MobileCard v-for="row in monthRows" :key="row.m" :title="row.m"
                      :subtitle="(row.bal >= 0 ? '+' : '') + fmtMoney(row.bal)">
            <dl>
              <div>
                <dt>{{ $t('reports.month.colOut') }}</dt>
                <dd><span class="money out">{{ fmtMoney(row.out) }}</span></dd>
              </div>
              <div>
                <dt>{{ $t('reports.month.colIn') }}</dt>
                <dd><span class="money in">{{ fmtMoney(row.inc) }}</span></dd>
              </div>
              <div class="m-card__wide">
                <dt>{{ $t('reports.month.colBalance') }}</dt>
                <dd><span class="money" :class="row.bal >= 0 ? 'in' : 'out'">{{ row.bal >= 0 ? '+' : '' }}{{ fmtMoney(row.bal) }}</span></dd>
              </div>
            </dl>
          </MobileCard>
          <div v-if="!monthRows.length" class="empty">{{ $t('reports.empty') }}</div>
        </div>
        <div v-else class="table-wrap">
          <el-table :data="monthRows" size="small">
            <el-table-column prop="m" :label="$t('reports.month.colMonth')" width="100" />
            <el-table-column :label="$t('reports.month.colOut')" align="right">
              <template #default="{ row }"><span class="money out">{{ fmtMoney(row.out) }}</span></template>
            </el-table-column>
            <el-table-column :label="$t('reports.month.colIn')" align="right">
              <template #default="{ row }"><span class="money in">{{ fmtMoney(row.inc) }}</span></template>
            </el-table-column>
            <el-table-column :label="$t('reports.month.colBalance')" align="right">
              <template #default="{ row }">
                <span class="money" :class="row.bal >= 0 ? 'in' : 'out'">{{ row.bal >= 0 ? '+' : '' }}{{ fmtMoney(row.bal) }}</span>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="!monthRows.length" class="empty">{{ $t('reports.empty') }}</div>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>{{ $t('reports.batch.title') }} <span class="hint">{{ $t('reports.batch.hint') }}</span></h3>
      <div v-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in batchSummary" :key="row.id" :title="row.name" :subtitle="(row.start_date || '') + ' ~ ' + (row.end_date || '')">
          <template #badges>
            <span class="badge" :class="row.status === 'active' ? 'ok' : ''">{{ row.status === 'active' ? $t('reports.status.active') : $t('reports.status.closed') }}</span>
            <span v-if="row.id === batchStore.currentId" class="badge ok">{{ $t('reports.batch.currentBadge') }}</span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('reports.batch.colNetProfit') }}</dt>
              <dd><span class="money" :class="row.profit >= 0 ? 'in' : 'out'">{{ row.profit >= 0 ? '+' : '' }}{{ fmtMoney(row.profit) }}</span></dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colIncome') }}</dt>
              <dd><span class="money in">{{ fmtMoney(row.income) }}</span></dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colExpense') }}</dt>
              <dd><span class="money out">{{ fmtMoney(row.expense) }}</span></dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colActualCost') }}</dt>
              <dd><span class="money out">{{ fmtMoney(row.actual_cost) }}</span></dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colBookProfit') }}</dt>
              <dd><span class="money" :class="row.book_profit >= 0 ? 'in' : 'out'">{{ fmtMoney(row.book_profit) }}</span></dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colCashProfit') }}</dt>
              <dd><span class="money" :class="row.cash_profit >= 0 ? 'in' : 'out'">{{ fmtMoney(row.cash_profit) }}</span></dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colRemain') }}</dt>
              <dd>{{ fmtMoney(row.remain_value) }}</dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colCostPerMu') }}</dt>
              <dd>{{ fmtMoney(row.cost_per_mu) }}</dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colYield') }}</dt>
              <dd>{{ row.yield_per_mu }} kg/亩</dd>
            </div>
            <div>
              <dt>{{ $t('reports.batch.colGoodRate') }}</dt>
              <dd>{{ row.good_rate }}%</dd>
            </div>
          </dl>
        </MobileCard>
        <div v-if="!batchSummary.length" class="empty">{{ $t('reports.batch.hint') }}</div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="batchSummary" size="small">
          <el-table-column :label="$t('reports.batch.colName')" min-width="130">
            <template #default="{ row }">
              {{ row.name }}
              <span v-if="row.id === batchStore.currentId" class="badge ok">{{ $t('reports.batch.currentBadge') }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colStatus')" width="90">
            <template #default="{ row }">
              <span class="badge" :class="row.status === 'active' ? 'ok' : ''">{{ row.status === 'active' ? $t('reports.status.active') : $t('reports.status.closed') }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colExpense')" align="right">
            <template #default="{ row }"><span class="money out">{{ fmtMoney(row.expense) }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colActualCost')" align="right">
            <template #default="{ row }"><span class="money out">{{ fmtMoney(row.actual_cost) }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colRemain')" align="right">
            <template #default="{ row }">{{ fmtMoney(row.remain_value) }}</template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colBookProfit')" align="right">
            <template #default="{ row }"><span class="money" :class="row.book_profit >= 0 ? 'in' : 'out'">{{ fmtMoney(row.book_profit) }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colCashProfit')" align="right">
            <template #default="{ row }"><span class="money" :class="row.cash_profit >= 0 ? 'in' : 'out'">{{ fmtMoney(row.cash_profit) }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colCostPerMu')" align="right">
            <template #default="{ row }">{{ fmtMoney(row.cost_per_mu) }}</template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colYield')" align="right">
            <template #default="{ row }">{{ row.yield_per_mu }}</template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colGoodRate')" align="right">
            <template #default="{ row }">{{ row.good_rate }}%</template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colIncome')" align="right">
            <template #default="{ row }"><span class="money in">{{ fmtMoney(row.income) }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colNetProfit')" align="right">
            <template #default="{ row }">
              <span class="money" :class="row.profit >= 0 ? 'in' : 'out'">{{ row.profit >= 0 ? '+' : '' }}{{ fmtMoney(row.profit) }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="$t('reports.batch.colDates')" min-width="170">
            <template #default="{ row }">{{ row.start_date || '' }} ~ {{ row.end_date || '' }}</template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <div class="card">
      <h3>{{ $t('reports.harvest.title') }} <span class="hint">{{ $t('reports.harvest.hint') }}</span></h3>
      <div class="io-flex">
        <div class="io-item"><div class="io-label">{{ $t('reports.harvest.totalLabel') }}</div><div class="io-val">{{ harvestKg.toLocaleString() }} <small>kg</small></div></div>
        <div class="io-item"><div class="io-label">{{ $t('reports.harvest.yieldLabel') }}</div><div class="io-val">{{ yieldPerMu }} <small>{{ $t('reports.harvest.unitPerMu') }}</small></div></div>
        <div class="io-item"><div class="io-label">{{ $t('reports.harvest.goodRateLabel') }}</div><div class="io-val green">{{ goodRate }}<small>%</small></div></div>
        <div class="io-item"><div class="io-label">{{ $t('reports.harvest.cullLabel') }}</div><div class="io-val">{{ (gradeRows[2]?.kg || 0).toLocaleString() }} <small>kg</small></div></div>
      </div>
      <div class="grid-2" style="margin-top:14px">
        <div>
          <div class="sub-title">{{ $t('reports.harvest.gradeTitle') }}</div>
          <div v-for="g in gradeRows" :key="g.grade" class="grade-row">
            <span class="grade-name">{{ enumLabel('grade', g.grade) }}</span>
            <div class="grade-track"><div class="grade-fill" :style="{ width: (g.kg / gradeTotal * 100) + '%' }"></div></div>
            <span class="grade-val">{{ g.kg.toLocaleString() }} kg</span>
          </div>
          <div v-if="!harvestKg" class="empty" style="padding:18px">{{ $t('reports.harvest.empty') }}</div>
        </div>
        <div>
          <div class="sub-title">{{ $t('reports.harvest.dailyTitle') }}</div>
          <div v-if="!harvestDaily.length" class="empty" style="padding:18px">{{ $t('reports.harvest.empty') }}</div>
          <div v-else class="day-bars">
            <div v-for="[d, v] in harvestDaily" :key="d" class="day-bar">
              <div class="day-fill" :style="{ height: Math.max(2, v / harvestDailyMax * 100) + '%' }" :title="v + ' kg'"></div>
              <span class="day-label">{{ d.slice(5) }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>{{ $t('reports.io.title') }}</h3>
      <div class="io-flex">
        <div class="io-item"><div class="io-label">{{ $t('reports.io.cumYield') }}</div><div class="io-val">{{ harvestKg ? harvestKg.toLocaleString() : 0 }} <small>kg</small></div></div>
        <div class="io-item"><div class="io-label">{{ $t('reports.io.revenuePerMu') }}</div><div class="io-val green">{{ fmtMoney(tInc / area) }}</div></div>
        <div class="io-item"><div class="io-label">{{ $t('reports.io.costPerMu') }}</div><div class="io-val red">{{ fmtMoney(tExp / area) }}</div></div>
        <div class="io-item"><div class="io-label">{{ $t('reports.io.profitPerMu') }}</div><div class="io-val" :class="tInc >= tExp ? 'green' : 'red'">{{ fmtMoney((tInc - tExp) / area) }}</div></div>
        <div class="io-item"><div class="io-label">{{ $t('reports.io.avgPrice') }}</div><div class="io-val">{{ kg ? (tInc / kg).toFixed(2) : '—' }} <small>{{ $t('reports.io.unitSold') }}</small></div></div>
      </div>
    </div>

    <div class="card">
      <h3>{{ $t('reports.variety.title') }} <span class="hint">{{ $t('reports.variety.hint') }}</span></h3>
      <div v-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in varietyRows" :key="row[0]" :title="row[0]"
                    :subtitle="(row[1].kg ? row[1].kg.toLocaleString() : 0) + ' kg'">
          <dl>
            <div>
              <dt>{{ $t('reports.variety.colAmount') }}</dt>
              <dd><span class="money in">{{ fmtMoney(row[1].amount) }}</span></dd>
            </div>
            <div>
              <dt>{{ $t('reports.variety.colAvgPrice') }}</dt>
              <dd>{{ row[1].kg ? (row[1].amount / row[1].kg).toFixed(2) : '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('reports.variety.colShare') }}</dt>
              <dd>{{ tInc ? (row[1].amount / tInc * 100).toFixed(1) : 0 }}%</dd>
            </div>
          </dl>
        </MobileCard>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="varietyRows" size="small">
          <el-table-column :label="$t('reports.variety.colVariety')" min-width="120">
            <template #default="{ row }">{{ row[0] }}</template>
          </el-table-column>
          <el-table-column :label="$t('reports.variety.colKg')" width="110">
            <template #default="{ row }">{{ row[1].kg ? row[1].kg.toLocaleString() : 0 }}</template>
          </el-table-column>
          <el-table-column :label="$t('reports.variety.colAmount')" align="right">
            <template #default="{ row }"><span class="money in">{{ fmtMoney(row[1].amount) }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('reports.variety.colAvgPrice')" width="140" align="right">
            <template #default="{ row }">{{ row[1].kg ? (row[1].amount / row[1].kg).toFixed(2) : '—' }}</template>
          </el-table-column>
          <el-table-column :label="$t('reports.variety.colShare')" width="90">
            <template #default="{ row }">{{ tInc ? (row[1].amount / tInc * 100).toFixed(1) : 0 }}%</template>
          </el-table-column>
        </el-table>
        <div v-if="!varietyRows.length" class="empty">{{ $t('reports.variety.empty') }}</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* 需求 2026-12-01：按月收支汇总双系列柱状图 */
.month-bars { display: flex; align-items: flex-end; gap: 10px; height: 175px; overflow-x: auto; }
.month-bar { flex: 1; min-width: 34px; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 3px; }
.month-vals { display: flex; gap: 5px; }
.mv { font-size: 9px; white-space: nowrap; }
.mv.out { color: var(--red); }
.mv.in { color: var(--green); }
.month-pair { display: flex; align-items: flex-end; gap: 3px; height: 118px; }
.mb { width: 13px; border-radius: 3px 3px 0 0; min-height: 2px; }
.mb.out { background: var(--red); }
.mb.in { background: var(--green); }
.month-label { font-size: 10px; color: var(--muted); white-space: nowrap; }
.io-flex { display: flex; gap: 32px; justify-content: space-around; flex-wrap: wrap; padding: 8px 0; }
.io-item { text-align: center; }
.io-label { color: var(--muted); font-size: 12px; }
.io-val { font-size: 26px; font-weight: 700; }
.io-val small { font-size: 13px; color: var(--muted); font-weight: 400; }
.io-val.green { color: var(--green); }
.io-val.red { color: var(--red); }
.sub-title { font-size: 12px; color: var(--muted); margin-bottom: 8px; }
.grade-row { display: flex; align-items: center; gap: 10px; margin-bottom: 9px; font-size: 13px; }
/* 固定 44px 时英文 "Premium"/"Standard" 需 56px 会溢出容器（中文 2 字刚好）。
   改为内容自适应、最多占 40%，长词不换行。与 HarvestView 的 .bar-label 同因同治。 */
.grade-name { min-width: 44px; max-width: 40%; flex: 0 1 auto; color: var(--muted); white-space: nowrap; }
.grade-track { flex: 1; height: 11px; background: var(--bg); border-radius: 6px; overflow: hidden; }
.grade-fill { height: 100%; background: var(--primary); border-radius: 6px; }
.grade-val { width: 105px; text-align: right; font-variant-numeric: tabular-nums; }
.day-bars { display: flex; align-items: flex-end; gap: 7px; height: 140px; padding-top: 6px; overflow-x: auto; }
.day-bar { flex: 1; min-width: 24px; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 4px; }
.day-fill { width: 70%; background: var(--primary); border-radius: 4px 4px 0 0; min-height: 2px; }
.day-label { font-size: 10px; color: var(--muted); white-space: nowrap; }
.dual-profit { display: flex; gap: 22px; flex-wrap: wrap; align-items: center; font-size: 13px; color: var(--muted); }
.dual-profit b { font-size: 15px; }
.hint-text { font-size: 12px; color: var(--muted); }
</style>
