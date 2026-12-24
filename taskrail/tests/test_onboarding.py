# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Onboarding: frappe derives most of it, and we report the rest.

Three of the five steps name a DocType, so `Onboarding Step.is_work_done()`
finishes them by querying it. The other two ask for a child-table row, which is
not a document and cannot be queried that way — those are reported by the
controller that does the work, and that is what most of this file guards.
"""

import frappe
from frappe.tests import IntegrationTestCase

from taskrail.api.setup import ONBOARDING, STEP_KEYS, get_setup_status
from taskrail.onboarding import STEP_ASSIGN_ITEM, STEP_INVITE_TEAM, mark_step_done
from taskrail.tests.utils import make_item, make_project, make_user


class TestOnboardingRecords(IntegrationTestCase):
	def test_the_onboarding_and_its_steps_shipped(self):
		self.assertTrue(frappe.db.exists("Module Onboarding", ONBOARDING))
		for step in STEP_KEYS:
			self.assertTrue(frappe.db.exists("Onboarding Step", step), step)

	def test_every_step_is_wired_into_the_onboarding(self):
		"""A step record that no onboarding lists is invisible, and nothing
		else would report that."""
		listed = {row.step for row in frappe.get_doc("Module Onboarding", ONBOARDING).steps}
		self.assertEqual(listed, set(STEP_KEYS))

	def test_it_is_gated_to_people_who_can_act_on_it(self):
		"""Creating a project needs Taskrail Manager, so showing the checklist
		to a plain user would be a list of things they cannot do."""
		roles = {r.role for r in frappe.get_doc("Module Onboarding", ONBOARDING).allow_roles}
		self.assertIn("Taskrail Manager", roles)


class TestReportedSteps(IntegrationTestCase):
	"""The two steps frappe cannot derive."""

	def _reopen(self, step):
		frappe.db.set_value("Onboarding Step", step, "is_complete", 0, update_modified=False)

	def test_a_second_member_finishes_invite_your_team(self):
		self._reopen(STEP_INVITE_TEAM)
		user = make_user("Taskrail User")
		make_project(members=(user,))
		self.assertTrue(frappe.db.get_value("Onboarding Step", STEP_INVITE_TEAM, "is_complete"))

	def test_a_project_of_one_does_not(self):
		"""The lead is added automatically, so a solo project has one member and
		nobody has actually been invited."""
		self._reopen(STEP_INVITE_TEAM)
		make_project()
		self.assertFalse(frappe.db.get_value("Onboarding Step", STEP_INVITE_TEAM, "is_complete"))

	def test_assigning_an_item_finishes_assign_an_item(self):
		self._reopen(STEP_ASSIGN_ITEM)
		user = make_user("Taskrail User")
		project = make_project(members=(user,))
		make_item(project.name, assignees=(user,))
		self.assertTrue(frappe.db.get_value("Onboarding Step", STEP_ASSIGN_ITEM, "is_complete"))

	def test_an_unassigned_item_does_not(self):
		self._reopen(STEP_ASSIGN_ITEM)
		make_item(make_project().name)
		self.assertFalse(frappe.db.get_value("Onboarding Step", STEP_ASSIGN_ITEM, "is_complete"))

	def test_progress_is_not_written_during_a_migrate(self):
		"""Install and migrate create records too. Recording progress then would
		mark setup done before anybody had done anything."""
		self._reopen(STEP_ASSIGN_ITEM)
		frappe.flags.in_migrate = True
		try:
			mark_step_done(STEP_ASSIGN_ITEM)
		finally:
			frappe.flags.in_migrate = False
		self.assertFalse(frappe.db.get_value("Onboarding Step", STEP_ASSIGN_ITEM, "is_complete"))

	def test_an_unknown_step_is_a_no_op(self):
		"""Somebody may delete the onboarding records; that should not start
		breaking saves."""
		mark_step_done("No Such Step")


class TestSetupStatus(IntegrationTestCase):
	def setUp(self):
		# Reset as well as restore: a test that fails midway, or a class that
		# forgets to clean up, otherwise hands the next test a session user whose
		# row was rolled back with it.
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_the_shape_the_board_checklist_reads(self):
		status = get_setup_status()
		for key in ("can_manage", "dismissed", "complete", "steps", "remaining"):
			self.assertIn(key, status)

	def test_every_step_carries_a_key_and_a_hint(self):
		"""The SPA keys off `key`, and shows `hint` as the one-line description."""
		for step in get_setup_status()["steps"]:
			self.assertIn(step["key"], STEP_KEYS.values())
			self.assertTrue(step.get("label"))
			self.assertTrue(step.get("hint"))

	def test_a_plain_user_is_not_told_to_create_a_project(self):
		"""They cannot, so the checklist hides itself for them."""
		user = make_user("Taskrail User")
		frappe.set_user(user)
		self.assertFalse(get_setup_status()["can_manage"])
