# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Record scoping: membership is the only thing that grants access.

This is the security boundary of the whole app, so it is tested from the
outside — set the user, call the same functions the UI calls, and look at what
comes back.
"""

import frappe
from frappe.tests import IntegrationTestCase

from taskrail.permissions import has_permission, is_project_member
from taskrail.tests.utils import make_item, make_project, make_user


class TestProjectScoping(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_members_see_their_own_projects_and_no_others(self):
		asha, ben = make_user("Taskrail User"), make_user("Taskrail User")
		here, theirs = make_project(members=(asha,)), make_project(members=(ben,))
		mine, yours = make_item(here.name, "Mine"), make_item(theirs.name, "Yours")

		frappe.set_user(asha)
		visible = frappe.get_list("TR Item", pluck="name")
		self.assertIn(mine.name, visible)
		self.assertNotIn(yours.name, visible)

	def test_a_user_in_no_project_sees_nothing(self):
		stranger = make_user("Taskrail User")
		item = make_item(make_project().name)

		frappe.set_user(stranger)
		self.assertNotIn(item.name, frappe.get_list("TR Item", pluck="name"))

	def test_a_manager_sees_every_project(self):
		manager = make_user("Taskrail Manager")
		one, two = make_item(make_project().name), make_item(make_project().name)

		frappe.set_user(manager)
		visible = frappe.get_list("TR Item", pluck="name")
		self.assertIn(one.name, visible)
		self.assertIn(two.name, visible)

	def test_work_logs_are_scoped_through_their_item(self):
		"""TR Work Log has no project field of its own, so its scoping has to
		reach the project through work_item. If that fallback breaks, hours leak."""
		stranger = make_user("Taskrail User")
		item = make_item(make_project().name)
		log = frappe.get_doc(
			{"doctype": "TR Work Log", "work_item": item.name, "hours": 1, "user": "Administrator"}
		).insert(ignore_permissions=True)

		frappe.set_user(stranger)
		self.assertNotIn(log.name, frappe.get_list("TR Work Log", pluck="name"))

	def test_reading_one_document_is_checked_too(self):
		"""A query condition only filters lists. Opening a record by name goes
		through has_permission, and both are needed."""
		stranger = make_user("Taskrail User")
		item = make_item(make_project().name)

		frappe.set_user(stranger)
		self.assertFalse(has_permission(frappe.get_doc("TR Item", item.name), "read", stranger))


class TestMembershipHelpers(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_the_lead_is_always_a_member(self):
		"""Leads are not listed in members by hand anywhere in the UI, so if the
		controller stopped adding them they would lose access to their own project."""
		lead = make_user("Taskrail Manager")
		project = make_project(lead=lead)
		self.assertTrue(is_project_member(project.name, lead))

	def test_get_all_does_not_apply_scoping(self):
		"""Documented on purpose: frappe.get_all ignores permission query
		conditions. Any new code path that uses it is a leak, and this test is
		here so that fact is written down somewhere executable."""
		stranger = make_user("Taskrail User")
		item = make_item(make_project().name)

		frappe.set_user(stranger)
		self.assertNotIn(item.name, frappe.get_list("TR Item", pluck="name"))
		self.assertIn(item.name, frappe.get_all("TR Item", pluck="name"))
