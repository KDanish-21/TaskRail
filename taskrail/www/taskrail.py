# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Server context for the board SPA.

The built template iterates `boot` and assigns each key onto `window`, which is
how `csrf_token` reaches frappe-ui: without it every POST from the board is
rejected, since the session is cookie-based.
"""

import frappe

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/taskrail"
		raise frappe.Redirect

	csrf_token = frappe.sessions.get_csrf_token()
	# get_csrf_token writes the token into the session, and a GET does not
	# commit on its own, so the token the page ships would not be the one the
	# next request is checked against.
	frappe.db.commit()

	context.boot = {
		"csrf_token": csrf_token,
		"sitename": frappe.local.site,
		"user": frappe.session.user,
	}
	return context
