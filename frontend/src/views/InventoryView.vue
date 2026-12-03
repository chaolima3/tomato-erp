<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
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
import { useUiStore } from '../stores/ui'
import { mediaUrl as mediaUrlOf } from '../utils/media'
import { fmtMoney, today } from '../utils/fmt'
import { INV_CAT } from '../utils/constants'
import { enumLabel } from '../i18n'
import { uploadMedia } from '../api/media'

const { t } = useI18n()
const ui = useUiStore()
const auth = useAuthStore()
const batchStore = useBatchStore()
const list = ref([])
const mediaList = ref([])
const purchases = ref([])
const curCat = ref('')
const dialogVisible = ref(false)
const dialogMode = ref('create')
const saving = ref(false)
const cur = ref(null)
const form = ref({})
const photoVisible = ref(false)
const photoItem = ref(null)
const photoInput = ref(null)
const coverInput = ref(null)
const coverTarget = ref(null)
const isMobile = useIsMobile()
const historyVisible = ref(false)
const historyItem = ref(null)

const mediaUrl = p => mediaUrlOf(p)
const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const isOwner = computed(() => auth.isAdmin || role.value === 'owner')
const photosOf = i => mediaList.value.filter(m => m.inv_id === i.id)
const imagesOf = i => photosOf(i).filter(m => m.type === 'image')
const coverOf = i => imagesOf(i).slice(-1)[0]

const countByCat = computed(() => {
  const m = {}
  list.value.forEach(i => { m[i.category] = (m[i.category] || 0) + 1 })
  return m
})
const shown = computed(() => (curCat.value ? list.value.filter(i => i.category === curCat.value) : list.value))
const isLow = i => (+i.stock) <= (+i.min)
const totalValue = computed(() => list.value.reduce((s, i) => s + (+i.stock || 0) * (+i.price || 0), 0))
const lowCount = computed(() => list.value.filter(isLow).length)
const expiring = computed(() => {
  // 用本地日期加 30 天；toISOString() 按 UTC 输出，会少算一天
  const d = new Date(today() + 'T00:00:00')
  d.setDate(d.getDate() + 30)
  const limit = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') +
    '-' + String(d.getDate()).padStart(2, '0')
  return list.value.filter(i => i.expiry_date && i.expiry_date <= limit)
    .sort((a, b) => String(a.expiry_date).localeCompare(String(b.expiry_date)))
})

async function load() {
  const reqs = [client.get('/inventory'), client.get('/media')]
  if (isOwner.value) reqs.push(client.get('/inventory_purchases'))
  const [r, m, p] = await Promise.all(reqs)
  list.value = r.data
  mediaList.value = m.data
  purchases.value = p ? p.data : []
}

/* ---------- 库存照片 ---------- */
function openPhotos(i) { photoItem.value = i; photoVisible.value = true }
function openCoverUpload(i) {
  coverTarget.value = i
  coverInput.value.click()
}
async function onPhotoPicked(e) {
  const files = [...e.target.files]
  if (!files.length) return
  await uploadPhotos(files, photoItem.value.id, t('inv.msg.photo_saved'))
  photoInput.value.value = ''
}
async function onCoverPicked(e) {
  const files = [...e.target.files]
  if (!files.length) return
  await uploadPhotos(files, coverTarget.value.id, t('inv.msg.cover_updated'))
  coverInput.value.value = ''
}
async function uploadPhotos(files, invId, msg) {
  const imgs = files.filter(f => f.type && f.type.startsWith('image/'))
  if (!imgs.length) { ElMessage.warning(t('inv.msg.image_required')); return }
  for (const f of imgs) {
    try {
      await uploadMedia(f, { inv: invId })
    } catch { ElMessage.warning(t('inv.msg.upload_failed', { name: f.name })) }
  }
  await load()
  ElMessage.success(msg || t('inv.msg.photo_saved'))
}
async function delPhoto(m) {
  if (!(await confirmAction(t('inv.msg.delete_photo_confirm'), t('inv.msg.delete_title'), { type: 'warning' }))) return
  await client.delete('/media/' + m.id)
  await load()
  ElMessage.success(t('inv.msg.deleted'))
}

