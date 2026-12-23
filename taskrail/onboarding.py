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


# Fixed owned doctypes only: never execute arbitrary reference_document/field queries.
CREATE_ENTRY_STEPS = {
	"Create a Project": "TR Project",
	"Create a Work Item": "TR Item",
	"Log Time": "TR Work Log",
}


def get_step_details(step: str) -> dict:
	"""Use the native v16 derivation, or persist owned Create Entry progress on v15."""
	from frappe.desk.doctype.onboarding_step import onboarding_step

	native = getattr(onboarding_step, "get_step_details", None)
	if callable(native):
		return native(step)

	doc = frappe.get_doc("Onboarding Step", step)
	detail = dict(doc.as_dict())
	reference = CREATE_ENTRY_STEPS.get(step)
	if (not detail.get("is_complete") and reference
		and detail.get("action") == "Create Entry"
		and detail.get("reference_document") == reference
		and frappe.db.exists(reference)):
		mark_step_done(step)
		detail["is_complete"] = 1
	return detail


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

	_update_completion(step)


def _update_completion(step: str) -> None:
	from frappe.desk.doctype.module_onboarding import module_onboarding

	update_completion = getattr(module_onboarding, "update_completion", None)
	if callable(update_completion):
		update_completion(step)
	elif frappe.db.exists("Module Onboarding", ONBOARDING):
		_check_v15_completion()


def _legacy() -> bool:
	from frappe.desk.doctype.onboarding_step import onboarding_step

	return not callable(getattr(onboarding_step, "get_step_details", None))


def _owned_step_done(detail: dict, reference: str | None) -> bool:
	return bool(
		reference
		and detail.get("action") == "Create Entry"
		and detail.get("reference_document") == reference
		and frappe.db.exists(reference)
	)


def sync_onboarding(step: str | None = None) -> None:
	"""Reconcile v15 records from actual data on install/migrate.

	v15 cannot derive Create Entry progress when reading an Onboarding Step, so
	lifecycle hooks and after_insert events persist it here. Import and install
	are skipped; after_migrate still runs while in_migrate is set and must
	backfill existing sites. v16 keeps its native derivation untouched.
	"""
	if not _legacy() or frappe.flags.in_install or frappe.flags.in_import:
		return
	if not frappe.db.exists("Module Onboarding", ONBOARDING):
		return

	board = frappe.get_doc("Module Onboarding", ONBOARDING)
	for row in board.steps:
		if step and row.step != step:
			continue
		if not frappe.db.exists("Onboarding Step", row.step):
			continue
		detail = dict(frappe.get_doc("Onboarding Step", row.step).as_dict())
		if row.step == "Log Time":
			# Reconciled centrally before the native v15 rollup, including
			# reported-step updates that do not pass through lifecycle/events.
			continue
		reference = CREATE_ENTRY_STEPS.get(row.step)
		if not detail.get("is_complete") and _owned_step_done(detail, reference):
			frappe.db.set_value("Onboarding Step", row.step, "is_complete", 1, update_modified=False)

	_check_v15_completion()


def _check_v15_completion() -> None:
	"""Reconcile the optional step, then use native v15 completion rollup."""
	from frappe.desk.doctype.module_onboarding import module_onboarding

	if callable(getattr(module_onboarding, "update_completion", None)):
		return
	parent = frappe.get_doc("Module Onboarding", ONBOARDING)
	for row in parent.steps:
		if row.step != "Log Time" or not frappe.db.exists("Onboarding Step", row.step):
			continue
		detail = dict(frappe.get_doc("Onboarding Step", row.step).as_dict())
		# Derive real completion from the owned work-log record first. Otherwise
		# v15 has no optional flag or native rollup, so explicitly skip the
		# optional step: its Create Entry action must not block completion or
		# claim progress that has not happened.
		if not detail.get("is_complete"):
			if _owned_step_done(detail, CREATE_ENTRY_STEPS["Log Time"]):
				frappe.db.set_value("Onboarding Step", row.step, "is_complete", 1, update_modified=False)
			elif not detail.get("is_skipped"):
				frappe.db.set_value("Onboarding Step", row.step, "is_skipped", 1, update_modified=False)
	if callable(getattr(parent, "check_completion", None)):
		# Native v15 checks every listed step (complete OR skipped) and enqueues
		# mark_as_completed.
		parent.check_completion()


DOCTYPES_TO_STEPS = {
	"TR Project": "Create a Project",
	"TR Item": "Create a Work Item",
	"TR Work Log": "Log Time",
}


def refresh_onboarding(doc, method=None) -> None:
	"""doc_event after_insert handler for TR Project, TR Item and TR Work Log."""
	# Ordinary document saves during migrate/import must not record progress;
	# after_install/after_migrate call sync_onboarding directly to reconcile.
	if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_import:
		return
	step = DOCTYPES_TO_STEPS.get(getattr(doc, "doctype", None))
	if step:
		sync_onboarding(step)
