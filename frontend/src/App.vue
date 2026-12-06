<template>
  <FrappeUIProvider>
    <div class="flex h-screen flex-col overflow-hidden bg-gray-50">
      <header
        class="flex h-14 shrink-0 items-center gap-4 border-b border-gray-200 bg-white px-4"
      >
        <router-link to="/my" class="flex shrink-0 items-center gap-2">
          <span
            class="flex h-7 w-7 items-center justify-center rounded-md bg-gray-900 text-[11px] font-bold tracking-tight text-white"
          >
            TR
          </span>
          <span class="text-[15px] font-semibold text-gray-900">Taskrail</span>
        </router-link>

        <nav class="flex items-center gap-1">
          <router-link
            to="/my"
            class="rounded-md px-2.5 py-1.5 text-sm font-medium transition-colors"
            :class="
              isMyItems
                ? 'bg-gray-100 text-gray-900'
                : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
            "
          >
            My tickets
          </router-link>
        </nav>

        <div class="ml-auto flex items-center gap-2">
          <label class="sr-only" for="project-switcher">Project</label>
          <select
            id="project-switcher"
            class="h-8 max-w-56 rounded-md border-gray-300 bg-white py-0 pl-2.5 pr-8 text-sm text-gray-800 focus:border-gray-900 focus:ring-0"
            :value="activeProject"
            @change="goToProject($event.target.value)"
          >
            <option value="" disabled>Select a project…</option>
            <option v-for="p in projects" :key="p.name" :value="p.name">
              {{ p.project_name }} ({{ p.project_key }})
            </option>
          </select>
          <Button variant="subtle" @click="showNewProject = true">New project</Button>
        </div>
      </header>

      <main class="min-h-0 flex-1 overflow-hidden">
        <router-view />
      </main>

      <NewProjectDialog
        v-if="showNewProject"
        @close="showNewProject = false"
        @created="onProjectCreated"
      />
    </div>
  </FrappeUIProvider>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, FrappeUIProvider } from 'frappe-ui'
import NewProjectDialog from '@/components/NewProjectDialog.vue'
import { loadSession, projects, refreshProjects } from '@/store'

const route = useRoute()
const router = useRouter()
const showNewProject = ref(false)

const isMyItems = computed(() => route.name === 'MyItems')
const activeProject = computed(() => route.params.project || '')

onMounted(loadSession)

function goToProject(name) {
  if (name) router.push({ name: 'Board', params: { project: name } })
}

async function onProjectCreated(project) {
  showNewProject.value = false
  await refreshProjects()
  router.push({ name: 'Board', params: { project: project.name } })
}
</script>
