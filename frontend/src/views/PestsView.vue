<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index'
import { ElMessageBox } from 'element-plus/es/components/message-box/index'
import { useRouter } from 'vue-router'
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
import { today } from '../utils/fmt'
import { SEVERITIES, CHEMICALS } from '../utils/constants'
import { i18n, enumLabel } from '../i18n'
import { uploadMedia } from '../api/media'
import { useIsMobile } from '../utils/responsive'

// 50 种病虫害详情（背景/危害/病原/条件/传播/特效药）体量大，独立语言包按需合并；
// 后端 pest_details.py 仍是中文源，这里只做展示层映射。
import pestdetailZh from '../i18n/locales/zh/pestdetail'
import pestdetailEn from '../i18n/locales/en/pestdetail'

i18n.global.mergeLocaleMessage('zh', { pestdetail: pestdetailZh })
i18n.global.mergeLocaleMessage('en', { pestdetail: pestdetailEn })

// 中文病害名 → 稳定 ASCII slug（由 zh 镜像自动派生，中文不进 i18n key 路径，
// 也避免手维护映射表与源数据漂移；后端将来新增的病害不会命中，展示时回退原文）
const pestSlugByName = Object.fromEntries(
  Object.entries(pestdetailZh).map(([slug, v]) => [v.name, slug])
)

const { t, locale } = useI18n()
// 病害名展示层翻译：只在英文界面且命中时替换，未命中回退后端中文原名（不显示裸 key）
function pestLabel(name) {
  const slug = pestSlugByName[name]
  const pack = slug && pestdetailEn[slug]
  return locale.value === 'en' && pack ? pack.name : name
}
const auth = useAuthStore()
const batchStore = useBatchStore()
const ui = useUiStore()
const isMobile = useIsMobile()
const router = useRouter()
const risk = ref(null)
const riskLoading = ref(true)
const riskError = ref('')
let riskSeq = 0
let riskBatch = ''
const scouting = ref([])
const treatments = ref([])
const names = ref([])
const mediaList = ref([])
const loading = ref(false)
const saving = ref(false)
const showAllPests = ref(false)
const scoutVisible = ref(false)
const treatVisible = ref(false)
const photoVisible = ref(false)
const scoutForm = ref({})
const treatForm = ref({})
const curScout = ref(null)
const newFiles = ref([])
const treatFiles = ref([])
const treatFileInput = ref(null)
const treatPhotoVisible = ref(false)
const curTreat = ref(null)

const role = computed(() => auth.activeFarm?.role || '')
const canWrite = computed(() => auth.isAdmin || ['owner', 'editor'].includes(role.value))
const isOwner = computed(() => auth.isAdmin || role.value === 'owner')
const myId = computed(() => auth.user?.id || '')
const canEditRow = r => isOwner.value || r.created_by === myId.value
const mediaUrl = p => mediaUrlOf(p)
const photosOf = r => mediaList.value.filter(m => m.scout_id === r.id)
const treatPhotosOf = r => mediaList.value.filter(m => m.treat_id === r.id)

// PEST_GROUP_ORDER 为与后端 category 匹配的枚举比较值，保持中文原值不做 i18n
const PEST_GROUP_ORDER = ['真菌病害', '卵菌病害', '细菌病害', '病毒病害', '刺吸式害虫', '咀嚼式害虫', '螨类', '潜叶害虫', '地下害虫', '软体动物', '线虫', '生理性病害']
const pestGroups = computed(() => {
  if (!risk.value) return []
  const grouped = {}
  risk.value.pests.forEach(p => { (grouped[p.category] = grouped[p.category] || []).push(p) })
  return PEST_GROUP_ORDER.filter(c => grouped[c]?.length).map(c => ({ name: c, list: grouped[c] }))
})
const visiblePestGroups = computed(() => {
  if (showAllPests.value) return pestGroups.value
  return pestGroups.value
    .map(g => ({ ...g, list: g.list.filter(p => p.risk !== '低' || p.occurred) }))
    .filter(g => g.list.length)
})
const riskCount = computed(() => {
  const p = risk.value?.pests || []
  return { high: p.filter(x => x.risk === '高').length, mid: p.filter(x => x.risk === '中').length, total: p.length }
})

/* ---------- 病虫害详情弹窗：点风险卡片看背景/危害/病原/条件/特效药 ---------- */
const detailVisible = ref(false)
const detailPest = ref(null)   // 风险接口的条目（含 risk/suitable_days）
const detailInfo = ref(null)   // /pests/names 里的详情条目
// 生理性病害给的是农艺措施而不是药剂，标题随之变化（'生理性病害' 为后端 category 枚举值，保持原值）
const drugSectionTitle = computed(() =>
  detailPest.value?.category === '生理性病害' ? t('pests2.detail.measuresTitle') : t('pests2.detail.drugsTitle'))

function openPestDetail(p) {
  detailPest.value = p
  detailInfo.value = names.value.find(n => n.name === p.name) || null
  detailVisible.value = true
}

/* 详情正文按语言取译文：slug 来自 zh 镜像，未命中（后端新增病害）整块回退
   接口返回的中文原文，绝不渲染 pestdetail.* 裸 key。药剂名给两份：display 用于展示，
   source 保留中文原名供农药百科双向匹配（百科库是中文名）。 */
