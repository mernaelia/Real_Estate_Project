from odoo import models, fields

class PaymentMethod(models.Model):
    _name = 'payment.methods'

    name = fields.Char(string='Payment Method', required=True, default='New')
    active = fields.Boolean(string='Active', default=True)