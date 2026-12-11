<template>
  <div class="fixed inset-0 z-[60] flex items-center justify-center bg-gray-900/40 p-4">
    <div class="w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-2xl">
      <!-- Progress -->
      <div class="h-1 w-full bg-gray-100">
        <div
          class="h-full bg-gray-900 transition-all duration-300"
          :style="{ width: `${((index + 1) / STEPS.length) * 100}%` }"
        />
      </div>

      <div class="px-7 pb-6 pt-6">
        <p class="text-[11px] font-semibold uppercase tracking-wide text-gray-400">
          Step {{ index + 1 }} of {{ STEPS.length }}
        </p>
        <h2 class="mt-1 text-xl font-semibold tracking-tight text-gray-900">
          {{ STEPS[index].title }}
        </h2>
        <p class="mt-1 text-sm text-gray-500">{{ STEPS[index].blurb }}</p>

        <!-- 1. Project -->
        <form v-if="index === 0" class="mt-5 space-y-4" @submit.prevent="next">
          <label class="block">
            <span class="mb-1 block text-xs font-medium text-gray-500">Project name</span>
            <input
              ref="firstField"
              v-model="project.project_name"
              required
              placeholder="Website Revamp"
              class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
              @input="suggestKey"
            />
          </label>
          <label class="block">
            <span class="mb-1 block text-xs font-medium text-gray-500">Key</span>
            <input
              v-model="project.project_key"
              required
              maxlength="10"
              placeholder="WEB"
              class="w-full rounded-md border-gray-300 font-mono text-sm uppercase focus:border-gray-900 focus:ring-0"
              @input="keyEdited = true"
            />
            <span class="mt-1 block text-[11px] text-gray-400">
              Items are numbered from it, as in
              {{ (project.project_key || 'WEB').toUpperCase() }}-1. It becomes the project's
              permanent ID, so it cannot be changed later.
            </span>
          </label>
        </form>

        <!-- 2. Team -->
        <div v-else-if="index === 1" class="mt-5">
          <div class="relative">
            <input
              ref="firstField"
              v-model="query"
              placeholder="Search people by name…"
              class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
              @input="onSearch"
              @focus="onSearch"
            />
            <ul
              v-if="candidates.length"
              class="absolute inset-x-0 top-full z-10 mt-1 max-h-48 overflow-y-auto rounded-md border border-gray-200 bg-white py-1 shadow-lg"
            >
              <li v-for="user in candidates" :key="user.name">
                <button
                  type="button"
                  class="flex w-full items-center gap-2 px-3 py-1.5 text-left text-sm hover:bg-gray-50"
                  :disabled="busy"
                  @click="invite(user)"
                >
                  <span class="truncate font-medium text-gray-800">
                    {{ user.full_name || user.name }}
                  </span>
                  <span class="ml-auto shrink-0 text-xs text-gray-400">{{ user.name }}</span>
                </button>
              </li>
            </ul>
          </div>

          <ul class="mt-3 flex flex-wrap gap-1.5">
            <li
              v-for="m in team"
              :key="m.user"
              class="flex items-center gap-1.5 rounded-full bg-gray-100 py-1 pl-2.5 pr-2 text-xs font-medium text-gray-700"
            >
              {{ m.full_name || m.user }}
              <span v-if="m.role === 'Lead'" class="text-[10px] text-gray-400">lead</span>
            </li>
          </ul>
          <p class="mt-3 text-[11px] text-gray-400">
            Nobody else needs to be here — you can add people any time from the board.
          </p>
        </div>

        <!-- 3. Items -->
        <div v-else-if="index === 2" class="mt-5 space-y-2">
          <input
            v-for="(_, i) in titles"
            :key="i"
            ref="itemFields"
            v-model="titles[i]"
            :placeholder="PLACEHOLDERS[i] || 'Another thing to do…'"
            class="w-full rounded-md border-gray-300 text-sm focus:border-gray-900 focus:ring-0"
            @keydown.enter.prevent="addRow"
          />
          <button
            type="button"
            class="text-xs font-medium text-gray-500 hover:text-gray-900"
            @click="addRow"
          >
            + Add another
          </button>
        </div>

        <!-- 4. Assign -->
        <div v-else class="mt-5">
          <ul v-if="created.length" class="space-y-2">
            <li
              v-for="item in created"
              :key="item.name"
              class="rounded-lg border border-gray-200 px-3 py-2.5"
            >
              <p class="truncate text-sm font-medium text-gray-800">{{ item.title }}</p>
              <div class="mt-2 flex flex-wrap gap-1.5">
                <button
                  v-for="m in team"
                  :key="m.user"
                  type="button"
                  class="rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors"
                  :class="
                    assignments[item.name]?.includes(m.user)
                      ? 'border-gray-900 bg-gray-900 text-white'
                      : 'border-gray-300 text-gray-600 hover:border-gray-400'
                  "
                  @click="toggleAssignee(item.name, m.user)"
                >
                  {{ (m.full_name || m.user).split(' ')[0] }}
                </button>
              </div>
            </li>
          </ul>
          <p v-else class="rounded-lg border border-dashed border-gray-300 p-6 text-center text-sm text-gray-400">
            No items were created, so there is nothing to assign yet.
          </p>
        </div>

        <p v-if="error" class="mt-4 rounded-md bg-red-50 px-3 py-2 text-xs text-red-700">
          {{ error }}
        </p>

        <div class="mt-6 flex items-center gap-2">
          <button
            type="button"
            class="text-xs text-gray-400 underline-offset-2 hover:text-gray-600 hover:underline"
            @click="$emit('skip')"
          >
            Skip setup
          </button>
          <div class="ml-auto flex gap-2">
            <Button v-if="index > 0" variant="subtle" :disabled="busy" @click="index -= 1">
              Back
            </Button>
            <Button variant="solid" :loading="busy" @click="next">
              {{ index === STEPS.length - 1 ? 'Open the board' : 'Continue' }}
            </Button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onMounted, reactive, ref } from 'vue'
