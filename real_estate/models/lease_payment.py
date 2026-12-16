from odoo import _, api, fields, models
from odoo.exceptions import UserError


class LeasePayment(models.Model):
    _name = 'lease.payment'
    _description = 'Lease Payment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'due_date desc, id desc'

    name = fields.Char(string='payment Reference', required=True, default='New', readonly=True)
    lease_id = fields.Many2one('real_estate.lease', string='Lease', required=True, ondelete='cascade',domain=[('state', '=', 'active')])
    due_date = fields.Date(string='Due Date', required=True, tracking=True)
    amount = fields.Float(string='Amount Due', required=True, tracking=True)
    payment_date = fields.Date(string='Payment Date', tracking=True)
    payment_method_id = fields.Many2one('payment.methods', string='Payment Method')

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to generate payment reference"""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                payment_number = self.env['ir.sequence'].next_by_code('lease.payment')
                if not payment_number:
                    raise UserError(_('The payment sequence is not configured.'))
                vals['name'] = payment_number
        return super().create(vals_list)
