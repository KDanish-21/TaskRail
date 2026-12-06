# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder.functions import Sum
from frappe.utils import flt, today


class TaskrailWorkLog(Document):
	def validate(self):
		if not self.user:
			self.user = frappe.session.user
		if not self.log_date:
			self.log_date = today()
		if flt(self.hours) <= 0:
			frappe.throw(_("Hours must be greater than zero."))

	def on_update(self):
		self.roll_up_hours()

	def after_delete(self):
		"""Runs once the row is gone, so the total recomputes without it."""
		self.roll_up_hours()

	def roll_up_hours(self):
		"""Keep Taskrail Work Item.logged_hours in step.

		Written with db.set_value and update_modified=False: a time entry is not
		an edit of the work item, and it should not bump its timestamp or write a
		Version row.
		"""
		if not self.work_item:
			return

		log = frappe.qb.DocType("Taskrail Work Log")
		result = (
			frappe.qb.from_(log).select(Sum(log.hours)).where(log.work_item == self.work_item)
		).run()
		total = flt(result[0][0]) if result and result[0] else 0.0

		frappe.db.set_value(
			"Taskrail Work Item", self.work_item, "logged_hours", total, update_modified=False
		)
