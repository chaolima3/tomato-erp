<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { i18n, enumLabel } from '../i18n'
import pesticideZh from '../i18n/locales/zh/pesticide'
import pesticideEn from '../i18n/locales/en/pesticide'
import { detailOf, toxOf } from '../i18n/pesticideDetail'
import client from '../api/client'

i18n.global.mergeLocaleMessage('zh', { pesticide: pesticideZh })
i18n.global.mergeLocaleMessage('en', { pesticide: pesticideEn })

const route = useRoute()
const router = useRouter()
const list = ref([])
const loading = ref(true)
const search = ref('')
const cat = ref('全部')
const focus = ref(null)   // ?focus=药名 → 直接打开该药详情

const CAT_ORDER = ['杀菌剂·真菌/广谱', '杀菌剂·卵菌', '杀细菌剂', '病毒病防控',
  '杀虫剂', '杀螨剂', '杀线虫与软体动物', '植物生长调节剂']
const CAT_ICONS = { '杀菌剂·真菌/广谱': '🍄', '杀菌剂·卵菌': '🌊', '杀细菌剂': '🦠',
  '病毒病防控': '🧬', '杀虫剂': '🐛', '杀螨剂': '🕷️', '杀线虫与软体动物': '🪱',
  '植物生长调节剂': '🌱' }

const locale = computed(() => i18n.global.locale.value)
const dispName = p => (locale.value === 'en' && p.en ? p.en : p.name)
// 列表副标题：中文界面「英文名 · 作用机理」，英文界面只留作用机理（名称已经是英文）。
// moa 走映射层，英文下不再残留「FRAC 7 · SDHI，抑制……」
const subLine = p => {
  const moa = detailOf(p, locale.value).moa
  const head = moa ? moa.split('·')[0].trim() : ''
  return locale.value === 'en' ? head : (p.moa ? p.en + ' · ' + head : p.en)
}
// 详情弹窗正文全部走映射层；未命中 slug 时按字段回退中文原文
const focusDetail = computed(() => (focus.value ? detailOf(focus.value, locale.value) : null))
// 毒性说明连括号里的安全信息一起翻（原先只翻前缀，括注在英文界面直接消失）
const toxText = text => toxOf(text, locale.value)
const focusName = computed(() => (focus.value ? dispName(focus.value) : ''))

const catChips = computed(() => {
  const chips = [{ key: '全部', count: list.value.length }]
  CAT_ORDER.forEach(c => {
    const n = list.value.filter(p => p.cat === c).length
    if (n) chips.push({ key: c, count: n })
  })
  return chips
})
const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return list.value.filter(p => {
    if (cat.value !== '全部' && p.cat !== cat.value) return false
    if (!q) return true
    // 英文界面下用户搜的是英文（"grey mould"、"boscalid"），只匹配中文源
    // 会导致搜不到。把映射后的正文一并纳入搜索索引。
    const d = detailOf(p, locale.value)
    return (p.name + ' ' + (p.en || '') + ' ' + (d.brands || '') + ' ' +
            (p.targets || []).join(' ') + ' ' + (d.moa || '') + ' ' + (d.background || ''))
      .toLowerCase().includes(q)
  })
})
const grouped = computed(() => CAT_ORDER
  .map(c => ({ name: c, list: filtered.value.filter(p => p.cat === c) }))
  .filter(g => g.list.length))

function openDetail(p) {
  focus.value = p
}
function goPests() {
  router.push('/pests')
}
function toxClass(t) {
  if (!t) return ''
  if (t.startsWith('无毒')) return 'tox-safe'
  if (t.startsWith('低毒')) return 'tox-low'
  if (t.startsWith('中')) return 'tox-mid'
  return 'tox-high'
}
function goCalc(p) {
  const q = {}
  if (p.conc_example) q.conc = p.conc_example
  q.mode = 'ppm'
  router.push({ path: '/spraycalc', query: q })
}
// 病虫害详情弹窗里的特效药名 → 百科对照（含"咯菌腈（fludioxonil）"这类带括号写法）
function focusByName(name) {
  const p = list.value.find(x => name.includes(x.name))
  if (p) {
    cat.value = '全部'
    focus.value = p
  }
}

