<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { mediaUrl as mediaUrlOf } from '../utils/media'
import { csvRow } from '../utils/csv'
import { today, fmtMoney } from '../utils/fmt'
import { uploadMedia } from '../api/media'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

const { t } = useI18n()
const ui = useUiStore()
const isMobile = useIsMobile()
const batchStore = useBatchStore()
const experiments = ref([])
const treatments = ref([])
const plots = ref([])
const obs = ref([])
const mediaList = ref([])

const dialogVisible = ref(false)
const dialogKind = ref('exp') // exp | trt | plot | obs
const saving = ref(false)
const form = ref({})
const curTrtExpId = ref('')
const curPlotExpId = ref('')

const EXP_STATUS = ['计划中', '进行中', '已完成']
const DESIGN_TYPES = ['完全随机设计', '随机区组设计', '对比试验', '其他']
const METRIC_FALLBACK = [
  { name: '株高', unit: 'cm', direction: 'up', aggregation: 'latest' },
  { name: '茎粗', unit: 'mm', direction: 'up', aggregation: 'latest' },
  { name: '叶片数', unit: '片', direction: 'up', aggregation: 'latest' },
  { name: '单株果数', unit: '个/株', direction: 'up', aggregation: 'latest' },
  { name: '单果重', unit: 'g', direction: 'up', aggregation: 'latest' },
  { name: '小区产量', unit: 'kg/小区', direction: 'up', aggregation: 'sum' },
  { name: '糖度', unit: 'Brix', direction: 'up', aggregation: 'latest' },
  { name: '病株数', unit: '株', direction: 'down', aggregation: 'latest' },
  { name: '病情指数', unit: '0-100', direction: 'down', aggregation: 'latest' }
]
const metricDefs = ref(METRIC_FALLBACK)
const deletedExperiments = ref([])
const showRecycle = ref(false)
const metricPreset = name => metricDefs.value.find(m => m.name === name)
const metricIsPreset = computed(() => !!metricPreset(form.value.metric))
const batchMetricIsPreset = computed(() => !!metricPreset(batchObsForm.value.metric))
const isLocked = ex => ex?.status === '已完成'
const randomSeed = ex => {
  try { return JSON.parse(ex.randomization || '{}').seed || '' } catch { return '' }
}

const mediaUrl = p => mediaUrlOf(p)
const plotsOf = exId => plots.value.filter(p => p.experiment_id === exId)
  .sort((a, b) => (+a.sort_order || 0) - (+b.sort_order || 0) || String(a.code).localeCompare(String(b.code)))
const obsOf = exId => obs.value.filter(o => o.experiment_id === exId)
const trtsOf = exId => treatments.value.filter(t => t.experiment_id === exId)
const plotById = id => plots.value.find(p => p.id === id)
const trtName = id => treatments.value.find(t => t.id === id)?.name || '?'
const obsPhotos = obsId => mediaList.value.filter(m => m.obs_id === obsId)

const summaries = reactive({})        // exId -> summary data
const cmpMetric = reactive({})        // exId -> 选中指标
const cmpMode = reactive({})          // exId -> auto | latest | sum | avg
const cmpRange = reactive({})         // exId -> [from, to]
const cmpPrice = reactive({})         // exId -> 元/kg

async function load() {
  const [e, t, p, o, m, md] = await Promise.all([
    client.get('/experiments', { params: { include_deleted: 1 } }),
    client.get('/experiment_treatments'), client.get('/experiment_plots'),
    client.get('/experiment_obs'), client.get('/media'),
    client.get('/experiment_metrics')
  ])
  const all = e.data || []
  experiments.value = all.filter(x => !x.deleted_at)
  deletedExperiments.value = all.filter(x => x.deleted_at)
  treatments.value = t.data
  plots.value = p.data
  obs.value = o.data
  mediaList.value = m.data
  metricDefs.value = md.data?.length ? md.data : METRIC_FALLBACK
}

async function loadSummary(ex) {
  const mode = cmpMode[ex.id] || 'auto'
  const range = cmpRange[ex.id] || []
  const r = await client.get(`/experiments/${ex.id}/summary`, {
    params: { mode, date_from: range[0] || '', date_to: range[1] || '', price: +cmpPrice[ex.id] || 0 }
  })
  summaries[ex.id] = r.data
  if (!cmpMetric[ex.id] || !r.data.metrics.includes(cmpMetric[ex.id])) {
    cmpMetric[ex.id] = r.data.metrics[0] || ''
  }
}

function toggleSummary(ex) {
  if (!summaries[ex.id]) {
    if (!cmpMode[ex.id]) cmpMode[ex.id] = 'auto'
    if (!cmpRange[ex.id]) cmpRange[ex.id] = []
    if (cmpPrice[ex.id] == null) cmpPrice[ex.id] = 0
    loadSummary(ex)
  } else delete summaries[ex.id]
}

function refreshSummary(ex) {
  if (summaries[ex.id]) loadSummary(ex)
}

/* ---------- 试验 / 处理组 ---------- */
function openExperiment(id) {
  const ex = id ? experiments.value.find(x => x.id === id) : null
  dialogKind.value = 'exp'
  dialogVisible.value = true
  form.value = {
    id: id || '', name: ex?.name || '', purpose: ex?.purpose || '',
    hypothesis: ex?.hypothesis || '', design: ex?.design || '完全随机设计',
    batch_id: ex?.batch_id || '', status: ex?.status || '计划中',
    start_date: ex?.start_date || today(), end_date: ex?.end_date || '',
    note: ex?.note || '', conclusion: ex?.conclusion || ''
  }
}

function openTrt(expId, id) {
  const t = id ? treatments.value.find(x => x.id === id) : null
  dialogKind.value = 'trt'
  curTrtExpId.value = expId
  dialogVisible.value = true
  form.value = {
    id: id || '', name: t?.name || '', is_control: t ? String(t.is_control ? 1 : 0) : '0',
    desc: t?.desc || '', reps: t?.reps || 3, input_cost: t?.input_cost ?? null, note: t?.note || ''
  }
}

