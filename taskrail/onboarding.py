# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Report progress to Frappe's native onboarding widget.

`Onboarding Step.is_work_done()` derives completion by querying the step's
`reference_document`, which covers three of our five steps for free. Two of them
ask for a **child table row** — a project member, an item assignee — and a row is
not a document, so there is nothing for Frappe to query. Left alone those steps
tick the moment someone clicks them, claiming work that has not happened.

So the controller that does the work says so. This is the only part of the
onboarding we hand-wrote, and it exists to stop the checklist lying.

Progress is site-wide, as it is for every Frappe app: these are Check fields on
shared documents, not per-user state. See
`frappe/desk/doctype/module_onboarding/module_onboarding.py:154-163`.
"""

import frappe

ONBOARDING = "Taskrail Onboarding"

#: Steps whose work is a child row, so `is_work_done()` cannot read it.
STEP_INVITE_TEAM = "Invite Your Team"
STEP_ASSIGN_ITEM = "Assign an Item"


def mark_step_done(step: str) -> None:
	"""Tick an onboarding step, if it exists and is not already ticked.

	Silent when the step is missing: a site may have deleted the onboarding, and
	logging work is not worth failing a save over.
	"""
	# During install and migrate the records may be half-imported, and nothing is
	# watching a widget anyway.
	if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_import:
		return

	if not frappe.db.exists("Onboarding Step", step):
		return

	if frappe.db.get_value("Onboarding Step", step, "is_complete"):
		return

	# update_modified=False on purpose. An import re-runs when the file on disk is
	# newer than the record, so bumping `modified` here would make the next
	# `bench migrate` re-import the step and reset the progress we just recorded.
	frappe.db.set_value("Onboarding Step", step, "is_complete", 1, update_modified=False)

	from frappe.desk.doctype.module_onboarding.module_onboarding import update_completion

	# Rolls the parent onboarding up to complete once its last required step is
	# done, rather than waiting for the next page load.
	update_completion(step)
