<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { useI18n } from 'vue-i18n'
import { useUiStore } from '../stores/ui'
import { useAuthStore } from '../stores/auth'
import { enumLabel } from '../i18n'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}


const { t } = useI18n()
const ui = useUiStore()
const isMobile = useIsMobile()
const auth = useAuthStore()
const isOwner = () => auth.isAdmin || auth.activeFarm?.role === 'owner'
const list = ref([])
const dialogVisible = ref(false)
const saving = ref(false)
const form = ref({ id: '', name: '', type: '小工零工', phone: '', wechat: '', note: '' })

const CON_TYPES = ['小工零工', '农资店老板', '安全管理人员', '其他']
const CON_TYPE_COLOR = { '小工零工': '#8b5cf6', '农资店老板': '#22c55e', '安全管理人员': '#2563eb', '其他': '#64748b' }

async function load() {
  const r = await client.get('/contacts')
  list.value = r.data
}

function openCreate() {
  form.value = { id: '', name: '', type: '小工零工', phone: '', wechat: '', note: '' }
  dialogVisible.value = true
}

function openEdit(c) {
  form.value = { id: c.id, name: c.name, type: c.type || '其他', phone: c.phone || '', wechat: c.wechat || '', note: c.note || '' }
  dialogVisible.value = true
}

async function save() {
  const f = form.value
  if (!f.name.trim()) { ElMessage.warning(t('contacts.msg.fillName')); return }
  if (!f.phone.trim() && !f.wechat.trim()) { ElMessage.warning(t('contacts.msg.fillPhoneOrWechat')); return }
  if (saving.value) return   // 双击会创建重复联系人（无唯一约束）
  saving.value = true
  try {
    const payload = { name: f.name.trim(), type: f.type, phone: f.phone.trim(), wechat: f.wechat.trim(), note: f.note.trim() }
    if (f.id) await client.put('/contacts/' + f.id, payload)
    else await client.post('/contacts', payload)
    dialogVisible.value = false
    await load()
    ElMessage.success(t('contacts.msg.saved'))
  } finally {
    saving.value = false
  }
}

async function remove(c) {
  if (!(await confirmAction(t('contacts.msg.confirmDelete', { name: c.name }), t('contacts.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/contacts/' + c.id)
  await load()
  ElMessage.success(t('contacts.msg.deleted'))
}

onMounted(async () => {
  if (isOwner()) ui.setAction({ label: t('contacts.action.add'), fn: openCreate })
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div class="card">
    <h3><span>{{ $t('contacts.title') }} <span class="hint">{{ $t('contacts.hint.count', { count: list.length }) }}</span></span></h3>
    <div v-if="isMobile" class="m-card-list">
      <MobileCard v-for="row in list" :key="row.id" :title="row.name" :subtitle="row.note">
        <template #badges>
          <span class="tag" :style="{ background: (CON_TYPE_COLOR[row.type] || '#64748b') + '22', color: CON_TYPE_COLOR[row.type] || '#64748b' }">{{ enumLabel('conType', row.type) }}</span>
        </template>
        <dl>
          <div v-if="row.phone">
            <dt>{{ $t('contacts.table.phone') }}</dt>
            <dd><a :href="'tel:' + row.phone" style="color:var(--text);text-decoration:none">{{ row.phone }}</a></dd>
          </div>
          <div v-if="row.wechat">
            <dt>{{ $t('contacts.table.wechat') }}</dt>
            <dd>{{ row.wechat }}</dd>
          </div>
        </dl>
        <template v-if="isOwner()" #actions>
          <el-button @click="openEdit(row)">{{ $t('contacts.btn.edit') }}</el-button>
          <el-button type="danger" plain @click="remove(row)">{{ $t('contacts.btn.delete') }}</el-button>
        </template>
      </MobileCard>
      <div v-if="!list.length" class="empty">{{ $t('contacts.empty') }}</div>
    </div>
    <div v-else class="table-wrap">
      <el-table :data="list">
        <el-table-column prop="name" :label="$t('contacts.table.name')" width="120" />
        <el-table-column :label="$t('contacts.table.type')" width="130">
          <template #default="{ row }">
            <span class="tag" :style="{ background: (CON_TYPE_COLOR[row.type] || '#64748b') + '22', color: CON_TYPE_COLOR[row.type] || '#64748b' }">{{ enumLabel('conType', row.type) }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="$t('contacts.table.phone')" width="140">
          <template #default="{ row }">
            <a v-if="row.phone" :href="'tel:' + row.phone" style="color:var(--text);text-decoration:none">{{ row.phone }}</a>
          </template>
        </el-table-column>
        <el-table-column prop="wechat" :label="$t('contacts.table.wechat')" width="120" />
        <el-table-column prop="note" :label="$t('contacts.table.note')" min-width="140" show-overflow-tooltip />
        <el-table-column v-if="isOwner()" :label="$t('contacts.table.actions')" width="140">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">{{ $t('contacts.btn.edit') }}</el-button>
            <el-button size="small" type="danger" plain @click="remove(row)">{{ $t('contacts.btn.delete') }}</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty :description="$t('contacts.empty')" :image-size="80" />
        </template>
      </el-table>
    </div>
  </div>

  <el-dialog v-model="dialogVisible" :title="form.id ? $t('contacts.dialog.editTitle') : $t('contacts.dialog.createTitle')" width="500px">
    <div class="form-grid">
      <div class="field"><label>{{ $t('contacts.field.name') }}</label><el-input v-model="form.name" :placeholder="$t('contacts.field.namePlaceholder')" /></div>
      <div class="field"><label>{{ $t('contacts.field.type') }}</label>
        <el-select v-model="form.type" style="width:100%">
          <el-option v-for="t in CON_TYPES" :key="t" :value="t" :label="enumLabel('conType', t)" />
        </el-select>
      </div>
      <div class="field"><label>{{ $t('contacts.field.phone') }}</label><el-input v-model="form.phone" :placeholder="$t('contacts.field.phonePlaceholder')" /></div>
      <div class="field"><label>{{ $t('contacts.field.wechat') }}</label><el-input v-model="form.wechat" :placeholder="$t('contacts.field.wechatPlaceholder')" /></div>
      <div class="field full"><label>{{ $t('contacts.field.note') }}</label><el-input v-model="form.note" /></div>
    </div>
    <template #footer>
      <el-button @click="dialogVisible = false">{{ $t('contacts.btn.cancel') }}</el-button>
      <el-button type="primary" :loading="saving" @click="save">{{ $t('contacts.btn.save') }}</el-button>
    </template>
  </el-dialog>
</template>
