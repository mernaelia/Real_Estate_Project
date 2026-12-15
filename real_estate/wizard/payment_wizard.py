from odoo import models, fields, api

class PaymentWizard(models.TransientModel):
    _name = 'payment.wizard'
    _description = 'Payment Wizard'
    
    name = fields.Char(string='payment Reference', required=True, default='New', readonly=True)
    lease_id = fields.Many2one('real_estate.lease', string='Lease', required=True, ondelete='cascade',domain=[('state', '=', 'active')])
    due_date = fields.Date(string='Due Date', required=True, tracking=True)
    amount = fields.Float(string='Amount Due', required=True, tracking=True)
    payment_date = fields.Date(string='Payment Date', tracking=True)
    payment_method_id = fields.Many2one('payment.methods', string='Payment Method')
    tenant_phone = fields.Char()
    
    def action_submit_request(self):
        self.ensure_one()
        
        PaymentWizard = self.env['payment.wizard'].create({
            'lease_id': self.lease_id.id,
            'due_date': self.due_date,
            'amount': self.amount,
            'payment_date': self.payment_date,
            'payment_method_id': self.payment_method_id,
            'tenant_phone': self.tenant_phone,
                            })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'payment.wizard',
            'res_id': PaymentWizard.id,
            'views': [(False, 'form')],
            'target': 'current',}