async function save() {
  const f = form.value
  saving.value = true
  try {
  if (dialogKind.value === 'exp') {
    if (!f.name.trim()) { ElMessage.warning(t('experiments.msg.fillExpName')); return }
    const payload = {
      name: f.name.trim(), purpose: (f.purpose || '').trim(),
      hypothesis: (f.hypothesis || '').trim(), design: f.design || '',
      batch_id: f.batch_id || '', status: f.status,
      start_date: f.start_date, end_date: f.end_date,
      note: (f.note || '').trim(), conclusion: (f.conclusion || '').trim()
    }
    if (f.id) await client.put('/experiments/' + f.id, payload)
    else await client.post('/experiments', payload)
  } else if (dialogKind.value === 'trt') {
    if (!f.name.trim()) { ElMessage.warning(t('experiments.msg.fillTrtName')); return }
    const payload = {
      experiment_id: curTrtExpId.value, name: f.name.trim(), is_control: +f.is_control,
      desc: (f.desc || '').trim(), reps: +f.reps || 1,
      input_cost: f.input_cost == null || f.input_cost === '' ? null : +f.input_cost,
      note: (f.note || '').trim()
    }
    if (f.id) await client.put('/experiment_treatments/' + f.id, payload)
    else await client.post('/experiment_treatments', payload)
  } else if (dialogKind.value === 'plot') {
    if (!f.code.trim()) { ElMessage.warning(t('experiments.msg.fillPlotCode')); return }
    const payload = {
      experiment_id: curPlotExpId.value, treatment_id: f.treatment_id, code: f.code.trim(),
      location: (f.location || '').trim(), area: f.area == null || f.area === '' ? null : +f.area,
      block: f.block == null || f.block === '' ? null : +f.block,
      plants: f.plants == null || f.plants === '' ? null : +f.plants,
      note: (f.note || '').trim()
    }
    if (f.id) await client.put('/experiment_plots/' + f.id, payload)
    else await client.post('/experiment_plots', payload)
  } else {
    if (!f.plot_id) { ElMessage.warning(t('experiments.msg.pickPlot')); return }
    if (!f.date || f.value === null || f.value === '') { ElMessage.warning(t('experiments.msg.fillDateValue')); return }
    const payload = {
      experiment_id: curPlotExpId.value, plot_id: f.plot_id, date: f.date,
      metric: f.metric.trim(), value: +f.value, unit: f.unit.trim(), note: f.note.trim()
    }
    if (f.id) await client.put('/experiment_obs/' + f.id, payload)
    else {
      const r = await client.post('/experiment_obs', payload)
      form.value.id = r.data.id
    }
    for (const file of obsFiles.value) {
      try { await uploadMediaFile(file, form.value.id) } catch { ElMessage.warning(t('experiments.msg.partialPhotoFail')) }
    }
  }
  dialogVisible.value = false
  await load()
  ElMessage.success(t('experiments.msg.saved'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('experiments.msg.saveFail'))
  } finally {
    saving.value = false
  }
}

async function removeExperiment(ex) {
  if (!(await confirmAction(
    t('experiments.msg.confirmRecycle', { name: ex.name }),
    t('experiments.msg.recycleTitle'), { type: 'warning' }
  ))) return
  exportExperiment(ex)
  await client.delete('/experiments/' + ex.id)
  await load()
  ElMessage.success(t('experiments.msg.recycled'))
}

async function restoreExperiment(ex) {
  await client.post(`/experiments/${ex.id}/restore`)
  await load()
  ElMessage.success(t('experiments.msg.restored'))
}

async function deletePermanent(ex) {
  if (!(await confirmAction(
    t('experiments.msg.confirmHardDelete', { name: ex.name }),
    t('experiments.msg.hardDeleteTitle'), { type: 'warning', confirmButtonText: t('experiments.msg.hardDeleteBtn') }
  ))) return
  await client.delete(`/experiments/${ex.id}?hard=1`)
  await load()
  ElMessage.success(t('experiments.msg.hardDeleted'))
}

async function removeTrt(t) {
  if (!(await confirmAction(t('experiments.msg.confirmDeleteTrt', { name: t.name }), t('experiments.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/experiment_treatments/' + t.id)
  await load()
  ElMessage.success(t('experiments.msg.deleted'))
}

/* ---------- 小区 ---------- */
const genVisible = ref(false)
const genForm = ref({ experiment_id: '', treatment_id: '', prefix: '', count: 3 })

function openGenPlots(ex) {
  const trts = trtsOf(ex.id)
  if (!trts.length) { ElMessage.warning(t('experiments.msg.addTrtFirst')); return }
  genForm.value = { experiment_id: ex.id, treatment_id: trts[0].id, prefix: trts[0].is_control ? 'CK' : 'T1', count: 3 }
  genVisible.value = true
}

async function saveGenPlots() {
  const g = genForm.value
  const n = +g.count || 0
  if (!g.prefix.trim() || n <= 0) { ElMessage.warning(t('experiments.msg.fillPrefixCount')); return }
  const existing = plotsOf(g.experiment_id).map(p => p.code)
  for (let i = 1; i <= n; i++) {
    const code = `${g.prefix.trim()}-${i}`
    if (existing.includes(code)) continue
    await client.post('/experiment_plots', {
      experiment_id: g.experiment_id, treatment_id: g.treatment_id,
      code, location: '', note: '', block: i
    })
  }
  genVisible.value = false
  await load()
  ElMessage.success(t('experiments.msg.plotsGenerated'))
}

function openPlot(ex, id) {
  const p = id ? plots.value.find(x => x.id === id) : null
  dialogKind.value = 'plot'
  curPlotExpId.value = ex
  dialogVisible.value = true
  form.value = {
    id: id || '', treatment_id: p?.treatment_id || trtsOf(ex)[0]?.id || '',
    code: p?.code || '', location: p?.location || '', area: p?.area ?? null,
    block: p?.block ?? null, plants: p?.plants ?? null, note: p?.note || ''
  }
}

async function removePlot(p) {
  if (!(await confirmAction(t('experiments.msg.confirmDeletePlot', { code: p.code }), t('experiments.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/experiment_plots/' + p.id)
  await load()
  ElMessage.success(t('experiments.msg.deleted'))
}

/* ---------- 计划：一键生成全部小区 / 随机排列 / 复制设计 ---------- */
async function generateAllPlots(ex) {
  if (isLocked(ex)) { ElMessage.warning(t('experiments.msg.lockedWarn')); return }
  const trts = trtsOf(ex.id)
  if (!trts.length) { ElMessage.warning(t('experiments.msg.addTrtFirst')); return }
  const existing = plotsOf(ex.id)
  let seq = existing.reduce((m, p) => Math.max(m, +p.sort_order || 0), 0)
  let made = 0
  let ti = 0
  for (const t of trts) {
    let prefix
    if (t.is_control) prefix = 'CK'
    else { ti++; prefix = 'T' + ti }
    const reps = Math.max(1, +t.reps || 3)
    for (let i = 1; i <= reps; i++) {
      const code = `${prefix}-${i}`
      if (existing.some(p => p.code === code)) continue
      seq++
      await client.post('/experiment_plots', {
        experiment_id: ex.id, treatment_id: t.id, code, location: '', note: '',
        block: i, sort_order: seq
      })
      made++
    }
  }
  await load()
  ElMessage.success(made ? t('experiments.msg.generatedByReps', { n: made }) : t('experiments.msg.plotsComplete'))
}

async function randomizePlots(ex) {
  if (isLocked(ex)) { ElMessage.warning(t('experiments.msg.lockedNoShuffle')); return }
  if (obsOf(ex.id).length) {
    ElMessage.warning(t('experiments.msg.hasObsWarn'))
    return
  }
  const ps = plotsOf(ex.id)
  if (ps.length < 2) { ElMessage.warning(t('experiments.msg.needTwoPlots')); return }
  if (!(await confirmAction(
    t('experiments.msg.confirmRandomize'),
    t('experiments.msg.randomizeTitle'), { type: 'info' }
  ))) return
  const r = await client.post(`/experiments/${ex.id}/randomize`, {})
  await load()
  ElMessage.success(t('experiments.msg.randomized', { seed: r.data.seed }))
}

async function cloneExperiment(ex) {
  if (!(await confirmAction(
    t('experiments.msg.confirmClone', { name: ex.name }),
    t('experiments.msg.cloneTitle'), { type: 'info' }
  ))) return
  const r = await client.post('/experiments', {
    name: ex.name + '（复制）', purpose: ex.purpose || '', hypothesis: ex.hypothesis || '',
    design: ex.design || '', batch_id: batchStore.currentId || ex.batch_id || '', status: '计划中',
    start_date: today(), end_date: '', note: ex.note || '', conclusion: ''
  })
  const newId = r.data.id
  const idMap = {}
  for (const t of trtsOf(ex.id)) {
    const tr = await client.post('/experiment_treatments', {
      experiment_id: newId, name: t.name, is_control: t.is_control,
      desc: t.desc || '', reps: t.reps || 1, input_cost: t.input_cost ?? null, note: t.note || ''
    })
    idMap[t.id] = tr.data.id
  }
  for (const p of plotsOf(ex.id)) {
    await client.post('/experiment_plots', {
      experiment_id: newId, treatment_id: idMap[p.treatment_id] || '',
      code: p.code, location: p.location || '', note: p.note || '',
      sort_order: p.sort_order || 0, area: p.area ?? null,
      block: p.block ?? null, plants: p.plants ?? null
    })
  }
  await load()
  ElMessage.success(t('experiments.msg.cloned'))
}

/* ---------- 批量观测 ---------- */
const batchObsVisible = ref(false)
const batchObsExpId = ref('')
const batchObsForm = ref({})
const batchObsValues = ref({})

function openBatchObs(ex) {
  if (isLocked(ex)) { ElMessage.warning(t('experiments.msg.lockedWarn')); return }
  const ps = plotsOf(ex.id)
  if (!ps.length) { ElMessage.warning(t('experiments.msg.genPlotsFirst')); return }
  batchObsExpId.value = ex.id
  const preset = metricDefs.value[0] || { name: '', unit: '' }
  batchObsForm.value = { date: today(), metric: preset.name, unit: preset.unit, note: '' }
  const vals = {}
  ps.forEach(p => { vals[p.id] = null })
  batchObsValues.value = vals
  batchObsVisible.value = true
}

function onBatchMetricChange(name) {
  const hit = metricPreset(name)
  batchObsForm.value.unit = hit ? hit.unit : ''
}

async function saveBatchObs() {
  const f = batchObsForm.value
  if (!f.date || !f.metric.trim()) { ElMessage.warning(t('experiments.msg.fillDateMetric')); return }
  const ps = plotsOf(batchObsExpId.value)
  let n = 0
  let skipped = 0
  for (const p of ps) {
    const v = batchObsValues.value[p.id]
    if (v === null || v === '' || v === undefined || isNaN(+v)) continue
    if (obsOf(batchObsExpId.value).some(o => o.plot_id === p.id && o.date === f.date && o.metric === f.metric.trim())) {
      skipped++
      continue
    }
    try {
      await client.post('/experiment_obs', {
        experiment_id: batchObsExpId.value, plot_id: p.id, date: f.date,
        metric: f.metric.trim(), value: +v, unit: (f.unit || '').trim(), note: (f.note || '').trim()
      })
      n++
    } catch (e) {
      if (e.response?.status === 400) skipped++
      else throw e
    }
  }
  if (!n && !skipped) { ElMessage.warning(t('experiments.msg.fillAtLeastOne')); return }
  batchObsVisible.value = false
  await load()
  ElMessage.success(t('experiments.msg.batchObsSaved', { n }) + (skipped ? t('experiments.msg.batchObsSkipped', { n: skipped }) : ''))
}

function exportObs(ex) {
  const rows = [[t('experiments.csv.date'), t('experiments.csv.plot'), t('experiments.csv.treatment'), t('experiments.csv.metric'), t('experiments.csv.value'), t('experiments.csv.unit'), t('experiments.csv.note')]]
  obsOf(ex.id).slice().sort((a, b) => String(a.date).localeCompare(String(b.date))).forEach(o => {
    const p = plotById(o.plot_id)
    rows.push([o.date, p?.code || '', trtName(p?.treatment_id), o.metric, o.value, o.unit || '', o.note || ''])
  })
  const csv = rows.map(r => csvRow(r)).join('\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' }))
  a.download = `${t('experiments.file.obsPrefix')}${ex.name.replace(/[\\/:*?"<>|]/g, '_')}${t('experiments.file.obsSuffix')}`
  a.click()
  URL.revokeObjectURL(a.href)
  ElMessage.success(t('experiments.msg.obsExported'))
}

function exportExperiment(ex) {
  const rows = [
    [t('experiments.csv.experiment'), ex.name], [t('experiments.csv.purpose'), ex.purpose || ''], [t('experiments.csv.hypothesis'), ex.hypothesis || ''],
    [t('experiments.csv.design'), ex.design || ''], [t('experiments.csv.status'), ex.status || ''], [t('experiments.csv.start'), ex.start_date || ''],
    [t('experiments.csv.end'), ex.end_date || ''], [t('experiments.csv.conclusion'), ex.conclusion || ''], [t('experiments.csv.note'), ex.note || ''],
    [], [t('experiments.csv.treatment'), t('experiments.csv.isControl'), t('experiments.csv.reps'), t('experiments.csv.inputCost'), t('experiments.csv.method'), t('experiments.csv.note')]
  ]
  trtsOf(ex.id).forEach(t => rows.push([
    t.name, t.is_control ? t('experiments.csv.yes') : t('experiments.csv.no'), t.reps || '', t.input_cost ?? '', t.desc || '', t.note || ''
  ]))
  rows.push([], [t('experiments.csv.plot'), t('experiments.csv.treatment'), t('experiments.csv.block'), t('experiments.csv.plants'), t('experiments.csv.area'), t('experiments.csv.location'), t('experiments.csv.note')])
  plotsOf(ex.id).forEach(p => rows.push([
    p.code, trtName(p.treatment_id), p.block ?? '', p.plants ?? '', p.area ?? '', p.location || '', p.note || ''
  ]))
  rows.push([], [t('experiments.csv.date'), t('experiments.csv.plot'), t('experiments.csv.treatment'), t('experiments.csv.metric'), t('experiments.csv.value'), t('experiments.csv.unit'), t('experiments.csv.note')])
  obsOf(ex.id).slice().sort((a, b) => String(a.date).localeCompare(String(b.date))).forEach(o => {
    const p = plotById(o.plot_id)
    rows.push([o.date, p?.code || '', trtName(p?.treatment_id), o.metric, o.value, o.unit || '', o.note || ''])
  })
  const csv = rows.map(r => csvRow(r)).join('\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' }))
  a.download = `${t('experiments.file.fullPrefix')}${ex.name.replace(/[\\/:*?"<>|]/g, '_')}${t('experiments.file.fullSuffix')}`
  a.click()
  URL.revokeObjectURL(a.href)
  ElMessage.success(t('experiments.msg.fullExported'))
}

/* ---------- 观测记录 ---------- */
const obsFiles = ref([])
const obsFileInput = ref(null)
const obsMediaVisible = ref(false)
const obsMediaFor = ref(null)

async function uploadMediaFile(f, obsId) {
  await uploadMedia(f, { obs: obsId })
  return true
}

function openObs(ex) {
  if (isLocked(ex)) { ElMessage.warning(t('experiments.msg.lockedWarn')); return }
  const ps = plotsOf(ex.id)
  if (!ps.length) { ElMessage.warning(t('experiments.msg.genPlotsFirst')); return }
  dialogKind.value = 'obs'
  curPlotExpId.value = ex.id
  dialogVisible.value = true
  obsFiles.value = []
  const preset = metricDefs.value[0] || { name: '', unit: '' }
  form.value = {
    id: '', plot_id: ps[0].id, date: today(),
    metric: preset.name, unit: preset.unit, value: null, note: ''
  }
}

function openObsEdit(ex, o) {
  if (isLocked(ex)) { ElMessage.warning(t('experiments.msg.lockedWarn')); return }
  dialogKind.value = 'obs'
  curPlotExpId.value = ex.id
  dialogVisible.value = true
  obsFiles.value = []
  form.value = {
    id: o.id, plot_id: o.plot_id, date: o.date,
    metric: o.metric, unit: o.unit || '', value: o.value, note: o.note || ''
  }
}

function onMetricChange(name) {
  const hit = metricPreset(name)
  form.value.unit = hit ? hit.unit : ''
}

function onObsFilesPicked(e) {
  obsFiles.value = [...e.target.files]
}

function openObsMedia(o) { obsMediaFor.value = o; obsMediaVisible.value = true }
const obsMediaList = computed(() => obsMediaFor.value ? obsPhotos(obsMediaFor.value.id) : [])

async function delObs(o) {
  const ex = experiments.value.find(x => x.id === o.experiment_id)
  if (isLocked(ex)) { ElMessage.warning(t('experiments.msg.lockedWarn')); return }
  if (!(await confirmAction(t('experiments.msg.confirmDeleteObs'), t('experiments.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/experiment_obs/' + o.id)
  await load()
  ElMessage.success(t('experiments.msg.deleted'))
}

function onPickMetric(ex, m) { cmpMetric[ex.id] = m }

function metricMetaOf(ex, m) {
  return summaries[ex.id]?.metric_meta?.[m] || { direction: 'up', unit: '', aggregation: 'latest' }
}
function improvementVal(ex, t) {
  return summaries[ex.id]?.improvement?.[cmpMetric[ex.id]]?.[t.id]
}
function improvementGood(ex, t) {
  const v = improvementVal(ex, t)
  if (v === undefined || v === null) return false
  return metricMetaOf(ex, cmpMetric[ex.id]).direction === 'down' ? v <= 0 : v >= 0
}
function improvementText(ex, t) {
  const v = improvementVal(ex, t)
  if (v === undefined || v === null) return ''
  if (metricMetaOf(ex, cmpMetric[ex.id]).direction === 'down') {
    return v <= 0 ? t('experiments.msg.improveDown', { v: Math.abs(v) }) : t('experiments.msg.improveUp', { v })
  }
  return `${v >= 0 ? '+' : ''}${v}%`
}
function aggLabel(v) {
  return { latest: t('experiments.agg.latest'), sum: t('experiments.agg.sum'), avg: t('experiments.agg.avg'), auto: t('experiments.agg.auto') }[v] || v
}

const statusCls = s => (s === '已完成' ? 'ok' : (s === '进行中' ? 'warn' : ''))
const dialogTitle = computed(() => ({
  exp: form.value.id ? t('experiments.dialog.expEdit') : t('experiments.dialog.expNew'),
  trt: form.value.id ? t('experiments.dialog.trtEdit') : t('experiments.dialog.trtNew'),
  plot: form.value.id ? t('experiments.dialog.plotEdit') : t('experiments.dialog.plotNew'),
  obs: form.value.id ? t('experiments.dialog.obsEdit') : t('experiments.dialog.obsNew')
}[dialogKind.value]))

/* 对比条形图宽度：相对最大均值 */
function cmpWidth(summary, metric, tid) {
  const t = summary.treatments.find(x => x.id === tid)
  const bm = t?.by_metric[metric]
  if (!bm) return '0%'
  const means = summary.treatments.map(x => x.by_metric[metric]?.mean || 0)
  const max = Math.max(...means, 0.0001)
  return Math.max(4, bm.mean / max * 100) + '%'
}

onMounted(async () => {
  ui.setAction({ label: t('experiments.action.new'), fn: () => openExperiment() })
  batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div v-if="!experiments.length" class="card">
      <div class="empty"><div class="big">🧪</div>{{ $t('experiments.empty') }}</div>
    </div>

    <div v-for="ex in experiments" :key="ex.id" class="card">
      <div class="exp-head">
        <div>
          <div class="exp-name">
            {{ ex.name }}
            <span v-if="ex.status" class="badge" :class="statusCls(ex.status)">{{ ex.status }}</span>
            <span v-if="ex.design" class="badge" style="background:var(--primary-soft);color:var(--primary-dark)">{{ ex.design }}</span>
          </div>
          <div v-if="ex.purpose" class="exp-line">{{ $t('experiments.line.purpose', { text: ex.purpose }) }}</div>
          <div v-if="ex.hypothesis" class="exp-line">{{ $t('experiments.line.hypothesis', { text: ex.hypothesis }) }}</div>
          <div class="exp-sub">{{ ex.start_date || '—' }} ~ {{ ex.end_date || '—' }}{{ ex.note ? ' · ' + ex.note : '' }}</div>
          <div v-if="ex.randomization" class="exp-sub">{{ $t('experiments.line.seed', { seed: randomSeed(ex) }) }}</div>
          <div v-if="isLocked(ex)" class="exp-sub lock-line">{{ $t('experiments.line.locked') }}</div>
          <div v-if="ex.conclusion" class="exp-line" style="color:var(--primary-dark)">{{ $t('experiments.line.conclusion', { text: ex.conclusion }) }}</div>
        </div>
        <div class="exp-ops">
          <el-button v-if="!isLocked(ex)" size="small" type="primary" @click="openTrt(ex.id)">{{ $t('experiments.action.addTrt') }}</el-button>
          <el-button v-if="!isLocked(ex)" size="small" type="primary" plain @click="generateAllPlots(ex)">{{ $t('experiments.action.genAllPlots') }}</el-button>
          <el-button v-if="!isLocked(ex)" size="small" @click="randomizePlots(ex)">{{ $t('experiments.action.randomize') }}</el-button>
          <el-button size="small" @click="cloneExperiment(ex)">{{ $t('experiments.action.clone') }}</el-button>
          <el-button size="small" @click="openExperiment(ex.id)">{{ $t('experiments.action.edit') }}</el-button>
          <el-button size="small" type="danger" plain @click="removeExperiment(ex)">{{ $t('experiments.action.recycle') }}</el-button>
        </div>
      </div>

      <!-- 处理组 -->
      <div style="margin-top:10px">
        <template v-if="trtsOf(ex.id).length">
          <div v-for="t in trtsOf(ex.id)" :key="t.id" class="trt-row">
            <div>
              <span style="font-weight:600">{{ t.name }}</span>
              <span class="badge" :style="t.is_control ? 'background:var(--red-soft);color:var(--red)' : 'background:var(--primary-soft);color:var(--primary-dark)'">
                {{ t.is_control ? $t('experiments.tag.control') : $t('experiments.tag.experiment') }}
              </span>
              <span v-if="t.reps" class="exp-sub" style="margin-left:6px">{{ $t('experiments.trt.reps', { n: t.reps }) }}</span>
              <span v-if="t.desc" class="exp-sub">{{ $t('experiments.trt.descPrefix', { text: t.desc }) }}</span>
              <span v-if="t.input_cost" class="exp-sub" style="margin-left:6px">{{ $t('experiments.trt.extraCost', { amount: fmtMoney(t.input_cost) }) }}</span>
              <div v-if="plotsOf(ex.id).filter(p => p.treatment_id === t.id).length" class="exp-sub">
                {{ $t('experiments.trt.plotsPrefix', { codes: plotsOf(ex.id).filter(p => p.treatment_id === t.id).map(p => p.code).join('、') }) }}
              </div>
            </div>
            <div class="exp-ops">
              <el-button v-if="!isLocked(ex)" size="small" @click="openTrt(ex.id, t.id)">{{ $t('experiments.action.edit') }}</el-button>
              <el-button v-if="!isLocked(ex)" size="small" type="danger" plain @click="removeTrt(t)">{{ $t('experiments.action.delete') }}</el-button>
            </div>
          </div>
        </template>
        <div v-else class="exp-sub">{{ $t('experiments.trt.empty') }}</div>
      </div>

      <!-- 小区 -->
      <div class="sec">
        <div class="sec-title">
          {{ $t('experiments.sec.plotsTitle', { n: plotsOf(ex.id).length }) }}
          <el-button v-if="!isLocked(ex)" size="small" style="margin-left:8px" @click="openGenPlots(ex)">{{ $t('experiments.sec.genBtn') }}</el-button>
          <el-button v-if="!isLocked(ex)" size="small" @click="openPlot(ex.id)">{{ $t('experiments.sec.addBtn') }}</el-button>
        </div>
        <div v-if="isMobile && plotsOf(ex.id).length" class="m-card-list">
          <MobileCard v-for="row in plotsOf(ex.id)" :key="row.id" :title="row.code" :subtitle="trtName(row.treatment_id)">
            <dl>
              <div>
                <dt>{{ $t('experiments.table.block') }}</dt>
                <dd>{{ row.block ?? '—' }}</dd>
              </div>
              <div>
                <dt>{{ $t('experiments.table.plants') }}</dt>
                <dd>{{ row.plants ?? '—' }}</dd>
              </div>
              <div>
                <dt>{{ $t('experiments.table.area') }}</dt>
                <dd>{{ row.area ?? '—' }}</dd>
              </div>
              <div>
                <dt>{{ $t('experiments.table.location') }}</dt>
                <dd>{{ row.location || '—' }}</dd>
              </div>
            </dl>
            <template v-if="!isLocked(ex)" #actions>
              <el-button @click="openPlot(ex.id, row.id)">{{ $t('experiments.action.edit') }}</el-button>
              <el-button type="danger" plain @click="removePlot(row)">{{ $t('experiments.action.delete') }}</el-button>
            </template>
          </MobileCard>
        </div>
        <el-table v-else-if="plotsOf(ex.id).length" :data="plotsOf(ex.id)" size="small">
          <el-table-column prop="code" :label="$t('experiments.table.code')" width="100" />
          <el-table-column :label="$t('experiments.table.treatment')" min-width="130">
            <template #default="{ row }">{{ trtName(row.treatment_id) }}</template>
          </el-table-column>
          <el-table-column prop="block" :label="$t('experiments.table.block')" width="70" />
          <el-table-column :label="$t('experiments.table.plants')" width="70">
            <template #default="{ row }">{{ row.plants ?? '—' }}</template>
          </el-table-column>
          <el-table-column prop="location" :label="$t('experiments.table.location')" min-width="110" />
          <el-table-column :label="$t('experiments.table.area')" width="90">
            <template #default="{ row }">{{ row.area ?? '—' }}</template>
          </el-table-column>
          <el-table-column v-if="!isLocked(ex)" :label="$t('experiments.table.actions')" width="130">
            <template #default="{ row }">
              <el-button size="small" @click="openPlot(ex.id, row.id)">{{ $t('experiments.action.edit') }}</el-button>
              <el-button size="small" type="danger" plain @click="removePlot(row)">{{ $t('experiments.action.delete') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 观测记录 -->
      <div class="sec">
        <div class="sec-title">
          {{ $t('experiments.sec.obsTitle', { n: obsOf(ex.id).length }) }}
          <el-button v-if="!isLocked(ex)" size="small" type="primary" style="margin-left:8px" @click="openObs(ex)">{{ $t('experiments.sec.obsAddBtn') }}</el-button>
          <el-button v-if="!isLocked(ex)" size="small" type="primary" plain @click="openBatchObs(ex)">{{ $t('experiments.sec.batchBtn') }}</el-button>
          <el-button size="small" @click="exportObs(ex)">{{ $t('experiments.sec.obsExportBtn') }}</el-button>
          <el-button size="small" @click="exportExperiment(ex)">{{ $t('experiments.sec.fullExportBtn') }}</el-button>
        </div>
        <div v-if="isMobile && obsOf(ex.id).length" class="m-card-list">
          <MobileCard v-for="row in [...obsOf(ex.id)].sort((a, b) => String(b.date).localeCompare(String(a.date))).slice(0, 8)"
                      :key="row.id" :title="row.date" :subtitle="plotById(row.plot_id)?.code || '?'">
            <dl>
              <div>
                <dt>{{ $t('experiments.table.metric') }}</dt>
                <dd>{{ row.metric || '—' }}</dd>
              </div>
              <div>
                <dt>{{ $t('experiments.table.value') }}</dt>
                <dd>{{ row.value }} {{ row.unit || '' }}</dd>
              </div>
              <div v-if="row.note" class="m-card__wide">
                <dt>{{ $t('experiments.table.note') }}</dt>
                <dd>{{ row.note }}</dd>
              </div>
              <div v-if="obsPhotos(row.id).length" class="m-card__wide">
                <dt>{{ $t('experiments.table.photos') }}</dt>
                <dd><span class="media-tag" @click="openObsMedia(row)">📷{{ obsPhotos(row.id).length }}</span></dd>
              </div>
            </dl>
            <template v-if="!isLocked(ex)" #actions>
              <el-button @click="openObsEdit(ex, row)">{{ $t('experiments.action.edit') }}</el-button>
              <el-button type="danger" plain @click="delObs(row)">{{ $t('experiments.action.delete') }}</el-button>
            </template>
          </MobileCard>
        </div>
        <el-table v-else-if="obsOf(ex.id).length" :data="[...obsOf(ex.id)].sort((a, b) => String(b.date).localeCompare(String(a.date))).slice(0, 8)" size="small">
          <el-table-column prop="date" :label="$t('experiments.table.date')" width="100" />
          <el-table-column :label="$t('experiments.table.plot')" width="90">
            <template #default="{ row }">{{ plotById(row.plot_id)?.code || '?' }}</template>
          </el-table-column>
          <el-table-column prop="metric" :label="$t('experiments.table.metric')" width="110" />
          <el-table-column :label="$t('experiments.table.value')" width="110">
            <template #default="{ row }">{{ row.value }} {{ row.unit }}</template>
          </el-table-column>
          <el-table-column :label="$t('experiments.table.photos')" width="70">
            <template #default="{ row }">
              <span v-if="obsPhotos(row.id).length" class="media-tag" @click="openObsMedia(row)">📷{{ obsPhotos(row.id).length }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="note" :label="$t('experiments.table.note')" min-width="100" show-overflow-tooltip />
          <el-table-column v-if="!isLocked(ex)" :label="$t('experiments.table.actions')" width="120">
            <template #default="{ row }">
              <el-button size="small" @click="openObsEdit(ex, row)">{{ $t('experiments.action.edit') }}</el-button>
              <el-button size="small" type="danger" plain @click="delObs(row)">{{ $t('experiments.action.delete') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
        <div v-if="obsOf(ex.id).length > 8" class="exp-sub" style="margin-top:6px">{{ $t('experiments.sec.obsMore', { n: obsOf(ex.id).length }) }}</div>
      </div>

      <!-- 结果对比 -->
      <div class="sec">
        <div class="sec-title">
          {{ $t('experiments.sec.cmpTitle') }}
          <el-button size="small" style="margin-left:8px" @click="toggleSummary(ex)">
            {{ summaries[ex.id] ? $t('experiments.action.collapse') : $t('experiments.action.viewResult') }}
          </el-button>
        </div>
        <template v-if="summaries[ex.id]">
          <div class="summary-tools">
            <el-select v-model="cmpMode[ex.id]" size="small" style="width: 132px"
                       :placeholder="$t('experiments.cmp.modePh')" @change="refreshSummary(ex)">
              <el-option :label="$t('experiments.agg.auto')" value="auto" />
              <el-option :label="$t('experiments.agg.latest')" value="latest" />
              <el-option :label="$t('experiments.agg.sum')" value="sum" />
              <el-option :label="$t('experiments.agg.avg')" value="avg" />
            </el-select>
            <el-date-picker v-model="cmpRange[ex.id]" type="daterange" size="small"
                            value-format="YYYY-MM-DD" :range-separator="$t('experiments.cmp.rangeSep')"
                            :start-placeholder="$t('experiments.cmp.startPh')" :end-placeholder="$t('experiments.cmp.endPh')"
                            style="width: 240px" @change="refreshSummary(ex)" />
            <el-input-number v-model="cmpPrice[ex.id]" :min="0" :precision="2" size="small"
                             controls-position="right" style="width: 140px"
                             :placeholder="$t('experiments.cmp.pricePh')" @change="refreshSummary(ex)" />
            <span class="exp-sub">{{ $t('experiments.cmp.priceHint') }}</span>
          </div>
          <div v-if="!summaries[ex.id].metrics.length" class="exp-sub">{{ $t('experiments.cmp.noData') }}</div>
          <template v-else>
            <div style="margin:8px 0">
              <button v-for="m in summaries[ex.id].metrics" :key="m" class="cat-chip"
                      :class="{ on: cmpMetric[ex.id] === m }" @click="onPickMetric(ex, m)">{{ m }}</button>
            </div>
            <div v-if="summaries[ex.id].unit_warnings && Object.keys(summaries[ex.id].unit_warnings).length" class="unit-warn">
              {{ $t('experiments.cmp.unitWarnPrefix') }}<span v-for="(units, m) in summaries[ex.id].unit_warnings" :key="m">{{ $t('experiments.cmp.unitWarnItem', { metric: m, units: units.join(' / ') }) }}</span>{{ $t('experiments.cmp.unitWarnSuffix') }}
            </div>
            <div v-if="summaries[ex.id].control_warning" class="unit-warn">{{ $t('experiments.cmp.multiControlWarn') }}</div>
            <template v-if="cmpMetric[ex.id]">
              <div class="exp-sub" style="margin-bottom:8px">
                {{ $t('experiments.cmp.currentMetric', { metric: cmpMetric[ex.id], unit: metricMetaOf(ex, cmpMetric[ex.id]).unit || $t('experiments.cmp.noUnit') }) }}
                · {{ aggLabel(summaries[ex.id].metric_modes?.[cmpMetric[ex.id]]) }}
                {{ $t('experiments.cmp.dataRange', { from: summaries[ex.id].date_from || summaries[ex.id].dates[0] || '—', to: summaries[ex.id].date_to || summaries[ex.id].dates[summaries[ex.id].dates.length - 1] || '—' }) }}
              </div>
              <div v-for="t in summaries[ex.id].treatments" :key="t.id" style="margin-bottom:10px">
                <div style="display:flex;align-items:center;gap:8px;font-size:13px">
                  <span style="min-width:130px">{{ t.name }}</span>
                  <div style="flex:1;background:#eef0ef;border-radius:4px;height:18px;overflow:hidden">
                    <div class="bar-fill" :class="t.is_control ? 'is-ctrl' : 'is-exp'"
                         :style="{ width: cmpWidth(summaries[ex.id], cmpMetric[ex.id], t.id) }"></div>
                  </div>
                  <b style="min-width:70px;text-align:right">
                    {{ t.by_metric[cmpMetric[ex.id]] ? t.by_metric[cmpMetric[ex.id]].mean : '—' }}
                  </b>
                  <span v-if="improvementVal(ex, t) !== undefined" class="badge"
                        :class="improvementGood(ex, t) ? 'ok' : 'warn'">
                    {{ improvementText(ex, t) }}
                  </span>
                  <span v-if="t.significance && t.significance[cmpMetric[ex.id]]"
                        class="badge" :class="t.significance[cmpMetric[ex.id]].significant ? 'ok' : ''">
                    {{ t.significance[cmpMetric[ex.id]].significant ? $t('experiments.cmp.sigYes') : $t('experiments.cmp.sigNo') }}
                    p={{ t.significance[cmpMetric[ex.id]].p }}
                  </span>
                  <span v-if="t.is_control" class="badge" style="background:var(--red-soft);color:var(--red)">{{ $t('experiments.cmp.baseline') }}</span>
                </div>
                <div class="exp-sub" style="margin-left:138px">
                  {{ $t('experiments.cmp.plotsPrefix', { values: t.by_metric[cmpMetric[ex.id]] ? t.by_metric[cmpMetric[ex.id]].values.join('、') : '—' }) }}
                  <template v-if="t.by_metric[cmpMetric[ex.id]]">
                    {{ $t('experiments.cmp.sampleInfo', { n: t.by_metric[cmpMetric[ex.id]].n, total: t.plot_count }) }}
                  </template>
                  <template v-if="t.by_metric[cmpMetric[ex.id]] && t.by_metric[cmpMetric[ex.id]].n > 1">
                    （±{{ t.by_metric[cmpMetric[ex.id]].std }}
                    · CV {{ t.by_metric[cmpMetric[ex.id]].cv ?? '—' }}%
                    · {{ t.by_metric[cmpMetric[ex.id]].min ?? '—' }}~{{ t.by_metric[cmpMetric[ex.id]].max ?? '—' }}）
                  </template>
                </div>
                <div v-if="t.by_metric[cmpMetric[ex.id]] && t.by_metric[cmpMetric[ex.id]].n === 1" class="exp-sub" style="margin-left:138px;color:#b45309">
                  {{ $t('experiments.cmp.onePlotWarn') }}
                </div>
                <div v-if="t.input_cost_per_mu != null" class="exp-sub" style="margin-left:138px">
                  {{ $t('experiments.cmp.extraCostPerMu', { amount: fmtMoney(t.input_cost_per_mu), perPlot: t.input_cost_per_plot, area: t.area_m2 }) }}
                </div>
                <div v-if="t.economics && t.economics.yield_per_mu != null" class="exp-sub" style="margin-left:138px;color:var(--primary-dark)">
                  {{ $t('experiments.cmp.yieldCost', { yield: t.economics.yield_per_mu, cost: fmtMoney(t.economics.cost_per_mu) }) }}
                  <template v-if="t.economics.revenue_per_mu != null">{{ $t('experiments.cmp.revenueNet', { revenue: fmtMoney(t.economics.revenue_per_mu), net: fmtMoney(t.economics.net_per_mu) }) }}</template>
                  <template v-if="t.economics.vs_control && t.economics.vs_control.net_diff_per_mu != null">
                    {{ $t('experiments.cmp.vsControl', { diff: fmtMoney(t.economics.vs_control.net_diff_per_mu) }) }}
                  </template>
                </div>
              </div>
              <div class="exp-sub">
                {{ $t('experiments.cmp.modeNote', { mode: aggLabel(summaries[ex.id].mode) }) }}
              </div>
            </template>
          </template>
        </template>
      </div>
    </div>

    <!-- 回收站 -->
    <div v-if="deletedExperiments.length" class="card recycle-card">
      <div class="sec-title" style="border:none;padding:0;margin:0">
        {{ $t('experiments.recycle.title', { n: deletedExperiments.length }) }}
        <el-button size="small" style="margin-left:8px" @click="showRecycle = !showRecycle">{{ showRecycle ? $t('experiments.action.collapse') : $t('experiments.action.expand') }}</el-button>
      </div>
      <div v-if="showRecycle" style="margin-top:10px">
        <div v-for="ex in deletedExperiments" :key="ex.id" class="recycle-row">
          <div>
            <b>{{ ex.name }}</b>
            <span class="exp-sub">{{ $t('experiments.recycle.deletedAt', { date: ex.deleted_at }) }}</span>
          </div>
          <div class="exp-ops">
            <el-button size="small" type="primary" plain @click="restoreExperiment(ex)">{{ $t('experiments.recycle.restoreBtn') }}</el-button>
            <el-button size="small" type="danger" plain @click="deletePermanent(ex)">{{ $t('experiments.recycle.hardDeleteBtn') }}</el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 试验 / 处理组 / 小区 / 观测 弹窗 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="540px">
      <!-- 试验 -->
      <div v-if="dialogKind === 'exp'" class="form-grid">
        <div class="field full"><label>{{ $t('experiments.dlg.exp.nameLabel') }}</label><el-input v-model="form.name" :placeholder="$t('experiments.dlg.exp.namePh')" /></div>
        <div class="field full"><label>{{ $t('experiments.dlg.exp.purposeLabel') }}</label><el-input v-model="form.purpose" :placeholder="$t('experiments.dlg.exp.purposePh')" /></div>
        <div class="field full"><label>{{ $t('experiments.dlg.exp.hypothesisLabel') }}</label><el-input v-model="form.hypothesis" type="textarea" :rows="2" :placeholder="$t('experiments.dlg.exp.hypothesisPh')" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.exp.batchLabel') }}</label>
          <el-select v-model="form.batch_id" clearable style="width:100%">
            <el-option :label="$t('experiments.dlg.exp.noBatch')" value="" />
            <el-option v-for="b in batchStore.batches" :key="b.id" :value="b.id" :label="b.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.dlg.exp.designLabel') }}</label>
          <el-select v-model="form.design" style="width:100%">
            <el-option v-for="d in DESIGN_TYPES" :key="d" :value="d" :label="d" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.dlg.exp.statusLabel') }}</label>
          <el-select v-model="form.status" style="width:100%">
            <el-option v-for="s in EXP_STATUS" :key="s" :value="s" :label="s" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.dlg.exp.startLabel') }}</label><el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.exp.endLabel') }}</label><el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
        <div class="field full"><label>{{ $t('experiments.dlg.exp.conclusionLabel') }}</label><el-input v-model="form.conclusion" type="textarea" :rows="2" :placeholder="$t('experiments.dlg.exp.conclusionPh')" /></div>
        <div class="field full"><label>{{ $t('experiments.dlg.exp.noteLabel') }}</label><el-input v-model="form.note" /></div>
      </div>
      <!-- 处理组 -->
      <div v-else-if="dialogKind === 'trt'" class="form-grid">
        <div class="field"><label>{{ $t('experiments.dlg.trt.nameLabel') }}</label><el-input v-model="form.name" :placeholder="$t('experiments.dlg.trt.namePh')" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.trt.typeLabel') }}</label>
          <el-select v-model="form.is_control" style="width:100%">
            <el-option :label="$t('experiments.tag.experiment')" value="0" />
            <el-option :label="$t('experiments.tag.control')" value="1" />
          </el-select>
        </div>
        <div class="field full"><label>{{ $t('experiments.dlg.trt.descLabel') }}</label><el-input v-model="form.desc" :placeholder="$t('experiments.dlg.trt.descPh')" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.trt.repsLabel') }}</label><el-input-number v-model="form.reps" :min="1" :step="1" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.trt.costLabel') }}</label><el-input-number v-model="form.input_cost" :min="0" :precision="2" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.trt.noteLabel') }}</label><el-input v-model="form.note" /></div>
      </div>
      <!-- 小区 -->
      <div v-else-if="dialogKind === 'plot'" class="form-grid">
        <div class="field"><label>{{ $t('experiments.dlg.plot.treatmentLabel') }}</label>
          <el-select v-model="form.treatment_id" style="width:100%">
            <el-option v-for="t in trtsOf(curPlotExpId)" :key="t.id" :value="t.id" :label="t.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.dlg.plot.codeLabel') }}</label><el-input v-model="form.code" :placeholder="$t('experiments.dlg.plot.codePh')" /></div>
        <div class="field full"><label>{{ $t('experiments.dlg.plot.locationLabel') }}</label><el-input v-model="form.location" :placeholder="$t('experiments.dlg.plot.locationPh')" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.plot.blockLabel') }}</label><el-input-number v-model="form.block" :min="1" :step="1" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.plot.plantsLabel') }}</label><el-input-number v-model="form.plants" :min="0" :step="1" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.plot.areaLabel') }}</label><el-input-number v-model="form.area" :min="0" :step="0.1" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.plot.noteLabel') }}</label><el-input v-model="form.note" /></div>
      </div>
      <!-- 观测 -->
      <div v-else class="form-grid">
        <div class="field"><label>{{ $t('experiments.dlg.obs.dateLabel') }}</label><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.obs.plotLabel') }}</label>
          <el-select v-model="form.plot_id" style="width:100%">
            <el-option v-for="p in plotsOf(curPlotExpId)" :key="p.id" :value="p.id"
                       :label="$t('experiments.dlg.obs.plotOption', { code: p.code, trt: trtName(p.treatment_id) })" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.dlg.obs.metricLabel') }}</label>
          <el-select v-model="form.metric" filterable allow-create default-first-option style="width:100%" @change="onMetricChange">
            <el-option v-for="m in metricDefs" :key="m.name" :value="m.name" :label="m.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.dlg.obs.unitLabel') }}</label><el-input v-model="form.unit" :disabled="metricIsPreset" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.obs.valueLabel') }}</label><el-input-number v-model="form.value" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('experiments.dlg.obs.noteLabel') }}</label><el-input v-model="form.note" /></div>
        <div class="field full">
          <el-button size="small" @click="obsFileInput.click()">{{ $t('experiments.dlg.obs.addPhotoBtn') }}</el-button>
          <input ref="obsFileInput" type="file" accept="image/*" multiple style="display:none" @change="onObsFilesPicked">
          <span v-if="obsFiles.length" class="exp-sub" style="margin-left:8px">{{ $t('experiments.dlg.obs.pickedPhotos', { n: obsFiles.length }) }}</span>
        </div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('experiments.actions.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ $t('experiments.actions.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 批量录入观测 -->
    <el-dialog v-model="batchObsVisible" :title="$t('experiments.batchDlg.title')" width="640px">
      <div class="form-grid">
        <div class="field"><label>{{ $t('experiments.batchDlg.dateLabel') }}</label><el-date-picker v-model="batchObsForm.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" /></div>
        <div class="field"><label>{{ $t('experiments.batchDlg.metricLabel') }}</label>
          <el-select v-model="batchObsForm.metric" filterable allow-create default-first-option style="width:100%" @change="onBatchMetricChange">
            <el-option v-for="m in metricDefs" :key="m.name" :value="m.name" :label="m.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.batchDlg.unitLabel') }}</label><el-input v-model="batchObsForm.unit" :disabled="batchMetricIsPreset" /></div>
        <div class="field"><label>{{ $t('experiments.batchDlg.noteLabel') }}</label><el-input v-model="batchObsForm.note" /></div>
      </div>
      <div v-if="isMobile" class="m-card-list" style="margin-top:12px">
        <MobileCard v-for="row in plotsOf(batchObsExpId)" :key="row.id" :title="row.code"
                    :subtitle="trtName(row.treatment_id)">
          <dl>
            <div class="m-card__wide">
              <dt>{{ $t('experiments.table.value') }}</dt>
              <dd><el-input-number v-model="batchObsValues[row.id]" :controls="false" style="width:100%" /></dd>
            </div>
          </dl>
        </MobileCard>
        <div v-if="!plotsOf(batchObsExpId).length" class="empty">{{ $t('experiments.batchDlg.noPlots') }}</div>
      </div>
      <div v-else class="table-wrap" style="margin-top:12px">
        <el-table :data="plotsOf(batchObsExpId)" size="small" max-height="360">
          <el-table-column prop="code" :label="$t('experiments.table.plot')" width="90" />
          <el-table-column :label="$t('experiments.table.treatment')" min-width="130">
            <template #default="{ row }">{{ trtName(row.treatment_id) }}</template>
          </el-table-column>
          <el-table-column :label="$t('experiments.table.value')" width="180">
            <template #default="{ row }">
              <el-input-number v-model="batchObsValues[row.id]" :controls="false" style="width:100%" />
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div class="exp-sub" style="margin-top:8px">{{ $t('experiments.batchDlg.hint') }}</div>
      <template #footer>
        <el-button @click="batchObsVisible = false">{{ $t('experiments.actions.cancel') }}</el-button>
        <el-button type="primary" @click="saveBatchObs">{{ $t('experiments.actions.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 批量生成小区 -->
    <el-dialog v-model="genVisible" :title="$t('experiments.genDlg.title')" width="460px">
      <div class="form-grid">
        <div class="field full"><label>{{ $t('experiments.genDlg.treatmentLabel') }}</label>
          <el-select v-model="genForm.treatment_id" style="width:100%">
            <el-option v-for="t in trtsOf(genForm.experiment_id)" :key="t.id" :value="t.id" :label="t.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('experiments.genDlg.prefixLabel') }}</label><el-input v-model="genForm.prefix" :placeholder="$t('experiments.genDlg.prefixPh')" /></div>
        <div class="field"><label>{{ $t('experiments.genDlg.countLabel') }}</label><el-input-number v-model="genForm.count" :min="1" :max="20" :step="1" style="width:100%" /></div>
        <div class="field full">
          <div class="exp-sub">{{ $t('experiments.genDlg.hint', { prefix: genForm.prefix, count: genForm.count }) }}</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="genVisible = false">{{ $t('experiments.actions.cancel') }}</el-button>
        <el-button type="primary" @click="saveGenPlots">{{ $t('experiments.action.generate') }}</el-button>
      </template>
    </el-dialog>

    <!-- 观测照片 -->
    <el-dialog v-model="obsMediaVisible" :title="$t('experiments.sec.obsMediaTitle')" width="560px">
      <div class="media-grid">
        <div v-for="m in obsMediaList" :key="m.id" class="media-item">
          <div class="media-thumb"><img :src="mediaUrl(m.path)"></div>
          <div class="media-meta"><span>{{ m.date }}</span></div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.exp-head { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px; }
.exp-name { font-size: 16px; font-weight: 700; display: flex; align-items: center; gap: 8px; }
.exp-line { font-size: 13px; color: var(--muted); margin-top: 4px; }
.exp-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
.exp-ops { display: flex; gap: 6px; flex-wrap: wrap; }
.trt-row {
  display: flex; justify-content: space-between; align-items: center; gap: 8px;
  padding: 8px 12px; border: 1px solid var(--line); border-radius: 8px;
  margin-top: 6px; flex-wrap: wrap;
}
.sec { margin-top: 14px; padding-top: 10px; border-top: 1px dashed var(--line); }
.sec-title { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; font-size: 13px; font-weight: 600; }
.bar-fill { height: 100%; border-radius: 4px; }
.bar-fill.is-ctrl { background: #dc2626; }
.bar-fill.is-exp { background: #16a34a; }
.unit-warn { font-size: 12px; color: var(--red); background: var(--red-soft); border-radius: 6px; padding: 6px 10px; margin-bottom: 8px; }
.media-tag {
  display: inline-flex; align-items: center; padding: 1px 8px; border-radius: 12px;
  background: var(--primary-soft); color: var(--primary-dark); font-size: 12px;
  cursor: pointer; margin-left: 6px;
}
.media-tag:hover { opacity: .8; }
.media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 10px; }
.media-item { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
.media-thumb { height: 100px; background: var(--bg); overflow: hidden; }
.media-thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.media-meta { display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; font-size: 11px; color: var(--muted); }
.lock-line { color: #b45309; background: #fffbeb; border-radius: 6px; padding: 4px 8px; display: inline-block; }
.summary-tools { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin: 8px 0; }
.recycle-card { border-color: #d1d5db; background: #fafafa; }
.recycle-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 8px 0; border-bottom: 1px dashed var(--line); flex-wrap: wrap; }
.recycle-row:last-child { border-bottom: none; }
@media (max-width: 760px) {
  .exp-ops { width: 100%; }
  .summary-tools { align-items: stretch; }
  .summary-tools > * { width: 100% !important; }
}
</style>
