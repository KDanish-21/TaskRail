# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Fixtures shared by the Taskrail suites.

Everything here inserts with `ignore_permissions=True` on purpose: these build
the world a test needs, and the tests that care about permissions set the user
themselves and go through the API.
"""

import frappe

MANAGER_ROLE = "Taskrail Manager"
USER_ROLE = "Taskrail User"


def unique(prefix: str = "T") -> str:
	"""A project key that will not collide with another test or seeded data."""
	return (prefix + frappe.generate_hash(length=4)).upper()[:6]


def make_user(*roles: str) -> str:
	email = f"{frappe.generate_hash(length=8)}@taskrail.test"
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": email.split("@")[0],
			"send_welcome_email": 0,
			"roles": [{"role": r} for r in roles],
		}
	)
	user.insert(ignore_permissions=True)
	return email


def make_project(lead: str | None = None, members: tuple = (), key: str | None = None):
	key = key or unique()
	doc = frappe.get_doc(
		{
			"doctype": "TR Project",
			"project_name": f"Project {key}",
			"project_key": key,
			"lead": lead or frappe.session.user,
		}
	)
	for user in members:
		doc.append("members", {"user": user, "role": "Member"})
	doc.insert(ignore_permissions=True)
	return doc


def make_item(project: str, title: str = "An item", **kwargs):
	assignees = kwargs.pop("assignees", ())
	doc = frappe.get_doc({"doctype": "TR Item", "project": project, "title": title, **kwargs})
	for user in assignees:
		doc.append("assignees", {"user": user})
	doc.insert(ignore_permissions=True)
	return doc
