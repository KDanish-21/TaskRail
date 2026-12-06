<template>
  <div class="h-full overflow-y-auto">
    <div class="mx-auto max-w-3xl p-6">
      <header class="mb-4 flex items-baseline gap-3">
        <h1 class="text-lg font-semibold text-gray-900">My tickets</h1>
        <span class="text-xs text-gray-400">
          {{ items.length }} assigned to you across every project
        </span>
      </header>

      <p v-if="loading" class="text-sm text-gray-500">Loading…</p>
      <p v-else-if="error" class="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
        {{ error }}
      </p>

      <div v-else-if="!items.length" class="rounded-xl border border-dashed border-gray-300 p-10 text-center">
        <p class="text-sm font-medium text-gray-700">Nothing is assigned to you.</p>
        <p class="mt-1 text-xs text-gray-500">
          Pick a project above to open its board.
        </p>
      </div>

      <ul v-else class="space-y-4">
        <li v-for="group in grouped" :key="group.project">
          <h2 class="mb-1.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
            {{ projectTitle(group.project) }}
            <span class="font-mono text-[11px] normal-case text-gray-400">{{ group.project }}</span>
          </h2>
          <ul class="divide-y divide-gray-100 overflow-hidden rounded-lg border border-gray-200 bg-white">
            <li v-for="item in group.items" :key="item.name">
              <router-link
                :to="{ name: 'Board', params: { project: item.project }, query: { item: item.name } }"
                class="flex items-center gap-3 px-3 py-2.5 transition-colors hover:bg-gray-50"
              >
                <span class="w-20 shrink-0 font-mono text-[11px] text-gray-400">{{ item.name }}</span>
                <span class="min-w-0 flex-1 truncate text-sm text-gray-900">{{ item.title }}</span>
                <PriorityBadge :priority="item.priority" />
                <span class="shrink-0 rounded bg-gray-100 px-1.5 py-0.5 text-[11px] text-gray-600">
                  {{ stateName(item.state) }}
                </span>
                <span v-if="item.logged_hours" class="w-14 shrink-0 text-right text-[11px] tabular-nums text-gray-500">
                  {{ item.logged_hours }}h
                </span>
              </router-link>
            </li>
          </ul>
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import { errorMessage, getMyItems } from '@/api'
import { loadSession, projects } from '@/store'

const items = ref([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    await loadSession()
    items.value = await getMyItems()
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
})

const grouped = computed(() => {
  const map = new Map()
  for (const item of items.value) {
    if (!map.has(item.project)) map.set(item.project, [])
    map.get(item.project).push(item)
  }
  return [...map.entries()].map(([project, list]) => ({ project, items: list }))
})

function projectTitle(key) {
  return projects.value.find((p) => p.name === key)?.project_name || key
}

/** States are named `<PROJECT>-<state>`; only the state reads usefully here. */
function stateName(name) {
  return (name || '').replace(/^[^-]+-/, '')
}
</script>
