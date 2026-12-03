<script setup>
/*
 * 通用环形图（手写 SVG，无图表库）
 * - 尺寸 / 半径 / 环宽 / 轨道色由调用处传入，保持页面原有视觉；
 * - 中心文字通过 centerTexts 传入（文案在调用处走 i18n，组件只负责绘制）；
 * - 单段 ≥ 360° 时按 359.9° 画，与旧 arcSeg 行为一致。
 */
import { computed } from 'vue'
import { arcPath } from '../../utils/charts'

const props = defineProps({
  data: { type: Array, default: () => [] }, // [{ value, color }]
  size: { type: Number, default: 180 },
  radius: { type: Number, default: 66 },
  thickness: { type: Number, default: 30 },
  trackColor: { type: String, default: '#eef0ef' },
  // [{ text, y, size?, weight?, color? }]
  centerTexts: { type: Array, default: () => [] }
})

const cx = computed(() => props.size / 2)
const cy = computed(() => props.size / 2)
const total = computed(() => props.data.reduce((s, d) => s + (+d.value || 0), 0))
const arcs = computed(() => {
  if (total.value <= 0) return []
  let a0 = 0
  return props.data.map(d => {
    const a1 = a0 + (+d.value || 0) / total.value * 360
    const path = arcPath(cx.value, cy.value, props.radius, a0, a1)
    a0 = a1
    return { path, color: d.color }
  })
})
</script>

<template>
  <svg :width="size" :height="size" :viewBox="`0 0 ${size} ${size}`">
    <circle :cx="cx" :cy="cy" :r="radius" fill="none" :stroke="trackColor" :stroke-width="thickness" />
    <path v-for="(a, ai) in arcs" :key="ai" :d="a.path" fill="none"
          :stroke="a.color" :stroke-width="thickness" stroke-linecap="butt" />
    <text v-for="(t, ti) in centerTexts" :key="'t' + ti"
          :x="cx" :y="t.y" text-anchor="middle"
          :font-size="t.size == null ? 12 : t.size"
          :font-weight="t.weight == null ? 400 : t.weight"
          :fill="t.color == null ? '#6b7280' : t.color">{{ t.text }}</text>
  </svg>
</template>
