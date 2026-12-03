<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import { useI18n } from 'vue-i18n'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useRouter, useRoute } from 'vue-router'
import { enumLabel } from '../i18n'

const { t } = useI18n()
const auth = useAuthStore()
const batchStore = useBatchStore()
const router = useRouter()
const route = useRoute()

const handovers = ref([])
const members = ref([])
const schedules = ref([])
const tasks = ref([])
const env = ref([])
const harvests = ref([])
const logs = ref([])
const treatments = ref([])
const loading = ref(false)
const saving = ref(false)

function localToday() {
  const d = new Date()
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}
const today = ref(localToday())
const form = ref({ date: today.value, to_user: '', todo: '', note: '', task_ids: [] })
const routeApplied = ref(false)

async function load() {
  loading.value = true
  try {
    const q = { params: { batch: batchStore.currentId } }
    const [h, m, sc] = await Promise.all([
      client.get('/handovers'),
      client.get('/farms/' + auth.activeFarmId + '/members'),
      client.get('/schedules')
    ])
    handovers.value = h.data
    members.value = m.data
    schedules.value = sc.data
    if (batchStore.currentId) {
      const [t, e, ha, l, p] = await Promise.all([
        client.get('/tasks', q),
        client.get('/environment', q),
        client.get('/harvests', q),
        client.get('/logs', q),
        client.get('/pest_treatments', q)
      ])
      tasks.value = t.data
      env.value = e.data
      harvests.value = ha.data
      logs.value = l.data
      treatments.value = p.data
    }
    today.value = localToday()
    applyQuery()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('handover.msg.load_failed'))
  } finally {
    loading.value = false
  }
}

const myId = computed(() => auth.user?.id || '')
const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const doneToday = computed(() => tasks.value.filter(t => t.status === 'done' && t.done_at === today.value))
const pendingToday = computed(() => tasks.value.filter(t => t.status !== 'done' && t.status !== 'skipped' && t.due_date && t.due_date <= today.value))
const taskOptions = computed(() => tasks.value
  .filter(t => t.status !== 'done' && t.status !== 'skipped')
  .slice()
  .sort((a, b) => String(a.due_date || '').localeCompare(String(b.due_date || ''))))
const todayWorkers = computed(() => {
  const map = {}
  schedules.value.filter(s => s.date === today.value).forEach(s => {
    if (!map[s.user_id]) map[s.user_id] = s.user_name || username(s.user_id)
  })
  return Object.values(map)
})
const envToday = computed(() => env.value.filter(e => e.date === today.value))
const harvestKg = computed(() => harvests.value
  .filter(h => h.date === today.value)
  .reduce((s, h) => s + Number(h.weight || 0), 0))
const treatToday = computed(() => treatments.value.filter(t => t.date === today.value))
const todayLogs = computed(() => logs.value
  .filter(l => l.date === today.value)
  .sort((a, b) => String(b.created_at || '').localeCompare(String(a.created_at || ''))))

function username(id) {
  if (!id) return '—'
  const m = members.value.find(x => x.id === id || x.user_id === id)
  return m?.username || t('handover.member')
}
function roleLabel(role) {
  return { owner: t('handover.role.owner'), editor: t('handover.role.editor'), viewer: t('handover.role.viewer') }[role] || role
}
function canDelete(h) {
  return auth.isAdmin || h.created_by === myId.value
}
function handoverTaskIds(h) {
  try {
    const arr = JSON.parse(h.task_ids || '[]')
    return Array.isArray(arr) ? arr : []
  } catch { return [] }
}
function taskById(id) {
  return tasks.value.find(t => t.id === id)
}
function applyQuery() {
  if (routeApplied.value) return
  routeApplied.value = true
  const q = route.query
  if (q.date) form.value.date = String(q.date)
  if (q.to && members.value.some(m => m.id === q.to || m.user_id === q.to)) form.value.to_user = String(q.to)
  if (q.task) {
    const t = tasks.value.find(x => x.id === q.task)
    if (t) {
      form.value.date = t.due_date || form.value.date
      form.value.task_ids = [t.id]
      if (!form.value.todo) form.value.todo = t.title + (t.note ? '：' + t.note : '')
      if (t.assignee_id && !form.value.to_user) form.value.to_user = t.assignee_id
    }
  }
}
function goTask(t) {
  router.push({ path: '/tasks', query: { date: t.due_date || today.value, assignee: t.assignee_id || '' } })
}
function goTaskById(id) {
  const t = taskById(id)
  if (t) router.push({ path: '/tasks', query: { date: t.due_date || today.value, assignee: t.assignee_id || '', task: id } })
  else router.push({ path: '/tasks', query: { task: id } })
}
function goSchedule() {
  router.push({ path: '/schedule' })
}

