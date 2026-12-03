<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus/es/components/message/index'
import client from '../api/client'
import { uploadMedia } from '../api/media'
import { useAuthStore } from '../stores/auth'
import { useBatchStore } from '../stores/batch'
import { ENV_SLOTS, LOG_TYPES } from '../utils/constants'
import { enumLabel } from '../i18n'
import { useI18n } from 'vue-i18n'

const { t, locale } = useI18n()
const auth = useAuthStore()
const batchStore = useBatchStore()
const router = useRouter()

const tasks = ref([])
const env = ref([])
const treatments = ref([])
const harvests = ref([])
const logs = ref([])
const members = ref([])
const loading = ref(false)

function localToday() {
  const d = new Date()
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}
const dateStr = ref(localToday())
const dayLabel = computed(() => new Date().toLocaleDateString(locale.value === 'zh' ? 'zh-CN' : 'en-US', { month: 'long', day: 'numeric', weekday: 'long' }))
const myId = computed(() => auth.user?.id || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(auth.activeFarm?.role || ''))
const batchId = computed(() => batchStore.currentId)
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return t('myday.greeting.dawn')
  if (h < 11) return t('myday.greeting.morning')
  if (h < 14) return t('myday.greeting.noon')
  if (h < 18) return t('myday.greeting.afternoon')
  return t('myday.greeting.evening')
})

async function load() {
  if (!batchId.value) return
  loading.value = true
  try {
    const q = { params: { batch: batchId.value } }
    const [t, e, p, h, l, m] = await Promise.all([
      client.get('/tasks', q),
      client.get('/environment', q),
      client.get('/pest_treatments', q),
      client.get('/harvests', q),
      client.get('/logs', q),
      client.get('/farms/' + auth.activeFarmId + '/members')
    ])
    tasks.value = t.data
    env.value = e.data
    treatments.value = p.data
    harvests.value = h.data
    logs.value = l.data
    members.value = m.data
    dateStr.value = localToday()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || t('myday.msg.load_failed'))
  } finally {
    loading.value = false
  }
}

const pendingTasks = computed(() => tasks.value.filter(t => t.status !== 'done' && t.status !== 'skipped'))
const visibleTasks = computed(() => pendingTasks.value.filter(t =>
  auth.isAdmin || !t.assignee_id || t.assignee_id === myId.value
))
const todayTasks = computed(() => visibleTasks.value
  .filter(t => !t.due_date || t.due_date <= dateStr.value)
  .sort((a, b) => String(a.due_date || '').localeCompare(String(b.due_date || ''))))
const laterTasks = computed(() => visibleTasks.value
  .filter(t => t.due_date && t.due_date > dateStr.value)
  .sort((a, b) => a.due_date.localeCompare(b.due_date))
  .slice(0, 4))

const envToday = computed(() => env.value.filter(e => e.date === dateStr.value))
const missingSlots = computed(() => ENV_SLOTS.filter(s => !envToday.value.some(e => e.slot === s)))
const safetyRows = computed(() => treatments.value
  .filter(t => t.safe_until && t.safe_until >= dateStr.value)
  .sort((a, b) => a.safe_until.localeCompare(b.safe_until)))
const myLogsToday = computed(() => logs.value.filter(l => l.date === dateStr.value && l.created_by === myId.value))
const myEnvToday = computed(() => env.value.filter(e => e.date === dateStr.value && e.created_by === myId.value))
const myHarvestsToday = computed(() => harvests.value.filter(h => h.date === dateStr.value && h.created_by === myId.value))
const myRecordCount = computed(() => myLogsToday.value.length + myEnvToday.value.length + myHarvestsToday.value.length)

function assigneeName(id) {
  if (!id) return t('myday.unassigned')
  const m = members.value.find(x => x.user_id === id || x.id === id)
  return m?.username || m?.display_name || t('myday.member')
}
function isOverdue(t) {
  return t.due_date && t.due_date < dateStr.value
}

