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
	def before_naming(self):
		"""Normalise the key before it becomes the docname.

		The docname comes from `autoname: field:project_key`, and autonaming runs
		before validate, so normalising in validate would leave the raw key as the
		permanent ID: "web" rather than "WEB".
		"""
		self.normalise_project_key()

	def validate(self):
		self.normalise_project_key()
		self.dedupe_members()
		self.ensure_lead_is_member()

	def after_insert(self):
		self.create_default_states()

	def normalise_project_key(self):
		self.project_key = (self.project_key or "").strip().upper()
		if not self.project_key.isalnum():
			frappe.throw(_("Project Key must be alphanumeric, e.g. TR"))

	def dedupe_members(self):
		seen = set()
		kept = []
		for row in self.members or []:
			if not row.user or row.user in seen:
				continue
			seen.add(row.user)
			kept.append(row)
		self.members = kept

	def ensure_lead_is_member(self):
		"""The lead must be able to see their own project.

		Access is decided by membership (see taskrail/permissions.py), and `lead`
		is a separate field, so a lead left out of the member list would be
		locked out of the project they run. Added rather than rejected.
		"""
		if not self.lead:
			return
		for row in self.members or []:
			if row.user == self.lead:
				row.role = "Lead"
				return
		self.append("members", {"user": self.lead, "role": "Lead"})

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
		"""Seed the five starting states. Names are editable, groups are not.

		Six groups exist; Triage has no seeded state, since a project only needs
		one once it takes in work from outside the team.
		"""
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
