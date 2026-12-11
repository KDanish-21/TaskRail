<template>
  <div class="flex h-full flex-col">
    <div class="shrink-0 space-y-3 border-b border-gray-200 bg-white px-4 py-3">
      <div class="flex items-center gap-3">
        <h1 class="text-[15px] font-semibold text-gray-900">
          {{ meta.project?.project_name || project }}
        </h1>
        <span class="rounded bg-gray-100 px-1.5 py-0.5 font-mono text-[11px] text-gray-500">
          {{ project }}
        </span>
        <span class="text-xs text-gray-400">{{ total }} item{{ total === 1 ? '' : 's' }}</span>
        <Button class="ml-auto" variant="subtle" @click="showMembers = true">Members</Button>
        <Button variant="solid" @click="openNew()">New item</Button>
      </div>
      <FilterBar
        :filters="filters"
        :meta="meta"
        :current-user="currentUser"
        @update:filters="applyFilters"
      />
    </div>

    <p v-if="error" class="shrink-0 bg-red-50 px-4 py-2 text-sm text-red-700">{{ error }}</p>

    <div class="min-h-0 flex-1 overflow-x-auto p-4">
      <p v-if="loading" class="text-sm text-gray-500">Loading board…</p>
      <div v-else class="flex h-full items-stretch gap-3">
        <BoardColumn
          v-for="state in states"
          :key="state.name"
          :state="state"
          :items="columns[state.name] || []"
          :members="meta.members || []"
          @open="openItem = $event"
          @add="openNew"
          @move="onMove"
        />
      </div>
    </div>

    <ItemDetailPanel
      v-if="openItem"
      :key="openItem"
      :name="openItem"
      :states="states"
      :meta="meta"
      @close="closeItem"
      @changed="onItemChanged"
    />

    <ProjectMembersPanel
      v-if="showMembers"
      :project="project"
      @close="showMembers = false"
      @changed="onMembersChanged"
    />

    <NewItemDialog
      v-if="showNew"
      :project="project"
      :states="states"
      :meta="meta"
      :initial-state="newItemState"
      @close="showNew = false"
      @created="onCreated"
    />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, toast } from 'frappe-ui'
import BoardColumn from '@/components/BoardColumn.vue'
import FilterBar from '@/components/FilterBar.vue'
import ItemDetailPanel from '@/components/ItemDetailPanel.vue'
import NewItemDialog from '@/components/NewItemDialog.vue'
import ProjectMembersPanel from '@/components/ProjectMembersPanel.vue'
import { errorMessage, getBoard, getBoardMeta, moveItem } from '@/api'
import { currentUser, loadSession, refreshSetup } from '@/store'

const props = defineProps({ project: { type: String, required: true } })
const route = useRoute()
const router = useRouter()

const meta = ref({})
const states = ref([])
const columns = ref({})
const filters = ref({})
const loading = ref(true)
const error = ref('')
const openItem = ref(route.query.item || null)
const showNew = ref(false)
const showMembers = ref(false)
const newItemState = ref(null)

const total = computed(() =>
  Object.values(columns.value).reduce((sum, list) => sum + list.length, 0),
)

watch(
  () => props.project,
  async (project) => {
    if (!project) return
    loading.value = true
    error.value = ''
    filters.value = {}
    try {
      await loadSession()
      meta.value = await getBoardMeta(project)
      await loadBoard()
    } catch (e) {
      error.value = errorMessage(e)
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)

// Deep-linked from My tickets: /board/WEB?item=WEB-3
watch(() => route.query.item, (name) => { openItem.value = name || null })

// Opened from the setup checklist: /board/WEB?new=1. The param is cleared so a
// reload, or a back-navigation, does not reopen the dialog.
watch(
  () => route.query.new,
  (flag) => {
    if (!flag) return
    openNew()
    router.replace({ query: { ...route.query, new: undefined } })
  },
  { immediate: true },
)

async function loadBoard() {
  try {
    const board = await getBoard(props.project, filters.value)
    states.value = board.states
    columns.value = board.columns
    error.value = ''
  } catch (e) {
    error.value = errorMessage(e)
  }
}

function applyFilters(next) {
  filters.value = next
  loadBoard()
}

function openNew(state) {
  newItemState.value = typeof state === 'string' ? state : null
  showNew.value = true
}

function closeItem() {
  openItem.value = null
  if (route.query.item) router.replace({ query: {} })
}

async function onCreated() {
  showNew.value = false
  await Promise.all([loadBoard(), refreshSetup()])
}

async function onItemChanged() {
  await Promise.all([loadBoard(), refreshSetup()])
}

async function onMembersChanged() {
  // Meta carries the member list the filter bar and assignee pickers read from.
  meta.value = await getBoardMeta(props.project)
  await refreshSetup()
}

/**
 * Sortable has already moved the DOM node. Applying the identical move to the
 * data keeps Vue's view of the list in step, so its next patch is a no-op; the
 * server call then only persists where the card landed.
 */
async function onMove({ name, fromState, toState, oldIndex, newIndex }) {
  const from = columns.value[fromState]
  if (!from) return loadBoard()

  const [moved] = from.splice(oldIndex, 1)
  if (!moved) return loadBoard()

  if (!columns.value[toState]) columns.value[toState] = []
  const to = columns.value[toState]
  to.splice(newIndex, 0, moved)
  moved.state = toState

  try {
    const result = await moveItem({
      name,
      state: toState,
      prev_item: to[newIndex - 1]?.name,
      next_item: to[newIndex + 1]?.name,
    })
    moved.sort_order = result.sort_order
    moved.completed_at = result.completed_at
  } catch (e) {
    toast.error(errorMessage(e))
    await loadBoard()
  }
}
</script>
