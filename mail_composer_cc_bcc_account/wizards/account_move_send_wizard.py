# Copyright 2024 Camptocamp
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
#
from odoo import Command, api, fields, models
from odoo.tools.mail import email_split


class AccountMoveSendWizard(models.TransientModel):
    _inherit = "account.move.send.wizard"

    partner_cc_ids = fields.Many2many(
        "res.partner",
        "account_move_send_wizard_res_partner_cc_rel",
        "wizard_id",
        "partner_id",
        string="Cc",
        compute="_compute_mail_partner_cc_bcc_ids",
        store=True,
        readonly=False,
    )
    partner_bcc_ids = fields.Many2many(
        "res.partner",
        "account_move_send_wizard_res_partner_bcc_rel",
        "wizard_id",
        "partner_id",
        string="Bcc",
        compute="_compute_mail_partner_cc_bcc_ids",
        store=True,
        readonly=False,
    )

    # -------------------------------------------------------------------------
    # DEFAULTS
    # -------------------------------------------------------------------------

    @api.model
    def default_get(self, fields_list):
        # EXTENDS 'base'
        results = super().default_get(fields_list)
        company = self.env.company
        partner_cc = company.default_partner_cc_ids
        if partner_cc:
            results["partner_cc_ids"] = [Command.set(partner_cc.ids)]
        partner_bcc = company.default_partner_bcc_ids
        if partner_bcc:
            results["partner_bcc_ids"] = [Command.set(partner_bcc.ids)]
        return results

    # -------------------------------------------------------------------------
    # COMPUTE METHODS
    # -------------------------------------------------------------------------
    @api.model
    def _get_default_mail_partner_ids(self, move, mail_template, mail_lang):
        if not mail_template:
            return super()._get_default_mail_partner_ids(move, mail_template, mail_lang)
        # The standard invoice wizard combines template To and Cc in mail_partner_ids.
        template = mail_template.with_context(lang=mail_lang)
        recipients = template._generate_template_recipients(
            move.ids, {"email_to", "partner_to"}, find_or_create_partners=True
        )[move._origin.id]
        partners = self.env["res.partner"].browse(recipients["partner_ids"])
        if self.env.context.get("allow_partners_without_mail"):
            return partners
        return partners.filtered("email")

    @api.depends("template_id", "lang")
    def _compute_mail_partner_cc_bcc_ids(self):
        for wizard in self:
            if wizard.template_id:
                move = wizard.move_id._origin
                values = wizard.template_id._generate_template(
                    move.ids,
                    {"email_cc", "partner_cc", "email_bcc"},
                    find_or_create_partners=True,
                )[move.id]
                wizard.partner_cc_ids = values["partner_cc_ids"]
                wizard.partner_bcc_ids = move._partner_find_from_emails_single(
                    email_split(values["email_bcc"])
                )
            else:
                wizard.partner_cc_ids = wizard.partner_bcc_ids = None

    @api.model
    def _send_mail(self, move, mail_template, **kwargs):
        kwargs.setdefault("partner_cc_ids", self.partner_cc_ids.ids)
        kwargs.setdefault("recipient_bcc_ids", self.partner_bcc_ids.ids)
        return super()._send_mail(
            move.with_context(is_from_composer=True), mail_template, **kwargs
        )
