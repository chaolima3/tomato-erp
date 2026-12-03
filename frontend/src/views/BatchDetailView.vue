<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { mediaUrl as mediaUrlOf } from '../utils/media'
import { fmtMoney, today } from '../utils/fmt'
import { LOG_TYPES } from '../utils/constants'
import { enumLabel } from '../i18n'
import TrendChart from '../components/charts/TrendChart.vue'
import { uploadMedia as uploadMediaApi } from '../api/media'
import StatCard from '../components/StatCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const batchStore = useBatchStore()

const batch = computed(() => batchStore.current)
const days = computed(() => {
  const b = batch.value
  if (!b || !b.start_date) return 0
  return Math.max(1, Math.floor((new Date(b.end_date || today()) - new Date(b.start_date)) / 86400000) + 1)
})

const exp = ref([]), inc = ref([]), logs = ref([]), mediaList = ref([]), usages = ref([]), varieties = ref([])
const tasks = ref([])
const treatments = ref([])
const settle = ref(null)
const remainValue = ref(0)
const gdd = ref(null)
const gddLoading = ref(false)
const curVarietyId = ref('')

const mediaUrl = p => mediaUrlOf(p)
const myRole = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(myRole.value))
const isOwner = computed(() => auth.isAdmin || myRole.value === 'owner')
const myId = computed(() => auth.user?.id || '')
const canEditLog = l => isOwner.value || l.created_by === myId.value
const canEditMedia = m => isOwner.value || m.created_by === myId.value
const logMediaCount = id => mediaList.value.filter(m => m.log_id === id).length

async function loadAll() {
  if (!batchStore.currentId) return
  const q = { params: { batch: batchStore.currentId } }
  const [l, m, v, tk, pt] = await Promise.all([
    client.get('/logs', q), client.get('/media', q), client.get('/varieties', q),
    client.get('/tasks', q), client.get('/pest_treatments', q)
  ])
  logs.value = [...l.data].sort((a, b) => String(b.date).localeCompare(String(a.date)))
  mediaList.value = [...m.data].sort((a, b) => String(b.date).localeCompare(String(a.date)))
  varieties.value = v.data
  tasks.value = tk.data
  treatments.value = pt.data
  if (isOwner.value) {
    const [e, i, u, s] = await Promise.all([
      client.get('/expenses', q), client.get('/incomes', q),
      client.get('/usages', q), client.get('/batches/summary')
    ])
    exp.value = e.data
    inc.value = i.data
    usages.value = u.data
    settle.value = s.data.find(x => x.id === batchStore.currentId) || null
    if (settle.value) remainValue.value = settle.value.remain_value || 0
  } else {
    exp.value = []
    inc.value = []
    usages.value = []
    settle.value = null
    remainValue.value = 0
  }
  if (!curVarietyId.value || !varieties.value.find(v => v.id === curVarietyId.value)) {
    curVarietyId.value = varieties.value[0]?.id || ''
  }
}

const todayTasks = computed(() => tasks.value
  .filter(t => isOwner.value || !t.assignee_id || t.assignee_id === myId.value)
  .filter(t => !['done', 'skipped'].includes(t.status) && t.due_date <= today())
  .sort((a, b) => String(a.due_date).localeCompare(String(b.due_date))))

const safetyRows = computed(() => treatments.value
  .filter(t => t.safe_until && t.safe_until > today())
  .sort((a, b) => String(a.safe_until).localeCompare(String(b.safe_until))))
const daysLeft = s => Math.round((new Date(s + 'T00:00:00') - new Date(today() + 'T00:00:00')) / 86400000)
const readyTodayRows = computed(() => treatments.value
  .filter(t => t.safe_until && t.safe_until === today() && !t.voided))

async function completeTask(task) {
  let logId = task.log_id || ''
  if (!logId) {
    const logType = LOG_TYPES.includes(task.type) ? task.type : '其他'
    const r = await client.post('/logs', {
      batch_id: task.batch_id || batchStore.currentId,
      date: today(),
      type: logType,
      detail: task.title
    })
    logId = r.data.id
  }
  await client.put('/tasks/' + task.id, {
    status: 'done', done_at: today(), log_id: logId,
    done_by: auth.user?.username || ''
  })
  await loadAll()
  ElMessage.success(t('bd.msg.completedLogged', { title: task.title }))
}

/* ---------- 茬期操作 ---------- */
const newBatchVisible = ref(false)
const newBatchForm = ref({ name: '', date: today(), note: '' })
const editBatchVisible = ref(false)
const batchForm = ref({})

function openEditBatch() {
  const b = batch.value
  if (!b) return
  batchForm.value = {
    name: b.name, start_date: b.start_date || today(), end_date: b.end_date || '',
    sowing_date: b.sowing_date || '',
    note: b.note || '', remain_value: b.remain_value || 0,
    expected_yield: b.expected_yield ?? null,
    planted_area: b.planted_area ?? null
  }
  editBatchVisible.value = true
}

async function saveBatch() {
  const f = batchForm.value
  if (!f.name || !f.name.trim()) { ElMessage.warning(t('bd.msg.fillBatchName')); return }
  if (f.planted_area != null && f.planted_area !== '' && !(+f.planted_area > 0)) {
    ElMessage.warning(t('bd.msg.invalidPlantedArea')); return
  }
  await client.put('/batches/' + batch.value.id, {
    name: f.name.trim(), start_date: f.start_date, end_date: f.end_date || '',
    status: batch.value.status, note: f.note || '', remain_value: +f.remain_value || 0,
    expected_yield: f.expected_yield == null || f.expected_yield === '' ? null : +f.expected_yield,
    planted_area: f.planted_area == null || f.planted_area === '' ? null : +f.planted_area
  })
  editBatchVisible.value = false
  await batchStore.load(true)
  await loadAll()
  ElMessage.success(t('bd.msg.batchSaved'))
}

function openNewBatch() {
  newBatchForm.value = { name: '', date: today(), sowing_date: '', note: '' }
  newBatchVisible.value = true
}

async function saveNewBatch() {
  const f = newBatchForm.value
  if (!f.name.trim()) { ElMessage.warning(t('bd.msg.fillBatchName')); return }
  const prevActive = batchStore.batches.find(b => b.status === 'active')
  const r = await client.post('/batches', { name: f.name.trim(), start_date: f.date, end_date: '',
                                            sowing_date: f.sowing_date || '', status: 'active', note: f.note.trim() })
  newBatchVisible.value = false
  batchStore.setCurrent(r.data.id)
  await batchStore.load(true)
  await loadAll()
  // 后端已自动结束上一茬（单一进行中茬期），这里明确告知，避免“静默改状态”让人困惑
  ElMessage.success(prevActive && prevActive.id !== r.data.id
    ? t('bd.msg.newBatchCreatedWithClose', { name: f.name.trim(), prev: prevActive.name })
    : t('bd.msg.newBatchCreated', { name: f.name.trim() }))
}

