# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder.functions import Max
from frappe.utils import now_datetime

from taskrail.constants import DEFAULT_STATE, TERMINAL_STATES

#: New rows land this far past the current maximum, so drag-ordering
#: between two neighbours never needs a reindex.
SORT_ORDER_GAP = 10000.0


class TRItem(Document):
	def autoname(self):
		"""PROJ-123, allocated per project."""
		project = frappe.get_doc("TR Project", self.project)
		self.item_number = project.next_item_number()
		self.name = f"{project.project_key}-{self.item_number}"

	def before_insert(self):
		self.set_default_state()
		self.set_initial_sort_order()
		self.set_default_assignee()

	def validate(self):
		self.validate_parent_is_not_self()
		self.validate_same_project()
		self.dedupe_child_tables()
		self.validate_assignees_are_members()
		self.sync_completed_at()

	def on_update(self):
		self.sync_assignments()

	def set_default_assignee(self):
		if self.assignees:
			return
		default_assignee = frappe.db.get_value(
			"TR Project", self.project, "default_assignee"
		)
		if default_assignee:
			self.append("assignees", {"user": default_assignee})

	def validate_assignees_are_members(self):
		"""You cannot assign work to someone who cannot see the project."""
		if not self.assignees:
			return

		from taskrail.permissions import get_effective_members

		members = set(get_effective_members(self.project))
		for row in self.assignees:
			if row.user not in members:
				frappe.throw(
					_("{0} is not a member of project {1}.").format(row.user, self.project)
				)
			if not frappe.has_permission(self.doctype, "read", doc=self, user=row.user):
				frappe.throw(_("{0} needs read access to work items before assignment.").format(row.user))

	def sync_assignments(self):
		"""Mirror the assignees table into Frappe's ToDo assignments.

		This is what makes "my tickets" work without building it: `_assign`
		filtering in list and report views and over REST, notification logs, and
		the assignee group-by in the list sidebar all read ToDo, not our table.

		Assignees must already have read access (validated above), so Frappe
		does not grant a DocShare. ignore_permissions bypasses the acting user's
		assignment permission check, not automatic sharing.
		"""
		from frappe.desk.form import assign_to

		desired = {row.user for row in self.assignees or [] if row.user}
		current = set(frappe.parse_json(self.get("_assign") or "[]") or [])

		if desired:
			# Assignees are child rows too, so the onboarding step needs telling.
			from taskrail.onboarding import STEP_ASSIGN_ITEM, mark_step_done

			mark_step_done(STEP_ASSIGN_ITEM)

		# Early v15 exposed these signatures publicly; later releases moved
		# ignore_permissions into private helpers behind stricter HTTP methods.
		add = getattr(assign_to, "_add", assign_to.add)
		remove = getattr(assign_to, "_remove", assign_to.remove)
		for user in sorted(desired - current):
			add(
				{
					"doctype": self.doctype,
					"name": self.name,
					"assign_to": [user],
					"description": self.title,
				},
				ignore_permissions=True,
			)

		for user in sorted(current - desired):
			remove(self.doctype, self.name, user, ignore_permissions=True)

	def set_default_state(self):
		if self.state:
			return
		self.state = DEFAULT_STATE

	def set_initial_sort_order(self):
		"""Land past the current maximum for this project.

		Built with the query builder rather than a `"max(...)"` string, which
		Frappe rejects as a SQL function in a select.
		"""
		table = frappe.qb.DocType("TR Item")
		result = (
			frappe.qb.from_(table)
			.select(Max(table.sort_order))
			.where(table.project == self.project)
		).run()
		current_max = result[0][0] if result else None
		self.sort_order = (current_max or 0.0) + SORT_ORDER_GAP

	def validate_parent_is_not_self(self):
		if self.parent_item and self.parent_item == self.name:
			frappe.throw(_("A work item cannot be its own parent."))

	def validate_same_project(self):
		"""Sprint and parent must belong to this item's project.

		State is not checked: it is a Select with a fixed option list, so it
		cannot belong to another project.
		"""
		for fieldname, doctype in (
			("sprint", "TR Sprint"),
			("parent_item", "TR Item"),
		):
			value = self.get(fieldname)
			if not value:
				continue
			owning_project = frappe.db.get_value(doctype, value, "project")
			if owning_project and owning_project != self.project:
				frappe.throw(
					_("{0} {1} belongs to project {2}, not {3}.").format(
						_(doctype), value, owning_project, self.project
					)
				)

	def dedupe_child_tables(self):
		for table, key in (("assignees", "user"), ("labels", "label")):
			seen = set()
			kept = []
			for row in self.get(table) or []:
				value = row.get(key)
				if value in seen:
					continue
				seen.add(value)
				kept.append(row)
			self.set(table, kept)

	def sync_completed_at(self):
		"""Stamped on reaching a terminal state, cleared on leaving one."""
		if self.state in TERMINAL_STATES:
			if not self.completed_at:
				self.completed_at = now_datetime()
		else:
			self.completed_at = None
