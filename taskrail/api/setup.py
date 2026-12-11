# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""First-run setup state.

Status is derived from the data on every call, never stored. Storing it would go
stale the moment someone deleted their only project, and the checklist would
keep claiming the site was set up. Only the dismissal is stored, because that is
a preference rather than a fact.

Every query here goes through `frappe.get_list`, so each user sees their own
truth: the scoping hooks apply, and a user who belongs to nothing sees nothing.
`frappe.get_all` would hardcode `ignore_permissions=True` and report another
team's project as this user's progress.
"""

from collections import Counter

import frappe
from frappe import _

#: Stored per user via frappe.defaults, so no DocType is needed for a flag.
DISMISS_KEY = "taskrail_setup_dismissed"

STEP_LABELS = {
	"create_project": _("Create a project"),
	"invite_team": _("Invite your team"),
	"add_items": _("Add your first items"),
	"assign_work": _("Assign work"),
}

STEP_HINTS = {
	"create_project": _("A project holds your work items and decides who can see them."),
	"invite_team": _("Only project members can be assigned work."),
	"add_items": _("Items are the cards on your board."),
	"assign_work": _("Assigned work shows up under My tickets."),
}


@frappe.whitelist()
def get_setup_status() -> dict:
	"""What is left to do, for this user, right now."""
	# TR Project grants `create` to Taskrail Manager only. Without this the
	# wizard would walk a plain user into a permission error on step one.
	can_manage = bool(frappe.has_permission("TR Project", "create"))

	projects = frappe.get_list(
		"TR Project",
		fields=["name", "project_name", "project_key"],
		order_by="creation asc",
		limit_page_length=0,
	)

	done = {
		"create_project": bool(projects),
		"invite_team": _has_a_staffed_project(projects),
		"add_items": bool(frappe.get_list("TR Item", fields=["name"], limit_page_length=1)),
		"assign_work": _has_an_assignment(),
	}

	steps = [
		{
			"key": key,
			"label": STEP_LABELS[key],
			"hint": STEP_HINTS[key],
			"done": done[key],
		}
		for key in STEP_LABELS
	]

	return {
		"can_manage": can_manage,
		"dismissed": bool(frappe.defaults.get_user_default(DISMISS_KEY)),
		"complete": all(done.values()),
		"steps": steps,
		"remaining": sum(1 for s in steps if not s["done"]),
		"project": projects[0]["name"] if projects else None,
		"projects": projects,
	}


def _has_a_staffed_project(projects: list[dict]) -> bool:
	"""True once some visible project has someone besides its lead.

	The member rows are read with `get_all`, which ignores permissions — safe
	only because `projects` has already been narrowed to what this user can see.
	"""
	if not projects:
		return False

	rows = frappe.get_all(
		"TR Project Member",
		filters={"parenttype": "TR Project", "parent": ["in", [p["name"] for p in projects]]},
		fields=["parent"],
		limit_page_length=0,
	)
	return any(count > 1 for count in Counter(row.parent for row in rows).values())


def _has_an_assignment() -> bool:
	"""True once a visible item has somebody on it.

	`_assign` holds a JSON list, and removing the last assignee leaves `"[]"`
	behind rather than NULL — so "is set" would count an item nobody is on.
	"""
	return bool(
		frappe.get_list(
			"TR Item",
			filters={"_assign": ["not in", ["", "[]"]]},
			fields=["name"],
			limit_page_length=1,
		)
	)


@frappe.whitelist(methods=["POST"])
def dismiss_setup() -> dict:
	frappe.defaults.set_user_default(DISMISS_KEY, "1")
	return {"dismissed": True}


@frappe.whitelist(methods=["POST"])
def reset_setup() -> dict:
	"""Bring the checklist back, for someone who skipped it too early."""
	frappe.defaults.set_user_default(DISMISS_KEY, "")
	return {"dismissed": False}
