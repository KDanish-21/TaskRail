# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

#: Relation -> its mirror, so the graph reads correctly from either end.
INVERSE = {
	"Blocks": "Blocked By",
	"Blocked By": "Blocks",
	"Relates To": "Relates To",
	"Duplicates": "Duplicates",
}


class TaskrailRelation(Document):
	def validate(self):
		if self.source_item == self.target_item:
			frappe.throw(_("A work item cannot relate to itself."))
		self.validate_not_duplicate()

	def validate_not_duplicate(self):
		existing = frappe.db.exists(
			"Taskrail Relation",
			{
				"source_item": self.source_item,
				"target_item": self.target_item,
				"relation_type": self.relation_type,
				"name": ("!=", self.name),
			},
		)
		if existing:
			frappe.throw(_("That relation already exists."))
