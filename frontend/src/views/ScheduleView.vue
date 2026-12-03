<template>
  <div class="schedule-page" v-loading="loading">
    <section class="card today-card">
      <div class="today-head">
        <div>
          <h3>{{ $t('sched.today.title', { date: todayStr }) }}</h3>
          <p class="hint">{{ $t('sched.today.hint') }}</p>
        </div>
        <div class="actions">
          <el-button @click="goToday">{{ $t('sched.action.backToday') }}</el-button>
          <el-button v-if="canEdit" type="primary" @click="openAdd(todayStr)">{{ $t('sched.action.addToday') }}</el-button>
        </div>
      </div>
      <div class="today-people">
        <span class="today-label">{{ $t('sched.today.onDuty', { n: todayPeople.length }) }}</span>
        <button v-for="p in todayPeople" :key="p.user_id" class="person-pill" @click="openTodayPerson(p.user_id)">
          <b>{{ p.user_name }}</b>
          <small>{{ enumLabel('shiftRole', p.shift.role) || $t('sched.label.shiftFallback') }} {{ p.shift.start_time }}{{ p.shift.end_time ? '–' + p.shift.end_time : '' }}</small>
        </button>
        <span v-if="!todayPeople.length" class="empty-inline">{{ $t('sched.today.empty', { edit: canEdit ? $t('sched.today.emptyEdit') : '' }) }}</span>
        <el-button text type="primary" @click="goHandoverToday">{{ $t('sched.action.handoverToday') }}</el-button>
      </div>
    </section>

    <section class="card calendar-card">
      <div class="calendar-toolbar">
        <div class="month-nav">
          <el-button size="small" @click="prevMonth">‹</el-button>
          <b>{{ monthLabel }}</b>
          <el-button size="small" @click="nextMonth">›</el-button>
          <el-button size="small" text @click="goToday">{{ $t('sched.label.today') }}</el-button>
        </div>
        <span class="hint">{{ $t('sched.cal.hint', { mode: canEdit ? $t('sched.cal.hintEdit') : $t('sched.cal.hintView') }) }}</span>
      </div>
      <div class="week-row">
        <span v-for="w in weekdays" :key="w">{{ w }}</span>
      </div>
      <div class="calendar-grid">
        <div v-for="d in calendarDays" :key="d.date"
             class="cal-day" :class="{ other: !d.inMonth, today: d.isToday, weekend: d.isWeekend }"
             @click.self="onDayClick(d)">
          <div class="cal-date">
            <span>{{ d.day }}</span>
            <span v-if="d.isToday" class="today-badge">{{ $t('sched.label.today') }}</span>
          </div>
          <div class="shift-list">
            <button v-for="s in d.shifts.slice(0, 4)" :key="s.id" class="shift-chip"
                    :class="{ mine: s.user_id === auth.user?.id }" @click.stop="openPerson(s)">
              <b>{{ s.user_name || memberName(s.user_id) }}</b>
              <small>{{ enumLabel('shiftRole', s.role) || '' }} {{ s.start_time }}{{ s.end_time ? '–' + s.end_time : '' }}</small>
            </button>
            <button v-if="d.shifts.length > 4" class="more-shifts" @click.stop="openDay(d)">
              {{ $t('sched.cal.more', { n: d.shifts.length - 4 }) }}
            </button>
            <button v-if="d.shifts.length" class="shift-count narrow-only" @click.stop="openDay(d)">
              {{ d.shifts.length === 1 ? (d.shifts[0].user_name || memberName(d.shifts[0].user_id)) : $t('sched.cal.nPeople', { n: d.shifts.length }) }}
            </button>
            <button v-if="canEdit" class="add-shift" @click.stop="openAdd(d.date)">＋</button>
          </div>
        </div>
      </div>
    </section>

    <el-dialog v-model="shiftVisible" :title="shiftForm.id ? $t('sched.dlg.edit') : $t('sched.dlg.create')" width="min(520px, 94vw)">
      <div class="form-grid">
        <div class="field"><label>{{ $t('sched.form.date') }}</label><el-input v-model="shiftForm.date" type="date" /></div>
        <div class="field"><label>{{ $t('sched.form.person') }}</label>
          <!-- 需求 2026-11-30：人员名称改为自由输入，不再强制从系统账号下拉选择 -->
          <el-input v-model="shiftForm.user_name" style="width:100%" :placeholder="$t('sched.form.personPh')" />
          <div class="hint-text" style="margin-top:4px">{{ $t('sched.form.personHint') }}</div>
        </div>
        <div class="field"><label>{{ $t('sched.form.startTime') }}</label><el-input v-model="shiftForm.start_time" type="time" placeholder="08:00" /></div>
        <div class="field"><label>{{ $t('sched.form.endTime') }}</label><el-input v-model="shiftForm.end_time" type="time" placeholder="17:00" /></div>
        <div class="field"><label>{{ $t('sched.form.role') }}</label>
          <el-select v-model="shiftForm.role" style="width:100%">
            <el-option v-for="r in shiftRoles" :key="r" :value="r" :label="enumLabel('shiftRole', r)" />
          </el-select>
        </div>
        <div class="field full"><label>{{ $t('sched.form.note') }}</label><el-input v-model="shiftForm.note" :placeholder="$t('sched.form.notePh')" /></div>
      </div>
      <template #footer>
        <el-button @click="shiftVisible = false">{{ $t('sched.action.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="saveShift">{{ $t('sched.action.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="dayVisible" :title="$t('sched.dlg.day', { date: dayDate })" width="min(460px, 94vw)">
      <div class="day-list">
        <div v-for="s in dayShifts" :key="s.id" class="day-row" @click="openPerson(s)">
          <b>{{ s.user_name || memberName(s.user_id) }}</b>
          <span>{{ enumLabel('shiftRole', s.role) || $t('sched.label.shiftFallback') }} {{ s.start_time }}{{ s.end_time ? '–' + s.end_time : '' }}</span>
          <span v-if="s.note" class="hint">{{ s.note }}</span>
        </div>
        <div v-if="!dayShifts.length" class="empty">{{ $t('sched.dlg.noShifts') }}</div>
      </div>
    </el-dialog>

    <el-dialog v-model="personVisible" :title="personTitle" width="min(600px, 96vw)">
      <div v-if="person" class="person-panel">
        <div class="person-summary">
          <div><span>{{ $t('sched.form.date') }}</span><b>{{ person.date }}</b></div>
          <div><span>{{ $t('sched.form.role') }}</span><b>{{ enumLabel('shiftRole', person.shift.role) || $t('sched.label.shiftFallback') }}</b></div>
          <div><span>{{ $t('sched.form.time') }}</span><b>{{ person.shift.start_time }}{{ person.shift.end_time ? '–' + person.shift.end_time : '' }}</b></div>
        </div>
        <div v-if="person.shift.note" class="hint" style="margin-bottom:10px">{{ person.shift.note }}</div>
        <div class="person-actions">
          <el-button type="primary" plain @click="goTasks(person)">{{ $t('sched.action.viewTasks') }}</el-button>
          <el-button v-if="canEdit" @click="goTasks(person, true)">{{ $t('sched.action.assign') }}</el-button>
          <el-button @click="goHandover(person)">{{ $t('sched.action.handover') }}</el-button>
        </div>

        <div class="sub-title">{{ $t('sched.label.todayTasks') }} <span class="hint">{{ $t('sched.unit.items', { n: personTasks.length }) }}</span></div>
        <div v-if="!personTasks.length" class="empty">{{ $t('sched.dlg.noTasks') }}</div>
        <div v-for="t in personTasks" :key="t.id" class="person-task" @click="goTasks(person)">
          <span class="badge" :class="t.status === 'done' ? 'ok' : t.status === 'skipped' ? '' : 'warn'">
            {{ t.status === 'done' ? $t('sched.status.done') : t.status === 'skipped' ? $t('sched.status.skipped') : $t('sched.status.pending') }}
          </span>
          <b>{{ t.title }}</b>
          <span class="hint">{{ enumLabel('logType', t.type) }} · {{ t.due_date }}</span>
        </div>

        <div class="sub-title">{{ $t('sched.label.dayHandovers') }} <span class="hint">{{ $t('sched.unit.records', { n: personHandovers.length }) }}</span></div>
        <div v-if="!personHandovers.length" class="empty">{{ $t('sched.dlg.noHandovers') }}</div>
        <div v-for="h in personHandovers" :key="h.id" class="person-handover" @click="goHandoverPerson(h)">
          <div><b>{{ h.from_name || memberName(h.from_user) }}</b> → <b>{{ h.to_name || memberName(h.to_user) || $t('sched.label.nextShift') }}</b> <span class="hint">{{ h.date }}</span></div>
          <div>{{ h.todo }}</div>
        </div>

        <div v-if="canEdit" class="owner-actions">
          <el-button size="small" @click="openShiftEdit(person.shift)">{{ $t('sched.action.editShift') }}</el-button>
          <el-button size="small" type="danger" plain @click="deleteShift(person.shift)">{{ $t('sched.action.deleteShift') }}</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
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
import { enumLabel } from '../i18n'

const auth = useAuthStore()
const batchStore = useBatchStore()
const router = useRouter()
const { t } = useI18n()

const shifts = ref([])
const members = ref([])
const tasks = ref([])
const handovers = ref([])
const loading = ref(false)
const saving = ref(false)

const shiftVisible = ref(false)
const shiftForm = ref({})
const dayVisible = ref(false)
const dayDate = ref('')
const dayShifts = ref([])
const personVisible = ref(false)
const person = ref(null)
// 班次为存储枚举（值即 label，传给后端），显示层经 enum 字典映射
const shiftRoles = ['早班', '白班', '晚班', '全天', '临时']

const now = new Date()
const todayStr = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-' + String(now.getDate()).padStart(2, '0')
const monthAnchor = ref(new Date(now.getFullYear(), now.getMonth(), 1))
const weekdays = computed(() => [t('sched.week.mon'), t('sched.week.tue'), t('sched.week.wed'), t('sched.week.thu'), t('sched.week.fri'), t('sched.week.sat'), t('sched.week.sun')])

const role = computed(() => auth.activeFarm?.role || '')
const canEdit = computed(() => auth.isAdmin || role.value === 'owner')
const todayShifts = computed(() => shifts.value.filter(s => s.date === todayStr))
const todayPeople = computed(() => {
  const map = {}
  todayShifts.value.forEach(s => {
    const key = s.user_id || s.id
    if (!map[key]) map[key] = { user_id: s.user_id, user_name: s.user_name || memberName(s.user_id), shift: s }
  })
  return Object.values(map)
})
const monthLabel = computed(() => {
  const d = monthAnchor.value
  return t('sched.monthLabel', { y: d.getFullYear(), m: d.getMonth() + 1 })
})
const personTitle = computed(() => person.value ? (person.value.user_name + ' · ' + person.value.date) : t('sched.common.person'))
const personTasks = computed(() => {
  if (!person.value) return []
  return tasks.value
    .filter(t => t.assignee_id === person.value.user_id && t.due_date === person.value.date)
    .sort((a, b) => (a.status === 'done') - (b.status === 'done'))
})
const personHandovers = computed(() => {
  if (!person.value) return []
  return handovers.value.filter(h => h.date === person.value.date &&
    (h.to_user === person.value.user_id || h.from_user === person.value.user_id || h.to_name === person.value.user_name))
})
const calendarDays = computed(() => {
  const first = new Date(monthAnchor.value.getFullYear(), monthAnchor.value.getMonth(), 1)
  const offset = (first.getDay() + 6) % 7
  const start = new Date(first)
  start.setDate(1 - offset)
  const out = []
  for (let i = 0; i < 42; i++) {
    const d = new Date(start)
    d.setDate(start.getDate() + i)
    const ds = dstr(d)
    out.push({
      date: ds, day: d.getDate(), inMonth: d.getMonth() === monthAnchor.value.getMonth(),
      isToday: ds === todayStr, isWeekend: d.getDay() === 0 || d.getDay() === 6,
      shifts: shifts.value.filter(s => s.date === ds)
    })
  }
  return out
})

function dstr(d) {
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
}
function memberName(id) {
  return members.value.find(m => m.id === id || m.user_id === id)?.username || t('sched.common.member')
}


async function load() {
  loading.value = true
  try {
    const [sh, m, h] = await Promise.all([
      client.get('/schedules'),
      client.get('/farms/' + auth.activeFarmId + '/members'),
      client.get('/handovers')
    ])
    shifts.value = sh.data
    members.value = m.data
    handovers.value = h.data
    if (batchStore.currentId) {
      const t = await client.get('/tasks', { params: { batch: batchStore.currentId } })
      tasks.value = t.data
    } else {
      tasks.value = []
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('sched.msg.loadFailed'))
  } finally {
    loading.value = false
  }
}

function prevMonth() {
  monthAnchor.value = new Date(monthAnchor.value.getFullYear(), monthAnchor.value.getMonth() - 1, 1)
}
function nextMonth() {
  monthAnchor.value = new Date(monthAnchor.value.getFullYear(), monthAnchor.value.getMonth() + 1, 1)
}
function goToday() {
  monthAnchor.value = new Date(now.getFullYear(), now.getMonth(), 1)
}

function openAdd(date) {
  if (!canEdit.value) return
  shiftForm.value = { id: '', date, user_id: '', user_name: '', start_time: '08:00', end_time: '17:00', role: '白班', note: '' }
  shiftVisible.value = true
}
function openShiftEdit(s) {
  // 旧记录可能只有 user_id 没有 user_name：预填解析出的名称，用户可直接改
  shiftForm.value = { ...s, user_name: s.user_name || memberName(s.user_id) }
  shiftVisible.value = true
}
async function saveShift() {
  const f = shiftForm.value
  const name = (f.user_name || '').trim()
  if (!f.date || !name) { ElMessage.warning(t('sched.msg.nameRequired')); return }
  // 名称与成员账号同名时自动关联（保留按人查看任务/交接能力）；任意名称也可保存
  const mem = members.value.find(m => (m.username || '').toLowerCase() === name.toLowerCase())
  saving.value = true
  try {
    const payload = {
      date: f.date, user_id: mem?.id || '', user_name: name,
      start_time: f.start_time || '', end_time: f.end_time || '', role: f.role || '白班', note: (f.note || '').trim()
    }
    if (f.id) await client.put('/schedules/' + f.id, payload)
    else await client.post('/schedules', payload)
    shiftVisible.value = false
    await load()
    ElMessage.success(t('sched.msg.saved'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('sched.msg.saveFailed'))
  } finally {
    saving.value = false
  }
}
async function deleteShift(s) {
  if (!(await confirmAction(t('sched.msg.deleteConfirm', { name: s.user_name || memberName(s.user_id), date: s.date }), t('sched.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/schedules/' + s.id)
  personVisible.value = false
  await load()
  ElMessage.success(t('sched.msg.deleted'))
}
function openDay(d) {
  dayDate.value = d.date
  dayShifts.value = d.shifts
  dayVisible.value = true
}
function onDayClick(d) {
  if (canEdit.value) openAdd(d.date)
  else openDay(d)
}
function openPerson(s) {
  person.value = { user_id: s.user_id, user_name: s.user_name || memberName(s.user_id), date: s.date, shift: s }
  personVisible.value = true
}
function openTodayPerson(userId) {
  const p = todayPeople.value.find(x => x.user_id === userId)
  if (p) openPerson(p.shift)
}
function goTasks(p, create = false) {
  const query = { date: p.date, assignee: p.user_id }
  if (create) query.create = '1'
  router.push({ path: '/tasks', query })
}
function goHandover(p) {
  router.push({ path: '/handover', query: { date: p.date, to: p.user_id } })
}
function goHandoverToday() {
  router.push({ path: '/handover', query: { date: todayStr } })
}
function goHandoverPerson(h) {
  let taskId = ''
  try {
    const ids = JSON.parse(h.task_ids || '[]')
    if (Array.isArray(ids)) taskId = ids[0] || ''
  } catch { /* task_ids 不是合法 JSON：忽略，按无关联任务跳转 */ }
  router.push({ path: '/handover', query: { date: h.date, to: h.to_user || '', task: taskId } })
}

watch(() => batchStore.currentId, load)
onMounted(async () => {
  await batchStore.load()
  await load()
})
</script>

<style scoped>
.schedule-page { display: flex; flex-direction: column; gap: 14px; }
.today-card { background: linear-gradient(135deg, #f0fdf4, #f8fafc); }
.today-head { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; flex-wrap: wrap; }
.today-head h3 { font-size: 17px; }
.hint { color: var(--muted); font-size: 12px; }
.actions { display: flex; gap: 8px; flex-wrap: wrap; }
.today-people { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.today-label { font-size: 13px; font-weight: 600; color: #166534; }
.person-pill { border: 1px solid #86efac; background: #fff; border-radius: 10px; padding: 5px 9px; display: flex; flex-direction: column; align-items: flex-start; gap: 1px; cursor: pointer; }
.person-pill b { font-size: 13px; color: #166534; }
.person-pill small { font-size: 12px; color: var(--muted); }
.empty-inline { font-size: 12px; color: var(--muted); }
.calendar-toolbar { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.month-nav { display: flex; align-items: center; gap: 8px; }
.month-nav b { min-width: 92px; text-align: center; font-size: 16px; }
.week-row { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px; margin-bottom: 4px; }
.week-row span { text-align: center; font-size: 12.5px; color: var(--muted); padding: 4px 0; }
.calendar-grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px; }
.cal-day { min-height: 96px; border: 1px solid var(--line); border-radius: 8px; padding: 5px; background: #fff; display: flex; flex-direction: column; gap: 3px; }
.cal-day.other { background: #fafafa; opacity: .55; }
.cal-day.weekend { background: #fcfcf8; }
.cal-day.today { border: 2px solid #16a34a; background: #f0fdf4; }
.cal-date { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--muted); }
.cal-day.today .cal-date { color: #166534; font-weight: 700; }
.today-badge { font-size: 11px; background: #dcfce7; color: #166534; border-radius: 999px; padding: 0 4px; }
.shift-list { display: flex; flex-direction: column; gap: 2px; flex: 1; }
.shift-chip { width: 100%; border: 0; border-radius: 5px; background: #e0f2fe; color: #075985; padding: 2px 4px; text-align: left; cursor: pointer; display: flex; flex-direction: column; line-height: 1.25; }
.shift-chip b { font-size: 12px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.shift-chip small { font-size: 12.5px; opacity: .8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.shift-chip.mine { background: #dcfce7; color: #166534; }
.more-shifts, .add-shift { border: 0; background: transparent; color: var(--muted); font-size: 12.5px; text-align: left; cursor: pointer; padding: 0 3px; }
.add-shift { flex: 1; width: 100%; min-height: 22px; color: var(--primary); font-size: 14px; border-radius: 5px; }
.add-shift:hover { background: var(--primary-soft); }
/* 竖屏窄屏才切 compact 班次按钮；横屏触屏（≥761px）保留完整 chip */
.mobile-only { display: none; }
.narrow-only { display: none; }
.shift-count { width: 100%; min-height: 40px; border: 0; border-radius: 5px; background: #e0f2fe; color: #075985; font-size: 12.5px; font-weight: 600; cursor: pointer; padding: 2px 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.empty { color: var(--muted); font-size: 12px; padding: 8px 0; }
.day-list { display: flex; flex-direction: column; gap: 8px; }
.day-row { display: flex; flex-direction: column; gap: 2px; border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; cursor: pointer; font-size: 13px; }
.day-row span { font-size: 12px; color: var(--muted); }
.person-summary { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 10px; }
.person-summary > div { background: #f8fafc; border-radius: 8px; padding: 7px 9px; display: flex; flex-direction: column; gap: 2px; }
.person-summary span { font-size: 12.5px; color: var(--muted); }
.person-summary b { font-size: 14px; }
.person-actions { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.sub-title { font-size: 13px; font-weight: 600; margin: 12px 0 5px; }
.person-task, .person-handover { border-bottom: 1px dashed var(--line); padding: 6px 0; font-size: 13px; cursor: pointer; display: flex; gap: 7px; align-items: baseline; flex-wrap: wrap; }
.person-task:last-child, .person-handover:last-child { border-bottom: none; }
.person-task b { font-weight: 500; }
.person-handover > div:last-child { width: 100%; color: var(--text); }
.owner-actions { display: flex; gap: 8px; flex-wrap: wrap; border-top: 1px solid var(--line); padding-top: 10px; margin-top: 12px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.field label { display: block; font-size: 13px; color: var(--muted); margin-bottom: 5px; }
.field.full { grid-column: 1 / -1; }
.badge { display: inline-block; border-radius: 999px; padding: 1px 7px; font-size: 11px; }
.badge.warn { background: #fffbeb; color: #b45309; }
.badge.ok { background: #dcfce7; color: #166534; }
@media (max-width: 760px) {
  .calendar-grid, .week-row { gap: 2px; }
  .narrow-only { display: block; }
  .cal-day { min-height: 84px; padding: 3px; border-radius: 5px; }
  .cal-date { font-size: 12px; }
  /* 竖屏窄屏：月份格子太窄（72~90px），改用 shift-count 简洁按钮 */
  .shift-chip, .more-shifts, .add-shift { display: none; }
  .shift-count { display: block; }
  .month-nav .el-button { min-width: 32px; min-height: 32px; }
  .person-summary { grid-template-columns: 1fr 1fr; }
  .person-actions .el-button { flex: 1; }
  .today-head { flex-direction: column; }
  .today-head .actions { width: 100%; }
  .today-head .actions .el-button { flex: 1; }
  .form-grid { grid-template-columns: 1fr; }
  .field.full { grid-column: auto; }
}
/* ================= 横屏手机（≤900px 且触屏，2026-12-02 第二轮） =================
   横屏时侧栏仍占 224px，主内容只剩约 600px，7 列后每格约 85px，
   完整班次 chip 会被压成 35px 高、触控不达标。所以横屏也用 compact 按钮，
   只是保留桌面侧栏布局（更充分利用 390px 的横向空间）。 */
@media (max-width: 900px) and (any-pointer: coarse) {
  .shift-chip, .more-shifts, .add-shift { display: none; }
  .shift-count { display: block; }
  .cal-day { min-height: 84px; padding: 3px; border-radius: 5px; }
}

</style>
