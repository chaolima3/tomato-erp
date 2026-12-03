<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { uploadMedia } from '../api/media'
import { useAuthStore } from '../stores/auth'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { useRouter, useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { mediaUrl as mediaUrlOf } from '../utils/media'
import { fmtMoney, today } from '../utils/fmt'
import { LOG_TYPES, TASK_TYPES } from '../utils/constants'
import { enumLabel } from '../i18n'

const auth = useAuthStore()
const batchStore = useBatchStore()
const ui = useUiStore()
const router = useRouter()
const route = useRoute()
const { t } = useI18n()

const tasks = ref([])
const varieties = ref([])
const templates = ref([])
const inventory = ref([])
const members = ref([])
// 只读成员不能被派工（后端会 400），下拉里直接灰掉
const assignableMembers = computed(() => members.value.filter(m => (m.role || '') !== 'viewer'))
const schedules = ref([])
const mediaList = ref([])
const loading = ref(false)
const saving = ref(false)
const loadError = ref('')
const listReady = ref(false)
const filter = ref('open')
const assigneeFilter = ref('')
const dateFilter = ref('')
const highlightId = ref('')
const routeApplied = ref(false)
const batchMode = ref(false)
const selected = ref([])
const dialogVisible = ref(false)
const genVisible = ref(false)
const genVariety = ref('')
const form = ref({})
const showTemplates = ref(false)
const tplVisible = ref(false)
const tplForm = ref({})
const batchDateVisible = ref(false)
const batchDate = ref(today())
const completeVisible = ref(false)
const completeTask = ref(null)
const completeForm = ref({ log: true, inv: '', qty: null, files: [] })
const completeFiles = ref([])
const taskPhotoVisible = ref(false)
const taskPhotoTitle = ref('')
const taskPhotoList = ref([])

const todayStr = today()
const dstr = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
const addDays = (s, n) => {
  const d = new Date(s + 'T00:00:00')
  d.setDate(d.getDate() + n)
  return dstr(d)
}
const weekEnd = addDays(todayStr, 7)
const byDue = (a, b) => String(a.due_date).localeCompare(String(b.due_date))

const role = computed(() => auth.activeFarm?.role || '')
const isOwner = computed(() => auth.isAdmin || role.value === 'owner')
const isMobile = useIsMobile()
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const myId = computed(() => auth.user?.id || '')
const canAct = t => isOwner.value || !t.assignee_id || t.assignee_id === myId.value

const pending = computed(() => scopedTasks.value.filter(t => !['done', 'skipped'].includes(t.status)))
const doneList = computed(() => scopedTasks.value.filter(t => t.status === 'done')
  .sort((a, b) => String(b.done_at || '').localeCompare(String(a.done_at || ''))))
const skippedList = computed(() => scopedTasks.value.filter(t => t.status === 'skipped'))
const overdueList = computed(() => pending.value.filter(t => t.due_date < todayStr).sort(byDue))
const todayList = computed(() => pending.value.filter(t => t.due_date === todayStr).sort(byDue))
const weekList = computed(() => pending.value.filter(t => t.due_date > todayStr && t.due_date <= weekEnd).sort(byDue))
const laterList = computed(() => pending.value.filter(t => t.due_date > weekEnd).sort(byDue))
const scopedTasks = computed(() => tasks.value.filter(t =>
  (!assigneeFilter.value || t.assignee_id === assigneeFilter.value) &&
  (!dateFilter.value || t.due_date === dateFilter.value)))
const todayShifts = computed(() => schedules.value.filter(s => s.date === todayStr))
const todayPeople = computed(() => {
  const map = {}
  todayShifts.value.forEach(s => { if (!map[s.user_id]) map[s.user_id] = s.user_name || assigneeName(s.user_id) })
  return Object.entries(map).map(([id, name]) => ({ id, name }))
})

const groups = computed(() => {
  const g = []
  const add = (key, label, items, cls) => { if (items.length) g.push({ key, label, items, cls }) }
  if (filter.value === 'done') { add('done', t('tasks.group.done'), doneList.value, 'done'); return g }
  if (filter.value === 'skipped') { add('skipped', t('tasks.group.skipped'), skippedList.value, 'skipped'); return g }
  if (filter.value === 'overdue') { add('overdue', t('tasks.group.overdue'), overdueList.value, 'overdue'); return g }
  if (filter.value === 'today') {
    add('overdue', t('tasks.group.overdue'), overdueList.value, 'overdue')
    add('today', t('tasks.group.today'), todayList.value, 'today')
    return g
  }
  if (filter.value === 'week') {
    add('today', t('tasks.group.today'), todayList.value, 'today')
    add('week', t('tasks.group.week'), weekList.value, '')
    return g
  }
  add('overdue', t('tasks.group.overdue'), overdueList.value, 'overdue')
  add('today', t('tasks.group.today'), todayList.value, 'today')
  add('week', t('tasks.group.week'), weekList.value, '')
  add('later', t('tasks.group.later'), laterList.value, '')
  if (filter.value === 'all') {
    add('done', t('tasks.group.done'), doneList.value, 'done')
    add('skipped', t('tasks.group.skipped'), skippedList.value, 'skipped')
  }
  return g
})

const filters = computed(() => [
  { key: 'open', label: t('tasks.filter.open'), count: pending.value.length },
  { key: 'today', label: t('tasks.filter.today'), count: todayList.value.length },
  { key: 'overdue', label: t('tasks.filter.overdue'), count: overdueList.value.length },
  { key: 'week', label: t('tasks.filter.week'), count: weekList.value.length },
  { key: 'done', label: t('tasks.filter.done'), count: doneList.value.length },
  { key: 'skipped', label: t('tasks.filter.skipped'), count: skippedList.value.length },
  { key: 'all', label: t('tasks.filter.all'), count: scopedTasks.value.length }
])

const emptyText = computed(() => (filter.value === 'done' ? t('tasks.empty.done') : filter.value === 'skipped' ? t('tasks.empty.skipped') : t('tasks.empty.open')))
const varietyName = id => varieties.value.find(v => v.id === id)?.name || ''
const assigneeName = id => members.value.find(m => m.id === id || m.user_id === id)?.username || t('tasks.common.member')
const mediaUrl = p => mediaUrlOf(p)
const taskPhotos = t => mediaList.value.filter(m => m.task_id === t.id)
function openTaskPhotos(t) {
  taskPhotoTitle.value = t.title
  taskPhotoList.value = taskPhotos(t)
  taskPhotoVisible.value = true
}

function dueLabel(d) {
  if (!d) return t('tasks.due.unset')
  if (d === todayStr) return t('tasks.due.today')
  if (d === addDays(todayStr, 1)) return t('tasks.due.tomorrow')
  const diff = Math.round((new Date(d + 'T00:00:00') - new Date(todayStr + 'T00:00:00')) / 86400000)
  if (diff < 0) return d + t('tasks.due.overdue', { n: -diff })
  if (diff <= 7) return d + t('tasks.due.inDays', { n: diff })
  return d
}

async function load() {
  if (!batchStore.currentId) return
  loading.value = true
  loadError.value = ''
  const q = { params: { batch: batchStore.currentId } }
  // 主数据（任务）单独一次请求：弱网下任何一个附属请求超时，
  // 都不能把"没加载到"显示成"没有待办"——那会让长工以为活干完了。
  try {
    const r = await client.get('/tasks', q)
    tasks.value = r.data
    selected.value = selected.value.filter(id => tasks.value.some(t => t.id === id))
    applyRoute()
    listReady.value = true
  } catch (e) {
    loadError.value = e.response?.data?.detail || t('tasks.msg.loadFailed')
    listReady.value = false
    return
  } finally {
    loading.value = false
  }
  // 附属数据（品种/模板/库存/成员/照片/排班）失败只影响对应弹窗，不影响任务列表
  const optional = [
    ['/varieties', q, v => { varieties.value = v }],
    ['/task_templates', undefined, v => {
      templates.value = [...v].sort((a, b) => (+a.offset_days || 0) - (+b.offset_days || 0))
    }],
    ['/inventory', undefined, v => { inventory.value = v }],
    ['/farms/' + auth.activeFarmId + '/members', undefined, v => { members.value = v }],
    ['/media', q, v => { mediaList.value = v }],
    ['/schedules', undefined, v => { schedules.value = v }]
  ]
  await Promise.all(optional.map(([url, cfg, apply]) =>
    client.get(url, cfg).then(r => apply(r.data)).catch(() => {})
  ))
}

function toggleSelect(id) {
  const t = tasks.value.find(x => x.id === id)
  if (t && !canAct(t)) return
  const i = selected.value.indexOf(id)
  if (i >= 0) selected.value.splice(i, 1)
  else selected.value.push(id)
}

function toggleBatchMode() {
  batchMode.value = !batchMode.value
  if (!batchMode.value) selected.value = []
}

/* ---------- 单个任务 ---------- */
function openCreate() {
  if (!batchStore.currentId) { ElMessage.warning(t('tasks.msg.needBatch')); return }
  form.value = {
    id: '', title: '', type: '其他', due_date: dateFilter.value || todayStr, variety_id: '', truss: '',
    priority: 0, note: '', status: 'pending', done_at: '', log_id: '',
    assignee_id: assigneeFilter.value || '', repeat_days: 0, repeat_until: ''
  }
  dialogVisible.value = true
}

function applyRoute() {
  if (routeApplied.value) return
  routeApplied.value = true
  const q = route.query
  if (q.assignee) assigneeFilter.value = String(q.assignee)
  if (q.date) dateFilter.value = String(q.date)
  if (q.task) {
    highlightId.value = String(q.task)
    filter.value = 'all'
  }
  if (q.create === '1' && canWrite.value) {
    openCreate()
    if (q.assignee) form.value.assignee_id = String(q.assignee)
    if (q.date) form.value.due_date = String(q.date)
  }
}

function clearScope() {
  assigneeFilter.value = ''
  dateFilter.value = ''
  highlightId.value = ''
  router.replace({ path: '/tasks' })
}

function filterByPerson(id) {
  assigneeFilter.value = id
  dateFilter.value = todayStr
  filter.value = 'today'
}

function goSchedule() {
  router.push('/schedule')
}

function goHandover(t) {
  router.push({
    path: '/handover',
    query: { date: t.due_date || todayStr, task: t.id, to: t.assignee_id || '' }
  })
}

function openEdit(t) {
  form.value = { ...t, repeat_days: 0, repeat_until: '' }
  dialogVisible.value = true
}

async function save() {
  const f = form.value
  if (!f.title.trim()) { ElMessage.warning(t('tasks.msg.titleRequired')); return }
  const payload = {
    batch_id: batchStore.currentId,
    variety_id: f.variety_id || '',
    title: f.title.trim(),
    type: f.type || '其他',
    due_date: f.due_date || todayStr,
    status: f.status || 'pending',
    priority: f.priority ? 1 : 0,
    note: (f.note || '').trim(),
    truss: f.truss || '',
    assignee_id: f.assignee_id || '',
    log_id: f.log_id || ''
  }
  if (f.id) {
    await client.put('/tasks/' + f.id, payload)
    ElMessage.success(t('tasks.msg.saved'))
  } else {
    const repeat = +f.repeat_days || 0
    let count = 1
    if (repeat && f.repeat_until) {
      const diff = (new Date(f.repeat_until + 'T00:00:00') - new Date(payload.due_date + 'T00:00:00')) / 86400000
      count = Math.max(1, Math.floor(diff / repeat) + 1)
    }
    for (let i = 0; i < count; i++) {
      await client.post('/tasks', { ...payload, due_date: addDays(payload.due_date, i * repeat) })
    }
    ElMessage.success(count > 1 ? t('tasks.msg.createdMany', { n: count }) : t('tasks.msg.created'))
  }
  dialogVisible.value = false
  await load()
}

async function toggle(t) {
  const done = t.status === 'done'
  if (!done) {
    let logId = t.log_id || ''
    if (!logId) {
      const logType = LOG_TYPES.includes(t.type) ? t.type : '其他'
      const r = await client.post('/logs', {
        batch_id: t.batch_id || batchStore.currentId, date: todayStr,
        type: logType, detail: t.title + (t.note ? '：' + t.note : '')
      })
      logId = r.data.id
    }
    // 完成人/完成时间由服务端按当前登录用户写入，前端不再传 done_by/done_at
    await client.put('/tasks/' + t.id, { status: 'done', log_id: logId })
  } else {
    await client.put('/tasks/' + t.id, { status: 'pending' })
  }
  await load()
}

/* ---------- 跳过（带原因，服务端记录跳过人/时间） ---------- */
const skipVisible = ref(false)
const skipTarget = ref(null)
const skipReason = ref('')
const skipBatch = ref(false)

function skip(t) {
  if (t.status === 'skipped') {
    // 恢复待办不需要确认
    return client.put('/tasks/' + t.id, { status: 'pending' }).then(load)
  }
  skipTarget.value = t
  skipBatch.value = false
  skipReason.value = ''
  skipVisible.value = true
}

async function confirmSkip() {
  const reason = (skipReason.value || '').trim()
  if (skipBatch.value) {
    for (const t of selectedTasks.value) {
      if (t.status === 'skipped') continue
      await client.put('/tasks/' + t.id, { status: 'skipped', skip_reason: reason })
    }
    selected.value = []
    ElMessage.success(t('tasks.msg.batchSkipped'))
  } else if (skipTarget.value) {
    await client.put('/tasks/' + skipTarget.value.id, { status: 'skipped', skip_reason: reason })
    ElMessage.success(t('tasks.msg.skipped'))
  }
  skipVisible.value = false
  await load()
}

async function remove(task) {
  if (!(await confirmAction(t('tasks.msg.deleteConfirm', { title: task.title }), t('tasks.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/tasks/' + task.id)
  await load()
  ElMessage.success(t('tasks.msg.deleted'))
}

/* ---------- 完成并可同步记农事 / 领用 ---------- */
function openComplete(t) {
  completeTask.value = t
  completeForm.value = { log: !t.log_id, inv: '', qty: null, files: [] }
  completeFiles.value = []
  completeVisible.value = true
}
function onCompleteFiles(e) {
  completeFiles.value = Array.from(e.target.files || []).slice(0, 3)
  completeForm.value.files = completeFiles.value
}

const invItem = computed(() => inventory.value.find(i => i.id === completeForm.value.inv))
const usageAmount = computed(() => {
  const i = invItem.value
  return i ? +((+completeForm.value.qty || 0) * (+i.price || 0)).toFixed(2) : 0
})

async function doComplete() {
  const task = completeTask.value
  if (!task) return
  if (saving.value) return   // 双击会重复写农事/领用/扣库存
  const f = completeForm.value
  if (f.inv && !(+f.qty > 0)) { ElMessage.warning(t('tasks.msg.qtyRequired')); return }
  saving.value = true
  try {
  // 顺序很重要：先落「完成」，再做附加项。
  // 以前是 日志→领用→照片→标完成，弱网下一张照片失败就留下"日志已建、库存已扣、任务还待办"，
  // 重试会重复记农事、重复扣库存。
  let logId = task.log_id || ''
  if (f.log && !task.log_id) {
    const logType = LOG_TYPES.includes(task.type) ? task.type : '其他'
    try {
      const r = await client.post('/logs', {
        batch_id: task.batch_id || batchStore.currentId, date: todayStr,
        type: logType, detail: task.title + (task.note ? '：' + task.note : ''), dosage: '', note: ''
      })
      logId = r.data.id
    } catch { /* 农事记录失败不阻塞任务完成，下面会提示 */ }
  }
  await client.put('/tasks/' + task.id, {
    status: 'done', log_id: logId
  })
  completeVisible.value = false
  // 库存扣减放到完成之后：失败不影响"活干完了"这个事实
  let invWarning = ''
  if (f.inv) {
    const i = invItem.value
    try {
      await client.post('/usages', {
        batch_id: task.batch_id || batchStore.currentId, date: todayStr,
        name: i.name, category: i.category, unit: i.unit, qty: +f.qty,
        price: isOwner.value ? +i.price || 0 : 0,
        amount: isOwner.value ? usageAmount.value : 0,
        note: t('tasks.msg.usageNote', { title: task.title })
      })
    } catch (e) {
      invWarning = t('tasks.msg.invFail', { detail: e.response?.data?.detail || t('tasks.msg.network') })
    }
  }
  await load()
  // 照片最后传，逐张独立失败，不阻塞也不重复
  const files = [...completeFiles.value]
  completeFiles.value = []
  const failed = []
  if (files.length) {
    ElMessage.info(t('tasks.msg.photoUploading', { n: files.length }))
    for (const file of files) {
      try {
        await uploadMedia(file, { batch: task.batch_id || batchStore.currentId, task: task.id })
      } catch {
        failed.push(file.name)
      }
    }
    if (failed.length) {
      ElMessage.warning(t('tasks.msg.photoFailed', { n: failed.length, names: failed.join(t('tasks.msg.listSep')) }))
    } else {
      ElMessage.success(t('tasks.msg.photoDone'))
    }
  }
  ElMessage.success(t('tasks.msg.completed', { inv: f.inv ? t('tasks.msg.invDeducted') : '', warn: invWarning }))
  } finally {
    saving.value = false
  }
}

/* ---------- 批量操作 ---------- */
const selectedTasks = computed(() => tasks.value.filter(t => selected.value.includes(t.id)))

async function batchDone() {
  for (const t of selectedTasks.value) {
    if (t.status === 'done') continue
    let logId = t.log_id || ''
    if (!logId) {
      const logType = LOG_TYPES.includes(t.type) ? t.type : '其他'
      const r = await client.post('/logs', {
        batch_id: t.batch_id || batchStore.currentId, date: todayStr,
        type: logType, detail: t.title + (t.note ? '：' + t.note : '')
      })
      logId = r.data.id
    }
    await client.put('/tasks/' + t.id, { status: 'done', log_id: logId })
  }
  selected.value = []
  await load()
  ElMessage.success(t('tasks.msg.batchDone'))
}

function batchSkip() {
  const pending = selectedTasks.value.filter(t => t.status !== 'skipped')
  if (!pending.length) { ElMessage.warning(t('tasks.msg.noPendingSelected')); return }
  skipTarget.value = null
  skipBatch.value = true
  skipReason.value = ''
  skipVisible.value = true
}

function openBatchDate() {
  batchDate.value = todayStr
  batchDateVisible.value = true
}

async function applyBatchDate() {
  for (const t of selectedTasks.value) await client.put('/tasks/' + t.id, { due_date: batchDate.value })
  selected.value = []
  batchDateVisible.value = false
  await load()
  ElMessage.success(t('tasks.msg.batchRescheduled'))
}

async function batchDelete() {
  if (!(await confirmAction(t('tasks.msg.batchDeleteConfirm', { n: selected.value.length }), t('tasks.msg.deleteTitle'), { type: 'warning' }))) return
  for (const t of selectedTasks.value) await client.delete('/tasks/' + t.id)
  selected.value = []
  await load()
  ElMessage.success(t('tasks.msg.deleted'))
}

/* ---------- 标准计划 ---------- */
function openGenerate() {
  if (!batchStore.currentId) { ElMessage.warning(t('tasks.msg.needBatch')); return }
  genVariety.value = varieties.value[0]?.id || ''
  genVisible.value = true
}

async function doGenerate() {
  const r = await client.post('/tasks/generate', {
    batch_id: batchStore.currentId,
    variety_id: genVariety.value || ''
  })
  genVisible.value = false
  await load()
  const skipped = r.data.skipped_past || 0
  ElMessage.success((r.data.created ? t('tasks.msg.generated', { n: r.data.created }) : t('tasks.msg.noNew'))
    + (skipped ? t('tasks.msg.skippedPast', { n: skipped }) : ''))
}

/* ---------- 计划模板 ---------- */
function openTplCreate() {
  tplForm.value = { id: '', key: '', title: '', type: '其他', offset_days: 0, repeat_days: null, until_days: null, note: '', active: 1 }
  tplVisible.value = true
}

function openTplEdit(t) {
  tplForm.value = { ...t }
  tplVisible.value = true
}

async function saveTpl() {
  const f = tplForm.value
  if (!f.key.trim() || !f.title.trim()) { ElMessage.warning(t('tasks.msg.tplRequired')); return }
  const payload = {
    key: f.key.trim(), title: f.title.trim(), type: f.type || '其他',
    offset_days: +f.offset_days || 0,
    repeat_days: f.repeat_days ? +f.repeat_days : null,
    until_days: f.until_days ? +f.until_days : null,
    note: (f.note || '').trim(), active: f.active ? 1 : 0
  }
  if (f.id) await client.put('/task_templates/' + f.id, payload)
  else await client.post('/task_templates', payload)
  tplVisible.value = false
  await load()
  ElMessage.success(t('tasks.msg.tplSaved'))
}

async function copyTpl(t) {
  const payload = {
    key: t.key + '-copy-' + Date.now(), title: t.title, type: t.type,
    offset_days: t.offset_days, repeat_days: t.repeat_days, until_days: t.until_days,
    note: t.note || '', active: t.active
  }
  await client.post('/task_templates', payload)
  await load()
  ElMessage.success(t('tasks.msg.tplCopied'))
}

async function delTpl(tpl) {
  if (!(await confirmAction(t('tasks.msg.tplDeleteConfirm', { title: tpl.title }), t('tasks.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/task_templates/' + tpl.id)
  await load()
  ElMessage.success(t('tasks.msg.deleted'))
}

async function restoreTpl() {
  if (!(await confirmAction(t('tasks.msg.restoreConfirm'), t('tasks.msg.restoreTitle'), { type: 'warning' }))) return
  for (const t of templates.value) await client.delete('/task_templates/' + t.id)
  const r = await client.post('/tasks/generate', { batch_id: batchStore.currentId, variety_id: '' })
  await load()
  ElMessage.success(t('tasks.msg.restored', { n: r.data.created }))
}

watch(() => batchStore.currentId, load)
watch(() => route.query, () => {
  routeApplied.value = false
  applyRoute()
}, { deep: true })
onMounted(async () => {
  if (canWrite.value) ui.setAction({ label: t('tasks.action.new'), fn: openCreate })
  await batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div class="card">
      <div class="task-bar">
        <div class="chips">
          <button v-for="f in filters" :key="f.key" class="cat-chip" :class="{ on: filter === f.key }" @click="filter = f.key">
            {{ f.label }} ({{ f.count }})
          </button>
        </div>
        <div class="actions">
          <el-button size="small" @click="load">{{ $t('tasks.action.refresh') }}</el-button>
          <el-button v-if="canWrite" size="small" :type="batchMode ? 'warning' : ''" @click="toggleBatchMode">{{ batchMode ? $t('tasks.action.exitBatch') : $t('tasks.action.batch') }}</el-button>
          <el-button v-if="isOwner" size="small" type="primary" plain @click="openGenerate">{{ $t('tasks.action.generatePlan') }}</el-button>
        </div>
      </div>
      <div class="hint-text" style="margin-top:4px">
        {{ $t('tasks.hint.planIntro') }}
      </div>
      <div class="today-strip">
        <span>{{ $t('tasks.label.todayOnDuty') }}</span>
        <button v-for="p in todayPeople" :key="p.id" class="person-mini" @click="filterByPerson(p.id)">{{ p.name }}</button>
        <span v-if="!todayPeople.length" class="hint-text">{{ $t('tasks.label.noSchedule') }}</span>
        <el-button text type="primary" size="small" @click="goSchedule">{{ $t('tasks.action.goSchedule') }}</el-button>
      </div>
    </div>

    <div v-if="assigneeFilter || dateFilter" class="card scope-banner">
      {{ $t('tasks.scope.current', { person: assigneeFilter ? assigneeName(assigneeFilter) : $t('tasks.scope.allPeople'), date: dateFilter || $t('tasks.scope.allDates') }) }}
      <el-button text type="primary" size="small" @click="clearScope">{{ $t('tasks.action.clearFilter') }}</el-button>
    </div>

    <div v-if="batchMode && selected.length" class="card batch-bar">
      <span>{{ $t('tasks.batch.selected', { n: selected.length }) }}</span>
      <div class="actions">
        <el-button size="small" type="primary" @click="batchDone">{{ $t('tasks.action.batchDone') }}</el-button>
        <el-button size="small" @click="openBatchDate">{{ $t('tasks.action.batchReschedule') }}</el-button>
        <el-button size="small" @click="batchSkip">{{ $t('tasks.action.batchSkip') }}</el-button>
        <el-button v-if="isOwner" size="small" type="danger" plain @click="batchDelete">{{ $t('tasks.action.batchDelete') }}</el-button>
        <el-button size="small" text @click="selected = []">{{ $t('tasks.action.clearSelection') }}</el-button>
      </div>
    </div>

    <div class="card">
      <h3>
        <span>📋 {{ $t('tasks.tpl.title') }} <span class="hint">{{ $t('tasks.tpl.subtitle') }}</span></span>
        <span>
          <el-button size="small" @click="showTemplates = !showTemplates">{{ showTemplates ? $t('tasks.action.collapse') : $t('tasks.action.expand') }}</el-button>
          <el-button v-if="isOwner" size="small" @click="openTplCreate">{{ $t('tasks.action.addTpl') }}</el-button>
          <el-button v-if="isOwner" size="small" type="danger" plain @click="restoreTpl">{{ $t('tasks.action.restoreDefault') }}</el-button>
        </span>
      </h3>
      <div v-if="showTemplates && isMobile" class="m-card-list">
        <MobileCard v-for="row in templates" :key="row.id" :title="row.title" :subtitle="enumLabel('logType', row.type)">
          <template #badges>
            <span class="badge" :class="row.active ? 'ok' : ''">{{ row.active ? $t('tasks.tpl.enabled') : $t('tasks.tpl.disabled') }}</span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('tasks.col.startDays') }}</dt>
              <dd>{{ $t('tasks.unit.days', { n: row.offset_days }) }}</dd>
            </div>
            <div>
              <dt>{{ $t('tasks.col.repeat') }}</dt>
              <dd>{{ row.repeat_days ? $t('tasks.tpl.everyDays', { n: row.repeat_days }) : $t('tasks.tpl.once') }}</dd>
            </div>
            <div>
              <dt>{{ $t('tasks.col.untilDays') }}</dt>
              <dd>{{ row.until_days ?? '—' }}</dd>
            </div>
            <div v-if="row.note" class="m-card__wide">
              <dt>{{ $t('tasks.col.note') }}</dt>
              <dd>{{ row.note }}</dd>
            </div>
          </dl>
          <template v-if="isOwner" #actions>
            <el-button @click="openTplEdit(row)">{{ $t('tasks.action.edit') }}</el-button>
            <el-button @click="copyTpl(row)">{{ $t('tasks.action.copy') }}</el-button>
            <el-button type="danger" plain @click="delTpl(row)">{{ $t('tasks.action.deleteShort') }}</el-button>
          </template>
        </MobileCard>
        <div v-if="!templates.length" class="empty">{{ $t('tasks.tpl.empty') }}</div>
      </div>
      <div v-else-if="showTemplates" class="table-wrap">
        <el-table :data="templates" size="small">
          <el-table-column prop="title" :label="$t('tasks.col.task')" min-width="120" />
          <el-table-column :label="$t('tasks.col.type')" width="80"><template #default="{ row }">{{ enumLabel('logType', row.type) }}</template></el-table-column>
          <el-table-column :label="$t('tasks.col.startDays')" width="90"><template #default="{ row }">{{ $t('tasks.unit.days', { n: row.offset_days }) }}</template></el-table-column>
          <el-table-column :label="$t('tasks.col.repeat')" width="110">
            <template #default="{ row }">{{ row.repeat_days ? $t('tasks.tpl.everyDays', { n: row.repeat_days }) : $t('tasks.tpl.once') }}</template>
          </el-table-column>
          <el-table-column :label="$t('tasks.col.untilDays')" width="90"><template #default="{ row }">{{ row.until_days ?? '—' }}</template></el-table-column>
          <el-table-column prop="note" :label="$t('tasks.col.note')" min-width="160" />
          <el-table-column :label="$t('tasks.col.enabled')" width="80">
            <template #default="{ row }"><span class="badge" :class="row.active ? 'ok' : ''">{{ row.active ? $t('tasks.tpl.enabled') : $t('tasks.tpl.disabled') }}</span></template>
          </el-table-column>
          <el-table-column v-if="isOwner" :label="$t('tasks.col.op')" width="180">
            <template #default="{ row }">
              <el-button size="small" @click="openTplEdit(row)">{{ $t('tasks.action.edit') }}</el-button>
              <el-button size="small" @click="copyTpl(row)">{{ $t('tasks.action.copy') }}</el-button>
              <el-button size="small" type="danger" plain @click="delTpl(row)">{{ $t('tasks.action.deleteShort') }}</el-button>
            </template>
          </el-table-column>
          <template #empty><div class="empty">{{ $t('tasks.tpl.empty') }}</div></template>
        </el-table>
      </div>
    </div>

    <div v-if="loading" v-loading="true" style="min-height:140px"></div>
    <template v-else>
      <!-- 加载失败 ≠ 没有任务：必须区分，否则长工会以为活干完了 -->
    <div v-if="loadError" class="card">
      <div class="empty">
        <div class="big">📶</div>
        <div>{{ loadError }}</div>
        <el-button size="small" type="primary" style="margin-top:10px" :loading="loading" @click="load">{{ $t('tasks.action.retry') }}</el-button>
      </div>
    </div>
    <div v-else-if="listReady && !groups.length" class="card"><div class="empty"><div class="big">✅</div>{{ emptyText }}</div></div>
      <div v-for="g in groups" :key="g.key" class="card" :class="'group-' + g.cls">
        <h3>{{ g.label }} <span class="hint">{{ $t('tasks.unit.items', { n: g.items.length }) }}</span></h3>
        <div v-for="t in g.items" :key="t.id" :id="'task-' + t.id" class="task-item" :class="{ done: t.status === 'done', skipped: t.status === 'skipped', highlight: t.id === highlightId }">
          <el-checkbox v-if="batchMode" class="task-check" :model-value="selected.includes(t.id)" :disabled="!canWrite || !canAct(t)" @change="toggleSelect(t.id)" />
          <el-checkbox class="task-check" :model-value="t.status === 'done'" :disabled="!canWrite || !canAct(t)" @change="toggle(t)" :title="$t('tasks.action.complete')" />
          <div class="task-body">
            <div class="task-title">
              <span class="tag type-tag">{{ enumLabel('logType', t.type) }}</span>
              <span v-if="t.truss" class="badge" style="background:var(--bg);color:var(--muted)">{{ t.truss }}</span>
              <span :class="{ ok: t.status === 'done' }">{{ t.title }}</span>
              <span v-if="+t.priority" class="badge warn">{{ $t('tasks.label.important') }}</span>
              <span v-if="t.log_id" class="badge ok">{{ $t('tasks.label.logged') }}</span>
              <span v-if="t.status === 'skipped'" class="badge" :title="t.skip_reason || ''">{{ t.skip_reason ? $t('tasks.label.skippedWithReason', { reason: t.skip_reason }) : $t('tasks.label.skipped') }}</span>
            </div>
            <div class="task-meta">
              <span :class="{ 'overdue-text': t.status === 'pending' && t.due_date < todayStr }">{{ dueLabel(t.due_date) }}</span>
              <span v-if="varietyName(t.variety_id)">· {{ varietyName(t.variety_id) }}</span>
              <span v-if="t.assignee_id">· {{ $t('tasks.label.assignee') }} {{ assigneeName(t.assignee_id) }}</span>
              <span v-if="t.done_by">· {{ $t('tasks.label.doneBy', { name: t.done_by }) }}</span>
              <span v-if="taskPhotos(t).length" class="photo-tag" @click="openTaskPhotos(t)">📷{{ taskPhotos(t).length }}</span>
              <span v-if="t.note">· {{ t.note }}</span>
            </div>
          </div>
          <div v-if="canWrite" class="task-ops">
            <el-button v-if="t.status === 'pending' && canAct(t)" size="small" text type="primary" @click="openComplete(t)">{{ $t('tasks.action.completeInv') }}</el-button>
            <el-button v-if="t.status === 'pending' && canAct(t)" size="small" text @click="skip(t)">{{ $t('tasks.action.skip') }}</el-button>
            <el-button v-if="canWrite" size="small" text @click="goHandover(t)">{{ $t('tasks.action.handover') }}</el-button>
            <el-button v-if="canWrite" size="small" text @click="openEdit(t)">{{ $t('tasks.action.edit') }}</el-button>
            <el-button v-if="isOwner" size="small" text type="danger" @click="remove(t)">{{ $t('tasks.action.deleteShort') }}</el-button>
          </div>
        </div>
      </div>
    </template>

    <el-dialog v-model="dialogVisible" :title="form.id ? $t('tasks.dlg.edit') : $t('tasks.dlg.create')" width="540px">
      <div class="form-grid">
        <div class="field full"><label>{{ $t('tasks.form.title') }}</label><el-input v-model="form.title" :placeholder="$t('tasks.form.titlePh')" /></div>
        <div class="field"><label>{{ $t('tasks.form.type') }}</label>
          <el-select v-model="form.type" style="width:100%">
            <el-option v-for="t in TASK_TYPES" :key="t" :value="t" :label="enumLabel('logType', t)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('tasks.form.dueDate') }}</label>
          <el-date-picker v-model="form.due_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
        </div>
        <div class="field"><label>{{ $t('tasks.form.variety') }}</label>
          <el-select v-model="form.variety_id" clearable :placeholder="$t('tasks.form.varietyPh')" style="width:100%">
            <el-option v-for="v in varieties" :key="v.id" :value="v.id" :label="v.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('tasks.form.truss') }}</label><el-input v-model="form.truss" :placeholder="$t('tasks.form.trussPh')" /></div>
        <div class="field"><label>{{ $t('tasks.form.assignee') }}</label>
          <el-select v-model="form.assignee_id" clearable :placeholder="$t('tasks.form.assigneePh')" style="width:100%" :disabled="!isOwner">
            <el-option v-for="m in assignableMembers" :key="m.id" :value="m.id"
                       :label="m.username + (m.role === 'owner' ? $t('tasks.form.ownerSuffix') : '')" />
          </el-select>
          <div v-if="members.some(m => m.role === 'viewer')" class="hint-text">{{ $t('tasks.form.viewerHint') }}</div>
        </div>
        <div class="field"><label>{{ $t('tasks.label.important') }}</label>
          <el-switch v-model="form.priority" :active-value="1" :inactive-value="0" />
        </div>
        <template v-if="!form.id">
          <div class="field"><label>{{ $t('tasks.form.repeatDays') }}</label><el-input-number v-model="form.repeat_days" :min="0" :controls="false" style="width:100%" /></div>
          <div class="field"><label>{{ $t('tasks.form.repeatUntil') }}</label><el-date-picker v-model="form.repeat_until" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled="!form.repeat_days" /></div>
        </template>
        <div class="field full"><label>{{ $t('tasks.form.note') }}</label><el-input v-model="form.note" :placeholder="$t('tasks.form.notePh')" /></div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('tasks.action.cancel') }}</el-button>
        <el-button type="primary" @click="save">{{ $t('tasks.action.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="completeVisible" :title="$t('tasks.dlg.complete')" width="500px">
      <div v-if="completeTask" class="form-grid">
        <div class="field full"><label>{{ $t('tasks.form.task') }}</label><el-input :model-value="completeTask.title" readonly /></div>
        <div class="field full" v-if="!completeTask.log_id">
          <el-checkbox v-model="completeForm.log">{{ $t('tasks.form.syncLog') }}</el-checkbox>
        </div>
        <div class="field full">
          <label>{{ $t('tasks.form.photoLabel') }}</label>
          <input class="file-input" type="file" accept="image/*" capture="environment" multiple @change="onCompleteFiles" />
          <div v-if="completeFiles.length" class="hint-text">{{ $t('tasks.form.photoCount', { n: completeFiles.length }) }}</div>
        </div>
        <div class="field full">
          <label>{{ $t('tasks.form.invLabel') }}</label>
          <el-select v-model="completeForm.inv" clearable :placeholder="$t('tasks.form.invPh')" style="width:100%">
            <el-option v-for="i in inventory" :key="i.id" :value="i.id"
                       :label="$t('tasks.form.stockSuffix', { name: i.name, stock: i.stock, unit: i.unit })" />
          </el-select>
        </div>
        <template v-if="completeForm.inv">
          <div class="field"><label>{{ $t('tasks.form.qtyLabel', { unit: invItem?.unit }) }}</label><el-input-number v-model="completeForm.qty" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
          <div v-if="isOwner" class="field"><label>{{ $t('tasks.form.amount') }}</label><el-input :model-value="fmtMoney(usageAmount)" readonly /></div>
        </template>
      </div>
      <template #footer>
        <el-button @click="completeVisible = false">{{ $t('tasks.action.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="doComplete">{{ $t('tasks.action.confirmComplete') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="skipVisible" :title="skipBatch ? $t('tasks.dlg.skipBatch', { n: selected.length }) : $t('tasks.dlg.skipSingle')" width="440px">
      <div v-if="!skipBatch && skipTarget" class="hint-text" style="margin-bottom:10px">
        {{ $t('tasks.dlg.skipHint', { title: skipTarget.title }) }}
      </div>
      <div v-else-if="skipBatch" class="hint-text" style="margin-bottom:10px">{{ $t('tasks.dlg.skipBatchHint') }}</div>
      <el-input v-model="skipReason" type="textarea" :rows="2" maxlength="200" show-word-limit
                :placeholder="$t('tasks.form.skipReasonPh')" />
      <template #footer>
        <el-button @click="skipVisible = false">{{ $t('tasks.action.cancel') }}</el-button>
        <el-button type="warning" @click="confirmSkip">{{ $t('tasks.action.confirmSkip') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="taskPhotoVisible" :title="$t('tasks.dlg.photos', { title: taskPhotoTitle })" width="620px">
      <div v-if="taskPhotoList.length" class="task-photos">
        <div v-for="m in taskPhotoList" :key="m.id" class="task-photo">
          <img :src="mediaUrl(m.path)" :alt="m.note || ''" loading="lazy">
          <div class="task-photo-meta">{{ m.date }}</div>
        </div>
      </div>
      <div v-else class="empty">{{ $t('tasks.dlg.noPhotos') }}</div>
    </el-dialog>

    <el-dialog v-model="genVisible" :title="$t('tasks.dlg.generate')" width="460px">
      <div class="form-grid">
        <div class="field full"><label>{{ $t('tasks.form.genBase') }}</label>
          <el-select v-model="genVariety" style="width:100%">
            <el-option :label="$t('tasks.form.genWhole')" value="" />
            <el-option v-for="v in varieties" :key="v.id" :value="v.id"
                       :label="$t('tasks.form.genVariety', { name: v.name, date: v.plant_date || '—' })" />
          </el-select>
        </div>
        <div class="field full">
          <div class="hint-text">{{ $t('tasks.hint.genIntro') }}</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="genVisible = false">{{ $t('tasks.action.cancel') }}</el-button>
        <el-button type="primary" @click="doGenerate">{{ $t('tasks.action.generate') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="tplVisible" :title="tplForm.id ? $t('tasks.dlg.tplEdit') : $t('tasks.dlg.tplCreate')" width="520px">
      <div class="form-grid">
        <div class="field"><label>{{ $t('tasks.form.tplTitle') }}</label><el-input v-model="tplForm.title" :placeholder="$t('tasks.form.tplTitlePh')" /></div>
        <div class="field"><label>{{ $t('tasks.form.tplKey') }}</label><el-input v-model="tplForm.key" :placeholder="$t('tasks.form.tplKeyPh')" /></div>
        <div class="field"><label>{{ $t('tasks.form.type') }}</label>
          <el-select v-model="tplForm.type" style="width:100%">
            <el-option v-for="t in TASK_TYPES" :key="t" :value="t" :label="enumLabel('logType', t)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('tasks.form.offsetDays') }}</label><el-input-number v-model="tplForm.offset_days" :min="0" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('tasks.form.repeatDaysTpl') }}</label><el-input-number v-model="tplForm.repeat_days" :min="1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('tasks.form.untilDays') }}</label><el-input-number v-model="tplForm.until_days" :min="0" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('tasks.col.enabled') }}</label><el-switch v-model="tplForm.active" :active-value="1" :inactive-value="0" /></div>
        <div class="field full"><label>{{ $t('tasks.col.note') }}</label><el-input v-model="tplForm.note" /></div>
      </div>
      <template #footer>
        <el-button @click="tplVisible = false">{{ $t('tasks.action.cancel') }}</el-button>
        <el-button type="primary" @click="saveTpl">{{ $t('tasks.action.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="batchDateVisible" :title="$t('tasks.dlg.batchDate')" width="360px">
      <div class="field"><label>{{ $t('tasks.form.newDate') }}</label><el-date-picker v-model="batchDate" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <template #footer>
        <el-button @click="batchDateVisible = false">{{ $t('tasks.action.cancel') }}</el-button>
        <el-button type="primary" @click="applyBatchDate">{{ $t('tasks.action.apply') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.task-bar { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
.today-strip { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-top: 8px; font-size: 12px; color: var(--muted); }
.person-mini { border: 1px solid #bbf7d0; background: #f0fdf4; color: #166534; border-radius: 999px; padding: 2px 10px; min-height: 40px; font-size: 12.5px; cursor: pointer; }
.scope-banner { background: #eff6ff; border-color: #bfdbfe; color: #1d4ed8; font-size: 13px; }
.task-item.highlight { background: #fffbeb; border-radius: 8px; box-shadow: inset 3px 0 #f59e0b; }
.chips { display: flex; flex-wrap: wrap; }
.actions { display: flex; gap: 8px; flex-wrap: wrap; }
.hint-text { font-size: 12px; color: var(--muted); }
.batch-bar { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; background: var(--primary-soft); border-color: var(--primary); font-size: 13px; }
.task-item { display: flex; gap: 8px; align-items: flex-start; padding: 10px 0; border-bottom: 1px dashed var(--line); }
.task-item:last-child { border-bottom: none; }
.task-check { margin-top: 2px; flex-shrink: 0; }
.task-body { flex: 1; min-width: 0; }
.task-title { font-size: 14px; font-weight: 600; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.task-title .ok { text-decoration: line-through; color: var(--muted); }
.task-meta { font-size: 12px; color: var(--muted); margin-top: 2px; overflow-wrap: anywhere; }
.overdue-text { color: var(--red); font-weight: 600; }
.type-tag { background: var(--primary-soft); color: var(--primary-dark); }
.task-ops { display: flex; gap: 2px; flex-shrink: 0; align-items: center; flex-wrap: wrap; justify-content: flex-end; }
.group-overdue { border-left: 3px solid var(--red); }
.group-today { border-left: 3px solid var(--primary); }
.task-item.done .task-title { font-weight: 500; }
.task-item.skipped .task-title { opacity: .55; }
.file-input { font-size: 13px; }
.photo-tag { display: inline-flex; padding: 1px 8px; border-radius: 12px; background: var(--primary-soft); color: var(--primary-dark); font-size: 12px; cursor: pointer; }
.task-photos { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 10px; }
.task-photo { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
.task-photo img { width: 100%; height: 120px; object-fit: cover; display: block; }
.task-photo-meta { font-size: 11px; color: var(--muted); padding: 4px 8px; }
@media (max-width: 760px) {
  .task-item { gap: 6px; }
  .task-ops { flex-direction: column; align-items: flex-end; }
}
</style>