const detailView = computed(() => {
  const p = detailPest.value
  const info = detailInfo.value
  if (!p || !info) return null
  const slug = pestSlugByName[p.name]
  const pack = (locale.value === 'en' ? pestdetailEn : pestdetailZh)[slug]
  const sections = (info.sections || []).map((s, i) => {
    const tr = pack?.sections?.[i]
    return { title: tr?.title ?? s[0], body: tr?.body ?? s[1] }
  })
  const drugs = (info.drugs || []).map((d, i) => ({
    source: d[0],
    name: pack?.drugs?.[i]?.name ?? d[0],
    body: pack?.drugs?.[i]?.body ?? d[1]
  }))
  return {
    name: pack?.name ?? p.name,
    category: pack?.category ?? p.category,
    pathogen: (locale.value === 'en' ? pack?.pathogen : '') || p.pathogen || info.pathogen || '',
    sections,
    drugs,
    note: pack?.note ?? info.drug_note
  }
})

/* ---------- 特效药名 → 农药百科联动 ---------- */
const pesticideNames = ref([])
// 双向匹配：正查「详情文本包含百科名」（如「螺甲螨酯（spiromesifen）」），
// 反查「百科名包含详情文本」（详情用简称「甲维盐」、百科是全称「甲氨基阿维菌素苯甲酸盐（甲维盐）」）；
// 反查要求详情文本 ≥3 字，防止单字误跳（如「硫磺」仍是正查命中）
const matchPesticide = drugText => (pesticideNames.value || []).find(n => drugText.includes(n) || (drugText.length >= 3 && n.includes(drugText))) || ''
function goPesticide(drugText) {
  const name = matchPesticide(drugText)
  if (name) router.push({ path: '/pesticides', query: { focus: name } })
}

// 口径与后端拦截一致：safe_until 当天即可采收（safe_until > today 才算"未到"）。
// 以前这里把当天也列进"未到可采收"并显示"还有 0 天"，后端却拦截，用户只能天天强采。
const safety = computed(() => treatments.value
  .filter(t2 => t2.safe_until && t2.safe_until > today())
  .sort((a, b) => String(a.safe_until).localeCompare(String(b.safe_until))))
const daysLeft = s => Math.round((new Date(s + 'T00:00:00') - new Date(today() + 'T00:00:00')) / 86400000)
// 当天已可采的药（今天 = safe_until）：单独列出提醒"今天就能采"
const readyToday = computed(() => treatments.value
  .filter(t2 => t2.safe_until && t2.safe_until === today() && !t2.voided)
  .sort((a, b) => String(a.safe_until).localeCompare(String(b.safe_until))))
const sortedScout = computed(() => [...scouting.value].sort((a, b) => String(b.date).localeCompare(String(a.date))))
const sortedTreat = computed(() => [...treatments.value].sort((a, b) => String(b.date).localeCompare(String(a.date))))

const dstr = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
const safePreview = computed(() => {
  const f = treatForm.value
  if (!f.date || f.safe_interval == null) return '—'
  const d = new Date(f.date + 'T00:00:00')
  d.setDate(d.getDate() + (+f.safe_interval || 0))
  return dstr(d)
})

async function load() {
  if (!batchStore.currentId) { riskLoading.value = false; return }
  loading.value = true
  // 风险接口会访问外部天气，和巡查/用药并行加载，不阻塞页面主体
  loadRisk()
  try {
    const q = { params: { batch: batchStore.currentId } }
    const [s, t2, n, m, pc] = await Promise.all([
      client.get('/pest_scouting', q),
      client.get('/pest_treatments', q),
      client.get('/pests/names').catch(() => ({ data: [] })),
      client.get('/media', q),
      client.get('/pesticides').catch(() => ({ data: [] }))
    ])
    scouting.value = s.data
    treatments.value = t2.data
    names.value = n.data
    mediaList.value = m.data
    pesticideNames.value = pc.data.map(p => p.name)
  } finally { loading.value = false }
}

async function loadRisk() {
  const batch = batchStore.currentId
  if (!batch) { risk.value = null; riskLoading.value = false; return }
  if (riskBatch !== batch) {
    risk.value = null
    riskBatch = batch
  }
  const seq = ++riskSeq
  riskLoading.value = true
  riskError.value = ''
  try {
    const r = await client.get('/pests', { params: { batch } })
    if (seq === riskSeq && batch === batchStore.currentId) risk.value = r.data
  } catch (e) {
    if (seq === riskSeq) {
      riskError.value = e.response?.data?.detail || t('pests2.risk.weatherFail')
      if (!risk.value) risk.value = null
    }
  } finally {
    if (seq === riskSeq) riskLoading.value = false
  }
}

function riskBadge(r, p) {
  // '高'/'中' 为后端返回的风险枚举比较值，保持原值
  const out = []
  if (r === '高') out.push('<span class="badge warn">' + t('pests2.risk.badgeHigh') + '</span>')
  else if (r === '中') out.push('<span class="badge" style="background:var(--amber-soft);color:var(--amber)">' + t('pests2.risk.badgeMid') + '</span>')
  else out.push('<span class="badge ok">' + t('pests2.risk.badgeLow') + '</span>')
  // 「已发现」是事实，与「天气预报有多适合发病」是两件事，并列显示不互相覆盖
  if (p && p.occurred) {
    const title = t('pests2.risk.occurredBadgeTitle', {
      date: p.occurred_last_date, severity: p.occurred_severity || '', n: p.occurred_records
    })
    out.push('<span class="badge" style="background:var(--red-soft,#fde2e1);color:var(--red,#c0392b)" title="' + title + '">⚠ ' + t('pests2.risk.occurredBadge') + '</span>')
  }
  return out.join(' ')
}

