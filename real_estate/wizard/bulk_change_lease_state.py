from odoo import models, fields, api

class LeaseWizard(models.TransientModel):
    _name = 'real_estate.lease.wizard'
    _description = 'Bulk Change Lease State'

    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('at_risk', 'At Risk'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ], string='Status', required=True)

    lease_ids = fields.Many2many(
        'real_estate.lease',
        string='Leases'
    )

    def change_state(self):
        self.lease_ids.write({
            'state': self.state
        })