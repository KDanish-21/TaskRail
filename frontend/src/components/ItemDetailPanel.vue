<template>
  <div class="fixed inset-0 z-40 flex justify-end">
    <div class="absolute inset-0 bg-gray-900/20" @click="$emit('close')" />

    <aside
      class="relative flex h-full w-full max-w-lg flex-col overflow-hidden bg-white shadow-2xl"
    >
      <header class="flex shrink-0 items-center gap-2 border-b border-gray-200 px-4 py-3">
        <span class="font-mono text-xs text-gray-400">{{ name }}</span>
        <span v-if="item?.logged_hours" class="text-xs tabular-nums text-gray-500">
          · {{ item.logged_hours }}h logged
        </span>
        <button
          class="ml-auto rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-700"
          aria-label="Close"
          @click="$emit('close')"
        >
          <svg class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
            <path d="M6.3 4.9 10 8.6l3.7-3.7a1 1 0 1 1 1.4 1.4L11.4 10l3.7 3.7a1 1 0 1 1-1.4 1.4L10 11.4l-3.7 3.7a1 1 0 1 1-1.4-1.4L8.6 10 4.9 6.3a1 1 0 0 1 1.4-1.4Z" />
          </svg>
        </button>
      </header>

      <p v-if="loading" class="p-6 text-sm text-gray-500">Loading…</p>

      <div v-else-if="item" class="min-h-0 flex-1 space-y-5 overflow-y-auto p-4">
        <textarea
          v-model="draft.title"
          rows="2"
          class="w-full resize-none rounded-md border-transparent px-2 py-1 text-base font-semibold text-gray-900 hover:border-gray-200 focus:border-gray-900 focus:ring-0"
          @blur="save({ title: draft.title })"
        />

        <div class="grid grid-cols-2 gap-3">
          <label class="block">
            <span class="mb-1 block text-xs font-medium text-gray-500">State</span>
            <select
              v-model="draft.state"
              class="h-8 w-full rounded-md border-gray-300 py-0 text-sm"
              @change="save({ state: draft.state })"
            >
              <option v-for="s in states" :key="s.name" :value="s.name">
                {{ s.state_name }}
              </option>
            </select>
          </label>

          <label class="block">
            <span class="mb-1 block text-xs font-medium text-gray-500">Priority</span>
            <select
              v-model="draft.priority"
              class="h-8 w-full rounded-md border-gray-300 py-0 text-sm"
              @change="save({ priority: draft.priority })"
            >
              <option v-for="p in meta.priorities || []" :key="p" :value="p">{{ p }}</option>
            </select>
          </label>

          <label class="block">
            <span class="mb-1 block text-xs font-medium text-gray-500">Type</span>
            <select
              v-model="draft.item_type"
              class="h-8 w-full rounded-md border-gray-300 py-0 text-sm"
              @change="save({ item_type: draft.item_type })"
            >
              <option value="">—</option>
              <option v-for="t in meta.item_types || []" :key="t.name" :value="t.name">
                {{ t.type_name }}
              </option>
            </select>
          </label>

          <label class="block">
            <span class="mb-1 block text-xs font-medium text-gray-500">Target date</span>
            <input
              v-model="draft.target_date"
              type="date"
              class="h-8 w-full rounded-md border-gray-300 py-0 text-sm"
              @change="save({ target_date: draft.target_date })"
            />
          </label>
        </div>

        <div>
          <span class="mb-1.5 block text-xs font-medium text-gray-500">Assignees</span>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="m in meta.members || []"
              :key="m.name"
              class="rounded-full border px-2.5 py-1 text-xs font-medium transition-colors"
              :class="
                assignees.includes(m.name)
                  ? 'border-gray-900 bg-gray-900 text-white'
                  : 'border-gray-300 bg-white text-gray-600 hover:bg-gray-50'
              "
              @click="toggleAssignee(m.name)"
            >
              {{ m.full_name || m.name }}
            </button>
          </div>
          <p v-if="!(meta.members || []).length" class="text-xs text-gray-400">
            No members on this project yet.
          </p>
        </div>

        <label class="block">
          <span class="mb-1 block text-xs font-medium text-gray-500">Description</span>
          <textarea
            v-model="draft.description"
            rows="5"
            class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
            @blur="save({ description: draft.description })"
          />
        </label>

        <div class="rounded-lg border border-gray-200 p-3">
          <h3 class="text-xs font-semibold uppercase tracking-wide text-gray-500">
            Log hours
          </h3>
          <form class="mt-2 flex items-end gap-2" @submit.prevent="submitHours">
            <label class="block">
              <span class="mb-1 block text-[11px] text-gray-500">Hours</span>
              <input
                v-model="hoursForm.hours"
                type="number"
                step="0.25"
                min="0.25"
                required
                class="h-8 w-20 rounded-md border-gray-300 py-0 text-sm"
              />
            </label>
            <label class="block">
              <span class="mb-1 block text-[11px] text-gray-500">Date</span>
              <input
                v-model="hoursForm.log_date"
                type="date"
                class="h-8 rounded-md border-gray-300 py-0 text-sm"
              />
            </label>
            <label class="block flex-1">
              <span class="mb-1 block text-[11px] text-gray-500">Note</span>
              <input
                v-model="hoursForm.description"
                type="text"
                class="h-8 w-full rounded-md border-gray-300 py-0 text-sm"
              />
            </label>
            <Button variant="solid" :loading="loggingHours" type="submit">Log</Button>
          </form>

          <ul v-if="logs.length" class="mt-3 divide-y divide-gray-100 border-t border-gray-100">
            <li
              v-for="log in logs"
              :key="log.name"
              class="flex items-baseline gap-2 py-1.5 text-xs"
            >
              <span class="w-12 shrink-0 font-medium tabular-nums text-gray-900">
                {{ log.hours }}h
              </span>
              <span class="w-20 shrink-0 tabular-nums text-gray-500">{{ log.log_date }}</span>
              <span class="truncate text-gray-600">{{ log.description || '—' }}</span>
            </li>
          </ul>
        </div>
      </div>

      <p v-if="error" class="shrink-0 border-t border-red-100 bg-red-50 px-4 py-2 text-xs text-red-700">
        {{ error }}
      </p>
    </aside>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { Button, toast } from 'frappe-ui'
