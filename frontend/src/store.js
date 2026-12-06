import { ref } from 'vue'
import { getLoggedUser, getProjects } from './api'

export const projects = ref([])
export const currentUser = ref(null)

let loaded = null

/** Loaded once per page load and shared, so the header and every page agree. */
export function loadSession() {
  if (!loaded) {
    loaded = Promise.all([getProjects(), getLoggedUser()]).then(([list, user]) => {
      projects.value = list
      currentUser.value = user
    })
  }
  return loaded
}

export async function refreshProjects() {
  projects.value = await getProjects()
}
