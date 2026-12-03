<script setup>
/*
 * 通用折线 / 趋势图（手写 SVG，无图表库）
 *
 * 关键点：
 * - 每个序列可带自己的 y 值域（domain），也支持自动按数据 min/max 取值域；
 * - values 里的 null 视为「断档」，遇到就断开，不会把缺口连成一条直线；
 * - smooth 走 utils/charts 的单调三次插值（不会画出数据里不存在的峰谷），
 *   否则用 polyline 直连；
 * - 宽高、内边距、线宽、颜色全部由调用处传入，保持各页面原有视觉。
 */
import { computed } from 'vue'
import { smoothPath } from '../../utils/charts'
import { useIsMobile } from '../../utils/responsive'

const isMobile = useIsMobile()

const props = defineProps({
  width: { type: Number, default: 640 },
  height: { type: Number, default: 190 },
  // 内边距：{ l, r, t, b }
  padding: { type: Object, default: () => ({ l: 38, r: 14, t: 14, b: 26 }) },
  /*
   * series: [{
   *   values: (number|null)[],
   *   color: string,
   *   width?: number,
   *   opacity?: number,
   *   smooth?: boolean,
   *   dots?: boolean,
   *   domain?: [lo, hi],
   *   minSpan?: number,
   *   clamp?: boolean,
   * }]
   */
  series: { type: Array, required: true },
  xLabels: { type: Array, default: () => [] },
  xTickCount: { type: Number, default: 3 },
  // 轴标签字号；不传时自动按设备取（手机 13px，桌面 10px）
  axisFontSize: { type: [Number, String], default: null },
  // 是否画 x 刻度处的竖向参考线
  xGrid: Boolean,
  // 横向网格线位置（0=底部，1=顶部）
  gridFractions: { type: Array, default: () => [0, 0.5, 1] },
  // gridLabel(fraction, [lo, hi]) → 文本；不传则不画刻度文字
  gridLabel: { type: Function, default: null },
  // 额外的 y 轴标注：[{ value, text }]，按第一条序列的值域定位
  yMarks: { type: Array, default: () => [] },
  // x 轴文字距底边的距离
  xLabelOffset: { type: Number, default: 8 },
  // 刻度文字 / 网格线颜色：默认渲染与原图一致（#9ca3af / #eef0ef），
  // 同时暴露 CSS 变量，主题（如深色）可在不改组件的前提下覆盖
  axisColor: { type: String, default: 'var(--chart-axis, #9ca3af)' },
  gridColor: { type: String, default: 'var(--chart-grid, #eef0ef)' },
  xGridColor: { type: String, default: 'var(--chart-grid-soft, #f0f2f0)' }
})

const pad = computed(() => ({ l: 38, r: 14, t: 14, b: 26, ...props.padding }))
/*
 * 轴标签字号按「屏幕实际字号」折算。
 * viewBox 宽 640，在 390px 屏上被缩到约 0.55 倍，10px 实际只剩 5.5px。
 * 这里按 0.55 反推：手机要 13px 实际字号 → viewBox 内需 13/0.55 ≈ 24。
 * 用 (innerWidth / width) 动态算，横屏 / 平板也能保持可读。
 */
const axisFontSize = computed(() => {
  if (props.axisFontSize != null) return props.axisFontSize
  const view = props.width || 640
  const real = typeof window === 'undefined' ? view : window.innerWidth
  const scale = Math.min(1, real / view)
  if (!isMobile.value || scale >= 0.95) return 10
  // 目标：缩放后仍有 13px 实际字号
  return +Math.min(28, Math.max(10, Math.round(13 / scale))).toFixed(0)
})
const plotW = computed(() => props.width - pad.value.l - pad.value.r)
const plotH = computed(() => props.height - pad.value.t - pad.value.b)
const count = computed(() => Math.max(
  props.xLabels.length,
  ...props.series.map(s => (s.values || []).length)
))

function finiteValues(values) {
  return (values || [])
    .map(v => (v == null ? null : +v))
    .filter(v => v != null && Number.isFinite(v))
}

function resolveDomain(s) {
  if (Array.isArray(s.domain) && s.domain.length === 2) {
    return [+s.domain[0], +s.domain[1]]
  }
  const nums = finiteValues(s.values)
  if (!nums.length) return [0, 1]
  const lo = Math.min(...nums)
  let hi = Math.max(...nums)
  const minSpan = s.minSpan || 0
  if (hi - lo < minSpan) hi = lo + minSpan
  if (hi === lo) hi = lo + 1
  return [lo, hi]
}

function xAt(i) {
  if (count.value <= 1) return pad.value.l
  return pad.value.l + i * plotW.value / (count.value - 1)
}

function yAt(v, lo, hi) {
  const span = (hi - lo) || 1
  return pad.value.t + plotH.value - ((v - lo) / span) * plotH.value
}

