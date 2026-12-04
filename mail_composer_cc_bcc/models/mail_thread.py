# Copyright 2023 Camptocamp
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class MailThread(models.AbstractModel):
    _inherit = "mail.thread"

    # ------------------------------------------------------------
    # MAIL.MESSAGE HELPERS
    # ------------------------------------------------------------

    def _get_message_create_valid_field_names(self):
        """
        add cc and bcc field to create record in mail.mail
        """
        field_names = super()._get_message_create_valid_field_names()
        field_names.update({"recipient_cc_ids", "recipient_bcc_ids"})
        return field_names

    # ------------------------------------------------------
    # NOTIFICATION API
    # ------------------------------------------------------

    def _notify_by_email_get_base_mail_values(
        self, message, recipients_data, additional_values=None
    ):
        partners_bcc = message.sudo().recipient_bcc_ids
        if partners_bcc:
            # Core uses this list to build the visible reply-all headers.
            bcc_ids = set(partners_bcc.ids)
            recipients_data = [r for r in recipients_data if r["id"] not in bcc_ids]
        values = super()._notify_by_email_get_base_mail_values(
            message, recipients_data, additional_values=additional_values
        )
        if partners_bcc:
            values["email_bcc"] = ", ".join(
                partners_bcc.filtered("email").mapped("email_formatted")
            )
        return values

    def _notify_get_recipients(self, message, **kwargs):
        recipients = super()._notify_get_recipients(message, **kwargs)
        message_sudo = message.sudo()
        bcc_ids = set(message_sudo.recipient_bcc_ids.ids)
        if not bcc_ids or self.env.context.get("skip_adding_cc_bcc"):
            return recipients

        bcc_ids.difference_update(r["id"] for r in recipients)
        if kwargs.get("skip_existing"):
            bcc_ids.difference_update(message_sudo.notified_partner_ids.ids)
        if bcc_ids:
            bcc_data = self.env["mail.followers"]._get_recipient_data(
                None, message_sudo.message_type, message_sudo.subtype_id.id, bcc_ids
            )[0]
            recipients.extend(r for r in bcc_data.values() if r["active"])
        return recipients

    def _notify_get_recipients_classify(
        self, message, recipients_data, model_description
    ):
        groups = super()._notify_get_recipients_classify(
            message, recipients_data, model_description
        )
        if (
            len(groups) < 2
            or not self.env.context.get("is_from_composer")
            or self.env.context.get("skip_adding_cc_bcc")
            or message.message_type not in ("comment", "auto_comment", "user_notification")
        ):
            return groups

        shared = next(
            (group for group in groups if group["notification_group_name"] == "customer"),
            None,
        )
        if shared is None:
            # A portal or internal group's access button is specific to its recipients.
            shared = self._notify_get_recipients_groups_fillup(
                [("customer", lambda recipient: True, {"has_button_access": False})],
                message,
                model_description,
            )[0][2]
        for key in (
            "recipients_ids", "recipients_cc_ids", "recipients_emails", "recipients_data"
        ):
            shared[key] = [item for group in groups for item in group[key]]
        return [shared]