async function closeCurrentBatch() {
  const b = batch.value
  if (!b) { ElMessage.warning(t('bd.msg.noBatch')); return }
  if (b.status === 'closed') { ElMessage.warning(t('bd.msg.batchClosedAlready')); return }
  // 结束茬期必须确认剩余价值：不估的话这一茬的"真实成本/净利润"永远是错的
  // （棚里没用完的化肥、还能用的棚膜滴灌带，都还没消耗掉）
  try {
    const { value } = await ElMessageBox.prompt(
      t('bd.msg.closePromptBody'),
      t('bd.msg.closePromptTitle'),
      {
        inputValue: String(b.remain_value || 0),
        inputPattern: /^\d+(\.\d{1,2})?$/,
        inputErrorMessage: t('bd.msg.invalidRemainInput'),
        confirmButtonText: t('bd.msg.confirmCloseBtn'),
        cancelButtonText: t('bd.msg.reconsiderBtn')
      }
    )
    const remain = Number(value) || 0
    if (!(await confirmAction(
      t('bd.msg.confirmCloseBody', { name: b.name, remain }),
      t('bd.msg.finalConfirmTitle'), { type: 'warning' }))) return
    await client.put('/batches/' + b.id, {
      name: b.name, start_date: b.start_date, end_date: today(),
      status: 'closed', note: b.note || '', remain_value: remain
    })
  } catch { return }   // 取消估剩余价值：不结束茬期
  await batchStore.load(true)
  await loadAll()
  ElMessage.success(t('bd.msg.batchClosed', { name: b.name }))
}

/* ---------- 结算 ---------- */
async function saveRemainValue() {
  const b = batch.value
  if (!b) return
  await client.put('/batches/' + b.id, {
    name: b.name, start_date: b.start_date, end_date: b.end_date,
    status: b.status, note: b.note || '', remain_value: +remainValue.value || 0
  })
  await loadAll()
  ElMessage.success(t('bd.msg.remainSaved'))
}

const usagesVisible = ref(false)
const isMobile = useIsMobile()

function openUsages() {
  if (!usages.value.length) { ElMessage.warning(t('bd.msg.noUsages')); return }
  usagesVisible.value = true
}

async function delUsage(u) {
  if (!(await confirmAction(t('bd.msg.confirmDeleteUsage'), t('bd.msg.deleteConfirmTitle'), { type: 'warning' }))) return
  await client.delete('/usages/' + u.id)
  usagesVisible.value = false
  await loadAll()
  ElMessage.success(t('bd.msg.usageDeleted'))
}

/* ---------- 农事记录 + 媒体 ---------- */
const logVisible = ref(false)
const logSaving = ref(false)
const logForm = ref({})
const logNewFiles = ref([])
const mediaInput = ref(null)
const logMediaVisible = ref(false)
const logMediaFor = ref('')

function openLog(id) {
  const l = id ? logs.value.find(x => x.id === id) : null
  logForm.value = {
    id: id || '', date: l?.date || today(), type: l?.type || '定植',
    detail: l?.detail || '', dosage: l?.dosage || '', note: l?.note || ''
  }
  logNewFiles.value = []
  logVisible.value = true
}

function onLogFilesPicked(e) {
  logNewFiles.value = [...e.target.files]
}

async function uploadMediaFile(f, logId) {
  await uploadMediaApi(f, { batch: batchStore.currentId, log: logId })
  return true
}

async function saveLog() {
  const f = logForm.value
  if (!f.date || !f.detail.trim()) { ElMessage.warning(t('bd.msg.fillDateDetail')); return }
  logSaving.value = true
  try {
    const payload = { date: f.date, type: f.type, detail: f.detail.trim(), dosage: f.dosage.trim(), note: f.note.trim(), batch_id: batchStore.currentId }
    let logId = f.id
    if (f.id) await client.put('/logs/' + f.id, payload)
    else logId = (await client.post('/logs', payload)).data.id
    for (const file of logNewFiles.value) {
      try { await uploadMediaFile(file, logId) } catch { ElMessage.warning(t('bd.msg.partialUploadFail')) }
    }
    logVisible.value = false
    await loadAll()
    ElMessage.success(t('bd.msg.saved'))
  } finally { logSaving.value = false }
}

async function delLog(l) {
  if (!(await confirmAction(t('bd.msg.confirmDeleteLog'), t('bd.msg.deleteConfirmTitle'), { type: 'warning' }))) return
  for (const m of mediaList.value.filter(m => m.log_id === l.id && canEditMedia(m))) {
    await client.delete('/media/' + m.id)
  }
  await client.delete('/logs/' + l.id)
  await loadAll()
  ElMessage.success(t('bd.msg.deleted'))
}

async function pickMedia() { mediaInput.value.click() }

async function uploadMedia(files) {
  if (!files || !files.length) return
  for (const f of files) {
    try {
      const ok = await uploadMediaFile(f)
      if (!ok) ElMessage.warning(t('bd.msg.uploadFailed', { name: f.name }))
    } catch { ElMessage.warning(t('bd.msg.uploadFailed', { name: f.name })) }
  }
  mediaInput.value.value = ''
  await loadAll()
  ElMessage.success(t('bd.msg.uploadDone'))
}

async function delMedia(m) {
  if (!(await confirmAction(t('bd.msg.confirmDeleteMedia'), t('bd.msg.deleteConfirmTitle'), { type: 'warning' }))) return
  await client.delete('/media/' + m.id)
  await loadAll()
  ElMessage.success(t('bd.msg.deleted'))
}

function openLogMedia(id) { logMediaFor.value = id; logMediaVisible.value = true }
const logMediaList = computed(() => mediaList.value.filter(m => m.log_id === logMediaFor.value))

/* ---------- 品种 ---------- */
const GDD_SCALE_OPTS = [['early', 0.85], ['earlyMid', 0.92], ['mid', 1.0], ['midLate', 1.08], ['late', 1.15]]
function scaleLabel(sc) {
  const n = +sc || 1.0
  const hit = GDD_SCALE_OPTS.find(o => Math.abs(o[1] - n) < 0.001)
  return hit ? t('bd.scale.' + hit[0]) : t('bd.scale.coef', { n })
}

