"""Create the project for a submitted sales order."""

import traceback

import frappe
from frappe import _

SETTINGS = "Project From Sales Order Settings"
JOB = "project_from_sales_order.api.create_project"


def enqueue_for(doc, method=None):
	"""doc_events handler for Sales Order.on_submit.

	The job is queued after the commit of the order: a broken project template
	must never keep a sales order from being submitted.
	"""
	if not frappe.db.get_single_value(SETTINGS, "enabled"):
		return
	frappe.enqueue(JOB, queue="short", enqueue_after_commit=True, sales_order=doc.name)


def create_project(sales_order):
	"""Create the project and its tasks. Safe to call twice."""
	settings = frappe.get_single(SETTINGS)
	so = frappe.get_doc("Sales Order", sales_order)

	if already_created(so):
		return

	template = resolve_template(so, settings)
	if not template:
		return

	# Project and Task need rights a sales user does not have.
	actor = frappe.session.user
	frappe.set_user("Administrator")
	try:
		project = frappe.new_doc("Project")
		project.project_name = so.name
		project.customer = so.customer
		project.company = so.company
		project.sales_order = so.name
		# Must be set before insert: Project.after_insert copies the template tasks.
		project.project_template = template
		project.estimated_costing = so.get(_costing_field(settings))
		if settings.project_type and frappe.db.exists("Project Type", settings.project_type):
			project.project_type = settings.project_type
		project.insert(ignore_permissions=True)

		if not frappe.db.get_value("Sales Order", so.name, "project"):
			frappe.db.set_value("Sales Order", so.name, "project", project.name)
		if settings.share_with_creator and actor not in ("Administrator", "Guest"):
			frappe.share.add("Project", project.name, actor, read=1)
	except Exception as error:
		frappe.log_error(
			title=_("Project from Sales Order: {0}").format(so.name),
			message=f"{error}\n\n{traceback.format_exc()}",
		)
		raise
	finally:
		frappe.set_user(actor)

	return project.name


def resolve_template(so, settings):
	"""Sales order field, then its quotation, then the default from settings."""
	for candidate in _candidates(so, settings):
		if candidate and not frappe.db.get_value("Project Template", candidate, "disabled"):
			return candidate
	return None


def already_created(so):
	"""An amended order must not get a second project."""
	for name in (so.name, so.amended_from):
		if name and frappe.db.exists("Project", {"sales_order": name}):
			return True
	return False


def _candidates(so, settings):
	yield so.get("project_template")
	for row in so.items:
		if row.get("prevdoc_docname"):
			yield frappe.db.get_value("Quotation", row.prevdoc_docname, "project_template")
			break
	yield settings.default_project_template


def _costing_field(settings):
	if settings.costing_basis == "Grand Total":
		return "base_grand_total"
	return "base_net_total"
