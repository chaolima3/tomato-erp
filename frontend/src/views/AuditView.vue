<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { i18n } from '../i18n'
import auditZh from '../i18n/locales/zh/audit'
import auditEn from '../i18n/locales/en/audit'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useUiStore } from '../stores/ui'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

i18n.global.mergeLocaleMessage('zh', { audit: auditZh })
i18n.global.mergeLocaleMessage('en', { audit: auditEn })

const { t } = useI18n()
const ui = useUiStore()
const auth = useAuthStore()
const isMobile = useIsMobile()
const list = ref([])
const loading = ref(false)
const keyword = ref('')
const action = ref('')
const userFilter = ref('')
/* 审计 2026-11-29 P1-1：新增"站点级"作用域。
   管理员重置成员密码、删除账号这类操作不归属任何农场，过去没有留痕；
   现在记为 scope='site'，只有站点管理员能看到。 */
const scope = ref('farm')

const users = computed(() => [...new Set(list.value.map(r => r.username).filter(Boolean))])

const shown = computed(() => list.value.filter(r => {
  if (action.value && r.action !== action.value) return false
  if (userFilter.value && r.username !== userFilter.value) return false
  if (!keyword.value) return true
  const k = keyword.value.toLowerCase()
  return [r.username, r.resource, r.detail, r.ip, humanDetail(r)].some(v => String(v || '').toLowerCase().includes(k))
}))

const actionLabel = a => ({
  POST: t('audit.action.post'), PUT: t('audit.action.put'), DELETE: t('audit.action.del'),
  RESET_PASSWORD: t('audit.action.resetPwd'), DELETE_ACCOUNT: t('audit.action.delAccount')
}[a] || a)
const RES_KEYS = ['harvests', 'expenses', 'incomes', 'income_payments',
  'tasks', 'environment', 'pest_scouting', 'pest_treatments',
  'fertigations', 'usages', 'logs', 'inventory',
  'inventory_purchases', 'batches', 'varieties',
  'experiments', 'plots', 'task_templates',
  'purchase_templates', 'contacts', 'media',
  'handovers', 'farms', 'users']
const resLabel = r => (r === 'admin/accounts' ? t('audit.res.adminAccounts') : (RES_KEYS.includes(r) ? t('audit.res.' + r) : r))

function parseDetail(row) {
  const s = String(row.detail || '')
  const i = s.indexOf(' | ')
  const path = i >= 0 ? s.slice(0, i) : s
  let body = {}
  if (i >= 0) {
    try { body = JSON.parse(s.slice(i + 3)) } catch { body = {} }
  }
  return { path, body }
}
const num = v => (v == null || v === '' ? 0 : +v)
const money = v => '¥' + num(v).toFixed(2)

