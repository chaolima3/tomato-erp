<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { enumLabel } from '../i18n'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '../stores/auth'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { fmtMoney, today } from '../utils/fmt'
import { INV_CAT } from '../utils/constants'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

const { t } = useI18n()
const ui = useUiStore()
const auth = useAuthStore()
const batchStore = useBatchStore()
const isMobile = useIsMobile()
const pt = ref([])
const inv = ref([])
const tplKey = () => 'pt_template_' + (auth.activeFarmId || 'default')
// 默认模板用稳定哨兵值存库/存 localStorage，显示时再翻译（英文用户不该看到中文默认值）
const DEFAULT_TPL = '__默认__'
// 兼容旧数据：此前默认模板以字面中文 '默认模板' 存进 localStorage 和 purchase_templates.template，
// 直接换哨兵会让老用户的清单突然变空。读到旧值时视为默认模板。
const LEGACY_TPL = '默认模板'
const stored = localStorage.getItem(tplKey())
const curTemplate = ref(!stored || stored === LEGACY_TPL ? DEFAULT_TPL : stored)
// 模板名只是显示层：默认模板走 enum 字典翻译，用户自建模板原样显示
const tplLabel = n => (n === DEFAULT_TPL ? enumLabel('purchaseTemplate', n) : n)
const dialogVisible = ref(false)
const tplDialogVisible = ref(false)
const stockInVisible = ref(false)
const stockInItems = ref([])
const saving = ref(false)
const form = ref({})
const newTplName = ref('')

// 旧数据里的 '默认模板' 与哨兵等价，读取时统一归一
const tplOf = t => (t.template === LEGACY_TPL ? DEFAULT_TPL : (t.template || DEFAULT_TPL))

const items = computed(() => pt.value.filter(t => tplOf(t) === curTemplate.value))
const tplList = computed(() => [...new Set([...pt.value.map(tplOf), curTemplate.value])])

async function load() {
  const [p, v] = await Promise.all([
    client.get('/purchase_templates'), client.get('/inventory')
  ])
  pt.value = p.data
  inv.value = v.data
}

/* ---------- 模板管理 ---------- */
function switchTemplate(name) {
  curTemplate.value = name
  localStorage.setItem(tplKey(), name)
}

function newTemplate() {
  newTplName.value = ''
  tplDialogVisible.value = true
}

async function saveTemplate() {
  const n = newTplName.value.trim()
  if (!n) { ElMessage.warning(t('purch.msg.fillTemplateName')); return }
  switchTemplate(n)
  tplDialogVisible.value = false
  ElMessage.success(t('purch.msg.templateSwitched', { name: n }))
}

async function delTemplate() {
  if (!items.value.length) { ElMessage.warning(t('purch.msg.templateEmpty')); return }
  if (!(await confirmAction(t('purch.msg.confirmDeleteTemplate', { name: tplLabel(curTemplate.value), count: items.value.length }), t('purch.msg.deleteTitle'), { type: 'warning' }))) return
  for (const t of items.value) await client.delete('/purchase_templates/' + t.id)
  switchTemplate(DEFAULT_TPL)
  await load()
  ElMessage.success(t('purch.msg.templateDeleted'))
}

function openPt(id) {
  const t = id ? pt.value.find(x => x.id === id) : null
  form.value = {
    id: id || '', name: t?.name || '', category: t?.category || '肥料',
    qty: t?.qty ?? null, unit: t?.unit || '', note: t?.note || ''
  }
  dialogVisible.value = true
}

async function savePt() {
  if (!form.value.name.trim()) { ElMessage.warning(t('purch.msg.fillItemName')); return }
  const payload = {
    name: form.value.name.trim(), category: form.value.category,
    qty: +form.value.qty || 0, unit: form.value.unit.trim() || 'kg',
    note: form.value.note.trim(), template: curTemplate.value
  }
  if (form.value.id) await client.put('/purchase_templates/' + form.value.id, payload)
  else await client.post('/purchase_templates', payload)
  dialogVisible.value = false
  await load()
  ElMessage.success(t('purch.msg.saved'))
}