import { Button } from 'frappe-ui'
import {
  addMember,
  createItem,
  createProject,
  errorMessage,
  searchUsers,
  setAssignees,
} from '@/api'

const emit = defineEmits(['skip', 'done'])

const STEPS = [
  {
    title: 'Create your first project',
    blurb: 'A project holds its own work items, members and board.',
  },
  {
    title: 'Invite your team',
    blurb: 'Members can open this project and be assigned its work. Nobody else can.',
  },
  { title: 'Add your first items', blurb: 'These become the cards on your board.' },
  { title: 'Assign the work', blurb: 'Assigned items show up under My tickets.' },
]

const PLACEHOLDERS = ['Set up the staging site', 'Draft the new homepage', 'Agree the launch date']

const index = ref(0)
const busy = ref(false)
const error = ref('')
const firstField = ref(null)
const itemFields = ref(null)

const project = reactive({ project_name: '', project_key: '' })
const keyEdited = ref(false)
const createdProject = ref(null)

const query = ref('')
const candidates = ref([])
const team = ref([])

const titles = ref(['', '', ''])
const created = ref([])
const assignments = reactive({})

let searchTimer = null

onMounted(() => firstField.value?.focus())

/** Initials of the first words, until the user types a key themselves. */
function suggestKey() {
  if (keyEdited.value) return
  project.project_key = project.project_name
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => word[0])
    .join('')
    .replace(/[^a-zA-Z0-9]/g, '')
    .toUpperCase()
    .slice(0, 4)
}

function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(async () => {
    try {
      candidates.value = await searchUsers(createdProject.value.name, query.value)
    } catch (e) {
      candidates.value = []
      error.value = errorMessage(e)
    }
  }, 200)
}

async function invite(user) {
  busy.value = true
  error.value = ''
  try {
    team.value = (await addMember(createdProject.value.name, user.name)).members
    query.value = ''
    candidates.value = []
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

function addRow() {
  titles.value.push('')
  nextTick(() => itemFields.value?.at(-1)?.focus())
}

function toggleAssignee(item, user) {
  const current = assignments[item] || []
  assignments[item] = current.includes(user)
    ? current.filter((u) => u !== user)
    : [...current, user]
}

/**
 * Each step commits its own work before advancing, rather than batching
 * everything at the end: a user who skips at step 3 keeps the project and the
 * team they already set up.
 */
async function next() {
  busy.value = true
  error.value = ''
  try {
    if (index.value === 0) {
      if (!createdProject.value) {
        createdProject.value = await createProject({
          ...project,
          project_key: project.project_key.toUpperCase(),
        })
        // The lead is added as a member by the server, so step 2 starts with them.
        team.value = [{ user: createdProject.value.lead, role: 'Lead' }]
      }
    } else if (index.value === 2) {
      const wanted = titles.value.map((t) => t.trim()).filter(Boolean)
      const existing = new Set(created.value.map((i) => i.title))
      for (const title of wanted) {
        if (existing.has(title)) continue
        created.value.push(await createItem({ project: createdProject.value.name, title }))
      }
    } else if (index.value === 3) {
      for (const [item, users] of Object.entries(assignments)) {
        if (users.length) await setAssignees(item, users)
      }
      emit('done', createdProject.value)
      return
    }

    index.value += 1
    await nextTick()
    firstField.value?.focus()
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>
