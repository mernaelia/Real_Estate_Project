from odoo import models, fields, api 

class Lease(models.Model):
    _name = 'real_estate.lease'
    _description = 'Property Lease Agreement'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    name = fields.Char(string='Lease Reference', required=True, readonly=True, default='New') 
    property_id = fields.Many2one(
        'real_estate.property',
        string='Property',
        required=True,
        ondelete='cascade',  # If property deleted, delete lease too
        index=True,
        tracking=True
    )
    tenant_id = fields.Many2one(
        'real_estate.tenant',
        string='Tenant',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True
        )
    created_by = fields.Many2one(
        'res.users',
        string='Created By',
        readonly=True,
        ondelete='cascade',
        index=True,
        tracking=True
        )
    start_date = fields.Date(string='Start Date',readonly=True)
    end_date = fields.Date(string='End Date', required=True)
    monthly_rent = fields.Float(string='Monthly Rent', required=False ,readonly=True)
    deposit_paid = fields.Float(string='Deposit Paid' ,readonly=True)
    notes = fields.Text(string='Notes', tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('at_risk', 'At Risk'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True)

    def active(self):
        """Mark lease as active"""
        for record in self:
            record.write({'state': 'active'})

    def mark_draft(self):
        """Mark lease as draft"""
        for record in self:
            record.write({'state': 'draft'})
            
    def mark_at_risk(self):
        """Mark lease as at risk"""
        for record in self:
            record.write({'state': 'at_risk'})        

    def get_tenant_name(self):
        for record in self:
            record.write({'notes': record.tenant_id.name}) 

    @api.model
    def create(self, vals):
        """Override create to generate lease reference"""
        if vals.get('name', 'New') == 'New':
            vals['start_date'] = fields.Date.today()
            vals['created_by'] = self.env.user.id
            vals['name'] = self.env['ir.sequence'].next_by_code('real_estate.lease')

            if self.env.user.has_group('real_estate.group_lease_manager'):
                vals['monthly_rent'] = self.env['real_estate.property'].browse(vals.get('property_id')).price
                vals['deposit_paid'] = self.env['real_estate.property'].browse(vals.get('property_id')).price * 0.2
                vals['notes'] = f"created by {self.env.user.name}"
            elif self.env.user.has_group('real_estate.group_lease'):
                vals['monthly_rent'] = self.env['real_estate.property'].browse(vals.get('property_id')).price
                vals['deposit_paid'] = self.env['real_estate.property'].browse(vals.get('property_id')).price * 0.1
                vals['notes'] = f"created by {self.env.user.name}"

        return super(Lease, self).create(vals)
        # if vals.get('name', 'New') == 'New':
        vals['start_date'] = fields.Date.today()
        vals['name'] = self.env['ir.sequence'].next_by_code('real_estate.lease')
        # if vals.get('monthly_rent') == 0:
        #     raise ValueError("Monthly rent must be greater than 0")
        # else:
        #     vals['deposit_paid'] = vals.get('monthly_rent') * 0.1
        property_id = self.env['real_estate.property'].browse(vals.get('property_id'))
        tenant_id = self.env['real_estate.tenant'].browse(vals.get('tenant_id'))
        vals['monthly_rent'] = property_id.price
        vals['notes'] = f"Lease for {property_id.name} with tenant {tenant_id.name}"
        return super(Lease, self).create(vals)
    
    @api.model
    def write(self, vals):
        """Override"""
        for record in self:
            if 'property_id' in vals or 'tenant_id' in vals:
                property_id = self.env['real_estate.property'].browse(vals.get('property_id', record.property_id.id))
                tenant_id = self.env['real_estate.tenant'].browse(vals.get('tenant_id', record.tenant_id.id))
                vals['monthly_rent'] = property_id.price
                vals['deposit_paid'] = property_id.price * 0.1
                vals['notes'] = f"Lease for {property_id.name} with tenant {tenant_id.name}"
        return super(Lease, self).write(vals)
    


