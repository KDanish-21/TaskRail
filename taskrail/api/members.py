# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Project membership.

Membership is what grants access (see `taskrail/permissions.py`), so this is the
only way to let someone into a project. Until now it was only possible through
the Desk, which meant a project created in the board could never be staffed.
"""

import frappe
from frappe import _

#: Managing members needs `write` on the project, which is Manager-level. A lead
#: who is only a `Taskrail User` cannot staff their project — consistent, since
#: they could not have created it either.
MEMBER_FIELDS = ("user", "role", "full_name")


def _project_for_write(project: str):
	if not project:
		frappe.throw(_("A project is required."))
	doc = frappe.get_doc("TR Project", project)
	doc.check_permission("write")
	return doc


def _members(doc) -> list[dict]:
	return [
		{"user": row.user, "role": row.role, "full_name": row.full_name or row.user}
		for row in doc.members or []
	]


@frappe.whitelist()
def get_members(project: str) -> list[dict]:
	doc = frappe.get_doc("TR Project", project)
	doc.check_permission("read")
	return _members(doc)


@frappe.whitelist(methods=["POST"])
def add_member(project: str, user: str, role: str = "Member") -> dict:
	doc = _project_for_write(project)

	if not frappe.db.exists("User", user):
		frappe.throw(_("{0} is not a user on this site.").format(user))

	if any(row.user == user for row in doc.members or []):
		return {"project": doc.name, "members": _members(doc), "added": False}

	doc.append("members", {"user": user, "role": role if role in ("Member", "Lead") else "Member"})
	doc.save()

	return {"project": doc.name, "members": _members(doc), "added": True}


@frappe.whitelist(methods=["POST"])
def remove_member(project: str, user: str) -> dict:
	"""Remove someone, and take their assignments with them.

	Assignees are validated against the member list when an item is saved, but
	existing items are not re-validated — so leaving their assignments behind
	would quietly break that invariant and keep showing them work in a project
	they can no longer open. They are unassigned instead, and the count is
	returned so the caller can say so.
	"""
	doc = _project_for_write(project)

	if user == doc.lead:
		frappe.throw(
			_("{0} leads this project. Change the lead before removing them.").format(user)
		)

	if not any(row.user == user for row in doc.members or []):
		frappe.throw(_("{0} is not a member of {1}.").format(user, doc.name))

	unassigned = _unassign_everywhere(doc.name, user)

	doc.members = [row for row in doc.members if row.user != user]
	doc.save()

	return {"project": doc.name, "members": _members(doc), "unassigned": unassigned}


def _unassign_everywhere(project: str, user: str) -> int:
	"""Drop one user from every item's assignees in a project.

	Saved through the document so the controller's ToDo sync runs and their
	assignments actually disappear from "my tickets".
	"""
	count = 0
	for name in frappe.get_all("TR Item", filters={"project": project}, pluck="name"):
		item = frappe.get_doc("TR Item", name)
		if not any(row.user == user for row in item.assignees or []):
			continue
		item.assignees = [row for row in item.assignees if row.user != user]
		item.save(ignore_permissions=True)
		count += 1
	return count


@frappe.whitelist()
def search_users(project: str, query: str = "", limit: int = 10) -> list[dict]:
	"""Candidates to add to a project.

	`project` is required and write-checked rather than optional: without it this
	is an open directory of every user on the site.
	"""
	doc = _project_for_write(project)
	existing = {row.user for row in doc.members or []}

	filters: dict = {"enabled": 1, "user_type": "System User"}
	if query:
		filters["full_name"] = ["like", f"%{query}%"]

	found = frappe.get_all(
		"User",
		filters=filters,
		fields=["name", "full_name", "user_image"],
		order_by="full_name asc",
		limit_page_length=int(limit) + len(existing) + 2,
	)

	return [u for u in found if u.name not in existing and u.name != "Guest"][: int(limit)]
