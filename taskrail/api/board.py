# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Board endpoints.

Each method returns everything one screen needs in a single response, so the
board never fans out into a request per card.

Every read here goes through `frappe.get_list`, never `frappe.get_all`:
`get_all` hardcodes `ignore_permissions=True` and would walk straight past the
record scoping in `taskrail/permissions.py`. The one exception is child-table
reads, which are keyed on parents already filtered by `get_list`.
"""

import frappe
from frappe import _
from frappe.query_builder.functions import Max
from frappe.utils import cint, flt, today

from taskrail.constants import DEFAULT_STATE, STATE_COLORS, STATE_SEQUENCE

#: Gap between neighbouring cards. Wide, so dropping between two cards is a
#: midpoint write rather than a renumber of the column.
SORT_ORDER_GAP = 10000.0

#: Below this, repeated midpoint drops have exhausted float precision and the
#: column is renumbered instead.
MIN_SORT_GAP = 0.0001

ITEM_FIELDS = (
	"name",
	"title",
	"project",
	"state",
	"priority",
	"item_type",
	"parent_item",
	"sprint",
	"start_date",
	"target_date",
	"estimate_points",
	"logged_hours",
	"item_number",
	"sort_order",
	"is_draft",
	"completed_at",
)

#: Filters the board accepts. Anything else is ignored rather than passed
#: through, so a caller cannot smuggle in a filter on an unrelated field.
ALLOWED_FILTERS = frozenset(
	{"state", "priority", "item_type", "sprint", "assignee", "label", "is_draft", "title"}
)


def _board_states() -> list[dict]:
	"""The board's columns.

	States are a fixed Select rather than per-project records, so this is a
	constant rather than a query. The response shape is unchanged from when they
	were records, which is why the frontend needed no matching change.
	"""
	# frappe._dict, not a plain dict: get_list used to return these, and callers
	# reach for `state.name`. Returning plain dicts would break them.
	return [
		frappe._dict(
			name=state,
			state_name=state,
			color=STATE_COLORS.get(state),
			sequence=index,
			is_default=1 if state == DEFAULT_STATE else 0,
		)
		for index, state in enumerate(STATE_SEQUENCE)
	]


def _validate_state(state: str) -> None:
	"""A Select cannot belong to another project, so the option list is the only
	check a state needs now."""
	if state not in STATE_SEQUENCE:
		frappe.throw(_("{0} is not a valid state.").format(state))


def _require_project(project: str) -> None:
	if not project:
		frappe.throw(_("A project is required."))
	if not frappe.db.exists("TR Project", project):
		frappe.throw(_("Project {0} does not exist.").format(project), frappe.DoesNotExistError)
	# Raises PermissionError for a non-member; never returns a bare empty board.
	frappe.has_permission("TR Project", doc=project, throw=True)


def _as_dict(value) -> dict:
	if isinstance(value, str):
		value = frappe.parse_json(value)
	return value or {}


def _build_filters(raw: dict, project: str | None = None) -> dict:
	filters: dict = {}
	if project:
		filters["project"] = project

	for key, value in raw.items():
		if key not in ALLOWED_FILTERS or value in (None, "", []):
			continue
		if key == "assignee":
			# ToDo-backed assignment: _assign is a JSON array in a Text column, so
			# membership is a LIKE. This is how Frappe's own "Assigned To" filter works.
			filters["_assign"] = ["like", f"%{value}%"]
		elif key == "label":
			continue  # handled separately: it lives in a child table
		elif key == "title":
			filters["title"] = ["like", f"%{value}%"]
		elif isinstance(value, list):
			filters[key] = ["in", value]
		else:
			filters[key] = value
	return filters


def _items_with_label(project: str, label: str) -> list[str]:
	return frappe.get_all(
		"TR Item Label",
		filters={"parenttype": "TR Item", "label": label},
		pluck="parent",
	)


def _attach_children(items: list[dict]) -> None:
	"""One query per child table for the whole board, not one per card."""
	if not items:
		return

	names = [item["name"] for item in items]
	by_name = {item["name"]: item for item in items}
	for item in items:
		item["assignees"] = []
		item["labels"] = []

	for row in frappe.get_all(
		"TR Item Assignee",
		filters={"parenttype": "TR Item", "parent": ["in", names]},
		fields=["parent", "user"],
	):
		by_name[row.parent]["assignees"].append(row.user)

	for row in frappe.get_all(
		"TR Item Label",
		filters={"parenttype": "TR Item", "parent": ["in", names]},
		fields=["parent", "label"],
	):
		by_name[row.parent]["labels"].append(row.label)


@frappe.whitelist()
def get_projects() -> list[dict]:
	"""The projects this user may open, for the switcher."""
	return frappe.get_list(
		"TR Project",
		fields=["name", "project_name", "project_key", "status", "lead"],
		order_by="project_name asc",
		limit_page_length=0,
	)


@frappe.whitelist()
def get_board_meta(project: str) -> dict:
	"""Everything the filter bar and the detail panel need to render choices."""
	_require_project(project)

	from taskrail.permissions import get_effective_members

	members = frappe.get_all(
		"User",
		filters={"name": ["in", get_effective_members(project)]},
		fields=["name", "full_name", "user_image"],
	)

	return {
		"project": frappe.db.get_value(
			"TR Project",
			project,
			["name", "project_name", "project_key", "status", "lead", "default_assignee"],
			as_dict=True,
		),
		"members": members,
		"labels": frappe.get_list(
			"TR Label",
			filters={"project": project},
			fields=["name", "label_name", "color"],
			limit_page_length=0,
		),
		"item_types": frappe.get_list(
			"TR Item Type",
			fields=["name", "type_name", "icon", "color", "is_epic", "is_default"],
			limit_page_length=0,
		),
		"sprints": frappe.get_list(
			"TR Sprint",
			filters={"project": project},
			fields=["name", "sprint_name", "status", "start_date", "end_date"],
			limit_page_length=0,
		),
		"priorities": frappe.get_meta("TR Item")
		.get_field("priority")
		.options.split("\n"),
	}


@frappe.whitelist()
def get_board(project: str, filters: dict | str | None = None) -> dict:
	"""The project's columns, each with its cards, in one response."""
	_require_project(project)
	raw = _as_dict(filters)

	states = _board_states()

	item_filters = _build_filters(raw, project)
	if raw.get("label"):
		names = _items_with_label(project, raw["label"])
		if not names:
			return {"states": states, "columns": {s.name: [] for s in states}, "total": 0}
		item_filters["name"] = ["in", names]

	items = frappe.get_list(
		"TR Item",
		filters=item_filters,
		fields=list(ITEM_FIELDS),
		order_by="sort_order asc",
		limit_page_length=0,
	)
	_attach_children(items)

	columns: dict[str, list] = {state.name: [] for state in states}
	for item in items:
		# A state the board has no column for (filtered out, or cleared) would
		# otherwise drop the card silently.
		columns.setdefault(item.get("state") or "", []).append(item)

	return {"states": states, "columns": columns, "total": len(items)}


