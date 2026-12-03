<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { today } from '../utils/fmt'
import { HARVEST_GRADES } from '../utils/constants'
import { enumLabel } from '../i18n'
import { useIsMobile } from '../utils/responsive'

const { t } = useI18n()
const auth = useAuthStore()
const batchStore = useBatchStore()
const ui = useUiStore()
const isMobile = useIsMobile()
const list = ref([])
const varieties = ref([])
const treatments = ref([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const form = ref({})
const forceHarvest = ref(false)

const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const isOwner = computed(() => auth.isAdmin || role.value === 'owner')
const myId = computed(() => auth.user?.id || '')
const canEditRow = r => isOwner.value || r.created_by === myId.value
// 亩均分母与后端 /batches/summary 同口径：当前茬填了「实际种植面积」优先用它
const curBatch = computed(() => batchStore.current)
const area = computed(() => {
  const b = curBatch.value
  if (b && +b.planted_area > 0) return +b.planted_area
  return +auth.activeFarm?.area || 1
})
const areaBasisText = computed(() => (curBatch.value && +curBatch.value.planted_area > 0)
  ? t('harvest.msg.area_basis_planted', { n: curBatch.value.planted_area })
  : t('harvest.msg.area_basis_farm', { n: auth.activeFarm?.area || 1 }))
const varietyName = id => varieties.value.find(v => v.id === id)?.name || ''

const sorted = computed(() => [...list.value].sort((a, b) => String(b.date).localeCompare(String(a.date))))
const totalKg = computed(() => list.value.reduce((s, r) => s + (+r.weight || 0), 0))
const goodKg = computed(() => list.value.filter(r => r.grade !== '次果').reduce((s, r) => s + (+r.weight || 0), 0))
const goodRate = computed(() => totalKg.value ? (goodKg.value / totalKg.value * 100).toFixed(1) : '—')
const yieldPerMu = computed(() => (totalKg.value / area.value).toFixed(0))
const gradeRows = computed(() => HARVEST_GRADES.map(g => ({
  grade: g,
  name: enumLabel('grade', g),
  kg: list.value.filter(r => (r.grade || '统货') === g).reduce((s, r) => s + (+r.weight || 0), 0)
})))
const gradeMax = computed(() => Math.max(1, ...gradeRows.value.map(r => r.kg)))

const daily = computed(() => {
  const g = {}
  list.value.forEach(r => { g[r.date] = (g[r.date] || 0) + (+r.weight || 0) })
  return Object.entries(g).sort((a, b) => a[0].localeCompare(b[0])).slice(-14)
})
const dailyMax = computed(() => Math.max(1, ...daily.value.map(d => d[1])))
// 需求 2026-12-01：日采收曲线增强——合计/峰值/柱顶数值
const dailyTotal = computed(() => daily.value.reduce((s, d) => s + (+d[1] || 0), 0))
const peakDay = computed(() => {
  let best = null
  daily.value.forEach(d => { if (!best || +d[1] > +best[1]) best = d })
  return best
})
const fmtKg = v => { const n = +v || 0; return n >= 100 ? Math.round(n).toLocaleString() : String(Math.round(n * 10) / 10) }
const safetyRows = computed(() => treatments.value
  .filter(t => t.safe_until && t.safe_until > today())
  .sort((a, b) => String(a.safe_until).localeCompare(String(b.safe_until))))
const activeSafety = computed(() => {
  const d = form.value.date || today()
  // 审计 H12：后端只拦「用药日期 ≤ 采收日期 < 可采收日期」的记录（safe_until 当天即可采），
  // 补录打药之前的历史采收是合法的。这里以前只看 safe_until，把合法补录也拦死了，
  // 而长工没有「强制提交」勾选，等于完全录不进去。
  return treatments.value.filter(t => t.safe_until && t.date && t.date <= d && t.safe_until > d)
})

async function load() {
  if (!batchStore.currentId) { list.value = []; varieties.value = []; treatments.value = []; return }
  loading.value = true
  try {
    const q = { params: { batch: batchStore.currentId } }
    const [r, v, tr] = await Promise.all([
      client.get('/harvests', q), client.get('/varieties', q), client.get('/pest_treatments', q)
    ])
    list.value = r.data
    varieties.value = v.data
    treatments.value = tr.data
  } finally { loading.value = false }
}

function openCreate() {
  if (!batchStore.currentId) { ElMessage.warning(t('harvest.msg.batch_required')); return }
  forceHarvest.value = false
  form.value = { id: '', date: today(), variety_id: varieties.value[0]?.id || '', grade: '统货', weight: null, price: null, channel: '', customer: '', settle_mode: 'unsold', note: '' }
  dialogVisible.value = true
}

function openEdit(r) {
  forceHarvest.value = false
  form.value = { id: r.id, date: r.date, variety_id: r.variety_id || '', grade: r.grade || '统货', weight: r.weight, price: r.price, channel: r.channel || '', customer: r.customer || '', settle_mode: r.settle_mode || (r.income_id ? 'credit' : 'unsold'), note: r.note || '' }
  dialogVisible.value = true
}

async function save() {
  if (saving.value) return   // 双击会生成两条采收 + 两笔收入
  const f = form.value
  if (!f.date || !( +f.weight > 0)) { ElMessage.warning(t('harvest.msg.date_weight_required')); return }
  if (activeSafety.value.length && !forceHarvest.value) {
    ElMessage.warning(isOwner.value
      ? t('harvest.msg.safety_owner')
      : t('harvest.msg.safety_worker'))
    return
  }
  const payload = isOwner.value
    ? {
        batch_id: batchStore.currentId, date: f.date, variety_id: f.variety_id || '',
        grade: f.grade || '统货', weight: +f.weight || 0, price: +f.price || 0,
        channel: f.channel || '', customer: f.customer || '', settle_mode: f.settle_mode || 'unsold',
        note: (f.note || '').trim(), force: forceHarvest.value ? 1 : 0,
        force_note: forceHarvest.value ? (f.note || '').trim() : ''
      }
    : {
        batch_id: batchStore.currentId, date: f.date, variety_id: f.variety_id || '',
        grade: f.grade || '统货', weight: +f.weight || 0,
        note: (f.note || '').trim()
      }
  saving.value = true
  try {
    if (f.id) await client.put('/harvests/' + f.id, payload)
    else await client.post('/harvests', payload)
    dialogVisible.value = false
    await load()
    const generated = isOwner.value && f.settle_mode !== 'unsold' && +f.price > 0
    ElMessage.success(generated ? t('harvest.msg.saved_with_income') : t('harvest.msg.saved_unsold'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('harvest.msg.save_failed'))
  } finally {
    saving.value = false
  }
}

async function remove(r) {
  if (!(await confirmAction(t('harvest.msg.delete_confirm', { date: r.date }), t('harvest.msg.delete_title'), { type: 'warning' }))) return
  await client.delete('/harvests/' + r.id)
  await load()
  ElMessage.success(t('harvest.msg.deleted'))
}

watch(() => batchStore.currentId, load)
onMounted(async () => {
  if (canWrite.value) ui.setAction({ label: t('harvest.action.new'), fn: openCreate })
  await batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div v-if="safetyRows.length" class="card safety-card">
      <h3>{{ $t('harvest.safety.title') }} <span class="hint">{{ $t('harvest.safety.hint') }}</span></h3>
      <div v-for="t in safetyRows" :key="t.id" class="safety-row">
        <span><b>{{ t.product }}</b> · {{ t.pest_name || $t('harvest.safety.unlabeled') }}</span>
        <span>{{ $t('harvest.safety.treated_on', { date: t.date }) }} <b>{{ t.safe_until }}</b></span>
      </div>
    </div>

    <div class="stat-grid">
        <div class="stat"><div class="label">{{ $t('harvest.stat.total.label') }}</div><div class="value">{{ totalKg.toLocaleString() }} <small>kg</small></div><div class="foot">{{ $t('harvest.stat.total.foot', { yield: yieldPerMu, basis: areaBasisText }) }}</div></div>
      <div class="stat"><div class="label">{{ $t('harvest.stat.good_rate.label') }}</div><div class="value green">{{ goodRate }}<small> %</small></div><div class="foot">{{ $t('harvest.stat.good_rate.foot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('harvest.stat.premium.label') }}</div><div class="value">{{ (gradeRows[0]?.kg || 0).toLocaleString() }} <small>kg</small></div><div class="foot">{{ $t('harvest.stat.premium.foot', { pct: totalKg ? ((gradeRows[0]?.kg || 0) / totalKg * 100).toFixed(1) : 0 }) }}</div></div>
      <div class="stat"><div class="label">{{ $t('harvest.stat.culls.label') }}</div><div class="value">{{ (gradeRows[2]?.kg || 0).toLocaleString() }} <small>kg</small></div><div class="foot">{{ $t('harvest.stat.culls.foot') }}</div></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3>{{ $t('harvest.grade.title') }}</h3>
        <div v-for="g in gradeRows" :key="g.grade" class="bar-row">
          <span class="bar-label">{{ g.name }}</span>
          <div class="bar-track"><div class="bar-fill" :style="{ width: (g.kg / gradeMax * 100) + '%' }"></div></div>
          <span class="bar-val">{{ g.kg.toLocaleString() }} kg</span>
        </div>
      </div>
      <div class="card">
        <h3>{{ $t('harvest.daily.title') }} <span class="hint">{{ $t('harvest.daily.hint') }}</span></h3>
        <div v-if="!daily.length" class="empty">{{ $t('harvest.daily.empty') }}</div>
        <div v-else class="day-bars">
          <div v-for="[d, kg] in daily" :key="d" class="day-bar">
            <span class="day-val" :class="{ peak: peakDay && peakDay[0] === d }">{{ fmtKg(kg) }}</span>
            <div class="day-fill" :class="{ peak: peakDay && peakDay[0] === d }"
                 :style="{ height: Math.max(2, kg / dailyMax * 78) + '%' }"
                 :title="$t('harvest.daily.bar_title', { date: d.slice(5), kg: (+kg).toLocaleString() })"></div>
            <span class="day-label">{{ d.slice(5) }}</span>
          </div>
        </div>
        <div v-if="daily.length" class="day-hint">
          {{ $t('harvest.daily.summary_days', { n: daily.length }) }} <b>{{ dailyTotal.toLocaleString() }}</b> kg · {{ $t('harvest.daily.summary_peak') }} <b>{{ peakDay ? fmtKg(peakDay[1]) : '—' }}</b> kg{{ $t('harvest.daily.peak_date', { date: peakDay ? peakDay[0].slice(5) : '—' }) }} · {{ $t('harvest.daily.summary_peak_day') }}
        </div>
      </div>
    </div>

    <div class="card">
      <h3>{{ $t('harvest.table.title') }} <span class="hint">{{ $t('harvest.table.hint') }}</span></h3>
      <div v-if="isMobile" class="harvest-cards">
        <div v-for="row in sorted" :key="row.id" class="harvest-card">
          <div class="hc-top">
            <b>{{ row.date }} · {{ varietyName(row.variety_id) || $t('harvest.table.no_variety') }}</b>
            <span class="badge" :class="row.grade === '精品' ? 'ok' : row.grade === '次果' ? 'warn' : ''">{{ enumLabel('grade', row.grade || '统货') }}</span>
          </div>
          <div class="hc-main">
            <span class="hc-kg">{{ row.weight }} kg</span>
            <span v-if="isOwner">{{ row.price ? '¥' + row.price + '/kg' : $t('harvest.table.no_price') }}</span>
            <span v-if="isOwner" class="badge" :class="row.settle_mode === 'cash' ? 'ok' : row.settle_mode === 'credit' ? 'warn' : ''">
              {{ enumLabel('settle', row.settle_mode || 'unsold') }}
            </span>
            <span v-if="row.force" class="badge warn">{{ $t('harvest.table.forced_badge') }}</span>
          </div>
          <div v-if="isOwner && (row.customer || row.channel)" class="hc-meta">{{ row.channel }} {{ row.customer }}</div>
          <div v-if="row.note" class="hc-meta">{{ row.note }}</div>
          <div v-if="canWrite && canEditRow(row)" class="hc-ops">
            <el-button size="small" @click="openEdit(row)">{{ $t('harvest.action.edit') }}</el-button>
            <el-button size="small" type="danger" plain @click="remove(row)">{{ $t('harvest.action.delete') }}</el-button>
          </div>
        </div>
        <div v-if="!sorted.length" class="empty">{{ $t('harvest.empty.hint') }}</div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="sorted" v-loading="loading" size="small">
          <el-table-column prop="date" :label="$t('harvest.table.date')" width="110" />
          <el-table-column :label="$t('harvest.table.variety')" min-width="110">
            <template #default="{ row }">{{ varietyName(row.variety_id) || '—' }}</template>
          </el-table-column>
          <el-table-column :label="$t('harvest.table.grade')" width="90">
            <template #default="{ row }">
              <span class="badge" :class="row.grade === '精品' ? 'ok' : row.grade === '次果' ? 'warn' : ''">{{ enumLabel('grade', row.grade || '统货') }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="$t('harvest.table.weight')" width="100">
            <template #default="{ row }">{{ row.weight }}</template>
          </el-table-column>
          <el-table-column v-if="isOwner" :label="$t('harvest.table.unit_price')" width="110">
            <template #default="{ row }">{{ row.price || '—' }}</template>
          </el-table-column>
          <el-table-column v-if="isOwner" prop="channel" :label="$t('harvest.table.channel')" min-width="110" />
          <el-table-column v-if="isOwner" :label="$t('harvest.table.settle')" width="120">
            <template #default="{ row }">
              <!-- 需求 2026-11-30：现结/赊账 与 ⚠强采 两个 badge 在 90px 窄列里
                   挤压重叠；改用 flex 容器 + gap，放不下时自动换行 -->
              <div class="settle-badges">
                <span class="badge" :class="row.settle_mode === 'cash' ? 'ok' : row.settle_mode === 'credit' ? 'warn' : ''">
                  {{ enumLabel('settle', row.settle_mode || 'unsold') }}
                </span>
                <span v-if="row.force" class="badge warn" :title="$t('harvest.table.forced_title', { by: row.force_by || $t('harvest.common.owner') })">{{ $t('harvest.table.forced_badge') }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column v-if="isOwner" prop="customer" :label="$t('harvest.table.customer')" min-width="100" />
          <el-table-column v-if="isOwner" :label="$t('harvest.table.sales')" width="90">
            <template #default="{ row }">
              <span v-if="row.income_id" class="badge ok">{{ $t('harvest.table.income_generated') }}</span>
              <span v-else class="badge">{{ $t('harvest.table.income_pending') }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="note" :label="$t('harvest.table.note')" min-width="110" />
          <el-table-column :label="$t('harvest.table.actions')" width="140">
            <template #default="{ row }">
              <el-button v-if="canWrite && canEditRow(row)" size="small" @click="openEdit(row)">{{ $t('harvest.action.edit') }}</el-button>
              <el-button v-if="canWrite && canEditRow(row)" size="small" type="danger" plain @click="remove(row)">{{ $t('harvest.action.delete') }}</el-button>
            </template>
          </el-table-column>
          <template #empty>
            <el-empty :description="$t('harvest.empty.hint')" :image-size="80" />
          </template>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="form.id ? $t('harvest.dialog.edit_title') : $t('harvest.dialog.create_title')" width="520px">
      <div class="form-grid">
        <div class="field"><label>{{ $t('harvest.form.date') }}</label><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" /></div>
        <div class="field"><label>{{ $t('harvest.form.variety') }}</label>
          <el-select v-model="form.variety_id" clearable :placeholder="$t('harvest.form.variety_ph')" style="width:100%">
            <el-option v-for="v in varieties" :key="v.id" :value="v.id" :label="v.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('harvest.form.grade') }}</label>
          <el-select v-model="form.grade" style="width:100%">
            <el-option v-for="g in HARVEST_GRADES" :key="g" :value="g" :label="enumLabel('grade', g)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('harvest.form.weight') }}</label><el-input-number v-model="form.weight" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div v-if="isOwner" class="field"><label>{{ $t('harvest.form.price') }}</label><el-input-number v-model="form.price" :min="0" :precision="2" controls-position="right" style="width:100%" /></div>
        <div v-if="isOwner" class="field"><label>{{ $t('harvest.form.settle') }}</label>
          <el-select v-model="form.settle_mode" style="width:100%">
            <el-option :label="$t('harvest.form.settle_cash')" value="cash" />
            <el-option :label="$t('harvest.form.settle_credit')" value="credit" />
            <el-option :label="$t('harvest.form.settle_unsold')" value="unsold" />
          </el-select>
        </div>
        <div v-if="isOwner" class="field"><label>{{ $t('harvest.form.customer') }}</label><el-input v-model="form.customer" :placeholder="$t('harvest.form.customer_ph')" /></div>
        <div v-if="isOwner" class="field"><label>{{ $t('harvest.form.channel') }}</label><el-input v-model="form.channel" :placeholder="$t('harvest.form.channel_ph')" /></div>
        <div v-if="isOwner" class="field full">
          <div class="hint-line">{{ $t('harvest.form.hint_owner') }}</div>
        </div>
        <div v-else class="field full">
          <div class="hint-line">{{ $t('harvest.form.hint_worker') }}</div>
        </div>
        <div v-if="activeSafety.length" class="field full">
          <div class="safety-inline">
            {{ $t('harvest.form.safety_inline') }}
            <span v-for="t in activeSafety" :key="t.id">{{ t.product }}{{ $t('harvest.form.safety_ok_on', { date: t.safe_until }) }} </span>
          </div>
          <el-checkbox v-if="isOwner" v-model="forceHarvest" style="margin-top:6px">{{ $t('harvest.form.force_confirm') }}</el-checkbox>
          <div v-else class="hint-line" style="color:#b91c1c">{{ $t('harvest.form.force_worker_hint') }}</div>
        </div>
        <div class="field full"><label>{{ $t('harvest.form.note') }}</label><el-input v-model="form.note" /></div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('harvest.dialog.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ $t('harvest.dialog.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.bar-row { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; font-size: 13px; }
/* 固定 42px 时英文 "Premium"/"Standard" 需 54px 会溢出（中文 2~3 字刚好）。
     改为内容自适应，最多占 40% 行宽，长词不换行也不撑破父容器。 */
.bar-label { min-width: 42px; max-width: 40%; flex: 0 1 auto; color: var(--muted); white-space: nowrap; }
.bar-track { flex: 1; height: 12px; background: var(--bg); border-radius: 6px; overflow: hidden; }
.bar-fill { height: 100%; background: var(--primary); border-radius: 6px; }
.bar-val { width: 110px; text-align: right; font-variant-numeric: tabular-nums; }
.day-bars { display: flex; align-items: flex-end; gap: 8px; height: 170px; padding-top: 10px; overflow-x: auto; }
.day-bar { flex: 1; min-width: 30px; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 4px; }
.day-fill { width: 70%; background: var(--primary); border-radius: 4px 4px 0 0; min-height: 2px; }
.day-fill.peak { background: var(--primary-dark, #2f5d3a); }
.day-val { font-size: 9.5px; font-weight: 600; color: var(--text); white-space: nowrap; }
.day-val.peak { color: var(--primary-dark, #2f5d3a); }
.day-hint { font-size: 12px; color: var(--muted); line-height: 1.8; margin-top: 6px; }
.day-label { font-size: 10px; color: var(--muted); white-space: nowrap; }
.stat .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.stat .value { font-size: 24px; font-weight: 700; }
.stat .value small { font-size: 13px; color: var(--muted); font-weight: 400; }
.stat .foot { font-size: 12px; color: var(--muted); margin-top: 4px; }
.safety-card { border-color: #fca5a5; background: #fff7f7; }
.safety-row { display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 6px 0; border-bottom: 1px dashed #fca5a5; font-size: 13px; }
.safety-row:last-child { border-bottom: none; }
.safety-inline { font-size: 12px; color: var(--red); background: var(--red-soft); border-radius: 6px; padding: 6px 10px; }
.hint-line { font-size: 12px; color: var(--muted); }
.harvest-cards { display: flex; flex-direction: column; gap: 8px; }
.harvest-card { border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; }
.hc-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 14px; }
.hc-main { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 4px; font-size: 13px; color: var(--muted); }
.hc-kg { font-size: 20px; font-weight: 700; color: var(--text); }
/* 结算列双 badge：弹性换行防重叠（2026-11-30） */
.settle-badges { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; }
.hc-meta { font-size: 12px; color: var(--muted); margin-top: 3px; }
.hc-ops { display: flex; gap: 6px; margin-top: 6px; }
</style>
