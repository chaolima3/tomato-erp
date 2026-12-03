<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useUiStore } from '../stores/ui'
import { useI18n } from 'vue-i18n'
import { enumLabel } from '../i18n'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

const { t } = useI18n()
const auth = useAuthStore()
const isMobile = useIsMobile()
const ui = useUiStore()
const lib = ref(null)
const lines = ref([])
const crosses = ref([])
const selections = ref([])
const goals = ref([])
const loading = ref(false)
const tab = ref('lines')

const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(auth.activeFarm?.role || ''))

/* ---------------- 种质材料 ---------------- */
const linePage = ref(false)
const lineSaving = ref(false)
const lineForm = ref({})
const roleOptions = computed(() => lib.value?.roles || [])
const genOptions = computed(() => lib.value?.generations || [])
const bcGens = computed(() => lib.value?.bc_generations || [])
const defaults = computed(() => lib.value?.defaults || {})
const qualTraits = computed(() => lib.value?.qualitative || [])
const quantTraits = computed(() => lib.value?.quantitative || [])

const traitGroups = computed(() => {
  const g = {}
  qualTraits.value.forEach(tr => { (g[tr.category] = g[tr.category] || []).push(tr) })
  return Object.entries(g).map(([name, list]) => ({ name, list }))
})

function emptyLine() {
  return { id: '', name: '', code: '', role: '亲本', generation: 'P',
           genotype: {}, quant: {}, parents: {}, note: '' }
}

function openLineCreate() {
  lineForm.value = emptyLine()
  linePage.value = true
}

function openLineEdit(l) {
  lineForm.value = {
    id: l.id, name: l.name, code: l.code || '', role: l.role || '亲本',
    generation: l.generation || 'P',
    genotype: JSON.parse(JSON.stringify(l.genotype || {})),
    quant: { ...(l.quant || {}) },
    parents: { ...(l.parents || {}) },
    note: l.note || ''
  }
  linePage.value = true
}

const GENO_OPTS = [
  { key: 'AA', label: 'AA 显性纯合' },
  { key: 'Aa', label: 'Aa 杂合' },
  { key: 'aa', label: 'aa 隐性纯合' }
]

function setGeno(traitKey, locus, value) {
  const g = { ...(lineForm.value.genotype) }
  const cur = { ...(g[traitKey] || {}) }
  if (cur[locus] === value) delete cur[locus]
  else cur[locus] = value
  if (Object.keys(cur).length) g[traitKey] = cur
  else delete g[traitKey]
  lineForm.value.genotype = g
}
function genoOf(traitKey, locus) {
  return lineForm.value.genotype?.[traitKey]?.[locus] || ''
}
function filledCount(trait) {
  const g = lineForm.value.genotype?.[trait.key] || {}
  return trait.loci.filter(l => g[l.symbol]).length
}
// 分组折叠标题上的进度徽标
function groupLoci(g) { return g.list.reduce((s, tr) => s + tr.loci.length, 0) }
function groupFilled(g) { return g.list.reduce((s, tr) => s + filledCount(tr), 0) }
const partialTraits = computed(() => qualTraits.value.filter(tr => {
  const n = filledCount(tr)
  return n > 0 && n < tr.loci.length
}))

async function saveLine() {
  const f = lineForm.value
  if (!f.name.trim()) { ElMessage.warning(t('breed.msg.name_required')); return }
  if (lineSaving.value) return
  lineSaving.value = true
  try {
    const payload = {
      name: f.name.trim(), code: (f.code || '').trim(), role: f.role,
      generation: f.generation, genotype: f.genotype, quant: f.quant,
      parents: f.parents || {}, note: (f.note || '').trim()
    }
    if (f.id) await client.put('/breeding/lines/' + f.id, payload)
    else await client.post('/breeding/lines', payload)
    linePage.value = false
    await loadLines()
    await loadCrosses()
    ElMessage.success(t('breed.msg.saved'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('breed.msg.save_failed'))
  } finally { lineSaving.value = false }
}

async function removeLine(l) {
  if (!(await confirmAction(t('breed.msg.line_delete_confirm', { name: l.name }), t('breed.msg.line_delete_title'), { type: 'warning' }))) return
  await client.delete('/breeding/lines/' + l.id)
  await loadLines()
  await loadCrosses()
  ElMessage.success(t('breed.msg.deleted'))
}

/* ---------------- MAS CSV 导入 ---------------- */
const importVisible = ref(false)
const importText = ref('')
const importCreate = ref(false)
const importResult = ref(null)
const importBusy = ref(false)
const importFileRef = ref(null)

const importStats = computed(() => ({
  lines: importText.value.split('\n').filter(s => s.trim()).length,
  chars: importText.value.length,
}))

function openImport() {
  importText.value = 'line,trait,locus,genotype\n'
  importCreate.value = false
  importResult.value = null
  importVisible.value = true
}

/* 需求 2026-11-30：支持上传 CSV 文件（只读取内容进编辑器，不修改本地文件）、
   复制编辑内容、清空。Excel 里复制单元格区域粘贴进来（制表符分隔）也能正确解析。 */
function pickCsv() { importFileRef.value?.click() }

async function onCsvFile(ev) {
  const f = ev.target.files?.[0]
  if (!f) return
  if (f.size > 1024 * 1024) {
    ElMessage.warning(t('breed.msg.file_too_large'))
    ev.target.value = ''
    return
  }
  try {
    const text = await f.text()
    importText.value = text
    importResult.value = null
    const n = text.split('\n').filter(s => s.trim()).length
    ElMessage.success(t('breed.msg.file_loaded', { name: f.name, n }))
  } catch {
    ElMessage.error(t('breed.msg.file_read_failed'))
  } finally {
    ev.target.value = ''   // 清掉选中状态，允许再次选同一个文件
  }
}

function copyImportText() {
  const text = importText.value
  if (!text.trim()) { ElMessage.warning(t('breed.msg.empty_content')); return }
  if (navigator.clipboard?.writeText) {
    navigator.clipboard.writeText(text)
      .then(() => ElMessage.success(t('breed.msg.copied')))
      .catch(() => fallbackCopy(text))
  } else {
    fallbackCopy(text)
  }
}

function fallbackCopy(t) {
  const ta = document.createElement('textarea')
  ta.value = t
  ta.style.position = 'fixed'
  ta.style.opacity = '0'
  document.body.appendChild(ta)
  ta.select()
  try {
    // 需求 2026-12-01 L7：execCommand 失败时通常返回 false 而不抛异常，
    // 不检查返回值会让用户看到「已复制」但剪贴板实际未更新
    const ok = document.execCommand('copy')
    if (ok) ElMessage.success(t('breed.msg.copied'))
    else ElMessage.error(t('breed.msg.copy_failed'))
  } catch {
    ElMessage.error(t('breed.msg.copy_failed'))
  }
  document.body.removeChild(ta)
}

function clearImportText() {
  importText.value = ''
  importResult.value = null
}

async function runImport() {
  if (!importText.value.trim()) { ElMessage.warning(t('breed.msg.csv_required')); return }
  importBusy.value = true
  try {
    const r = await client.post('/breeding/lines/import',
      { csv: importText.value, create_missing: importCreate.value })
    importResult.value = r.data
    await loadLines()
    ElMessage.success(t('breed.msg.import_done', { updated: r.data.updated, created: r.data.created }))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('breed.msg.import_failed'))
  } finally { importBusy.value = false }
}

/* ---------------- 杂交设计 ---------------- */
const design = ref({
  p1_id: '', p2_id: '', generation: 'F2', recurrent: 'p1',
  targets: {}, quantTargets: {}, weights: {},
  keep_plants: 5, germination: 0.9, establishment: 0.95, assay_reliability: 0.9
})
const predicting = ref(false)
const prediction = ref(null)
const predictError = ref('')
const targetPick = ref({})   // {traitKey: [表型...]}
const suppressReset = ref(false)

const lineById = id => lines.value.find(l => l.id === id) || null

function bothHave(tr) {
  const p1 = lineById(design.value.p1_id)
  const p2 = lineById(design.value.p2_id)
  if (!p1 || !p2) return false
  return tr.loci.every(l => p1.genotype?.[tr.key]?.[l.symbol] && p2.genotype?.[tr.key]?.[l.symbol])
}
function eitherHas(tr) {
  const p1 = lineById(design.value.p1_id)
  const p2 = lineById(design.value.p2_id)
  if (!p1 || !p2) return false
  return tr.loci.some(l => p1.genotype?.[tr.key]?.[l.symbol] || p2.genotype?.[tr.key]?.[l.symbol])
}

