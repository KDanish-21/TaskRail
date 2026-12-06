<template>
  <div class="fixed inset-0 z-50 flex items-start justify-center p-4 pt-28">
    <div class="absolute inset-0 bg-gray-900/25" @click="$emit('close')" />

    <form
      class="relative w-full max-w-md space-y-4 rounded-xl bg-white p-5 shadow-2xl"
      @submit.prevent="submit"
    >
      <h2 class="text-base font-semibold text-gray-900">New project</h2>

      <label class="block">
        <span class="mb-1 block text-xs font-medium text-gray-500">Name</span>
        <input
          ref="nameInput"
          v-model="form.project_name"
          required
          placeholder="Website Revamp"
          class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
          @input="suggestKey"
        />
      </label>

      <label class="block">
        <span class="mb-1 block text-xs font-medium text-gray-500">Key</span>
        <input
          v-model="form.project_key"
          required
          maxlength="10"
          placeholder="WEB"
          class="w-full rounded-md border-gray-300 font-mono text-sm uppercase focus:border-gray-900 focus:ring-0"
          @input="keyEdited = true"
        />
        <span class="mt-1 block text-[11px] text-gray-400">
          Letters and numbers only. Items are numbered from it, as in
          {{ (form.project_key || 'WEB').toUpperCase() }}-1. It becomes the project's permanent ID.
        </span>
      </label>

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
import { createProject, errorMessage } from '@/api'

const emit = defineEmits(['close', 'created'])

const nameInput = ref(null)
const saving = ref(false)
const error = ref('')
const keyEdited = ref(false)
const form = reactive({ project_name: '', project_key: '', description: '' })

onMounted(() => nameInput.value?.focus())

/** Initials of the first words, until the user types a key themselves. */
function suggestKey() {
  if (keyEdited.value) return
  form.project_key = form.project_name
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => word[0])
    .join('')
    .replace(/[^a-zA-Z0-9]/g, '')
    .toUpperCase()
    .slice(0, 4)
}

async function submit() {
  saving.value = true
  error.value = ''
  try {
    emit('created', await createProject({ ...form, project_key: form.project_key.toUpperCase() }))
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}
</script>
