<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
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
import { FERT_KINDS, FERT_METHODS, FERT_TYPES, SOIL_MOISTURE, WATER_UNITS } from '../utils/constants'
import { enumLabel } from '../i18n'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const batchStore = useBatchStore()
const ui = useUiStore()
const router = useRouter()
const list = ref([])
const usages = ref([])
const inventory = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const form = ref({})
const calc = ref({ dilution: 1000, water: 15 })
const isMobile = useIsMobile()
const showEcPh = ref(false)

const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const isOwner = computed(() => auth.isAdmin || role.value === 'owner')
const myId = computed(() => auth.user?.id || '')
const canEditRow = r => isOwner.value || r.created_by === myId.value
const sorted = computed(() => [...list.value].sort((a, b) => String(b.date).localeCompare(String(a.date))))

const waterTotals = computed(() => {
  const m = {}
  list.value.forEach(r => {
    if (r.water_amount == null) return
    const u = r.water_unit || 'm³'
    m[u] = (m[u] || 0) + (+r.water_amount || 0)
  })
  return m
})
const waterSummary = computed(() => {
  const rows = Object.entries(waterTotals.value)
  if (!rows.length) return '—'
  return rows.map(([u, v]) => `${(+v).toFixed(2).replace(/\.00$/, '')} ${u}`).join(' / ')
})
const totalFert = computed(() => list.value.reduce((s, r) => s + (+r.fertilizer_amount || 0), 0))
const ecRows = computed(() => list.value.filter(r => r.ec != null))
const phRows = computed(() => list.value.filter(r => r.ph != null))
const avgEc = computed(() => ecRows.value.length ? (ecRows.value.reduce((s, r) => s + (+r.ec), 0) / ecRows.value.length).toFixed(2) : '—')
const avgPh = computed(() => phRows.value.length ? (phRows.value.reduce((s, r) => s + (+r.ph), 0) / phRows.value.length).toFixed(1) : '—')
const waterCount = computed(() => list.value.filter(r => r.water_amount != null && +r.water_amount > 0).length)
const fertCount = computed(() => list.value.filter(r => (r.kind && r.kind !== '浇水') || (+r.fertilizer_amount || 0) > 0).length)
const lastRecord = computed(() => sorted.value[0] || null)

/* ---- EC 阶段参考（需求 2026-11-30）：范围数据来自 /api/fertigation_ec_guide，
   阶段按当前茬定植日推算，口径与 fertilizer.py 的 STAGES/STAGE_EC_RANGES 一致 ---- */
const ecGuide = ref([])
const ecGuideLoaded = ref(false)
const STAGE_DAY_BOUNDS = [['苗期', 0, 30], ['开花期', 31, 55], ['坐果期', 56, 75], ['膨果期', 76, 105], ['采收期', 106, 99999]]
const currentStage = computed(() => {
  const sd = batchStore.current?.start_date
  if (!sd) return '通用'
  const days = Math.floor((Date.now() - new Date(sd + 'T00:00:00').getTime()) / 86400000)
  if (!Number.isFinite(days) || days < 0) return '通用'
  return (STAGE_DAY_BOUNDS.find(([, lo, hi]) => days >= lo && days <= hi) || ['通用'])[0]
})
const currentEcRange = computed(() => ecGuide.value.find(g => g.stage === currentStage.value) || null)
const ecRisk = computed(() => {
  const g = currentEcRange.value
  const v = form.value.ec
  if (!g || v == null || v === '' || Number.isNaN(+v)) return null
  if (+v > g.max) return { type: 'high', text: g.high }
  if (+v < g.min) return { type: 'low', text: g.low }
  return { type: 'ok' }
})
async function ensureEcGuide() {
  if (ecGuideLoaded.value) return
  try {
    const r = await client.get('/fertigation_ec_guide')
    ecGuide.value = r.data.stages
    ecGuideLoaded.value = true
  } catch { /* 参考数据拉取失败不阻塞记水肥 */ }
}