const designTraits = computed(() => {
  if (!lib.value) return []
  if (!design.value.p1_id || !design.value.p2_id) return []
  return qualTraits.value.filter(bothHave)
})
const partialDesignTraits = computed(() => {
  if (!lib.value) return []
  if (!design.value.p1_id || !design.value.p2_id) return []
  return qualTraits.value.filter(tr => !bothHave(tr) && eitherHas(tr))
})
function filledCountOf(tr) {
  const p1 = lineById(design.value.p1_id)
  const p2 = lineById(design.value.p2_id)
  const n = tr.loci.filter(l => p1?.genotype?.[tr.key]?.[l.symbol] && p2?.genotype?.[tr.key]?.[l.symbol]).length
  return t('breed.design.loci_progress', { n, total: tr.loci.length })
}
const designQuant = computed(() => {
  if (!design.value.p1_id || !design.value.p2_id) return []
  const p1 = lineById(design.value.p1_id), p2 = lineById(design.value.p2_id)
  return quantTraits.value.filter(q => p1?.quant?.[q.key] != null || p2?.quant?.[q.key] != null)
})

function phenotypesOf(tr) {
  const fav = tr.favorable || []
  const rest = (tr.all_phenotypes || []).filter(p => !fav.includes(p))
  return [...fav.map(p => ({ name: p, fav: true })), ...rest.map(p => ({ name: p, fav: false }))]
}

const targetCount = computed(() => Object.values(targetPick.value).filter(a => a?.length).length
  + Object.keys(design.value.quantTargets).filter(k => design.value.quantTargets[k]?.on).length)

function toggleTarget(trait, phenotype) {
  const cur = targetPick.value[trait.key] || []
  const next = cur.includes(phenotype) ? cur.filter(x => x !== phenotype) : [...cur, phenotype]
  targetPick.value = { ...targetPick.value, [trait.key]: next }
}

function toggleQuantTarget(q) {
  const cur = { ...design.value.quantTargets }
  if (cur[q.key]?.on) delete cur[q.key]
  else cur[q.key] = { on: true, rate: 10 }
  design.value.quantTargets = cur
}

function buildTargets() {
  const out = {}
  Object.entries(targetPick.value).forEach(([k, v]) => { if (v?.length) out[k] = v })
  Object.entries(design.value.quantTargets).forEach(([k, v]) => {
    if (v?.on) out[k] = { f2_rate: Math.max(0, Math.min(100, Number(v.rate) || 0)) / 100 }
  })
  return out
}

async function runPredict() {
  const d = design.value
  if (!d.p1_id || !d.p2_id) { ElMessage.warning(t('breed.msg.select_parents')); return }
  if (d.p1_id === d.p2_id) { ElMessage.warning(t('breed.msg.same_parent')); return }
  predicting.value = true
  predictError.value = ''
  try {
    const r = await client.post('/breeding/predict', {
      p1_id: d.p1_id, p2_id: d.p2_id, generation: d.generation,
      recurrent: d.recurrent,
      targets: buildTargets(), weights: d.weights,
      keep_plants: d.keep_plants, germination: d.germination,
      establishment: d.establishment, assay_reliability: d.assay_reliability
    })
    prediction.value = r.data
  } catch (e) {
    predictError.value = e.response?.data?.detail || t('breed.msg.predict_failed')
    prediction.value = null
  } finally { predicting.value = false }
}

watch(() => [design.value.p1_id, design.value.p2_id, design.value.generation,
             design.value.recurrent, design.value.keep_plants,
             design.value.germination, design.value.establishment,
             design.value.assay_reliability], () => {
  if (suppressReset.value) return
  prediction.value = null
  targetPick.value = {}
  design.value.quantTargets = {}
})
watch([targetPick, () => design.value.quantTargets], () => {
  if (suppressReset.value) return
  if (prediction.value) prediction.value = null
}, { deep: true })

const saveVisible = ref(false)
const crossName = ref('')
const crossNote = ref('')
function openSave() {
  if (!prediction.value) { ElMessage.warning(t('breed.msg.predict_first')); return }
  const p1 = lineById(design.value.p1_id), p2 = lineById(design.value.p2_id)
  crossName.value = `${p1?.name || 'P1'} × ${p2?.name || 'P2'}`
  crossNote.value = ''
  saveVisible.value = true
}
async function saveCross() {
  if (!crossName.value.trim()) { ElMessage.warning(t('breed.msg.cross_name_required')); return }
  try {
    await client.post('/breeding/crosses', {
      name: crossName.value.trim(), p1_id: design.value.p1_id, p2_id: design.value.p2_id,
      generation: design.value.generation, targets: buildTargets(),
      result: prediction.value, note: crossNote.value.trim()
    })
    saveVisible.value = false
    await loadCrosses()
    ElMessage.success(t('breed.msg.cross_saved'))
  } catch (e) { ElMessage.error(e.response?.data?.detail || t('breed.msg.save_failed')) }
}

async function removeCross(c) {
  if (!(await confirmAction(t('breed.msg.cross_delete_confirm', { name: c.name }), t('breed.msg.cross_delete_title'), { type: 'warning' }))) return
  await client.delete('/breeding/crosses/' + c.id)
  await loadCrosses()
  ElMessage.success(t('breed.msg.deleted'))
}

async function rerunCross(c) {
  c._busy = true
  try {
    const r = await client.post(`/breeding/crosses/${c.id}/rerun`, {})
    Object.assign(c, r.data)
    ElMessage.success(t('breed.msg.rerun_done'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('breed.msg.rerun_failed'))
  } finally { c._busy = false }
}

async function promoteCross(c) {
  if (!(await confirmAction(
    t('breed.msg.promote_confirm', { name: c.name }),
    t('breed.msg.promote_title'), { type: 'info' }))) return
  try {
    const r = await client.post(`/breeding/crosses/${c.id}/to-experiment`,
      { reps: 3, area: 10 })
    ElMessage.success(r.data.note || t('breed.msg.promoted'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('breed.msg.promote_failed'))
  }
}

let resetGuard = null
function loadCrossIntoDesign(c) {
  suppressReset.value = true
  design.value = {
    p1_id: c.p1_id, p2_id: c.p2_id, generation: c.generation,
    recurrent: c.result?.recurrent || 'p1',
    targets: {}, quantTargets: {}, weights: {},
    keep_plants: c.result?.counts?.keep_plants || 5,
    germination: defaults.value.germination || 0.9,
    establishment: defaults.value.establishment || 0.95,
    assay_reliability: defaults.value.assay_reliability || 0.9
  }
  const tp = {}
  const q = {}
  Object.entries(c.targets || {}).forEach(([k, v]) => {
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      q[k] = { on: true, rate: Math.round((v.f2_rate ?? 0) * 1000) / 10 }
    } else {
      tp[k] = Array.isArray(v) ? v : [v]
    }
  })
  targetPick.value = tp
  design.value.quantTargets = q
  prediction.value = c.result || null
  tab.value = 'design'
  clearTimeout(resetGuard)
  resetGuard = setTimeout(() => { suppressReset.value = false }, 0)
}

/* ---------------- 育种目标模板 ---------------- */
const goalVisible = ref(false)
const goalName = ref('')
async function openGoal() {
  if (!targetCount.value) { ElMessage.warning(t('breed.msg.goals_first')); return }
  goalName.value = ''
  goalVisible.value = true
}
async function saveGoal() {
  if (!goalName.value.trim()) { ElMessage.warning(t('breed.msg.goal_name_required')); return }
  try {
    await client.post('/breeding/goals', {
      name: goalName.value.trim(), targets: buildTargets(), weights: design.value.weights
    })
    goalVisible.value = false
    await loadGoals()
    ElMessage.success(t('breed.msg.goal_saved'))
  } catch (e) { ElMessage.error(e.response?.data?.detail || t('breed.msg.save_failed')) }
}
function applyGoal(g) {
  const tp = {}
  const q = {}
  Object.entries(g.targets || {}).forEach(([k, v]) => {
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      q[k] = { on: true, rate: Math.round((v.f2_rate ?? 0) * 1000) / 10 }
    } else {
      tp[k] = Array.isArray(v) ? v : [v]
    }
  })
  targetPick.value = tp
  design.value.quantTargets = q
  design.value.weights = { ...(g.weights || {}) }
  prediction.value = null
  ElMessage.success(t('breed.msg.goal_applied', { name: g.name }))
}
async function removeGoal(g) {
  if (!(await confirmAction(t('breed.msg.goal_delete_confirm', { name: g.name }), t('breed.msg.goal_delete_title'), { type: 'warning' }))) return
  await client.delete('/breeding/goals/' + g.id)
  await loadGoals()
}

