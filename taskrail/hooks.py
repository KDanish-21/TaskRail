app_name = "taskrail"
app_title = "Taskrail"
app_publisher = "Danish Khan"
app_description = "Agile work item and project tracking for Frappe"
app_email = "danish.prof21@gmail.com"
app_license = "agpl-3.0"

# Send non-GET requests for this app's endpoints as native `application/json`
# bodies instead of form-encoded, per-key JSON-stringified values.
use_json_request_body = True

# Apps
# ------------------

# required_apps = []

# Taskrail on the Desk apps screen. The route is the workspace, not the board:
# the workspace carries the onboarding, the charts and a shortcut to the board,
# so it is the app's front door.
#
# `logo` is deliberately absent until there is an asset to point at, and
# `has_permission` names a function that exists — frappe/apps.py:69-72 swallows
# the exception from a bad path and silently hides the app, which is a long way
# to look for a typo.
add_to_apps_screen = [
	{
		"name": "taskrail",
		"title": "Taskrail",
		"route": "/app/taskrail",
		"has_permission": "taskrail.permissions.has_app_permission",
		"sequence_id": 20,
	}
]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `taskrail/dock/taskrail/taskrail.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/taskrail/css/taskrail.css"
# app_include_js = "/assets/taskrail/js/taskrail.js"

# include js, css files in header of web template
# web_include_css = "/assets/taskrail/css/taskrail.css"
# web_include_js = "/assets/taskrail/js/taskrail.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "taskrail/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "taskrail/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Setup Wizard
# ------------

# open a fresh site's setup in this app's own UI instead of the desk wizard.
# must be a non-desk route (not under /desk or /app); to customize setup within
# desk, use setup_wizard_stages / setup_wizard_complete instead.
# setup_wizard_url = "/taskrail/setup"

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "taskrail.utils.jinja_methods",
# 	"filters": "taskrail.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "taskrail.install.before_install"
after_install = "taskrail.install.after_install"
after_migrate = "taskrail.onboarding.sync_onboarding"

# v15 cannot derive Create Entry onboarding steps from their records, so
# reconcile v15 progress on insert. The adapter is a no-op on v16.
doc_events = {
	"TR Project": {"after_insert": "taskrail.onboarding.refresh_onboarding"},
	"TR Item": {"after_insert": "taskrail.onboarding.refresh_onboarding"},
	"TR Work Log": {"after_insert": "taskrail.onboarding.refresh_onboarding"},
}

# Uninstallation
# ------------

# before_uninstall = "taskrail.uninstall.before_uninstall"
# after_uninstall = "taskrail.uninstall.after_uninstall"

# Disable / Enable
# ----------------
# Called when this app is logically disabled or re-enabled on a site,
# without uninstalling it. Use this to hide/restore fields this app adds
# to other apps' doctypes.

# before_disable = "taskrail.uninstall.before_disable"
# after_disable = "taskrail.uninstall.after_disable"
# before_enable = "taskrail.install.before_enable"
# after_enable = "taskrail.install.after_enable"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "taskrail.utils.before_app_install"
# after_app_install = "taskrail.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "taskrail.utils.before_app_uninstall"
# after_app_uninstall = "taskrail.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "taskrail.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "taskrail.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "taskrail.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["taskrail.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# Website
# -------
# The board is a single-page app: every path under /taskrail is served by the
# same page, and vue-router takes it from there.

website_route_rules = [
	{"from_route": "/taskrail/<path:app_path>", "to_route": "taskrail"},
]

#: Both hooks are required and must agree. The query condition filters lists,
#: reports and the REST list routes; has_permission closes get_doc, the
#: single-record REST route, save and delete.
_SCOPED_DOCTYPES = (
	"TR Project",
	"TR Item",
	"TR Work Log",
	"TR Sprint",
	"TR Label",
)

permission_query_conditions = {
	doctype: "taskrail.permissions.get_permission_query_conditions"
	for doctype in _SCOPED_DOCTYPES
}

has_permission = {doctype: "taskrail.permissions.has_permission" for doctype in _SCOPED_DOCTYPES}

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"taskrail.tasks.all"
# 	],
# 	"daily": [
# 		"taskrail.tasks.daily"
# 	],
# 	"hourly": [
# 		"taskrail.tasks.hourly"
# 	],
# 	"weekly": [
# 		"taskrail.tasks.weekly"
# 	],
# 	"monthly": [
# 		"taskrail.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "taskrail.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "taskrail.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "taskrail.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "taskrail.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["taskrail.utils.before_request"]
# after_request = ["taskrail.utils.after_request"]

# Job Events
# ----------
# before_job = ["taskrail.utils.before_job"]
# after_job = ["taskrail.utils.after_job"]

# after_file_upload = ["taskrail.utils.after_file_upload"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"taskrail.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
export_python_type_annotations = True

# Require all whitelisted methods to have type annotations
require_type_annotated_api_methods = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

