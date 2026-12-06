<template>
  <div v-if="users.length" class="flex items-center -space-x-1.5">
    <span
      v-for="user in users.slice(0, 3)"
      :key="user"
      :title="label(user)"
      class="flex h-5 w-5 items-center justify-center rounded-full bg-gray-700 text-[9px] font-semibold uppercase text-white ring-2 ring-white"
    >
      {{ initials(user) }}
    </span>
    <span
      v-if="users.length > 3"
      class="flex h-5 w-5 items-center justify-center rounded-full bg-gray-200 text-[9px] font-semibold text-gray-700 ring-2 ring-white"
    >
      +{{ users.length - 3 }}
    </span>
  </div>
</template>

<script setup>
const props = defineProps({
  users: { type: Array, default: () => [] },
  members: { type: Array, default: () => [] },
})

function label(user) {
  return props.members.find((m) => m.name === user)?.full_name || user
}

function initials(user) {
  const name = label(user)
  const parts = name.replace(/@.*$/, '').split(/[\s._-]+/).filter(Boolean)
  return ((parts[0]?.[0] || '') + (parts[1]?.[0] || '')).slice(0, 2) || '?'
}
</script>
