<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import client from '../api/client'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '../stores/auth'
import { useUiStore } from '../stores/ui'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const ui = useUiStore()
const isMobile = useIsMobile()
const accounts = ref([])
const loading = ref(false)

const createVisible = ref(false)
const saving = ref(false)
const createForm = ref({ username: '', password: '', farm_id: '', member_role: 'editor' })
const resetVisible = ref(false)
const resetTarget = ref(null)
const resetForm = ref({ password: '' })

// r 为 'owner'/'editor'/'viewer' 存储枚举值，仅翻译显示标签
const memberRoleLabel = r => ({ owner: t('members.role.owner'), editor: t('members.role.editor'), viewer: t('members.role.viewer') }[r] || r)

async function load() {
  loading.value = true
  try {
    const r = await client.get('/admin/accounts')
    accounts.value = r.data
  } finally {
    loading.value = false
  }
}

function openCreate() {
  createForm.value = {
    username: '',
    password: '',
    farm_id: auth.activeFarmId || auth.farms[0]?.id || '',
    member_role: 'editor'
  }
  createVisible.value = true
}

async function saveCreate() {
  const f = createForm.value
  if (!f.username.trim()) { ElMessage.warning(t('members.msg.usernameRequired')); return }
  if (f.password.length < 8) { ElMessage.warning(t('members.msg.passwordMin')); return }
  saving.value = true
  try {
    await client.post('/auth/register', {
      username: f.username.trim(),
      password: f.password,
      farm_id: f.farm_id,
      member_role: f.member_role
    })
    createVisible.value = false
    await load()
    ElMessage.success(t('members.msg.created'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('members.msg.createFailed'))
  } finally {
    saving.value = false
  }
}

function openReset(acc) {
  resetTarget.value = acc
  resetForm.value = { password: '' }
  resetVisible.value = true
}

async function saveReset() {
  if (resetForm.value.password.length < 8) { ElMessage.warning(t('members.msg.newPasswordMin')); return }
  if (saving.value) return
  saving.value = true
  try {
    await client.put('/admin/accounts/' + resetTarget.value.id, { password: resetForm.value.password })
    resetVisible.value = false
    ElMessage.success(t('members.msg.resetDone'))
  } finally {
    saving.value = false
  }
}

async function removeAccount(acc) {
  try {
    await ElMessageBox.confirm(
      t('members.msg.deleteConfirm', { name: acc.username }),
      t('members.msg.deleteTitle'), { type: 'warning' })
  } catch { return }   // 取消：ElMessageBox 会 reject，不能让它变成未处理的 Promise
  if (acc.farms?.some(f => f.role === 'owner')) {
    ElMessage.warning(t('members.msg.ownerCannotDelete'))
    return
  }
  await client.delete('/admin/accounts/' + acc.id)
  await load()
  ElMessage.success(t('members.msg.deleted'))
}

onMounted(async () => {
  ui.setAction({ label: t('members.action.create'), fn: openCreate })
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div class="card">
    <h3>
      <span>
        {{ $t('members.title') }}
        <span class="hint">{{ $t('members.hint') }}</span>
      </span>
      <el-button type="primary" @click="openCreate">{{ $t('members.action.create') }}</el-button>
    </h3>
    <div v-if="isMobile" class="m-card-list">
      <MobileCard v-for="row in accounts" :key="row.id || row.username" :title="row.username" :subtitle="row.created_at">
        <template #badges>
          <span v-if="row.role === 'admin'" class="badge ok">{{ $t('members.role.admin') }}</span>
        </template>
        <dl>
          <div class="m-card__wide">
            <dt>{{ $t('members.table.farmRole') }}</dt>
            <dd>
              <template v-if="row.farms.length">
                <span v-for="f in row.farms" :key="f.farm" class="farm-pill">{{ f.farm }} · {{ memberRoleLabel(f.role) }}</span>
              </template>
              <span v-else-if="row.role !== 'admin'" style="color:var(--muted)">{{ $t('members.state.noFarm') }}</span>
              <span v-else style="color:var(--muted)">{{ $t('members.state.allAccess') }}</span>
            </dd>
          </div>
        </dl>
        <template #actions>
          <template v-if="row.role !== 'admin'">
            <el-button @click="openReset(row)">{{ $t('members.action.resetPwd') }}</el-button>
            <el-button type="danger" plain @click="removeAccount(row)">{{ $t('members.action.del') }}</el-button>
          </template>
        </template>
      </MobileCard>
      <div v-if="!accounts.length" class="empty">{{ $t('members.state.empty') }}</div>
    </div>
    <el-table v-else :data="accounts" v-loading="loading">
      <el-table-column :label="$t('members.table.username')" min-width="120">
        <template #default="{ row }">
          {{ row.username }}
          <span v-if="row.role === 'admin'" class="badge ok">{{ $t('members.role.admin') }}</span>
        </template>
      </el-table-column>
      <el-table-column :label="$t('members.table.farmRole')" min-width="220">
        <template #default="{ row }">
          <template v-if="row.farms.length">
            <span v-for="f in row.farms" :key="f.farm" class="farm-pill">
              {{ f.farm }} · {{ memberRoleLabel(f.role) }}
            </span>
          </template>
          <span v-else-if="row.role !== 'admin'" style="color:var(--muted);font-size:12px">{{ $t('members.state.noFarm') }}</span>
          <span v-else style="color:var(--muted);font-size:12px">{{ $t('members.state.allAccess') }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" :label="$t('members.table.createdAt')" width="120" />
      <el-table-column :label="$t('members.table.ops')" width="170">
        <template #default="{ row }">
          <template v-if="row.role !== 'admin'">
            <el-button size="small" @click="openReset(row)">{{ $t('members.action.resetPwd') }}</el-button>
            <el-button size="small" type="danger" plain @click="removeAccount(row)">{{ $t('members.action.del') }}</el-button>
          </template>
          <span v-else style="font-size:12px;color:var(--muted)">—</span>
        </template>
      </el-table-column>
      <template #empty>
        <el-empty :description="$t('members.state.empty')" />
      </template>
    </el-table>
    <div style="font-size:12px;color:var(--muted);margin-top:10px">
      {{ $t('members.note1') }}
      {{ $t('members.note2') }}
    </div>
  </div>

  <el-dialog v-model="createVisible" :title="$t('members.createDialog.title')" width="480px">
    <div class="form-grid">
      <div class="field"><label>{{ $t('members.createDialog.usernameLabel') }}</label><el-input v-model="createForm.username" /></div>
      <div class="field"><label>{{ $t('members.createDialog.passwordLabel') }}</label><el-input v-model="createForm.password" show-password /></div>
      <div class="field"><label>{{ $t('members.createDialog.farmLabel') }}</label>
        <el-select v-model="createForm.farm_id" style="width:100%">
          <el-option v-for="f in auth.farms" :key="f.id" :value="f.id" :label="f.name" />
        </el-select>
      </div>
      <div class="field"><label>{{ $t('members.createDialog.roleLabel') }}</label>
        <el-select v-model="createForm.member_role" style="width:100%">
          <el-option :label="$t('members.createDialog.optEditor')" value="editor" />
          <el-option :label="$t('members.createDialog.optViewer')" value="viewer" />
        </el-select>
      </div>
    </div>
    <template #footer>
      <el-button @click="createVisible = false">{{ $t('members.common.cancel') }}</el-button>
      <el-button type="primary" :loading="saving" @click="saveCreate">{{ $t('members.common.create') }}</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="resetVisible" :title="$t('members.resetDialog.title', { name: resetTarget?.username || '' })" width="400px">
    <div class="field"><label>{{ $t('members.resetDialog.passwordLabel') }}</label><el-input v-model="resetForm.password" show-password /></div>
    <template #footer>
      <el-button @click="resetVisible = false">{{ $t('members.common.cancel') }}</el-button>
      <el-button type="primary" @click="saveReset">{{ $t('members.resetDialog.confirm') }}</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.farm-pill {
  display: inline-block; padding: 1px 8px; border-radius: 12px; margin: 0 6px 4px 0;
  background: var(--primary-soft); color: var(--primary-dark); font-size: 12px;
}
</style>