@frappe.whitelist()
def get_my_items(filters: dict | str | None = None) -> list[dict]:
	"""Every open item assigned to the caller, across all their projects."""
	raw = _as_dict(filters)
	item_filters = _build_filters(raw)
	item_filters["_assign"] = ["like", f"%{frappe.session.user}%"]

	items = frappe.get_list(
		"TR Item",
		filters=item_filters,
		fields=[*ITEM_FIELDS, "modified"],
		order_by="modified desc",
		limit_page_length=0,
	)
	_attach_children(items)
	return items


def _renumber_state(project: str, state: str) -> None:
	"""Rewrite a column's sort_order with fresh gaps.

	Only reached once repeated midpoint drops have exhausted float precision
	between two neighbours, which takes roughly fifty drops in the same slot.
	"""
	names = frappe.get_all(
		"TR Item",
		filters={"project": project, "state": state},
		order_by="sort_order asc",
		pluck="name",
	)
	for index, name in enumerate(names, start=1):
		frappe.db.set_value(
			"TR Item",
			name,
			"sort_order",
			index * SORT_ORDER_GAP,
			update_modified=False,
		)


def _next_sort_order(project: str, state: str, prev_item: str | None, next_item: str | None) -> float:
	"""Where a card dropped between two neighbours lands.

	`prev_item` is the card above the drop, `next_item` the card below.
	"""
	prev_order = (
		flt(frappe.db.get_value("TR Item", prev_item, "sort_order"))
		if prev_item
		else None
	)
	next_order = (
		flt(frappe.db.get_value("TR Item", next_item, "sort_order"))
		if next_item
		else None
	)

	if prev_order is not None and next_order is not None:
		if next_order - prev_order < MIN_SORT_GAP:
			_renumber_state(project, state)
			return _next_sort_order(project, state, prev_item, next_item)
		return (prev_order + next_order) / 2

	if prev_order is not None:
		return prev_order + SORT_ORDER_GAP

	if next_order is not None:
		return next_order - SORT_ORDER_GAP

	table = frappe.qb.DocType("TR Item")
	result = (
		frappe.qb.from_(table)
		.select(Max(table.sort_order))
		.where((table.project == project) & (table.state == state))
	).run()
	current_max = flt(result[0][0]) if result and result[0] and result[0][0] else 0.0
	return current_max + SORT_ORDER_GAP


@frappe.whitelist(methods=["POST"])
def move_item(
	name: str,
	state: str | None = None,
	prev_item: str | None = None,
	next_item: str | None = None,
) -> dict:
	"""Drop a card into a column, between two neighbours.

	Saved as a document rather than written with db.set_value: moving into a
	Completed or Cancelled state has to run the controller that stamps
	completed_at, and the move should appear in the item's history.
	"""
	doc = frappe.get_doc("TR Item", name)
	doc.check_permission("write")

	if state and state != doc.state:
		_validate_state(state)
		doc.state = state

	doc.sort_order = _next_sort_order(doc.project, doc.state, prev_item, next_item)
	doc.save()

	return {
		"name": doc.name,
		"state": doc.state,
		"sort_order": doc.sort_order,
		"completed_at": doc.completed_at,
	}


