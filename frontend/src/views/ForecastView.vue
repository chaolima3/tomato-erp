<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus/es/components/message/index'
import { i18n } from '../i18n'
import forecastZh from '../i18n/locales/zh/forecast'
import forecastEn from '../i18n/locales/en/forecast'
import client from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useBatchStore } from '../stores/batch'
import { useUiStore } from '../stores/ui'
import { fmtMoney } from '../utils/fmt'
import { useIsMobile } from '../utils/responsive'
import MobileCard from '../components/MobileCard.vue'

i18n.global.mergeLocaleMessage('zh', { forecast: forecastZh })
i18n.global.mergeLocaleMessage('en', { forecast: forecastEn })

const { t, locale } = useI18n()
const auth = useAuthStore()
const batchStore = useBatchStore()
const ui = useUiStore()
const data = ref(null)
const loading = ref(false)
const varieties = ref([])
const varietyId = ref('')
const expectedYield = ref(null)

const role = computed(() => auth.activeFarm?.role || '')
const isOwner = computed(() => auth.isAdmin || role.value === 'owner')
const weeks = computed(() => data.value?.weeks || [])
const isMobile = useIsMobile()
const weekMax = computed(() => Math.max(1, ...weeks.value.map(w => +w.kg || 0)))
const totalRevenue = computed(() => weeks.value.reduce((s, w) => s + (+w.revenue || 0), 0))
const totalKg = computed(() => weeks.value.reduce((s, w) => s + (+w.kg || 0), 0))
// 需求 2026-12-01：8 周计划显示增强——峰值识别、占比、表尾合计
const isPeak = w => +w.kg > 0 && +w.kg === weekMax.value
const kgShare = w => totalKg.value ? Math.round(+w.kg / totalKg.value * 100) : 0
function planSummary({ columns }) {
  return columns.map((col, i) => {
    if (i === 0) return t('forecast.summary.total')
    if (i === 1) return totalKg.value.toLocaleString() + ' kg'
    if (i === 2) return '100%'
    if (i === 3) return fmtMoney(totalRevenue.value)
    return ''
  })
}
// 口径徽标：让「这个数是怎么来的」一眼可辨，参考值不再伪装成预测
const basisBadge = computed(() => {
  const d = data.value
  if (!d) return null
  if (d.confidence === 'none') return { text: t('forecast.badge.reference'), warn: true }
  if (d.confidence === 'low') return { text: t('forecast.badge.lowSample'), warn: true }
  if (d.expected_yield_override > 0) return { text: t('forecast.badge.override'), warn: false }
  return { text: t('forecast.badge.history', { count: d.sample_count }), warn: false }
})
const priceBasisText = computed(() => {
  const b = data.value?.price_basis
  return b === 'history' ? t('forecast.price.history') : b === 'market' ? t('forecast.price.market') : t('forecast.price.reference')
})

// 后端 /yield/forecast 的 note 是一整段拼好的中文（后端是数据源，不改），
// 结构固定为「产量口径 + 「；」均价口径 + （可选）「；」品种分摊」，共 7 种句式：
//   产量口径 3 种：按本茬目标单产 / 按历史 N 茬平均 / 暂无历史产量
//   均价口径 3 种：本棚历史成交 / 当日市场批发价 / 参考价
//   品种分摊 1 种：可选，有品种筛选时追加
// 做法：按固定前缀顺序「吃掉」每一段，拼出英文；最后要求原文已被完全消费。
// 任何一段认不出 → 返回 null，整段降级显示中文原文（绝不空白、绝不半截）。
// 不误判的理由：三种产量口径的开头互斥（「按本茬设定的目标单产」「按历史 N 茬」
// 「暂无历史产量」）；三种均价口径都只出现在「；」之后，且起始子串互不相同
// （「均价按本棚历史成交」「均价暂无成交记录」「均价为参考价」）；品种段固定以
// 「；品种「」开头。顺序固定，故不存在一段被另一段抢先匹配的可能。
const NOTE_PREFIXES = [/^按本茬设定的目标单产/, /^按历史\s+\d+\s+茬/, /^暂无历史产量/]

