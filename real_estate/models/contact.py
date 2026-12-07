from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    property_type = fields.Selection([
        ('apartment', 'Apartment'),
        ('house', 'House'),
        ('villa', 'Villa'),
        ('commercial', 'Commercial'),
    ], string='Property Type', required=True)
    phone = fields.Char(required=True)
    is_tenant = fields.Boolean(string='Is Tenant')
    def toggle_active(self):
        res = super().toggle_active()
        for rec in self:
                rec.write({'comment': 'restored'})
        return res

