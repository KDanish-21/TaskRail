# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Record-level scoping: a user sees the projects they belong to, and nothing else.

Two hooks are needed and they must agree. The query condition filters lists,
reports and the REST list routes; `has_permission` is what closes `get_doc`, the
single-record REST route, save and delete. A query condition on its own is
cosmetic, because `frappe.get_all` and every `frappe.db.*` read bypass it.

Shape follows ERPNext's Company Restriction
(`erpnext/stock/doctype/company_restriction/company_restriction.py`), which
solves the structurally identical problem of child-table membership.
"""

import frappe
from pypika.queries import QueryBuilder
from pypika.terms import Bracket, Criterion

#: Roles that see everything. `Taskrail Manager` administers projects it is not
#: a member of, which is the point of the role.
BYPASS_ROLES = frozenset({"Taskrail Manager", "System Manager", "Administrator"})

#: Holding either role is what puts Taskrail on someone's apps screen.
APP_ROLES = frozenset({"Taskrail Manager", "Taskrail User"})


def has_app_permission() -> bool:
	"""Whether Taskrail shows on the Desk apps screen, for `add_to_apps_screen`.

	This is visibility only: what anyone can actually read is decided by the
	DocType permissions and by the record scoping below.
	"""
	if frappe.session.user == "Administrator":
		return True
	return bool(APP_ROLES & set(frappe.get_roles()))

#: DocTypes carrying a `project` Link, scoped through it. `TR Item Type` is
#: deliberately absent: it is global configuration, shared by every project.
PROJECT_SCOPED_DOCTYPES = frozenset(
	{
		"TR Item",
		"TR Work Log",
		"TR Sprint",
		"TR Label",
	}
)


#: Where to recover the project when a doc's own `project` field is not yet set.
#: TR Work Log fetches `project` from its work item, and fetch_from values
#: are filled during validate — but create permission is checked before that, so
#: at that moment the field is empty and must be derived from the link instead.
PROJECT_FALLBACK = {"TR Work Log": ("work_item", "TR Item")}


def _can_bypass(user: str) -> bool:
	if user == "Administrator":
		return True
	return bool(BYPASS_ROLES & set(frappe.get_roles(user)))


def _member_projects(user: str) -> QueryBuilder:
	"""Projects the user is a member of, as a subquery rather than a fetched list.

	Kept as a subquery on purpose: materialising it would inline one string
	literal per project into every list query.
	"""
	member = frappe.qb.DocType("TR Project Member")
	return (
		frappe.qb.from_(member)
		.select(member.parent)
		.where(
			(member.parenttype == "TR Project")
			& (member.parentfield == "members")
			& (member.user == user)
		)
	)


def _led_projects(user: str) -> QueryBuilder:
	project = frappe.qb.DocType("TR Project")
	return frappe.qb.from_(project).select(project.name).where(project.lead == user)


def _visible_project_criterion(doctype: str, fieldname: str, user: str) -> Criterion:
	# Subscripted, not `.field(fieldname)`: Frappe replaces pypika's `field()`
	# method with a PseudoColumn of that name, so calling it raises TypeError.
	column = frappe.qb.DocType(doctype)[fieldname]
	return Bracket(column.isin(_member_projects(user)) | column.isin(_led_projects(user)))


def get_permission_query_conditions(user: str | None = None, doctype: str | None = None):
	"""Return SQL on v15; retain a Criterion for v16's alias-aware engine."""
	user = user or frappe.session.user
	if not doctype or _can_bypass(user):
		return None

	if doctype == "TR Project":
		condition = _visible_project_criterion(doctype, "name", user)
	elif doctype in PROJECT_SCOPED_DOCTYPES:
		condition = _visible_project_criterion(doctype, "project", user)
	else:
		return None

	if int(frappe.__version__.split(".")[0]) < 16:
		# v15 joins hook results as strings. Preserve qualification, OR grouping
		# and the active database dialect; values remain escaped by PyPika.
		return condition.get_sql(quote_char=frappe.qb._builder().QUOTE_CHAR, with_namespace=True)
	return condition


def is_project_member(project: str, user: str) -> bool:
	"""Deliberately reads past permissions: this is the check itself."""
	if not project:
		return False
	if frappe.db.get_value("TR Project", project, "lead") == user:
		return True
	return bool(
		frappe.db.exists(
			"TR Project Member",
			{"parenttype": "TR Project", "parent": project, "user": user},
		)
	)


def get_effective_members(project: str) -> list[str]:
	"""Everyone who may work on the project: its members plus its lead."""
	users = frappe.get_all(
		"TR Project Member",
		filters={"parenttype": "TR Project", "parent": project},
		pluck="user",
	)
	lead = frappe.db.get_value("TR Project", project, "lead")
	if lead and lead not in users:
		users.append(lead)
	return users


def _resolve_project(doc) -> str | None:
	project = doc.get("project")
	if project:
		return project

	fallback = PROJECT_FALLBACK.get(doc.doctype)
	if not fallback:
		return None

	fieldname, linked_doctype = fallback
	value = doc.get(fieldname)
	return frappe.db.get_value(linked_doctype, value, "project") if value else None


def has_permission(doc, ptype: str | None = None, user: str | None = None) -> bool:
	"""Mirrors the query condition for single-document access.

	Can only deny — Frappe never lets a controller grant what the role lacks.
	"""
	user = user or frappe.session.user
	if _can_bypass(user):
		return True

	if doc.doctype == "TR Project":
		if doc.get("lead") == user:
			return True
		if any(row.user == user for row in doc.get("members") or []):
			return True
		# An unsaved or partially loaded doc may not carry its child rows.
		return is_project_member(doc.name, user)

	if doc.doctype in PROJECT_SCOPED_DOCTYPES:
		return is_project_member(_resolve_project(doc), user)

	return True
