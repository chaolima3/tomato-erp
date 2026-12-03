<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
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
import { useI18n } from 'vue-i18n'
import { addDays, today } from '../utils/fmt'
import { ENV_SLOTS } from '../utils/constants'
import { enumLabel } from '../i18n'
import { TEMP_BANDS, tempStatus, worstStatus } from '../utils/temp'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'
import TrendChart from '../components/charts/TrendChart.vue'

const auth = useAuthStore()
const batchStore = useBatchStore()
const ui = useUiStore()
const isMobile = useIsMobile()
const { t } = useI18n()
const list = ref([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const form = ref({})
// 时段为存储枚举（早/中/晚，值即 label 传给后端），显示层经 enum 字典映射
const SLOT_ORDER = { 早: 0, 中: 1, 晚: 2 }
const defaultSlot = () => {
  const h = new Date().getHours()
  return h < 10 ? '早' : (h < 15 ? '中' : '晚')
}

const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const isOwner = computed(() => auth.isAdmin || role.value === 'owner')
const myId = computed(() => auth.user?.id || '')
const canEditRow = r => isOwner.value || r.created_by === myId.value

const sorted = computed(() => [...list.value].sort((a, b) =>
  String(b.date).localeCompare(String(a.date)) || (SLOT_ORDER[a.slot] ?? 9) - (SLOT_ORDER[b.slot] ?? 9)))

const daily = computed(() => {
  const g = {}
  list.value.forEach(r => {
    const d = g[r.date] = g[r.date] || { date: r.date, temps: [], hums: [], n: 0 }
    if (r.temp != null) d.temps.push(+r.temp)
    if (r.humidity != null) d.hums.push(+r.humidity)
    d.n++
  })
  return Object.values(g).map(d => ({
    date: d.date, n: d.n,
    temp: d.temps.length ? +(d.temps.reduce((s, v) => s + v, 0) / d.temps.length).toFixed(1) : null,
    hum: d.hums.length ? +(d.hums.reduce((s, v) => s + v, 0) / d.hums.length).toFixed(1) : null
  })).sort((a, b) => a.date.localeCompare(b.date))
})

const allTemps = computed(() => list.value.filter(r => r.temp != null).map(r => +r.temp))
const avgTemp = computed(() => allTemps.value.length ? (allTemps.value.reduce((s, v) => s + v, 0) / allTemps.value.length).toFixed(1) : '—')
const allHums = computed(() => list.value.filter(r => r.humidity != null).map(r => +r.humidity))
const avgHum = computed(() => allHums.value.length ? (allHums.value.reduce((s, v) => s + v, 0) / allHums.value.length).toFixed(1) : '—')
const dayCount = computed(() => daily.value.length)
const todayCount = computed(() => list.value.filter(r => r.date === today()).length)

const todayRows = computed(() => list.value
  .filter(r => r.date === today() && r.temp != null)
  .sort((a, b) => (SLOT_ORDER[a.slot] ?? 9) - (SLOT_ORDER[b.slot] ?? 9)))
const todayStatus = computed(() => {
  if (!todayRows.value.length) return null
  const s = worstStatus(todayRows.value.map(r => r.temp))
  return s ? { ...s, peak: Math.max(...todayRows.value.map(r => +r.temp)), n: todayRows.value.length } : null
})
const recentStatus = computed(() => {
  const rows = list.value.filter(r => r.temp != null).slice(-9)
  return worstStatus(rows.map(r => r.temp))
})
const rowStatus = r => tempStatus(r.temp)
function bandClass(level) {
  return 'band-' + level
}

const trendRows = computed(() => {
  // 按「最近 14 天的日历」补齐，而不是直接用「有记录的那几天」。
  // 以前 daily 用 Object.values 聚合，缺的日期直接从数组里消失，
  // 折线就把 11-26 和 11-29 连成一条直线——设备坏了三天看起来却像数据平稳。
  const byDate = {}
  daily.value.forEach(r => { byDate[r.date] = r })
  const out = []
  for (let k = 13; k >= 0; k--) {
    const d = addDays(today(), -k)
    out.push(byDate[d] || { date: d, n: 0, temp: null, hum: null })
  }
  return out
})
const trendSeries = computed(() => trendRows.value.length < 2 ? [] : [
  // 温度自动按自身极值取域（最小跨度 1℃，避免全天恒温时曲线贴边）
  { values: trendRows.value.map(r => r.temp), color: '#16a34a', width: 2.5, minSpan: 1 },
  // 湿度固定 0~100%，与右侧百分比刻度一致
  { values: trendRows.value.map(r => r.hum), color: '#2563eb', width: 2, domain: [0, 100] }
])
const trendLabels = computed(() => trendRows.value.map(r => String(r.date).slice(5)))
const pctLabel = f => (f * 100).toFixed(0) + '%'

/* ---------------- 传感器 ---------------- */
const devices = ref([])
const readings = ref([])
const deviceDialog = ref(false)
const newDevName = ref('')
const newDevKind = ref('env')
const newDevToken = ref('')
const deviceSaving = ref(false)
let pollTimer = null

const onlineCount = computed(() => devices.value.filter(d => d.online).length)
// 板卡类型白名单，与后端 DEVICE_KINDS 保持一致；只用于展示与选择，不参与入库判断
const DEVICE_KINDS = ['env', 'esp32', 'esp8266', 'raspberrypi', 'arduino', 'other']
const kindLabel = k => t('env.kind.' + (DEVICE_KINDS.includes(k) ? k : 'env'))
const lastSeenText = d => {
  if (!d.last_seen_at) return t('env.device.notReported')
  return t('env.device.lastSeen', { time: String(d.last_seen_at).slice(5, 16).replace('T', ' ') })
}

const sensorRows = computed(() => readings.value.filter(r => r.temp != null))
const sensorSeries = computed(() => sensorRows.value.length < 2 ? [] : (() => {
  const tmin = Math.min(...sensorRows.value.map(r => +r.temp))
  const tmax = Math.max(...sensorRows.value.map(r => +r.temp))
  const span = (tmax - tmin) || 1
  return [
    { values: sensorRows.value.map(r => r.temp), color: '#16a34a', width: 2.2, domain: [tmin, tmin + span] },
    // 湿度固定 0~100%，超出部分夹紧（与旧实现 Math.min/max 一致）
    { values: sensorRows.value.map(r => r.humidity), color: '#2563eb', width: 1.6, opacity: 0.8, domain: [0, 100], clamp: true }
  ]
})())
const sensorLabels = computed(() => sensorRows.value.map(r => String(r.ts).slice(11, 16)))
const sensorYTicks = computed(() => {
  if (sensorRows.value.length < 2) return []
  const tmin = Math.min(...sensorRows.value.map(r => +r.temp))
  const tmax = Math.max(...sensorRows.value.map(r => +r.temp))
  return [
    { value: tmax, text: tmax.toFixed(0) + '℃' },
    { value: tmin, text: tmin.toFixed(0) + '℃' }
  ]
})


async function loadDevices() {
  try {
    const r = await client.get('/devices')
    devices.value = r.data || []
    if (!devices.value.length) { readings.value = []; return }
    const rr = await client.get('/device_readings', { params: { hours: 24, limit: 300 } })
    readings.value = rr.data || []
  } catch { /* 传感器不可用不影响手工记录 */ }
}

function openDevices() {
  newDevToken.value = ''
  newDevName.value = ''
  newDevKind.value = 'env'
  deviceDialog.value = true
}

async function createDevice() {
  const name = (newDevName.value || '').trim()
  if (!name) { ElMessage.warning(t('env.msg.deviceNameRequired')); return }
  deviceSaving.value = true
  try {
    const r = await client.post('/devices', { name, kind: newDevKind.value })
    newDevToken.value = r.data.token
    newDevName.value = ''
    newDevKind.value = 'env'
    await loadDevices()
    ElMessage.success(t('env.msg.deviceCreated'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('env.msg.createFailed'))
  } finally { deviceSaving.value = false }
}

async function toggleDevice(d, field) {
  try {
    await client.put('/devices/' + d.id, { [field]: d[field] ? 0 : 1 })
    await loadDevices()
  } catch (e) { ElMessage.error(e.response?.data?.detail || t('env.msg.updateFailed')) }
}

async function rotateDeviceToken(d) {
  if (!(await confirmAction(t('env.msg.rotateConfirm', { name: d.name }), t('env.msg.rotateTitle'), { type: 'warning' }))) return
  try {
    const r = await client.post('/devices/%s/rotate'.replace('%s', d.id))
    newDevToken.value = r.data.token
    ElMessage.success(t('env.msg.tokenRotated'))
  } catch (e) { ElMessage.error(e.response?.data?.detail || t('env.msg.rotateFailed')) }
}

async function removeDevice(d) {
  if (!(await confirmAction(t('env.msg.deviceDeleteConfirm', { name: d.name }), t('env.msg.deviceDeleteTitle'), { type: 'warning' }))) return
  await client.delete('/devices/' + d.id)
  await loadDevices()
  ElMessage.success(t('env.msg.deleted'))
}

async function copyToken() {
  try { await navigator.clipboard.writeText(newDevToken.value); ElMessage.success(t('env.msg.copied')) } catch { ElMessage.warning(t('env.msg.copyFailed')) }
}

async function load() {
  if (!batchStore.currentId) { list.value = []; return }
  loading.value = true
  try {
    const r = await client.get('/environment', { params: { batch: batchStore.currentId } })
    list.value = r.data
  } finally { loading.value = false }
}

function openCreate() {
  if (!batchStore.currentId) { ElMessage.warning(t('env.msg.needBatch')); return }
  form.value = { id: '', date: today(), slot: defaultSlot(), temp: null, humidity: null, note: '', source: 'manual' }
  dialogVisible.value = true
}

function openEdit(r) {
  form.value = { id: r.id, date: r.date, slot: r.slot || '中', temp: r.temp, humidity: r.humidity, note: r.note || '', source: r.source || 'manual' }
  dialogVisible.value = true
}

async function save() {
  const f = form.value
  if (!f.date) { ElMessage.warning(t('env.msg.dateRequired')); return }
  if (f.temp == null && f.humidity == null) { ElMessage.warning(t('env.msg.tempOrHumRequired')); return }
  saving.value = true
  try {
    const payload = { batch_id: batchStore.currentId, date: f.date, slot: f.slot, temp: f.temp, humidity: f.humidity, note: (f.note || '').trim(), source: 'manual' }
    if (f.id) await client.put('/environment/' + f.id, payload)
    else await client.post('/environment', payload)
    dialogVisible.value = false
    await load()
    ElMessage.success(t('env.msg.saved'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('env.msg.saveFailed'))
  } finally {
    saving.value = false
  }
}

async function remove(r) {
  if (!(await confirmAction(t('env.msg.deleteConfirm', { date: r.date, slot: enumLabel('envSlot', r.slot || '') }), t('env.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/environment/' + r.id)
  await load()
  ElMessage.success(t('env.msg.deleted'))
}

watch(() => batchStore.currentId, load)
onMounted(async () => {
  if (canWrite.value) ui.setAction({ label: t('env.action.new'), fn: openCreate })
  await batchStore.load()
  await Promise.all([load(), loadDevices()])
  pollTimer = setInterval(loadDevices, 60000)
})
onUnmounted(() => {
  ui.setAction(null)
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<template>
  <div>
    <div v-if="todayCount === 0 && canWrite" class="card tip-card">
      {{ $t('env.hint.noToday') }}
      <el-button size="small" type="primary" plain @click="openCreate">{{ $t('env.action.recordNow') }}</el-button>
    </div>

    <!-- 传感器 -->
    <div class="card">
      <h3>
        {{ $t('env.sensor.title') }}
        <span class="hint" v-if="devices.length">{{ $t('env.sensor.onlineStat', { on: onlineCount, total: devices.length }) }}</span>
        <span class="hint" v-else>{{ $t('env.sensor.notConnected') }}</span>
        <span style="margin-left:auto" v-if="isOwner">
          <el-button size="small" @click="openDevices">{{ $t('env.action.deviceManage') }}</el-button>
        </span>
      </h3>
      <div v-if="!devices.length" class="sensor-empty">
        {{ $t('env.sensor.empty') }}
      </div>
      <template v-else>
        <div class="sensor-grid">
          <div v-for="d in devices" :key="d.id" class="sensor-item" :class="{ off: !d.online }">
            <div class="sensor-name">
              <span class="dot" :class="d.online ? 'on' : 'off'"></span>{{ d.name }}
            </div>
            <div class="sensor-val">
              <b>{{ d.last_temp ?? '—' }}</b><small>℃</small>
              <span class="sep">·</span>
              <b>{{ d.last_humidity ?? '—' }}</b><small>%</small>
            </div>
            <div class="sensor-meta">{{ lastSeenText(d) }} · {{ $t('env.sensor.readings', { n: d.readings || 0 }) }}</div>
          </div>
        </div>
        <div v-if="sensorSeries.length" class="sensor-chart">
          <div class="hint" style="margin-bottom:6px">{{ $t('env.sensor.chartHint') }}</div>
          <TrendChart :width="640" :height="170" :padding="{ l: 34, r: 12, t: 12, b: 22 }"
                      :series="sensorSeries" :x-labels="sensorLabels" :y-marks="sensorYTicks"
                      :grid-fractions="[0, 0.5, 1]" :x-label-offset="6" />
        </div>
        <div v-else class="hint" style="margin-top:8px">{{ $t('env.sensor.chartNotEnough') }}</div>
      </template>
    </div>

    <el-dialog v-model="deviceDialog" :title="$t('env.dlg.devices')" width="min(760px, 96vw)">
      <div class="hint" style="margin-bottom:10px;line-height:1.7">
        {{ $t('env.dlg.tokenIntro1') }} <code>DEVICE_TOKEN</code> {{ $t('env.dlg.tokenIntro2') }}
      </div>
      <div class="dev-create">
        <el-input v-model="newDevName" :placeholder="$t('env.form.deviceNamePh')" maxlength="40" style="max-width:260px" />
        <el-select v-model="newDevKind" style="width:150px">
          <el-option v-for="k in DEVICE_KINDS" :key="k" :value="k" :label="$t('env.kind.' + k)" />
        </el-select>
        <el-button type="primary" :loading="deviceSaving" @click="createDevice">{{ $t('env.action.addDevice') }}</el-button>
      </div>
      <div v-if="newDevToken" class="dev-token">
        <div class="dev-token-title">⚠️ {{ $t('env.dlg.tokenWarning') }}</div>
        <div class="dev-token-row">
          <el-input :model-value="newDevToken" readonly />
          <el-button @click="copyToken">{{ $t('env.action.copy') }}</el-button>
        </div>
      </div>
      <div v-if="isMobile" class="m-card-list" style="margin-top:12px">
        <MobileCard v-for="row in devices" :key="row.id" :title="row.name" :subtitle="kindLabel(row.kind)">
          <template #badges>
            <span class="badge" :class="row.online ? 'ok' : ''">{{ row.online ? $t('env.status.online') : $t('env.status.offline') }}</span>
            <span v-if="row.device_key" class="tag">{{ row.device_key }}</span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('env.col.lastValues') }}</dt>
              <dd>{{ row.last_temp ?? '—' }}℃ / {{ row.last_humidity ?? '—' }}%</dd>
            </div>
            <div>
              <dt>{{ $t('env.col.autoFill') }}</dt>
              <dd><el-switch :model-value="!!row.auto_fill" @change="toggleDevice(row, 'auto_fill')" /></dd>
            </div>
            <div>
              <dt>{{ $t('env.col.enabled') }}</dt>
              <dd><el-switch :model-value="!!row.enabled" @change="toggleDevice(row, 'enabled')" /></dd>
            </div>
          </dl>
          <template #actions>
            <el-button @click="rotateDeviceToken(row)">{{ $t('env.action.rotateToken') }}</el-button>
            <el-button type="danger" plain @click="removeDevice(row)">{{ $t('env.action.deleteShort') }}</el-button>
          </template>
        </MobileCard>
        <div v-if="!devices.length" class="empty">{{ $t('env.dlg.noDevices') }}</div>
      </div>
      <el-table v-else :data="devices" size="small" style="margin-top:12px">
        <el-table-column prop="name" :label="$t('env.col.name')" min-width="140" />
        <el-table-column :label="$t('env.col.kind')" width="110">
          <template #default="{ row }">{{ kindLabel(row.kind) }}</template>
        </el-table-column>
        <el-table-column v-if="devices.some(d => d.device_key)" prop="device_key" :label="$t('env.col.deviceKey')" width="120" />
        <el-table-column :label="$t('env.col.status')" width="90">
          <template #default="{ row }">
            <span class="dot" :class="row.online ? 'on' : 'off'"></span>
            {{ row.online ? $t('env.status.online') : $t('env.status.offline') }}
          </template>
        </el-table-column>
        <el-table-column :label="$t('env.col.lastValues')" width="130">
          <template #default="{ row }">{{ row.last_temp ?? '—' }}℃ / {{ row.last_humidity ?? '—' }}%</template>
        </el-table-column>
        <el-table-column :label="$t('env.col.autoFill')" width="110">
          <template #default="{ row }">
            <el-switch :model-value="!!row.auto_fill" @change="toggleDevice(row, 'auto_fill')" />
          </template>
        </el-table-column>
        <el-table-column :label="$t('env.col.enabled')" width="80">
          <template #default="{ row }">
            <el-switch :model-value="!!row.enabled" @change="toggleDevice(row, 'enabled')" />
          </template>
        </el-table-column>
        <el-table-column :label="$t('env.col.op')" width="150">
          <template #default="{ row }">
            <el-button size="small" @click="rotateDeviceToken(row)">{{ $t('env.action.rotateToken') }}</el-button>
            <el-button size="small" type="danger" plain @click="removeDevice(row)">{{ $t('env.action.deleteShort') }}</el-button>
          </template>
        </el-table-column>
        <template #empty><el-empty :description="$t('env.dlg.noDevices')" :image-size="70" /></template>
      </el-table>
      <template #footer><el-button @click="deviceDialog = false">{{ $t('env.action.close') }}</el-button></template>
    </el-dialog>

    <div v-if="todayStatus" class="card temp-alert" :class="'alert-' + todayStatus.level">
      <div class="alert-head">
        <b>{{ todayStatus.level === 'ok' ? $t('env.alert.ok') : (todayStatus.level === 'info' ? $t('env.alert.info') : (todayStatus.level === 'warn' ? $t('env.alert.warn') : $t('env.alert.danger'))) }}</b>
        <span class="alert-tag">{{ $t('env.tempVerdict.' + todayStatus.band + '.label') }} · {{ todayStatus.short }}</span>
        <span class="alert-peak">{{ $t('env.alert.peak', { temp: todayStatus.peak, n: todayStatus.n }) }}</span>
      </div>
      <p class="alert-advice">{{ $t('env.tempVerdict.' + todayStatus.band + '.advice') }}</p>
    </div>

    <div class="card">
      <h3>{{ $t('env.bands.title') }} <span class="hint">{{ $t('env.bands.subtitle') }}</span></h3>
      <div class="bands">
        <div v-for="b in TEMP_BANDS" :key="b.band" class="band" :class="bandClass(b.level)">
          <span class="band-range">{{ b.range }}</span>
          <span class="band-label">{{ $t('env.band.' + b.band + '.label') }}</span>
        </div>
      </div>
      <div class="band-note">
        {{ $t('env.bands.note1') }}<b>{{ $t('env.bands.hot30') }}</b>{{ $t('env.bands.note2') }}<b>32~35℃</b>{{ $t('env.bands.note3') }}<b>≥35℃</b>{{ $t('env.bands.note4') }}<b>{{ $t('env.bands.cold15') }}</b>{{ $t('env.bands.note5') }}<b>&lt;13℃</b>{{ $t('env.bands.note6') }}<b>10℃</b>{{ $t('env.bands.note7') }}
      </div>
      <div v-if="recentStatus" class="recent-line">
        {{ $t('env.bands.recentVerdict') }}<span class="recent-tag" :class="bandClass(recentStatus.level)">{{ $t('env.tempVerdict.' + recentStatus.band + '.label') }} · {{ recentStatus.short }}</span>
      </div>
    </div>

    <div class="stat-grid">
      <div class="stat"><div class="label">{{ $t('env.stat.days') }}</div><div class="value">{{ dayCount }} <small>{{ $t('env.unit.day') }}</small></div><div class="foot">{{ $t('env.stat.todayN', { n: todayCount }) }}</div></div>
      <div class="stat"><div class="label">{{ $t('env.stat.avgTemp') }}</div><div class="value">{{ avgTemp }}<small> ℃</small></div><div class="foot">{{ $t('env.stat.inGreenhouse') }}</div></div>
      <div class="stat"><div class="label">{{ $t('env.stat.avgHum') }}</div><div class="value">{{ avgHum }}<small> %</small></div><div class="foot">{{ $t('env.stat.inGreenhouse') }}</div></div>
      <div class="stat"><div class="label">{{ $t('env.stat.purpose') }}</div><div class="value" style="font-size:16px">{{ $t('env.stat.purposeValue') }}</div><div class="foot">{{ $t('env.stat.inGreenhouseFirst') }}</div></div>
    </div>

    <div class="card">
      <h3>{{ $t('env.trend.title') }} <span class="hint">{{ $t('env.trend.subtitle') }}</span></h3>
      <div v-if="!trendSeries.length" class="empty">{{ $t('env.trend.needDays') }}</div>
      <TrendChart v-else :width="640" :height="190" :padding="{ l: 38, r: 14, t: 14, b: 26 }"
                  :series="trendSeries" :x-labels="trendLabels" :grid-label="pctLabel" />
    </div>

    <div class="card">
      <h3>{{ $t('env.log.title') }} <span class="hint">{{ $t('env.log.subtitle') }}</span></h3>
      <div v-if="isMobile" class="env-cards">
        <div v-for="r in sorted" :key="r.id" class="env-card">
          <div class="env-top">
            <b>{{ r.date }} · {{ enumLabel('envSlot', r.slot) || '—' }}</b>
            <span class="env-values">{{ r.temp ?? '—' }}℃ · {{ r.humidity ?? '—' }}%</span>
          </div>
          <div v-if="rowStatus(r)" class="env-temp-tag" :class="bandClass(rowStatus(r).level)">
            {{ $t('env.tempVerdict.' + rowStatus(r).band + '.label') }} · {{ rowStatus(r).short }}
          </div>
          <div v-if="r.note" class="env-note">{{ r.note }}</div>
          <div v-if="canWrite && canEditRow(r)" class="env-ops">
            <el-button size="small" @click="openEdit(r)">{{ $t('env.action.edit') }}</el-button>
            <el-button size="small" type="danger" plain @click="remove(r)">{{ $t('env.action.deleteShort') }}</el-button>
          </div>
        </div>
        <div v-if="!sorted.length" class="empty">{{ $t('env.log.empty') }}</div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="sorted" v-loading="loading" size="small">
          <el-table-column prop="date" :label="$t('env.col.date')" width="110" />
          <el-table-column :label="$t('env.col.slot')" width="80"><template #default="{ row }">{{ enumLabel('envSlot', row.slot) }}</template></el-table-column>
          <el-table-column :label="$t('env.col.temp')" width="100">
            <template #default="{ row }">{{ row.temp ?? '—' }}</template>
          </el-table-column>
          <el-table-column :label="$t('env.col.tempVerdict')" width="150">
            <template #default="{ row }">
              <span v-if="rowStatus(row)" class="row-tag" :class="bandClass(rowStatus(row).level)">
                {{ $t('env.tempVerdict.' + rowStatus(row).band + '.label') }}
              </span>
              <span v-else style="color:var(--muted)">—</span>
            </template>
          </el-table-column>
          <el-table-column :label="$t('env.col.humidity')" width="100">
            <template #default="{ row }">{{ row.humidity ?? '—' }}</template>
          </el-table-column>
          <el-table-column prop="note" :label="$t('env.col.note')" min-width="160" />
          <el-table-column :label="$t('env.col.op')" width="140">
            <template #default="{ row }">
              <el-button v-if="canWrite && canEditRow(row)" size="small" @click="openEdit(row)">{{ $t('env.action.edit') }}</el-button>
              <el-button v-if="canWrite && canEditRow(row)" size="small" type="danger" plain @click="remove(row)">{{ $t('env.action.deleteShort') }}</el-button>
            </template>
          </el-table-column>
          <template #empty>
            <el-empty :description="$t('env.log.empty')" :image-size="80" />
          </template>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="form.id ? $t('env.dlg.edit') : $t('env.dlg.create')" width="480px">
      <div class="form-grid">
        <div class="field"><label>{{ $t('env.col.date') }}</label><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" /></div>
        <div class="field"><label>{{ $t('env.col.slot') }}</label>
          <el-select v-model="form.slot" style="width:100%">
            <el-option v-for="s in ENV_SLOTS" :key="s" :value="s" :label="enumLabel('envSlot', s)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('env.form.temp') }}</label><el-input-number v-model="form.temp" :step="0.5" :precision="1" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('env.form.humidity') }}</label><el-input-number v-model="form.humidity" :step="1" :precision="0" controls-position="right" style="width:100%" /></div>
        <div class="field full"><label>{{ $t('env.form.note') }}</label><el-input v-model="form.note" :placeholder="$t('env.form.notePh')" /></div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('env.action.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ $t('env.action.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.tip-card { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; background: var(--amber-soft); border-color: #fcd34d; font-size: 13px; }
.sensor-empty { font-size: 13px; color: var(--muted); line-height: 1.75; }
.sensor-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; }
.sensor-item { border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; background: #fafbfa; }
.sensor-item.off { opacity: .6; }
.sensor-name { font-size: 13px; display: flex; align-items: center; gap: 6px; }
.sensor-val { font-size: 21px; font-weight: 700; margin: 4px 0 2px; color: var(--primary-dark); }
.sensor-val small { font-size: 12px; font-weight: 400; color: var(--muted); margin-left: 1px; }
.sensor-val .sep { margin: 0 6px; color: var(--line); font-weight: 400; }
.sensor-meta { font-size: 12px; color: var(--muted); }
.sensor-chart { margin-top: 12px; }
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; background: #cbd5e1; vertical-align: middle; margin-right: 4px; }
.dot.on { background: #16a34a; box-shadow: 0 0 0 3px #dcfce7; }
.dot.off { background: #cbd5e1; }
.dev-create { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.dev-token { margin-top: 10px; background: var(--amber-soft); border: 1px solid #fcd34d; border-radius: 8px; padding: 10px; }
.dev-token-title { font-size: 12px; color: #92400e; margin-bottom: 6px; }
.dev-token-row { display: flex; gap: 8px; }
.stat .value small { font-size: 13px; color: var(--muted); font-weight: 400; }
.stat .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.stat .value { font-size: 24px; font-weight: 700; letter-spacing: -.5px; }
.stat .foot { font-size: 12px; color: var(--muted); margin-top: 4px; }
.env-cards { display: flex; flex-direction: column; gap: 8px; }
.env-card { border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; }
.env-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 14px; }
.env-values { color: var(--primary-dark); font-weight: 600; }
.env-note { font-size: 12px; color: var(--muted); margin-top: 3px; }
.env-ops { display: flex; gap: 6px; margin-top: 6px; }
.env-temp-tag { display: inline-block; margin-top: 5px; font-size: 11px; padding: 1px 8px; border-radius: 999px; }
.row-tag { display: inline-block; font-size: 12px; padding: 1px 8px; border-radius: 999px; }

.band-danger { background: #fef2f2; color: #b91c1c; border-color: #fca5a5; }
.band-warn { background: #fffbeb; color: #b45309; border-color: #fcd34d; }
.band-info { background: #eff6ff; color: #1d4ed8; border-color: #bfdbfe; }
.band-ok { background: #f0fdf4; color: #166534; border-color: #bbf7d0; }

.temp-alert { border-left: 4px solid; }
.temp-alert.alert-danger { background: #fef2f2; border-color: #ef4444; }
.temp-alert.alert-warn { background: #fffbeb; border-color: #f59e0b; }
.temp-alert.alert-info { background: #eff6ff; border-color: #3b82f6; }
.temp-alert.alert-ok { background: #f0fdf4; border-color: #22c55e; }
.alert-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 14px; }
.alert-tag { font-size: 11px; padding: 1px 8px; border-radius: 999px; background: rgba(255, 255, 255, .7); border: 1px solid currentColor; }
.alert-peak { margin-left: auto; font-size: 12px; color: var(--muted); }
.alert-advice { font-size: 13px; line-height: 1.6; margin: 7px 0 0; }

.bands { display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 6px; }
.band { border: 1px solid; border-radius: 8px; padding: 6px 8px; display: flex; flex-direction: column; gap: 2px; }
.band-range { font-size: 12px; font-weight: 600; }
.band-label { font-size: 11px; opacity: .8; }
.band-note { font-size: 12px; color: var(--muted); line-height: 1.7; margin-top: 10px; }
.band-note b { color: var(--text); }
.recent-line { font-size: 12px; color: var(--muted); margin-top: 8px; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.recent-tag { padding: 1px 8px; border-radius: 999px; border: 1px solid; font-size: 11px; }

@media (max-width: 760px) {
  .bands { grid-template-columns: repeat(2, 1fr); }
  .alert-peak { margin-left: 0; width: 100%; }
}
</style>
