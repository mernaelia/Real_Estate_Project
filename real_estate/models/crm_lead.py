from odoo import models, fields
from odoo.exceptions import UserError
class CrmLead(models.Model):

    _inherit = 'crm.lead'

    property_type = fields.Selection([
        ('apartment', 'Apartment'),
        ('house', 'House'),
        ('villa', 'Villa'),
        ('commercial', 'Commercial'),
    
    ]) 
    is_tenant_created = fields.Boolean(string="Is Tenant Created", default=False)
    phone = fields.Char(required=True)

    def toggle_active(self):
        res = super().toggle_active()
        for rec in self:
                rec.write({'description': 'restored'})
        print("name:", self.name)        
        return res
    
    def create_tenant(self):
        tenant = self.env['real_estate.tenant'].create({
            'name': self.name,
            'property_type': self.property_type,
            'email': self.email_from,
            'phone': self.phone,
        })
        self.is_tenant_created = True
        return tenant
    def write(self, vals):        
        if vals.get('expected_revenue') > 5000:
            vals['description'] = f"Expected Revenue: {vals['expected_revenue']}"
        else:
            raise UserError("Expected Revenue must be greater than 5000")
        print("self.expected_revenue:", self.expected_revenue)
        print("vals.expected_revenue:", vals.get('expected_revenue'))
        return super(CrmLead, self).write(vals)