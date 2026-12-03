<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '../stores/auth'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { mediaUrl as mediaUrlOf } from '../utils/media'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'
import { fmtMoney, today } from '../utils/fmt'
import { HARVEST_GRADES } from '../utils/constants'
import { enumLabel } from '../i18n'
import { uploadMedia } from '../api/media'

const { t } = useI18n()
const ui = useUiStore()
const auth = useAuthStore()
const batchStore = useBatchStore()
const isMobile = useIsMobile()
const list = ref([])
const allIncomes = ref([])
const payments = ref([])
const varieties = ref([])
const mediaList = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const paymentVisible = ref(false)
const paymentIncome = ref(null)
const paymentForm = ref({ date: today(), amount: null, note: '' })
const saving = ref(false)
const form = ref({ id: '', date: '', variety: '', weight: null, price: null, amount: null, channel: '', grade: '统货', customer: '', paid: 1, received_amount: null })
const incomeFiles = ref([])
const incomeFileInput = ref(null)
const mediaDialogVisible = ref(false)
const mediaDialogFor = ref('')

const mediaUrl = p => mediaUrlOf(p)
const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const incMediaCount = id => mediaList.value.filter(m => m.income_id === id).length

const total = computed(() => list.value.reduce((s, e) => s + (+e.amount || 0), 0))
const kgTotal = computed(() => list.value.reduce((s, e) => s + (+e.weight || 0), 0))
const receivedAmt = e => e.received_amount != null ? (+e.received_amount || 0) : (e.paid ? (+e.amount || 0) : 0)
const received = computed(() => list.value.reduce((s, e) => s + receivedAmt(e), 0))
const outstanding = computed(() => Math.max(0, total.value - received.value))
const unpaidCount = computed(() => list.value.filter(e => (+e.amount - receivedAmt(e)) > 0.01).length)
const paymentsOf = id => payments.value.filter(p => p.income_id === id).sort((a, b) => String(b.date).localeCompare(String(a.date)))
const paymentList = computed(() => paymentIncome.value ? paymentsOf(paymentIncome.value.id) : [])
const arrears = computed(() => {
  const m = {}
  allIncomes.value.forEach(i => {
    const left = (+i.amount || 0) - receivedAmt(i)
    if (left <= 0.01) return
    const c = i.customer || i.channel || t('inc.msg.unspecifiedCustomer')
    m[c] = m[c] || { customer: c, amount: 0, count: 0, oldest: i.date }
    m[c].amount += left
    m[c].count++
    if (String(i.date) < String(m[c].oldest)) m[c].oldest = i.date
  })
  return Object.values(m).sort((a, b) => b.amount - a.amount)
})
const daysSince = d => Math.max(0, Math.round((new Date(today() + 'T00:00:00') - new Date(d + 'T00:00:00')) / 86400000))

async function loadList() {
  if (!batchStore.currentId) { list.value = []; mediaList.value = []; allIncomes.value = []; payments.value = []; return }
  loading.value = true
  try {
    const [r, m, all, pay] = await Promise.all([
      client.get('/incomes', { params: { batch: batchStore.currentId } }),
      client.get('/media', { params: { batch: batchStore.currentId } }),
      client.get('/incomes'),
      client.get('/income_payments')
    ])
    list.value = [...r.data].sort((a, b) => String(b.date).localeCompare(String(a.date)))
    mediaList.value = m.data
    allIncomes.value = all.data
    payments.value = pay.data
  } finally { loading.value = false }
}

async function loadVarieties() {
  if (!batchStore.currentId) { varieties.value = []; return }
  const r = await client.get('/varieties', { params: { batch: batchStore.currentId } })
  varieties.value = r.data
}

function openCreate() {
  if (allIncomes.value.some(i => i.date === today() && i.harvest_id)) {
    ElMessage.warning(t('inc.msg.harvestExists'))
  }
  form.value = { id: '', date: today(), variety: '', weight: null, price: null, amount: null, channel: '', grade: '统货', customer: '', paid: 1, received_amount: null }
  incomeFiles.value = []
  dialogVisible.value = true
}