/* ---------- 新增/编辑 ---------- */
function blankItem() {
  return {
    name: '', category: '肥料', unit: '', stock: 0, price: null, min: 0,
    supplier: '', batch_no: '', expiry_date: '', sub_unit: '', sub_per_unit: null,
    n_pct: null, p_pct: null, k_pct: null
  }
}
function openCreate() {
  dialogMode.value = 'create'
  cur.value = null
  form.value = blankItem()
  dialogVisible.value = true
}
function openEdit(i) {
  dialogMode.value = 'edit'
  cur.value = i
  form.value = {
    name: i.name, category: i.category, unit: i.unit, stock: i.stock, price: i.price ?? null, min: i.min,
    supplier: i.supplier || '', batch_no: i.batch_no || '', expiry_date: i.expiry_date || '',
    sub_unit: i.sub_unit || '', sub_per_unit: i.sub_per_unit, n_pct: i.n_pct, p_pct: i.p_pct, k_pct: i.k_pct
  }
  dialogVisible.value = true
}

/* ---------- 入库（采购单） ---------- */
function openIn(i) {
  dialogMode.value = 'in'
  cur.value = i
  form.value = {
    date: today(), qty: null, unit_price: i.price ?? null, supplier: i.supplier || '',
    batch_no: i.batch_no || '', expiry_date: i.expiry_date || '', payable: 0, note: ''
  }
  dialogVisible.value = true
}

function openOut(i) {
  dialogMode.value = 'out'
  cur.value = i
  form.value = { date: today(), qty: null, price: i.price ?? null, note: '', unitMode: 'base' }
  dialogVisible.value = true
}

const calcAmount = () => {
  const base = outQtyBase.value
  return Math.round(base * (+form.value.price || 0) * 100) / 100
}
const purchaseAmount = () => Math.round((+form.value.qty || 0) * (+form.value.unit_price || 0) * 100) / 100
const outQtyBase = computed(() => {
  const i = cur.value
  const q = +form.value.qty || 0
  if (i && form.value.unitMode === 'sub' && +i.sub_per_unit) return q / (+i.sub_per_unit)
  return q
})
const subHint = computed(() => {
  const i = cur.value
  if (!i || !i.sub_unit || !i.sub_per_unit) return ''
  const base = outQtyBase.value
  return t('inv.msg.convert', { base: base.toFixed(3), unit: i.unit, sub: (base * (+i.sub_per_unit)).toFixed(2), subUnit: i.sub_unit })
})

async function save() {
  if (saving.value) return   // 双击会重复入库/重复扣库存
  saving.value = true
  const f = form.value
  try {
  if (dialogMode.value === 'create' || dialogMode.value === 'edit') {
    if (!f.name.trim()) { ElMessage.warning(t('inv.msg.name_required')); return }
    const payload = {
      name: f.name.trim(), category: f.category, unit: f.unit.trim() || '件',
      stock: +f.stock || 0, min: +f.min || 0, price: +f.price || 0,
      supplier: (f.supplier || '').trim(), batch_no: (f.batch_no || '').trim(),
      expiry_date: f.expiry_date || '', sub_unit: (f.sub_unit || '').trim(),
      sub_per_unit: f.sub_per_unit ? +f.sub_per_unit : null,
      n_pct: f.n_pct == null ? null : +f.n_pct, p_pct: f.p_pct == null ? null : +f.p_pct,
      k_pct: f.k_pct == null ? null : +f.k_pct
    }
    if (dialogMode.value === 'edit') await client.put('/inventory/' + cur.value.id, payload)
    else await client.post('/inventory', payload)
    ElMessage.success(dialogMode.value === 'edit' ? t('inv.msg.saved') : t('inv.msg.added'))
  } else if (dialogMode.value === 'in') {
    if (!( +f.qty > 0)) { ElMessage.warning(t('inv.msg.in_qty_required')); return }
    await client.post('/inventory_purchases', {
      inventory_id: cur.value.id, date: f.date || today(), qty: +f.qty,
      unit_price: +f.unit_price || 0, amount: purchaseAmount(),
      supplier: (f.supplier || '').trim(), batch_no: (f.batch_no || '').trim(),
      expiry_date: f.expiry_date || '', payable: +f.payable ? 1 : 0, note: (f.note || '').trim()
    })
    ElMessage.success(t('inv.msg.in_success'))
  } else {
    const q = outQtyBase.value
    if (q <= 0) { ElMessage.warning(t('inv.msg.qty_required')); return }
    if (q > (+cur.value.stock)) { ElMessage.warning(t('inv.msg.out_over_stock')); return }
    await client.post('/usages', {
      batch_id: batchStore.currentId, date: f.date || today(),
      name: cur.value.name, category: cur.value.category, unit: cur.value.unit,
      inventory_id: cur.value.id, qty: +q.toFixed(4),
      price: isOwner.value ? (+f.price || 0) : 0,
      amount: isOwner.value ? calcAmount() : 0,
      note: (f.note || '').trim()
    })
    ElMessage.success(t('inv.msg.out_success'))
  }
  dialogVisible.value = false
  await load()
  } finally {
    saving.value = false
  }
}

