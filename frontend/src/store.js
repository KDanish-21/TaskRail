import { ref } from 'vue'
import { getLoggedUser, getProjects, getSetupStatus } from './api'

export const projects = ref([])
export const currentUser = ref(null)

/** Null until the first load, so nothing renders while we do not know yet. */
export const setup = ref(null)

/** Owned by App, which renders the dialog; set from anywhere that offers it. */
export const showNewProject = ref(false)

let loaded = null

/** Loaded once per page load and shared, so the header and every page agree. */
export function loadSession() {
  if (!loaded) {
    loaded = Promise.all([getProjects(), getLoggedUser(), getSetupStatus()]).then(
      ([list, user, status]) => {
        projects.value = list
        currentUser.value = user
        setup.value = status
      },
    )
  }
  return loaded
}

export async function refreshProjects() {
  projects.value = await getProjects()
}

/**
 * Setup status is derived from the data server-side, so it has to be re-read
 * after anything that could complete a step rather than ticked off locally.
 * A failure here is deliberately swallowed: the checklist is an aid, and
 * breaking the board over it would be the wrong trade.
 */
export async function refreshSetup() {
  try {
    setup.value = await getSetupStatus()
  } catch (e) {
    console.warn('[taskrail] could not refresh setup status', e)
  }
}
