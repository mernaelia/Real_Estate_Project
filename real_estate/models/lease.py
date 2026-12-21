from odoo import models, fields, api 
from odoo.exceptions import ValidationError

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
    monthly_rent = fields.Float(string='Monthly Rent', required=False ,)
    deposit_paid = fields.Float(string='Deposit Paid' )
    notes = fields.Text(string='Notes', tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('at_risk', 'At Risk'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True)

    duration_months = fields.Integer(string='Duration (Months)', compute='_compute_duration', store=True)
    is_active = fields.Boolean(string='Currently Active', compute='_compute_is_active')  
    payment_ids = fields.One2many('lease.payment', 'lease_id', string='Payments')
    maintenance_ids = fields.One2many('maintenance.request', 'lease_id', string='Maintenances')    
    paid_amount = fields.Float(
        string='Paid Amount',
        compute='_compute_paid_amount',
        store=True,
        readonly=True
    )
    total_maintenance_amountt =fields.Float(
        string=' Total Maintenance Amount',
        compute='_compute_total_maintenance_amount',
        store=True,

        readonly=True

    )

    next_payment_date = fields.Date(string='Last Reminder date')
    last_reminder_sent = fields.Date(string='Last Reminder Sent', readonly=True)
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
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

    def action_print_lease_summary(self):
        self.ensure_one()
        return self.env.ref('real_estate.action_report_lease_summary').report_action(self)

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

    @api.depends('start_date', 'end_date')
    def _compute_duration(self):
        """Calculate lease duration in months"""
        for record in self:
            if record.start_date and record.end_date:
                duration = record.end_date - record.start_date
                record.duration_months = int(duration.days / 30)
            else:
                record.duration_months = 0

    @api.depends('start_date', 'end_date', 'state')
    def _compute_is_active(self):
        """Check if lease is currently active"""
        today = fields.Date.today()
        for record in self:
            if record.state == 'active' and record.start_date and record.end_date:
                record.is_active = record.start_date <= today <= record.end_date
            else:
                record.is_active = False

    

    @api.onchange('monthly_rent')
    def _onchange_monthly_rent(self):
        if self.monthly_rent and not self.deposit_paid:
            self.deposit_paid = self.monthly_rent 

    @api.depends('payment_ids', 'payment_ids.amount')
    def _compute_paid_amount(self):
            for record in self:
                record.paid_amount = sum(record.payment_ids.mapped('amount'))


    @api.depends('maintenance_ids', 'maintenance_ids.total_cost')
    def _compute_total_maintenance_amount(self):
        for record in self:
            record.total_maintenance_amountt = sum(record.maintenance_ids.mapped('total_cost'))

    def send_reminder_email(self):
        template_xml_id = 'real_estate.email_template_payment_upcoming'
        if not template_xml_id:
            return
            
        template = self.env.ref(template_xml_id, raise_if_not_found=False)
        if not template:
            return

        for lease in self:
            if not lease.tenant_id.email:
                lease.message_post(body="Could not send reminder: Tenant has no email.")
                continue
            template.send_mail(lease.id, force_send=True)
            lease.last_reminder_sent = fields.Date.today()
            
    def _cron_auto_expire_leases(self):
        """Scheduled action - expire leases whose end date has passed"""
        today = fields.Date.today()
        expired_leases = self.search([
            ('end_date', '<', today),
        ])
        for lease in expired_leases:
            lease.write({'state': 'expired'})
    
    # === VALIDATION ===
    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        """Ensure end date is after start date"""
        for record in self:
            if record.start_date and record.end_date:
                if record.end_date <= record.start_date:
                    raise ValidationError("End date must be after start date")