onMounted(async () => {
  try {
    const r = await client.get('/pesticides')
    list.value = r.data
    if (route.query.focus) focusByName(String(route.query.focus))
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div v-loading="loading">
    <div class="card">
      <h3>💊 {{ $t('pesticide.title') }} <span class="hint">{{ $t('pesticide.titleHint', { count: list.length }) }}</span></h3>
      <div class="tools-row">
        <el-input v-model="search" :placeholder="$t('pesticide.searchPh')" clearable style="max-width: 300px" />
        <div class="mode-chips">
          <button v-for="c in catChips" :key="c.key" class="cat-chip" :class="{ on: cat === c.key }" @click="cat = c.key">
            {{ c.key === '全部' ? $t('pesticide.all') : enumLabel('pcat', c.key) }} ({{ c.count }})
          </button>
        </div>
      </div>
    </div>

    <div v-for="g in grouped" :key="g.name" class="card">
      <h3>{{ CAT_ICONS[g.name] || '💊' }} {{ enumLabel('pcat', g.name) }} <span class="hint">{{ g.list.length }} {{ $t('pesticide.unitSpecies') }}</span></h3>
      <div class="pest-grid">
        <div v-for="p in g.list" :key="p.name" class="pest-item clickable" :title="dispName(p) + ' · ' + $t('pesticide.clickDetail')" @click="openDetail(p)">
          <div class="pest-head">
            <span class="pest-name">{{ dispName(p) }}</span>
            <span v-if="p.bio" class="badge" style="background:#dcfce7;color:#15803d">{{ $t('pesticide.bioBadge') }}</span>
            <span v-else class="tox-chip" :class="toxClass(p.toxicity)">{{ toxText(p.toxicity) }}</span>
          </div>
          <div class="pest-pathogen">{{ subLine(p) }}</div>
          <div class="pest-range">{{ $t('pesticide.targetsLabel') }}{{ (p.targets || []).slice(0, 3).map(t => enumLabel('ptarget', t)).join(locale === 'en' ? ', ' : '、') }}<template v-if="(p.targets || []).length > 3"> {{ $t('pesticide.etc') }}</template></div>
          <div class="pest-desc">{{ detailOf(p, locale).background }}</div>
                  </div>
      </div>
    </div>

    <!-- 农药详情弹窗 -->
    <el-dialog v-model="focus" :title="focus ? focusName + ' · ' + $t('pesticide.profileTitle') : ''" width="min(660px, 96vw)" top="4vh">
      <div v-if="focus">
        <div class="pd-tags">
          <span class="tag">{{ enumLabel('pcat', focus.cat) }}</span>
          <span v-if="focus.bio" class="badge" style="background:#dcfce7;color:#15803d">{{ $t('pesticide.bioBadge') }}</span>
          <span class="tox-chip" :class="toxClass(focus.toxicity)">{{ toxText(focus.toxicity) }}</span>
          <span class="mp-chip">{{ focusDetail.moa }}</span>
        </div>
        <div class="pd-section mp-id">
          <div class="mp-row"><span class="mp-k">{{ $t('pesticide.field.enName') }}</span><b>{{ focus.en }}</b></div>
          <div class="mp-row"><span class="mp-k">{{ $t('pesticide.field.brands') }}</span><b>{{ focusDetail.brands || '—' }}</b></div>
          <div class="mp-row"><span class="mp-k">{{ $t('pesticide.field.targets') }}</span>
            <span class="target-tags">
              <el-tag v-for="t in focus.targets" :key="t" size="small" style="margin:0 6px 4px 0">{{ enumLabel('ptarget', t) }}</el-tag>
            </span>
          </div>
        </div>
        <div class="pd-section">
          <div class="pd-h">{{ $t('pesticide.section.background') }}</div>
          <div class="pd-body">{{ focusDetail.background }}</div>
        </div>
        <div class="pd-section">
          <div class="pd-h">{{ $t('pesticide.section.usage') }}</div>
          <div class="pd-body">{{ focusDetail.usage }}</div>
        </div>
        <div class="pd-section">
          <div class="pd-h">{{ $t('pesticide.section.rotate') }}</div>
          <div class="pd-body">{{ focusDetail.rotate }}</div>
        </div>
        <div class="pd-note">
          {{ $t('pesticide.note') }}
        </div>
        <div class="pd-actions">
          <el-button type="primary" plain @click="goCalc(focus)">{{ $t('pesticide.goCalc', { conc: focus.conc_example || '—' }) }}</el-button>
          <el-button plain @click="goPests">{{ $t('pesticide.goPests') }}</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.tools-row { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin-top: 10px; }
.mode-chips { display: flex; gap: 8px; flex-wrap: wrap; }
.mp-chip { font-size: 11px; color: var(--muted); background: var(--bg, #f3f4f6); padding: 1px 8px; border-radius: 10px; }
.tox-chip { font-size: 11px; padding: 1px 8px; border-radius: 10px; font-weight: 600; }
.tox-safe { background: #dcfce7; color: #15803d; }
.tox-low  { background: #d1fae5; color: #065f46; }
.tox-mid  { background: #fef3c7; color: #92400e; }
.tox-high { background: #fee2e2; color: #991b1b; }
/* 卡片网格（与病虫害预警同款布局；scoped 样式不能跨组件复用，这里须自持一份） */
.pest-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 8px; }
.pest-item { border: 1px solid var(--line); border-radius: 10px; padding: 9px 11px; background: #fff; min-height: 118px; display: flex; flex-direction: column; }
.pest-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.pest-name { font-weight: 600; font-size: 14px; }
.pest-pathogen { font-size: 11px; color: #8a9a8f; margin: 2px 0 1px; line-height: 1.35; overflow-wrap: anywhere; }
.pest-range { font-size: 12px; color: var(--muted); margin: 1px 0 4px; line-height: 1.4; }
.pest-desc { font-size: 12px; color: var(--muted); line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.pd-tags { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.mp-id { border: 1px dashed var(--line); border-radius: 10px; padding: 8px 12px; background: var(--bg, #fafafa); }
.mp-row { display: flex; gap: 10px; font-size: 13px; padding: 3px 0; line-height: 1.7; }
.mp-k { color: var(--muted); min-width: 92px; flex-shrink: 0; }
.mp-row b { color: #1f2937; }
.pd-section { margin: 12px 0; }
.pd-h { font-size: 13px; font-weight: 700; color: var(--primary-dark, #2f5d3a); margin-bottom: 4px; }
.pd-body { font-size: 13px; line-height: 1.75; color: #374151; }
.pd-note { margin-top: 10px; font-size: 12.5px; color: #92400e; background: #fffbeb; border-radius: 8px; padding: 8px 10px; line-height: 1.6; }
.pd-actions { margin-top: 14px; display: flex; gap: 10px; flex-wrap: wrap; }
.pest-item.clickable { cursor: pointer; transition: box-shadow .15s, transform .15s; }
.pest-item.clickable:hover { box-shadow: 0 2px 10px rgba(0,0,0,.10); transform: translateY(-1px); }
.pest-more { margin-top: auto; padding-top: 5px; font-size: 11px; color: var(--primary, #3a7d44); opacity: .85; }
@media (max-width: 760px) {
  /* 2026-12-02：390px 屏上两列只剩 147px，正文挤成窄条几乎读不了；改单列。 */
  .pest-grid { grid-template-columns: 1fr; gap: 8px; }
  .pest-item { min-height: 0; padding: 11px 12px; }
  .pest-name { font-size: 13px; }
  .pest-pathogen { font-size: 10px; }
  .pest-range, .pest-desc { font-size: 11px; }
}
</style>