import { errorMessage, getItem, getWorkLogs, logHours, setAssignees, updateItem } from '@/api'

const props = defineProps({
  name: { type: String, required: true },
  states: { type: Array, default: () => [] },
  meta: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['close', 'changed'])

const item = ref(null)
const logs = ref([])
const assignees = ref([])
const loading = ref(true)
const loggingHours = ref(false)
const error = ref('')
const draft = reactive({})
const hoursForm = reactive({
  hours: '',
  log_date: new Date().toISOString().slice(0, 10),
  description: '',
})

onMounted(load)

async function load() {
  loading.value = true
  try {
    const [data, workLogs] = await Promise.all([getItem(props.name), getWorkLogs(props.name)])
    item.value = data
    logs.value = workLogs
    assignees.value = data.assignees || []
    Object.assign(draft, {
      title: data.title,
      state: data.state,
      priority: data.priority || 'None',
      item_type: data.item_type || '',
      target_date: data.target_date || '',
      description: data.description || '',
    })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}

/** Only sends fields that actually changed, so a blur with no edit is silent. */
async function save(changes) {
  const dirty = Object.fromEntries(
    Object.entries(changes).filter(([key, value]) => (item.value?.[key] ?? '') !== value),
  )
  if (!Object.keys(dirty).length) return

  error.value = ''
  try {
    item.value = await updateItem(props.name, dirty)
    emit('changed')
  } catch (e) {
    error.value = errorMessage(e)
    await load()
  }
}

async function toggleAssignee(user) {
  const next = assignees.value.includes(user)
    ? assignees.value.filter((u) => u !== user)
    : [...assignees.value, user]
  const previous = assignees.value
  assignees.value = next
  try {
    await setAssignees(props.name, next)
    emit('changed')
  } catch (e) {
    assignees.value = previous
    error.value = errorMessage(e)
  }
}

async function submitHours() {
  loggingHours.value = true
  error.value = ''
  try {
    const result = await logHours({
      work_item: props.name,
      hours: Number(hoursForm.hours),
      log_date: hoursForm.log_date,
      description: hoursForm.description,
    })
    if (item.value) item.value.logged_hours = result.logged_hours
    hoursForm.hours = ''
    hoursForm.description = ''
    logs.value = await getWorkLogs(props.name)
    toast.success(`Logged ${result.hours}h`)
    emit('changed')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loggingHours.value = false
  }
}
</script>
