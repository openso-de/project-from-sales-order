"""A submitted sales order becomes a project with the template's tasks."""

import frappe

try:
	from frappe.tests import IntegrationTestCase
except ImportError:  # frappe < 15.40
	from frappe.tests.utils import FrappeTestCase as IntegrationTestCase

from project_from_sales_order.api import create_project, resolve_template


class TestProjectFromSalesOrder(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = frappe.get_all("Company", pluck="name", limit=1)
		if not company:
			raise RuntimeError("This test needs a site with a company.")
		cls.company = company[0]
		cls.customer = cls.make("Customer", "PFS Customer", customer_name="PFS Customer")
		cls.item = cls.make(
			"Item",
			"PFS-SERVICE",
			item_code="PFS-SERVICE",
			item_name="PFS Service",
			item_group=frappe.get_all("Item Group", {"is_group": 0}, pluck="name")[0],
			is_stock_item=0,
			stock_uom=frappe.get_all("UOM", pluck="name")[0],
		)
		cls.task = cls.make(
			"Task", "PFS-TPL-TASK", subject="PFS Template Task", is_template=1, start=0, duration=1
		)
		cls.template = cls.make(
			"Project Template", "PFS-TPL", tasks=[{"task": cls.task.name, "subject": cls.task.subject}]
		)

	@classmethod
	def make(cls, doctype, name, **values):
		if frappe.db.exists(doctype, name):
			return frappe.get_doc(doctype, name)
		return frappe.get_doc({"doctype": doctype, "name": name, **values}).insert(ignore_permissions=True)

	def make_sales_order(self, template):
		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"company": self.company,
				"customer": self.customer.name,
				"delivery_date": frappe.utils.add_days(frappe.utils.nowdate(), 7),
				"project_template": template,
				"items": [
					{
						"item_code": self.item.name,
						"qty": 1,
						"rate": 100,
						"delivery_date": frappe.utils.add_days(frappe.utils.nowdate(), 7),
					}
				],
			}
		).insert(ignore_permissions=True)
		so.submit()
		return so

	def test_project_gets_the_template_tasks(self):
		so = self.make_sales_order(self.template.name)
		name = create_project(so.name)

		self.assertTrue(name)
		self.assertEqual(frappe.db.get_value("Project", name, "sales_order"), so.name)
		self.assertEqual(frappe.db.get_value("Project", name, "project_template"), self.template.name)
		self.assertEqual(frappe.db.get_value("Sales Order", so.name, "project"), name)
		self.assertEqual(frappe.get_all("Task", {"project": name}, pluck="subject"), ["PFS Template Task"])

	def test_second_call_creates_nothing(self):
		so = self.make_sales_order(self.template.name)
		create_project(so.name)
		create_project(so.name)
		self.assertEqual(len(frappe.get_all("Project", {"sales_order": so.name})), 1)

	def test_disabled_template_is_ignored(self):
		template = self.make(
			"Project Template",
			"PFS-TPL-OFF",
			disabled=1,
			tasks=[{"task": self.task.name, "subject": self.task.subject}],
		)
		so = frappe.get_doc({"doctype": "Sales Order", "project_template": template.name})
		settings = frappe._dict(default_project_template=None)

		self.assertIsNone(resolve_template(so, settings))

	def test_no_template_means_no_project(self):
		so = self.make_sales_order("")
		self.assertIsNone(create_project(so.name))