async function saveHandover() {
  if (!form.value.todo.trim()) { ElMessage.warning(t('handover.msg.todo_required')); return }
  saving.value = true
  try {
    const to = members.value.find(m => m.id === form.value.to_user)
    await client.post('/handovers', {
      date: form.value.date,
      to_user: form.value.to_user,
      to_name: to?.username || '',
      todo: form.value.todo.trim(),
      note: form.value.note.trim(),
      task_ids: JSON.stringify(form.value.task_ids || [])
    })
    form.value = { date: today.value, to_user: '', todo: '', note: '', task_ids: [] }
    ElMessage.success(t('handover.msg.saved'))
    await load()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('handover.msg.save_failed'))
  } finally {
    saving.value = false
  }
}

async function removeHandover(h) {
  try {
    if (!(await confirmAction(t('handover.msg.delete_confirm'), t('handover.msg.confirm_title'), { type: 'warning' }))) return
  } catch { return }
  try {
    await client.delete('/handovers/' + h.id)
    ElMessage.success(t('handover.msg.deleted'))
    await load()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('handover.msg.delete_failed'))
  }
}

onMounted(load)
watch(() => batchStore.currentId, load)
watch(() => route.query, () => {
  routeApplied.value = false
  applyQuery()
}, { deep: true })
</script>

<template>
  <div class="handover" v-loading="loading">
    <section class="card report">
      <div class="card-head">
        <div>
          <h3>{{ $t('handover.report.title', { date: today }) }}</h3>
          <p class="hint">{{ $t('handover.report.hint') }}</p>
        </div>
        <el-button size="large" @click="load">{{ $t('handover.refresh') }}</el-button>
      </div>
      <div class="stat-grid">
        <div class="stat"><b>{{ doneToday.length }}</b><span>{{ $t('handover.stats.done') }}</span></div>
        <div class="stat"><b>{{ pendingToday.length }}</b><span>{{ $t('handover.stats.pending') }}</span></div>
        <div class="stat"><b>{{ envToday.length }}</b><span>{{ $t('handover.stats.env') }}</span></div>
        <div class="stat"><b>{{ harvestKg.toFixed(1) }}</b><span>{{ $t('handover.stats.harvest_kg') }}</span></div>
        <div class="stat"><b>{{ treatToday.length }}</b><span>{{ $t('handover.stats.treat') }}</span></div>
        <div class="stat"><b>{{ todayLogs.length }}</b><span>{{ $t('handover.stats.logs') }}</span></div>
      </div>

      <div class="today-workers">
        <b>{{ $t('handover.workers.label') }}</b>
        <span v-for="name in todayWorkers" :key="name" class="worker-chip" @click="goSchedule">{{ name }}</span>
        <span v-if="!todayWorkers.length" class="muted">{{ $t('handover.workers.empty') }}</span>
        <el-button text type="primary" size="small" @click="goSchedule">{{ $t('handover.workers.to_schedule') }}</el-button>
      </div>

      <div v-if="pendingToday.length" class="alert">
        <b>{{ $t('handover.pending.label') }}</b>
        <span v-for="t in pendingToday" :key="t.id" class="alert-item clickable" @click="goTask(t)">{{ $t('handover.pending.item', { title: t.title, date: t.due_date }) }}</span>
        <el-button text type="primary" size="small" @click="$router.push('/tasks')">{{ $t('handover.pending.to_tasks') }}</el-button>
      </div>

      <div class="log-block">
        <div class="sub-title">{{ $t('handover.logs.title') }}</div>
        <div v-if="!todayLogs.length" class="empty">{{ $t('handover.logs.empty') }}</div>
        <div v-for="l in todayLogs" :key="l.id" class="log-row">
          <span class="tag">{{ enumLabel('logType', l.type) }}</span>
          <span class="log-text">{{ l.detail }}</span>
          <span class="who">{{ username(l.created_by) }} {{ l.created_at?.slice(11, 16) || '' }}</span>
        </div>
      </div>
    </section>

    <section v-if="canWrite" class="card">
      <div class="card-head"><h3>{{ $t('handover.form.title') }}</h3><span class="muted">{{ $t('handover.form.hint') }}</span></div>
      <div class="form-grid">
        <div class="field"><label>{{ $t('handover.form.date') }}</label><el-input v-model="form.date" type="date" /></div>
        <div class="field"><label>{{ $t('handover.form.to') }}</label>
          <el-select v-model="form.to_user" :placeholder="$t('handover.form.to_ph')" clearable style="width: 100%">
            <el-option v-for="m in members.filter(x => x.id !== myId)" :key="m.id"
                       :label="$t('handover.member_role', { name: m.username, role: roleLabel(m.role) })" :value="m.id" />
          </el-select>
        </div>
        <div class="field full"><label>{{ $t('handover.form.task_label') }}</label>
          <el-select v-model="form.task_ids" multiple filterable clearable :placeholder="$t('handover.form.task_ph')" style="width:100%">
            <el-option v-for="t in taskOptions" :key="t.id" :value="t.id"
                       :label="$t('handover.task_item', { title: t.title, date: t.due_date || $t('handover.no_date'), person: t.assignee_id ? username(t.assignee_id) : $t('handover.unassigned') })" />
          </el-select>
        </div>
        <div class="field full"><label>{{ $t('handover.form.todo_label') }}</label>
          <el-input v-model="form.todo" type="textarea" :rows="3" :placeholder="$t('handover.form.todo_ph')" />
        </div>
        <div class="field full"><label>{{ $t('handover.form.note_label') }}</label>
          <el-input v-model="form.note" type="textarea" :rows="2" :placeholder="$t('handover.form.note_ph')" />
        </div>
      </div>
      <el-button type="primary" size="large" :loading="saving" @click="saveHandover">{{ $t('handover.form.submit') }}</el-button>
    </section>

    <section class="card">
      <div class="card-head"><h3>{{ $t('handover.list.title') }}</h3><span class="muted">{{ $t('handover.count', { n: handovers.length }) }}</span></div>
      <div v-if="!handovers.length" class="empty">{{ $t('handover.list.empty') }}</div>
      <div v-for="h in handovers" :key="h.id" class="handover-row">
        <div class="handover-top">
          <span class="from">{{ h.from_name || username(h.from_user) }}</span>
          <span class="arrow">→</span>
          <span class="to">{{ h.to_name || username(h.to_user) || $t('handover.next_shift') }}</span>
          <span class="date">{{ h.date }}</span>
          <el-button v-if="canDelete(h)" text type="danger" size="small" @click="removeHandover(h)">{{ $t('handover.delete') }}</el-button>
        </div>
        <div class="handover-todo">{{ h.todo }}</div>
        <div v-if="handoverTaskIds(h).length" class="handover-tasks">
          {{ $t('handover.related_tasks') }}
          <button v-for="id in handoverTaskIds(h)" :key="id" class="task-chip" @click="goTaskById(id)">
            {{ taskById(id)?.title || $t('handover.view_task') }}
          </button>
        </div>
        <div v-if="h.note" class="handover-note">{{ h.note }}</div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.handover { display: flex; flex-direction: column; gap: 14px; }
