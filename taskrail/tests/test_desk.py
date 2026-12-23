# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""The Desk surface: workspace, charts and number cards.

Two bugs shipped from this corner, and both are guarded here. One put a Python
expression in a field the browser evaluates as JavaScript. The other compared a
date without excluding nulls, so every item with no due date counted as
overdue and the card silently returned the same number as Open Items.
"""

import glob
import json
import os

import frappe
from frappe.desk.doctype.dashboard_chart import dashboard_chart
from frappe.desk.doctype.number_card.number_card import get_result
from taskrail.tests.compat import IntegrationTestCase
from frappe.utils import add_days, today

from taskrail.tests.utils import make_item, make_project

APP = frappe.get_app_path("taskrail", "taskrail")

# Namespaces the browser actually provides to a dynamic filter. frappe.utils is
# the Python one and does not exist there.
JS_NAMESPACES = ("frappe.datetime.", "frappe.defaults.", "frappe.boot.", "frappe.session.")


def shipped(folder: str) -> list[str]:
	return sorted(json.load(open(p))["name"] for p in glob.glob(os.path.join(APP, folder, "*", "*.json")))


class TestDeskArtefactsImported(IntegrationTestCase):
	"""Charts and number cards arrive through sync_dashboards, which is a
	different pipeline from the one that imports workspaces. Either can break
	without the other noticing."""

	def test_everything_on_disk_reached_the_database(self):
		for doctype, folder in (
			("Workspace", "workspace"),
			("Module Onboarding", "module_onboarding"),
			("Onboarding Step", "onboarding_step"),
			("Dashboard Chart", "dashboard_chart"),
			("Number Card", "number_card"),
			("Sidebar", "sidebar"),
		):
			# v15's Workspace is already listed in Desk navigation; Sidebar is a
			# v16-only fixture and is deliberately ignored by v15's sync pipeline.
			if doctype == "Sidebar" and int(frappe.__version__.split(".")[0]) < 16:
				continue
			wanted = shipped(folder)
			self.assertTrue(wanted, f"nothing on disk for {folder}")
			for name in wanted:
				self.assertTrue(frappe.db.exists(doctype, name), f"{doctype} {name} did not import")


class TestWorkspaceContent(IntegrationTestCase):
	def test_every_content_block_resolves_to_a_row(self):
		"""Workspace content references its charts, cards and shortcuts by label.
		A block whose label matches nothing is dropped in silence — the widget
		simply does not appear, with no error anywhere."""
		workspace = frappe.get_doc("Workspace", "Taskrail")
		labels = (
			{row.label for row in workspace.charts}
			| {row.label for row in workspace.number_cards}
			| {row.label for row in workspace.shortcuts}
			| {row.label for row in workspace.links}
		)

		for block in json.loads(workspace.content or "[]"):
			data = block.get("data") or {}
			label = (
				data.get("chart_name")
				or data.get("number_card_name")
				or data.get("shortcut_name")
				or data.get("card_name")
			)
			if label:
				self.assertIn(label, labels, f"{block['type']} block {label!r} resolves to nothing")

	def test_the_onboarding_is_attached_through_content(self):
		"""Workspace.module_onboarding exists as a field but nothing reads it.
		The widget appears because of a content block, so that is what to check."""
		workspace = frappe.get_doc("Workspace", "Taskrail")
		blocks = json.loads(workspace.content or "[]")
		self.assertTrue(any(b.get("type") == "onboarding" for b in blocks))


class TestDynamicFilters(IntegrationTestCase):
	def test_expressions_are_javascript_not_python(self):
		"""dynamic_filters_json is eval'd in the browser. A Python expression
		here throws a TypeError on screen and the card never renders — which is
		exactly how this shipped once."""
		checked = 0
		for doctype in ("Number Card", "Dashboard Chart"):
			for name in frappe.get_all(doctype, filters={"module": "Taskrail"}, pluck="name"):
				raw = frappe.db.get_value(doctype, name, "dynamic_filters_json")
				for row in json.loads(raw or "[]"):
					expression = row[3] if isinstance(row, list) else row
					checked += 1
					self.assertNotIn(
						"frappe.utils.",
						expression,
						f"{name}: frappe.utils is Python and does not exist in the browser",
					)
					self.assertTrue(
						any(ns in expression for ns in JS_NAMESPACES),
						f"{name}: {expression!r} uses no namespace the browser provides",
					)
		self.assertTrue(checked, "no dynamic filters were examined; this test proved nothing")


class TestChartsAndCardsRender(IntegrationTestCase):
	def test_every_chart_returns_a_dataset(self):
		# v15 omits the whole payload for a Group By chart with no rows;
		# give the chart real, transaction-scoped data to aggregate.
		make_item(make_project().name)
		for name in frappe.get_all("Dashboard Chart", filters={"module": "Taskrail"}, pluck="name"):
			result = dashboard_chart.get(chart_name=name)
			self.assertIsNotNone(result.get("labels"), name)
			self.assertTrue(result.get("datasets"), name)

	def test_every_card_returns_a_number(self):
		for name in frappe.get_all("Number Card", filters={"module": "Taskrail"}, pluck="name"):
			doc = frappe.get_doc("Number Card", name)
			filters = json.loads(doc.filters_json or "[]")
			for row in json.loads(doc.dynamic_filters_json or "[]"):
				filters.append([row[0], row[1], row[2], today()])
			self.assertIsInstance(get_result(doc=doc, filters=json.dumps(filters)), (int, float))

	def test_the_chart_cache_key_is_never_populated(self):
		"""The key carries no user, so if frappe ever starts writing it, one
		person's project totals would be served to another. Nothing writes it
		today; this fails here rather than in somebody's workspace if that changes."""
		name = frappe.get_all("Dashboard Chart", filters={"module": "Taskrail"}, pluck="name")[0]
		frappe.cache.delete_value(f"chart-data:{name}")
		dashboard_chart.get(chart_name=name)
		self.assertIsNone(frappe.cache.get_value(f"chart-data:{name}"))


class TestOverdueCard(IntegrationTestCase):
	"""Frappe compares with IFNULL(target_date, '0001-01-01'), so without an
	explicit "is set" guard every undated item reads as overdue."""

	def _overdue(self) -> float:
		doc = frappe.get_doc("Number Card", "Overdue Items")
		filters = json.loads(doc.filters_json or "[]")
		filters.append(["TR Item", "target_date", "<", today()])
		return get_result(doc=doc, filters=json.dumps(filters))

	def test_it_discriminates_on_the_due_date(self):
		project = make_project()
		base = self._overdue()

		make_item(project.name, "No due date")
		self.assertEqual(self._overdue(), base, "an undated item is not overdue")

		make_item(project.name, "Due next week", target_date=add_days(today(), 7))
		self.assertEqual(self._overdue(), base, "a future due date is not overdue")

		late = make_item(project.name, "Due last week", target_date=add_days(today(), -7))
		self.assertEqual(self._overdue(), base + 1, "a past due date is overdue")

		late.state = "Done"
		late.save(ignore_permissions=True)
		self.assertEqual(self._overdue(), base, "finishing it clears it")

	def test_the_card_guards_against_null_dates_explicitly(self):
		"""If this filter is ever dropped the card still returns a plausible
		number, which is why it is asserted directly and not only behaviourally."""
		filters = json.loads(frappe.db.get_value("Number Card", "Overdue Items", "filters_json") or "[]")
		self.assertIn(["TR Item", "target_date", "is", "set"], filters)
