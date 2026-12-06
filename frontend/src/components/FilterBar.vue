<template>
  <div class="flex flex-wrap items-center gap-2">
    <div class="relative">
      <input
        :value="filters.title || ''"
        type="search"
        placeholder="Search titles…"
        class="h-8 w-48 rounded-md border-gray-300 pl-8 text-sm placeholder:text-gray-400 focus:border-gray-900 focus:ring-0"
        @input="onSearch($event.target.value)"
      />
      <svg
        class="pointer-events-none absolute left-2.5 top-2 h-4 w-4 text-gray-400"
        viewBox="0 0 20 20"
        fill="currentColor"
        aria-hidden="true"
      >
        <path
          fill-rule="evenodd"
          d="M9 3.5a5.5 5.5 0 1 0 3.3 9.9l3.15 3.15a1 1 0 0 0 1.4-1.4l-3.15-3.15A5.5 5.5 0 0 0 9 3.5Zm-3.5 5.5a3.5 3.5 0 1 1 7 0 3.5 3.5 0 0 1-7 0Z"
          clip-rule="evenodd"
        />
      </svg>
    </div>

    <button
      class="h-8 rounded-md border px-2.5 text-sm font-medium transition-colors"
      :class="
        isMine
          ? 'border-gray-900 bg-gray-900 text-white'
          : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'
      "
      @click="toggleMine"
    >
      My tickets
    </button>

    <select :value="filters.assignee || ''" class="h-8 rounded-md border-gray-300 py-0 pl-2.5 pr-8 text-sm" @change="set('assignee', $event.target.value)">
      <option value="">Any assignee</option>
      <option v-for="m in meta.members || []" :key="m.name" :value="m.name">
        {{ m.full_name || m.name }}
      </option>
    </select>

    <select :value="filters.priority || ''" class="h-8 rounded-md border-gray-300 py-0 pl-2.5 pr-8 text-sm" @change="set('priority', $event.target.value)">
      <option value="">Any priority</option>
      <option v-for="p in meta.priorities || []" :key="p" :value="p">{{ p }}</option>
    </select>

    <select :value="filters.item_type || ''" class="h-8 rounded-md border-gray-300 py-0 pl-2.5 pr-8 text-sm" @change="set('item_type', $event.target.value)">
      <option value="">Any type</option>
      <option v-for="t in meta.item_types || []" :key="t.name" :value="t.name">
        {{ t.type_name }}
      </option>
    </select>

    <select
      v-if="(meta.labels || []).length"
      :value="filters.label || ''"
      class="h-8 rounded-md border-gray-300 py-0 pl-2.5 pr-8 text-sm"
      @change="set('label', $event.target.value)"
    >
      <option value="">Any label</option>
      <option v-for="l in meta.labels" :key="l.name" :value="l.name">
        {{ l.label_name }}
      </option>
    </select>

    <button
      v-if="activeCount"
      class="h-8 rounded-md px-2 text-sm font-medium text-gray-500 hover:text-gray-900"
      @click="$emit('update:filters', {})"
    >
      Clear ({{ activeCount }})
    </button>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  filters: { type: Object, default: () => ({}) },
  meta: { type: Object, default: () => ({}) },
  currentUser: String,
})
const emit = defineEmits(['update:filters'])

const isMine = computed(() => props.filters.assignee === props.currentUser)
const activeCount = computed(() => Object.values(props.filters).filter(Boolean).length)

function set(key, value) {
  const next = { ...props.filters }
  if (value) next[key] = value
  else delete next[key]
  emit('update:filters', next)
}

function toggleMine() {
  set('assignee', isMine.value ? '' : props.currentUser)
}

let timer
function onSearch(value) {
  clearTimeout(timer)
  timer = setTimeout(() => set('title', value), 250)
}
</script>
