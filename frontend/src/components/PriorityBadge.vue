<template>
  <span
    v-if="priority && priority !== 'None'"
    class="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-medium"
    :class="styles"
  >
    <span class="h-1.5 w-1.5 rounded-full" :class="dot" />
    {{ priority }}
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ priority: String })

const MAP = {
  Urgent: ['bg-red-50 text-red-700', 'bg-red-500'],
  High: ['bg-orange-50 text-orange-700', 'bg-orange-500'],
  Medium: ['bg-amber-50 text-amber-700', 'bg-amber-500'],
  Low: ['bg-slate-100 text-slate-600', 'bg-slate-400'],
}

const styles = computed(() => (MAP[props.priority] || MAP.Low)[0])
const dot = computed(() => (MAP[props.priority] || MAP.Low)[1])
</script>
