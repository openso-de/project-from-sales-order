app_name = "project_from_sales_order"
app_title = "Project From Sales Order"
app_publisher = "openso"
app_description = "Creates the project from a sales order's project template, with its tasks."
app_email = "admin@openso.de"
app_license = "mit"

required_apps = ["erpnext"]

# The project is created after the sales order has been committed, so a failure
# here can never block or roll back the order itself.
doc_events = {
	"Sales Order": {
		"on_submit": "project_from_sales_order.api.enqueue_for",
	}
}

# The "Project Template" link fields on Quotation and Sales Order.
after_install = "project_from_sales_order.install.after_install"
after_migrate = "project_from_sales_order.install.sync_fields"
