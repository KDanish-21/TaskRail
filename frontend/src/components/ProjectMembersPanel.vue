<template>
  <div class="fixed inset-0 z-50 flex items-start justify-center p-4 pt-24">
    <div class="absolute inset-0 bg-gray-900/25" @click="$emit('close')" />

    <div class="relative flex w-full max-w-lg flex-col rounded-xl bg-white p-5 shadow-2xl">
      <div class="flex items-start justify-between">
        <div>
          <h2 class="text-base font-semibold text-gray-900">Project members</h2>
          <p class="mt-0.5 text-xs text-gray-500">
            Only members can open this project or be assigned its work.
          </p>
        </div>
        <Button variant="ghost" @click="$emit('close')">Close</Button>
      </div>

      <div class="relative mt-4">
        <input
          ref="searchInput"
          v-model="query"
          placeholder="Search people to add…"
          class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
          @input="onSearch"
          @focus="onSearch"
        />

        <ul
          v-if="candidates.length"
          class="absolute inset-x-0 top-full z-10 mt-1 max-h-56 overflow-y-auto rounded-md border border-gray-200 bg-white py-1 shadow-lg"
        >
          <li v-for="user in candidates" :key="user.name">
            <button
              type="button"
              class="flex w-full items-center gap-2 px-3 py-1.5 text-left text-sm hover:bg-gray-50"
              :disabled="busy"
              @click="add(user)"
            >
              <span class="truncate font-medium text-gray-800">{{ user.full_name || user.name }}</span>
              <span class="ml-auto shrink-0 truncate text-xs text-gray-400">{{ user.name }}</span>
            </button>
          </li>
        </ul>
        <p v-else-if="query && searched && !searching" class="mt-1 text-xs text-gray-400">
          Nobody matching “{{ query }}” who is not already a member.
        </p>
      </div>

      <p v-if="error" class="mt-3 rounded-md bg-red-50 px-3 py-2 text-xs text-red-700">
        {{ error }}
      </p>
      <p v-if="notice" class="mt-3 rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-800">
        {{ notice }}
      </p>

      <ul class="mt-4 max-h-72 divide-y divide-gray-100 overflow-y-auto">
        <li v-for="m in members" :key="m.user" class="flex items-center gap-3 py-2">
          <span
            class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-gray-100 text-[11px] font-semibold text-gray-600"
          >
            {{ initials(m.full_name || m.user) }}
          </span>
          <div class="min-w-0">
            <p class="truncate text-sm font-medium text-gray-800">{{ m.full_name || m.user }}</p>
            <p class="truncate text-xs text-gray-400">{{ m.user }}</p>
          </div>
          <span
            v-if="m.role === 'Lead'"
            class="ml-auto shrink-0 rounded bg-gray-100 px-1.5 py-0.5 text-[11px] font-medium text-gray-600"
          >
            Lead
          </span>
          <Button
            v-else
            class="ml-auto shrink-0"
            variant="ghost"
            theme="red"
            :disabled="busy"
            @click="remove(m)"
          >
            Remove
          </Button>
        </li>
      </ul>

      <p v-if="!members.length && !loading" class="py-4 text-center text-sm text-gray-400">
        No members yet.
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { Button } from 'frappe-ui'
import { addMember, errorMessage, getMembers, removeMember, searchUsers } from '@/api'

const props = defineProps({ project: { type: String, required: true } })
const emit = defineEmits(['close', 'changed'])

const searchInput = ref(null)
const members = ref([])
const candidates = ref([])
const query = ref('')
const loading = ref(true)
const searching = ref(false)
const searched = ref(false)
const busy = ref(false)
const error = ref('')
const notice = ref('')

let searchTimer = null

onMounted(async () => {
  searchInput.value?.focus()
  try {
    members.value = await getMembers(props.project)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
})

/** Debounced: typing a name should not be one request per keystroke. */
function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(runSearch, 200)
}

async function runSearch() {
  searching.value = true
  try {
    candidates.value = await searchUsers(props.project, query.value)
    error.value = ''
  } catch (e) {
    candidates.value = []
    error.value = errorMessage(e)
  } finally {
    searching.value = false
    searched.value = true
  }
}

async function add(user) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const result = await addMember(props.project, user.name)
    members.value = result.members
    query.value = ''
    candidates.value = []
    emit('changed', result)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

async function remove(member) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const result = await removeMember(props.project, member.user)
    members.value = result.members
    // Removing somebody also drops their assignments, which is not obvious
    // from the button, so say it rather than let them find out on the board.
    if (result.unassigned) {
      notice.value = `${member.full_name || member.user} was unassigned from ${
        result.unassigned
      } item${result.unassigned === 1 ? '' : 's'}.`
    }
    emit('changed', result)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

function initials(name) {
  return name
    .split(/[\s@.]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join('')
}
</script>
