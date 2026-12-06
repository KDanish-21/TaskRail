# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Projects are identified by `project_key` rather than `project_name`.

Before this, renaming a project rewrote the docname of every state, label and
cycle beneath it, because those are named `format:{project}-{...}`. Keying on the
short, stable key makes renaming the display title free.
"""

import frappe

#: The field each project-scoped doctype uses in its name expression.
CHILD_NAME_FIELD = {
	"Taskrail State": "state_name",
	"Taskrail Label": "label_name",
	"Taskrail Cycle": "cycle_name",
}


def execute():
	if not frappe.db.table_exists("Taskrail Project"):
		return

	projects = frappe.get_all("Taskrail Project", fields=["name", "project_key"])

	for project in projects:
		key = (project.project_key or "").strip().upper()
		if not key or project.name == key:
			continue
		if frappe.db.exists("Taskrail Project", key):
			frappe.log_error(
				title="Taskrail: project rename skipped",
				message=f"Cannot rename {project.name} to {key}: that name is taken.",
			)
			continue
		frappe.rename_doc("Taskrail Project", project.name, key, force=True)

	# Child docnames still carry the old project prefix; bring them in line.
	for doctype, name_field in CHILD_NAME_FIELD.items():
		if not frappe.db.table_exists(doctype):
			continue
		for row in frappe.get_all(doctype, fields=["name", "project", name_field]):
			expected = f"{row.project}-{row.get(name_field)}"
			if row.name == expected or frappe.db.exists(doctype, expected):
				continue
			frappe.rename_doc(doctype, row.name, expected, force=True)