const varietyVisible = ref(false)
const varietyForm = ref({})

function openVariety(id) {
  const v = id ? varieties.value.find(x => x.id === id) : null
  varietyForm.value = {
    id: id || '', name: v?.name || '', plant_date: v?.plant_date || batch.value?.start_date || today(),
    sowing_date: v?.sowing_date || batch.value?.sowing_date || '',
    scale: v ? (+v.gdd_scale || 1) : 1, note: v?.note || ''
  }
  varietyVisible.value = true
}

async function saveVariety() {
  const f = varietyForm.value
  if (!f.name.trim()) { ElMessage.warning(t('bd.msg.fillVarietyName')); return }
  const payload = { batch_id: batchStore.currentId, name: f.name.trim(), plant_date: f.plant_date,
                    sowing_date: f.sowing_date || '', gdd_scale: +f.scale || 1, note: f.note.trim() }
  if (f.id) await client.put('/varieties/' + f.id, payload)
  else {
    const r = await client.post('/varieties', payload)
    curVarietyId.value = r.data.id
  }
  varietyVisible.value = false
  await loadAll()
  loadGdd()
  ElMessage.success(t('bd.msg.varietySaved'))
}

async function delVariety(v) {
  if (!(await confirmAction(t('bd.msg.confirmDeleteVariety'), t('bd.msg.deleteConfirmTitle'), { type: 'warning' }))) return
  await client.delete('/varieties/' + v.id)
  if (curVarietyId.value === v.id) curVarietyId.value = ''
  await loadAll()
  loadGdd()
  ElMessage.success(t('bd.msg.deleted'))
}

function selectVariety(id) { curVarietyId.value = id; loadGdd() }

/* ---------- 积温预测 ---------- */
async function loadGdd() {
  if (!batchStore.currentId) return
  gddLoading.value = true
  try {
    const r = await client.get('/gdd', { params: { batch: batchStore.currentId, variety: curVarietyId.value || undefined } })
    gdd.value = r.data
  } catch { gdd.value = null } finally { gddLoading.value = false }
}

async function markStage(name) {
  const recs = await client.get('/stage_records').catch(() => ({ data: [] }))
  const old = recs.data.find(x => x.batch_id === batchStore.currentId && x.stage_name === name && (x.variety_id || '') === (curVarietyId.value || ''))
  if (old) await client.put('/stage_records/' + old.id, { actual_date: today() })
  else await client.post('/stage_records', { batch_id: batchStore.currentId, variety_id: curVarietyId.value || '', stage_name: name, actual_date: today() })
  await loadGdd()
  ElMessage.success(t('bd.msg.stageMarked', { name: enumLabel('ecStage', name) }))
}

async function unmarkStage(name) {
  const recs = await client.get('/stage_records')
  const r = recs.data.find(x => x.batch_id === batchStore.currentId && x.stage_name === name && (x.variety_id || '') === (curVarietyId.value || ''))
  if (r) await client.delete('/stage_records/' + r.id)
  await loadGdd()
  ElMessage.success(t('bd.msg.stageUnmarked', { name: enumLabel('ecStage', name) }))
}

// 数据来源如实展示：棚内实测优先，缺失才回退棚外气象 + 增温
const gddSourceText = computed(() => {
  const g = gdd.value
  if (!g) return t('bd.gdd.sourceLoading')
  if (!g.env_days && g.weather_days) return t('bd.gdd.sourceFallback')
  if (g.env_days && !g.weather_days) return t('bd.gdd.sourceEnv')
  if (g.env_days) return t('bd.gdd.sourceEnvWeather', { env: g.env_days, weather: g.weather_days })
  return '—'
})

const gddDaily = computed(() => gdd.value?.daily || [])
const gddSeries = computed(() => gddDaily.value.length < 2 ? [] : [
  { values: gddDaily.value.map(x => x.cum), color: '#16a34a', width: 2.5, smooth: true, domain: [0, Math.max(...gddDaily.value.map(x => x.cum), 1)] }
])
const gddLabels = computed(() => gddDaily.value.map(x => String(x.date).slice(5)))
const gddGridLabel = (f, [, max]) => (max * f).toFixed(0)


/* ---------- 病虫害预警已独立为「🐛 病虫害预警」页面 ---------- */

watch(() => batchStore.currentId, () => { loadAll(); loadGdd() })
onMounted(async () => {
  await batchStore.load()
  await loadAll()
  loadGdd()
})
</script>