function openEdit(row) {
  form.value = {
    id: row.id, date: row.date, variety: row.variety || '', weight: row.weight, price: row.price,
    amount: row.amount, channel: row.channel || '', grade: row.grade || '统货',
    customer: row.customer || '', paid: row.paid == null ? 1 : +row.paid,
    received_amount: row.received_amount ?? row.amount
  }
  incomeFiles.value = []
  dialogVisible.value = true
}

function onFilesPicked(e) {
  incomeFiles.value = [...e.target.files]
}

async function uploadMediaFile(f, incomeId) {
  await uploadMedia(f, { batch: batchStore.currentId, income: incomeId })
  return true
}

function openIncMedia(id) { mediaDialogFor.value = id; mediaDialogVisible.value = true }
const dialogMedia = computed(() => mediaList.value.filter(m => m.income_id === mediaDialogFor.value))

async function delMedia(m) {
  if (!(await confirmAction(t('inc.msg.confirmDeleteMedia'), t('inc.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/media/' + m.id)
  await loadList()
  ElMessage.success(t('inc.msg.deleted'))
}

/* 重量×单价 自动算金额（可手改） */
function autoAmount() {
  const w = +form.value.weight || 0, p = +form.value.price || 0
  if (w && p) {
    form.value.amount = +(w * p).toFixed(2)
    if (+form.value.paid) form.value.received_amount = form.value.amount
  }
}

function onPaidChange(v) {
  if (v) form.value.received_amount = +form.value.amount || 0
}

function openPayment(row) {
  paymentIncome.value = row
  const left = (+row.amount || 0) - receivedAmt(row)
  paymentForm.value = { date: today(), amount: +Math.max(0, left).toFixed(2), note: '' }
  paymentVisible.value = true
}

async function savePayment() {
  const f = paymentForm.value
  if (!paymentIncome.value || !( +f.amount > 0)) { ElMessage.warning(t('inc.msg.fillPaymentAmount')); return }
  if (saving.value) return   // 双击会把回款记两遍、应收追错
  saving.value = true
  try {
    await client.post('/income_payments', { income_id: paymentIncome.value.id, date: f.date, amount: +f.amount, note: (f.note || '').trim() })
    paymentVisible.value = false
    await loadList()
    ElMessage.success(t('inc.msg.paymentSaved'))
  } finally {
    saving.value = false
  }
}

async function delPayment(p) {
  if (!(await confirmAction(t('inc.msg.confirmDeletePayment'), t('inc.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/income_payments/' + p.id)
  await loadList()
  ElMessage.success(t('inc.msg.paymentDeleted'))
}

async function save(dedupeSkip = false) {
  if (!form.value.date || !form.value.variety || !form.value.amount) {
    ElMessage.warning(t('inc.msg.fillRequired'))
    return
  }
  saving.value = true
  let resaving = false   // 需求 2026-12-01 L6：查重重发时由递归层管理 saving
  try {
    const vObj = varieties.value.find(x => x.name === form.value.variety)
    const paid = +form.value.paid ? 1 : 0
    const payload = {
      date: form.value.date, variety: form.value.variety, variety_id: vObj ? vObj.id : '',
      weight: +form.value.weight || 0, price: +form.value.price || 0, amount: +form.value.amount || 0,
      channel: form.value.channel, grade: form.value.grade || '统货', customer: form.value.customer || '',
      paid, received_amount: paid ? (+form.value.amount || 0) : (+form.value.received_amount || 0),
      batch_id: batchStore.currentId
    }
    if (dedupeSkip) payload.dedupe_skip = 1
    if (form.value.id) await client.put('/incomes/' + form.value.id, payload)
    else {
      const r = await client.post('/incomes', payload)
      form.value.id = r.data.id
    }
    for (const f of incomeFiles.value) {
      try { await uploadMediaFile(f, form.value.id) } catch { ElMessage.warning(t('inc.msg.partialUploadFail')) }
    }
    dialogVisible.value = false
    await loadList()
    ElMessage.success(t('inc.msg.saved'))
  } catch (e) {
    const detail = e.response?.data?.detail || ''
    // 后端查重：同茬+日期+品种+重量+金额完全一致 → 确认后带 dedupe_skip 重发
    if (!form.value.id && detail.includes('疑似重复') &&
        (await confirmAction(detail + '\n\n' + t('inc.msg.confirmDuplicate'), t('inc.msg.duplicateTitle'), { type: 'warning' }))) {
      // 需求 2026-12-01 L6：外层 finally 立即清零会让重发请求飞行中按钮提前
      // 解锁，弱网下可并发提交——递归层自己管理 saving
      resaving = true
      return save(true)
    }
    ElMessage.error(detail || t('inc.msg.saveFail'))
  } finally {
    if (!resaving) saving.value = false
  }
}

async function remove(row) {
  if (!(await confirmAction(t('inc.msg.confirmDelete', { variety: row.variety }), t('inc.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/incomes/' + row.id)
  await loadList()
  ElMessage.success(t('inc.msg.deleted'))
}

watch(() => batchStore.currentId, () => { loadList(); loadVarieties() })
onMounted(async () => {
  if (canWrite.value) ui.setAction({ label: t('inc.action.create'), fn: openCreate })
  await batchStore.load()
  await Promise.all([loadList(), loadVarieties()])
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div class="card">
    <h3>
      <span>{{ $t('inc.title') }} <span class="hint">{{ $t('inc.hint.total', { total: fmtMoney(total), count: list.length, kg: kgTotal ? kgTotal.toLocaleString() : 0 }) }}</span></span>
      <span class="batch-box">
        <span class="batch-label">{{ $t('inc.batchLabel') }}</span>
        <el-select :model-value="batchStore.currentId" size="small" style="width: 170px" @change="batchStore.setCurrent">
          <el-option v-for="b in batchStore.batches" :key="b.id" :value="b.id"
                     :label="b.name + (b.status === 'active' ? '' : $t('inc.batchEnded'))" />
        </el-select>
      </span>
    </h3>
    <div class="inc-sum">
      <span>{{ $t('inc.summary.received') }} <b class="money in">{{ fmtMoney(received) }}</b></span>
      <span>{{ $t('inc.summary.unpaid') }} <b class="money out">{{ fmtMoney(outstanding) }}</b>{{ $t('inc.summary.unpaidSuffix', { count: unpaidCount }) }}</span>
    </div>
    <div v-if="isMobile" class="m-card-list">
      <MobileCard v-for="row in list" :key="row.id" :title="row.date" :subtitle="row.variety">
        <template #badges>
          <span class="badge" :class="row.grade === '精品' ? 'ok' : row.grade === '次果' ? 'warn' : ''">{{ enumLabel('grade', row.grade || '统货') }}</span>
          <span v-if="row.paid" class="badge ok">{{ $t('inc.tag.settled') }}</span>
          <span v-else class="badge warn">{{ $t('inc.tag.credit') }}</span>
        </template>
        <dl>
          <div>
            <dt>{{ $t('inc.table.amount') }}</dt>
            <dd><span class="money in">+{{ fmtMoney(row.amount) }}</span></dd>
          </div>
          <div>
            <dt>{{ $t('inc.table.weight') }} / {{ $t('inc.table.price') }}</dt>
            <dd>{{ row.weight || '—' }} kg · {{ row.price ? '¥' + row.price + '/kg' : '—' }}</dd>
          </div>
          <div>
            <dt>{{ $t('inc.table.received') }}</dt>
            <dd>{{ fmtMoney(receivedAmt(row)) }}</dd>
          </div>
          <div v-if="!row.paid">
            <dt>{{ $t('inc.tag.credit') }}</dt>
            <dd><span class="money out">{{ fmtMoney(+row.amount - (+row.received_amount || 0)) }}</span></dd>
          </div>
          <div v-if="row.channel">
            <dt>{{ $t('inc.table.channel') }}</dt>
            <dd>{{ row.channel }}</dd>
          </div>
          <div v-if="row.customer">
            <dt>{{ $t('inc.table.customer') }}</dt>
            <dd>{{ row.customer }}</dd>
          </div>
          <div v-if="incMediaCount(row.id)" class="m-card__wide">
            <dt>{{ $t('inc.table.voucher') }}</dt>
            <dd><span class="media-tag" @click="openIncMedia(row.id)">📷{{ incMediaCount(row.id) }}</span></dd>
          </div>
        </dl>
        <template #actions>
          <div v-if="canWrite" class="ops-wrap" style="display:flex;flex-wrap:wrap;gap:8px;width:100%">
            <el-button type="primary" plain @click="openPayment(row)">{{ $t('inc.btn.payment') }}</el-button>
            <template v-if="!row.harvest_id">
              <el-button @click="openEdit(row)">{{ $t('inc.btn.edit') }}</el-button>
              <el-button type="danger" plain @click="remove(row)">{{ $t('inc.btn.delete') }}</el-button>
            </template>
            <span v-else class="badge" style="background:var(--primary-soft);color:var(--primary-dark)">{{ $t('inc.tag.fromHarvest') }}</span>
          </div>
        </template>
      </MobileCard>
      <div v-if="!list.length" class="empty">{{ $t('inc.empty') }}</div>
    </div>
    <div v-else class="table-wrap">
      <el-table :data="list" v-loading="loading">
        <el-table-column prop="date" :label="$t('inc.table.date')" width="110" />
        <el-table-column prop="variety" :label="$t('inc.table.variety')" min-width="110" />
        <el-table-column :label="$t('inc.table.grade')" width="80">
          <template #default="{ row }">
            <span class="badge" :class="row.grade === '精品' ? 'ok' : row.grade === '次果' ? 'warn' : ''">{{ enumLabel('grade', row.grade || '统货') }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="$t('inc.table.weight')" width="90">
          <template #default="{ row }">{{ row.weight || '' }}</template>
        </el-table-column>
        <el-table-column :label="$t('inc.table.price')" width="100">
          <template #default="{ row }">{{ row.price || '' }}</template>
        </el-table-column>
        <el-table-column :label="$t('inc.table.amount')" width="110" align="right">
          <template #default="{ row }"><span class="money in">+{{ fmtMoney(row.amount) }}</span></template>
        </el-table-column>
        <el-table-column prop="channel" :label="$t('inc.table.channel')" min-width="90" />
        <el-table-column prop="customer" :label="$t('inc.table.customer')" min-width="90" />
        <el-table-column :label="$t('inc.table.settlement')" width="100">
          <template #default="{ row }">
            <span v-if="row.paid" class="badge ok">{{ $t('inc.tag.settled') }}</span>
            <span v-else class="badge warn">{{ $t('inc.tag.credit') }} {{ fmtMoney(+row.amount - (+row.received_amount || 0)) }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="$t('inc.table.voucher')" width="70">
          <template #default="{ row }">
            <span v-if="incMediaCount(row.id)" class="media-tag" :title="$t('inc.table.viewVoucher')" @click="openIncMedia(row.id)">📷{{ incMediaCount(row.id) }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="$t('inc.table.received')" width="100">
          <template #default="{ row }"><span class="money in">{{ fmtMoney(receivedAmt(row)) }}</span></template>
        </el-table-column>
        <el-table-column :label="$t('inc.table.actions')" width="230">
          <template #default="{ row }">
            <!-- 需求 2026-11-30：回款按钮与「采收生成」badge 在窄列里无间距、
                 挤压重叠；改用 flex 容器 + gap，放不下时自动换行 -->
            <div v-if="canWrite" class="ops-wrap">
              <el-button size="small" type="primary" plain @click="openPayment(row)">{{ $t('inc.btn.payment') }}</el-button>
              <template v-if="!row.harvest_id">
                <el-button size="small" @click="openEdit(row)">{{ $t('inc.btn.edit') }}</el-button>
                <el-button size="small" type="danger" plain @click="remove(row)">{{ $t('inc.btn.delete') }}</el-button>
              </template>
              <span v-else class="badge" style="background:var(--primary-soft);color:var(--primary-dark)">{{ $t('inc.tag.fromHarvest') }}</span>
            </div>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty :description="$t('inc.empty')" :image-size="80" />
        </template>
      </el-table>
    </div>
  </div>

  <div class="card">
    <h3>📋 {{ $t('inc.receivables.title') }} <span class="hint">{{ $t('inc.receivables.hint') }}</span></h3>
    <div v-if="!arrears.length" class="empty">{{ $t('inc.receivables.empty') }}</div>
    <div v-else-if="isMobile" class="m-card-list">
      <MobileCard v-for="row in arrears" :key="row.customer" :title="row.customer || '—'"
                  :subtitle="fmtMoney(row.amount)">
        <template #badges>
          <span class="badge" :class="daysSince(row.oldest) > 30 ? 'warn' : ''">{{ $t('inc.receivables.ageDays', { days: daysSince(row.oldest) }) }}</span>
        </template>
        <dl>
          <div>
            <dt>{{ $t('inc.receivables.unreceived') }}</dt>
            <dd><span class="money out">{{ fmtMoney(row.amount) }}</span></dd>
          </div>
          <div>
            <dt>{{ $t('inc.receivables.count') }}</dt>
            <dd>{{ row.count }}</dd>
          </div>
          <div class="m-card__wide">
            <dt>{{ $t('inc.receivables.oldest') }}</dt>
            <dd>{{ row.oldest }}</dd>
          </div>
        </dl>
      </MobileCard>
    </div>
    <div v-else class="table-wrap">
      <el-table :data="arrears" size="small">
        <el-table-column prop="customer" :label="$t('inc.receivables.customerChannel')" min-width="130" />
        <el-table-column :label="$t('inc.receivables.unreceived')" align="right">
          <template #default="{ row }"><span class="money out">{{ fmtMoney(row.amount) }}</span></template>
        </el-table-column>
        <el-table-column prop="count" :label="$t('inc.receivables.count')" width="80" />
        <el-table-column prop="oldest" :label="$t('inc.receivables.oldest')" width="110" />
        <el-table-column :label="$t('inc.receivables.age')" width="100">
          <template #default="{ row }"><span :class="{ 'overdue-text': daysSince(row.oldest) > 30 }">{{ $t('inc.receivables.ageDays', { days: daysSince(row.oldest) }) }}</span></template>
        </el-table-column>
      </el-table>
    </div>
  </div>

  <el-dialog v-model="dialogVisible" :title="form.id ? $t('inc.dialog.editTitle') : $t('inc.dialog.createTitle')" width="520px">
    <div class="form-grid">
      <div class="field"><label>{{ $t('inc.field.date') }}</label><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field"><label>{{ $t('inc.field.variety') }}</label>
        <el-select v-model="form.variety" filterable allow-create default-first-option :placeholder="$t('inc.field.varietyPlaceholder')" style="width:100%">
          <el-option v-for="v in varieties" :key="v.id" :value="v.name" :label="v.name" />
        </el-select>
      </div>
      <div class="field"><label>{{ $t('inc.field.weight') }}</label><el-input-number v-model="form.weight" :min="0" :step="0.1" :controls="false" style="width:100%" @change="autoAmount" /></div>
      <div class="field"><label>{{ $t('inc.field.price') }}</label><el-input-number v-model="form.price" :min="0" :precision="2" :controls="false" style="width:100%" @change="autoAmount" /></div>
      <div class="field"><label>{{ $t('inc.field.amount') }}</label><el-input-number v-model="form.amount" :min="0" :precision="2" :controls="false" style="width:100%" /></div>
      <div class="field"><label>{{ $t('inc.field.grade') }}</label>
        <el-select v-model="form.grade" style="width:100%">
          <el-option v-for="g in HARVEST_GRADES" :key="g" :value="g" :label="enumLabel('grade', g)" />
        </el-select>
      </div>
      <div class="field"><label>{{ $t('inc.field.channel') }}</label><el-input v-model="form.channel" :placeholder="$t('inc.field.channelPlaceholder')" /></div>
      <div class="field"><label>{{ $t('inc.field.customer') }}</label><el-input v-model="form.customer" :placeholder="$t('inc.field.customerPlaceholder')" /></div>
      <div class="field"><label>{{ $t('inc.field.settlementStatus') }}</label><el-switch v-model="form.paid" :active-value="1" :inactive-value="0" :active-text="$t('inc.field.settled')" :inactive-text="$t('inc.field.credit')" @change="onPaidChange" /></div>
      <div v-if="!+form.paid" class="field"><label>{{ $t('inc.field.receivedAmount') }}</label><el-input-number v-model="form.received_amount" :min="0" :precision="2" :controls="false" style="width:100%" /></div>
    </div>
    <div style="margin-top:14px">
      <div style="font-size:12px;color:var(--muted);margin-bottom:6px">{{ $t('inc.media.hint') }}</div>
      <div v-if="form.id && incMediaCount(form.id)" class="media-grid" style="margin-bottom:8px">
        <div v-for="m in mediaList.filter(m => m.income_id === form.id)" :key="m.id" class="media-item">
          <div class="media-thumb">
            <video v-if="m.type === 'video'" :src="mediaUrl(m.path)" controls preload="metadata"></video>
            <img v-else :src="mediaUrl(m.path)">
          </div>
          <div class="media-meta"><el-button size="small" type="danger" plain @click="delMedia(m)">{{ $t('inc.btn.delete') }}</el-button></div>
        </div>
      </div>
      <el-button size="small" @click="incomeFileInput.click()">{{ $t('inc.media.add') }}</el-button>
      <input ref="incomeFileInput" type="file" accept="image/*,video/*" multiple style="display:none" @change="onFilesPicked">
      <span v-if="incomeFiles.length" style="font-size:12px;color:var(--muted);margin-left:8px">{{ $t('inc.media.selected', { count: incomeFiles.length }) }}</span>
    </div>
    <template #footer>
      <el-button @click="dialogVisible = false">{{ $t('inc.btn.cancel') }}</el-button>
      <el-button type="primary" :loading="saving" @click="save">{{ $t('inc.btn.save') }}</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="paymentVisible" :title="$t('inc.payment.title')" width="540px">
    <div v-if="paymentIncome" class="form-grid">
      <div class="field full">
        <label>{{ $t('inc.payment.income') }}</label>
        <el-input :model-value="$t('inc.payment.incomeSummary', { variety: paymentIncome.variety || '', receivable: fmtMoney(paymentIncome.amount), pending: fmtMoney((+paymentIncome.amount || 0) - receivedAmt(paymentIncome)) })" readonly />
      </div>
      <div class="field"><label>{{ $t('inc.payment.date') }}</label><el-date-picker v-model="paymentForm.date" type="date" value-format="YYYY-MM-DD" style="width:100%" /></div>
      <div class="field"><label>{{ $t('inc.payment.amount') }}</label><el-input-number v-model="paymentForm.amount" :min="0" :precision="2" controls-position="right" style="width:100%" /></div>
      <div class="field full"><label>{{ $t('inc.payment.note') }}</label><el-input v-model="paymentForm.note" /></div>
      <div class="field full"><el-button size="small" type="primary" :loading="saving" @click="savePayment">{{ $t('inc.payment.record') }}</el-button></div>
    </div>
    <div v-if="paymentList.length && isMobile" class="m-card-list" style="margin-top:12px">
      <MobileCard v-for="row in paymentList" :key="row.id" :title="row.date"
                  :subtitle="fmtMoney(row.amount)">
        <dl>
          <div class="m-card__wide">
            <dt>{{ $t('inc.table.note') }}</dt>
            <dd>{{ row.note || '—' }}</dd>
          </div>
        </dl>
        <template v-if="canWrite" #actions>
          <el-button type="danger" plain @click="delPayment(row)">{{ $t('inc.btn.delete') }}</el-button>
        </template>
      </MobileCard>
    </div>
    <div v-else-if="paymentList.length" class="table-wrap" style="margin-top:12px">
      <el-table :data="paymentList" size="small">
        <el-table-column prop="date" :label="$t('inc.table.date')" width="110" />
        <el-table-column :label="$t('inc.table.amount')" align="right">
          <template #default="{ row }"><span class="money in">{{ fmtMoney(row.amount) }}</span></template>
        </el-table-column>
        <el-table-column prop="note" :label="$t('inc.table.note')" />
        <el-table-column :label="$t('inc.table.actions')" width="70">
          <template #default="{ row }"><el-button v-if="canWrite" size="small" type="danger" plain @click="delPayment(row)">{{ $t('inc.btn.delete') }}</el-button></template>
        </el-table-column>
      </el-table>
    </div>
    <div v-else class="empty" style="padding:16px">{{ $t('inc.payment.empty') }}</div>
    <template #footer><el-button @click="paymentVisible = false">{{ $t('inc.btn.close') }}</el-button></template>
  </el-dialog>

  <!-- 收入凭证查看 -->
  <el-dialog v-model="mediaDialogVisible" :title="$t('inc.media.dialogTitle')" width="560px">
    <div class="media-grid">
      <div v-for="m in dialogMedia" :key="m.id" class="media-item">
        <div class="media-thumb">
          <video v-if="m.type === 'video'" :src="mediaUrl(m.path)" controls preload="metadata"></video>
          <img v-else :src="mediaUrl(m.path)">
        </div>
        <div class="media-meta">
          <span>{{ m.date }}</span>
          <el-button size="small" type="danger" plain @click="delMedia(m)">{{ $t('inc.btn.delete') }}</el-button>
        </div>
      </div>
      <div v-if="!dialogMedia.length" class="empty">{{ $t('inc.media.empty') }}</div>
    </div>
  </el-dialog>
</template>

<style scoped>
.money-in-btn { color: #16a34a; }
/* 操作列：回款按钮与「采收生成」badge 之间 element-plus 的 .el-button+.el-button
   间距规则不生效（span 不是按钮），窄列里紧贴重叠；flex + gap 统一间距（2026-11-30） */
.ops-wrap { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.ops-wrap :deep(.el-button + .el-button) { margin-left: 0; }
.inc-sum { display: flex; gap: 24px; flex-wrap: wrap; font-size: 13px; color: var(--muted); margin-bottom: 12px; }
.inc-sum b { font-size: 15px; }
.overdue-text { color: var(--red); font-weight: 600; }
.media-tag {
  display: inline-flex; align-items: center; padding: 1px 8px; border-radius: 12px;
  background: var(--primary-soft); color: var(--primary-dark); font-size: 12px;
  cursor: pointer; margin-left: 6px;
}
.media-tag:hover { opacity: .8; }
.media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 10px; }
.media-item { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
.media-thumb { height: 100px; background: var(--bg); overflow: hidden; }
.media-thumb img, .media-thumb video { width: 100%; height: 100%; object-fit: cover; display: block; }
.media-meta { display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; font-size: 11px; color: var(--muted); }
</style>
