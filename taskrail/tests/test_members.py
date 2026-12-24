# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Membership management, which is the only way to grant access."""

import frappe
from frappe.tests import IntegrationTestCase

from taskrail.api.members import add_member, get_members, remove_member, search_users
from taskrail.tests.utils import make_item, make_project, make_user


class TestMembers(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_adding_and_listing(self):
		user = make_user("Taskrail User")
		project = make_project()

		result = add_member(project.name, user)
		self.assertTrue(result["added"])
		self.assertIn(user, [m["user"] for m in get_members(project.name)])

	def test_adding_twice_is_not_an_error(self):
		"""The UI can double-submit; a second add should be a no-op rather than
		a duplicate row or a traceback."""
		user = make_user("Taskrail User")
		project = make_project()
		add_member(project.name, user)
		self.assertFalse(add_member(project.name, user)["added"])

	def test_an_unknown_user_is_refused(self):
		project = make_project()
		with self.assertRaises(frappe.ValidationError):
			add_member(project.name, "nobody@taskrail.test")

	def test_the_lead_cannot_be_removed(self):
		"""Removing the lead would leave a project nobody is responsible for,
		and the controller would immediately add them back."""
		lead = make_user("Taskrail Manager")
		project = make_project(lead=lead)
		with self.assertRaises(frappe.ValidationError):
			remove_member(project.name, lead)

	def test_removing_someone_takes_their_assignments(self):
		"""Assignees are only validated on save, so an assignment left behind
		would keep showing them work in a project they can no longer open."""
		user = make_user("Taskrail User")
		project = make_project(members=(user,))
		item = make_item(project.name, assignees=(user,))

		result = remove_member(project.name, user)
		self.assertEqual(result["unassigned"], 1)

		item.reload()
		self.assertEqual([r.user for r in item.assignees], [])
		self.assertNotIn(user, item.get("_assign") or "")

	def test_removing_a_non_member_is_refused(self):
		project = make_project()
		stranger = make_user("Taskrail User")
		with self.assertRaises(frappe.ValidationError):
			remove_member(project.name, stranger)


class TestSearchUsers(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_existing_members_are_not_offered_again(self):
		user = make_user("Taskrail User")
		project = make_project(members=(user,))
		self.assertNotIn(user, [u["name"] for u in search_users(project.name, limit=50)])

	def test_a_disabled_user_is_not_offered(self):
		user = make_user("Taskrail User")
		frappe.db.set_value("User", user, "enabled", 0)
		project = make_project()
		self.assertNotIn(user, [u["name"] for u in search_users(project.name, limit=50)])
