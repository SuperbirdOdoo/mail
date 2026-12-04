# Copyright 2023 Camptocamp SA
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


from odoo import api, fields, models


class MailMail(models.Model):
    _inherit = "mail.mail"

    email_bcc = fields.Char("Bcc", help="Blind Cc message recipients")
    recipient_to_ids = fields.Many2many(
        "res.partner",
        string="Direct Recipients",
        compute="_compute_recipient_to_ids",
        inverse="_inverse_recipient_to_ids",
        context={"active_test": False},
    )

    @api.depends("recipient_ids", "recipient_bcc_ids")
    def _compute_recipient_to_ids(self):
        for mail in self:
            mail.recipient_to_ids = mail.recipient_ids - mail.recipient_bcc_ids

    def _inverse_recipient_to_ids(self):
        for mail in self:
            # Bcc partners on this queue row still need their individual delivery.
            blind_recipients = mail.recipient_ids & mail.recipient_bcc_ids
            mail.recipient_ids = mail.recipient_to_ids | blind_recipients

    def _prepare_outgoing_list(self, mail_server=False, doc_to_followers=None):
        emails = super()._prepare_outgoing_list(
            mail_server=mail_server, doc_to_followers=doc_to_followers
        )
        partners_bcc = self.recipient_bcc_ids
        for email in emails:
            if email["partner_id"] and email["partner_id"] in partners_bcc:
                address = ", ".join(email["email_to"] or email["email_cc"])
                # Each copy has its own SMTP recipient. Core strips Bcc after
                # preparing the envelope and adds the visible To/Cc headers.
                email["headers"] = {
                    **email["headers"],
                    "Bcc": address,
                    "X-Odoo-Bcc": address,
                }
                email["email_to"] = []
                email["email_cc"] = []
        return emails
