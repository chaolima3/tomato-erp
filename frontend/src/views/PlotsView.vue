<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import { i18n } from '../i18n'
import plotsZh from '../i18n/locales/zh/plots'
import plotsEn from '../i18n/locales/en/plots'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'

i18n.global.mergeLocaleMessage('zh', { plots: plotsZh })
i18n.global.mergeLocaleMessage('en', { plots: plotsEn })

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

const auth = useAuthStore()
const { t } = useI18n()
const batchStore = useBatchStore()
const isMobile = useIsMobile()
const ui = useUiStore()
const list = ref([])
const varieties = ref([])
const rotations = ref([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const rotVisible = ref(false)
const form = ref({})
const rotForm = ref({})
const curPlot = ref(null)

const canWrite = computed(() => auth.isAdmin || auth.activeFarm?.role === 'owner')
const varietyName = id => varieties.value.find(v => v.id === id)?.name || ''
const totalArea = computed(() => list.value.reduce((s, p) => s + (+p.area || (+p.length || 0) * (+p.width || 0)), 0))
const farmAreaMu = computed(() => +auth.activeFarm?.area || 1)
const areaMu = computed(() => totalArea.value / 666.7)
const areaWarn = computed(() => Math.abs(areaMu.value - farmAreaMu.value) > Math.max(0.1, farmAreaMu.value * 0.1))
const totalPlants = computed(() => list.value.reduce((s, p) => s + (+p.plants || 0), 0))
const plotRotations = computed(() => rotations.value.filter(r => r.plot_id === curPlot.value?.id)
  .sort((a, b) => String(b.year).localeCompare(String(a.year))))

async function load() {
  loading.value = true
  try {
    const q = batchStore.currentId ? { params: { batch: batchStore.currentId } } : {}
    const [p, v, r] = await Promise.all([
      client.get('/plots'), client.get('/varieties', q), client.get('/plot_rotations')
    ])
    list.value = p.data
    varieties.value = v.data
    rotations.value = r.data
  } finally { loading.value = false }
}

function openCreate() {
  form.value = { id: '', name: '', area: null, length: null, width: null, rows: null, plants: null, variety_id: '', last_crop: '', rotation_note: '', note: '' }
  dialogVisible.value = true
}

function openEdit(p) {
  form.value = { id: p.id, name: p.name, area: p.area, length: p.length, width: p.width, rows: p.rows, plants: p.plants, variety_id: p.variety_id || '', last_crop: p.last_crop || '', rotation_note: p.rotation_note || '', note: p.note || '' }
  dialogVisible.value = true
}

async function save() {
  const f = form.value
  if (!f.name.trim()) { ElMessage.warning(t('plots.msg.nameRequired')); return }
  if (saving.value) return   // 双击会创建重复地块
  saving.value = true
  try {
    const payload = {
      name: f.name.trim(), area: f.area, length: f.length, width: f.width,
      rows: f.rows, plants: f.plants, variety_id: f.variety_id || '',
      last_crop: (f.last_crop || '').trim(), rotation_note: (f.rotation_note || '').trim(),
      note: (f.note || '').trim()
    }
    if (f.id) await client.put('/plots/' + f.id, payload)
    else await client.post('/plots', payload)
    dialogVisible.value = false
    await load()
    ElMessage.success(t('plots.msg.saved'))
  } finally {
    saving.value = false
  }
}

async function remove(p) {
  if (!(await confirmAction(t('plots.msg.confirmDeletePlot', { name: p.name }), t('plots.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/plots/' + p.id)
  await load()
  ElMessage.success(t('plots.msg.deleted'))
}

function openRotation(p) {
  curPlot.value = p
  rotForm.value = { year: String(new Date().getFullYear()), crop: '', note: '' }
  rotVisible.value = true
}

async function addRotation() {
  if (!rotForm.value.crop.trim()) { ElMessage.warning(t('plots.msg.cropRequired')); return }
  await client.post('/plot_rotations', {
    plot_id: curPlot.value.id, batch_id: batchStore.currentId || '',
    year: rotForm.value.year, crop: rotForm.value.crop.trim(), note: (rotForm.value.note || '').trim()
  })
  rotForm.value.crop = ''
  rotForm.value.note = ''
  await load()
  ElMessage.success(t('plots.msg.rotationAdded'))
}

async function delRotation(r) {
  if (!(await confirmAction(t('plots.msg.confirmDeleteRotation', { year: r.year, crop: r.crop }), t('plots.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/plot_rotations/' + r.id)
  await load()
  ElMessage.success(t('plots.msg.deleted'))
}

onMounted(async () => {
  ui.setAction({ label: t('plots.action.add'), fn: openCreate })
  await batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div class="stat-grid">
      <div class="stat"><div class="label">{{ $t('plots.stat.plotCount') }}</div><div class="value">{{ list.length }}</div><div class="foot">{{ $t('plots.stat.plotCountFoot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('plots.stat.totalArea') }}</div><div class="value">{{ totalArea.toFixed(1) }} <small>㎡</small></div><div class="foot">{{ $t('plots.stat.totalAreaFoot', { mu: areaMu.toFixed(2) }) }}</div></div>
      <div class="stat"><div class="label">{{ $t('plots.stat.totalPlants') }}</div><div class="value">{{ totalPlants.toLocaleString() }}</div><div class="foot">{{ $t('plots.stat.totalPlantsFoot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('plots.stat.perMuPlants') }}</div><div class="value">{{ (auth.activeFarm?.area ? (totalPlants / auth.activeFarm.area).toFixed(0) : '—') }}</div><div class="foot">{{ $t('plots.stat.perMuFoot') }}</div></div>
    </div>

    <div v-if="areaWarn" class="card area-warn">
      {{ $t('plots.areaWarn', { total: totalArea.toFixed(1), mu: areaMu.toFixed(2), farm: farmAreaMu }) }}
    </div>

    <div class="card">
      <h3>{{ $t('plots.table.title') }} <span class="hint">{{ $t('plots.table.hint') }}</span></h3>
      <div v-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in list" :key="row.id" :title="row.name" :subtitle="varietyName(row.variety_id) || '—'">
          <dl>
            <div>
              <dt>{{ $t('plots.table.area') }}</dt>
              <dd>{{ row.area ?? ((+row.length || 0) * (+row.width || 0)).toFixed(1) }} ㎡</dd>
            </div>
            <div>
              <dt>{{ $t('plots.table.size') }}</dt>
              <dd>{{ row.length || '—' }} × {{ row.width || '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('plots.table.rows') }}</dt>
              <dd>{{ row.rows ?? '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('plots.table.plants') }}</dt>
              <dd>{{ row.plants ? (+row.plants).toLocaleString() : '—' }}</dd>
            </div>
            <div v-if="row.last_crop">
              <dt>{{ $t('plots.table.lastCrop') }}</dt>
              <dd>{{ row.last_crop }}</dd>
            </div>
            <div v-if="row.note" class="m-card__wide">
              <dt>{{ $t('plots.table.note') }}</dt>
              <dd>{{ row.note }}</dd>
            </div>
          </dl>
          <template #actions>
            <el-button v-if="canWrite" @click="openEdit(row)">{{ $t('plots.btn.edit') }}</el-button>
            <el-button @click="openRotation(row)">{{ $t('plots.btn.rotation') }}</el-button>
            <el-button v-if="canWrite" type="danger" plain @click="remove(row)">{{ $t('plots.btn.del') }}</el-button>
          </template>
        </MobileCard>
        <div v-if="!list.length" class="empty">{{ $t('plots.empty') }}</div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="list" v-loading="loading" size="small">
          <el-table-column prop="name" :label="$t('plots.table.name')" min-width="110" />
          <el-table-column :label="$t('plots.table.area')" width="100">
            <template #default="{ row }">{{ row.area ?? ((+row.length || 0) * (+row.width || 0)).toFixed(1) }}</template>
          </el-table-column>
          <el-table-column :label="$t('plots.table.size')" width="120">
            <template #default="{ row }">{{ row.length || '—' }} × {{ row.width || '—' }}</template>
          </el-table-column>
          <el-table-column prop="rows" :label="$t('plots.table.rows')" width="70" />
          <el-table-column :label="$t('plots.table.plants')" width="90">
            <template #default="{ row }">{{ row.plants ? (+row.plants).toLocaleString() : '—' }}</template>
          </el-table-column>
          <el-table-column :label="$t('plots.table.variety')" min-width="110">
            <template #default="{ row }">{{ varietyName(row.variety_id) || '—' }}</template>
          </el-table-column>
          <el-table-column prop="last_crop" :label="$t('plots.table.lastCrop')" min-width="100" />
          <el-table-column prop="note" :label="$t('plots.table.note')" min-width="120" />
          <el-table-column :label="$t('plots.table.actions')" width="220">
            <template #default="{ row }">
              <el-button v-if="canWrite" size="small" @click="openEdit(row)">{{ $t('plots.btn.edit') }}</el-button>
              <el-button size="small" @click="openRotation(row)">{{ $t('plots.btn.rotation') }}</el-button>
              <el-button v-if="canWrite" size="small" type="danger" plain @click="remove(row)">{{ $t('plots.btn.del') }}</el-button>
            </template>
          </el-table-column>
          <template #empty>
            <el-empty :description="$t('plots.empty')" :image-size="80" />
          </template>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="form.id ? $t('plots.dialog.editTitle') : $t('plots.dialog.createTitle')" width="540px">
      <div class="form-grid">
        <div class="field full"><label>{{ $t('plots.dialog.name') }}</label><el-input v-model="form.name" :placeholder="$t('plots.dialog.namePh')" /></div>
        <div class="field"><label>{{ $t('plots.dialog.area') }}</label><el-input-number v-model="form.area" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('plots.dialog.rows') }}</label><el-input-number v-model="form.rows" :min="0" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('plots.dialog.length') }}</label><el-input-number v-model="form.length" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('plots.dialog.width') }}</label><el-input-number v-model="form.width" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('plots.dialog.plants') }}</label><el-input-number v-model="form.plants" :min="0" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('plots.dialog.variety') }}</label>
          <el-select v-model="form.variety_id" clearable :placeholder="$t('plots.dialog.varietyPh')" style="width:100%">
            <el-option v-for="v in varieties" :key="v.id" :value="v.id" :label="v.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('plots.dialog.lastCrop') }}</label><el-input v-model="form.last_crop" :placeholder="$t('plots.dialog.lastCropPh')" /></div>
        <div class="field full"><label>{{ $t('plots.dialog.note') }}</label><el-input v-model="form.note" /></div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('plots.btn.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ $t('plots.btn.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="rotVisible" :title="$t('plots.dialog.rotationTitle', { name: curPlot?.name || '' })" width="520px">
      <div class="form-grid">
        <div class="field"><label>{{ $t('plots.dialog.rotYear') }}</label><el-input v-model="rotForm.year" :placeholder="$t('plots.dialog.rotYearPh')" /></div>
        <div class="field"><label>{{ $t('plots.dialog.rotCrop') }}</label><el-input v-model="rotForm.crop" :placeholder="$t('plots.dialog.rotCropPh')" /></div>
        <div class="field full"><label>{{ $t('plots.dialog.note') }}</label><el-input v-model="rotForm.note" /></div>
        <div class="field full"><el-button type="primary" plain size="small" @click="addRotation">{{ $t('plots.dialog.addRotation') }}</el-button></div>
      </div>
      <div style="margin-top:12px">
        <div v-for="r in plotRotations" :key="r.id" class="rot-row">
          <span><b>{{ r.year }}</b> · {{ r.crop }} <span class="hint-text">{{ r.note }}</span></span>
          <el-button size="small" type="danger" plain @click="delRotation(r)">{{ $t('plots.btn.del') }}</el-button>
        </div>
        <div v-if="!plotRotations.length" class="empty" style="padding:18px">{{ $t('plots.dialog.emptyRotation') }}</div>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.rot-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 7px 0; border-bottom: 1px dashed var(--line); font-size: 13px; }
.rot-row:last-child { border-bottom: none; }
.area-warn { border-color: #fcd34d; background: #fffbeb; font-size: 13px; color: var(--amber); }
.hint-text { font-size: 12px; color: var(--muted); }
.stat .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.stat .value { font-size: 24px; font-weight: 700; }
.stat .value small { font-size: 13px; color: var(--muted); font-weight: 400; }
.stat .foot { font-size: 12px; color: var(--muted); margin-top: 4px; }
</style>
