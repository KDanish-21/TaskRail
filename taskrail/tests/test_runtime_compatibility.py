"""Site-free regression tests against the installed Frappe query builder."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import frappe
from frappe.query_builder.builder import MariaDB, Postgres
from pypika.terms import Criterion

from taskrail.permissions import get_permission_query_conditions


class TestPermissionConditionCompatibility(unittest.TestCase):
	def test_v15_conditions_are_qualified_sql_strings(self):
		for builder, quote in ((MariaDB, "`"), (Postgres, '"')):
			with self.subTest(builder=builder.__name__), patch.object(frappe, "qb", builder), patch.object(
				frappe, "__version__", "15.117.0"
			), patch("taskrail.permissions._can_bypass", return_value=False):
				condition = get_permission_query_conditions("member@example.test", "TR Item")
				self.assertIsInstance(condition, str)
				self.assertIn(f"{quote}tabTR Item{quote}.{quote}project{quote}", condition)
				self.assertIn("member@example.test", condition)
				self.assertTrue(condition.startswith("("))
				self.assertEqual(" and ".join([condition]), condition)

	def test_v16_keeps_the_query_criterion(self):
		with patch.object(frappe, "qb", MariaDB), patch.object(frappe, "__version__", "16.0.0"), patch(
			"taskrail.permissions._can_bypass", return_value=False
		):
			self.assertIsInstance(get_permission_query_conditions("member@example.test", "TR Item"), Criterion)

	def test_bypass_does_not_add_conditions(self):
		with patch("taskrail.permissions._can_bypass", return_value=True):
			self.assertIsNone(get_permission_query_conditions("Administrator", "TR Item"))


class TestAssignmentCompatibility(unittest.TestCase):
	def test_early_v15_assignment_api(self):
		from frappe.desk.form import assign_to
		from taskrail.taskrail.doctype.tr_item.tr_item import TRItem

		legacy = SimpleNamespace(add=Mock(), remove=Mock())
		doc = SimpleNamespace(
			doctype="TR Item", name="TEST-1", title="Test",
			assignees=[SimpleNamespace(user="new@example.test")],
			get=lambda field: '["old@example.test"]',
		)
		with patch("frappe.desk.form.assign_to", legacy), patch("taskrail.onboarding.mark_step_done"):
			TRItem.sync_assignments(doc)
		legacy.add.assert_called_once()
		self.assertTrue(legacy.add.call_args.kwargs["ignore_permissions"])
		legacy.remove.assert_called_once_with("TR Item", "TEST-1", "old@example.test", ignore_permissions=True)

	def test_membership_without_read_permission_does_not_auto_share(self):
		from taskrail.taskrail.doctype.tr_item.tr_item import TRItem

		doc = SimpleNamespace(doctype="TR Item", project="TEST", assignees=[SimpleNamespace(user="no-role@example.test")])
		with patch("taskrail.permissions.get_effective_members", return_value=["no-role@example.test"]), patch.object(
			frappe, "has_permission", return_value=False
		), patch.object(frappe, "throw", side_effect=frappe.ValidationError), patch.object(frappe, "_", side_effect=lambda s: s):
			with self.assertRaises(frappe.ValidationError):
				TRItem.validate_assignees_are_members(doc)
