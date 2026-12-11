import { call } from 'frappe-ui'

const M = 'taskrail.api.board'
const S = 'taskrail.api.setup'
const P = 'taskrail.api.members'

export const getProjects = () => call(`${M}.get_projects`)
export const getBoardMeta = (project) => call(`${M}.get_board_meta`, { project })
export const getBoard = (project, filters) => call(`${M}.get_board`, { project, filters })
export const getMyItems = (filters) => call(`${M}.get_my_items`, { filters })
export const getItem = (name) => call(`${M}.get_item`, { name })
export const moveItem = (args) => call(`${M}.move_item`, args)
export const setAssignees = (name, users) => call(`${M}.set_assignees`, { name, users })
export const logHours = (args) => call(`${M}.log_hours`, args)
export const getWorkLogs = (work_item) => call(`${M}.get_work_logs`, { work_item })
export const createItem = (args) => call(`${M}.create_item`, args)
export const updateItem = (name, values) => call(`${M}.update_item`, { name, values })
export const createProject = (args) => call(`${M}.create_project`, args)

export const getSetupStatus = () => call(`${S}.get_setup_status`)
export const dismissSetup = () => call(`${S}.dismiss_setup`)
export const resetSetup = () => call(`${S}.reset_setup`)

export const getMembers = (project) => call(`${P}.get_members`, { project })
export const addMember = (project, user, role) => call(`${P}.add_member`, { project, user, role })
export const removeMember = (project, user) => call(`${P}.remove_member`, { project, user })
export const searchUsers = (project, query) => call(`${P}.search_users`, { project, query })

/** Frappe wraps server errors in an array of messages; surface the first. */
export function errorMessage(error) {
  const messages = error?.messages || error?._server_messages
  if (Array.isArray(messages) && messages.length) return messages[0]
  return error?.message || 'Something went wrong.'
}

/** Built-in Frappe method, so the SPA needs no endpoint of its own for this. */
export const getLoggedUser = () => call('frappe.auth.get_logged_user')
