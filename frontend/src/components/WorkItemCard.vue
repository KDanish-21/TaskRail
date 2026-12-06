<template>
  <article
    :data-name="item.name"
    class="group cursor-pointer rounded-lg border border-gray-200 bg-white p-2.5 shadow-sm transition-shadow hover:border-gray-300 hover:shadow"
    @click="$emit('open', item.name)"
  >
    <p class="text-[13px] font-medium leading-snug text-gray-900">{{ item.title }}</p>

    <div class="mt-2 flex flex-wrap items-center gap-1.5">
      <span class="font-mono text-[11px] text-gray-400">{{ item.name }}</span>
      <PriorityBadge :priority="item.priority" />
      <span
        v-if="item.item_type"
        class="rounded bg-gray-100 px-1.5 py-0.5 text-[11px] font-medium text-gray-600"
      >
        {{ item.item_type }}
      </span>
      <span
        v-for="label in item.labels || []"
        :key="label"
        class="rounded bg-indigo-50 px-1.5 py-0.5 text-[11px] font-medium text-indigo-700"
      >
        {{ shortLabel(label) }}
      </span>
    </div>

    <div class="mt-2 flex items-center justify-between">
      <span v-if="item.logged_hours" class="text-[11px] tabular-nums text-gray-500">
        {{ item.logged_hours }}h logged
      </span>
      <span v-else />
      <UserAvatars :users="item.assignees || []" :members="members" />
    </div>
  </article>
</template>

<script setup>
import PriorityBadge from './PriorityBadge.vue'
import UserAvatars from './UserAvatars.vue'

const props = defineProps({
  item: { type: Object, required: true },
  members: { type: Array, default: () => [] },
})
defineEmits(['open'])

/** Labels are named `<PROJECT>-<label>`; the prefix is noise on a card. */
function shortLabel(name) {
  return name.replace(/^[^-]+-/, '')
}
</script>
