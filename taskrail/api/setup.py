# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""First-run setup state, for the board's corner checklist.

There are two setup surfaces — the native onboarding widget on the Desk
workspace, and the checklist in the bottom-left of the board — and they must
never disagree about what is done. So this does not compute anything of its own:
it reads the same `Onboarding Step` records the widget reads, through the
compatibility adapter in `taskrail.onboarding` (Frappe's native derivation on
v16, persisted owned-record checks on v15) so both surfaces apply the same
completion rule.

That also means completion is site-wide rather than per-user, as it is for every
Frappe app. Dismissal stays per user, because that is a preference rather than a
fact about the site.
"""

import re

import frappe

#: Stored per user via frappe.defaults, so no DocType is needed for a flag.
DISMISS_KEY = "taskrail_setup_dismissed"

ONBOARDING = "Taskrail Onboarding"

#: The keys the board's checklist dispatches on, per shipped step name. Keeping
#: the keys stable means App.vue's "Go" handler does not care what the steps are
#: called.
STEP_KEYS = {
	"Create a Project": "create_project",
	"Invite Your Team": "invite_team",
	"Create a Work Item": "add_items",
	"Assign an Item": "assign_work",
	"Log Time": "log_time",
}


@frappe.whitelist()
def get_setup_status() -> dict:
	"""What is left to do, for this user, right now."""
	# TR Project grants `create` to Taskrail Manager only. Without this the
	# checklist would list things a plain user is not allowed to do.
	can_manage = bool(frappe.has_permission("TR Project", "create"))

	projects = frappe.get_list(
		"TR Project",
		fields=["name", "project_name", "project_key"],
		order_by="creation asc",
		limit_page_length=0,
	)

	steps = get_steps()

	return {
		"can_manage": can_manage,
		"dismissed": bool(frappe.defaults.get_user_default(DISMISS_KEY)),
		# Optional steps are excluded here as well as in Frappe's own rollup, so
		# the board and the widget agree on "finished".
		"complete": bool(steps) and all(step["done"] for step in steps),
		"steps": steps,
		"remaining": sum(1 for step in steps if not step["done"]),
		"project": projects[0]["name"] if projects else None,
		"projects": projects,
	}


def get_steps() -> list[dict]:
	"""The onboarding's required steps, in order, as the checklist wants them.

	Optional steps are left out: the corner checklist is about getting to a
	working board, and the Desk widget already shows the extras.
	"""
	if not frappe.db.exists("Module Onboarding", ONBOARDING):
		return []

	from taskrail.onboarding import get_step_details

	has_optional = frappe.get_meta("Onboarding Step Map").has_field("is_optional")
	filters = {"parenttype": "Module Onboarding", "parent": ONBOARDING}
	if has_optional:
		filters["is_optional"] = 0
	rows = frappe.get_all(
		"Onboarding Step Map",
		filters=filters,
		fields=["step", "idx"],
		order_by="idx asc",
	)

	steps = []
	for row in rows:
		if not has_optional and row.step == "Log Time":
			continue
		# get_step_details loads the doc directly, so it does not need the caller
		# to hold read permission on Onboarding Step — which a Taskrail User
		# would not.
		detail = get_step_details(row.step)
		steps.append(
			{
				"key": STEP_KEYS.get(row.step, frappe.scrub(row.step)),
				"step": row.step,
				"label": detail.get("title") or row.step,
				"hint": _first_sentence(detail.get("description")),
				"done": bool(detail.get("is_complete")),
			}
		)
	return steps


def _first_sentence(markdown: str | None) -> str:
	"""A one-line hint from a step's Markdown description.

	The corner checklist has room for a sentence, not a paragraph, and the step
	descriptions are written for the Desk widget, which renders full Markdown.
	"""
	if not markdown:
		return ""
	text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", markdown)  # links -> their text
	text = re.sub(r"[*_`]+", "", text)  # bold, italic, code
	text = " ".join(text.split())
	sentence = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
	return sentence


@frappe.whitelist(methods=["POST"])
def dismiss_setup() -> dict:
	frappe.defaults.set_user_default(DISMISS_KEY, "1")
	return {"dismissed": True}


@frappe.whitelist(methods=["POST"])
def reset_setup() -> dict:
	"""Bring the checklist back, for someone who skipped it too early."""
	frappe.defaults.set_user_default(DISMISS_KEY, "")
	return {"dismissed": False}