/* ---------- 巡查 ---------- */
function openScout() {
  if (!batchStore.currentId) { ElMessage.warning(t('pests2.msg.needBatch')); return }
  scoutForm.value = { id: '', date: today(), pest_name: '', location: '', area: null, severity: '轻', plants: null, note: '' }
  newFiles.value = []
  scoutVisible.value = true
}

function openScoutEdit(r) {
  scoutForm.value = { id: r.id, date: r.date, pest_name: r.pest_name, location: r.location || '', area: r.area, severity: r.severity || '轻', plants: r.plants, note: r.note || '' }
  newFiles.value = []
  scoutVisible.value = true
}

function onFilesPicked(e) { newFiles.value = [...e.target.files] }

async function uploadFiles(files, scoutId) {
  for (const f of files) {
    try {
      await uploadMedia(f, { batch: batchStore.currentId, scout: scoutId })
    } catch { ElMessage.warning(t('pests2.msg.uploadFailed', { name: f.name })) }
  }
}

async function uploadTreatFiles(files, treatId) {
  for (const f of files) {
    try {
      await uploadMedia(f, { batch: batchStore.currentId, treat: treatId })
    } catch { ElMessage.warning(t('pests2.msg.uploadFailed', { name: f.name })) }
  }
}

async function saveScout() {
  const f = scoutForm.value
  if (!f.date) { ElMessage.warning(t('pests2.msg.dateRequired')); return }
  if (saving.value) return   // 双击会重复巡查记录 + 重复照片
  saving.value = true
  try {
    const payload = {
      batch_id: batchStore.currentId, date: f.date, pest_name: (f.pest_name || '').trim() || '待确认',
      location: (f.location || '').trim(), area: f.area, severity: f.severity,
      plants: f.plants, note: (f.note || '').trim()
    }
    let id = f.id
    if (id) await client.put('/pest_scouting/' + id, payload)
    else id = (await client.post('/pest_scouting', payload)).data.id
    if (newFiles.value.length) await uploadFiles(newFiles.value, id)
    scoutVisible.value = false
    await load()
    ElMessage.success(t('pests2.msg.scoutSaved'))
  } finally {
    saving.value = false
  }
}