function humanDetail(row) {
  const { body } = parseDetail(row)
  const a = row.action
  const r = row.resource
  // 站点级操作：detail 是人写的短句，直接展示
  if (a === 'RESET_PASSWORD') return String(row.detail || t('audit.detail.resetPwdDefault'))
  if (a === 'DELETE_ACCOUNT') return String(row.detail || t('audit.detail.delAccountDefault'))
  if (a === 'POST') {
    if (r === 'harvests') return t('audit.detail.harvestPost', {
      grade: body.grade || t('audit.detail.gradeMixed'), weight: num(body.weight),
      price: body.price ? ' × ' + money(body.price) + '/kg' : '',
      total: body.price ? ' = ' + money(num(body.weight) * num(body.price)) : '',
      force: body.force ? t('audit.detail.forced') : ''
    })
    if (r === 'expenses') return t('audit.detail.expensesPost', {
      category: body.category || '', item: body.item || '', amount: money(body.amount),
      credit: body.payable ? t('audit.detail.onCredit') : ''
    })
    if (r === 'incomes') return t('audit.detail.incomesPost', { variety: body.variety || '', weight: num(body.weight), amount: money(body.amount) })
    if (r === 'income_payments') return t('audit.detail.paymentPost', { amount: money(body.amount) })
    if (r === 'inventory_purchases') return t('audit.detail.purchasePost', { qty: body.qty || 0, unit: money(body.unit_price), amount: money(body.amount) })
    if (r === 'usages') return t('audit.detail.usagePost', { name: body.name || '', qty: num(body.qty), unit: body.unit || '' })
    if (r === 'tasks') return t('audit.detail.taskPost', { title: body.title || '', due: body.due_date || '' })
    if (r === 'environment') return t('audit.detail.envPost', { date: body.date || '', slot: body.slot || '', temp: body.temp ?? '—', humidity: body.humidity ?? '—' })
    if (r === 'pest_scouting') return t('audit.detail.scoutingPost', { pest: body.pest_name || t('audit.detail.unconfirmed'), severity: body.severity || '' })
    if (r === 'pest_treatments') return t('audit.detail.treatmentPost', { product: body.product || '', days: body.safe_interval ?? '—' })
    if (r === 'fertigations') return t('audit.detail.fertigationPost', { kind: body.kind || '', formula: body.formula || '' })
    if (r === 'logs') return t('audit.detail.logPost', { type: body.type || '', detail: body.detail || '' })
    if (r === 'handovers') return t('audit.detail.handoverPost', { todo: body.todo || '' })
    if (r === 'inventory') return t('audit.detail.inventoryPost', { name: body.name || '' })
    if (r === 'batches') return t('audit.detail.batchPost', { name: body.name || '' })
    if (r === 'varieties') return t('audit.detail.varietyPost', { name: body.name || '' })
    const newName = body.name || body.title
    return t('audit.detail.newResource', { res: resLabel(r), suffix: newName ? t('audit.detail.nameColon') + newName : '' })
  }
  if (a === 'PUT') {
    if (r === 'tasks' && body.status === 'done') return t('audit.detail.taskDone', {
      suffix: body.title ? t('audit.detail.nameColon') + body.title : '',
      id: String(row.resource_id || '').slice(0, 8)
    })
    if (r === 'harvests') return t('audit.detail.harvestPut')
    if (r === 'environment') return t('audit.detail.envPut')
    if (r === 'batches') return t('audit.detail.batchPut', { suffix: body.name ? t('audit.detail.nameColon') + body.name : '' })
    return t('audit.detail.putResource', { res: resLabel(r) })
  }
  if (a === 'DELETE') {
    if (r === 'pest_treatments') return t('audit.detail.treatmentDelete')
    return t('audit.detail.deleteResource', { res: resLabel(r) })
  }
  return t('audit.detail.fallback', { action: actionLabel(a), res: resLabel(r) })
}

const limit = ref(500)
const hasMore = ref(false)

async function load() {
  loading.value = true
  try {
    // 后端最多返回 1000 条且不自动清理（审计记录只增不减），
    // 这里多取一条用来判断是否还有更早的记录
    const url = scope.value === 'site' ? '/admin/audit_logs' : '/audit_logs'
    const r = await client.get(url, { params: { limit: limit.value + 1 } })
    hasMore.value = r.data.length > limit.value
    list.value = r.data.slice(0, limit.value)
  } finally { loading.value = false }
}

async function loadMore() {
  limit.value = Math.min(limit.value + 500, 1000)
  await load()
}

function switchScope(s) {
  scope.value = s
  action.value = ''
  userFilter.value = ''
  keyword.value = ''
  list.value = []
  limit.value = 500
  load()
}