function translatedNote(note) {
  if (!NOTE_PREFIXES.some(re => re.test(note))) return null
  let rest = note
  let out
  const yieldM = rest.match(/^按本茬设定的目标单产\s+([\d.]+)\s+kg\/亩推算/)
  if (yieldM) {
    out = t('forecast.note.targetYield', { yield: yieldM[1] })
    rest = rest.slice(yieldM[0].length)
  } else {
    const histM = rest.match(/^按历史\s+(\d+)\s+茬平均单产推算（([^）]*)）/)
    if (histM) {
      out = t('forecast.note.history', { count: histM[1], batches: histM[2] })
      rest = rest.slice(histM[0].length)
    } else {
      const noneM = rest.match(/^暂无历史产量：\s*([\d.]+)\s+kg\/亩\s*仅为行业参考值，不是本棚预测；请在下方设置目标单产/)
      if (!noneM) return null
      out = t('forecast.note.noHistory', { yield: noneM[1] })
      rest = rest.slice(noneM[0].length)
    }
  }
  // 均价口径：三种写法的完整句子逐一尝试，必须恰好命中一种
  const priceOpts = [
    ['；均价按本棚历史成交', 'forecast.note.priceHistory'],
    ['；均价暂无成交记录，按当日市场批发价', 'forecast.note.priceMarket'],
    ['；均价为参考价（无成交也无行情）', 'forecast.note.priceReference']
  ]
  const hit = priceOpts.find(([zh]) => rest.startsWith(zh))
  if (!hit) return null
  out += '; ' + t(hit[1])
  rest = rest.slice(hit[0].length)
  // 品种分摊（可选）
  if (rest) {
    const vM = rest.match(/^；品种「([^」]*)」按当前产量占比\s*([\d.]+)%\s*分摊/)
    if (!vM) return null
    out += '; ' + t('forecast.note.varietyShare', { variety: vM[1], share: vM[2] })
    rest = rest.slice(vM[0].length)
  }
  // 仍有未消费的原文 → 说明是没见过的句式，降级显示中文
  if (rest) return null
  return out
}
const forecastNote = computed(() => {
  const note = data.value?.note
  if (!note) return ''
  if (locale.value !== 'en') return note
  return translatedNote(note) || note
})

async function loadVarieties() {
  if (!batchStore.currentId) { varieties.value = []; return }
  const r = await client.get('/varieties', { params: { batch: batchStore.currentId } })
  varieties.value = r.data
  if (!varietyId.value || !varieties.value.find(v => v.id === varietyId.value)) {
    varietyId.value = ''
  }
}

async function load() {
  if (!batchStore.currentId) { data.value = null; return }
  loading.value = true
  try {
    const params = { batch: batchStore.currentId }
    if (varietyId.value) params.variety = varietyId.value
    const r = await client.get('/yield/forecast', { params })
    data.value = r.data
    expectedYield.value = r.data.expected_yield_override
  } catch { data.value = null } finally { loading.value = false }
}

async function saveYield() {
  if (!batchStore.currentId) return
  await client.put('/batches/' + batchStore.currentId, {
    expected_yield: expectedYield.value == null || expectedYield.value === '' ? null : +expectedYield.value
  })
  await batchStore.load(true)
  await load()
  ElMessage.success(t('forecast.msg.yieldSaved'))
}

watch(varietyId, load)
// 切换农场/茬期后重取，避免继续显示上一农场的预测
watch(() => batchStore.currentId, async () => {
  await loadVarieties()
  await load()
})
onMounted(async () => {
  ui.setAction({ label: t('forecast.action.refresh'), fn: load })
  await batchStore.load()
  await loadVarieties()
  await load()
})
onUnmounted(() => ui.setAction(null))
</script>