<template>
  <div v-if="!batch" class="card"><div class="empty">{{ $t('bd.header.emptyNoBatch') }}</div></div>
  <div v-else>
    <!-- 茬期信息 -->
    <div class="card">
      <div class="info-head">
        <div>
          <div class="info-name">
            {{ batch.name }}
            <span class="badge" :class="batch.status === 'active' ? 'ok' : ''">{{ batch.status === 'active' ? $t('bd.status.active') : $t('bd.status.closed') }}</span>
          </div>
          <div class="exp-sub">{{ batch.start_date || '—' }} ~ {{ batch.end_date || $t('bd.header.untilNow') }} {{ $t('bd.header.daysCount', { days }) }}</div>
          <div v-if="batch.note" class="exp-sub">{{ $t('bd.header.noteLabel', { note: batch.note }) }}</div>
        </div>
        <div class="info-ops">
          <el-select :model-value="batchStore.currentId" size="small" style="width: 170px" @change="batchStore.setCurrent">
            <el-option v-for="b in batchStore.batches" :key="b.id" :value="b.id"
                       :label="b.name + (b.status === 'active' ? '' : $t('bd.header.endedSuffix'))" />
          </el-select>
          <el-button v-if="isOwner" size="small" @click="openEditBatch">{{ $t('bd.header.editBatch') }}</el-button>
          <el-button v-if="isOwner" size="small" @click="openNewBatch">{{ $t('bd.header.newBatch') }}</el-button>
          <el-button v-if="isOwner" size="small" @click="closeCurrentBatch">{{ $t('bd.header.closeBatch') }}</el-button>
        </div>
      </div>
    </div>

    <!-- 今日农事 -->
    <div class="card">
      <h3>{{ $t('bd.today.title') }} <span class="hint">{{ $t('bd.today.hint') }}</span></h3>
      <div v-if="!todayTasks.length" class="empty" style="padding:18px">{{ $t('bd.today.empty') }}</div>
      <div v-else>
        <div v-for="t in todayTasks" :key="t.id" class="today-task">
          <el-checkbox v-if="canWrite" :model-value="false" @change="completeTask(t)" />
          <div class="today-body">
            <span class="tag">{{ enumLabel('logType', t.type) }}</span>
            <span class="today-title">{{ t.title }}</span>
            <span class="today-date" :class="{ 'overdue-text': t.due_date < today() }">
              {{ t.due_date < today() ? $t('bd.today.overdue', { date: t.due_date }) : $t('bd.today.today') }}
            </span>
            <span v-if="t.note" class="today-note">{{ t.note }}</span>
          </div>
        </div>
      </div>
      <el-button size="small" style="margin-top:10px" @click="$router.push('/tasks')">{{ $t('bd.today.allTasks') }}</el-button>
    </div>

    <!-- 安全间隔期 -->
    <div v-if="readyTodayRows.length" class="card safety-card" style="border-color:#86efac;background:#f0fdf4">
      <h3>{{ $t('bd.safety.readyTitle') }} <span class="hint">{{ $t('bd.safety.readyHint') }}</span></h3>
      <div v-for="t in readyTodayRows" :key="t.id" class="safety-row">
        <span><b>{{ t.product }}</b> · {{ t.pest_name || $t('bd.safety.unlabeled') }}</span>
        <span>{{ $t('bd.safety.appliedOn', { date: t.date, interval: t.safe_interval }) }}</span>
        <span class="badge" style="background:#dcfce7;color:#15803d">{{ $t('bd.safety.readyBadge') }}</span>
      </div>
    </div>
    <div v-if="safetyRows.length" class="card safety-card">
      <h3>{{ $t('bd.safety.title') }} <span class="hint">{{ $t('bd.safety.hint') }}</span></h3>
      <div v-for="t in safetyRows" :key="t.id" class="safety-row">
        <span><b>{{ t.product }}</b> · {{ t.pest_name || $t('bd.safety.unlabeled') }}</span>
        <span>{{ $t('bd.safety.harvestableOn', { date: t.safe_until }) }}</span>
        <span class="badge warn">{{ $t('bd.safety.daysLeft', { days: daysLeft(t.safe_until) }) }}</span>
      </div>
    </div>

    <!-- 本茬收支（仅农场主）：用后端 /batches/summary 的唯一结果，不再前端复算 -->
    <div v-if="isOwner" class="stat-grid">
      <StatCard :label="$t('bd.stat.expenseLabel')" :value="settle ? settle.expense : exp.reduce((s, e) => s + (+e.amount || 0), 0)" cls="red" :foot="$t('bd.stat.recordCount', { n: exp.length })" />
      <StatCard :label="$t('bd.stat.incomeLabel')" :value="settle ? settle.income : inc.reduce((s, e) => s + (+e.amount || 0), 0)" cls="green" :foot="$t('bd.stat.recordCount', { n: inc.length })" />
      <StatCard v-if="settle" :label="$t('bd.stat.profitLabel')" :value="settle.book_profit"
                :cls="settle.book_profit >= 0 ? 'green' : 'red'"
                :foot="$t('bd.stat.footBookCash', { cash: fmtMoney(settle.cash_profit) }) + (settle.area_basis === 'batch' ? $t('bd.stat.footAreaSuffix', { area: settle.planted_area }) : '')" />
      <StatCard v-else :label="$t('bd.stat.profitLabel')"
                :value="inc.reduce((s, e) => s + (+e.amount || 0), 0) - exp.reduce((s, e) => s + (+e.amount || 0), 0)"
                :cls="(inc.reduce((s, e) => s + (+e.amount || 0), 0) - exp.reduce((s, e) => s + (+e.amount || 0), 0)) >= 0 ? 'green' : 'red'"
                :foot="$t('bd.stat.footBookSimple')" />
    </div>

    <!-- 结算（仅农场主） -->
    <div v-if="isOwner && settle" class="card">
      <h3>{{ $t('bd.settle.title') }} <span class="hint">{{ $t('bd.settle.hint') }}</span></h3>
      <div class="stat-grid" style="margin-bottom:12px">
        <StatCard :label="$t('bd.settle.incomeLabel')" :value="settle.income" cls="green" />
        <StatCard :label="$t('bd.settle.expenseTotalLabel')" :value="settle.expense" cls="red" />
        <StatCard :label="$t('bd.settle.actualCostLabel')" :value="settle.actual_cost" cls="red" :foot="$t('bd.settle.footActualCost')" />
        <StatCard :label="$t('bd.settle.profitLabel')" :value="settle.profit" :cls="settle.profit >= 0 ? 'green' : 'red'" :foot="$t('bd.settle.footProfit')" />
      </div>
      <div v-if="settle.bridge" class="bridge-box">
        <div class="bridge-title">{{ $t('bd.settle.bridgeTitle') }}</div>
        <div class="bridge-row"><span>{{ $t('bd.settle.bridgeBook') }}</span><b>{{ fmtMoney(settle.book_profit) }}</b></div>
        <div class="bridge-row" v-for="(it, idx) in settle.bridge.book_to_cash" :key="'c' + idx">
          <span>{{ it.label }}</span><b>{{ it.value >= 0 ? '+' : '' }}{{ fmtMoney(it.value) }}</b>
        </div>
        <div class="bridge-row bridge-sum"><span>{{ $t('bd.settle.bridgeCashSum') }}</span><b>{{ fmtMoney(settle.cash_profit) }}</b></div>
        <div class="bridge-row"><span>{{ $t('bd.settle.bridgeBookShort') }}</span><b>{{ fmtMoney(settle.book_profit) }}</b></div>
        <div class="bridge-row"><span>{{ $t('bd.settle.bridgeAddRemain') }}</span><b>+{{ fmtMoney(settle.bridge.book_to_complete.value) }}</b></div>
        <div class="bridge-row bridge-sum"><span>{{ $t('bd.settle.bridgeFullCostSum') }}</span><b>{{ fmtMoney(settle.profit) }}</b></div>
        <div class="bridge-title" style="margin-top:10px">{{ $t('bd.settle.bridgeConsumptionTitle') }}</div>
        <div class="bridge-row"><span>{{ $t('bd.settle.bridgeStock', { purchase: fmtMoney(settle.purchase_total), stock: fmtMoney(settle.stock_value_farm) }) }}</span><b></b></div>
        <div class="bridge-row"><span>{{ $t('bd.settle.bridgeDirect', { direct: fmtMoney(settle.direct_expense), consumed: fmtMoney(settle.consumed_cost) }) }}</span><b>{{ fmtMoney(settle.cost_consumption) }}</b></div>
        <div class="bridge-row bridge-sum"><span>{{ $t('bd.settle.bridgeConsumptionSum') }}</span><b :class="settle.profit_consumption >= 0 ? 'money in' : 'money out'">{{ fmtMoney(settle.profit_consumption) }}</b></div>
      </div>
      <div class="settle-row">
        <span>{{ $t('bd.settle.usageCost', { amount: fmtMoney(settle.usage_amount) }) }}</span>
        <el-button size="small" @click="openUsages">{{ $t('bd.settle.usageDetailBtn') }}</el-button>
        <span>{{ $t('bd.settle.remainLabel') }}</span>
        <el-input-number v-model="remainValue" :min="0" :precision="2" controls-position="right" style="width: 120px" />
        <span>{{ $t('bd.settle.yuan') }}</span>
        <el-button v-if="isOwner" size="small" @click="saveRemainValue">{{ $t('bd.settle.save') }}</el-button>
      </div>
      <div class="hint-text">
        {{ $t('bd.settle.remainHint') }}
      </div>
      <div v-if="settle.remain_excess" class="hint-text" style="color:var(--red)">
        {{ $t('bd.settle.remainExcessWarn', { amount: fmtMoney(settle.remain_excess) }) }}
      </div>
    </div>

    <!-- 农事记录 -->
    <div class="card">
      <h3>{{ $t('bd.log.title') }} <span class="hint">{{ $t('bd.log.hint') }}</span></h3>
      <div style="display:flex;gap:8px;margin-bottom:14px;flex-wrap:wrap">
        <el-button v-if="canWrite" type="primary" @click="openLog()">{{ $t('bd.log.addBtn') }}</el-button>
        <el-button v-if="canWrite" @click="pickMedia">{{ $t('bd.log.uploadBtn') }}</el-button>
        <input ref="mediaInput" type="file" accept="image/*,video/*" multiple style="display:none" @change="uploadMedia($event.target.files)">
      </div>
      <div v-if="!logs.length" class="empty">{{ $t('bd.log.empty') }}</div>
      <div v-else>
        <div v-for="l in logs" :key="l.id" class="tl-item">
          <div class="tl-date">{{ l.date }}</div>
          <div class="tl-body">
            <div>
              <span class="tag">{{ enumLabel('logType', l.type) }}</span> {{ l.detail }}
              <span v-if="l.dosage" style="color:var(--muted)">{{ $t('bd.log.dosageWrap', { d: l.dosage }) }}</span>
              <span v-if="logMediaCount(l.id)" class="log-media" :title="$t('bd.log.viewMedia')" @click="openLogMedia(l.id)">📷{{ logMediaCount(l.id) }}</span>
            </div>
            <div v-if="l.note" style="font-size:12px;color:var(--muted)">{{ l.note }}</div>
            <div style="margin-top:5px">
              <el-button v-if="canWrite && canEditLog(l)" size="small" @click="openLog(l.id)">{{ $t('bd.actions.edit') }}</el-button>
              <el-button v-if="canEditLog(l)" size="small" type="danger" plain @click="delLog(l)">{{ $t('bd.actions.delete') }}</el-button>
            </div>
          </div>
        </div>
      </div>
      <div style="margin-top:18px">
        <div style="font-size:13px;font-weight:600;margin-bottom:8px">
          {{ $t('bd.media.title') }} <span v-if="mediaList.length" class="hint">{{ $t('bd.media.count', { n: mediaList.length }) }}</span>
        </div>
        <div v-if="!mediaList.length" class="empty">{{ $t('bd.media.empty') }}</div>
        <div v-else class="media-grid">
          <div v-for="m in mediaList" :key="m.id" class="media-item">
            <div class="media-thumb">
              <video v-if="m.type === 'video'" :src="mediaUrl(m.path)" controls preload="metadata"></video>
              <img v-else :src="mediaUrl(m.path)" loading="lazy" :alt="m.note || ''">
            </div>
            <div class="media-meta">
              <span>{{ m.date }}</span>
              <el-button v-if="canEditMedia(m)" size="small" type="danger" plain @click="delMedia(m)">{{ $t('bd.actions.delete') }}</el-button>
            </div>
            <div v-if="m.note" class="media-note">{{ m.note }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 品种 -->
    <div class="card">
      <h3>{{ $t('bd.variety.title') }} <span class="hint">{{ $t('bd.variety.hint') }}</span></h3>
      <div v-if="!varieties.length" class="empty">
        {{ isOwner ? $t('bd.variety.emptyOwner') : $t('bd.variety.emptyMember') }}
      </div>
      <div v-else style="margin-bottom:12px">
        <div v-for="v in varieties" :key="v.id" class="variety-row">
          <div>
            <span style="font-weight:600">{{ v.name }}</span>
            <span class="badge" style="background:var(--primary-soft);color:var(--primary-dark);margin-left:6px">{{ scaleLabel(v.gdd_scale) }}</span>
            <span class="exp-sub" style="margin-left:6px">{{ $t('bd.variety.plantedOn', { date: v.plant_date || '—' }) }}</span>
            <span v-if="v.note" class="exp-sub" style="margin-left:6px">{{ v.note }}</span>
          </div>
          <div>
            <el-button v-if="isOwner" size="small" @click="openVariety(v.id)">{{ $t('bd.actions.edit') }}</el-button>
            <el-button v-if="isOwner" size="small" type="danger" plain @click="delVariety(v)">{{ $t('bd.actions.delete') }}</el-button>
          </div>
        </div>
      </div>
      <el-button v-if="isOwner" type="primary" @click="openVariety()">{{ $t('bd.variety.addBtn') }}</el-button>
    </div>

    <!-- 积温 -->
    <div class="card">
      <h3>{{ isOwner ? $t('bd.gdd.titleOwner') : $t('bd.gdd.titleMember') }}
        <!-- 数据来源必须按「实际用了什么」显示，不能因为角色不同说不同的事实 -->
        <span class="hint">
          {{ $t('bd.gdd.modelHint', { start: gdd?.start_source === 'sowing' ? $t('bd.gdd.sowing') : $t('bd.gdd.planting'), source: gddSourceText }) }}
        </span>
      </h3>
      <div v-if="!varieties.length" class="exp-sub" style="margin-bottom:10px">
        {{ isOwner ? $t('bd.gdd.noVarietyOwner') : $t('bd.gdd.noVarietyMember') }}
      </div>
      <div v-else style="margin-bottom:10px">
        <button v-for="v in varieties" :key="v.id" class="cat-chip" :class="{ on: curVarietyId === v.id }" @click="selectVariety(v.id)">{{ v.name }}</button>
      </div>
      <div v-if="gddLoading" v-loading="true" style="min-height:100px"></div>
      <template v-else-if="gdd">
        <div class="gdd-head">
          <div>
            <div class="exp-sub">
              <template v-if="gdd.variety_name">{{ $t('bd.gdd.varietyPrefix', { name: gdd.variety_name }) }}</template>
              {{ gdd.start_source === 'sowing' ? $t('bd.gdd.fromSowing') : $t('bd.gdd.fromPlanting') }}{{ $t('bd.gdd.startDateSuffix', { date: gdd.start_date }) }}
            </div>
            <div style="font-size:30px;font-weight:700">{{ gdd.current_gdd }}<span class="exp-sub"> ℃·d</span></div>
            <div style="margin-top:6px"><span class="badge" style="background:var(--primary-soft);color:var(--primary-dark)">{{ enumLabel('ecStage', gdd.current_stage) }}</span></div>
            <div v-if="gdd.forecast_gdd > 0" class="exp-sub" style="margin-top:4px">
              {{ $t('bd.gdd.forecast', { value: gdd.forecast_gdd }) }}
            </div>
            <div v-if="gdd.start_source !== 'sowing'" class="exp-sub" style="margin-top:6px;color:var(--amber)">
              {{ $t('bd.gdd.noSowingWarn') }}
            </div>
          </div>
          <div class="exp-sub" style="text-align:right">
            <template v-if="gdd.gdd_scale && gdd.gdd_scale !== 1">{{ $t('bd.gdd.scaleLine', { scale: gdd.gdd_scale }) }}<br></template>
            {{ $t('bd.gdd.baseUpper', { base: gdd.base_temp, upper: gdd.upper_temp }) }}<br>
            {{ $t('bd.gdd.envWeather', { env: gdd.env_days, weather: gdd.weather_days }) }}<br>
            {{ $t('bd.gdd.deltaEstimate', { delta: gdd.greenhouse_delta }) }}<br>
            <el-button size="small" style="margin-top:6px" @click="loadGdd">{{ $t('bd.gdd.refreshBtn') }}</el-button>
          </div>
        </div>
        <div v-if="gdd.calibration && gdd.calibration.records.length" class="cal-info">
          <template v-if="gdd.calibration.low_confidence">
            {{ $t('bd.gdd.calLowPrefix', { n: gdd.calibration.records_count }) }}<b>{{ $t('bd.gdd.calLowMid') }}</b>{{ $t('bd.gdd.calLowSuffix') }}
          </template>
          <template v-else>
            {{ $t('bd.gdd.calibrated', { n: gdd.calibration.records_count, factor: gdd.calibration.factor }) }}
          </template>
        </div>
        <div class="gdd-stages">
          <div v-for="s in gdd.stages" :key="s.name" class="gdd-stage">
            <div class="gs-name">{{ enumLabel('ecStage', s.name) }} <span v-if="s.calibrated" :title="$t('bd.gdd.calibratedTip')" style="color:#d97706">⚙</span></div>
            <div v-if="isOwner" class="gs-gdd">{{ s.gdd }} ℃·d</div>
            <div class="gs-date">
              <span v-if="s.actual" class="badge" style="background:#c7f9cc;color:#15803d">{{ $t('bd.gdd.actualOn', { date: s.date }) }}</span>
              <span v-else-if="s.reached" class="badge ok">{{ s.date }}</span>
              <span v-else-if="s.predicted" class="badge" style="background:#dbeafe;color:#2563eb">{{ $t('bd.gdd.predictedOn', { date: s.date }) }}</span>
              <span v-else class="badge">{{ $t('bd.gdd.pending') }}</span>
            </div>
            <div v-if="isOwner" class="gs-act">
              <el-button v-if="s.actual" size="small" @click="unmarkStage(s.name)">{{ $t('bd.gdd.unmarkBtn') }}</el-button>
              <el-button v-else size="small" @click="markStage(s.name)">{{ $t('bd.gdd.markBtn') }}</el-button>
            </div>
          </div>
        </div>
        <div v-if="gddSeries.length" style="margin-top:14px">
          <div class="exp-sub" style="margin-bottom:6px">{{ $t('bd.gdd.chartTitle') }}</div>
          <TrendChart :width="640" :height="180" :padding="{ l: 46, r: 14, t: 14, b: 28 }"
                      :series="gddSeries" :x-labels="gddLabels" :x-tick-count="5" x-grid
                      :grid-fractions="[0.25, 0.5, 0.75]" :grid-label="gddGridLabel" />
        </div>
      </template>
      <div v-else class="empty">{{ $t('bd.gdd.loadFailed') }}</div>
    </div>

    <!-- 病虫害预警已独立为左侧「🐛 病虫害预警」页面 -->
  </div>

  <!-- 开新茬 -->
  <el-dialog v-model="editBatchVisible" :title="$t('bd.editBatchDialog.title')" width="540px">
    <div class="form-grid">
      <div class="field full"><label>{{ $t('bd.editBatchDialog.nameLabel') }}</label><el-input v-model="batchForm.name" /></div>
      <div class="field"><label>{{ $t('bd.editBatchDialog.sowingLabel') }}</label><el-date-picker v-model="batchForm.sowing_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field"><label>{{ $t('bd.editBatchDialog.startLabel') }}</label><el-date-picker v-model="batchForm.start_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field"><label>{{ $t('bd.editBatchDialog.endLabel') }}</label><el-date-picker v-model="batchForm.end_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
        <div class="field"><label>{{ $t('bd.editBatchDialog.yieldLabel') }}</label><el-input-number v-model="batchForm.expected_yield" :min="0" :step="100" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('bd.editBatchDialog.areaLabel') }}</label>
          <el-input-number v-model="batchForm.planted_area" :min="0" :precision="2" :step="0.1" controls-position="right" style="width:100%" />
          <div class="hint-text">{{ $t('bd.editBatchDialog.areaHint') }}</div>
        </div>
      <div class="field"><label>{{ $t('bd.editBatchDialog.remainLabel') }}</label><el-input-number v-model="batchForm.remain_value" :min="0" :precision="2" controls-position="right" style="width:100%" /></div>
      <div class="field full"><label>{{ $t('bd.editBatchDialog.noteLabel') }}</label><el-input v-model="batchForm.note" /></div>
      <div class="field full"><div class="hint-line">
        {{ $t('bd.editBatchDialog.hintPrefix') }}<b>{{ $t('bd.editBatchDialog.hintBold') }}</b>{{ $t('bd.editBatchDialog.hintSuffix') }}
      </div></div>
    </div>
    <template #footer>
      <el-button @click="editBatchVisible = false">{{ $t('bd.actions.cancel') }}</el-button>
      <el-button type="primary" @click="saveBatch">{{ $t('bd.actions.save') }}</el-button>
    </template>
  </el-dialog>

  <!-- 开新茬 -->
  <el-dialog v-model="newBatchVisible" :title="$t('bd.newBatchDialog.title')" width="460px">
    <div class="form-grid">
      <div class="field"><label>{{ $t('bd.newBatchDialog.nameLabel') }}</label><el-input v-model="newBatchForm.name" :placeholder="$t('bd.newBatchDialog.namePh')" /></div>
      <div class="field"><label>{{ $t('bd.newBatchDialog.plantLabel') }}</label><el-date-picker v-model="newBatchForm.date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field"><label>{{ $t('bd.newBatchDialog.sowingLabel') }}</label><el-date-picker v-model="newBatchForm.sowing_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field full"><label>{{ $t('bd.newBatchDialog.noteLabel') }}</label><el-input v-model="newBatchForm.note" :placeholder="$t('bd.newBatchDialog.notePh')" /></div>
      <div class="field full"><div class="hint-line">
        {{ $t('bd.newBatchDialog.hint') }}
      </div></div>
    </div>
    <template #footer>
      <el-button @click="newBatchVisible = false">{{ $t('bd.actions.cancel') }}</el-button>
      <el-button type="primary" @click="saveNewBatch">{{ $t('bd.actions.create') }}</el-button>
    </template>
  </el-dialog>

  <!-- 记农事 -->
  <el-dialog v-model="logVisible" :title="logForm.id ? $t('bd.logDialog.editTitle') : $t('bd.logDialog.addTitle')" width="540px">
    <div class="form-grid">
      <div class="field"><label>{{ $t('bd.logDialog.dateLabel') }}</label><el-date-picker v-model="logForm.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" /></div>
      <div class="field"><label>{{ $t('bd.logDialog.typeLabel') }}</label>
        <el-select v-model="logForm.type" style="width:100%">
          <el-option v-for="t in LOG_TYPES" :key="t" :value="t" :label="enumLabel('logType', t)" />
        </el-select>
      </div>
      <div class="field full"><label>{{ $t('bd.logDialog.detailLabel') }}</label><el-input v-model="logForm.detail" :placeholder="$t('bd.logDialog.detailPh')" /></div>
      <div class="field"><label>{{ $t('bd.logDialog.dosageLabel') }}</label><el-input v-model="logForm.dosage" :placeholder="$t('bd.logDialog.dosagePh')" /></div>
      <div class="field"><label>{{ $t('bd.logDialog.noteLabel') }}</label><el-input v-model="logForm.note" /></div>
    </div>
    <div style="margin-top:14px">
      <div class="exp-sub" style="margin-bottom:6px">{{ $t('bd.logDialog.mediaLabel') }}</div>
      <div v-if="logForm.id && logMediaCount(logForm.id)" class="media-grid" style="margin-bottom:8px">
        <div v-for="m in mediaList.filter(m => m.log_id === logForm.id)" :key="m.id" class="media-item">
          <div class="media-thumb">
            <video v-if="m.type === 'video'" :src="mediaUrl(m.path)" controls preload="metadata"></video>
            <img v-else :src="mediaUrl(m.path)">
          </div>
          <div class="media-meta"><el-button size="small" type="danger" plain @click="delMedia(m)">{{ $t('bd.actions.delete') }}</el-button></div>
        </div>
      </div>
      <el-button size="small" @click="$refs.logFileInput.click()">{{ $t('bd.logDialog.addMediaBtn') }}</el-button>
      <input ref="logFileInput" type="file" accept="image/*,video/*" multiple style="display:none" @change="onLogFilesPicked">
      <span v-if="logNewFiles.length" class="exp-sub" style="margin-left:8px">{{ $t('bd.logDialog.pickedFiles', { n: logNewFiles.length }) }}</span>
    </div>
    <template #footer>
      <el-button @click="logVisible = false">{{ $t('bd.actions.cancel') }}</el-button>
      <el-button type="primary" :loading="logSaving" @click="saveLog">{{ $t('bd.actions.save') }}</el-button>
    </template>
  </el-dialog>

  <!-- 品种 -->
  <el-dialog v-model="varietyVisible" :title="varietyForm.id ? $t('bd.varietyDialog.editTitle') : $t('bd.varietyDialog.addTitle')" width="520px">
    <div class="form-grid">
      <div class="field full"><label>{{ $t('bd.varietyDialog.nameLabel') }}</label><el-input v-model="varietyForm.name" :placeholder="$t('bd.varietyDialog.namePh')" /></div>
      <div class="field"><label>{{ $t('bd.varietyDialog.sowingLabel') }}</label><el-date-picker v-model="varietyForm.sowing_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field"><label>{{ $t('bd.varietyDialog.plantLabel') }}</label><el-date-picker v-model="varietyForm.plant_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field"><label>{{ $t('bd.varietyDialog.scaleLabel') }}</label>
        <el-select v-model="varietyForm.scale" style="width:100%">
          <el-option v-for="[k, val] in GDD_SCALE_OPTS" :key="val" :value="val" :label="$t('bd.scale.option', { label: $t('bd.scale.' + k), val })" />
        </el-select>
      </div>
      <div class="field full"><label>{{ $t('bd.varietyDialog.noteLabel') }}</label><el-input v-model="varietyForm.note" /></div>
      <div class="field full">
        <div class="exp-sub">{{ $t('bd.varietyDialog.scaleHint') }}</div>
      </div>
    </div>
    <template #footer>
      <el-button @click="varietyVisible = false">{{ $t('bd.actions.cancel') }}</el-button>
      <el-button type="primary" @click="saveVariety">{{ $t('bd.actions.save') }}</el-button>
    </template>
  </el-dialog>

  <!-- 领用明细 -->
  <el-dialog v-model="usagesVisible" :title="$t('bd.usagesDialog.title')" width="560px">
    <div v-if="isMobile" class="m-card-list">
      <MobileCard v-for="row in [...usages].sort((a, b) => String(b.date).localeCompare(String(a.date)))" :key="row.id"
                  :title="row.name" :subtitle="row.date">
        <dl>
          <div>
            <dt>{{ $t('bd.usagesDialog.colQty') }}</dt>
            <dd>{{ row.qty }} {{ row.unit }}</dd>
          </div>
          <div>
            <dt>{{ $t('bd.usagesDialog.colAmount') }}</dt>
            <dd><span class="money out">{{ fmtMoney(row.amount) }}</span></dd>
          </div>
        </dl>
        <template #actions>
          <el-button type="danger" plain @click="delUsage(row)">{{ $t('bd.actions.delete') }}</el-button>
        </template>
      </MobileCard>
      <div v-if="!usages.length" class="empty">{{ $t('bd.usagesDialog.empty') }}</div>
    </div>
    <el-table v-else :data="[...usages].sort((a, b) => String(b.date).localeCompare(String(a.date)))" size="small">
      <el-table-column prop="date" :label="$t('bd.usagesDialog.colDate')" width="100" />
      <el-table-column prop="name" :label="$t('bd.usagesDialog.colName')" min-width="110" />
      <el-table-column :label="$t('bd.usagesDialog.colQty')" width="100">
        <template #default="{ row }">{{ row.qty }} {{ row.unit }}</template>
      </el-table-column>
      <el-table-column :label="$t('bd.usagesDialog.colAmount')" align="right">
        <template #default="{ row }"><span class="money out">{{ fmtMoney(row.amount) }}</span></template>
      </el-table-column>
      <el-table-column :label="$t('bd.usagesDialog.colActions')" width="70">
        <template #default="{ row }">
          <el-button size="small" type="danger" plain @click="delUsage(row)">{{ $t('bd.actions.delete') }}</el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-dialog>

  <!-- 农事媒体 -->
  <el-dialog v-model="logMediaVisible" :title="$t('bd.media.dialogTitle')" width="560px">
    <div class="media-grid">
      <div v-for="m in logMediaList" :key="m.id" class="media-item">
        <div class="media-thumb">
          <video v-if="m.type === 'video'" :src="mediaUrl(m.path)" controls preload="metadata"></video>
          <img v-else :src="mediaUrl(m.path)">
        </div>
        <div class="media-meta">
          <span>{{ m.date }}</span>
          <el-button size="small" type="danger" plain @click="delMedia(m)">{{ $t('bd.actions.delete') }}</el-button>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<style scoped>