/* ---------------- 选择记录 ---------------- */
const selVisible = ref(false)
const selForm = ref({})
function openSelection(crossId) {
  selForm.value = {
    cross_id: crossId || '', year: String(new Date().getFullYear()),
    generation: '', family_no: '', plant_no: '', selected: true,
    reason: '', marker_result: ''
  }
  selVisible.value = true
}
async function saveSelection() {
  const f = selForm.value
  if (!f.cross_id) { ElMessage.warning(t('breed.msg.cross_required')); return }
  try {
    await client.post('/breeding/selections', f)
    selVisible.value = false
    await loadSelections()
    ElMessage.success(t('breed.msg.selection_saved'))
  } catch (e) { ElMessage.error(e.response?.data?.detail || t('breed.msg.save_failed')) }
}
async function toggleSelection(s) {
  await client.put('/breeding/selections/' + s.id, { selected: s.selected ? 0 : 1 })
  await loadSelections()
}
async function removeSelection(s) {
  if (!(await confirmAction(t('breed.msg.selection_delete_confirm'), t('breed.msg.selection_delete_title'), { type: 'warning' }))) return
  await client.delete('/breeding/selections/' + s.id)
  await loadSelections()
}

/* ---------------- 载入 ---------------- */
async function loadLines() {
  const r = await client.get('/breeding/lines')
  lines.value = r.data
}
async function loadCrosses() {
  const r = await client.get('/breeding/crosses')
  crosses.value = r.data
}
async function loadSelections() {
  const r = await client.get('/breeding/selections')
  selections.value = r.data
}
async function loadGoals() {
  const r = await client.get('/breeding/goals')
  goals.value = r.data
}
async function loadAll() {
  loading.value = true
  try {
    const [l, li, c, s, g] = await Promise.all([
      client.get('/breeding/traits'), client.get('/breeding/lines'),
      client.get('/breeding/crosses'), client.get('/breeding/selections'),
      client.get('/breeding/goals')
    ])
    lib.value = l.data
    lines.value = li.data
    crosses.value = c.data
    selections.value = s.data
    goals.value = g.data
    design.value.keep_plants = l.data.defaults?.keep_plants || 5
    design.value.germination = l.data.defaults?.germination ?? 0.9
    design.value.establishment = l.data.defaults?.establishment ?? 0.95
    design.value.assay_reliability = l.data.defaults?.assay_reliability ?? 0.9
  } finally { loading.value = false }
}

const riskColor = p => p >= 0.5 ? 'ok' : p >= 0.1 ? 'mid' : p >= 0.01 ? 'low' : 'bad'
const fmtPct = p => p == null ? '—' : (p * 100).toFixed(p < 0.01 ? 3 : 1) + '%'
const num = v => v == null ? '—' : v
const crossNameOf = id => crosses.value.find(c => c.id === id)?.name || '—'

onMounted(async () => {
  if (canWrite.value) ui.setAction({ label: t('breed.action.new_line'), fn: openLineCreate })
  await loadAll()
})
onUnmounted(() => { ui.setAction(null); clearTimeout(resetGuard) })
</script>

