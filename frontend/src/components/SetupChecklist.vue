<template>
  <div v-if="visible" class="fixed bottom-4 left-4 z-40 w-72">
    <!-- Expanded panel -->
    <div
      v-if="open"
      class="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-xl ring-1 ring-black/5"
    >
      <button
        type="button"
        class="flex w-full items-center gap-2 border-b border-gray-100 px-4 py-3 text-left hover:bg-gray-50"
        @click="open = false"
      >
        <span class="text-sm font-semibold text-gray-900">Get started</span>
        <span class="ml-auto text-xs font-medium tabular-nums text-gray-500">
          {{ doneCount }}/{{ status.steps.length }}
        </span>
        <span class="text-gray-400" aria-hidden="true">▾</span>
        <span class="sr-only">Collapse setup checklist</span>
      </button>

      <div class="h-1 w-full bg-gray-100">
        <div
          class="h-full bg-gray-900 transition-all duration-300"
          :style="{ width: `${(doneCount / status.steps.length) * 100}%` }"
        />
      </div>

      <ul class="divide-y divide-gray-50">
        <li
          v-for="step in status.steps"
          :key="step.key"
          class="group flex items-start gap-2.5 px-4 py-2.5"
        >
          <span
            class="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border text-[9px] font-bold leading-none"
            :class="
              step.done
                ? 'border-gray-900 bg-gray-900 text-white'
                : 'border-gray-300 text-transparent'
            "
            aria-hidden="true"
          >
            ✓
          </span>

          <div class="min-w-0 flex-1">
            <p
              class="text-[13px] font-medium"
              :class="step.done ? 'text-gray-400 line-through' : 'text-gray-800'"
            >
              {{ step.label }}
            </p>
            <p v-if="!step.done" class="mt-0.5 text-[11px] leading-snug text-gray-400">
              {{ step.hint }}
            </p>
          </div>

          <button
            v-if="!step.done && isNext(step)"
            type="button"
            class="mt-px shrink-0 rounded-md bg-gray-900 px-2 py-1 text-[11px] font-semibold text-white hover:bg-gray-700"
            @click="$emit('go', step.key)"
          >
            Go
          </button>
        </li>
      </ul>

      <div class="flex items-center justify-between border-t border-gray-100 px-4 py-2">
        <button
          type="button"
          class="text-[11px] text-gray-400 underline-offset-2 hover:text-gray-600 hover:underline"
          @click="$emit('dismiss')"
        >
          Skip setup
        </button>
        <span class="text-[11px] text-gray-400">{{ remaining }} left</span>
      </div>
    </div>

    <!-- Collapsed pill -->
    <button
      v-else
      type="button"
      class="flex items-center gap-2.5 rounded-full border border-gray-200 bg-white py-2 pl-2 pr-3.5 shadow-lg ring-1 ring-black/5 hover:bg-gray-50"
      @click="open = true"
    >
      <span class="relative flex h-7 w-7 shrink-0 items-center justify-center">
        <svg class="h-7 w-7 -rotate-90" viewBox="0 0 28 28" aria-hidden="true">
          <circle cx="14" cy="14" r="11" fill="none" stroke="#e5e7eb" stroke-width="3" />
          <circle
            cx="14"
            cy="14"
            r="11"
            fill="none"
            stroke="#111827"
            stroke-width="3"
            stroke-linecap="round"
            :stroke-dasharray="CIRCUMFERENCE"
            :stroke-dashoffset="CIRCUMFERENCE * (1 - doneCount / status.steps.length)"
            class="transition-all duration-300"
          />
        </svg>
        <span class="absolute text-[9px] font-bold tabular-nums text-gray-700">
          {{ doneCount }}/{{ status.steps.length }}
        </span>
      </span>
      <span class="text-[13px] font-semibold text-gray-800">Finish setup</span>
    </button>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({ status: { type: Object, required: true } })
defineEmits(['go', 'dismiss'])

//: 2 * PI * r, for the progress ring's r=11.
const CIRCUMFERENCE = 69.115

const open = ref(false)

const doneCount = computed(() => props.status.steps.filter((s) => s.done).length)
const remaining = computed(() => props.status.steps.length - doneCount.value)

/**
 * Hidden once there is nothing left to do, and for anyone who cannot act on it:
 * TR Project grants `create` to managers only, so a plain user would be shown a
 * list of things they are not allowed to do.
 */
const visible = computed(
  () => props.status.can_manage && !props.status.complete && !props.status.dismissed,
)

/**
 * Only the first open step gets a Go button. The steps are ordered because they
 * depend on each other — you cannot invite people to a project that does not
 * exist — so offering all of them at once would invite a dead end.
 */
function isNext(step) {
  return props.status.steps.find((s) => !s.done)?.key === step.key
}
</script>
