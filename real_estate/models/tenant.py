from odoo import models, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.exceptions import AccessError

class Tenant(models.Model):
    _name = 'real_estate.tenant'
    _description = 'Real Estate Tenant'
    _order = 'name asc'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    # === CORE FIELDS ===
    name = fields.Char(string='Tenant Name', required=True, index=True, tracking=True)
    email = fields.Char(string='Email', required=True, index=True, tracking=True)
    phone = fields.Char(string='Phone Number' ,tracking=True)
    mobile = fields.Char(string='Mobile Number', tracking=True)
    city = fields.Char(string='City', tracking=True)
    date_joined = fields.Date(string='Date Joined', default=fields.Date.today, readonly=True)
    date_of_birth = fields.Date(string='Date of Birth', tracking=True)
    age = fields.Integer(string='Age', readonly=True)
    notes = fields.Text(string='Notes' ,tracking=True)
    active = fields.Boolean(string='Active', default=True)
    property_type = fields.Selection([
        ('apartment', 'Apartment'),
        ('house', 'House'),
        ('villa', 'Villa'),
        ('commercial', 'Commercial'),
    ], string='Property Type', required=True, tracking=True)
    lease_ids = fields.One2many(
    'real_estate.lease',
    'tenant_id',
    string='Leases'
    )
    paid_amount = fields.Float(
    string='Paid Amount',
    compute='_compute_paid_amount'
    )

    lease_count = fields.Integer(
    string='Lease Count',
    compute='_compute_lease_count'
    )
    user_id = fields.Many2one('res.users', string='Related User', index=True)
    prefered_payment_method_id = fields.Many2one('payment.methods', string='Prefered Payment Method')
    def get_tenant_name(self):
        for record in self:
            if not self.env.user.has_group('real_estate.group_tenant_manager'):
                    raise AccessError("Only Tenant Managers can see tenants users ")             
            if (record.active is True):
                record.write({'notes': "Active"})
            else:
                record.write({'notes': record.name })
    def write(self, vals):
        if vals.get('date_of_birth'):
            birth_date = fields.Date.to_date(vals['date_of_birth'])
            age = fields.Date.today().year - birth_date.year
            if age < 20:
                raise ValidationError("Age can't be less than 20")
            vals['age'] = age
        return super(Tenant, self).write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('date_of_birth'):
                birth_date = fields.Date.to_date(vals['date_of_birth'])
                age = fields.Date.today().year - birth_date.year
                if age < 20:
                    raise ValidationError("Age can't be less than 20")
                vals['age'] = age
        return super().create(vals_list)

    def copy(self, default=None):
        if self.property_type=='villa':
            raise UserError("property type is villa, cannot duplicate")
        else:
            default = dict(default or {})
            default.update({
            'notes': 'Not villa',
            })
        return super().copy(default) 
    

    @api.depends('lease_ids.state', 'lease_ids.monthly_rent')
    def _compute_paid_amount(self):
        for record in self:
            active_leases = record.lease_ids.filtered(
                lambda l: l.state == 'active'
            )
            record.paid_amount = sum(active_leases.mapped('monthly_rent')) 

    @api.onchange('property_type')
    def _onchange_property_type(self):
        for record in self:
            if record.property_type:
                record.notes = f'property type is "{record.property_type}"'

    def _compute_lease_count(self):
        for record in self:
            record.lease_count = self.env['real_estate.lease'].search_count(
                [('tenant_id', '=', record.id)]
            )

    def action_view_leases(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('real_estate.action_lease')
        action['context'] = {'default_tenant_id': self.id}

        if len(self.lease_ids) == 1:
            form_view = [(view_id, view_type) for view_id, view_type in action['views'] if view_type == 'form']
            action['views'] = form_view or [(False, 'form')]
            action['res_id'] = self.lease_ids.id
        else:
            action['domain'] = [('id', 'in', self.lease_ids.ids)]

        return action

    def action_print_tenant_summary(self):
        self.ensure_one()
        return self.env.ref('real_estate.action_report_tenant_summary').report_action(self)



    
    _sql_constraints = [
        ('email_unique', 'UNIQUE(email)', 'Email must be unique! This email is already registered.'),
        ]
    
    @api.constrains('phone','mobile')
    def _available_from(self):
        for record in self:
            if record.phone and record.mobile:
                if record.phone == record.mobile:
                    raise ValidationError("Phone number and mobile number cant be the same")


    def action_export_excel(self):
        return {
            'type': 'ir.actions.act_url',
            'url': f'/real_estate/tenant/excel_export/{self.id}',
            'target': 'self',
        }
