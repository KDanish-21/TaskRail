"""Site-free onboarding adapter tests against the installed Frappe modules."""

import unittest
from unittest.mock import Mock, patch

import frappe
from frappe.desk.doctype.module_onboarding import module_onboarding
from frappe.desk.doctype.onboarding_step import onboarding_step

from taskrail import onboarding
from taskrail.api import setup


class TestOnboardingCompat(unittest.TestCase):
	def setUp(self):
		self.db = Mock()
		self.db.exists.return_value = True
		self.db.get_value.return_value = 0
		self.flags = frappe._dict()
		self.parent = Mock()
		self.parent.steps = []
		for name, value in (("db", self.db), ("flags", self.flags)):
			p = patch.object(frappe, name, value)
			p.start()
			self.addCleanup(p.stop)
		p = patch.object(frappe, "get_doc", return_value=self.parent)
		self.get_doc = p.start()
		self.addCleanup(p.stop)
		# Force the old API even when these tests run under v16.
		for module, name in ((module_onboarding, "update_completion"), (onboarding_step, "get_step_details")):
			p = patch.object(module, name, None, create=True)
			p.start()
			self.addCleanup(p.stop)

	def test_v15_reported_progress_uses_native_parent_completion(self):
		onboarding.mark_step_done(onboarding.STEP_ASSIGN_ITEM)
		self.db.set_value.assert_any_call(
			"Onboarding Step", onboarding.STEP_ASSIGN_ITEM, "is_complete", 1, update_modified=False
		)
		self.parent.check_completion.assert_called_once_with()

	def test_v15_reported_progress_reconciles_optional_for_widget(self):
		self.parent.steps = [frappe._dict(step="Log Time")]
		self.get_doc.side_effect = lambda dt, name: self.parent if dt == "Module Onboarding" else Mock(
			as_dict=Mock(return_value={"is_complete": 0, "is_skipped": 0}))
		onboarding.mark_step_done(onboarding.STEP_INVITE_TEAM)
		self.db.set_value.assert_any_call("Onboarding Step", "Log Time", "is_skipped", 1, update_modified=False)
		self.parent.check_completion.assert_called_once_with()

	def test_v15_board_derives_create_entry_without_optional_column(self):
		doc = frappe._dict(name="Create a Project", title="Make a project", description="Start here. More.",
			action="Create Entry", reference_document="TR Project", is_complete=0)
		self.get_doc.side_effect = lambda dt, name: self.parent if dt == "Module Onboarding" else Mock(as_dict=Mock(return_value=doc))
		with patch.object(frappe, "get_meta", return_value=Mock(has_field=Mock(return_value=False))), \
			patch.object(frappe, "get_all", return_value=[frappe._dict(step="Create a Project"), frappe._dict(step="Log Time")]) as rows:
			steps = setup.get_steps()
		self.assertEqual(steps, [{"key": "create_project", "step": "Create a Project", "label": "Make a project", "hint": "Start here.", "done": True}])
		self.assertNotIn("is_optional", rows.call_args.kwargs["filters"])
		self.db.exists.assert_any_call("TR Project")
		self.db.set_value.assert_any_call("Onboarding Step", "Create a Project", "is_complete", 1, update_modified=False)

	def test_lifecycle_sync_backfills_existing_data_and_skips_optional_without_completing_it(self):
		self.flags.in_migrate = True  # after_migrate still runs with this flag set
		references = {"Create a Project": "TR Project", "Create a Work Item": "TR Item", "Log Time": "TR Work Log"}
		self.parent.steps = [frappe._dict(step=step) for step in references]
		self.parent.is_complete = 0
		self.db.exists.side_effect = lambda dt, *args: dt != "TR Work Log"
		self.get_doc.side_effect = lambda dt, name: self.parent if dt == "Module Onboarding" and name == onboarding.ONBOARDING else Mock(as_dict=Mock(return_value={
			"name": name, "action": "Create Entry", "reference_document": references[name], "is_complete": 0}))
		onboarding.sync_onboarding()
		self.parent.check_completion.assert_called_once_with()
		for step in ("Create a Project", "Create a Work Item"):
			self.db.set_value.assert_any_call("Onboarding Step", step, "is_complete", 1, update_modified=False)
		self.db.set_value.assert_any_call("Onboarding Step", "Log Time", "is_skipped", 1, update_modified=False)
		self.assertFalse(any(c.args[1:3] == ("Log Time", "is_complete") for c in self.db.set_value.call_args_list))
		self.assertFalse(any(c.args[1] in ("Invite Your Team", "Assign an Item") for c in self.db.set_value.call_args_list))

	def test_document_events_ignore_migrate_import_and_install(self):
		doc = frappe._dict(doctype="TR Project")
		for flag in ("in_migrate", "in_install", "in_import"):
			self.flags[flag] = True
			onboarding.refresh_onboarding(doc)
		self.get_doc.assert_not_called()
		self.db.set_value.assert_not_called()

	def test_install_and_import_do_not_backfill(self):
		self.parent.steps = [frappe._dict(step="Log Time")]
		for flag in ("in_install", "in_import"):
			self.flags[flag] = True
			onboarding.sync_onboarding()
		self.db.set_value.assert_not_called()
		self.parent.check_completion.assert_not_called()

	def test_v15_existing_work_log_completes_optional_instead_of_skipping(self):
		self.parent.steps = [frappe._dict(step="Log Time")]
		self.get_doc.side_effect = lambda dt, name: self.parent if dt == "Module Onboarding" else Mock(
			as_dict=Mock(return_value={"is_complete": 0, "is_skipped": 0, "action": "Create Entry", "reference_document": "TR Work Log"}))
		onboarding.sync_onboarding()
		self.db.set_value.assert_any_call("Onboarding Step", "Log Time", "is_complete", 1, update_modified=False)
		self.assertFalse(any(c.args[1:3] == ("Log Time", "is_skipped") for c in self.db.set_value.call_args_list))
		self.parent.check_completion.assert_called_once_with()

	def test_v15_sync_preserves_already_completed_optional_step(self):
		self.parent.steps = [frappe._dict(step="Log Time")]
		self.get_doc.side_effect = lambda dt, name: self.parent if dt == "Module Onboarding" else Mock(
			as_dict=Mock(return_value={"is_complete": 1, "is_skipped": 0, "action": "Create Entry", "reference_document": "TR Work Log"}))
		onboarding.sync_onboarding()
		self.db.set_value.assert_not_called()
		self.parent.check_completion.assert_called_once_with()

	def test_v16_keeps_native_rollup(self):
		with patch.object(module_onboarding, "update_completion", Mock()) as update_completion:
			onboarding.mark_step_done(onboarding.STEP_ASSIGN_ITEM)
		update_completion.assert_called_once_with(onboarding.STEP_ASSIGN_ITEM)
		self.parent.check_completion.assert_not_called()

	def test_v16_skips_v15_backfill(self):
		with patch.object(onboarding_step, "get_step_details", Mock()), patch.object(onboarding_step, "is_work_done", Mock(), create=True):
			onboarding.sync_onboarding()
		self.get_doc.assert_not_called()
		self.db.set_value.assert_not_called()

	def test_real_native_v15_completion_agrees_when_optional_step_is_skipped(self):
		from types import SimpleNamespace

		steps = [SimpleNamespace(is_complete=True, is_skipped=False), SimpleNamespace(is_complete=False, is_skipped=True)]
		parent = SimpleNamespace(is_complete=False, get_steps=lambda: steps, mark_as_completed=Mock())
		with patch.object(frappe, "enqueue") as enqueue:
			completed = module_onboarding.ModuleOnboarding.check_completion(parent)
		self.assertTrue(completed)
		self.assertTrue(parent.is_complete)
		enqueue.assert_called_once_with(parent.mark_as_completed, enqueue_after_commit=True)


if __name__ == "__main__":
	unittest.main()
