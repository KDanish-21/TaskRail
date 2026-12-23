# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Guard the one place this schema can silently drift.

`TR Item.state` is a Select, so its option list lives in the DocType JSON as
well as in `taskrail/constants.py`. If they disagree, the board renders a column
no item can ever hold, or holds a value the board never shows — and nothing else
would complain.
"""

import frappe
from taskrail.tests.compat import IntegrationTestCase

from taskrail.constants import (
	DEFAULT_STATE,
	STATE_COLORS,
	STATE_SEQUENCE,
	TERMINAL_STATES,
)


class TestConstants(IntegrationTestCase):
	def test_select_options_match_the_constant(self):
		options = frappe.get_meta("TR Item").get_field("state").options.split("\n")
		self.assertEqual(options, STATE_SEQUENCE)

	def test_every_state_has_a_colour(self):
		self.assertEqual(set(STATE_COLORS), set(STATE_SEQUENCE))

	def test_default_and_terminal_states_are_real(self):
		self.assertIn(DEFAULT_STATE, STATE_SEQUENCE)
		for state in TERMINAL_STATES:
			self.assertIn(state, STATE_SEQUENCE)

	def test_default_state_is_not_terminal(self):
		"""A new item that counts as finished would corrupt every cycle-time
		metric from the moment it is created."""
		self.assertNotIn(DEFAULT_STATE, TERMINAL_STATES)

	def test_field_default_matches_the_constant(self):
		"""The JSON default is what the Desk form uses; the constant is what the
		controller uses. They have to agree."""
		self.assertEqual(frappe.get_meta("TR Item").get_field("state").default, DEFAULT_STATE)
