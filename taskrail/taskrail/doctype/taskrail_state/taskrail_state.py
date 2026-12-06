# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

#: The invariant. States are user-named; these groups are fixed forever.
STATE_GROUPS = (
	"Backlog",
	"Unstarted",
	"Started",
	"Completed",
	"Cancelled",
	"Triage",
)


class TaskrailState(Document):
	def validate(self):
		if self.state_group not in STATE_GROUPS:
			frappe.throw(_("{0} is not a valid state group").format(self.state_group))
		self.enforce_single_default()

	def enforce_single_default(self):
		if not self.is_default:
			return
		frappe.db.set_value(
			"Taskrail State",
			{"project": self.project, "name": ("!=", self.name)},
			"is_default",
			0,
			update_modified=False,
		)

	def on_trash(self):
		if frappe.db.exists("Taskrail Work Item", {"state": self.name}):
			frappe.throw(_("Cannot delete a state that still has work items."))
