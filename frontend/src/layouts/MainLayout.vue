<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '../stores/auth'
import { setLocale } from '../i18n'

const { t } = useI18n()

// 取消确认框时 ElMessageBox 会 reject；统一收敛成 false，避免未处理异常
async function confirmAction(message, title, opts) {
  try { await ElMessageBox.confirm(message, title, opts); return true } catch { return false }
}

import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import client from '../api/client'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const batchStore = useBatchStore()
const ui = useUiStore()

/* ---------- 成员管理 ---------- */
const members = ref([])
const newMemberName = ref('')
const newMemberRole = ref('viewer')
const isOwner = () => auth.activeFarm?.role === 'owner'
const roleLabel = r => ({ owner: t('farm.role.owner'), editor: t('farm.role.editor'), viewer: t('farm.role.viewer') }[r] || r)

async function loadMembers() {
  if (!auth.activeFarmId) return
  try {
    const r = await client.get(`/farms/${auth.activeFarmId}/members`)
    members.value = r.data
  } catch { members.value = [] }
}

async function addMember() {
  if (!newMemberName.value.trim()) { ElMessage.warning(t('farm.msg.usernameRequired')); return }
  try {
    await client.post(`/farms/${auth.activeFarmId}/members`, { username: newMemberName.value.trim(), role: newMemberRole.value })
    newMemberName.value = ''
    await loadMembers()
    ElMessage.success(t('farm.msg.memberAdded'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('farm.msg.addFailed'))
  }
}

async function updateMember(m) {
  try {
    await client.put(`/farms/${auth.activeFarmId}/members/${m.id}`, { username: m.username, role: m.role })
    ElMessage.success(t('farm.msg.roleUpdated'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('farm.msg.updateFailed'))
    await loadMembers()
  }
}

async function removeMember(m) {
  if (!(await confirmAction(t('farm.msg.removeConfirm', { name: m.username }), t('farm.msg.removeTitle'), { type: 'warning' }))) return
  await client.delete(`/farms/${auth.activeFarmId}/members/${m.id}`)
  await loadMembers()
  ElMessage.success(t('farm.msg.memberRemoved'))
}


const ALL_NAV = [
  { path: '/dashboard', icon: '📊', label: 'nav.dashboard', admin: true },
  { path: '/myday', icon: '☀️', label: 'nav.myday' },
  { path: '/batchdetail', icon: '🌿', label: 'nav.short.batchdetail' },
  { path: '/tasks', icon: '✅', label: 'nav.tasks' },
  { path: '/schedule', icon: '📅', label: 'nav.schedule' },
  { path: '/environment', icon: '🌡️', label: 'nav.environment' },
  { path: '/pests', icon: '🐛', label: 'nav.pests' },
  { path: '/spraycalc', icon: '🧮', label: 'nav.spraycalc' },
  { path: '/pesticides', icon: '💊', label: 'nav.pesticides' },
  { path: '/playground', icon: '🧬', label: 'nav.playground' },
  { path: '/breeding', icon: '🌾', label: 'nav.breeding' },
  { path: '/fertigation', icon: '💧', label: 'nav.fertigation' },
  { path: '/fertilizer', icon: '🧪', label: 'nav.fertilizer' },
  { path: '/harvest', icon: '🧺', label: 'nav.harvest' },
  { path: '/handover', icon: '🔁', label: 'nav.handover' },
  { path: '/expenses', icon: '💸', label: 'nav.expenses', admin: true },
  { path: '/income', icon: '💰', label: 'nav.income', admin: true },
  { path: '/inventory', icon: '📦', label: 'nav.inventory' },
  { path: '/purchase', icon: '🛒', label: 'nav.purchase', admin: true },
  { path: '/plots', icon: '🧭', label: 'nav.plots', admin: true },
  { path: '/experiments', icon: '🧪', label: 'nav.experiments', admin: true },
  { path: '/forecast', icon: '📅', label: 'nav.forecast', admin: true },
  { path: '/reports', icon: '📈', label: 'nav.reports', admin: true },
  { path: '/price', icon: '🥬', label: 'nav.price' },
  { path: '/audit', icon: '🧾', label: 'nav.audit', admin: true },
  { path: '/contacts', icon: '👥', label: 'nav.contacts' },
  { path: '/members', icon: '🧑‍🌾', label: 'nav.members', admin: true }
]
// 成员账号只看到有限功能（移动端常用：记录 + 查询）
const NAV = computed(() => (auth.isAdmin ? ALL_NAV : ALL_NAV.filter(i => !i.admin)))

const MOBILE_TABS = computed(() => {
  const base = auth.isAdmin
    ? [
        { path: '/dashboard', icon: '📊', label: 'mobile.overview' },
        { path: '/tasks', icon: '✅', label: 'mobile.tasks' },
        { path: '/environment', icon: '🌡️', label: 'mobile.environment' },
        { path: '/pests', icon: '🐛', label: 'mobile.pests' },
        { path: '/harvest', icon: '🧺', label: 'mobile.harvest' }
      ]
    : [
        { path: '/myday', icon: '☀️', label: 'mobile.today' },
        { path: '/tasks', icon: '✅', label: 'mobile.tasks' },
        { path: '/environment', icon: '🌡️', label: 'mobile.environment' },
        { path: '/pests', icon: '🐛', label: 'mobile.pests' },
        { path: '/harvest', icon: '🧺', label: 'mobile.harvest' }
      ]
  return [...base, { path: '__more', icon: '⋯', label: '更多' }]
})
const moreVisible = ref(false)
function onMobileTab(t) {
  if (t.path === '__more') moreVisible.value = true
  else router.push(t.path)
}
function goFromMore(path) {
  moreVisible.value = false
  router.push(path)
}

/* ---------- 账号 ---------- */
const passwordVisible = ref(false)
const passwordForm = ref({ old: '', new1: '', new2: '' })

function onUserCommand(cmd) {
  if (cmd === 'password') {
    passwordForm.value = { old: '', new1: '', new2: '' }
    passwordVisible.value = true
  } else if (cmd === 'logout') {
    logout()
  }
}

async function savePassword() {
  const f = passwordForm.value
  if (!f.old || !f.new1) { ElMessage.warning(t('farm.msg.passwordBothRequired')); return }
  if (f.new1.length < 8) { ElMessage.warning(t('farm.msg.passwordTooShort')); return }
  if (f.new1 !== f.new2) { ElMessage.warning(t('farm.msg.passwordMismatch')); return }
  try {
    await client.put('/auth/password', { old_password: f.old, new_password: f.new1 })
    passwordVisible.value = false
    ElMessage.success(t('farm.msg.passwordChanged'))
    await auth.logout()
    router.push('/login')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('farm.msg.passwordFailed'))
  }
}

/* ---------- 创建农场（管理员无农场时） ---------- */
const createFarmVisible = ref(false)
const newFarmName = ref('')

async function saveNewFarm() {
  if (!newFarmName.value.trim()) { ElMessage.warning(t('farm.msg.farmNameRequired')); return }
  await client.post('/farms', { name: newFarmName.value.trim() })
  createFarmVisible.value = false
  newFarmName.value = ''
  await auth.fetchMe()
  await batchStore.load(true)
  ElMessage.success(t('farm.msg.farmCreated'))
}

/* ---------- 农场设置 ---------- */
const settingsVisible = ref(false)
const settingsForm = ref({ name: '', area: 1, lat: 39.9, lon: 116.4, delta: 3 })

function openSettings() {
  const f = auth.activeFarm
  if (!f) return
  settingsForm.value = {
    name: f.name, area: f.area ?? 1, lat: f.lat ?? 39.9,
    lon: f.lon ?? 116.4, delta: f.greenhouse_delta ?? 3
  }
  settingsVisible.value = true
  loadMembers()
}

async function saveSettings() {
  if (!settingsForm.value.name.trim()) { ElMessage.warning(t('farm.msg.farmNameRequired')); return }
  await client.put('/farms/' + auth.activeFarmId, {
    name: settingsForm.value.name.trim(),
    area: +settingsForm.value.area || 1,
    lat: +settingsForm.value.lat || 39.9,
    lon: +settingsForm.value.lon || 116.4,
    greenhouse_delta: +settingsForm.value.delta || 3
  })
  settingsVisible.value = false
  await auth.fetchMe()
  ElMessage.success(t('farm.msg.saved'))
}

async function onClear() {
  const name = auth.activeFarm?.name || ''
  try {
    await ElMessageBox.prompt(
      t('farm.clear.body', { name }),
      t('farm.clear.title'),
      {
        type: 'warning', confirmButtonText: t('farm.clear.confirmBtn'),
        cancelButtonText: t('common.cancel'),
        inputValidator: v => v === name || t('farm.msg.farmNameMismatch')
      }
    )
  } catch { return }
  try {
    await client.post('/clear')
    await batchStore.load(true)
    ElMessage.success(t('farm.msg.cleared'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('farm.msg.clearFailed'))
  }
}

async function downloadBlob(url, filename) {
  const r = await client.get(url, { responseType: 'blob', timeout: 120000 })
  const href = URL.createObjectURL(r.data)
  const a = document.createElement('a')
  a.href = href
  a.download = filename
  a.click()
  URL.revokeObjectURL(href)
}

async function exportAll() {
  try {
    await downloadBlob('/export/all', 'tomato_farm_export.zip')
    ElMessage.success(t('farm.msg.exported'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('farm.msg.exportFailed'))
  }
}

async function backupAll() {
  try {
    await downloadBlob('/backup', 'tomato_backup.zip')
    ElMessage.success(t('farm.msg.backupDone'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('farm.msg.backupFailed'))
  }
}

function switchFarm(id) {
  auth.setActiveFarm(id)
  batchStore.load(true)
}

async function logout() {
  await auth.logout()
  router.push('/login')
}

/* ---------- 浏览器定位（HTTPS 或 localhost 下可用） ---------- */
const locating = ref(false)
const locateAccuracy = ref(null)

function locate() {
  if (!navigator.geolocation) {
    ElMessage.error(t('farm.msg.locateUnsupported'))
    return
  }
  locating.value = true
  navigator.geolocation.getCurrentPosition(pos => {
    locating.value = false
    const { latitude, longitude, accuracy } = pos.coords
    settingsForm.value.lat = +latitude.toFixed(4)
    settingsForm.value.lon = +longitude.toFixed(4)
    locateAccuracy.value = accuracy != null ? Math.round(accuracy) : null
    ElMessage.success(t('farm.msg.located'))
  }, err => {
    locating.value = false
    locateAccuracy.value = null
    const msgs = { 1: '定位被拒绝，请在浏览器地址栏授权位置权限后重试', 2: '暂时无法获取位置信息', 3: '定位超时，请重试' }
    let msg = msgs[err.code] || '定位失败'
    const insecure = location.protocol === 'http:' && !['localhost', '127.0.0.1'].includes(location.hostname)
    if (insecure) msg += t('farm.msg.locateInsecure')
    ElMessage.error(msg)
  }, { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 })
}

watch(() => auth.activeFarmId, () => batchStore.load(true))
watch(() => route.path, () => ui.setAction(null))
onMounted(() => batchStore.load())

/* 需求 2026-11-30：树叶分割条——确定性伪随机参数让每片叶子的角度/大小/偏移/
   深浅略有差异，横向铺开比机械等距更自然 */
function leafStyle(k) {
  const rot = Math.sin(k * 7.31) * 26
  const ty = Math.cos(k * 3.17) * 3
  const sc = 0.7 + Math.abs(Math.sin(k * 5.71)) * 0.5
  const op = 0.72 + Math.abs(Math.cos(k * 2.13)) * 0.28
  return {
    transform: `rotate(${rot.toFixed(1)}deg) translateY(${ty.toFixed(1)}px) scale(${sc.toFixed(2)})`,
    opacity: op.toFixed(2),
  }
}
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="logo"><span class="dot"></span>{{ $t('app.name') }}</div>
      <!-- 需求 2026-11-30：logo 与导航之间加横向平铺的树叶分割条，明确划分两个容器 -->
      <div class="leaf-divider" aria-hidden="true">
        <svg v-for="(n, k) in 16" :key="k" class="leaf" viewBox="0 0 24 24" width="17" height="17"
             :style="leafStyle(k)">
          <path d="M12 21 C5.5 16.5 3.5 9.5 12 3.5 C20.5 9.5 18.5 16.5 12 21 Z"
                :fill="k % 2 ? '#7fb069' : '#4f7d46'" />
          <path d="M12 19.5 V6.8" :stroke="k % 2 ? '#5c8a52' : '#3c6237'" stroke-width="1.3"
                fill="none" stroke-linecap="round" />
        </svg>
      </div>
      <nav class="nav">
        <button v-for="item in NAV" :key="item.path" class="nav-item"
                :class="{ active: route.path === item.path }" @click="router.push(item.path)">
          <span class="ic">{{ item.icon }}</span>{{ $t(item.label) }}
        </button>
      </nav>
      <div class="side-foot" v-if="auth.isAdmin">
        <button @click="openSettings" :title="$t('topbar.settings')">⚙️ {{ $t('topbar.settings') }}</button>
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div>
          <h1>{{ $t(route.meta.title) }}</h1>
          <div class="sub">{{ $t(route.meta.sub) }}</div>
        </div>
        <div class="top-actions">
          <el-select :model-value="$i18n.locale" size="small" class="lang-select" style="width: 92px"
                     aria-label="Language" @change="setLocale">
            <el-option value="zh" :label="$t('app.langZh')" />
            <el-option value="en" label="English" />
          </el-select>
          <el-select v-if="auth.farms.length > 1" :model-value="auth.activeFarmId" size="small"
                     style="width: 150px" @change="switchFarm">
            <el-option v-for="f in auth.farms" :key="f.id" :value="f.id" :label="f.name" />
          </el-select>
          <el-button v-if="auth.isAdmin && !auth.farms.length" type="warning" @click="createFarmVisible = true">{{ $t('topbar.createFarm') }}</el-button>
          <span v-if="!auth.isAdmin && !auth.farms.length" style="font-size:12px;color:var(--muted)">{{ $t('topbar.noFarm') }}</span>
          <span v-if="route.meta.badge" class="db-badge"><span class="dot"></span>{{ $t(route.meta.badge) }}</span>
          <button v-if="batchStore.current" class="batch-tag" @click="router.push('/batchdetail')"
                  :title="$t('topbar.batchTip')">
            🌿 {{ batchStore.current.name }}{{ batchStore.current.status === 'active' ? '' : $t('topbar.batchEnded') }}
          </button>
          <el-button v-if="ui.action" type="primary" @click="ui.action.fn">{{ ui.action.label }}</el-button>
          <el-dropdown trigger="click" @command="onUserCommand">
            <button class="user-chip">👤 {{ auth.user?.username || $t('topbar.account') }} <span class="caret">▾</span></button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="password">{{ $t('topbar.changePassword') }}</el-dropdown-item>
                <el-dropdown-item command="logout" divided>{{ $t('topbar.logout') }}</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>
      <router-view :key="route.fullPath + '-' + auth.activeFarmId" />
    </main>

    <nav class="mobile-tabs">
      <button v-for="t in MOBILE_TABS" :key="t.path" class="mtab"
              :class="{ active: t.path === '__more' ? moreVisible : route.path === t.path }" @click="onMobileTab(t)">
        <span class="micon">{{ t.icon }}</span>
        <span>{{ $t(t.label) }}</span>
      </button>
    </nav>

    <el-drawer v-model="moreVisible" :title="$t('mobile.title')" direction="btt" size="360px">
      <div class="more-grid">
        <button v-for="item in NAV" :key="item.path" class="more-item"
                :class="{ active: route.path === item.path }" @click="goFromMore(item.path)">
          <span class="more-ic">{{ item.icon }}</span>{{ item.label }}
        </button>
      </div>
    </el-drawer>

    <!-- 创建农场（管理员首次使用） -->
    <el-dialog v-model="createFarmVisible" :title="$t('farm.createFarm.title')" width="420px">
      <div class="field full"><label>{{ $t('farm.createFarm.nameLabel') }}</label><el-input v-model="newFarmName" :placeholder="$t('farm.createFarm.namePlaceholder')" />
      </div>
      <template #footer>
        <el-button @click="createFarmVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="saveNewFarm">{{ $t('common.create') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="settingsVisible" :title="$t('farm.settings.title')" width="520px">
      <div class="form-grid">
        <div class="field full"><label>{{ $t('farm.settings.nameLabel') }}</label><el-input v-model="settingsForm.name" /></div>
        <div class="field"><label>{{ $t('farm.settings.areaLabel') }}</label><el-input-number v-model="settingsForm.area" :min="0.1" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('farm.settings.deltaLabel') }}</label><el-input-number v-model="settingsForm.delta" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('farm.settings.latLabel') }}</label><el-input-number v-model="settingsForm.lat" :step="0.01" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('farm.settings.lonLabel') }}</label><el-input-number v-model="settingsForm.lon" :step="0.01" :controls="false" style="width:100%" /></div>
        <div class="field full">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <el-button size="small" type="primary" plain :loading="locating" @click="locate">{{ $t('farm.settings.locateBtn') }}</el-button>
            <span v-if="locateAccuracy != null" style="font-size:12px;color:var(--muted)">{{ $t('farm.settings.locateAccuracy', { n: locateAccuracy }) }}</span>
          </div>
          <div style="font-size:12px;color:var(--muted);margin-top:4px">{{ $t('farm.settings.locateHint') }}</div>
        </div>
        <div class="field full">
          <label>{{ $t('common.note') }}</label>
          <div style="font-size:12px;color:var(--muted)">{{ $t('farm.settings.coordHint') }}</div>
        </div>
      </div>
      <el-divider content-position="left">{{ $t('farm.settings.membersTitle') }}</el-divider>
      <div v-for="m in members" :key="m.id" class="member-row">
        <span>👤 {{ m.username }}</span>
        <span class="member-ops">
          <span class="badge" :class="m.role === 'owner' ? 'ok' : ''">{{ roleLabel(m.role) }}</span>
          <template v-if="isOwner() && m.role !== 'owner'">
            <el-select :model-value="m.role" size="small" style="width: 84px" @change="val => { m.role = val; updateMember(m) }">
              <el-option :label="$t('farm.settings.roleEditor')" value="editor" />
              <el-option :label="$t('farm.settings.roleViewer')" value="viewer" />
            </el-select>
            <el-button size="small" type="danger" plain @click="removeMember(m)">{{ $t('farm.settings.removeBtn') }}</el-button>
          </template>
        </span>
      </div>
      <div v-if="isOwner()" class="member-add">
        <el-input v-model="newMemberName" size="small" :placeholder="$t('farm.settings.memberNamePlaceholder')" style="width: 180px" />
        <el-select v-model="newMemberRole" size="small" style="width: 84px">
          <el-option :label="$t('farm.settings.roleEditor')" value="editor" />
          <el-option :label="$t('farm.settings.roleViewer')" value="viewer" />
        </el-select>
        <el-button size="small" type="primary" @click="addMember">{{ $t('farm.settings.addBtn') }}</el-button>
      </div>
      <div v-else style="font-size:12px;color:var(--muted)">{{ $t('farm.settings.memberHint') }}</div>
      <el-divider content-position="left">{{ $t('farm.settings.exportTitle') }}</el-divider>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <el-button size="small" @click="exportAll">{{ $t('farm.settings.exportBtn') }}</el-button>
        <el-button v-if="auth.isAdmin" size="small" @click="backupAll">{{ $t('farm.settings.backupBtn') }}</el-button>
        <span style="font-size:12px;color:var(--muted)">{{ $t('farm.settings.backupHint') }}</span>
      </div>
      <el-divider content-position="left">{{ $t('farm.settings.dangerTitle') }}</el-divider>
      <el-button size="small" type="danger" plain @click="onClear">{{ $t('farm.settings.clearBtn') }}</el-button>
      <template #footer>
        <el-button @click="settingsVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="saveSettings">{{ $t('common.save') }}</el-button>
      </template>
    </el-dialog>
    <el-dialog v-model="passwordVisible" :title="$t('farm.password.title')" width="420px">
      <div class="form-grid">
        <div class="field full"><label>{{ $t('farm.password.oldLabel') }}</label><el-input v-model="passwordForm.old" type="password" show-password /></div>
        <div class="field full"><label>{{ $t('farm.password.newLabel') }}</label><el-input v-model="passwordForm.new1" type="password" show-password /></div>
        <div class="field full"><label>{{ $t('farm.password.confirmLabel') }}</label><el-input v-model="passwordForm.new2" type="password" show-password /></div>
      </div>
      <template #footer>
        <el-button @click="passwordVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="savePassword">{{ $t('common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.app-shell { display: flex; min-height: 100vh; }
