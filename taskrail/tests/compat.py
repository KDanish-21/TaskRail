"""Use the framework's transaction-aware test base on both supported majors."""
try:
	from frappe.tests import IntegrationTestCase
except ImportError:
	from frappe.tests.utils import FrappeTestCase as IntegrationTestCase
