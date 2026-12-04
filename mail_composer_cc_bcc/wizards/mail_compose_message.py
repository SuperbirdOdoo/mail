# Copyright 2023 Camptocamp
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import itertools

from odoo import Command, api, fields, models, tools


class MailComposeMessage(models.TransientModel):
    _inherit = "mail.compose.message"

    partner_bcc_ids = fields.Many2many(
        "res.partner",
        "mail_compose_message_res_partner_bcc_rel",
        "wizard_id",
        "partner_id",
        string="Bcc",
        compute="_compute_partner_cc_bcc_ids",
        readonly=False,
        store=True,
    )

    # ------------------------------------------------------------
    # SET DEFAULT VALUES FOR CC, BCC
    # ------------------------------------------------------------

    @api.model
    def default_get(self, fields_list):
        company = self.env.company
        res = super().default_get(fields_list)
        mode = res.get("composition_mode") or self.env.context.get("default_composition_mode")
        if (
            mode == "mass_mail"
            or self.env.context.get("default_subtype_xmlid") == "mail.mt_note"
            or self.env.context.get("default_message_id")
        ):
            return res
        partner_cc = company.default_partner_cc_ids
        if partner_cc and "partner_cc_ids" in fields_list:
            defaults = self.new({"partner_cc_ids": res.get("partner_cc_ids") or []})
            partner_cc = defaults.partner_cc_ids._origin | partner_cc
            res["partner_cc_ids"] = [Command.set(partner_cc.ids)]
        partner_bcc = company.default_partner_bcc_ids
        if partner_bcc and "partner_bcc_ids" in fields_list:
            res["partner_bcc_ids"] = [Command.set(partner_bcc.ids)]
        return res

    @api.depends(
        "composition_mode", "model", "parent_id", "res_domain", "res_ids", "template_id"
    )
    def _compute_partner_cc_bcc_ids(self):
        for composer in self:
            if (
                composer.template_id
                and composer.composition_mode == "comment"
                and not composer.composition_batch
            ):
                res_ids = composer._evaluate_res_ids() or [0]
                rendered_values = composer._generate_template_for_composer(
                    res_ids,
                    {"email_bcc"},
                    allow_suggested=False,
                    find_or_create_partners=False,
                )[res_ids[0]]
                composer._set_partner_ids_from_mails(
                    rendered_values.get("email_bcc"), "partner_bcc_ids"
                )
            elif composer.parent_id and composer.composition_mode == "comment":
                composer.partner_bcc_ids = composer.parent_id.recipient_bcc_ids
            elif not composer.template_id:
                composer.partner_bcc_ids = self.env.company.default_partner_bcc_ids

    def _compute_recipient_partners(self):
        for composer in self:
            previous_cc = composer.partner_cc_ids
            super(MailComposeMessage, composer)._compute_recipient_partners()
            if composer.composition_mode != "comment" or composer.subtype_is_log:
                continue
            if composer.template_id and not composer.composition_batch:
                composer.partner_cc_ids = previous_cc | composer.partner_cc_ids
            elif not composer.template_id and not composer.parent_id:
                composer.partner_cc_ids |= self.env.company.default_partner_cc_ids

    def _set_partner_ids_from_mails(self, email_field, partner_field):
        if email_field:
            mails = tools.email_split(email_field)
            partner_ids = self.env["res.partner"]._find_or_create_from_emails(
                mails,
                additional_values={
                    email: {
                        "company_id": self.record_company_id.id,
                    }
                    for email in itertools.chain(mails, [False])
                },
            )
            if not isinstance(partner_ids, list):
                partner_ids = [partner_ids]
            for partner_id in partner_ids:
                setattr(self, partner_field, [(4, partner_id.id)])

    # ------------------------------------------------------------
    # RENDERING / VALUES GENERATION
    # ------------------------------------------------------------

    def _prepare_mail_values_static(self):
        values = super()._prepare_mail_values_static()
        if (
            self.composition_mode == "comment"
            and not self.subtype_is_log
            and self.message_type != "notification"
            and not self.env.context.get("skip_adding_cc_bcc")
        ):
            values["recipient_bcc_ids"] = self.partner_bcc_ids.ids
        return values

    # ------------------------------------------------------------
    # ACTIONS
    # ------------------------------------------------------------

    def _action_send_mail_comment(self, res_ids):
        """Add context is_from_composer"""
        self = self.with_context(is_from_composer=True)
        return super()._action_send_mail_comment(res_ids)

    def _prepare_schedule_message_post_values(self, post_values):
        values = super()._prepare_schedule_message_post_values(post_values)
        values["send_context"]["is_from_composer"] = True
        return values
