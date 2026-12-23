# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""The TR Item controller: naming, ordering, completion and the ToDo mirror.

These are the behaviours the board depends on and that nothing else guards.
"""

import frappe
from taskrail.tests.compat import IntegrationTestCase

from taskrail.constants import DEFAULT_STATE
from taskrail.tests.utils import make_item, make_project, make_user


class TestItemNaming(IntegrationTestCase):
	def test_items_are_numbered_per_project(self):
		"""The key in the name is what people type at each other in chat, so it
		has to count up inside its own project and nowhere else."""
		one, two = make_project(), make_project()
		self.assertEqual(make_item(one.name).name, f"{one.name}-1")
		self.assertEqual(make_item(one.name).name, f"{one.name}-2")
		self.assertEqual(make_item(two.name).name, f"{two.name}-1")

	def test_numbering_survives_deletion(self):
		"""Reusing a number would point old links and old chat at a new item."""
		project = make_project()
		first = make_item(project.name)
		frappe.delete_doc("TR Item", first.name, force=True, ignore_permissions=True)
		self.assertEqual(make_item(project.name).name, f"{project.name}-2")


class TestItemDefaults(IntegrationTestCase):
	def test_state_defaults(self):
		self.assertEqual(make_item(make_project().name).state, DEFAULT_STATE)

	def test_sort_order_leaves_room_to_drop_between(self):
		"""New cards land far past the last one so that dragging between two
		neighbours never has to renumber the column."""
		project = make_project()
		first = make_item(project.name, state="Todo")
		second = make_item(project.name, state="Todo")
		self.assertGreater(second.sort_order - first.sort_order, 1)

	def test_completed_at_tracks_the_state(self):
		"""Lead time is computed from this stamp, so reopening an item has to
		clear it or the item keeps a finish date it no longer has."""
		item = make_item(make_project().name)
		self.assertIsNone(item.completed_at)

		item.state = "Done"
		item.save(ignore_permissions=True)
		self.assertIsNotNone(item.completed_at)

		item.state = "In Progress"
		item.save(ignore_permissions=True)
		self.assertIsNone(item.completed_at)


class TestItemAssignees(IntegrationTestCase):
	def test_assignees_are_mirrored_into_todo(self):
		"""Frappe's own notifications and sidebar read ToDo, not our child
		table, so an assignment that never reaches ToDo is invisible."""
		user = make_user("Taskrail User")
		project = make_project(members=(user,))
		item = make_item(project.name, assignees=(user,))

		# _assign is written by the controller during on_update, so the in-memory
		# doc still holds the pre-save value. Reload or this asserts nothing.
		item.reload()
		self.assertIn(user, item.get("_assign") or "")
		self.assertTrue(
			frappe.db.exists(
				"ToDo",
				{"reference_type": "TR Item", "reference_name": item.name, "allocated_to": user, "status": "Open"},
			)
		)

	def test_removing_an_assignee_closes_the_todo(self):
		user = make_user("Taskrail User")
		project = make_project(members=(user,))
		item = make_item(project.name, assignees=(user,))
		item.reload()
		self.assertIn(user, item.get("_assign") or "", "fixture did not assign; the rest proves nothing")

		item.assignees = []
		item.save(ignore_permissions=True)
		item.reload()
		self.assertNotIn(user, item.get("_assign") or "")
		self.assertFalse(
			frappe.db.exists(
				"ToDo",
				{"reference_type": "TR Item", "reference_name": item.name, "allocated_to": user, "status": "Open"},
			)
		)

	def test_a_non_member_cannot_be_assigned(self):
		"""Assignment grants nothing by itself: letting a stranger be the
		assignee would leave work pointing at somebody who cannot open it."""
		outsider = make_user("Taskrail User")
		project = make_project()
		with self.assertRaises(frappe.ValidationError):
			make_item(project.name, assignees=(outsider,))

	def test_duplicate_assignees_collapse(self):
		user = make_user("Taskrail User")
		project = make_project(members=(user,))
		doc = frappe.get_doc({"doctype": "TR Item", "project": project.name, "title": "Twice"})
		doc.append("assignees", {"user": user})
		doc.append("assignees", {"user": user})
		doc.insert(ignore_permissions=True)
		self.assertEqual(len(doc.assignees), 1)


class TestItemHierarchy(IntegrationTestCase):
	def test_parent_must_be_in_the_same_project(self):
		"""A cross-project parent would make an item visible through a project
		its reader is not a member of."""
		here, elsewhere = make_project(), make_project()
		parent = make_item(elsewhere.name)
		with self.assertRaises(frappe.ValidationError):
			make_item(here.name, parent_item=parent.name)

	def test_an_item_cannot_be_its_own_parent(self):
		item = make_item(make_project().name)
		item.parent_item = item.name
		with self.assertRaises(frappe.ValidationError):
			item.save(ignore_permissions=True)
