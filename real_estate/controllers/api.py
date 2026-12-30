from datetime import datetime
from functools import wraps
from odoo import http, fields
from odoo.exceptions import AccessError
from odoo.http import request


def error(message, status):
    return request.make_json_response({'status': 'error', 'message': message}, status=status)


def validate_token(func):
    """Identify the user from 'Authorization: Bearer <api_key>' and run as that user."""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        header = request.httprequest.headers.get('Authorization', '')
        if not header.lower().startswith('bearer '):
            return error('Missing token', 401)

        uid = request.env['res.users.apikeys']._check_credentials(
            scope='rpc', key=header[7:].strip())
        if not uid:
            return error('Invalid token', 401)

        request.update_env(user=uid)
        try:
            return func(self, *args, **kwargs)
        except AccessError:
            return error('Access denied', 403)
    return wrapper


class PropertyController(http.Controller):

    @http.route('/api/properties/<int:property_id>', type='http', auth='public', methods=['GET'], csrf=False)
    # @validate_token
    def get_property(self, property_id):
        prop = request.env['real_estate.property'].sudo().browse(property_id).exists()
        if not prop:
            return error('Property not found', 404)

        return request.make_json_response({
            'status': 'success',
            'data': {
                'id': prop.id,
                'name': prop.name,
                'description': prop.description,
                'price': prop.price,
                'state': prop.state if hasattr(prop, 'state') else ('available' if prop.available else 'rented'),
            },
        })


class TenantController(http.Controller):

    @http.route('/api/tenants/<int:tenant_id>', type='http', auth='none', methods=['GET'], csrf=False)
    @validate_token
    def get_tenant(self, tenant_id):
        tenant = request.env['real_estate.tenant'].browse(tenant_id).exists()
        if not tenant:
            return error('Tenant not found', 404)

        return request.make_json_response({
            'status': 'success',
            'data': {
                'id': tenant.id,
                'name': tenant.name,
                'email': tenant.email,
                'joined_date': fields.Date.to_string(tenant.date_joined) if tenant.date_joined else None,
            },
        })


class LeaseController(http.Controller):

    @http.route('/api/leases/<int:lease_id>', type='http', auth='none', methods=['GET'], csrf=False)
    @validate_token
    def get_lease(self, lease_id):
        lease = request.env['real_estate.lease'].browse(lease_id).exists()
        if not lease:
            return error('Lease not found', 404)

        return request.make_json_response({
            'status': 'success',
            'data': {
                'id': lease.id,
                'tenant name': lease.tenant_id.name,
                'property name': lease.property_id.name,
                'start_date': fields.Date.to_string(lease.start_date) if lease.start_date else None,
                'end_date': fields.Date.to_string(lease.end_date) if lease.end_date else None,
            },
            'maintenance_requests': lease.maintenance_ids.mapped('name'),
            'payment_requests': lease.payment_ids.mapped('name'),
        })

    @http.route('/api/tenants/<int:tenant_id>/leases', type='http', auth='none', methods=['GET'], csrf=False)
    @validate_token
    def list_tenant_leases(self, tenant_id):
        tenant = request.env['real_estate.tenant'].browse(tenant_id).exists()
        if not tenant:
            return error('Tenant not found', 404)

        leases = request.env['real_estate.lease'].search([('tenant_id', '=', tenant_id)])
        return request.make_json_response({
            'status': 'success',
            'data': [self._lease_values(lease) for lease in leases],
        })

    @http.route('/api/leases', type='http', auth='none', methods=['GET'], csrf=False)
    @validate_token
    def list_leases_by_date(self, **kwargs):
        domain = []
        try:
            for param, operator in (('from', '>='), ('to', '<=')):
                value = kwargs.get(param)
                if value:
                    datetime.strptime(value, '%Y-%m-%d')
                    domain.append(('start_date', operator, value))
        except ValueError:
            return error('Invalid date format. Use YYYY-MM-DD.', 400)

        leases = request.env['real_estate.lease'].search(domain)
        return request.make_json_response({
            'status': 'success',
            'count': len(leases),
            'data': [dict(self._lease_values(lease), tenant=lease.tenant_id.name) for lease in leases],
        })

    def _lease_values(self, lease):
        return {
            'id': lease.id,
            'name': lease.name,
            'property': lease.property_id.name,
            'start_date': fields.Date.to_string(lease.start_date) if lease.start_date else None,
            'end_date': fields.Date.to_string(lease.end_date) if lease.end_date else None,
            'monthly_rent': lease.monthly_rent,
            'state': lease.state,
        }


class ContactController(http.Controller):

    @http.route('/api/contacts/', type='http', auth='none', methods=['GET'], csrf=False)
    @validate_token
    def get_contact(self):
        tenants = request.env['res.partner'].search([('is_tenant', '=', True)])
        if not tenants:
            return error('No tenants found', 404)

        return request.make_json_response({
            'status': 'success',
            'data': {'contact_name': tenants.mapped('name')},
        })







    @http.route('/api/properties/list', type='json', auth='public', methods=['POST'], csrf=False)
    def list_properties(self, **kwargs):
        try:
            params = kwargs
            domain = []
            if params.get('min_price'):
                domain.append(('price', '>=', params['min_price']))
            if params.get('max_price'):
                domain.append(('price', '<=', params['max_price']))
            if params.get('property_type'):
                domain.append(('property_type', '=', params['property_type']))
            
            properties = request.env['real_estate.property'].sudo().search(
                domain, 
                       )
            data = []
            for prop in properties:
                data.append({
                    'id': prop.id,
                    'name': prop.name,
                    'price': prop.price,
                    'bedrooms': prop.bedrooms,
                    'property_type': prop.property_type,
                    'available': prop.available,
                })
            
            return {
                'status': 'success',
                'count': len(data),
                'data': data
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
        