.sidebar {
  width: 224px; background: #f4f9f1; border-right: 1px solid var(--line);
  display: flex; flex-direction: column; position: fixed; top: 0; bottom: 0; left: 0; z-index: 10;
}
.logo { padding: 20px 20px 16px; font-size: 17px; font-weight: 700; display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.logo .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--red); box-shadow: 0 0 0 3px var(--red-soft); }
/* 需求 2026-11-30：logo 与导航之间的树叶分割条——上下细线明确划分边界，
   叶子横向平铺、伪随机角度/大小/偏移/深浅让排列自然不机械 */
.leaf-divider {
  flex: none; display: flex; align-items: center; justify-content: space-between;
  height: 24px; padding: 0 12px; margin: 0 0 4px; overflow: hidden;
  border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);
}
.leaf-divider .leaf { flex: none; transform-origin: center; }
/* flex:1 需配合 min-height:0 + overflow-y:auto，否则导航项过多时会撑破定高侧边栏，把底部设置按钮顶出视口 */
.nav { flex: 1; min-height: 0; overflow-y: auto; padding: 6px 12px; display: flex; flex-direction: column; gap: 2px; scrollbar-width: thin; }
.nav::-webkit-scrollbar { width: 6px; }
.nav::-webkit-scrollbar-thumb { background: var(--line); border-radius: 3px; }
.nav::-webkit-scrollbar-thumb:hover { background: var(--muted); }
.nav-item {
  display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 9px;
  border: none; background: transparent; color: var(--text); cursor: pointer; font-size: 14px;
  text-align: left; transition: background .15s; font-family: inherit;
}
.nav-item:hover { background: var(--bg); }
.nav-item.active { background: var(--primary-soft); color: var(--primary-dark); font-weight: 600; }
.nav-item .ic { font-size: 16px; }
.side-foot { padding: 14px 20px; border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 8px; flex-shrink: 0; }
.side-foot button {
  background: none; border: 1px solid var(--line); border-radius: 8px; padding: 7px;
  cursor: pointer; font-size: 12px; color: var(--muted); font-family: inherit;
}
.side-foot button:hover { background: var(--bg); color: var(--text); }
.main { flex: 1; margin-left: 224px; padding: 24px 28px 60px; width: calc(100% - 224px); }
.topbar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; flex-wrap: wrap; gap: 12px; }
.topbar h1 { font-size: 22px; font-weight: 700; }
.topbar .sub { color: var(--muted); font-size: 13px; margin-top: 2px; }
.top-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.user-chip {
  display: inline-flex; align-items: center; gap: 6px;
  border: 1px solid var(--line); background: #fff; border-radius: 20px;
  padding: 5px 12px; font-size: 13px; color: var(--text); cursor: pointer;
  font-family: inherit; max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.user-chip:hover { border-color: var(--primary); color: var(--primary-dark); }
.user-chip .caret { font-size: 10px; color: var(--muted); }
.batch-tag {
  display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600;
  color: var(--primary-dark); background: var(--primary-soft); border: 1px solid var(--primary);
  border-radius: 20px; padding: 5px 14px; cursor: pointer; font-family: inherit; white-space: nowrap;
}
.batch-tag:hover { background: #d3f0de; }
.tip { font-size: 12px; color: var(--muted); }
.member-row {
  display: flex; justify-content: space-between; align-items: center; gap: 8px;
  padding: 6px 0; border-bottom: 1px dashed var(--line); font-size: 13px;
}
.member-ops { display: flex; align-items: center; gap: 8px; }
.member-add { display: flex; align-items: center; gap: 8px; margin-top: 10px; }
.mobile-tabs { display: none; }
.more-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.more-item {
  border: 1px solid var(--line); background: #fff; border-radius: 12px;
  padding: 12px 6px; display: flex; flex-direction: column; align-items: center; gap: 5px;
  font-family: inherit; font-size: 12px; color: var(--text); cursor: pointer;
}
.more-item.active { border-color: var(--primary); background: var(--primary-soft); color: var(--primary-dark); }
.more-ic { font-size: 20px; line-height: 1; }
@media (max-width: 760px) {
  .app-shell { flex-direction: column; }
  .sidebar {
    position: static; width: 100%; flex-direction: row; align-items: center; overflow-x: auto;
    border-right: none; border-bottom: 1px solid var(--line); height: auto; -webkit-overflow-scrolling: touch;
  }
  .logo { display: none; }
  .leaf-divider { display: none; }
  .nav { flex-direction: row; padding: 4px 8px; flex-wrap: nowrap; flex: none; }
  .nav-item { white-space: nowrap; flex-shrink: 0; padding: 8px 11px; font-size: 12px; gap: 5px; }
  .nav-item .ic { font-size: 14px; }
  .side-foot { flex-direction: row; border-top: none; padding: 4px 8px; flex: none; }
  .side-foot button { padding: 6px 8px; white-space: nowrap; }
  /* 顶部栏 / 侧栏的 3 个 chip 实测只有 31px 高，低于 44px 触控下限。
     手机端放大到 44px，并给下拉箭头正常字号（原来 10px 基本看不清）。 */
  .user-chip, .batch-tag, .side-foot button {
    min-height: 44px;
    padding-top: 0;
    padding-bottom: 0;
    display: inline-flex;
    align-items: center;
  }
  .user-chip { max-width: 190px; }
  .user-chip .caret { font-size: 13px; }
  /* 语言选择器桌面固定 92px，手机上做成分整行宽度，避免 58px 的输入区点不中 */
  .lang-select { width: 100% !important; min-width: 120px; }
  .top-actions > * { min-height: 44px; }
  .top-actions .el-select { min-height: 44px; }
  .main { margin-left: 0; width: 100%; padding: 12px; }
  .nav { display: none; }
  .mobile-tabs {
    display: flex; position: fixed; left: 0; right: 0; bottom: 0; z-index: 30;
    background: rgba(251, 254, 251, .97); border-top: 1px solid var(--line);
    backdrop-filter: blur(10px);
    padding: 6px 4px calc(6px + env(safe-area-inset-bottom));
  }
  .mtab {
    flex: 1; border: none; background: none; display: flex; flex-direction: column;
    align-items: center; gap: 2px; font-size: 12.5px; color: var(--muted);
    min-height: 52px; justify-content: center;
    padding: 6px 0; font-family: inherit;
  }
  .mtab.active { color: var(--primary-dark); font-weight: 600; }
  .micon { font-size: 20px; line-height: 1; }
  .main { padding-bottom: 92px; }
  .topbar { flex-direction: column; align-items: stretch; }
  .topbar h1 { font-size: 19px; }
  .top-actions { width: 100%; flex-wrap: wrap; }
}
/* ================= 横屏手机（≤900px 且触屏，2026-12-02 第二轮） =================
   横屏 844×390 宽度超过 760px 断点：布局仍保留桌面侧栏（横向空间够用，
   改成上下堆叠反而浪费高度），但触控目标与字号必须按移动端标准。
   此前实测顶部 3 个 chip 只有 31px、下拉箭头 10px。 */
@media (max-width: 900px) and (any-pointer: coarse) {
  /* 顶部栏 / 侧栏的 chip：低于 44px 触控下限，统一放大 */
  .user-chip, .batch-tag, .side-foot button {
    min-height: 44px;
    padding-top: 0;
    padding-bottom: 0;
    display: inline-flex;
    align-items: center;
  }
  .user-chip .caret { font-size: 13px; }
  .top-actions > * { min-height: 44px; }
  .top-actions .el-select { min-height: 44px; }
  /* 侧栏导航项只有 12px 字与 33px 高 */
  .nav-item { padding: 8px 11px; font-size: 12.5px; gap: 5px; min-height: 40px; }
  .nav-item .ic { font-size: 15px; }
  /* 横屏高度只有 390px，弹窗正文必须内部滚动，和竖屏一致 */
  .el-dialog__body {
    max-height: calc(100vh - 168px);
    overflow-y: auto;
    -webkit-overflow-scrolling: touch;
  }
}

</style>
