# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

DEFAULT_STATES = [
	("Backlog", "Backlog", 1000.0, 0),
	("Todo", "Unstarted", 2000.0, 1),
	("In Progress", "Started", 3000.0, 0),
	("Done", "Completed", 4000.0, 0),
	("Cancelled", "Cancelled", 5000.0, 0),
]


class TaskrailProject(Document):
	def validate(self):
		self.project_key = (self.project_key or "").strip().upper()
		if not self.project_key.isalnum():
			frappe.throw(_("Project Key must be alphanumeric, e.g. TR"))

	def after_insert(self):
		self.create_default_states()

	def on_trash(self):
		"""Work items are data and block the delete; the rest is configuration
		that belongs to the project and goes with it. Without this the states
		outlive the project and collide with the next project of the same name.
		"""
		work_items = frappe.db.count("Taskrail Work Item", {"project": self.name})
		if work_items:
			frappe.throw(
				_("{0} still has {1} work item(s). Delete or move them first.").format(
					self.name, work_items
				),
				frappe.LinkExistsError,
			)

		for doctype in ("Taskrail Cycle", "Taskrail Label", "Taskrail State"):
			for name in frappe.get_all(doctype, filters={"project": self.name}, pluck="name"):
				frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)

	def create_default_states(self):
		"""Seed the six-group state set. Names are editable, groups are not."""
		for state_name, group, sequence, is_default in DEFAULT_STATES:
			frappe.get_doc(
				{
					"doctype": "Taskrail State",
					"state_name": state_name,
					"project": self.name,
					"state_group": group,
					"sequence": sequence,
					"is_default": is_default,
				}
			).insert(ignore_permissions=True)

	def next_item_number(self) -> int:
		"""Allocate the next per-project item number under a row lock."""
		frappe.db.sql(
			"""update `tabTaskrail Project`
			set last_item_number = last_item_number + 1
			where name = %s""",
			self.name,
		)
		return frappe.db.get_value(
			"Taskrail Project", self.name, "last_item_number", for_update=True
		)
