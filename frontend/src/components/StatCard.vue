<script setup>
import { computed } from 'vue'
import { fmtMoney } from '../utils/fmt'

const props = defineProps({
  label: String,
  value: [Number, String],
  cls: String,
  foot: String,
  raw: Boolean
})

const display = computed(() => (props.raw ? props.value : fmtMoney(props.value)))
</script>

<template>
  <div class="stat">
    <div class="label">{{ label }}</div>
    <div class="value" :class="cls">{{ display }}</div>
    <div v-if="foot" class="foot">{{ foot }}</div>
  </div>
</template>
