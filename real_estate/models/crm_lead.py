from odoo import models, fields

class CrmLead(models.Model):
    _inherit = 'crm.lead'

    property_type = fields.Selection([
        ('apartment', 'Apartment'),
        ('house', 'House'),
        ('villa', 'Villa'),
        ('commercial', 'Commercial'),
    ]) 

    phone = fields.Char(required=True)

    def toggle_active(self):
        res = super().toggle_active()
        for rec in self:
                rec.write({'description': 'restored'})
        print("name:", self.name)        
        return res