async function remove(i) {
  if (!(await confirmAction(t('inv.msg.delete_confirm', { name: i.name }), t('inv.msg.delete_title'), { type: 'warning' }))) return
  await client.delete('/inventory/' + i.id)
  await load()
  ElMessage.success(t('inv.msg.deleted'))
}

/* ---------- 采购历史 ---------- */
function openHistory(i) {
  historyItem.value = i
  historyVisible.value = true
}
const itemPurchases = computed(() => purchases.value
  .filter(p => p.inventory_id === historyItem.value?.id)
  .sort((a, b) => String(b.date).localeCompare(String(a.date))))

async function delPurchase(p) {
  if (!(await confirmAction(t('inv.msg.delete_purchase_confirm', { date: p.date }), t('inv.msg.delete_title'), { type: 'warning' }))) return
  await client.delete('/inventory_purchases/' + p.id)
  await load()
  ElMessage.success(t('inv.msg.deleted_rolled_back'))
}

const dialogTitle = computed(() => ({
  create: t('inv.dialog.create'), edit: t('inv.dialog.edit'), in: t('inv.dialog.in'), out: t('inv.dialog.out')
}))

onMounted(async () => {
  if (isOwner.value) ui.setAction({ label: t('inv.action.new'), fn: openCreate })
  batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div class="stat-grid">
      <div v-if="isOwner" class="stat"><div class="label">{{ $t('inv.stat.value.label') }}</div><div class="value">{{ fmtMoney(totalValue) }}</div><div class="foot">{{ $t('inv.stat.value.foot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('inv.stat.kinds.label') }}</div><div class="value">{{ list.length }}</div><div class="foot">{{ $t('inv.stat.kinds.foot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('inv.stat.low.label') }}</div><div class="value" :class="lowCount ? 'red' : 'green'">{{ lowCount }}</div><div class="foot">{{ $t('inv.stat.low.foot') }}</div></div>
      <div class="stat"><div class="label">{{ $t('inv.stat.expiring.label') }}</div><div class="value" :class="expiring.length ? 'red' : 'green'">{{ expiring.length }}</div><div class="foot">{{ $t('inv.stat.expiring.foot') }}</div></div>
    </div>

    <div v-if="expiring.length" class="card warn-card">
      <h3>{{ $t('inv.warn.title') }}</h3>
      <div v-for="i in expiring" :key="i.id" class="warn-row">
        <span><b>{{ i.name }}</b> · {{ i.stock }} {{ i.unit }}</span>
        <span>{{ $t('inv.warn.expires_on', { date: i.expiry_date }) }}<span v-if="i.batch_no">{{ $t('inv.warn.batch', { no: i.batch_no }) }}</span></span>
      </div>
    </div>

    <div style="margin-bottom:14px">
      <button class="cat-chip" :class="{ on: curCat === '' }" @click="curCat = ''">{{ $t('inv.cat.all', { n: list.length }) }}</button>
      <button v-for="c in INV_CAT" :key="c" class="cat-chip" :class="{ on: curCat === c }" @click="curCat = c">
        {{ enumLabel('invCat', c) }} ({{ countByCat[c] || 0 }})
      </button>
    </div>

    <div v-if="!list.length" class="card"><div class="empty"><div class="big">📦</div>{{ $t('inv.empty.hint') }}</div></div>
    <div v-else-if="!shown.length" class="card"><div class="empty"><div class="big">📦</div>{{ $t('inv.empty.category') }}</div></div>
    <div v-else class="inv-grid">
      <div v-for="i in shown" :key="i.id" class="inv-card" :class="{ low: isLow(i) }">
        <div class="inv-cover" :class="{ empty: !coverOf(i) }"
             @click="photosOf(i).length ? openPhotos(i) : (isOwner && openCoverUpload(i))">
          <img v-if="coverOf(i)" :src="mediaUrl(coverOf(i).path)" loading="lazy" :alt="i.name">
          <div v-else class="cover-empty">
            <span class="cover-icon">📷</span>
            <span>{{ isOwner ? $t('inv.cover.upload') : $t('inv.cover.none') }}</span>
          </div>
          <span v-if="photosOf(i).length > 1" class="cover-badge">📷{{ photosOf(i).length }}</span>
          <button v-if="coverOf(i) && isOwner" class="cover-change" @click.stop="openCoverUpload(i)">{{ $t('inv.cover.change') }}</button>
        </div>
        <div class="name">{{ i.name }} <span v-if="isLow(i)" class="badge warn">{{ $t('inv.card.low') }}</span></div>
        <div class="cat">{{ enumLabel('invCat', i.category) }}<span v-if="i.supplier"> · {{ i.supplier }}</span></div>
        <div class="stock">{{ i.stock }}<span class="u"> {{ i.unit }}</span></div>
        <div v-if="i.sub_unit && i.sub_per_unit" class="sub-line">1 {{ i.unit }} = {{ i.sub_per_unit }} {{ i.sub_unit }}</div>
        <div v-if="isOwner" style="font-size:12px;color:var(--muted);margin-top:2px">{{ $t('inv.card.min_stock', { min: i.min, unit: i.unit }) }}</div>
        <div v-if="isOwner && i.price" style="font-size:12px;color:var(--muted)">
          {{ $t('inv.card.price_value', { price: (+i.price).toFixed(2), unit: i.unit, value: ((+i.stock || 0) * (+i.price || 0)).toFixed(2) }) }}
        </div>
        <div v-if="isOwner && i.avg_cost != null" style="font-size:12px;color:var(--muted)" :title="$t('inv.card.avg_title')">
          {{ $t('inv.card.avg_cost', { cost: (+i.avg_cost).toFixed(2), unit: i.unit }) }}
        </div>
        <div v-if="i.expiry_date" style="font-size:12px;color:var(--muted)">{{ $t('inv.card.expiry', { date: i.expiry_date }) }}</div>
        <div v-if="isOwner && (i.n_pct != null || i.p_pct != null || i.k_pct != null)" class="npk-line">
          {{ $t('inv.card.npk', { n: i.n_pct ?? 0, p: i.p_pct ?? 0, k: i.k_pct ?? 0 }) }}
        </div>
        <div class="ops">
          <el-button v-if="canWrite" size="small" type="primary" @click="openOut(i)">{{ $t('inv.action.use') }}</el-button>
          <el-button size="small" @click="openPhotos(i)">📷</el-button>
          <template v-if="isOwner">
            <el-button size="small" type="primary" plain @click="openIn(i)">{{ $t('inv.action.in') }}</el-button>
            <el-button size="small" @click="openEdit(i)">{{ $t('inv.action.edit') }}</el-button>
            <el-button size="small" @click="openHistory(i)">{{ $t('inv.action.history') }}</el-button>
            <el-button size="small" type="danger" plain @click="remove(i)">{{ $t('inv.action.delete') }}</el-button>
          </template>
        </div>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="cur && dialogMode !== 'create' && dialogMode !== 'edit' ? $t('inv.dialog.with_name', { title: dialogTitle[dialogMode], name: cur.name }) : dialogTitle[dialogMode]" width="560px">
      <div v-if="dialogMode === 'create' || dialogMode === 'edit'" class="form-grid">
        <div class="field"><label>{{ $t('inv.form.name') }}</label><el-input v-model="form.name" :placeholder="$t('inv.form.name_ph')" /></div>
        <div class="field"><label>{{ $t('inv.form.category') }}</label>
          <el-select v-model="form.category" style="width:100%">
            <el-option v-for="c in INV_CAT" :key="c" :value="c" :label="enumLabel('invCat', c)" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('inv.form.unit') }}</label><el-input v-model="form.unit" :placeholder="$t('inv.form.unit_ph')" /></div>
        <div class="field"><label>{{ $t('inv.form.price') }}</label><el-input-number v-model="form.price" :min="0" :precision="2" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form.stock') }}</label><el-input-number v-model="form.stock" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form.min') }}</label><el-input-number v-model="form.min" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form.supplier') }}</label><el-input v-model="form.supplier" :placeholder="$t('inv.form.supplier_ph')" /></div>
        <div class="field"><label>{{ $t('inv.form.batch_no') }}</label><el-input v-model="form.batch_no" /></div>
        <div class="field"><label>{{ $t('inv.form.expiry') }}</label><el-date-picker v-model="form.expiry_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form.sub_unit') }}</label><el-input v-model="form.sub_unit" :placeholder="$t('inv.form.sub_unit_ph')" /></div>
        <div class="field"><label>{{ $t('inv.form.sub_per_unit') }}</label><el-input-number v-model="form.sub_per_unit" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form.n') }}</label><el-input-number v-model="form.n_pct" :min="0" :max="100" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form.p') }}</label><el-input-number v-model="form.p_pct" :min="0" :max="100" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form.k') }}</label><el-input-number v-model="form.k_pct" :min="0" :max="100" :controls="false" style="width:100%" /></div>
      </div>

      <div v-else-if="dialogMode === 'in'" class="form-grid">
        <div class="field"><label>{{ $t('inv.form_in.cur_stock') }}</label><el-input :model-value="cur.stock + ' ' + cur.unit" readonly /></div>
        <div class="field"><label>{{ $t('inv.form_in.date') }}</label><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form_in.qty', { unit: cur.unit }) }}</label><el-input-number v-model="form.qty" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form_in.price', { unit: cur.unit }) }}</label><el-input-number v-model="form.unit_price" :min="0" :precision="2" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form_in.amount') }}</label><el-input :model-value="fmtMoney(purchaseAmount())" readonly /></div>
        <div class="field"><label>{{ $t('inv.form.supplier') }}</label><el-input v-model="form.supplier" /></div>
        <div class="field"><label>{{ $t('inv.form.batch_no') }}</label><el-input v-model="form.batch_no" /></div>
        <div class="field"><label>{{ $t('inv.form.expiry') }}</label><el-date-picker v-model="form.expiry_date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
        <div class="field full">
          <el-checkbox v-model="form.payable" :true-value="1" :false-value="0">{{ $t('inv.form_in.credit') }}</el-checkbox>
        </div>
        <div class="field full"><label>{{ $t('inv.form.note') }}</label><el-input v-model="form.note" /></div>
        <div class="field full"><div class="hint-text">{{ $t('inv.form_in.hint') }}</div></div>
      </div>

      <div v-else class="form-grid">
        <div class="field full"><label>{{ $t('inv.form_out.stock', { stock: cur.stock, unit: cur.unit }) }}<span v-if="cur.sub_unit && cur.sub_per_unit">{{ $t('inv.form_out.sub_ratio', { unit: cur.unit, per: cur.sub_per_unit, sub: cur.sub_unit }) }}</span></label></div>
        <div v-if="cur.sub_unit && cur.sub_per_unit" class="field full">
          <label>{{ $t('inv.form_out.unit_mode') }}</label>
          <el-radio-group v-model="form.unitMode">
            <el-radio value="base">{{ $t('inv.form_out.by_base', { unit: cur.unit }) }}</el-radio>
            <el-radio value="sub">{{ $t('inv.form_out.by_sub', { unit: cur.sub_unit }) }}</el-radio>
          </el-radio-group>
        </div>
        <div class="field"><label>{{ $t('inv.form_out.date') }}</label><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
        <div class="field"><label>{{ $t('inv.form_out.qty', { unit: form.unitMode === 'sub' ? cur.sub_unit : cur.unit }) }}</label><el-input-number v-model="form.qty" :min="0" :step="0.1" controls-position="right" style="width:100%" /></div>
        <div v-if="isOwner" class="field"><label>{{ $t('inv.form_out.price', { unit: cur.unit }) }}</label><el-input-number v-model="form.price" :min="0" :precision="2" controls-position="right" style="width:100%" /></div>
        <div v-if="isOwner" class="field full"><label>{{ $t('inv.form_out.amount') }}</label><el-input :model-value="calcAmount().toFixed(2)" readonly /></div>
        <div v-if="subHint" class="field full"><div class="hint-text">{{ subHint }}</div></div>
        <div class="field full"><label>{{ $t('inv.form.note') }}</label><el-input v-model="form.note" /></div>
        <div class="field full"><div class="hint-text">{{ $t('inv.form_out.hint') }}</div></div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('inv.dialog.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ $t('inv.dialog.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="photoVisible" :title="$t('inv.photo.title', { name: photoItem?.name || '' })" width="560px">
      <div v-if="photoItem && photosOf(photoItem).length" class="media-grid">
        <div v-for="m in photosOf(photoItem)" :key="m.id" class="media-item">
          <div class="media-thumb">
            <video v-if="m.type === 'video'" :src="mediaUrl(m.path)" controls preload="metadata"></video>
            <img v-else :src="mediaUrl(m.path)">
          </div>
          <div class="media-meta">
            <span>{{ m.date }}</span>
            <el-button v-if="isOwner" size="small" type="danger" plain @click="delPhoto(m)">{{ $t('inv.action.delete') }}</el-button>
          </div>
        </div>
      </div>
      <div v-else class="empty">{{ $t('inv.photo.empty') }}</div>
      <div v-if="isOwner" style="margin-top:12px">
        <el-button size="small" type="primary" plain @click="photoInput.click()">{{ $t('inv.photo.add') }}</el-button>
        <input ref="photoInput" type="file" accept="image/*" multiple style="display:none" @change="onPhotoPicked">
        <span class="hint-text" style="margin-left:8px">{{ $t('inv.photo.cover_hint') }}</span>
      </div>
    </el-dialog>

    <el-dialog v-model="historyVisible" :title="$t('inv.history.title', { name: historyItem?.name || '' })" width="620px">
      <div v-if="isMobile" class="m-card-list">
        <MobileCard v-for="row in itemPurchases" :key="row.id" :title="row.date"
                    :subtitle="(row.qty || 0) + ' ' + (historyItem?.unit || '')">
          <dl>
            <div>
              <dt>{{ $t('inv.table.price') }}</dt>
              <dd>{{ row.unit_price ? '¥' + (+row.unit_price).toFixed(2) : '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('inv.table.amount') }}</dt>
              <dd><span class="money out">{{ fmtMoney(row.amount) }}</span></dd>
            </div>
            <div v-if="row.supplier">
              <dt>{{ $t('inv.table.supplier') }}</dt>
              <dd>{{ row.supplier }}</dd>
            </div>
            <div v-if="row.batch_no">
              <dt>{{ $t('inv.table.batch') }}</dt>
              <dd>{{ row.batch_no }}</dd>
            </div>
            <div v-if="row.expiry_date">
              <dt>{{ $t('inv.table.expiry') }}</dt>
              <dd>{{ row.expiry_date }}</dd>
            </div>
          </dl>
          <template #actions>
            <el-button type="danger" plain @click="delPurchase(row)">{{ $t('inv.action.delete') }}</el-button>
          </template>
        </MobileCard>
        <div v-if="!itemPurchases.length" class="empty">{{ $t('inv.history.empty') }}</div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="itemPurchases" size="small">
          <el-table-column prop="date" :label="$t('inv.table.date')" width="110" />
          <el-table-column :label="$t('inv.table.qty')" width="100">
            <template #default="{ row }">{{ row.qty }} {{ historyItem?.unit }}</template>
          </el-table-column>
          <el-table-column :label="$t('inv.table.price')" width="100">
            <template #default="{ row }">{{ row.unit_price ? '¥' + (+row.unit_price).toFixed(2) : '—' }}</template>
          </el-table-column>
          <el-table-column :label="$t('inv.table.amount')" width="110" align="right">
            <template #default="{ row }"><span class="money out">{{ fmtMoney(row.amount) }}</span></template>
          </el-table-column>
          <el-table-column prop="supplier" :label="$t('inv.table.supplier')" min-width="110" />
          <el-table-column prop="batch_no" :label="$t('inv.table.batch')" width="90" />
          <el-table-column prop="expiry_date" :label="$t('inv.table.expiry')" width="110" />
          <el-table-column :label="$t('inv.table.actions')" width="70">
            <template #default="{ row }"><el-button size="small" type="danger" plain @click="delPurchase(row)">{{ $t('inv.action.delete') }}</el-button></template>
          </el-table-column>
          <template #empty><div class="empty">{{ $t('inv.history.empty') }}</div></template>
        </el-table>
      </div>
    </el-dialog>

    <input ref="coverInput" type="file" accept="image/*" multiple style="display:none" @change="onCoverPicked">
  </div>
</template>

<style scoped>
.inv-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 12px; }
.inv-card { border: 1px solid var(--line); border-radius: 10px; padding: 14px; background: #fff; }
.inv-card .name { font-weight: 600; font-size: 14px; }
.inv-card .cat { font-size: 12px; color: var(--muted); margin: 2px 0 8px; }
.inv-card .stock { font-size: 22px; font-weight: 700; }
.inv-card .stock .u { font-size: 12px; color: var(--muted); font-weight: 400; }
.inv-card.low { border-color: #fca5a5; background: #fff7f7; }
.inv-card .ops { margin-top: 10px; display: flex; gap: 6px; flex-wrap: wrap; }
.sub-line { font-size: 12px; color: var(--blue); margin-top: 2px; }
.npk-line { font-size: 12px; color: var(--primary-dark); margin-top: 2px; }
.inv-cover { height: 110px; border-radius: 8px; overflow: hidden; margin-bottom: 10px; position: relative; cursor: pointer; background: var(--bg); }
.inv-cover img { width: 100%; height: 100%; object-fit: cover; display: block; }
.inv-cover:hover img { opacity: .85; }
.inv-cover.empty { border: 1px dashed var(--line); background: #fafbfa; display: flex; align-items: center; justify-content: center; }
.inv-cover.empty:hover { border-color: var(--primary); }
.cover-empty { display: flex; flex-direction: column; align-items: center; gap: 4px; color: var(--muted); font-size: 12px; }
.cover-empty .cover-icon { font-size: 24px; opacity: .55; }
.cover-change {
  position: absolute; right: 6px; top: 6px; border: none; border-radius: 12px;
  background: rgba(17, 24, 39, .65); color: #fff; font-size: 11px;
  padding: 2px 8px; cursor: pointer; font-family: inherit;
}
.cover-change:hover { background: rgba(17, 24, 39, .85); }
.cover-badge { position: absolute; right: 6px; bottom: 6px; background: rgba(17, 24, 39, .65); color: #fff; font-size: 11px; border-radius: 10px; padding: 1px 8px; }
.media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 10px; }
.media-item { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
.media-thumb { height: 100px; background: var(--bg); overflow: hidden; }
.media-thumb img, .media-thumb video { width: 100%; height: 100%; object-fit: cover; display: block; }
.media-meta { display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; font-size: 11px; color: var(--muted); }
.warn-card { border-color: #fcd34d; background: #fffbeb; }
.warn-row { display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 6px 0; border-bottom: 1px dashed #fcd34d; font-size: 13px; }
.warn-row:last-child { border-bottom: none; }
.hint-text { font-size: 12px; color: var(--muted); }
.stat .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.stat .value { font-size: 24px; font-weight: 700; }
.stat .foot { font-size: 12px; color: var(--muted); margin-top: 4px; }
</style>