.card { background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 18px 20px; }
.card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
.card-head h3 { font-size: 16px; }
.hint { color: var(--muted); font-size: 13px; margin: 3px 0 0; }
.muted { color: var(--muted); font-size: 12px; }
.stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(104px, 1fr)); gap: 8px; margin-bottom: 14px; }
.stat { background: #f8fbf8; border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; }
.stat b { display: block; font-size: 22px; color: var(--primary-dark); line-height: 1.1; }
.stat span { font-size: 12.5px; color: var(--muted); }
.alert {
  display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
  background: #fff7ed; border: 1px solid #fdba74; color: #9a3412;
  border-radius: 12px; padding: 10px 12px; font-size: 13px; margin-bottom: 14px;
}
.alert-item { background: #ffedd5; border-radius: 10px; padding: 2px 8px; }
.alert-item.clickable { cursor: pointer; }
.today-workers { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 13px; margin: 10px 0 12px; color: var(--muted); }
.worker-chip { background: #dcfce7; color: #166534; border-radius: 999px; padding: 2px 9px; font-size: 12px; cursor: pointer; }
.handover-tasks { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin-top: 5px; }
.task-chip { border: 1px solid #bbf7d0; background: #f0fdf4; color: #166534; border-radius: 999px; padding: 1px 8px; font-size: 11px; cursor: pointer; }
.log-block { border-top: 1px solid var(--line); padding-top: 12px; }
.sub-title { font-size: 13px; font-weight: 600; color: #405246; margin-bottom: 6px; }
.empty { color: var(--muted); font-size: 13px; padding: 8px 0; }
.log-row { display: flex; align-items: center; gap: 8px; font-size: 13px; padding: 6px 0; border-bottom: 1px dashed var(--line); }
.log-row:last-child { border-bottom: none; }
.log-text { flex: 1; }
.who { color: var(--muted); font-size: 12px; }
.tag { background: #eef7f0; color: #2f6b42; border-radius: 8px; padding: 2px 8px; font-size: 12px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
.field label { display: block; font-size: 13px; color: var(--muted); margin-bottom: 5px; }
.field.full { grid-column: 1 / -1; }
.handover-row { border-bottom: 1px dashed var(--line); padding: 10px 0; }
.handover-row:last-child { border-bottom: none; }
.handover-top { display: flex; align-items: center; gap: 7px; font-size: 13px; flex-wrap: wrap; }
.from { font-weight: 600; }
.arrow { color: var(--muted); }
.to { color: var(--primary-dark); font-weight: 600; }
.date { color: var(--muted); font-size: 12px; margin-left: auto; }
.handover-todo { font-size: 14px; margin-top: 5px; white-space: pre-wrap; }
.handover-note { font-size: 12px; color: var(--muted); margin-top: 3px; white-space: pre-wrap; }
@media (max-width: 760px) {
  .stat-grid { grid-template-columns: repeat(3, 1fr); }
  .form-grid { grid-template-columns: 1fr; }
  .card { padding: 15px; }
  .date { margin-left: 0; width: 100%; }
  .card-head { flex-direction: column; }
  .card-head .el-button { width: 100%; }
}
</style>
