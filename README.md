# Project From Sales Order

Creates the project for a submitted sales order, using a **project template** -- so the
project starts with its tasks instead of starting empty.

ERPNext has no link between a sales order and a project template. Its *Create -> Project*
button copies the header fields but leaves the template empty, and a template set later
never creates tasks: `Project.after_insert` is the only entry point. This app closes
exactly that gap.

## Requirements

ERPNext v15 or newer on the bench. The app declares ERPNext as a dependency, so
`bench get-app` resolves it.

## Install

```bash
bench get-app https://git.openso.de/openso/project-from-sales-order
bench --site your.site install-app project_from_sales_order
bench --site your.site migrate
```

A new site starts with the switch on. An upgrade or migration does not touch it: if you
turn it off, it stays off. An existing site that already had the app installed keeps
its current value.

## Configure

1. **Project From Sales Order Settings** -> `Enabled` (on for a new install).
2. Optional: a **Default Project Template**, used when the order names none.
3. Pick a **Project Template** on the quotation (the field is added by the app).

Then submit a sales order. The project appears with the template's tasks, linked back
from the order's *Project* field.

The template is resolved in this order:

1. `Project Template` on the sales order
2. `Project Template` on the quotation the order was created from
3. `Default Project Template` from the settings

If none resolves, no project is created. That is not an error: an order without a
template simply stays an order.

## How it behaves

- **Never blocks an order.** The project is queued after the order is committed. A
  broken template cannot keep a sales order from being submitted; the failure lands in
  the error log instead.
- **Idempotent.** An order gets one project. Amending an order does not create a second
  one.
- **Runs with the rights of the system.** Project and Task are created as Administrator,
  because a Sales User may not create either. The user who submitted the order gets read
  access to the result.
- **Estimated costing** is the net total by default (switchable to grand total in the
  settings), not the gross total.
- **Cancelling an order does not cancel the project.** That is a business decision, not
  a side effect of a hook.

## Compatibility

ERPNext v15, v16 and v17. The app touches only the sales order hook, three stable field
names and its own custom fields -- no monkeypatching, no core overrides.

The tests cover the full path:

```bash
bench --site your.site set-config allow_tests true
bench --site your.site run-tests --app project_from_sales_order
```

## Release

Bump `__version__` in `project_from_sales_order/__init__.py`, then push a tag. The
checks run first; on success the release is created with the new commits as notes.
Released versions are listed at
<https://git.openso.de/openso/project-from-sales-order/releases>.

```bash
git tag v0.1.0
git push origin v0.1.0
```

## Re-run by hand

If a job failed, the creation can be repeated safely -- it never duplicates a project:

```bash
bench --site your.site execute project_from_sales_order.api.create_project --args "['SALES-ORD-2026-00001']"
```

## License

MIT
