In company form there are two fields to set default cc and bcc partners.

> ![res_company_form_default_cc_bcc](../static/img/res_company_form_default_cc_bcc.png)

In template form there are two fields to set cc and bcc emails.

> ![email_template_form_cc_bcc](../static/img/email_template_form_cc_bcc.png)

When upgrading a database that already has this addon, pass the path to
`migrations/20.0.1.0.0/pre-migrate.py` in Odoo's `--pre-upgrade-scripts`
option. This renames the existing CC partner column before Odoo 20 loads
the mail module.
