# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

#rom odoo.tools.sql import column_exists, rename_column


#def migrate(cr, version):
    # Core mail now uses this same relation for mail.message.partner_cc_ids.
    #relation = "mail_message_res_partner_cc_rel"
    #if column_exists(cr, relation, "parent_id"):
    #    rename_column(cr, relation, "parent_id", "res_partner_id")
