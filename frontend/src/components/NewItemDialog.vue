<template>
  <div class="fixed inset-0 z-50 flex items-start justify-center p-4 pt-24">
    <div class="absolute inset-0 bg-gray-900/25" @click="$emit('close')" />

    <form
      class="relative w-full max-w-lg space-y-4 rounded-xl bg-white p-5 shadow-2xl"
      @submit.prevent="submit"
    >
      <h2 class="text-base font-semibold text-gray-900">New work item</h2>

      <label class="block">
        <span class="mb-1 block text-xs font-medium text-gray-500">Title</span>
        <input
          ref="titleInput"
          v-model="form.title"
          required
          placeholder="What needs doing?"
          class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
        />
      </label>

      <div class="grid grid-cols-3 gap-3">
        <label class="block">
          <span class="mb-1 block text-xs font-medium text-gray-500">State</span>
          <select v-model="form.state" class="h-8 w-full rounded-md border-gray-300 py-0 text-sm">
            <option v-for="s in states" :key="s.name" :value="s.name">{{ s.state_name }}</option>
          </select>
        </label>
        <label class="block">
          <span class="mb-1 block text-xs font-medium text-gray-500">Type</span>
          <select v-model="form.item_type" class="h-8 w-full rounded-md border-gray-300 py-0 text-sm">
            <option value="">—</option>
            <option v-for="t in meta.item_types || []" :key="t.name" :value="t.name">
              {{ t.type_name }}
            </option>
          </select>
        </label>
        <label class="block">
          <span class="mb-1 block text-xs font-medium text-gray-500">Priority</span>
          <select v-model="form.priority" class="h-8 w-full rounded-md border-gray-300 py-0 text-sm">
            <option v-for="p in meta.priorities || []" :key="p" :value="p">{{ p }}</option>
          </select>
        </label>
      </div>

      <div>
        <span class="mb-1.5 block text-xs font-medium text-gray-500">Assign to</span>
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="m in meta.members || []"
            :key="m.name"
            type="button"
            class="rounded-full border px-2.5 py-1 text-xs font-medium transition-colors"
            :class="
              form.assignees.includes(m.name)
                ? 'border-gray-900 bg-gray-900 text-white'
                : 'border-gray-300 bg-white text-gray-600 hover:bg-gray-50'
            "
            @click="toggle(m.name)"
          >
            {{ m.full_name || m.name }}
          </button>
        </div>
      </div>

      <label class="block">
        <span class="mb-1 block text-xs font-medium text-gray-500">Description</span>
        <textarea
          v-model="form.description"
          rows="3"
          class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
        />
      </label>

      <p v-if="error" class="rounded-md bg-red-50 px-3 py-2 text-xs text-red-700">{{ error }}</p>

      <div class="flex justify-end gap-2 pt-1">
        <Button variant="subtle" type="button" @click="$emit('close')">Cancel</Button>
        <Button variant="solid" type="submit" :loading="saving">Create</Button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { Button } from 'frappe-ui'
import { createItem, errorMessage } from '@/api'

const props = defineProps({
  project: { type: String, required: true },
  states: { type: Array, default: () => [] },
  meta: { type: Object, default: () => ({}) },
  initialState: String,
})
const emit = defineEmits(['close', 'created'])

const titleInput = ref(null)
const saving = ref(false)
const error = ref('')
const form = reactive({
  title: '',
  state: props.initialState || props.states.find((s) => s.is_default)?.name || '',
  item_type: props.meta.item_types?.find((t) => t.is_default)?.name || '',
  priority: 'Medium',
  description: '',
  assignees: [],
})

onMounted(() => titleInput.value?.focus())

function toggle(user) {
  const index = form.assignees.indexOf(user)
  if (index === -1) form.assignees.push(user)
  else form.assignees.splice(index, 1)
}

async function submit() {
  saving.value = true
  error.value = ''
  try {
    const created = await createItem({ project: props.project, ...form })
    emit('created', created)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}
</script>