/* ---------- 完成任务 + 拍照 ---------- */
const completeVisible = ref(false)
const completing = ref(false)
const curTask = ref(null)
const completeInput = ref(null)
const completeForm = ref({ note: '', log: true, files: [] })

function openComplete(t) {
  curTask.value = t
  completeForm.value = { note: '', log: true, files: [] }
  completeVisible.value = true
}
function onFiles(e) {
  completeForm.value.files = Array.from(e.target.files || []).slice(0, 3)
}
async function saveComplete() {
  const t = curTask.value
  if (!t) return
  if (completing.value) return      // 防双击：连点两次会生成两条农事记录
  completing.value = true
  try {
    let logId = t.log_id || ''
    if (completeForm.value.log && !logId) {
      const detail = t.title + (completeForm.value.note ? '：' + completeForm.value.note : '')
      const r = await client.post('/logs', {
        batch_id: batchId.value,
        date: dateStr.value,
        type: LOG_TYPES.includes(t.type) ? t.type : '其他',
        detail
      })
      logId = r.data.id
    }
    // 审计 H11：以前先传照片再落完成状态，棚里弱网下照片一失败任务就永远完不成
    // （日志已建、状态没落）。改成「先落完成，照片最后传、逐张失败不阻塞」，
    // 与 TasksView 的顺序保持一致。
    await client.put('/tasks/' + t.id, {
      status: 'done',
      done_at: dateStr.value,
      done_by: auth.user?.username || '',
      log_id: logId
    })
    completeVisible.value = false
    ElMessage.success(t('myday.msg.done_saved'))
    await load()
    // 照片最后传：单张失败只提示，不影响「活已干完」的事实
    const files = completeForm.value.files.slice()
    if (files.length) {
      let failed = 0
      for (const f of files) {
        try {
          await uploadMedia(f, { batch: batchId.value, task: t.id })
        } catch { failed++ }
      }
      if (failed) ElMessage.warning(t('myday.msg.photos_failed', { n: failed }))
      await load()
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('myday.msg.save_failed'))
  } finally {
    completing.value = false
  }
}

onMounted(load)
watch(() => batchStore.currentId, load)
</script>

