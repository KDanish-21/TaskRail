# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Create the app's roles on sites installed before they existed."""

from taskrail.install import create_roles


def execute():
	create_roles()