const calcAmount = computed(() => {
  const d = +calc.value.dilution || 0
  const w = +calc.value.water || 0
  if (!d || !w) return '—'
  const kg = w / d
  return kg >= 1 ? kg.toFixed(2) + ' kg/L' : (kg * 1000).toFixed(1) + ' g/ml'
})

const npk = computed(() => {
  const sums = { n: 0, p: 0, k: 0, counted: 0 }
  usages.value.forEach(u => {
    const inv = inventory.value.find(i => i.name === u.name)
    if (!inv) return
    if (inv.n_pct == null && inv.p_pct == null && inv.k_pct == null) return
    const q = +u.qty || 0
    sums.n += q * (+inv.n_pct || 0) / 100
    sums.p += q * (+inv.p_pct || 0) / 100
    sums.k += q * (+inv.k_pct || 0) / 100
    sums.counted++
  })
  return sums
})

async function load() {
  if (!batchStore.currentId) { list.value = []; usages.value = []; inventory.value = []; return }
  loading.value = true
  try {
    const q = { params: { batch: batchStore.currentId } }
    const r = await client.get('/fertigations', q)
    list.value = r.data
    if (isOwner.value) {
      const [u, i] = await Promise.all([client.get('/usages', q), client.get('/inventory')])
      usages.value = u.data
      inventory.value = i.data
    } else {
      // /usages、/inventory 价格/成本对成员不可读；成员只记水肥，不看 N/P/K 汇总
      usages.value = []
      inventory.value = []
    }
  } finally { loading.value = false }
}

function openCreate() {
  if (!batchStore.currentId) { ElMessage.warning(t('fert.msg.batch_required')); return }
  form.value = {
    id: '', date: today(), kind: '浇水', method: '滴灌',
    formula: '', ec: null, ph: null, recordEcPh: false,
    water_amount: null, water_unit: 'm³', fertilizer_amount: null,
    fertilizer_type: '复合肥', soil_moisture: '适中', note: ''
  }
  ensureEcGuide()
  dialogVisible.value = true
}

function openEdit(r) {
  form.value = {
    id: r.id, date: r.date, kind: r.kind || '浇水', method: r.method || '滴灌',
    formula: r.formula || '', ec: r.ec, ph: r.ph,
    recordEcPh: r.ec != null || r.ph != null,
    water_amount: r.water_amount, water_unit: r.water_unit || 'm³',
    fertilizer_amount: r.fertilizer_amount,
    fertilizer_type: r.fertilizer_type || '复合肥',
    soil_moisture: r.soil_moisture || '适中', note: r.note || ''
  }
  ensureEcGuide()
  dialogVisible.value = true
}

async function save() {
  const f = form.value
  if (!f.date) { ElMessage.warning(t('fert.msg.date_required')); return }
  const isWaterOnly = f.kind === '浇水'
  const payload = {
    batch_id: batchStore.currentId, date: f.date, kind: f.kind, method: f.method,
    formula: isWaterOnly ? '' : (f.formula || '').trim(),
    ec: isOwner.value ? (f.recordEcPh ? f.ec : null) : f.ec,
    ph: isOwner.value ? (f.recordEcPh ? f.ph : null) : f.ph,
    water_amount: f.water_amount, water_unit: f.water_unit || 'm³',
    fertilizer_amount: isWaterOnly ? null : f.fertilizer_amount,
    fertilizer_type: isWaterOnly ? '' : (f.fertilizer_type || ''),
    soil_moisture: f.soil_moisture || '',
    note: (f.note || '').trim()
  }
  if (f.id) await client.put('/fertigations/' + f.id, payload)
  else await client.post('/fertigations', payload)
  dialogVisible.value = false
  await load()
  ElMessage.success(t('fert.msg.saved'))
}

async function remove(r) {
  if (!(await confirmAction(t('fert.msg.delete_confirm', { date: r.date }), t('fert.msg.delete_title'), { type: 'warning' }))) return
  await client.delete('/fertigations/' + r.id)
  await load()
  ElMessage.success(t('fert.msg.deleted'))
}