<template>
  <div v-loading="loading">
    <div v-if="!data" class="card"><div class="empty">{{ $t('forecast.empty') }}</div></div>
    <template v-else>
      <div class="card">
        <div class="forecast-bar">
          <div>
            <span class="bar-label">{{ $t('forecast.bar.variety') }}</span>
            <el-select v-model="varietyId" clearable :placeholder="$t('forecast.bar.allVarieties')" style="width:180px">
              <el-option v-for="v in varieties" :key="v.id" :value="v.id" :label="v.name" />
            </el-select>
          </div>
          <div v-if="isOwner" :class="{ 'target-hl': data.confidence === 'none' }">
            <span class="bar-label">{{ $t('forecast.bar.targetYield') }}</span>
            <el-input-number v-model="expectedYield" :min="0" :step="100" controls-position="right" style="width:140px" />
            <el-button size="small" @click="saveYield">{{ $t('forecast.bar.saveRecalc') }}</el-button>
          </div>
        </div>
        <div class="hint-text" style="margin-top:8px">
          <span class="badge" :class="basisBadge?.warn ? 'warn' : ''">{{ basisBadge?.text }}</span>
          {{ forecastNote }}
          <template v-if="data.market_price_per_kg"> · {{ $t('forecast.marketPrice', { p500: data.market_price_500g, perKg: data.market_price_per_kg, date: data.market_price_date }) }}</template>
        </div>
        <div v-if="data.confidence === 'none'" class="hint-text" style="margin-top:4px; color: var(--red)">
          {{ $t('forecast.warnNoSample') }}
        </div>
        <div v-else-if="data.samples && data.samples.length" class="hint-text" style="margin-top:4px">
          {{ $t('forecast.samples.label', { count: data.sample_count }) }}<template v-for="(s, idx) in data.samples" :key="s.batch_id">
            {{ idx ? $t('forecast.samples.sep') : '' }}{{ s.batch_name || $t('forecast.samples.unnamed') }} {{ s.weight_kg }} kg ≈ {{ s.yield_per_mu }} {{ $t('forecast.samples.yieldUnit') }}{{ s.status === 'closed' ? $t('forecast.samples.closed') : '' }}
          </template>
        </div>
      </div>

      <div class="stat-grid">
        <div class="stat"><div class="label">{{ $t('forecast.stat.totalYield') }}</div><div class="value">{{ data.expected_total_kg.toLocaleString() }} <small>kg</small></div><div class="foot">{{ forecastNote }}</div></div>
        <div class="stat"><div class="label">{{ $t('forecast.stat.harvested') }}</div><div class="value">{{ data.harvested_kg.toLocaleString() }} <small>kg</small></div><div class="foot">{{ $t('forecast.stat.yieldFoot', { yield: data.avg_yield_per_mu }) }}</div></div>
        <div class="stat"><div class="label">{{ $t('forecast.stat.remaining') }}</div><div class="value green">{{ data.remaining_kg.toLocaleString() }} <small>kg</small></div><div class="foot">{{ $t('forecast.stat.revenueFoot', { revenue: fmtMoney(totalRevenue) }) }}</div></div>
        <div class="stat"><div class="label">{{ $t('forecast.stat.avgPrice') }}</div><div class="value">{{ data.avg_price }} <small>{{ $t('forecast.stat.priceUnit') }}</small></div><div class="foot">{{ $t('forecast.stat.priceFoot', { basis: priceBasisText, date: data.first_harvest_date }) }}</div></div>
      </div>

      <div class="card">
        <h3>{{ $t('forecast.plan.title') }} <span class="hint">{{ $t('forecast.plan.hint', { area: data.area_mu, remaining: totalKg.toLocaleString() }) }}</span></h3>
        <div v-if="data.overproduced_kg > 0" class="over-alert">
          {{ $t('forecast.plan.overAlert', { kg: data.overproduced_kg.toLocaleString() }) }}
        </div>
        <div v-if="!weeks.length" class="empty">{{ data.overproduced_kg > 0 ? $t('forecast.plan.emptyOver') : $t('forecast.plan.emptyEnded') }}</div>
        <template v-else>
          <div class="week-bars">
            <div v-for="w in weeks" :key="w.start" class="week-bar">
              <span class="week-val" :class="{ peak: isPeak(w) }">{{ Math.round(+w.kg).toLocaleString() }}</span>
              <div class="week-fill" :class="{ peak: isPeak(w) }"
                   :style="{ height: Math.max(2, w.kg / weekMax * 100) + '%' }"
                   :title="$t('forecast.plan.weekTitle', { label: w.label, kg: (+w.kg).toLocaleString(), revenue: fmtMoney(w.revenue) })"></div>
              <span class="week-label">{{ w.label }}<b v-if="isPeak(w)" class="peak-tag">{{ $t('forecast.plan.peakTag') }}</b></span>
            </div>
          </div>
          <div class="hint-text" style="margin-top:6px">
            {{ $t('forecast.plan.totalPre') }} <b>{{ totalKg.toLocaleString() }}</b> kg · {{ $t('forecast.plan.revenuePre') }} <b>{{ fmtMoney(totalRevenue) }}</b> · {{ $t('forecast.plan.legend') }}
          </div>
          <div v-if="isMobile" class="m-card-list" style="margin-top:10px">
            <MobileCard v-for="row in weeks" :key="row.start" :title="row.label" :subtitle="(+row.kg).toLocaleString() + ' kg'">
              <template #badges>
                <span v-if="isPeak(row)" class="badge warn">{{ $t('forecast.plan.peakWeek') }}</span>
              </template>
              <dl>
                <div>
                  <dt>{{ $t('forecast.plan.table.share') }}</dt>
                  <dd>{{ kgShare(row) }}%</dd>
                </div>
                <div>
                  <dt>{{ $t('forecast.plan.table.revenue') }}</dt>
                  <dd><span class="money in">{{ fmtMoney(row.revenue) }}</span></dd>
                </div>
                <div class="m-card__wide">
                  <dt>{{ $t('forecast.plan.table.advice') }}</dt>
                  <dd>{{ +row.kg >= weekMax * 0.8 ? $t('forecast.plan.advice.peak') : +row.kg >= weekMax * 0.45 ? $t('forecast.plan.advice.busy') : $t('forecast.plan.advice.steady') }}</dd>
                </div>
              </dl>
            </MobileCard>
            <MobileCard :title="$t('forecast.plan.totalPre')" :subtitle="totalKg.toLocaleString() + ' kg'">
              <dl>
                <div class="m-card__wide">
                  <dt>{{ $t('forecast.plan.revenuePre') }}</dt>
                  <dd><span class="money in">{{ fmtMoney(totalRevenue) }}</span></dd>
                </div>
              </dl>
            </MobileCard>
          </div>
          <div v-else class="table-wrap" style="margin-top:10px">
            <el-table :data="weeks" size="small" show-summary :summary-method="planSummary">
              <el-table-column :label="$t('forecast.plan.table.week')" width="150">
                <template #default="{ row }">{{ row.label }}<span v-if="isPeak(row)" class="peak-tag-inline">{{ $t('forecast.plan.peakWeek') }}</span></template>
              </el-table-column>
              <el-table-column :label="$t('forecast.plan.table.yield')" width="130">
                <template #default="{ row }">{{ (+row.kg).toLocaleString() }}</template>
              </el-table-column>
              <el-table-column :label="$t('forecast.plan.table.share')" width="150">
                <template #default="{ row }">
                  <div class="share-line">
                    <div class="share-bar" :style="{ width: kgShare(row) * 0.8 + '%' }"></div>
                    <span>{{ kgShare(row) }}%</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column :label="$t('forecast.plan.table.revenue')" align="right">
                <template #default="{ row }"><span class="money in">{{ fmtMoney(row.revenue) }}</span></template>
              </el-table-column>
              <el-table-column :label="$t('forecast.plan.table.advice')" min-width="200">
                <template #default="{ row }">
                  {{ +row.kg >= weekMax * 0.8 ? $t('forecast.plan.advice.peak') : +row.kg >= weekMax * 0.45 ? $t('forecast.plan.advice.busy') : $t('forecast.plan.advice.steady') }}
                </template>
              </el-table-column>
            </el-table>
          </div>
        </template>
      </div>

      <div class="card">
        <h3>{{ $t('forecast.basis.title') }}</h3>
        <div class="hint-text">
          {{ $t('forecast.basis.formula') }}
          {{ $t('forecast.basis.calc', { basis: priceBasisText }) }}
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.week-bars { display: flex; align-items: flex-end; gap: 10px; height: 190px; padding-top: 10px; }
.week-bar { flex: 1; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 4px; }
.week-fill { width: 60%; background: var(--primary); border-radius: 5px 5px 0 0; min-height: 2px; }
.week-fill.peak { background: var(--primary-dark, #2f5d3a); }
.week-val { font-size: 10.5px; font-weight: 600; color: var(--text); white-space: nowrap; }
.week-val.peak { color: var(--primary-dark, #2f5d3a); }
.week-label { font-size: 10px; color: var(--muted); white-space: nowrap; display: flex; align-items: center; gap: 3px; }
.peak-tag, .peak-tag-inline {
  font-size: 9px; font-weight: 600; color: var(--red); background: var(--red-soft, #fef2f2);
  border-radius: 3px; padding: 0 4px; line-height: 1.5; white-space: nowrap;
}
.peak-tag-inline { margin-left: 6px; }
.share-line { display: flex; align-items: center; gap: 6px; }
.share-bar { height: 6px; background: var(--primary); border-radius: 3px; min-width: 2px; flex: none; }
.share-line span { font-size: 11px; color: var(--muted); }
.hint-text { font-size: 12px; color: var(--muted); line-height: 1.8; }
.forecast-bar { display: flex; justify-content: space-between; gap: 14px; flex-wrap: wrap; align-items: center; }
.bar-label { font-size: 12px; color: var(--muted); margin-right: 6px; }
.over-alert { font-size: 13px; color: var(--red); background: var(--red-soft); border-radius: 8px; padding: 8px 12px; margin-bottom: 10px; }
.target-hl { background: var(--red-soft, #fef2f2); border-radius: 8px; padding: 6px 10px; }
.stat .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.stat .value { font-size: 24px; font-weight: 700; }
.stat .value small { font-size: 13px; color: var(--muted); font-weight: 400; }
.stat .foot { font-size: 12px; color: var(--muted); margin-top: 4px; }
</style>