async function delScout(r) {
  if (!(await confirmAction(t('pests2.msg.scoutDeleteConfirm', { date: r.date, name: r.pest_name }), t('pests2.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/pest_scouting/' + r.id)
  await load()
  ElMessage.success(t('pests2.msg.deleted'))
}

/* ---------- 用药 ---------- */
function openTreat() {
  if (!batchStore.currentId) { ElMessage.warning(t('pests2.msg.needBatch')); return }
  treatFiles.value = []
  treatForm.value = { id: '', date: today(), pest_name: '', product: '', dosage: '', dilution: '', method: '喷雾', safe_interval: null, cost: null, operator: '', note: '' }
  treatVisible.value = true
}

function openTreatEdit(r) {
  treatFiles.value = []
  treatForm.value = { id: r.id, date: r.date, pest_name: r.pest_name || '', product: r.product, dosage: r.dosage || '', dilution: r.dilution || '', method: r.method || '喷雾', safe_interval: r.safe_interval ?? null, cost: r.cost, operator: r.operator || '', note: r.note || '' }
  treatVisible.value = true
}

function onProductChange(name) {
  const hit = CHEMICALS.find(c => c.name === name)
  if (hit) treatForm.value.safe_interval = hit.interval
}

function onTreatFilesPicked(e) { treatFiles.value = [...e.target.files] }

function openTreatPhotos(r) { curTreat.value = r; treatPhotoVisible.value = true }
const curTreatPhotos = computed(() => curTreat.value ? treatPhotosOf(curTreat.value) : [])

async function saveTreat() {
  const f = treatForm.value
  if (!f.date || !f.product) { ElMessage.warning(t('pests2.msg.dateProductRequired')); return }
  if (f.safe_interval == null || f.safe_interval === '') {
    ElMessage.warning(t('pests2.msg.intervalRequired'))
    return
  }
  if (saving.value) return   // 双击会生成两条用药记录 + 两笔农药开销
  saving.value = true
  const payload = {
    batch_id: batchStore.currentId, date: f.date, pest_name: f.pest_name || '',
    product: f.product, dosage: f.dosage || '', dilution: f.dilution || '',
    method: f.method || '', safe_interval: +f.safe_interval || 0,
    cost: f.cost, operator: f.operator || '', note: (f.note || '').trim()
  }
  try {
    let id = f.id
    if (id) await client.put('/pest_treatments/' + id, payload)
    else { const r = await client.post('/pest_treatments', payload); id = r.data.id }
    if (treatFiles.value.length) await uploadTreatFiles(treatFiles.value, id)
    treatVisible.value = false
    await load()
    ElMessage.success(t('pests2.msg.treatSaved'))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || t('pests2.msg.saveFailed'))
  } finally {
    saving.value = false
  }
}

async function delTreat(r) {
  if (!(await confirmAction(t('pests2.msg.treatDeleteConfirm', { date: r.date }), t('pests2.msg.deleteTitle'), { type: 'warning' }))) return
  await client.delete('/pest_treatments/' + r.id)
  await load()
  ElMessage.success(t('pests2.msg.deleted'))
}

function openPhotos(r) { curScout.value = r; photoVisible.value = true }
const curPhotos = computed(() => mediaList.value.filter(m => m.scout_id === curScout.value?.id))

watch(() => batchStore.currentId, load)
onMounted(async () => {
  if (canWrite.value) ui.setAction({ label: t('pests2.scout.uiAction'), fn: openScout })
  await batchStore.load()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div v-loading="loading">
    <div v-if="readyToday.length" class="card safety-card" style="border-color:#86efac;background:#f0fdf4">
      <h3>{{ $t('pests2.safety.readyTitle') }} <span class="hint">{{ $t('pests2.safety.readyHint') }}</span></h3>
      <div v-for="t in readyToday" :key="t.id" class="safety-row">
        <span><b>{{ t.product }}</b> · {{ t.pest_name || $t('pests2.safety.unmarked') }}</span>
        <span>{{ $t('pests2.safety.appliedOn', { date: t.date, n: t.safe_interval }) }}</span>
        <span class="badge" style="background:#dcfce7;color:#15803d">{{ $t('pests2.safety.readyTodayBadge') }}</span>
      </div>
    </div>

    <div v-if="safety.length" class="card safety-card">
      <h3>⛔ {{ $t('pests2.safety.title') }} <span class="hint">{{ $t('pests2.safety.hint') }}</span></h3>
      <div v-for="t in safety" :key="t.id" class="safety-row">
        <span><b>{{ t.product }}</b> · {{ t.pest_name || $t('pests2.safety.unmarked') }}</span>
        <span>{{ $t('pests2.safety.appliedOnUntil', { date: t.date, n: t.safe_interval }) }}<b>{{ t.safe_until }}</b></span>
        <span class="badge warn">{{ $t('pests2.safety.daysLeft', { n: daysLeft(t.safe_until) }) }}</span>
      </div>
    </div>

    <div class="card">
      <h3>
        <span>🐛 {{ $t('pests2.risk.title') }} <span class="hint">{{ $t('pests2.risk.hint') }}</span></span>
        <span v-if="risk" class="hint">{{ risk.today }}</span>
      </h3>
      <template v-if="risk">
        <div class="hint-text" style="margin-bottom:10px">
          {{ $t('pests2.risk.stats', { tavg: risk.tavg, havg: risk.havg, actual: risk.actual_days, forecast: risk.forecast_days, delta: risk.greenhouse_delta }) }}
          <br>{{ $t('pests2.risk.counts', { high: riskCount.high, mid: riskCount.mid, total: riskCount.total }) }}
          <el-button size="small" style="margin-left:8px" @click="showAllPests = !showAllPests">
            {{ showAllPests ? $t('pests2.risk.showMidHigh') : $t('pests2.risk.showAll') }}
          </el-button>
        </div>
        <div v-if="!visiblePestGroups.length" class="empty" style="padding:18px">{{ $t('pests2.risk.empty') }}</div>
        <div v-for="g in visiblePestGroups" :key="g.name" class="pest-group">
          <div class="pest-group-title">{{ g.name }} <span class="hint-text">{{ $t('pests2.risk.kindCount', { n: g.list.length }) }}</span></div>
          <div class="pest-grid">
            <div v-for="p in g.list" :key="p.name" class="pest-item clickable"
                 :class="p.occurred ? 'pest-occ' : p.risk === '高' ? 'pest-high' : p.risk === '中' ? 'pest-mid' : ''"
                 :title="$t('pests2.risk.detailTitle', { name: pestLabel(p.name) })" @click="openPestDetail(p)">
              <div class="pest-head">
                <span class="pest-name">{{ pestLabel(p.name) }}</span>
                <span v-html="riskBadge(p.risk, p)"></span>
              </div>
              <div class="pest-pathogen">{{ p.pathogen }}</div>
              <div class="pest-range">{{ $t('pests2.risk.suitable', { t: p.t_range, h: p.h_range }) }}<template v-if="p.suitable_days"> · {{ $t('pests2.risk.suitableDays', { n: p.suitable_days }) }}</template></div>
              <div class="pest-desc">{{ p.desc }}</div>
                          </div>
          </div>
        </div>
      </template>
      <div v-else-if="riskLoading" class="risk-loading">
        {{ $t('pests2.risk.loading') }}
      </div>
      <div v-else class="empty">
        {{ riskError ? $t('pests2.risk.unavailableErr', { err: riskError }) : $t('pests2.risk.unavailable') }}
      </div>
    </div>

    <div class="card">
      <h3>
        <span>🔍 {{ $t('pests2.scout.title') }} <span class="hint">{{ $t('pests2.scout.hint') }}</span></span>
        <el-button v-if="canWrite" size="small" type="primary" plain @click="openScout">{{ $t('pests2.scout.add') }}</el-button>
      </h3>
      <div v-if="!sortedScout.length" class="empty">{{ $t('pests2.scout.empty') }}</div>
      <div v-else-if="isMobile" class="pest-cards">
        <div v-for="row in sortedScout" :key="row.id" class="pest-card">
          <div class="pc-top">
            <b>{{ row.date }} · {{ row.pest_name || $t('pests2.scout.unknown') }}</b>
            <span class="badge" :class="row.severity === '重' ? 'warn' : row.severity === '中' ? '' : 'ok'">{{ enumLabel('severity', row.severity || '轻') }}</span>
          </div>
          <div class="pc-meta">{{ row.location || $t('pests2.scout.noLocation') }}<template v-if="row.area"> · {{ $t('pests2.scout.sqm', { area: row.area }) }}</template><template v-if="row.plants"> · {{ $t('pests2.scout.plants', { n: row.plants }) }}</template></div>
          <div v-if="row.note" class="pc-meta">{{ row.note }}</div>
          <div class="pc-ops">
            <span v-if="photosOf(row).length" class="photo-tag" @click="openPhotos(row)">📷{{ photosOf(row).length }}</span>
            <el-button v-if="canWrite && canEditRow(row)" size="small" @click="openScoutEdit(row)">{{ $t('pests2.common.edit') }}</el-button>
            <el-button v-if="canWrite && canEditRow(row)" size="small" type="danger" plain @click="delScout(row)">{{ $t('pests2.common.del') }}</el-button>
          </div>
        </div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="sortedScout" size="small">
          <el-table-column prop="date" :label="$t('pests2.common.colDate')" width="110" />
          <el-table-column prop="pest_name" :label="$t('pests2.scout.colPest')" min-width="110" />
          <el-table-column prop="location" :label="$t('pests2.scout.colLocation')" min-width="100" />
          <el-table-column :label="$t('pests2.scout.colArea')" width="90"><template #default="{ row }">{{ row.area ?? '—' }}</template></el-table-column>
          <el-table-column :label="$t('pests2.scout.colSeverity')" width="80">
            <template #default="{ row }"><span class="badge" :class="row.severity === '重' ? 'warn' : row.severity === '中' ? '' : 'ok'">{{ enumLabel('severity', row.severity || '轻') }}</span></template>
          </el-table-column>
          <el-table-column :label="$t('pests2.scout.colPlants')" width="80"><template #default="{ row }">{{ row.plants ?? '—' }}</template></el-table-column>
          <el-table-column prop="note" :label="$t('pests2.scout.colNote')" min-width="120" />
          <el-table-column :label="$t('pests2.scout.colPhotos')" width="80">
            <template #default="{ row }">
              <span v-if="photosOf(row).length" class="photo-tag" @click="openPhotos(row)">📷{{ photosOf(row).length }}</span>
            </template>
          </el-table-column>
          <el-table-column v-if="canWrite" :label="$t('pests2.common.colOps')" width="140">
            <template #default="{ row }">
              <el-button v-if="canEditRow(row)" size="small" @click="openScoutEdit(row)">{{ $t('pests2.common.edit') }}</el-button>
              <el-button v-if="canEditRow(row)" size="small" type="danger" plain @click="delScout(row)">{{ $t('pests2.common.del') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <div class="card">
      <h3>
        <span>💊 {{ $t('pests2.treat.title') }} <span class="hint">{{ $t('pests2.treat.hint') }}</span></span>
        <el-button v-if="canWrite" size="small" type="primary" plain @click="openTreat">{{ $t('pests2.treat.add') }}</el-button>
      </h3>
      <div v-if="!sortedTreat.length" class="empty">{{ $t('pests2.treat.empty') }}</div>
      <div v-else-if="isMobile" class="pest-cards">
        <div v-for="row in sortedTreat" :key="row.id" class="pest-card">
          <div class="pc-top">
            <b>{{ row.date }} · {{ row.product }}</b>
            <span class="badge" :class="row.voided ? 'warn' : (row.safe_until > today() ? 'warn' : 'ok')">
              {{ row.voided ? $t('pests2.treat.voided') : $t('pests2.treat.pickable', { date: row.safe_until || '—' }) }}
            </span>
          </div>
          <div class="pc-meta">{{ $t('pests2.treat.prevent', { name: row.pest_name || $t('pests2.safety.unmarked'), n: row.safe_interval }) }}</div>
          <div v-if="row.dosage || row.dilution" class="pc-meta">{{ row.dosage }} {{ row.dilution }}</div>
          <div class="pc-ops">
            <span v-if="treatPhotosOf(row).length" class="photo-tag" @click="openTreatPhotos(row)">📷{{ treatPhotosOf(row).length }}</span>
            <el-button v-if="canWrite && canEditRow(row)" size="small" @click="openTreatEdit(row)">{{ $t('pests2.common.edit') }}</el-button>
            <el-button v-if="canWrite && canEditRow(row)" size="small" type="danger" plain @click="delTreat(row)">{{ $t('pests2.common.del') }}</el-button>
          </div>
        </div>
      </div>
      <div v-else class="table-wrap">
        <el-table :data="sortedTreat" size="small">
          <el-table-column prop="date" :label="$t('pests2.common.colDate')" width="110" />
          <el-table-column prop="pest_name" :label="$t('pests2.treat.colTarget')" min-width="100" />
          <el-table-column prop="product" :label="$t('pests2.treat.colProduct')" min-width="120">
            <template #default="{ row }">
              {{ row.product }}
              <span v-if="row.voided" class="badge warn">{{ $t('pests2.treat.voided') }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="dosage" :label="$t('pests2.treat.colDosage')" width="100" />
          <el-table-column prop="dilution" :label="$t('pests2.treat.colDilution')" width="90" />
          <el-table-column :label="$t('pests2.treat.colMethod')" width="80"><template #default="{ row }">{{ enumLabel('sprayMethod', row.method) }}</template></el-table-column>
          <el-table-column :label="$t('pests2.treat.colInterval')" width="90"><template #default="{ row }">{{ $t('pests2.treat.days', { n: row.safe_interval }) }}</template></el-table-column>
          <el-table-column :label="$t('pests2.treat.colHarvest')" width="110">
            <template #default="{ row }">
              <span :class="{ 'money out': row.safe_until > today() }">{{ row.safe_until || '—' }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="$t('pests2.treat.colTag')" width="80">
            <template #default="{ row }">
              <span v-if="treatPhotosOf(row).length" class="photo-tag" @click="openTreatPhotos(row)">📷{{ treatPhotosOf(row).length }}</span>
            </template>
          </el-table-column>
          <el-table-column v-if="canWrite" :label="$t('pests2.common.colOps')" width="140">
            <template #default="{ row }">
              <el-button v-if="canEditRow(row)" size="small" @click="openTreatEdit(row)">{{ $t('pests2.common.edit') }}</el-button>
              <el-button v-if="canEditRow(row)" size="small" type="danger" plain @click="delTreat(row)">{{ $t('pests2.common.del') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="scoutVisible" :title="scoutForm.id ? $t('pests2.scoutDialog.editTitle') : $t('pests2.scoutDialog.newTitle')" width="540px">
      <div class="photo-first">
        <div class="photo-hint">{{ $t('pests2.scoutDialog.photoHint') }}</div>
        <el-button type="primary" size="large" @click="$refs.scoutFileInput.click()">{{ $t('pests2.scoutDialog.pickPhoto') }}</el-button>
        <input ref="scoutFileInput" type="file" accept="image/*" capture="environment" multiple style="display:none" @change="onFilesPicked">
        <span v-if="newFiles.length" class="hint-text" style="margin-left:8px">{{ $t('pests2.scoutDialog.filesPicked', { n: newFiles.length }) }}</span>
      </div>
      <div class="form-grid" style="margin-top:14px">
        <div class="field"><label>{{ $t('pests2.scoutDialog.labelDate') }}</label><el-date-picker v-model="scoutForm.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" /></div>
        <div class="field"><label>{{ $t('pests2.scoutDialog.labelPest') }}</label>
          <el-select v-model="scoutForm.pest_name" filterable allow-create default-first-option :placeholder="$t('pests2.scoutDialog.placeholderPest')" style="width:100%">
            <el-option :label="$t('pests2.scoutDialog.optionUnknown')" value="待确认" />
            <el-option v-for="n in names" :key="n.name" :value="n.name" :label="n.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('pests2.scoutDialog.labelLocation') }}</label><el-input v-model="scoutForm.location" :placeholder="$t('pests2.scoutDialog.placeholderLocation')" /></div>
        <div class="field"><label>{{ $t('pests2.scoutDialog.labelSeverity') }}</label>
          <el-select v-model="scoutForm.severity" style="width:100%">
            <el-option v-for="s in SEVERITIES" :key="s" :value="s" :label="s" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('pests2.scoutDialog.labelArea') }}</label><el-input-number v-model="scoutForm.area" :min="0" :step="0.1" :controls="false" style="width:100%" /></div>
        <div class="field"><label>{{ $t('pests2.scoutDialog.labelPlants') }}</label><el-input-number v-model="scoutForm.plants" :min="0" :controls="false" style="width:100%" /></div>
        <div class="field full"><label>{{ $t('pests2.scoutDialog.labelNote') }}</label><el-input v-model="scoutForm.note" /></div>
      </div>
      <template #footer>
        <el-button @click="scoutVisible = false">{{ $t('pests2.common.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="saveScout">{{ $t('pests2.common.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="treatVisible" :title="treatForm.id ? $t('pests2.treatDialog.editTitle') : $t('pests2.treatDialog.newTitle')" width="540px">
      <div class="form-grid">
        <div class="field"><label>{{ $t('pests2.treatDialog.labelDate') }}</label><el-date-picker v-model="treatForm.date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled="!isOwner" :disabled-date="d => d.getTime() > Date.now()" /></div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelTarget') }}</label>
          <el-select v-model="treatForm.pest_name" filterable allow-create default-first-option :placeholder="$t('pests2.treatDialog.placeholderTarget')" style="width:100%">
            <el-option v-for="n in names" :key="n.name" :value="n.name" :label="n.name" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelProduct') }}</label>
          <el-select v-model="treatForm.product" filterable allow-create default-first-option :placeholder="$t('pests2.treatDialog.placeholderProduct')" style="width:100%" @change="onProductChange">
            <el-option v-for="c in CHEMICALS" :key="c.name" :value="c.name" :label="$t('pests2.treatDialog.refInterval', { name: c.name, n: c.interval })" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelDosage') }}</label><el-input v-model="treatForm.dosage" :placeholder="$t('pests2.treatDialog.labelDosage')" /></div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelDilution') }}</label><el-input v-model="treatForm.dilution" /></div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelMethod') }}</label>
          <el-select v-model="treatForm.method" style="width:100%">
            <el-option :label="enumLabel('sprayMethod', '喷雾')" value="喷雾" />
            <el-option :label="enumLabel('sprayMethod', '烟熏')" value="烟熏" />
            <el-option :label="enumLabel('sprayMethod', '灌根')" value="灌根" />
            <el-option :label="enumLabel('sprayMethod', '撒施')" value="撒施" />
          </el-select>
        </div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelInterval') }}</label><el-input-number v-model="treatForm.safe_interval" :min="0" controls-position="right" style="width:100%" :disabled="!isOwner" /></div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelHarvestDate') }}</label><el-input :model-value="safePreview" readonly /></div>
        <div v-if="isOwner" class="field"><label>{{ $t('pests2.treatDialog.labelCost') }}</label><el-input-number v-model="treatForm.cost" :min="0" :precision="2" controls-position="right" style="width:100%" /></div>
        <div class="field"><label>{{ $t('pests2.treatDialog.labelOperator') }}</label><el-input v-model="treatForm.operator" /></div>
        <div v-if="!isOwner" class="field full">
          <div class="hint-text">{{ $t('pests2.treatDialog.ownerOnlyHint') }}</div>
        </div>
        <div class="field full">
          <div class="hint-text" style="color:var(--red)">{{ $t('pests2.treatDialog.intervalRequiredHint') }}</div>
        </div>
        <div class="field full">
          <el-button size="small" @click="$refs.treatFileInput.click()">{{ $t('pests2.treatDialog.photoLabel') }}</el-button>
          <input ref="treatFileInput" type="file" accept="image/*" capture="environment" multiple style="display:none" @change="onTreatFilesPicked">
          <span v-if="treatFiles.length" class="hint-text" style="margin-left:8px">{{ $t('pests2.treatDialog.photosPicked', { n: treatFiles.length }) }}</span>
        </div>
        <div class="field full"><label>{{ $t('pests2.treatDialog.labelNote') }}</label><el-input v-model="treatForm.note" /></div>
      </div>
      <template #footer>
        <el-button @click="treatVisible = false">{{ $t('pests2.common.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="saveTreat">{{ $t('pests2.common.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="photoVisible" :title="$t('pests2.photos.scoutTitle', { name: curScout?.pest_name || '' })" width="560px">
      <div class="media-grid">
        <div v-for="m in curPhotos" :key="m.id" class="media-item">
          <div class="media-thumb">
            <video v-if="m.type === 'video'" :src="mediaUrl(m.path)" controls preload="metadata"></video>
            <img v-else :src="mediaUrl(m.path)">
          </div>
        </div>
      </div>
      <div v-if="!curPhotos.length" class="empty">{{ $t('pests2.photos.empty') }}</div>
    </el-dialog>

    <el-dialog v-model="treatPhotoVisible" :title="$t('pests2.photos.treatTitle', { name: curTreat?.product || '' })" width="560px">
      <div class="media-grid">
        <div v-for="m in curTreatPhotos" :key="m.id" class="media-item">
          <div class="media-thumb"><img :src="mediaUrl(m.path)"></div>
        </div>
      </div>
      <div v-if="!curTreatPhotos.length" class="empty">{{ $t('pests2.photos.noLabelPhotos') }}</div>
    </el-dialog>

    <!-- 病虫害详情：背景 / 危害 / 病原 / 条件 / 传播 / 特效药 -->
    <!-- 2026-12-02 移动端：知识卡片正文长（5 段 + 药剂 + 注意事项），
         390×844 下实测内容高 880px。加 max-height + 内部滚动，否则底部被截断。 -->
    <el-dialog v-model="detailVisible" class="pest-detail-dialog" :title="detailPest ? $t('pests2.detail.docTitle', { name: detailView?.name || detailPest.name }) : ''" width="min(680px, 96vw)" top="4vh">
      <div v-if="detailPest">
        <div class="pd-tags">
          <span class="tag">{{ detailView?.category || detailPest.category }}</span>
          <span class="pd-sci">{{ detailView?.pathogen || detailPest.pathogen }}</span>
          <span class="badge" :class="detailPest.risk === '高' ? 'warn' : detailPest.risk === '中' ? '' : 'ok'">{{ $t('pests2.detail.riskNow', { risk: enumLabel('risk', detailPest.risk) }) }}</span>
          <span class="hint-text">{{ $t('pests2.detail.suitable', { t: detailPest.t_range, h: detailPest.h_range }) }}<template v-if="detailPest.consecutive_days"> · {{ $t('pests2.detail.consecutive', { n: detailPest.consecutive_days }) }}</template></span>
        </div>
        <template v-if="detailView">
          <div v-for="(s, i) in detailView.sections" :key="i" class="pd-section">
            <div class="pd-h">{{ s.title }}</div>
            <div class="pd-body">{{ s.body }}</div>
          </div>
          <div class="pd-section pd-drugs">
            <div class="pd-h">{{ drugSectionTitle }}</div>
            <div v-for="(d, i) in detailView.drugs" :key="i" class="pd-drug">
              <b>
                {{ d.name }}
                <el-button v-if="matchPesticide(d.source)" size="small" text type="primary"
                           :title="$t('pests2.detail.wikiTip')" @click="goPesticide(d.source)">{{ $t('pests2.detail.wikiBtn') }}</el-button>
              </b>
              <span>{{ d.body }}</span>
            </div>
          </div>
          <div v-if="detailView.note" class="pd-note">⚠ {{ detailView.note }}</div>
        </template>
        <div v-else class="hint-text" style="margin-top:10px">{{ $t('pests2.detail.noDetail', { desc: detailPest.desc }) }}</div>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.safety-card { border-color: #fca5a5; background: #fff7f7; }
.safety-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; padding: 7px 0; border-bottom: 1px dashed #fca5a5; font-size: 13px; }
.safety-row:last-child { border-bottom: none; }
.pest-group { margin-bottom: 14px; }
.risk-loading { padding: 18px; border: 1px dashed var(--line); border-radius: 8px; background: #f8fafc; color: var(--muted); font-size: 13px; line-height: 1.6; }
.pest-group-title { font-size: 13px; font-weight: 600; padding: 4px 12px; background: var(--bg); border-radius: 6px; display: inline-block; margin-bottom: 8px; }
.pest-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 8px; }
.pest-item { border: 1px solid var(--line); border-radius: 10px; padding: 9px 11px; background: #fff; min-height: 112px; display: flex; flex-direction: column; }
.pest-item.pest-high { border-color: #fca5a5; border-left: 4px solid #ef4444; background: #fff7f7; }
.pest-item.pest-mid { border-color: #fcd34d; border-left: 4px solid #f59e0b; background: #fffbeb; }
/* 已发现：田里确实有，样式与「预测为中」区分开——红色虚线左框，避免被误读成天气预报 */
.pest-item.pest-occ { border-color: #fca5a5; border-left: 4px dashed #b91c1c; background: #fef2f2; }
.pest-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.pest-name { font-weight: 600; font-size: 14px; }
.pest-pathogen { font-size: 11px; color: #8a9a8f; margin: 2px 0 1px; line-height: 1.35; overflow-wrap: anywhere; }
.pest-range { font-size: 12px; color: var(--muted); margin: 1px 0 4px; line-height: 1.4; }
.pest-desc { font-size: 12px; color: var(--muted); line-height: 1.5; }
.pest-item.clickable { cursor: pointer; transition: box-shadow .15s, transform .15s; }
.pest-item.clickable:hover { box-shadow: 0 2px 10px rgba(0,0,0,.10); transform: translateY(-1px); }
.pest-more { margin-top: auto; padding-top: 5px; font-size: 11px; color: var(--primary, #3a7d44); opacity: .85; }
.pd-tags { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.pd-sci { font-size: 12px; color: var(--muted); font-style: italic; }
.pd-section { margin-bottom: 12px; }
.pd-h { font-size: 13px; font-weight: 700; color: var(--primary-dark, #2f5d3a); margin-bottom: 4px; }
.pd-body { font-size: 13px; line-height: 1.7; color: #374151; }
.pd-drugs { border: 1px dashed var(--line); border-radius: 10px; padding: 10px 12px; background: var(--bg, #fafafa); }
.pd-drug { padding: 6px 0; border-bottom: 1px dashed var(--line); font-size: 13px; line-height: 1.65; }
.pd-drug:last-child { border-bottom: none; }
.pd-drug b { display: block; color: #1f2937; margin-bottom: 2px; }
.pd-drug span { color: #4b5563; }
.pd-note { margin-top: 10px; font-size: 12.5px; color: #92400e; background: #fffbeb; border-radius: 8px; padding: 8px 10px; line-height: 1.6; }
@media (max-width: 760px) {
  /* 2026-12-02：390px 屏上两列只剩 144px，正文挤成窄条几乎读不了；改单列。 */
  .pest-grid { grid-template-columns: 1fr; gap: 8px; }
  .pest-item { min-height: 0; padding: 11px 12px; }
  .pest-name { font-size: 13px; }
  .pest-pathogen { font-size: 10px; }
  .pest-range, .pest-desc { font-size: 11px; }
}
.hint-text { font-size: 12px; color: var(--muted); }
.photo-first { background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 12px; padding: 14px; }
.photo-hint { font-size: 13px; color: #166534; margin-bottom: 10px; line-height: 1.5; }
.pest-cards { display: flex; flex-direction: column; gap: 8px; }
.pest-card { border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; }
.pc-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 14px; flex-wrap: wrap; }
.pc-meta { font-size: 12px; color: var(--muted); margin-top: 3px; }
.pc-ops { display: flex; gap: 6px; margin-top: 6px; align-items: center; flex-wrap: wrap; }
.photo-tag { display: inline-flex; padding: 1px 8px; border-radius: 12px; background: var(--primary-soft); color: var(--primary-dark); font-size: 12px; cursor: pointer; }
.media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 10px; }
.media-item { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
.media-thumb { height: 100px; background: var(--bg); overflow: hidden; }
.media-thumb img, .media-thumb video { width: 100%; height: 100%; object-fit: cover; display: block; }

/* 知识卡片详情弹窗：手机上给正文一个可滚动区域，避免长正文被裁掉 */
.pest-detail-dialog :deep(.el-dialog__body) {
  max-height: calc(100vh - 160px);
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
}
</style>