onMounted(async () => {
  ui.setAction({ label: t('audit.action.refresh'), fn: load })
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div>
    <div class="card">
      <div class="audit-bar">
        <div class="filters">
          <button class="cat-chip" :class="{ on: scope === 'farm' }" @click="scope === 'farm' || switchScope('farm')">{{ $t('audit.scope.farm') }}</button>
          <button v-if="auth.isAdmin" class="cat-chip" :class="{ on: scope === 'site' }" @click="scope === 'site' || switchScope('site')">{{ $t('audit.scope.site') }}</button>
        </div>
        <div class="filters">
          <button class="cat-chip" :class="{ on: action === '' }" @click="action = ''">{{ $t('audit.action.all') }}</button>
          <button class="cat-chip" :class="{ on: action === 'POST' }" @click="action = 'POST'">{{ $t('audit.action.post') }}</button>
          <button class="cat-chip" :class="{ on: action === 'PUT' }" @click="action = 'PUT'">{{ $t('audit.action.put') }}</button>
          <button class="cat-chip" :class="{ on: action === 'DELETE' }" @click="action = 'DELETE'">{{ $t('audit.action.del') }}</button>
          <button v-if="scope === 'site'" class="cat-chip" :class="{ on: action === 'RESET_PASSWORD' }" @click="action = 'RESET_PASSWORD'">{{ $t('audit.action.resetPwd') }}</button>
          <button v-if="scope === 'site'" class="cat-chip" :class="{ on: action === 'DELETE_ACCOUNT' }" @click="action = 'DELETE_ACCOUNT'">{{ $t('audit.action.delAccount') }}</button>
        </div>
        <div class="filters" style="gap: 8px">
          <el-select v-model="userFilter" clearable :placeholder="$t('audit.filter.userPh')" style="width: 150px">
            <el-option v-for="u in users" :key="u" :value="u" :label="u" />
          </el-select>
          <el-input v-model="keyword" :placeholder="$t('audit.filter.keywordPh')" clearable style="width:240px" />
        </div>
      </div>
      <div class="hint-text">
        <template v-if="scope === 'site'">
          {{ $t('audit.hint.siteA') }}<b>{{ $t('audit.hint.siteB') }}</b>{{ $t('audit.hint.siteC') }}
        </template>
        <template v-else>
          {{ $t('audit.hint.farm', { limit }) }}
        </template>
      </div>
    </div>

    <div class="card">
      <h3>{{ $t('audit.title') }} <span class="hint">{{ $t('audit.countHint', { count: shown.length }) }}</span></h3>
      <div v-if="isMobile" class="m-card-list">
        <MobileCard v-for="(row, i) in shown" :key="row.id || i" :title="row.created_at" :subtitle="row.username">
          <template #badges>
            <span class="tag">{{ actionLabel(row.action) }}</span>
            <span class="badge" :class="row.status < 400 ? 'ok' : 'warn'">{{ row.status }}</span>
          </template>
          <dl>
            <div>
              <dt>{{ $t('audit.table.type') }}</dt>
              <dd>{{ resLabel(row.resource) || '—' }}</dd>
            </div>
            <div>
              <dt>{{ $t('audit.table.ip') }}</dt>
              <dd>{{ row.ip || '—' }}</dd>
            </div>
            <div class="m-card__wide">
              <dt>{{ $t('audit.table.what') }}</dt>
              <dd>{{ humanDetail(row) }}</dd>
            </div>
          </dl>
        </MobileCard>
        <div v-if="!shown.length" class="empty">{{ $t('audit.table.empty') }}</div>
        <div v-if="hasMore" style="text-align:center;margin-top:10px">
          <el-button :loading="loading" @click="loadMore">{{ $t('audit.table.loadMore') }}</el-button>
        </div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="shown" v-loading="loading" size="small">
          <el-table-column prop="created_at" :label="$t('audit.table.time')" width="170" />
          <el-table-column prop="username" :label="$t('audit.table.user')" width="110" />
          <el-table-column :label="$t('audit.table.action')" width="80">
            <template #default="{ row }"><span class="tag">{{ actionLabel(row.action) }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('audit.table.type')" width="100">
            <template #default="{ row }">{{ resLabel(row.resource) }}</template>
          </el-table-column>
          <el-table-column :label="$t('audit.table.what')" min-width="320" show-overflow-tooltip>
            <template #default="{ row }">
              <span :title="parseDetail(row).path">{{ humanDetail(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="ip" :label="$t('audit.table.ip')" width="130" />
          <el-table-column :label="$t('audit.table.status')" width="80">
            <template #default="{ row }"><span class="badge" :class="row.status < 400 ? 'ok' : 'warn'">{{ row.status }}</span></template>
          </el-table-column>
          <template #empty>
            <el-empty :description="$t('audit.table.empty')" :image-size="80" />
          </template>
        </el-table>
        <div v-if="hasMore" style="text-align:center;margin-top:10px">
          <el-button size="small" :loading="loading" @click="loadMore">{{ $t('audit.table.loadMore') }}</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.audit-bar { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
.filters { display: flex; flex-wrap: wrap; }
.hint-text { font-size: 12px; color: var(--muted); margin-top: 6px; }
</style>
