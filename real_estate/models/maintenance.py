from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime, timedelta

class MaintenanceRequest(models.Model):
    _name = 'maintenance.request'
    _description = 'Property Maintenance Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    
    name = fields.Char(string='Maintenance Reference',required=True, default='New', readonly=True)
    property_id = fields.Many2one(related='lease_id.property_id', store=True)
    lease_id = fields.Many2one('real_estate.lease' , domain=[('state', '=', 'active')])
    tenant_id = fields.Many2one(related='lease_id.tenant_id', store=True)
    
    issue_type = fields.Selection([
        ('plumbing', 'Plumbing'),
        ('electrical', 'Electrical'),
        ('air_condition', 'Air Condition'),
        ('appliance', 'Appliance'),
        ('other', 'Other')
    ], required=True)
    description = fields.Text(required=True, tracking=True)
    urgency = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('emergency', 'Emergency')
    ], default='medium', required=True)
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('done', 'Completed'),
        ('cancelled', 'Cancelled')
    ], default='draft', tracking=True)
    assigned_to = fields.Many2one('res.users', string='Assigned To')
    scheduled_date = fields.Date()
    completion_date = fields.Date()
    actual_cost = fields.Float()
    preferred_date = fields.Date(string='Preferred Maintenance Date')
    tenant_phone = fields.Char(string='Tenant Contact Phone')
    total_cost = fields.Float(compute='_compute_total_cost', string='Total Cost', store=True)
    @api.depends('actual_cost')
    def _compute_total_cost(self):
        for record in self:
            record.total_cost = record.actual_cost * 1.3

    # @api.onchange('scheduled_date')
    # def _onchange_scheduled_date(self):
    #     for record in self:
    #         if record.scheduled_date and record.scheduled_date.date() != fields.Date.today():
    #             raise UserError("error")

    # def write(self, vals):
    #     if vals.get('scheduled_date'):
    #         new_date = fields.Date.to_date(vals['scheduled_date'])
    #         if new_date != fields.Date.today():
    #             raise UserError(_("Scheduled date must be today."))
    #     return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                number = self.env['ir.sequence'].next_by_code('maintenance.request')
                if not number:
                    raise UserError(_('The maintenance sequence is not configured.'))
                vals['name'] = number
        return super().create(vals_list)

    def _cron_auto_schedule(self):
        today = fields.Date.today()
        tomorrow = today + timedelta(days=1)

        records = self.search([
            ('state', '!=', 'done'),
        ])

        for rec in records:
            if not rec.scheduled_date:
                rec.write({
                    'scheduled_date': tomorrow,
                    'state': 'assigned',
                })
            elif rec.scheduled_date < today:
                rec.write({
                    'state': 'done',
                })

    @api.model
    def _cron_send_daily_maintenance_email(self):
        """Send each maintenance user a table of his assigned requests"""
        template = self.env.ref('real_estate.email_template_daily_maintenance')
        requests = self.search([('assigned_to', '!=', False)])
        for user in requests.mapped('assigned_to'):
            if not user.email:
                continue
            user_requests = self.search([('assigned_to', '=', user.id)])
            template.with_context(requests=user_requests).send_mail(user.id, force_send=True)
            for request in user_requests:
                request.message_post(
                    body=_('Email sent to maintenance user %s', user.name),
                    subtype_xmlid='mail.mt_note',
                )