# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Install-time setup.

Taskrail runs standalone. ERPNext is optional: when it is present we add link
fields so hours and costing can flow to ERPNext, and when it is absent nothing
here runs and the app is unaffected.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

#: Taskrail Manager administers projects it need not belong to; Taskrail User
#: sees only the projects they are a member of (see taskrail/permissions.py).
DEFAULT_ROLES = [
    {"role_name": "Taskrail Manager", "desk_access": 1},
    {"role_name": "Taskrail User", "desk_access": 1},
]

DEFAULT_ITEM_TYPES = [
    {"type_name": "Epic", "is_epic": 1, "color": "#8b5cf6"},
    {"type_name": "Story", "is_default": 1, "color": "#3b82f6"},
    {"type_name": "Task", "color": "#64748b"},
    {"type_name": "Bug", "color": "#ef4444"},
]

#: Added only when ERPNext is installed. Taskrail owns execution; ERPNext keeps
#: owning the money, so we link rather than duplicate its costing fields.
ERPNEXT_BRIDGE_FIELDS = {
    "Taskrail Project": [
        {
            "fieldname": "erpnext_bridge_section",
            "fieldtype": "Section Break",
            "label": "ERPNext",
            "insert_after": "description",
        },
        {
            "fieldname": "erpnext_project",
            "fieldtype": "Link",
            "label": "ERPNext Project",
            "options": "Project",
            "insert_after": "erpnext_bridge_section",
            "description": "Costing, billing and margin stay in ERPNext.",
        },
    ],
    "Taskrail Work Item": [
        {
            "fieldname": "erpnext_task",
            "fieldtype": "Link",
            "label": "ERPNext Task",
            "options": "Task",
            "insert_after": "external_id",
            "read_only": 1,
            "description": "Set when hours for this item are booked against an "
            "ERPNext Task.",
        }
    ],
}


def after_install():
    create_roles()
    create_default_item_types()
    setup_erpnext_bridge()


def create_roles():
    for role in DEFAULT_ROLES:
        if frappe.db.exists("Role", role["role_name"]):
            continue
        frappe.get_doc({"doctype": "Role", **role}).insert(ignore_permissions=True)


def create_default_item_types():
    for item_type in DEFAULT_ITEM_TYPES:
        if frappe.db.exists("Taskrail Item Type", item_type["type_name"]):
            continue
        frappe.get_doc({"doctype": "Taskrail Item Type", **item_type}).insert(
            ignore_permissions=True
        )


def setup_erpnext_bridge():
    if "erpnext" not in frappe.get_installed_apps():
        return
    create_custom_fields(ERPNEXT_BRIDGE_FIELDS, ignore_validate=True)