.info-head { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; }
.info-name { font-size: 18px; font-weight: 700; display: flex; align-items: center; gap: 8px; }
.info-ops { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.settle-row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; font-size: 13px; color: var(--muted); }
.bridge-box { border: 1px dashed var(--line); border-radius: 10px; padding: 10px 14px; margin-bottom: 12px; background: var(--bg, #fafafa); }
.bridge-title { font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 6px; }
.bridge-row { display: flex; justify-content: space-between; gap: 12px; font-size: 12.5px; color: var(--muted); padding: 2px 0; }
.bridge-row b { color: var(--text, #1f2937); font-variant-numeric: tabular-nums; }
.bridge-row.bridge-sum { border-top: 1px solid var(--line); margin-top: 4px; padding-top: 5px; color: var(--text, #1f2937); font-weight: 600; }
.hint-text { font-size: 12px; color: var(--muted); margin-top: 8px; }
.tl-item { display: flex; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--line); }
.tl-item:last-child { border-bottom: none; }
.tl-date { font-size: 12px; color: var(--muted); min-width: 88px; padding-top: 2px; flex-shrink: 0; }
.tl-body { flex: 1; font-size: 13px; }
.variety-row {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 8px 12px; border: 1px solid var(--line); border-radius: 8px; margin-bottom: 6px; flex-wrap: wrap;
}
.log-media {
  display: inline-flex; align-items: center; gap: 3px; padding: 1px 8px; border-radius: 12px;
  background: var(--primary-soft); color: var(--primary-dark); font-size: 12px; cursor: pointer; margin-left: 6px;
}
.log-media:hover { opacity: .8; }
.media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 10px; }
.media-item { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
.media-thumb { height: 110px; background: var(--bg); overflow: hidden; }
.media-thumb img, .media-thumb video { width: 100%; height: 100%; object-fit: cover; display: block; }
.media-meta { display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; font-size: 11px; color: var(--muted); }
.media-note { font-size: 11px; color: var(--muted); padding: 0 8px 8px; }
.gdd-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap; margin-bottom: 14px; }
.gdd-stages { display: flex; flex-wrap: wrap; gap: 8px; }
.gdd-stage { flex: 1; min-width: 110px; border: 1px solid var(--line); border-radius: 10px; padding: 10px; text-align: center; background: #fff; }
.gs-name { font-size: 13px; font-weight: 600; }
.gs-gdd { font-size: 12px; color: var(--muted); margin: 2px 0 6px; }
.gs-date { font-size: 12px; }
.gs-act { margin-top: 8px; }
.cal-info {
  font-size: 12px; color: var(--primary-dark); background: var(--primary-soft);
  border-radius: 8px; padding: 8px 12px; margin-bottom: 10px;
}
.pest-group-title {
  font-size: 13px; font-weight: 600; color: var(--text);
  padding: 4px 12px; background: var(--bg); border-radius: 6px; display: inline-block;
}
.pest-item { border: 1px solid var(--line); border-radius: 10px; padding: 10px 12px; background: #fff; margin-bottom: 6px; }
.pest-item.pest-high { border-color: #fca5a5; background: #fff7f7; }
.pest-item.pest-mid { border-color: #fcd34d; background: #fffbeb; }
.pest-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.pest-name { font-weight: 600; font-size: 14px; }
.pest-range { font-size: 12px; color: var(--muted); margin: 3px 0; }
.pest-desc { font-size: 12px; color: var(--muted); }
.today-task { display: flex; gap: 8px; align-items: flex-start; padding: 7px 0; border-bottom: 1px dashed var(--line); }
.today-task:last-child { border-bottom: none; }
.today-body { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 13px; }
.today-title { font-weight: 600; }
.today-date { font-size: 12px; color: var(--muted); }
.today-note { font-size: 12px; color: var(--muted); }
.overdue-text { color: var(--red); font-weight: 600; }
.safety-card { border-color: #fca5a5; background: #fff7f7; }
.safety-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; padding: 7px 0; border-bottom: 1px dashed #fca5a5; font-size: 13px; }
.safety-row:last-child { border-bottom: none; }
.hint-line { font-size: 12px; color: var(--muted); }
</style>