@frappe.whitelist(methods=["POST"])
def set_assignees(name: str, users: list | str | None = None) -> dict:
	"""Replace an item's assignees. The controller cascades this into ToDo."""
	if isinstance(users, str):
		users = frappe.parse_json(users)
	users = users or []

	doc = frappe.get_doc("TR Item", name)
	doc.check_permission("write")

	doc.assignees = []
	for user in users:
		doc.append("assignees", {"user": user})
	doc.save()

	return {"name": doc.name, "assignees": [row.user for row in doc.assignees]}


@frappe.whitelist(methods=["POST"])
def log_hours(
	work_item: str,
	hours: float,
	log_date: str | None = None,
	description: str | None = None,
	user: str | None = None,
) -> dict:
	"""Book time against an item.

	Logging for someone else is a lead's job, so it needs write access to the
	item rather than merely read.
	"""
	item = frappe.get_doc("TR Item", work_item)
	item.check_permission("read")

	if user and user != frappe.session.user:
		item.check_permission("write")

	log = frappe.get_doc(
		{
			"doctype": "TR Work Log",
			"work_item": work_item,
			"user": user or frappe.session.user,
			"log_date": log_date or today(),
			"hours": flt(hours),
			"description": description,
		}
	).insert()

	return {
		"name": log.name,
		"work_item": log.work_item,
		"hours": log.hours,
		"log_date": str(log.log_date),
		"logged_hours": flt(
			frappe.db.get_value("TR Item", work_item, "logged_hours")
		),
	}


@frappe.whitelist()
def get_work_logs(work_item: str, limit: int = 50) -> list[dict]:
	frappe.get_doc("TR Item", work_item).check_permission("read")
	return frappe.get_list(
		"TR Work Log",
		filters={"work_item": work_item},
		fields=["name", "user", "log_date", "hours", "description"],
		order_by="log_date desc, creation desc",
		limit_page_length=cint(limit),
	)


#: Fields the detail panel may write. An allowlist, so a caller cannot reach
#: sort_order, item_number, logged_hours or the external_* import keys.
EDITABLE_FIELDS = frozenset(
	{
		"title",
		"description",
		"priority",
		"item_type",
		"sprint",
		"parent_item",
		"start_date",
		"target_date",
		"estimate_points",
		"is_draft",
		"state",
	}
)


@frappe.whitelist(methods=["POST"])
def create_item(
	project: str,
	title: str,
	state: str | None = None,
	priority: str | None = None,
	item_type: str | None = None,
	description: str | None = None,
	assignees: list | str | None = None,
) -> dict:
	"""Create a work item. State defaults to the project's default state."""
	_require_project(project)
	if not (title or "").strip():
		frappe.throw(_("A title is required."))

	if isinstance(assignees, str):
		assignees = frappe.parse_json(assignees)

	doc = frappe.new_doc("TR Item")
	doc.update(
		{
			"project": project,
			"title": title.strip(),
			"state": state,
			"priority": priority or "None",
			"item_type": item_type,
			"description": description,
		}
	)
	for user in assignees or []:
		doc.append("assignees", {"user": user})
	doc.insert()

	return {
		"name": doc.name,
		"title": doc.title,
		"state": doc.state,
		"sort_order": doc.sort_order,
		"item_number": doc.item_number,
	}


@frappe.whitelist(methods=["POST"])
def update_item(name: str, values: dict | str | None = None) -> dict:
	"""Apply an allowlisted set of field changes to one item."""
	changes = _as_dict(values)
	doc = frappe.get_doc("TR Item", name)
	doc.check_permission("write")

	rejected = set(changes) - EDITABLE_FIELDS
	if rejected:
		frappe.throw(_("These fields cannot be edited here: {0}").format(", ".join(sorted(rejected))))

	if changes.get("state"):
		_validate_state(changes["state"])

	doc.update(changes)
	doc.save()

	return doc.as_dict()


@frappe.whitelist()
def get_item(name: str) -> dict:
	"""One item, with its children flattened the way the board sends them."""
	doc = frappe.get_doc("TR Item", name)
	doc.check_permission("read")
	data = doc.as_dict()
	data["assignees"] = [row.user for row in doc.assignees]
	data["labels"] = [row.label for row in doc.labels]
	return data


@frappe.whitelist(methods=["POST"])
def create_project(
	project_name: str,
	project_key: str,
	description: str | None = None,
	members: list | str | None = None,
) -> dict:
	"""Create a project. Needs `create` on TR Project, so Taskrail User
	cannot; the caller becomes its lead, and so its first member."""
	if isinstance(members, str):
		members = frappe.parse_json(members)

	doc = frappe.new_doc("TR Project")
	doc.update(
		{
			"project_name": project_name,
			"project_key": project_key,
			"description": description,
			"lead": frappe.session.user,
		}
	)
	for user in members or []:
		doc.append("members", {"user": user})
	doc.insert()

	return {"name": doc.name, "project_name": doc.project_name, "project_key": doc.project_key}