async function delPt(t) {
  if (!(await confirmAction(t('purch.msg.confirmDeleteItem', { name: t.name }), t('purch.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/purchase_templates/' + t.id)
  await load()
  ElMessage.success(t('purch.msg.deleted'))
}

/* ---------- 购买清单 ---------- */
const CAT_ORDER = ['肥料', '农药', '农膜', '种子/种苗', '工具', '其他']
const groups = computed(() => {
  const g = {}
  items.value.forEach(t => { const c = t.category || '其他'; (g[c] = g[c] || []).push(t) })
  return Object.entries(g).sort((a, b) => {
    const ia = CAT_ORDER.indexOf(a[0]), ib = CAT_ORDER.indexOf(b[0])
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib)
  })
})
function invOf(name) { return inv.value.find(i => i.name === name) }
function gapOf(t) {
  const stock = invOf(t.name) ? (+invOf(t.name).stock || 0) : 0
  return Math.max(0, (+t.qty || 0) - stock)
}
const totalNeed = computed(() => items.value.filter(t => gapOf(t) > 0).length)
const budget = computed(() => items.value.reduce((s, t) => {
  const p = +(invOf(t.name)?.price || 0)
  return s + (p > 0 ? gapOf(t) * p : 0)
}, 0))
const missingPrice = computed(() => items.value.filter(t => gapOf(t) > 0 && !(+(invOf(t.name)?.price || 0) > 0)).length)

const lowStock = computed(() => inv.value
  .filter(i => (+i.stock) <= (+i.min))
  .map(i => ({ ...i, gap: Math.max(+i.min || 0, (+i.min || 0) * 2 - (+i.stock || 0)) }))
  .sort((a, b) => b.gap - a.gap))

async function addLow(i) {
  const exist = items.value.find(t => t.name === i.name)
  if (exist) {
    await client.put('/purchase_templates/' + exist.id, {
      name: exist.name, category: exist.category, unit: exist.unit,
      qty: Math.max(+exist.qty || 0, i.gap), note: exist.note || '库存预警补充', template: curTemplate.value
    })
  } else {
    await client.post('/purchase_templates', {
      name: i.name, category: i.category, unit: i.unit, qty: i.gap,
      note: '库存预警补充', template: curTemplate.value
    })
  }
}

async function addAllLow() {
  if (!lowStock.value.length) { ElMessage.warning(t('purch.msg.noLowStock')); return }
  for (const i of lowStock.value) await addLow(i)
  await load()
  ElMessage.success(t('purch.msg.addedToList', { count: lowStock.value.length }))
}

async function addOneLow(i) {
  await addLow(i)
  await load()
  ElMessage.success(t('purch.msg.addedItem', { name: i.name }))
}

function openStockIn() {
  const lack = items.value.filter(t => gapOf(t) > 0)
  if (!lack.length) { ElMessage.warning(t('purch.msg.nothingToBuy')); return }
  stockInItems.value = lack.map(t => {
    const i = invOf(t.name)
    return {
      name: t.name, category: t.category, unit: t.unit, gap: gapOf(t),
      inventory_id: i?.id || '', price: +(i?.price || 0)
    }
  })
  stockInVisible.value = true
}

async function saveStockIn() {
  if (stockInItems.value.some(i => !( +i.price > 0))) {
    ElMessage.warning(t('purch.msg.fillPrices'))
    return
  }
  saving.value = true
  try {
    for (const i of stockInItems.value) {
      let invId = i.inventory_id
      if (!invId) {
        const r = await client.post('/inventory', {
          name: i.name, category: i.category, unit: i.unit, stock: 0, min: 0, price: +i.price
        })
        invId = r.data.id
      }
      await client.post('/inventory_purchases', {
        inventory_id: invId, date: today(), qty: i.gap, unit_price: +i.price,
        amount: +(i.gap * +i.price).toFixed(2), supplier: '', batch_no: '',
        expiry_date: '', payable: 0, note: '购买清单补货'
      })
    }
    stockInVisible.value = false
    await load()
    ElMessage.success(t('purch.msg.stockedIn'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('purch.msg.stockInFail'))
  } finally {
    saving.value = false
  }
}

async function copyPurchase() {
  if (!items.value.length) { ElMessage.warning(t('purch.msg.configureFirst')); return }
  const lines = items.value.map(t => {
    const stock = invOf(t.name) ? (+invOf(t.name).stock || 0) : 0
    const need = +t.qty || 0
    const gap = Math.max(0, need - stock)
    return t('purch.copy.item', { category: t.category ? enumLabel('invCat', t.category) : enumLabel('invCat', '其他'), name: t.name, need: need, unit: t.unit, stock: stock }) +
      (gap > 0 ? t('purch.copy.needBuy', { gap: gap, unit: t.unit }) : t('purch.copy.enough'))
  })
  const text = t('purch.copy.header', { batch: batchStore.current?.name || t('purch.copy.currentBatch'), template: tplLabel(curTemplate.value) }) + '\n' + lines.join('\n')
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success(t('purch.msg.copied'))
  } catch {
    ElMessage.error(t('purch.msg.copyFail'))
  }
}

onMounted(async () => {
  ui.setAction({ label: t('purch.action.addItem'), fn: () => openPt() })
  batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div class="card">
    <h3>{{ $t('purch.template.title') }} <span class="hint">{{ $t('purch.template.hint') }}</span></h3>
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:12px">
      <span style="font-size:13px;color:var(--muted)">{{ $t('purch.template.label') }}</span>
      <el-select :model-value="curTemplate" size="small" style="width:180px" @change="switchTemplate">
        <el-option v-for="n in tplList" :key="n" :value="n" :label="tplLabel(n)" />
      </el-select>
      <el-button size="small" @click="newTemplate">{{ $t('purch.template.new') }}</el-button>
      <el-button size="small" type="danger" plain @click="delTemplate">{{ $t('purch.template.deleteCurrent') }}</el-button>
    </div>
    <div v-if="!items.length" class="empty">{{ $t('purch.template.empty') }}</div>
    <div v-else-if="isMobile" class="m-card-list">
      <MobileCard v-for="row in items" :key="row.id" :title="row.name" :subtitle="enumLabel('invCat', row.category || '其他')">
        <dl>
          <div>
            <dt>{{ $t('purch.table.perBatchQty') }}</dt>
            <dd>{{ row.qty }} {{ row.unit }}</dd>
          </div>
          <div v-if="row.note">
            <dt>{{ $t('purch.table.note') }}</dt>
            <dd>{{ row.note }}</dd>
          </div>
        </dl>
        <template #actions>
          <el-button @click="openPt(row.id)">{{ $t('purch.btn.edit') }}</el-button>
          <el-button type="danger" plain @click="delPt(row)">{{ $t('purch.btn.delete') }}</el-button>
        </template>
      </MobileCard>
    </div>
    <div v-else class="table-wrap">
      <el-table :data="items" size="small">
        <el-table-column prop="name" :label="$t('purch.table.item')" min-width="120" />
        <el-table-column :label="$t('purch.table.category')" width="110">
          <template #default="{ row }">{{ enumLabel('invCat', row.category || '其他') }}</template>
        </el-table-column>
        <el-table-column :label="$t('purch.table.perBatchQty')" width="110">
          <template #default="{ row }">{{ row.qty }} {{ row.unit }}</template>
        </el-table-column>
        <el-table-column prop="note" :label="$t('purch.table.note')" min-width="120" />
        <el-table-column :label="$t('purch.table.actions')" width="140">
          <template #default="{ row }">
            <el-button size="small" @click="openPt(row.id)">{{ $t('purch.btn.edit') }}</el-button>
            <el-button size="small" type="danger" plain @click="delPt(row)">{{ $t('purch.btn.delete') }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>

  <div class="card">
    <h3>
      <span>⚠️ {{ $t('purch.lowstock.title') }} <span class="hint">{{ $t('purch.lowstock.hint') }}</span></span>
      <el-button v-if="lowStock.length" size="small" type="primary" plain @click="addAllLow">{{ $t('purch.lowstock.addAll') }}</el-button>
    </h3>
    <div v-if="!lowStock.length" class="empty">{{ $t('purch.lowstock.empty') }}</div>
    <div v-else-if="isMobile" class="m-card-list">
      <MobileCard v-for="row in lowStock" :key="row.name" :title="row.name" :subtitle="enumLabel('invCat', row.category || '其他')">
        <template #badges>
          <span class="badge warn">{{ $t('purch.tag.needBuy') }}</span>
        </template>
        <dl>
          <div>
            <dt>{{ $t('purch.table.currentStock') }}</dt>
            <dd>{{ row.stock }} {{ row.unit }}</dd>
          </div>
          <div>
            <dt>{{ $t('purch.table.minStock') }}</dt>
            <dd>{{ row.min }} {{ row.unit }}</dd>
          </div>
          <div class="m-card__wide">
            <dt>{{ $t('purch.table.suggestedRestock') }}</dt>
            <dd><span class="money out">{{ row.gap }} {{ row.unit }}</span></dd>
          </div>
        </dl>
        <template #actions>
          <el-button @click="addOneLow(row)">{{ $t('purch.lowstock.addOne') }}</el-button>
        </template>
      </MobileCard>
    </div>
    <div v-else class="table-wrap">
      <el-table :data="lowStock" size="small">
        <el-table-column prop="name" :label="$t('purch.table.item')" min-width="120" />
        <el-table-column :label="$t('purch.table.category')" width="100">
          <template #default="{ row }">{{ enumLabel('invCat', row.category || '其他') }}</template>
        </el-table-column>
        <el-table-column :label="$t('purch.table.currentStock')" width="110">
          <template #default="{ row }">{{ row.stock }} {{ row.unit }}</template>
        </el-table-column>
        <el-table-column :label="$t('purch.table.minStock')" width="110">
          <template #default="{ row }">{{ row.min }} {{ row.unit }}</template>
        </el-table-column>
        <el-table-column :label="$t('purch.table.suggestedRestock')" width="110">
          <template #default="{ row }"><span class="money out">{{ row.gap }} {{ row.unit }}</span></template>
        </el-table-column>
        <el-table-column :label="$t('purch.table.actions')" width="130">
          <template #default="{ row }"><el-button size="small" @click="addOneLow(row)">{{ $t('purch.lowstock.addOne') }}</el-button></template>
        </el-table-column>
      </el-table>
    </div>
  </div>

  <div class="card">
    <h3>
      <span>{{ $t('purch.list.title') }} <span class="hint">{{ $t('purch.list.hint') }}</span></span>
      <span>
        <el-button size="small" @click="load">{{ $t('purch.list.regenerate') }}</el-button>
        <el-button size="small" type="primary" @click="openStockIn">{{ $t('purch.list.stockIn') }}</el-button>
        <el-button size="small" @click="copyPurchase">{{ $t('purch.list.copy') }}</el-button>
      </span>
    </h3>
    <div v-if="!items.length" class="empty">{{ $t('purch.list.empty') }}</div>
    <template v-else>
      <div style="font-size:13px;color:var(--muted);margin-bottom:8px">
        {{ $t('purch.list.summary', { template: tplLabel(curTemplate), total: items.length, need: totalNeed }) }}
        {{ $t('purch.list.budgetLabel') }} <b>{{ fmtMoney(budget) }}</b>
        <span v-if="missingPrice" style="color:var(--red)">{{ $t('purch.list.missingPrice', { count: missingPrice }) }}</span>
      </div>
      <div v-for="[cat, list] in groups" :key="cat" style="margin-bottom:14px">
        <div style="font-size:13px;font-weight:600;margin:10px 0 6px">
          {{ cat }} <span style="color:var(--muted);font-weight:400">({{ $t('purch.list.itemsCount', { count: list.length }) }})</span>
        </div>
        <div v-if="isMobile" class="m-card-list">
          <MobileCard v-for="row in list" :key="row.name" :title="row.name"
                      :subtitle="(+row.qty || 0) + ' ' + row.unit">
            <template #badges>
              <span class="badge" :class="gapOf(row) <= 0 ? 'ok' : 'warn'">{{ gapOf(row) <= 0 ? $t('purch.tag.enough') : $t('purch.tag.needBuy') }}</span>
            </template>
            <dl>
              <div>
                <dt>{{ $t('purch.table.currentStock') }}</dt>
                <dd><span :class="{ 'money out': gapOf(row) > 0 }">{{ invOf(row.name) ? (+invOf(row.name).stock || 0) : 0 }} {{ row.unit }}</span></dd>
              </div>
              <div>
                <dt>{{ $t('purch.table.needBuy') }}</dt>
                <dd><span :class="gapOf(row) <= 0 ? 'money in' : 'money out'">{{ gapOf(row) <= 0 ? '—' : gapOf(row) + ' ' + row.unit }}</span></dd>
              </div>
            </dl>
          </MobileCard>
        </div>
        <div v-else class="table-wrap">
          <el-table :data="list" size="small">
            <el-table-column prop="name" :label="$t('purch.table.item')" min-width="120" />
            <el-table-column :label="$t('purch.table.perBatchQty')" width="110">
              <template #default="{ row }">{{ +row.qty || 0 }} {{ row.unit }}</template>
            </el-table-column>
            <el-table-column :label="$t('purch.table.currentStock')" width="110">
              <template #default="{ row }">
                <span :class="{ 'money out': gapOf(row) > 0 }">{{ invOf(row.name) ? (+invOf(row.name).stock || 0) : 0 }} {{ row.unit }}</span>
              </template>
            </el-table-column>
            <el-table-column :label="$t('purch.table.needBuy')" width="110">
              <template #default="{ row }">
                <span :class="gapOf(row) <= 0 ? 'money in' : 'money out'">{{ gapOf(row) <= 0 ? '—' : gapOf(row) + ' ' + row.unit }}</span>
              </template>
            </el-table-column>
            <el-table-column :label="$t('purch.table.status')" width="90">
              <template #default="{ row }">
                <span class="badge" :class="gapOf(row) <= 0 ? 'ok' : 'warn'">{{ gapOf(row) <= 0 ? $t('purch.tag.enough') : $t('purch.tag.needBuy') }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </template>
  </div>

  <el-dialog v-model="stockInVisible" :title="$t('purch.stockin.title')" width="680px">
    <div class="hint-text">{{ $t('purch.stockin.hint') }}</div>
    <div v-if="isMobile" class="m-card-list" style="margin-top:10px">
      <MobileCard v-for="row in stockInItems" :key="row.name" :title="row.name"
                  :subtitle="row.gap + ' ' + row.unit">
        <dl>
          <div>
            <dt>{{ $t('purch.stockin.qtyToStockIn') }}</dt>
            <dd>{{ row.gap }} {{ row.unit }}</dd>
          </div>
          <div class="m-card__wide">
            <dt>{{ $t('purch.stockin.unitPrice') }}</dt>
            <dd><el-input-number v-model="row.price" :min="0" :precision="2" controls-position="right" style="width:100%" /></dd>
          </div>
          <div class="m-card__wide">
            <dt>{{ $t('purch.table.amount') }}</dt>
            <dd><span class="money out">{{ fmtMoney((+row.gap || 0) * (+row.price || 0)) }}</span></dd>
          </div>
        </dl>
      </MobileCard>
    </div>
    <div v-else class="table-wrap" style="margin-top:10px">
      <el-table :data="stockInItems" size="small">
        <el-table-column prop="name" :label="$t('purch.table.item')" min-width="130" />
        <el-table-column :label="$t('purch.stockin.qtyToStockIn')" width="110">
          <template #default="{ row }">{{ row.gap }} {{ row.unit }}</template>
        </el-table-column>
        <el-table-column :label="$t('purch.stockin.unitPrice')" width="190">
          <template #default="{ row }">
            <el-input-number v-model="row.price" :min="0" :precision="2" controls-position="right" style="width:100%" />
          </template>
        </el-table-column>
        <el-table-column :label="$t('purch.table.amount')" align="right">
          <template #default="{ row }"><span class="money out">{{ fmtMoney((+row.gap || 0) * (+row.price || 0)) }}</span></template>
        </el-table-column>
      </el-table>
    </div>
    <template #footer>
      <el-button @click="stockInVisible = false">{{ $t('purch.btn.cancel') }}</el-button>
      <el-button type="primary" :loading="saving" @click="saveStockIn">{{ $t('purch.stockin.confirm') }}</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="dialogVisible" :title="form.id ? $t('purch.itemDialog.editTitle') : $t('purch.itemDialog.createTitle')" width="480px">
    <div class="form-grid">
      <div class="field"><label>{{ $t('purch.field.name') }}</label><el-input v-model="form.name" :placeholder="$t('purch.field.namePlaceholder')" /></div>
      <div class="field"><label>{{ $t('purch.field.category') }}</label>
        <el-select v-model="form.category" style="width:100%">
          <el-option v-for="c in INV_CAT" :key="c" :value="c" :label="enumLabel('invCat', c)" />
        </el-select>
      </div>
      <div class="field"><label>{{ $t('purch.field.qty') }}</label><el-input-number v-model="form.qty" :min="0" :step="0.1" :controls="false" style="width:100%" :placeholder="$t('purch.field.qtyPlaceholder')" /></div>
      <div class="field"><label>{{ $t('purch.field.unit') }}</label><el-input v-model="form.unit" :placeholder="$t('purch.field.unitPlaceholder')" /></div>
      <div class="field full"><label>{{ $t('purch.field.note') }}</label><el-input v-model="form.note" /></div>
    </div>
    <template #footer>
      <el-button @click="dialogVisible = false">{{ $t('purch.btn.cancel') }}</el-button>
      <el-button type="primary" :loading="saving" @click="savePt">{{ $t('purch.btn.save') }}</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="tplDialogVisible" :title="$t('purch.tplDialog.title')" width="400px">
    <div class="field"><label>{{ $t('purch.tplDialog.name') }}</label><el-input v-model="newTplName" :placeholder="$t('purch.tplDialog.namePlaceholder')" /></div>
    <template #footer>
      <el-button @click="tplDialogVisible = false">{{ $t('purch.btn.cancel') }}</el-button>
      <el-button type="primary" @click="saveTemplate">{{ $t('purch.tplDialog.create') }}</el-button>
    </template>
  </el-dialog>
</template>
