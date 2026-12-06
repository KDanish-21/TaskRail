<template>
  <section class="flex w-[300px] shrink-0 flex-col rounded-xl bg-gray-100/80">
    <header class="flex items-center gap-2 px-3 py-2.5">
      <span
        class="h-2 w-2 shrink-0 rounded-full"
        :style="{ backgroundColor: state.color || groupColor }"
      />
      <h2 class="truncate text-[13px] font-semibold text-gray-700">
        {{ state.state_name }}
      </h2>
      <span class="rounded bg-gray-200 px-1.5 text-[11px] font-medium tabular-nums text-gray-600">
        {{ items.length }}
      </span>
      <button
        class="ml-auto rounded p-0.5 text-gray-400 transition-colors hover:bg-gray-200 hover:text-gray-700"
        :title="`Add an item to ${state.state_name}`"
        @click="$emit('add', state.name)"
      >
        <svg class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path d="M10 5a1 1 0 0 1 1 1v3h3a1 1 0 1 1 0 2h-3v3a1 1 0 1 1-2 0v-3H6a1 1 0 1 1 0-2h3V6a1 1 0 0 1 1-1Z" />
        </svg>
      </button>
    </header>

    <div
      ref="list"
      :data-state="state.name"
      class="flex min-h-[60px] flex-1 flex-col gap-2 overflow-y-auto px-2 pb-2"
    >
      <WorkItemCard
        v-for="item in items"
        :key="item.name"
        :item="item"
        :members="members"
        @open="$emit('open', $event)"
      />
      <p
        v-if="!items.length"
        class="px-1 py-3 text-center text-[12px] text-gray-400"
      >
        Nothing here
      </p>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import Sortable from 'sortablejs'
import WorkItemCard from './WorkItemCard.vue'

const props = defineProps({
  state: { type: Object, required: true },
  items: { type: Array, default: () => [] },
  members: { type: Array, default: () => [] },
})
const emit = defineEmits(['open', 'add', 'move'])

const list = ref(null)
let sortable = null

//: Fallback dots when a state has no colour set, keyed on the semantic group
//: rather than the name, since names are user-editable.
const GROUP_COLORS = {
  Backlog: '#94a3b8',
  Unstarted: '#64748b',
  Started: '#f59e0b',
  Completed: '#10b981',
  Cancelled: '#ef4444',
  Triage: '#8b5cf6',
}
const groupColor = computed(() => GROUP_COLORS[props.state.state_group] || '#94a3b8')

onMounted(() => {
  sortable = Sortable.create(list.value, {
    group: 'taskrail-board',
    animation: 150,
    ghostClass: 'opacity-40',
    dragClass: 'rotate-1',
    // Sortable mutates the DOM itself. The parent answers by applying the very
    // same move to its data, so Vue's next patch is a no-op and the two never
    // drift apart.
    onEnd(event) {
      const toState = event.to?.dataset?.state
      const fromState = event.from?.dataset?.state
      if (!toState || !fromState) return
      if (fromState === toState && event.oldIndex === event.newIndex) return
      emit('move', {
        name: event.item.dataset.name,
        fromState,
        toState,
        oldIndex: event.oldIndex,
        newIndex: event.newIndex,
      })
    },
  })
})

onBeforeUnmount(() => sortable?.destroy())
</script>