watch(() => batchStore.currentId, load)
onMounted(async () => {
  if (canWrite.value) ui.setAction({ label: t('fert.action.new'), fn: openCreate })
  await batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div class="card soil-note">
      <span>{{ $t('fert.note.soil') }}</span>
      <el-button v-if="isOwner" size="small" type="primary" plain @click="router.push('/fertilizer')">{{ $t('fert.note.recipes') }}</el-button>
    </div>

    <div class="stat-grid">
      <div class="stat"><div class="label">{{ $t('fert.stat.water.label') }}</div><div class="value">{{ waterSummary }}</div><div class="foot">{{ $t('fert.stat.water.foot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('fert.stat.fert.label') }}</div><div class="value">{{ totalFert.toLocaleString() }} <small>kg</small></div><div class="foot">{{ $t('fert.stat.fert.foot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('fert.stat.counts.label') }}</div><div class="value" style="font-size:22px">{{ waterCount }} / {{ fertCount }} <small>{{ $t('fert.stat.counts.unit') }}</small></div><div class="foot">{{ $t('fert.stat.counts.foot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('fert.stat.last.label') }}</div><div class="value" style="font-size:16px">{{ lastRecord ? lastRecord.date + ' · ' + (enumLabel('fertKind', lastRecord.kind) || $t('fert.stat.last.fallback')) : '—' }}</div><div class="foot">{{ lastRecord?.soil_moisture ? $t('fert.stat.last.moisture', { value: enumLabel('soilMoisture', lastRecord.soil_moisture) }) : $t('fert.stat.last.none') }}</div></div>
    </div>

    <div v-if="isOwner && (ecRows.length || phRows.length)" class="card ec-card">
      <span>{{ $t('fert.ec.head') }} <b>{{ avgEc }}</b> mS/cm {{ $t('fert.ec.mid') }} <b>{{ avgPh }}</b> {{ $t('fert.ec.counts', { ec: ecRows.length, ph: phRows.length }) }}</span>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3>{{ $t('fert.calc.title') }} <span class="hint">{{ $t('fert.calc.hint') }}</span></h3>
        <div class="form-grid">
          <div class="field"><label>{{ $t('fert.calc.dilution') }}</label><el-input-number v-model="calc.dilution" :min="1" :step="100" :controls="false" style="width:100%" /></div>
          <div class="field"><label>{{ $t('fert.calc.water') }}</label><el-input-number v-model="calc.water" :min="0" :step="1" :controls="false" style="width:100%" /></div>
          <div class="field full"><label>{{ $t('fert.calc.amount') }}</label><el-input :model-value="calcAmount" readonly /></div>
          <div class="field full">
            <div class="hint-text">{{ $t('fert.calc.hint_text') }}</div>
          </div>
        </div>
      </div>
      <div v-if="isOwner" class="card">
        <h3>{{ $t('fert.npk.title') }} <span class="hint">{{ $t('fert.npk.hint') }}</span></h3>
        <div class="npk-row">
          <div class="npk-item"><div class="npk-label">{{ $t('fert.npk.n') }}</div><div class="npk-val">{{ npk.n.toFixed(2) }} <small>kg</small></div></div>
          <div class="npk-item"><div class="npk-label">{{ $t('fert.npk.p') }}</div><div class="npk-val">{{ npk.p.toFixed(2) }} <small>kg</small></div></div>
          <div class="npk-item"><div class="npk-label">{{ $t('fert.npk.k') }}</div><div class="npk-val">{{ npk.k.toFixed(2) }} <small>kg</small></div></div>
        </div>
        <div class="hint-text" style="margin-top:10px">{{ $t('fert.npk.hint_text', { count: npk.counted }) }}</div>
      </div>
    </div>

    <div class="card">
      <h3>
        {{ $t('fert.table.title') }} <span class="hint">{{ $t('fert.table.hint') }}</span>
        <el-button v-if="isOwner && (ecRows.length || phRows.length)" size="small" style="margin-left:8px" @click="showEcPh = !showEcPh">
          {{ showEcPh ? $t('fert.table.hide_ec') : $t('fert.table.show_ec') }}
        </el-button>
      </h3>
      <div v-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in sorted" :key="row.id" :title="row.date" :subtitle="(enumLabel('fertKind', row.kind) || '—') + ' · ' + (enumLabel('fertMethod', row.method) || '—')">
          <dl>
            <div>
              <dt>{{ $t('fert.table.water') }}</dt>
              <dd>{{ row.water_amount != null ? row.water_amount + ' ' + (row.water_unit || 'm³') : '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('fert.table.fert') }}</dt>
              <dd>{{ row.fertilizer_amount != null ? row.fertilizer_amount + ' kg' : '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('fert.table.fert_type') }}</dt>
              <dd>{{ enumLabel('fertType', row.fertilizer_type) || '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('fert.table.moisture') }}</dt>
              <dd>{{ enumLabel('soilMoisture', row.soil_moisture) || '—' }}</dd>
            </div>
            <div v-if="row.formula" class="m-card__wide">
              <dt>{{ $t('fert.table.formula') }}</dt>
              <dd>{{ row.formula }}</dd>
            </div>
            <div v-if="isOwner && showEcPh">
              <dt>EC</dt>
              <dd>{{ row.ec ?? '—' }}</dd>
            </div>
            <div v-if="isOwner && showEcPh">
              <dt>pH</dt>
              <dd>{{ row.ph ?? '—' }}</dd>
            </div>
            <div v-if="row.note" class="m-card__wide">
              <dt>{{ $t('fert.table.note') }}</dt>
              <dd>{{ row.note }}</dd>
            </div>
          </dl>
          <template v-if="canWrite && canEditRow(row)" #actions>
            <el-button @click="openEdit(row)">{{ $t('fert.action.edit') }}</el-button>
            <el-button type="danger" plain @click="remove(row)">{{ $t('fert.action.delete') }}</el-button>
          </template>
        </MobileCard>
        <div v-if="!sorted.length" class="empty">{{ $t('fert.empty.hint') }}</div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="sorted" v-loading="loading" size="small">
          <el-table-column prop="date" :label="$t('fert.table.date')" width="110" />
          <el-table-column :label="$t('fert.table.kind')" width="100"><template #default="{ row }">{{ enumLabel('fertKind', row.kind) || '—' }}</template></el-table-column>
          <el-table-column :label="$t('fert.table.method')" width="90"><template #default="{ row }">{{ enumLabel('fertMethod', row.method) || '—' }}</template></el-table-column>
          <el-table-column :label="$t('fert.table.water')" width="110">
            <template #default="{ row }">{{ row.water_amount != null ? row.water_amount + ' ' + (row.water_unit || 'm³') : '—' }}</template>
          </el-table-column>
          <el-table-column :label="$t('fert.table.fert')" width="90"><template #default="{ row }">{{ row.fertilizer_amount != null ? row.fertilizer_amount + ' kg' : '—' }}</template></el-table-column>
          <el-table-column :label="$t('fert.table.fert_type')" width="100">
            <template #default="{ row }">{{ enumLabel('fertType', row.fertilizer_type) || '—' }}</template>
          </el-table-column>
          <el-table-column prop="formula" :label="$t('fert.table.formula')" min-width="150" />
          <el-table-column :label="$t('fert.table.moisture')" width="70">
            <template #default="{ row }">{{ enumLabel('soilMoisture', row.soil_moisture) || '—' }}</template>
          </el-table-column>
          <el-table-column v-if="isOwner && showEcPh" label="EC" width="80"><template #default="{ row }">{{ row.ec ?? '—' }}</template></el-table-column>
          <el-table-column v-if="isOwner && showEcPh" label="pH" width="70"><template #default="{ row }">{{ row.ph ?? '—' }}</template></el-table-column>
          <el-table-column prop="note" :label="$t('fert.table.note')" min-width="120" />
          <el-table-column :label="$t('fert.table.actions')" width="140">
            <template #default="{ row }">
              <el-button v-if="canWrite && canEditRow(row)" size="small" @click="openEdit(row)">{{ $t('fert.action.edit') }}</el-button>
              <el-button v-if="canWrite && canEditRow(row)" size="small" type="danger" plain @click="remove(row)">{{ $t('fert.action.delete') }}</el-button>
            </template>
          </el-table-column>
          <template #empty>
            <el-empty :description="$t('fert.empty.hint')" :image-size="80" />
          </template>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="form.id ? $t('fert.dialog.edit_title') : $t('fert.dialog.create_title')" width="560px">
      <div class="form-grid">
        <div class="field"><label>{{ $t('fert.form.date') }}</label><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" /></div>
        <div class="field"><label>{{ $t('fert.form.kind') }}</label>
          <el-select v-model="form.kind" style="width:100%">
            <el-option v-for="k in FERT_KINDS" :key="k" :value="k" :label="enumLabel('fertKind', k)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fert.form.method') }}</label>
          <el-select v-model="form.method" style="width:100%">
            <el-option v-for="m in FERT_METHODS" :key="m" :value="m" :label="enumLabel('fertMethod', m)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('fert.form.moisture') }}</label>
          <el-select v-model="form.soil_moisture" style="width:100%">
            <el-option v-for="s in SOIL_MOISTURE" :key="s" :value="s" :label="enumLabel('soilMoisture', s)" />
          </el-select>
        </div>
        <div class="field full"><label>{{ $t('fert.form.water') }}</label>
          <div style="display:flex;gap:6px">
            <el-input-number v-model="form.water_amount" :min="0" :step="0.1" controls-position="right" style="flex:1" />
            <el-select v-model="form.water_unit" style="width:110px">
              <el-option v-for="u in WATER_UNITS" :key="u" :value="u" :label="u" />
            </el-select>
          </div>
        </div>
        <template v-if="form.kind !== '浇水'">
          <div class="field"><label>{{ $t('fert.form.fert_type') }}</label>
            <el-select v-model="form.fertilizer_type" style="width:100%">
              <el-option v-for="t in FERT_TYPES" :key="t" :value="t" :label="enumLabel('fertType', t)" />
            </el-select>
          </div>
          <div class="field"><label>{{ $t('fert.form.fert_amount') }}</label><el-input-number v-model="form.fertilizer_amount" :min="0" :step="0.1" controls-position="right" style="width:100%" /></div>
          <div class="field full"><label>{{ $t('fert.form.formula') }}</label><el-input v-model="form.formula" :placeholder="$t('fert.form.formula_ph')" /></div>
        </template>
        <div class="field full"><label>{{ $t('fert.form.note') }}</label><el-input v-model="form.note" :placeholder="$t('fert.form.note_ph')" /></div>
        <div v-if="isOwner" class="field full">
          <el-checkbox v-model="form.recordEcPh">{{ $t('fert.form.record_ec') }}</el-checkbox>
          <div class="hint-text">{{ $t('fert.form.ec_hint') }}</div>
        </div>
        <template v-if="isOwner && form.recordEcPh">
          <div class="field ec-field">
            <label>{{ $t('fert.form.ec_label') }}</label>
            <el-input-number v-model="form.ec" :min="0" :precision="2" :step="0.1" :controls="false" style="width:100%" />
            <div v-if="currentEcRange" class="hint-text" style="margin-top:3px">
              {{ $t('fert.ec.stage_head') }} <b>{{ enumLabel('ecStage', currentStage) }}</b>{{ $t('fert.ec.stage_planted', { date: batchStore.current?.start_date || $t('fert.common.unknown') }) }} {{ $t('fert.ec.range', { min: currentEcRange.min, max: currentEcRange.max }) }}
            </div>
            <div v-if="ecRisk?.type === 'high'" class="ec-risk high">
              {{ $t('fert.ec.risk_high', { value: form.ec, stage: enumLabel('ecStage', currentStage), max: currentEcRange.max, reason: ecRisk.text }) }}
            </div>
            <div v-else-if="ecRisk?.type === 'low'" class="ec-risk low">
              {{ $t('fert.ec.risk_low', { value: form.ec, stage: enumLabel('ecStage', currentStage), min: currentEcRange.min, reason: ecRisk.text }) }}
            </div>
            <div v-else-if="ecRisk?.type === 'ok'" class="ec-ok">{{ $t('fert.ec.risk_ok', { stage: enumLabel('ecStage', currentStage) }) }}</div>
          </div>
          <div class="field"><label>{{ $t('fert.form.ph_label') }}</label><el-input-number v-model="form.ph" :min="0" :max="14" :precision="1" :step="0.1" :controls="false" style="width:100%" /></div>
          <div v-if="ecGuide.length" class="field full">
            <details class="ec-guide">
              <summary>{{ $t('fert.ec.guide_title') }}</summary>
              <table>
                <tbody>
                  <tr v-for="g in ecGuide" :key="g.stage" :class="{ cur: g.stage === currentStage }">
                    <th>{{ enumLabel('ecStage', g.stage) }}</th>
                    <td class="rng">{{ g.min }}~{{ g.max }}</td>
                    <td><span class="low-t">{{ $t('fert.ec.below_min') }}</span>{{ g.low }}<br /><span class="high-t">{{ $t('fert.ec.above_max') }}</span>{{ g.high }}</td>
                  </tr>
                </tbody>
              </table>
            </details>
          </div>
        </template>
        <div v-if="!isOwner" class="field full">
          <div class="hint-text">{{ $t('fert.form.worker_hint') }}</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('fert.dialog.cancel') }}</el-button>
        <el-button type="primary" @click="save">{{ $t('fert.dialog.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.npk-row { display: flex; gap: 20px; justify-content: space-around; flex-wrap: wrap; padding: 6px 0; }
.npk-item { text-align: center; }
.npk-label { font-size: 12px; color: var(--muted); }
.npk-val { font-size: 24px; font-weight: 700; }
.npk-val small { font-size: 12px; color: var(--muted); font-weight: 400; }
.hint-text { font-size: 12px; color: var(--muted); }
.soil-note { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; background: #f0fdf4; border-color: #bbf7d0; color: #166534; font-size: 13px; line-height: 1.6; }
.ec-card { background: #f8fafc; border-color: #e2e8f0; font-size: 13px; color: #475569; }
/* EC 阶段参考与风险提示（需求 2026-11-30） */
.ec-risk { margin-top: 4px; font-size: 12px; line-height: 1.55; border-radius: 6px; padding: 5px 8px; }
.ec-risk.high { color: #9a3412; background: #fee2e2; }
.ec-risk.low { color: #92400e; background: #fef3c7; }
.ec-ok { margin-top: 4px; font-size: 12px; color: #166534; background: #f0fdf4; border-radius: 6px; padding: 4px 8px; }
.ec-guide summary { cursor: pointer; font-size: 12px; color: var(--muted); user-select: none; }
.ec-guide table { width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 6px; }
.ec-guide th, .ec-guide td { border: 1px solid var(--line); padding: 5px 8px; text-align: left; vertical-align: top; line-height: 1.55; }
.ec-guide th { white-space: nowrap; font-weight: 700; color: var(--muted); }
.ec-guide td.rng { white-space: nowrap; font-weight: 600; }
.ec-guide tr.cur { background: #ecfdf5; }
.ec-guide tr.cur th { color: var(--primary-dark); }
.ec-guide .low-t { color: #92400e; }
.ec-guide .high-t { color: #9a3412; }
.stat .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.stat .value { font-size: 24px; font-weight: 700; }
.stat .value small { font-size: 13px; color: var(--muted); font-weight: 400; }
.stat .foot { font-size: 12px; color: var(--muted); margin-top: 4px; }
</style>
