"""Ship the two link fields the app needs and turn the app on once."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field

# insert_after keeps the field next to the project fields a user already knows.
ANCHORS = {
	"Quotation": "valid_till",
	"Sales Order": "project",
}


def sync_fields():
	for doctype, insert_after in ANCHORS.items():
		if frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": "project_template"}):
			continue
		if frappe.get_meta(doctype, cached=False).get_field("project_template"):
			# A later ERPNext release may ship this field itself. Do not fight it.
			continue
		create_custom_field(
			doctype,
			{
				"fieldname": "project_template",
				"label": "Project Template",
				"fieldtype": "Link",
				"options": "Project Template",
				"insert_after": insert_after,
			},
		)


def after_install():
	"""A new site starts with the switch on; a later manual off stays off."""
	sync_fields()
	frappe.db.set_single_value("Project From Sales Order Settings", "enabled", 1)