<template>
  <div v-loading="loading">
    <!-- 需求 2026-11-30：新增/编辑材料从弹窗改为页面内切换（左侧导航不变，
         右侧整页切换；材料页左上角"返回"回到工作台） -->
    <template v-if="!linePage">
    <div class="card">
      <h3>
        🧬 {{ $t('breed.title') }}
        <span class="hint">{{ $t('breed.subtitle') }}</span>
      </h3>
      <div class="hint-text" style="line-height:1.75">
        {{ $t('breed.intro.a') }}
        <b>{{ $t('breed.intro.self_fill') }}</b>{{ $t('breed.intro.b') }}
      </div>
      <div class="tabs">
        <button class="cat-chip" :class="{ on: tab === 'lines' }" @click="tab = 'lines'">
          {{ $t('breed.tab.lines', { n: lines.length }) }}
        </button>
        <button class="cat-chip" :class="{ on: tab === 'design' }" @click="tab = 'design'">
          {{ $t('breed.tab.design') }}
        </button>
        <button class="cat-chip" :class="{ on: tab === 'crosses' }" @click="tab = 'crosses'">
          {{ $t('breed.tab.crosses', { n: crosses.length }) }}
        </button>
        <button class="cat-chip" :class="{ on: tab === 'selections' }" @click="tab = 'selections'">
          {{ $t('breed.tab.selections', { n: selections.length }) }}
        </button>
        <button class="cat-chip" :class="{ on: tab === 'goals' }" @click="tab = 'goals'">
          {{ $t('breed.tab.goals', { n: goals.length }) }}
        </button>
      </div>
    </div>

    <!-- ================= 种质材料 ================= -->
    <div v-if="tab === 'lines'" class="card">
      <h3>
        🧾 {{ $t('breed.lines.title') }}
        <span class="hint">{{ $t('breed.lines.hint') }}</span>
      </h3>
      <div v-if="canWrite" class="btn-row">
        <el-button size="small" @click="openImport">{{ $t('breed.lines.import_btn') }}</el-button>
      </div>
      <div v-if="!lines.length" class="empty">
        {{ $t('breed.lines.empty') }}
      </div>
      <div v-else-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in lines" :key="row.id" :title="row.name" :subtitle="row.code">
          <template #badges>
            <span class="tag">{{ row.role }}</span>
            <span class="tag">{{ $t('breed.lines.col_generation') }} {{ row.generation }}</span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('breed.lines.col_qual_loci') }}</dt>
              <dd>{{ Object.values(row.genotype || {}).reduce((s, o) => s + Object.keys(o).length, 0) }} {{ $t('breed.lines.loci_unit') }}</dd>
            </div>
            <div>
              <dt>{{ $t('breed.lines.col_quant') }}</dt>
              <dd>{{ Object.keys(row.quant || {}).length }} {{ $t('breed.lines.quant_unit') }}</dd>
            </div>
            <div v-if="row.note" class="m-card__wide">
              <dt>{{ $t('breed.lines.col_note') }}</dt>
              <dd>{{ row.note }}</dd>
            </div>
          </dl>
          <template v-if="canWrite" #actions>
            <el-button @click="openLineEdit(row)">{{ $t('breed.common.edit') }}</el-button>
            <el-button type="danger" plain @click="removeLine(row)">{{ $t('breed.common.delete_short') }}</el-button>
          </template>
        </MobileCard>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="lines" size="small">
          <el-table-column prop="name" :label="$t('breed.lines.col_name')" min-width="140" />
          <el-table-column prop="code" :label="$t('breed.lines.col_code')" width="100" />
          <el-table-column prop="role" :label="$t('breed.lines.col_role')" width="110" />
          <el-table-column prop="generation" :label="$t('breed.lines.col_generation')" width="80" />
          <el-table-column :label="$t('breed.lines.col_qual_loci')" width="110">
            <template #default="{ row }">
              {{ Object.values(row.genotype || {}).reduce((s, o) => s + Object.keys(o).length, 0) }} {{ $t('breed.lines.loci_unit') }}
            </template>
          </el-table-column>
          <el-table-column :label="$t('breed.lines.col_quant')" width="110">
            <template #default="{ row }">{{ Object.keys(row.quant || {}).length }} {{ $t('breed.lines.quant_unit') }}</template>
          </el-table-column>
          <el-table-column prop="note" :label="$t('breed.lines.col_note')" min-width="140" />
          <el-table-column v-if="canWrite" :label="$t('breed.lines.col_actions')" width="150">
            <template #default="{ row }">
              <el-button size="small" @click="openLineEdit(row)">{{ $t('breed.common.edit') }}</el-button>
              <el-button size="small" type="danger" plain @click="removeLine(row)">{{ $t('breed.common.delete_short') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- ================= 杂交设计 ================= -->
    <template v-if="tab === 'design'">
      <div class="card">
        <h3>⚗️ {{ $t('breed.design.title') }}</h3>
        <div class="design-row">
          <div class="field">
            <label>{{ $t('breed.design.parent_a') }}</label>
            <el-select v-model="design.p1_id" filterable :placeholder="$t('breed.design.pick_line')" style="width:100%">
              <el-option v-for="l in lines" :key="l.id" :value="l.id"
                         :label="l.name + (l.code ? ' · ' + l.code : '')" />
            </el-select>
          </div>
          <div class="field">
            <label>{{ $t('breed.design.parent_b') }}</label>
            <el-select v-model="design.p2_id" filterable :placeholder="$t('breed.design.pick_line')" style="width:100%">
              <el-option v-for="l in lines" :key="l.id" :value="l.id"
                         :label="l.name + (l.code ? ' · ' + l.code : '')" />
            </el-select>
          </div>
          <div class="field">
            <label>{{ $t('breed.design.generation') }}</label>
            <el-select v-model="design.generation" style="width:100%">
              <el-option v-for="g in genOptions" :key="g" :value="g" :label="g" />
            </el-select>
          </div>
        </div>

        <div v-if="bcGens.includes(design.generation)" class="design-row rec-row">
          <div class="field">
            <label>{{ $t('breed.design.recurrent') }}</label>
            <el-select v-model="design.recurrent" style="width:100%">
              <el-option value="p1" :label="$t('breed.design.parent_a')" />
              <el-option value="p2" :label="$t('breed.design.parent_b')" />
            </el-select>
          </div>
          <div class="field" style="grid-column: span 2">
            <div class="hint-text" style="line-height:1.6">
              {{ $t('breed.design.bc_hint') }}
            </div>
          </div>
        </div>

        <div v-if="!designTraits.length" class="empty" style="padding:16px">
          {{ $t('breed.design.no_common') }}
        </div>
        <template v-else>
          <div class="target-title">
            {{ $t('breed.design.target_traits') }}
            <span class="hint-text">{{ $t('breed.design.target_hint') }}</span>
          </div>
          <div v-for="t in designTraits" :key="t.key" class="target-trait">
            <div class="tt-name">
              {{ t.name }} <span class="tt-cat">{{ t.category }}</span>
            </div>
            <div class="tt-opts">
              <button v-for="opt in phenotypesOf(t)" :key="opt.name" class="cat-chip small"
                      :class="{ on: (targetPick[t.key] || []).includes(opt.name), favchip: opt.fav }"
                      @click="toggleTarget(t, opt.name)">{{ opt.name }}</button>
            </div>
          </div>
          <div class="hint-text" style="margin-top:6px">
            {{ $t('breed.design.fav_hint') }}
          </div>
        </template>

        <div v-if="partialDesignTraits.length" class="warn-line">
          {{ $t('breed.design.partial_warn') }}
          {{ partialDesignTraits.map(t => $t('breed.design.partial_item', { name: t.name, loci: filledCountOf(t) })).join($t('breed.design.warn_sep')) }}
        </div>

        <div v-if="designQuant.length" class="quant-target">
          <div class="target-title">
            {{ $t('breed.design.quant_title') }}
            <span class="hint-text">{{ $t('breed.design.quant_hint') }}</span>
          </div>
          <div v-for="q in designQuant" :key="q.key" class="qt-row">
            <button class="cat-chip small" :class="{ on: design.quantTargets[q.key]?.on }"
                    @click="toggleQuantTarget(q)">{{ q.name }}</button>
            <template v-if="design.quantTargets[q.key]?.on">
              <el-input-number v-model="design.quantTargets[q.key].rate" :min="0" :max="100"
                               :step="1" :controls="false" size="small" style="width:100px" />
              <span class="hint-text">{{ $t('breed.design.quant_on_hint') }}</span>
            </template>
            <span v-else class="hint-text">{{ $t('breed.design.quant_off_hint') }}</span>
          </div>
        </div>

        <div class="calc-row">
          <div class="field">
            <label>{{ $t('breed.design.keep_plants') }}</label>
            <el-input-number v-model="design.keep_plants" :min="1" :max="200" :controls="false"
                             size="small" style="width:110px" />
          </div>
          <div class="field">
            <label>{{ $t('breed.design.germination') }}</label>
            <el-input-number v-model="design.germination" :min="0.1" :max="1" :step="0.01"
                             :controls="false" size="small" style="width:90px" />
          </div>
          <div class="field">
            <label>{{ $t('breed.design.establishment') }}</label>
            <el-input-number v-model="design.establishment" :min="0.1" :max="1" :step="0.01"
                             :controls="false" size="small" style="width:90px" />
          </div>
          <div class="field">
            <label>{{ $t('breed.design.assay_reliability') }}</label>
            <el-input-number v-model="design.assay_reliability" :min="0.1" :max="1" :step="0.01"
                             :controls="false" size="small" style="width:90px" />
          </div>
        </div>

        <div style="margin-top:12px">
          <el-button type="primary" :loading="predicting" @click="runPredict">{{ $t('breed.design.predict_btn') }}</el-button>
          <el-button v-if="prediction" @click="openSave">{{ $t('breed.design.save_cross_btn') }}</el-button>
          <el-button v-if="targetCount" @click="openGoal">{{ $t('breed.design.save_goal_btn') }}</el-button>
          <span v-if="targetCount" class="hint-text" style="margin-left:10px">
            {{ $t('breed.design.selected_targets', { n: targetCount }) }}
          </span>
        </div>
        <div v-if="predictError" class="err-line">⚠ {{ predictError }}</div>
      </div>

      <template v-if="prediction">
        <div class="card">
          <h3>
            📊 {{ prediction.p1_name }} × {{ prediction.p2_name }} · {{ prediction.generation }}
            <span class="hint" v-if="prediction.uniform_f1">{{ $t('breed.result.f1_uniform') }}</span>
            <span class="hint" v-else>{{ $t('breed.result.f1_segregated') }}</span>
          </h3>

          <div v-if="prediction.targets.length" class="summary-box">
            <div class="sum-item">
              <div class="sum-label">{{ $t('breed.result.target_prob') }}</div>
              <div class="sum-value" :class="riskColor(prediction.target_prob)">
                {{ fmtPct(prediction.target_prob) }}
              </div>
              <div class="sum-foot">
                {{ $t('breed.result.prob_split', { qual: fmtPct(prediction.target_prob_qual), quant: fmtPct(prediction.target_prob_quant) }) }}
              </div>
            </div>
            <div class="sum-item">
              <div class="sum-label">{{ $t('breed.result.phenotype_plants') }}</div>
              <div class="sum-value">{{ num(prediction.counts?.phenotype_plants_95) }}
                <small>{{ $t('breed.result.unit_plant') }}</small></div>
              <div class="sum-foot">{{ $t('breed.result.phenotype_foot') }}</div>
            </div>
            <div class="sum-item">
              <div class="sum-label">{{ $t('breed.result.stable_plants') }}</div>
              <div class="sum-value">{{ num(prediction.counts?.stable_plants_95) }}
                <small>{{ $t('breed.result.unit_plant') }}</small></div>
              <div class="sum-foot">{{ $t('breed.result.stable_foot') }}</div>
            </div>
            <div class="sum-item">
              <div class="sum-label">{{ $t('breed.result.keep_plants_label', { n: prediction.counts?.keep_plants ?? '—' }) }}</div>
              <div class="sum-value">{{ num(prediction.counts?.stable_plants_k) }}
                <small>{{ $t('breed.result.unit_plant') }}</small></div>
              <div class="sum-foot">
                {{ $t('breed.result.survival_prefix', { pct: ((prediction.counts?.survival || 0) * 100).toFixed(0) }) }}
                <b>{{ num(prediction.counts?.field_sowing) }}</b> {{ $t('breed.result.unit_plant') }}
              </div>
            </div>
          </div>

          <div v-for="w in prediction.warnings" :key="w" class="warn-line">⚠ {{ w }}</div>

          <div v-if="prediction.targets.length" class="target-table">
            <div class="tt-head">
              <span>{{ $t('breed.result.th_trait') }}</span><span>{{ $t('breed.result.th_target') }}</span><span>{{ $t('breed.result.th_pheno_prob') }}</span><span>{{ $t('breed.result.th_stable_prob') }}</span>
            </div>
            <div v-for="t in prediction.targets" :key="t.key" class="tt-row">
              <span>{{ t.name }}</span>
              <span>
                <template v-if="t.kind === 'qualitative'">{{ t.want.join(' / ') }}</template>
                <template v-else>{{ $t('breed.result.f2_target', { pct: fmtPct(t.prob) }) }}</template>
              </span>
              <span :class="'p-' + riskColor(t.prob)">{{ fmtPct(t.prob) }}</span>
              <span :class="'p-' + riskColor(t.stable_prob)">{{ fmtPct(t.stable_prob) }}</span>
            </div>
          </div>
          <div class="hint-text" style="margin-top:8px">
            {{ $t('breed.result.prob_note') }}
          </div>
        </div>

        <div class="card">
          <h3>🧬 {{ $t('breed.sep.title') }} <span class="hint">{{ $t('breed.sep.hint') }}</span></h3>
          <div v-for="t in prediction.traits" :key="t.key" class="sep-row">
            <div class="sep-name">{{ t.name }} <span class="tt-cat">{{ t.category }}</span></div>
            <div class="sep-loci">
              <span v-for="l in t.loci" :key="l.symbol" class="locus-chip" :title="l.note || ''">
                {{ l.symbol }}: {{ l.p1 || '?' }} × {{ l.p2 || '?' }}
                <em v-if="l.chr">chr{{ l.chr }}</em>
              </span>
            </div>
            <div class="sep-bars">
              <div v-for="p in t.phenotypes" :key="p.name" class="sep-bar-item">
                <div class="sep-bar-label">
                  <span :class="{ fav: t.favorable.includes(p.name) }">{{ p.name }}</span>
                  <b>{{ fmtPct(p.prob) }}</b>
                </div>
                <div class="sep-bar-track">
                  <div class="sep-bar-fill" :class="{ fav: t.favorable.includes(p.name) }"
                       :style="{ width: Math.max(2, p.prob * 100) + '%' }"></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div v-if="prediction.quant.length" class="card">
          <h3>
            📏 {{ $t('breed.quant.title') }}
            <span class="hint">{{ $t('breed.quant.hint') }}</span>
          </h3>
          <div v-if="isMobile" class="m-card-list">
            <MobileCard v-for="row in prediction.quant" :key="row.name" :title="row.name"
                        :subtitle="row.unit">
              <template #badges>
                <span class="badge" :class="row.missing ? 'warn' : ''">z {{ row.missing ? $t('breed.quant.missing') : row.z }}</span>
              </template>
              <dl>
                <div>
                  <dt>{{ $t('breed.quant.parent_a') }}</dt>
                  <dd>{{ row.p1 ?? '—' }}</dd>
                </div>
                <div>
                  <dt>{{ $t('breed.quant.parent_b') }}</dt>
                  <dd>{{ row.p2 ?? '—' }}</dd>
                </div>
                <div>
                  <dt>{{ $t('breed.quant.mid_parent') }}</dt>
                  <dd>{{ row.mid_parent ?? '—' }}</dd>
                </div>
                <div>
                  <dt>{{ $t('breed.quant.best') }}</dt>
                  <dd>{{ ({ high: $t('breed.quant.best_high'), low: $t('breed.quant.best_low'), target: $t('breed.quant.best_target') })[row.best] }}</dd>
                </div>
                <div class="m-card__wide">
                  <dt>{{ $t('breed.quant.transgressive') }}</dt>
                  <dd>{{ row.transgressive || '—' }}</dd>
                </div>
              </dl>
            </MobileCard>
          </div>
          <div v-else class="table-wrap">
            <el-table :data="prediction.quant" size="small">
              <el-table-column prop="name" :label="$t('breed.quant.col_trait')" min-width="130">
                <template #default="{ row }">
                  {{ row.name }}<span class="unit">{{ row.unit }}</span>
                </template>
              </el-table-column>
              <el-table-column :label="$t('breed.quant.parent_a')" width="90">
                <template #default="{ row }">{{ row.p1 ?? '—' }}</template>
              </el-table-column>
              <el-table-column :label="$t('breed.quant.parent_b')" width="90">
                <template #default="{ row }">{{ row.p2 ?? '—' }}</template>
              </el-table-column>
              <el-table-column :label="$t('breed.quant.mid_parent')" width="90">
                <template #default="{ row }">{{ row.mid_parent ?? '—' }}</template>
              </el-table-column>
              <el-table-column :label="$t('breed.quant.best')" width="90">
                <template #default="{ row }">
                  {{ ({ high: $t('breed.quant.best_high'), low: $t('breed.quant.best_low'), target: $t('breed.quant.best_target') })[row.best] }}
                </template>
              </el-table-column>
              <el-table-column label="z" width="80">
                <template #default="{ row }">
                  <span :class="{ 'p-bad': row.missing }">{{ row.missing ? $t('breed.quant.missing') : row.z }}</span>
                </template>
              </el-table-column>
              <el-table-column :label="$t('breed.quant.transgressive')" min-width="220">
                <template #default="{ row }">
                  <span class="hint-text">{{ row.transgressive || '—' }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>
          <div v-if="prediction.selection_index != null" class="index-line">
            {{ $t('breed.quant.index_title') }} <b>{{ prediction.selection_index }}</b>
            <span class="hint-text">
              {{ $t('breed.quant.z_basis_a', { mu: prediction.quant[0]?.z_scale?.mu, sd: prediction.quant[0]?.z_scale?.sd }) }}
              {{ $t('breed.quant.z_basis_b') }}
            </span>
          </div>
        </div>

        <div class="card">
          <h3>🗺️ {{ $t('breed.route.title') }} <span class="hint">{{ $t('breed.route.hint') }}</span></h3>
          <div class="route">
            <div v-for="(s, i) in prediction.route" :key="i" class="route-step">
              <div class="route-dot">{{ s.stage }}</div>
              <div class="route-body">
                <div class="route-action">{{ s.action }}</div>
                <div class="route-why">{{ s.why }}</div>
              </div>
            </div>
          </div>
        </div>
      </template>
    </template>

    <!-- ================= 已保存组合 ================= -->
    <div v-if="tab === 'crosses'" class="card">
      <h3>
        📌 {{ $t('breed.crosses.title') }}
        <span class="hint">{{ $t('breed.crosses.hint') }}</span>
      </h3>
      <div v-if="!crosses.length" class="empty">{{ $t('breed.crosses.empty') }}</div>
      <div v-else-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in crosses" :key="row.id"
                    :title="row.name"
                    :subtitle="(lineById(row.p1_id)?.name || '—') + ' × ' + (lineById(row.p2_id)?.name || '—')">
          <template #badges>
            <span class="tag">{{ enumLabel('crossStatus', row.status) }}</span>
            <span v-if="row.stale" class="stale-badge">{{ $t('breed.crosses.stale_badge') }}</span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('breed.crosses.col_generation') }}</dt>
              <dd>{{ row.generation }}</dd>
            </div>
            <div>
              <dt>{{ $t('breed.crosses.col_target_prob') }}</dt>
              <dd>{{ fmtPct(row.result?.target_prob) }}</dd>
            </div>
          </dl>
          <template #actions>
            <el-button @click="loadCrossIntoDesign(row)">{{ $t('breed.crosses.view') }}</el-button>
            <el-button :loading="row._busy" @click="rerunCross(row)">{{ $t('breed.crosses.rerun') }}</el-button>
            <el-button @click="openSelection(row.id)">{{ $t('breed.crosses.record_sel') }}</el-button>
            <el-button v-if="canWrite" @click="promoteCross(row)">{{ $t('breed.crosses.to_trial') }}</el-button>
            <el-button v-if="canWrite" type="danger" plain @click="removeCross(row)">{{ $t('breed.common.delete_short') }}</el-button>
          </template>
        </MobileCard>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="crosses" size="small">
          <el-table-column :label="$t('breed.crosses.col_cross')" min-width="200">
            <template #default="{ row }">
              {{ row.name }}
              <span v-if="row.stale" class="stale-badge" :title="row.stale_detail">{{ $t('breed.crosses.stale_badge') }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="$t('breed.crosses.col_parents')" min-width="170">
            <template #default="{ row }">
              {{ lineById(row.p1_id)?.name || '—' }} × {{ lineById(row.p2_id)?.name || '—' }}
            </template>
          </el-table-column>
          <el-table-column prop="generation" :label="$t('breed.crosses.col_generation')" width="80" />
          <el-table-column :label="$t('breed.crosses.col_target_prob')" width="110">
            <template #default="{ row }">{{ fmtPct(row.result?.target_prob) }}</template>
          </el-table-column>
          <el-table-column :label="$t('breed.crosses.col_status')" width="100">
            <template #default="{ row }">{{ enumLabel('crossStatus', row.status) }}</template>
          </el-table-column>
          <el-table-column :label="$t('breed.crosses.col_actions')" width="300">
            <template #default="{ row }">
              <el-button size="small" @click="loadCrossIntoDesign(row)">{{ $t('breed.crosses.view') }}</el-button>
              <el-button size="small" :loading="row._busy" @click="rerunCross(row)">{{ $t('breed.crosses.rerun') }}</el-button>
              <el-button size="small" @click="openSelection(row.id)">{{ $t('breed.crosses.record_sel') }}</el-button>
              <el-button v-if="canWrite" size="small" @click="promoteCross(row)">{{ $t('breed.crosses.to_trial') }}</el-button>
              <el-button v-if="canWrite" size="small" type="danger" plain
                         @click="removeCross(row)">{{ $t('breed.common.delete_short') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- ================= 选择记录 ================= -->
    <div v-if="tab === 'selections'" class="card">
      <h3>
        ✅ {{ $t('breed.sel.title') }}
        <span class="hint">{{ $t('breed.sel.hint') }}</span>
      </h3>
      <div v-if="canWrite" class="btn-row">
        <el-button size="small" @click="openSelection('')">{{ $t('breed.sel.add_btn') }}</el-button>
      </div>
      <div v-if="!selections.length" class="empty">{{ $t('breed.sel.empty') }}</div>
      <div v-else-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in selections" :key="row.id"
                    :title="crossNameOf(row.cross_id)"
                    :subtitle="(row.year || '') + ' · ' + $t('breed.sel.col_generation') + ' ' + (row.generation || '')">
          <template #badges>
            <span class="badge" :class="row.selected ? 'ok' : 'warn'">{{ row.selected ? $t('breed.sel.selected') : $t('breed.sel.rejected') }}</span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('breed.sel.col_family') }}</dt>
              <dd>{{ row.family_no ?? '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('breed.sel.col_plant') }}</dt>
              <dd>{{ row.plant_no ?? '—' }}</dd>
            </div>
            <div v-if="row.reason" class="m-card__wide">
              <dt>{{ $t('breed.sel.col_reason') }}</dt>
              <dd>{{ row.reason }}</dd>
            </div>
            <div v-if="row.marker_result" class="m-card__wide">
              <dt>{{ $t('breed.sel.col_marker') }}</dt>
              <dd>{{ row.marker_result }}</dd>
            </div>
          </dl>
          <template v-if="canWrite" #actions>
            <el-button @click="toggleSelection(row)">{{ row.selected ? $t('breed.sel.mark_rejected') : $t('breed.sel.mark_selected') }}</el-button>
            <el-button type="danger" plain @click="removeSelection(row)">{{ $t('breed.common.delete_short') }}</el-button>
          </template>
        </MobileCard>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="selections" size="small">
          <el-table-column :label="$t('breed.sel.col_cross')" min-width="160">
            <template #default="{ row }">{{ crossNameOf(row.cross_id) }}</template>
          </el-table-column>
          <el-table-column prop="year" :label="$t('breed.sel.col_year')" width="90" />
          <el-table-column prop="generation" :label="$t('breed.sel.col_generation')" width="80" />
          <el-table-column prop="family_no" :label="$t('breed.sel.col_family')" width="100" />
          <el-table-column prop="plant_no" :label="$t('breed.sel.col_plant')" width="80" />
          <el-table-column :label="$t('breed.sel.col_result')" width="80">
            <template #default="{ row }">
              <span :class="row.selected ? 'p-ok' : 'p-bad'">{{ row.selected ? $t('breed.sel.selected') : $t('breed.sel.rejected') }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="reason" :label="$t('breed.sel.col_reason')" min-width="160" />
          <el-table-column prop="marker_result" :label="$t('breed.sel.col_marker')" min-width="120" />
          <el-table-column v-if="canWrite" :label="$t('breed.sel.col_actions')" width="140">
            <template #default="{ row }">
              <el-button size="small" @click="toggleSelection(row)">
                {{ row.selected ? $t('breed.sel.mark_rejected') : $t('breed.sel.mark_selected') }}
              </el-button>
              <el-button size="small" type="danger" plain @click="removeSelection(row)">{{ $t('breed.common.delete_short') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- ================= 目标模板 ================= -->
    <div v-if="tab === 'goals'" class="card">
      <h3>
        🎯 {{ $t('breed.goals.title') }}
        <span class="hint">{{ $t('breed.goals.hint') }}</span>
      </h3>
      <div v-if="!goals.length" class="empty">
        {{ $t('breed.goals.empty') }}
      </div>
      <div v-else-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in goals" :key="row.id" :title="row.name">
          <dl>
            <div>
              <dt>{{ $t('breed.goals.col_targets') }}</dt>
              <dd>{{ Object.keys(row.targets || {}).length }} {{ $t('breed.goals.unit_item') }}</dd>
            </div>
            <div>
              <dt>{{ $t('breed.goals.col_linkage') }}</dt>
              <dd>{{ (row.linkage || []).length }} {{ $t('breed.goals.unit_group') }}</dd>
            </div>
          </dl>
          <template #actions>
            <el-button @click="applyGoal(row)">{{ $t('breed.goals.apply') }}</el-button>
            <el-button v-if="canWrite" type="danger" plain @click="removeGoal(row)">{{ $t('breed.common.delete_short') }}</el-button>
          </template>
        </MobileCard>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="goals" size="small">
          <el-table-column prop="name" :label="$t('breed.goals.col_name')" min-width="160" />
          <el-table-column :label="$t('breed.goals.col_targets')" min-width="240">
            <template #default="{ row }">{{ Object.keys(row.targets || {}).length }} {{ $t('breed.goals.unit_item') }}</template>
          </el-table-column>
          <el-table-column :label="$t('breed.goals.col_linkage')" width="140">
            <template #default="{ row }">{{ (row.linkage || []).length }} {{ $t('breed.goals.unit_group') }}</template>
          </el-table-column>
          <el-table-column :label="$t('breed.goals.col_actions')" width="150">
            <template #default="{ row }">
              <el-button size="small" @click="applyGoal(row)">{{ $t('breed.goals.apply') }}</el-button>
              <el-button v-if="canWrite" size="small" type="danger" plain
                         @click="removeGoal(row)">{{ $t('breed.common.delete_short') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- ================= 材料编辑（页面内切换，2026-11-30） ================= -->
    </template>
    <div v-else class="card line-page">
      <div class="lp-topbar">
        <el-button @click="linePage = false">{{ $t('breed.line.back') }}</el-button>
        <b>{{ lineForm.id ? $t('breed.line.edit_title') : $t('breed.line.new_title') }}</b>
        <span class="hint-text">{{ $t('breed.line.top_hint') }}</span>
      </div>
      <div class="form-grid">
        <div class="field"><label>{{ $t('breed.line.name_label') }}</label>
          <el-input v-model="lineForm.name" :placeholder="$t('breed.line.name_ph')"
                    maxlength="60" />
        </div>
        <div class="field"><label>{{ $t('breed.line.code_label') }}</label>
          <el-input v-model="lineForm.code" :placeholder="$t('breed.line.code_ph')" maxlength="40" />
        </div>
        <div class="field"><label>{{ $t('breed.line.role_label') }}</label>
          <el-select v-model="lineForm.role" style="width:100%">
            <el-option v-for="r in roleOptions" :key="r" :value="r" :label="r" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('breed.line.generation_label') }}</label>
          <el-select v-model="lineForm.generation" style="width:100%">
            <el-option v-for="g in genOptions" :key="g" :value="g" :label="g" />
          </el-select>
        </div>
      </div>

      <div class="hint-text" style="margin:12px 0 6px">
        {{ $t('breed.line.geno_hint_a') }}<b>{{ $t('breed.line.geno_opts') }}</b>{{ $t('breed.line.geno_hint_b') }}
        <b>{{ $t('breed.line.geno_c1') }}</b>{{ $t('breed.line.geno_hint_d') }}
      </div>
      <div v-if="partialTraits.length" class="warn-line">
        {{ $t('breed.line.partial_warn') }}{{ partialTraits.map(t => t.name).join($t('breed.line.join_names')) }}
      </div>

      <el-collapse class="trait-collapse">
        <el-collapse-item v-for="g in traitGroups" :key="g.name" :name="g.name">
          <template #title>
            <span class="tc-title">{{ g.name }}</span>
            <span class="tc-progress">{{ $t('breed.line.loci_progress', { n: groupFilled(g), total: groupLoci(g) }) }}</span>
          </template>
          <div v-for="t in g.list" :key="t.key" class="trait-line">
            <div class="tl-name">
              {{ t.name }}
              <span v-if="filledCount(t)" class="tl-count">{{ filledCount(t) }}/{{ t.loci.length }}</span>
            </div>
            <div class="tl-loci">
              <div v-for="l in t.loci" :key="l.symbol" class="locus-row">
                <span class="locus-sym" :title="l.note || ''">
                  {{ l.symbol }}<em v-if="l.chr">chr{{ l.chr }}</em>
                </span>
                <div class="gen-picker">
                  <button v-for="o in GENO_OPTS" :key="o.key" class="geno-btn"
                          :class="{ on: genoOf(t.key, l.symbol) === o.key }"
                          @click="setGeno(t.key, l.symbol, o.key)">{{ o.key }}</button>
                </div>
                <span class="locus-note">
                  {{ (() => {
                    const v = genoOf(t.key, l.symbol)
                    return (v === 'AA' || v === 'Aa') ? l.dom : (v === 'aa' ? l.rec : '')
                  })() }}
                </span>
              </div>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>

      <div class="trait-block">
        <div class="tb-title">{{ $t('breed.line.quant_title') }}</div>
        <div class="quant-grid">
          <div v-for="q in quantTraits" :key="q.key" class="field">
            <label>{{ q.name }}<span class="unit">{{ q.unit }}</span></label>
            <el-input-number v-model="lineForm.quant[q.key]" :controls="false"
                             :min="q.range?.[0] ?? 0" :max="q.range?.[1] ?? 1e9"
                             style="width:100%" />
            <div class="qhint">{{ q.note }}{{ $t('breed.line.range_hint', { min: q.range?.[0], max: q.range?.[1], unit: q.unit }) }}</div>
          </div>
        </div>
      </div>

      <div class="trait-block">
        <div class="tb-title">{{ $t('breed.line.pedigree_title') }}</div>
        <div class="field full">
          <label>{{ $t('breed.line.parent_cross') }}</label>
          <el-select v-model="lineForm.parents.cross_id" clearable filterable
                     :placeholder="$t('breed.line.parent_ph')" style="width:100%">
            <el-option v-for="c in crosses" :key="c.id" :value="c.id" :label="c.name" />
          </el-select>
        </div>
      </div>

      <div class="field full" style="margin-top:10px">
        <label>{{ $t('breed.line.note_label') }}</label>
        <el-input v-model="lineForm.note" type="textarea" :rows="2" maxlength="500"
                  show-word-limit />
      </div>

      <div class="lp-footer">
        <el-button @click="linePage = false">{{ $t('breed.common.cancel') }}</el-button>
        <el-button type="primary" :loading="lineSaving" @click="saveLine">{{ $t('breed.common.save') }}</el-button>
      </div>
    </div>

    <!-- 保存组合 -->
    <el-dialog v-model="saveVisible" :title="$t('breed.dialog.save_cross_title')" width="min(460px, 96vw)">
      <div class="field"><label>{{ $t('breed.dialog.cross_name') }}</label><el-input v-model="crossName" maxlength="60" /></div>
      <div class="field" style="margin-top:10px"><label>{{ $t('breed.dialog.note') }}</label>
        <el-input v-model="crossNote" type="textarea" :rows="2" maxlength="500" />
      </div>
      <template #footer>
        <el-button @click="saveVisible = false">{{ $t('breed.common.cancel') }}</el-button>
        <el-button type="primary" @click="saveCross">{{ $t('breed.common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 保存目标模板 -->
    <el-dialog v-model="goalVisible" :title="$t('breed.dialog.save_goal_title')" width="min(420px, 96vw)">
      <div class="field"><label>{{ $t('breed.dialog.goal_name') }}</label>
        <el-input v-model="goalName" maxlength="60" :placeholder="$t('breed.dialog.goal_ph')" />
      </div>
      <div class="hint-text" style="margin-top:8px">
        {{ $t('breed.dialog.goal_hint') }}
      </div>
      <template #footer>
        <el-button @click="goalVisible = false">{{ $t('breed.common.cancel') }}</el-button>
        <el-button type="primary" @click="saveGoal">{{ $t('breed.common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 新增选择记录 -->
    <el-dialog v-model="selVisible" :title="$t('breed.dialog.new_sel_title')" width="min(520px, 96vw)">
      <div class="form-grid">
        <div class="field"><label>{{ $t('breed.dialog.cross') }}</label>
          <el-select v-model="selForm.cross_id" filterable style="width:100%">
            <el-option v-for="c in crosses" :key="c.id" :value="c.id" :label="c.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('breed.dialog.year') }}</label>
          <el-input v-model="selForm.year" maxlength="20" />
        </div>
        <div class="field"><label>{{ $t('breed.dialog.generation') }}</label>
          <el-input v-model="selForm.generation" maxlength="40" placeholder="F2 / F3 …" />
        </div>
        <div class="field"><label>{{ $t('breed.dialog.family_no') }}</label>
          <el-input v-model="selForm.family_no" maxlength="40" :placeholder="$t('breed.dialog.family_ph')" />
        </div>
        <div class="field"><label>{{ $t('breed.dialog.plant_no') }}</label>
          <el-input v-model="selForm.plant_no" maxlength="40" />
        </div>
        <div class="field"><label>{{ $t('breed.dialog.result') }}</label>
          <el-select v-model="selForm.selected" style="width:100%">
            <el-option :value="true" :label="$t('breed.sel.selected')" />
            <el-option :value="false" :label="$t('breed.sel.rejected')" />
          </el-select>
        </div>
      </div>
      <div class="field" style="margin-top:10px"><label>{{ $t('breed.dialog.reason') }}</label>
        <el-input v-model="selForm.reason" type="textarea" :rows="2" maxlength="300"
                  :placeholder="$t('breed.dialog.reason_ph')" />
      </div>
      <div class="field" style="margin-top:10px"><label>{{ $t('breed.dialog.marker') }}</label>
        <el-input v-model="selForm.marker_result" maxlength="200"
                  :placeholder="$t('breed.dialog.marker_ph')" />
      </div>
      <template #footer>
        <el-button @click="selVisible = false">{{ $t('breed.common.cancel') }}</el-button>
        <el-button type="primary" @click="saveSelection">{{ $t('breed.common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- MAS 导入 -->
    <el-dialog v-model="importVisible" :title="$t('breed.dialog.import_title')" width="min(680px, 96vw)">
      <div class="hint-text" style="line-height:1.7">
        {{ $t('breed.imp.hint_a') }}<code>{{ $t('breed.imp.cols_example') }}</code>{{ $t('breed.imp.hint_b') }}<code>res_tomv</code>{{ $t('breed.imp.hint_c') }}<code>{{ $t('breed.imp.trait_example') }}</code>{{ $t('breed.imp.hint_d') }}
      </div>
      <div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap;align-items:center">
        <el-button size="small" @click="pickCsv">{{ $t('breed.imp.upload_btn') }}</el-button>
        <el-button size="small" @click="copyImportText">{{ $t('breed.imp.copy_btn') }}</el-button>
        <el-button size="small" @click="clearImportText">{{ $t('breed.imp.clear_btn') }}</el-button>
        <span class="hint-text">{{ $t('breed.imp.stats', { lines: importStats.lines, chars: importStats.chars }) }}</span>
        <input ref="importFileRef" type="file" accept=".csv,.txt,text/csv,text/plain"
               style="display:none" @change="onCsvFile" />
      </div>
      <el-input v-model="importText" type="textarea" :rows="12" style="margin-top:8px"
                :placeholder="$t('breed.imp.csv_ph')" />
      <el-checkbox v-model="importCreate" style="margin-top:10px">
        {{ $t('breed.imp.auto_create') }}
      </el-checkbox>
      <div v-if="importResult" class="import-result">
        {{ $t('breed.imp.result_summary', { updated: importResult.updated, created: importResult.created }) }}
        <div v-if="importResult.errors?.length" class="err-line" style="margin-top:8px">
          <div v-for="e in importResult.errors" :key="e.row">{{ $t('breed.imp.row_error', { row: e.row, reason: e.reason }) }}</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="importVisible = false">{{ $t('breed.common.close') }}</el-button>
        <el-button type="primary" :loading="importBusy" @click="runImport">{{ $t('breed.imp.import_btn') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.cat-chip { border: 1px solid var(--line); background: #fff; color: var(--text);
  border-radius: 999px; padding: 5px 14px; font-size: 13px; cursor: pointer;
  font-family: inherit; }
.cat-chip:hover { border-color: var(--primary); color: var(--primary-dark); }
.cat-chip.on { background: var(--primary); border-color: var(--primary); color: #fff; }
.cat-chip.small { padding: 3px 11px; font-size: 12px; }
.cat-chip.favchip { border-color: var(--primary-soft); }


.btn-row { margin-bottom: 10px; }
.design-row { display: grid; grid-template-columns: 1fr 1fr 140px; gap: 12px; }
.rec-row { margin-top: 12px; grid-template-columns: 200px 1fr 1fr; }
.calc-row { display: flex; gap: 14px; flex-wrap: wrap; margin-top: 14px;
  border-top: 1px dashed var(--line); padding-top: 12px; }
@media (max-width: 760px) {
  .design-row, .rec-row { grid-template-columns: 1fr; }
}

.target-title { margin: 14px 0 8px; font-size: 13px; font-weight: 600; }
.target-trait { display: flex; gap: 10px; align-items: baseline; padding: 5px 0;
  border-bottom: 1px dashed var(--line); flex-wrap: wrap; }
.target-trait:last-of-type { border-bottom: none; }
.tt-name { font-size: 13px; min-width: 190px; }
.tt-cat { font-size: 11px; color: var(--muted); background: var(--bg);
  padding: 1px 7px; border-radius: 999px; margin-left: 4px; }
.tt-opts { display: flex; gap: 6px; flex-wrap: wrap; }

.quant-target { margin-top: 14px; border-top: 1px dashed var(--line); padding-top: 10px; }
.qt-row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; padding: 4px 0; }

.err-line { margin-top: 10px; font-size: 13px; color: var(--red); background: var(--red-soft);
  border-radius: 8px; padding: 8px 10px; }
.warn-line { margin-top: 8px; font-size: 12.5px; color: #92400e; background: var(--amber-soft);
  border-radius: 8px; padding: 7px 10px; line-height: 1.6; }

.summary-box { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 10px; margin: 4px 0 10px; }
.sum-item { border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px;
  background: #fafbfa; }
.sum-label { font-size: 12px; color: var(--muted); }
.sum-value { font-size: 22px; font-weight: 700; margin: 3px 0 2px; }
.sum-value small { font-size: 12px; font-weight: 400; color: var(--muted); }
.sum-foot { font-size: 11.5px; color: var(--muted); line-height: 1.5; }
.sum-value.ok, .p-ok { color: var(--green); }
.sum-value.mid, .p-mid { color: #b45309; }
.sum-value.low, .p-low { color: #92400e; }
.sum-value.bad, .p-bad { color: var(--red); }

.stale-badge { display: inline-block; margin-left: 6px; font-size: 11px;
  background: var(--amber-soft); color: #92400e; border-radius: 999px;
  padding: 1px 8px; cursor: help; }

.target-table { margin-top: 10px; border: 1px solid var(--line); border-radius: 10px;
  overflow: hidden; }
.tt-head, .tt-row { display: grid; grid-template-columns: 1.4fr 2fr 110px 110px; gap: 8px;
  padding: 7px 12px; font-size: 13px; }
.tt-head { background: #fafbfa; color: var(--muted); font-size: 12px; font-weight: 600; }
.tt-row { border-top: 1px solid var(--line); }
.tt-row span:nth-child(3), .tt-row span:nth-child(4) { font-weight: 700; }

.sep-row { padding: 10px 0; border-bottom: 1px dashed var(--line); }
.sep-row:last-child { border-bottom: none; }
.sep-name { font-size: 13.5px; font-weight: 600; }
.sep-loci { display: flex; gap: 6px; flex-wrap: wrap; margin: 5px 0 7px; }
.locus-chip { font-size: 11.5px; background: var(--bg); border-radius: 6px; padding: 2px 8px;
  color: var(--muted); }
.locus-chip em { font-style: normal; opacity: .7; margin-left: 4px; }
.sep-bars { display: flex; flex-direction: column; gap: 5px; }
.sep-bar-item { display: flex; flex-direction: column; gap: 2px; }
.sep-bar-label { display: flex; justify-content: space-between; font-size: 12px; }
.sep-bar-label .fav { color: var(--primary-dark); font-weight: 600; }
.sep-bar-track { height: 6px; background: #eef0ef; border-radius: 999px; overflow: hidden; }
.sep-bar-fill { height: 100%; background: #cbd5e1; border-radius: 999px; }
.sep-bar-fill.fav { background: var(--primary); }
.unit { font-size: 11px; color: var(--muted); margin-left: 4px; }
.index-line { margin-top: 10px; font-size: 13px; line-height: 1.6; }
.index-line b { font-size: 17px; color: var(--primary-dark); margin: 0 6px; }

.route { display: flex; flex-direction: column; gap: 2px; }
.route-step { display: flex; gap: 12px; padding: 8px 0; border-bottom: 1px dashed var(--line); }
.route-step:last-child { border-bottom: none; }
.route-dot { flex: 0 0 70px; font-size: 12px; font-weight: 700; color: var(--primary-dark);
  background: var(--primary-soft); border-radius: 999px; padding: 3px 0; text-align: center;
  height: fit-content; }
.route-action { font-size: 13px; line-height: 1.6; }
.route-why { font-size: 12px; color: var(--muted); margin-top: 2px; line-height: 1.55; }

.trait-block { margin-top: 14px; border-top: 1px solid var(--line); padding-top: 10px; }
.tb-title { font-size: 12.5px; font-weight: 700; color: var(--muted); margin-bottom: 6px; }
/* 新增/编辑材料：弹窗改页面内切换（2026-11-30）。分组折叠 + 双列保留，
   页面容器比原 980px 对话框更宽，双列阈值不变 */
.lp-topbar { display: flex; align-items: center; gap: 14px; margin-bottom: 12px; }
.lp-topbar b { font-size: 16px; }
.lp-footer { margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--line);
  display: flex; gap: 10px; justify-content: flex-end; }
.trait-collapse { margin-top: 4px; }
.trait-collapse :deep(.el-collapse-item__header) { font-size: 13px; }
.trait-collapse :deep(.el-collapse-item__content) { padding-bottom: 8px;
  display: grid; grid-template-columns: repeat(auto-fit, minmax(430px, 1fr)); gap: 0 24px; }
.tc-title { font-size: 13px; font-weight: 700; color: var(--muted); }
.tc-progress { margin-left: 10px; font-size: 11px; color: var(--primary-dark);
  background: var(--primary-soft); border-radius: 999px; padding: 1px 9px; }
.trait-line { padding: 5px 0; }
.tl-name { font-size: 13px; margin-bottom: 4px; }
.tl-count { font-size: 11px; color: var(--primary-dark); background: var(--primary-soft);
  border-radius: 999px; padding: 0 7px; margin-left: 5px; }
.tl-loci { display: flex; flex-direction: column; gap: 5px; padding-left: 4px; }
.locus-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.locus-sym { font-size: 12.5px; font-weight: 600; min-width: 90px; }
.locus-sym em { font-style: normal; font-size: 10.5px; color: var(--muted);
  font-weight: 400; margin-left: 4px; }
.gen-picker { display: flex; gap: 4px; }
.geno-btn { border: 1px solid var(--line); background: #fff; border-radius: 6px; padding: 2px 10px;
  font-size: 12px; font-family: inherit; cursor: pointer; color: var(--muted); }
.geno-btn:hover { border-color: var(--primary); }
.geno-btn.on { background: var(--primary); border-color: var(--primary); color: #fff;
  font-weight: 700; }
.locus-note { font-size: 11.5px; color: var(--primary-dark); }

.quant-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 10px; }
.qhint { font-size: 11px; color: var(--muted); line-height: 1.5; margin-top: 3px; }
.import-result { margin-top: 10px; font-size: 13px; }
</style>