/* 每条序列拆成若干连续段：null 处断开 */
const seriesLayout = computed(() => props.series.map(s => {
  const [lo, hi] = resolveDomain(s)
  const values = (s.values || []).map(v => {
    if (v == null) return null
    const n = +v
    if (!Number.isFinite(n)) return null
    return s.clamp ? Math.min(hi, Math.max(lo, n)) : n
  })
  const segments = []
  let current = []
  const dots = []
  values.forEach((v, i) => {
    if (v == null) {
      if (current.length) segments.push(current)
      current = []
      return
    }
    const p = { x: +xAt(i).toFixed(1), y: +yAt(v, lo, hi).toFixed(1) }
    current.push(p)
    dots.push(p)
  })
  if (current.length) segments.push(current)
  return {
    color: s.color,
    width: s.width == null ? 2 : s.width,
    opacity: s.opacity == null ? 1 : s.opacity,
    smooth: !!s.smooth,
    dots: !!s.dots,
    segments,
    paths: s.smooth ? segments.map(seg => smoothPath(seg)) : [],
    dotsPts: dots,
    lo,
    hi
  }
}))

const gridLines = computed(() => props.gridFractions.map(f => ({
  f,
  y: pad.value.t + plotH.value - f * plotH.value
})).filter(g => Number.isFinite(g.y)))

/* 网格刻度文字以第一条序列（主序列）的值域为准 */
const gridTexts = computed(() => {
  if (!props.gridLabel || !seriesLayout.value.length) return []
  const primary = seriesLayout.value[0]
  return gridLines.value.map(g => ({
    y: +g.y.toFixed(1),
    text: props.gridLabel(g.f, [primary.lo, primary.hi])
  })).filter(g => g.text != null && g.text !== '')
})

const yMarksLayout = computed(() => {
  if (!props.yMarks.length || !seriesLayout.value.length) return []
  const { lo, hi } = seriesLayout.value[0]
  return props.yMarks.map(m => ({
    text: m.text,
    y: +(yAt(+m.value, lo, hi) + 4).toFixed(1)
  })).filter(m => Number.isFinite(m.y))
})

const xTicks = computed(() => {
  if (count.value < 2) return []
  const wanted = Math.max(2, Math.min(props.xTickCount, count.value))
  const idx = [...new Set(Array.from({ length: wanted },
    (_, k) => Math.round(k * (count.value - 1) / (wanted - 1))
  ).filter(i => i >= 0 && i < count.value))]
  return idx.map((i, k) => ({
    i,
    x: +xAt(i).toFixed(1),
    anchor: k === 0 ? 'start' : (k === idx.length - 1 ? 'end' : 'middle'),
    text: props.xLabels[i] == null ? '' : String(props.xLabels[i])
  }))
})
</script>

<template>
  <svg :viewBox="`0 0 ${width} ${height}`" style="width:100%;height:auto;display:block">
    <!-- 横向网格 -->
    <line v-for="(g, gi) in gridLines" :key="'g' + gi"
          :x1="pad.l" :y1="g.y" :x2="width - pad.r" :y2="g.y" :stroke="gridColor" />
    <text v-for="(g, gi) in gridTexts" :key="'gt' + gi"
          :x="pad.l - 6" :y="g.y + 4" text-anchor="end" :font-size="axisFontSize" :fill="axisColor">{{ g.text }}</text>

    <!-- 纵向参考线 -->
    <line v-for="tk in (xGrid ? xTicks : [])" :key="'xg' + tk.i"
          :x1="tk.x" :y1="pad.t" :x2="tk.x" :y2="height - pad.b" :stroke="xGridColor" stroke-width="1" />

    <!-- 数据序列 -->
    <g v-for="(s, si) in seriesLayout" :key="'s' + si">
      <template v-if="s.smooth">
        <path v-for="(d, pi) in s.paths" :key="'p' + si + '-' + pi"
              :d="d" fill="none" :stroke="s.color" :stroke-width="s.width" :opacity="s.opacity"
              stroke-linejoin="round" stroke-linecap="round" />
      </template>
      <template v-else>
        <polyline v-for="(seg, pi) in s.segments" :key="'l' + si + '-' + pi"
                  :points="seg.map(p => p.x + ',' + p.y).join(' ')"
                  fill="none" :stroke="s.color" :stroke-width="s.width" :opacity="s.opacity" />
      </template>
      <template v-if="s.dots">
        <circle v-for="(p, pi) in s.dotsPts" :key="'d' + si + '-' + pi"
                :cx="p.x" :cy="p.y" r="2.5" :fill="s.color" />
      </template>
    </g>

    <!-- y 轴标注（如温区上下限） -->
    <text v-for="(m, mi) in yMarksLayout" :key="'ym' + mi"
          :x="pad.l - 6" :y="m.y" text-anchor="end" :font-size="axisFontSize" :fill="axisColor">{{ m.text }}</text>

    <!-- x 轴刻度文字 -->
    <text v-for="tk in xTicks" :key="'xt' + tk.i"
          :x="tk.x" :y="height - xLabelOffset" :text-anchor="tk.anchor"
          :font-size="axisFontSize" :fill="axisColor">{{ tk.text }}</text>
  </svg>
</template>