<template>
  <div class="myday" v-loading="loading">
    <section class="hero">
      <div>
        <div class="hello">☀️ {{ $t('myday.hello', { greeting, name: auth.user?.username || $t('myday.fallback_user') }) }}</div>
        <h2>{{ dayLabel }}</h2>
        <p class="hint">{{ auth.activeFarm?.name || $t('myday.fallback_farm') }} · {{ batchStore.current?.name || $t('myday.fallback_batch') }}</p>
      </div>
      <el-button type="primary" size="large" @click="router.push('/handover')">🔁 {{ $t('myday.to_handover') }}</el-button>
    </section>

    <div class="quick-stats">
      <div class="stat"><b>{{ todayTasks.length }}</b><span>{{ $t('myday.stats.today') }}</span></div>
      <div class="stat"><b>{{ missingSlots.length }}</b><span>{{ $t('myday.stats.env_missing') }}</span></div>
      <div class="stat"><b>{{ safetyRows.length }}</b><span>{{ $t('myday.stats.safety') }}</span></div>
      <div class="stat"><b>{{ myRecordCount }}</b><span>{{ $t('myday.stats.my_records') }}</span></div>
    </div>

    <section class="card">
      <div class="card-head">
        <h3>{{ $t('myday.tasks.title') }}</h3>
        <span class="muted">{{ $t('myday.count_items', { n: todayTasks.length }) }}</span>
      </div>
      <div v-if="!todayTasks.length" class="empty">
        {{ $t('myday.tasks.empty') }}
      </div>
      <div v-for="t in todayTasks" :key="t.id" class="task-row">
        <div class="task-main">
          <div class="task-title">{{ t.title }}</div>
          <div class="task-meta">
            {{ enumLabel('logType', t.type) || $t('myday.type_farm') }} · {{ t.assignee_id ? $t('myday.assignee_name', { name: assigneeName(t.assignee_id) }) : $t('myday.unassigned') }}
            <span v-if="isOverdue(t)" class="overdue">{{ $t('myday.overdue_date', { date: t.due_date }) }}</span>
          </div>
        </div>
        <el-button v-if="canWrite" type="primary" size="large" class="done-btn" @click="openComplete(t)">{{ $t('myday.complete_btn') }}</el-button>
      </div>
      <div v-if="laterTasks.length" class="later">
        <div class="later-title">{{ $t('myday.later_title') }}</div>
        <div v-for="t in laterTasks" :key="t.id" class="later-row">
          <span>{{ t.due_date?.slice(5) }}</span>{{ t.title }}
        </div>
      </div>
    </section>

    <section class="card">
      <div class="card-head">
        <h3>{{ $t('myday.env.title') }}</h3>
        <span class="muted">{{ missingSlots.length ? $t('myday.env.missing_slots', { n: missingSlots.length }) : $t('myday.env.all_done') }}</span>
      </div>
      <div class="slot-row">
        <span v-for="s in ENV_SLOTS" :key="s" class="slot-chip" :class="{ done: !missingSlots.includes(s) }">
          {{ enumLabel('envSlot', s) }} {{ missingSlots.includes(s) ? $t('myday.env.not_recorded') : '✓' }}
        </span>
      </div>
      <p class="hint">{{ $t('myday.env.hint') }}</p>
      <div v-if="canWrite" class="row-actions">
        <el-button size="large" @click="router.push('/environment')">{{ $t('myday.env.go_env') }}</el-button>
        <el-button size="large" @click="router.push('/pests')">{{ $t('myday.env.go_pests') }}</el-button>
      </div>
    </section>

    <section v-if="safetyRows.length" class="card safety-card">
      <div class="card-head">
        <h3>{{ $t('myday.safety.title') }}</h3>
        <span class="muted">{{ $t('myday.safety.hint') }}</span>
      </div>
      <div v-for="r in safetyRows" :key="r.id" class="safety-row">
        <b>{{ r.product }}</b>
        <span>{{ r.pest_name || $t('myday.unmarked') }}</span>
        <span class="pill">{{ $t('myday.safety.harvest_on', { date: r.safe_until }) }}</span>
      </div>
    </section>

    <section class="card">
      <div class="card-head">
        <h3>{{ $t('myday.records.title') }}</h3>
        <span class="muted">{{ $t('myday.count_records', { n: myRecordCount }) }}</span>
      </div>
      <div v-if="!myRecordCount" class="empty">{{ $t('myday.records.empty') }}</div>
      <div class="record-list">
        <div v-for="l in myLogsToday" :key="l.id" class="record-row">
          <span class="tag">{{ enumLabel('logType', l.type) }}</span>
          <span class="record-text">{{ l.detail }}</span>
          <span class="time">{{ l.created_at?.slice(11, 16) || '' }}</span>
        </div>
        <div v-for="e in myEnvToday" :key="e.id" class="record-row">
          <span class="tag env">{{ $t('myday.tag_env') }}</span>
          <span class="record-text">{{ e.date }} {{ enumLabel('envSlot', e.slot) }} {{ e.temp }}℃ / {{ e.humidity }}%</span>
        </div>
        <div v-for="h in myHarvestsToday" :key="h.id" class="record-row">
          <span class="tag harvest">{{ $t('myday.tag_harvest') }}</span>
          <span class="record-text">{{ enumLabel('grade', h.grade) }} {{ h.weight }}kg</span>
        </div>
      </div>
    </section>

    <el-dialog v-model="completeVisible" :title="$t('myday.complete_btn')" width="480px">
      <div class="complete-task">{{ curTask?.title }}</div>
      <div class="field">
        <label>{{ $t('myday.form.note_label') }}</label>
        <el-input v-model="completeForm.note" type="textarea" :rows="2" :placeholder="$t('myday.form.note_ph')" />
      </div>
      <div class="field">
        <label>{{ $t('myday.form.photo_label') }}</label>
        <input ref="completeInput" class="file-input" type="file" accept="image/*" capture="environment" multiple @change="onFiles" />
        <div v-if="completeForm.files.length" class="hint">{{ $t('myday.form.selected', { n: completeForm.files.length }) }}</div>
      </div>
      <el-checkbox v-model="completeForm.log">{{ $t('myday.form.log_checkbox') }}</el-checkbox>
      <template #footer>
        <el-button @click="completeVisible = false">{{ $t('myday.cancel') }}</el-button>
        <el-button type="primary" :loading="completing" @click="saveComplete">{{ $t('myday.form.submit') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.myday { display: flex; flex-direction: column; gap: 14px; }
.hero {
  display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  background: linear-gradient(135deg, #ecfdf3 0%, #f7fdf5 60%, #effaf2 100%);
  border: 1px solid #cdebd7; border-radius: 18px; padding: 22px 24px;
}
.hello { font-size: 14px; color: #3f7a53; font-weight: 600; }
.hero h2 { font-size: 24px; margin: 4px 0 2px; color: #14351f; }
.hint { color: var(--muted); font-size: 13px; margin: 0; }
.quick-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.stat {
  background: #fff; border: 1px solid var(--line); border-radius: 14px;
  padding: 14px 16px; display: flex; flex-direction: column; gap: 2px;
}
.stat b { font-size: 26px; color: var(--primary-dark); line-height: 1.1; }
.stat span { font-size: 12px; color: var(--muted); }
.card { background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 18px 20px; }
.card-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 12px; }
.card-head h3 { font-size: 16px; }
.muted { color: var(--muted); font-size: 12px; }
.empty { color: var(--muted); font-size: 13px; padding: 14px 0; }
.task-row {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 12px 0; border-bottom: 1px dashed var(--line);
}
.task-row:last-child { border-bottom: none; }
.task-title { font-size: 15px; font-weight: 600; }
.task-meta { font-size: 12px; color: var(--muted); margin-top: 3px; }
.overdue { color: #dc2626; font-weight: 600; margin-left: 6px; }
.done-btn { min-height: 44px; flex-shrink: 0; }
.later { margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--line); }
.later-title { font-size: 12px; color: var(--muted); margin-bottom: 6px; }
.later-row { display: flex; gap: 10px; font-size: 13px; padding: 4px 0; color: #405246; }
.later-row span { color: var(--muted); width: 42px; flex-shrink: 0; }
.slot-row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
.slot-chip {
  padding: 8px 14px; border-radius: 20px; background: #fef3c7; color: #92400e;
  font-size: 13px; font-weight: 600;
}
.slot-chip.done { background: #dcfce7; color: #166534; }
.row-actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.safety-card { border-color: #fde68a; background: #fffdf5; }
.safety-row { display: flex; align-items: center; gap: 10px; padding: 7px 0; font-size: 13px; flex-wrap: wrap; }
.pill { background: #fee2e2; color: #b91c1c; border-radius: 12px; padding: 2px 9px; font-size: 12px; }
.record-row { display: flex; align-items: center; gap: 8px; padding: 7px 0; font-size: 13px; border-bottom: 1px dashed var(--line); }
.record-row:last-child { border-bottom: none; }
.record-text { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.time { color: var(--muted); font-size: 12px; }
.tag { background: #eef7f0; color: #2f6b42; border-radius: 8px; padding: 2px 8px; font-size: 12px; flex-shrink: 0; }
.tag.env { background: #e0f2fe; color: #075985; }
.tag.harvest { background: #fef3c7; color: #92400e; }
.complete-task { font-weight: 700; font-size: 16px; margin-bottom: 14px; }
.field { margin-bottom: 14px; }
.field label { display: block; font-size: 13px; color: var(--muted); margin-bottom: 6px; }
.file-input { font-size: 13px; }
@media (max-width: 760px) {
  .hero { padding: 16px; }
  .hero h2 { font-size: 20px; }
  .hero .el-button { width: 100%; }
  .quick-stats { grid-template-columns: repeat(2, 1fr); }
  .stat b { font-size: 22px; }
  .card { padding: 15px; }
  .task-row { flex-direction: column; align-items: stretch; }
  .done-btn { width: 100%; }
}
</style>
