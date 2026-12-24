# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""The board API — one call per screen, with scoping at every entry point."""

import frappe
from frappe.tests import IntegrationTestCase

from taskrail.api.board import (
	create_item,
	get_board,
	get_my_items,
	log_hours,
	move_item,
	update_item,
)
from taskrail.tests.utils import make_item, make_project, make_user


class TestGetBoard(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_every_state_gets_a_column_even_when_empty(self):
		"""The board renders from this response, so a missing key is a missing
		column rather than an empty one."""
		project = make_project()
		make_item(project.name, state="Todo")

		board = get_board(project.name)
		for state in board["states"]:
			self.assertIn(state.name, board["columns"])

	def test_cards_land_in_their_own_column(self):
		project = make_project()
		item = make_item(project.name, state="In Progress")

		columns = get_board(project.name)["columns"]
		self.assertIn(item.name, [i["name"] for i in columns["In Progress"]])
		self.assertEqual(columns["Backlog"], [])

	def test_a_non_member_is_refused_rather_than_shown_an_empty_board(self):
		"""An empty board and a forbidden board look identical to a user, so
		this has to raise. A silent empty list would read as 'no work yet'."""
		stranger = make_user("Taskrail User")
		project = make_project()

		frappe.set_user(stranger)
		with self.assertRaises(frappe.PermissionError):
			get_board(project.name)

	def test_an_unknown_project_is_a_clean_error(self):
		with self.assertRaises(frappe.DoesNotExistError):
			get_board("NOSUCH")


class TestMoveItem(IntegrationTestCase):
	def test_moving_changes_state_and_keeps_order(self):
		project = make_project()
		first = make_item(project.name, state="Todo")
		second = make_item(project.name, state="Todo")
		mover = make_item(project.name, state="Backlog")

		move_item(mover.name, state="Todo", prev_item=first.name, next_item=second.name)

		mover.reload()
		self.assertEqual(mover.state, "Todo")
		self.assertGreater(mover.sort_order, first.sort_order)
		self.assertLess(mover.sort_order, second.sort_order)

	def test_moving_to_a_terminal_state_stamps_completion(self):
		"""move_item saves the document rather than writing the column directly,
		so that the controller that stamps completed_at actually runs."""
		item = make_item(make_project().name, state="Todo")
		move_item(item.name, state="Done")
		item.reload()
		self.assertIsNotNone(item.completed_at)

	def test_an_unknown_state_is_refused(self):
		item = make_item(make_project().name)
		with self.assertRaises(frappe.ValidationError):
			move_item(item.name, state="Nowhere")


class TestLogHours(IntegrationTestCase):
	def test_hours_roll_up_onto_the_item(self):
		item = make_item(make_project().name)
		log_hours(item.name, 2.5)
		log_hours(item.name, 1.25)

		item.reload()
		self.assertEqual(item.logged_hours, 3.75)

	def test_deleting_a_log_takes_its_hours_back(self):
		item = make_item(make_project().name)
		result = log_hours(item.name, 4)
		frappe.delete_doc("TR Work Log", result["name"], force=True, ignore_permissions=True)

		item.reload()
		self.assertEqual(item.logged_hours or 0, 0)


class TestUpdateItem(IntegrationTestCase):
	def test_an_allowlisted_field_is_applied(self):
		item = make_item(make_project().name)
		update_item(item.name, {"title": "Renamed"})
		item.reload()
		self.assertEqual(item.title, "Renamed")

	def test_fields_outside_the_allowlist_are_refused(self):
		"""Without this, the board could rewrite sort_order, logged_hours or the
		project itself through a general-purpose update."""
		item = make_item(make_project().name)
		for field, value in (("project", "ELSEWHERE"), ("logged_hours", 99), ("item_number", 7)):
			with self.assertRaises(frappe.ValidationError):
				update_item(item.name, {field: value})


class TestCreateItem(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_a_non_member_cannot_create_into_a_project(self):
		stranger = make_user("Taskrail User")
		project = make_project()

		frappe.set_user(stranger)
		with self.assertRaises(frappe.PermissionError):
			create_item(project.name, "Sneaky")


class TestMyItems(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_my_items_returns_only_what_is_assigned_to_me(self):
		asha = make_user("Taskrail User")
		project = make_project(members=(asha,))
		mine = make_item(project.name, "Mine", assignees=(asha,))
		not_mine = make_item(project.name, "Not mine")

		frappe.set_user(asha)
		names = [i["name"] for i in get_my_items()]
		self.assertIn(mine.name, names)
		self.assertNotIn(not_mine.name, names)
