import odoo
from odoo import http, fields
from odoo.http import request
import json
import hmac
from functools import wraps
TOKEN ='f852f5f7f3b8f669f6b428b5fba593de7311a0a0'

class RealEstateAPI(http.Controller):

   @http.route('/api/properties/<int:property_id>', type='http', auth='public', methods=['GET'], csrf=False)
    # @validate_token
   def get_property(self, property_id):

        try:
            prop = request.env['real_estate.property'].sudo().browse(property_id)
            
            if not prop.exists():
                return request.make_response(
                    json.dumps({'status': 'error', 'message': 'Property not found'}),
                    headers={'Content-Type': 'application/json'}
                )
            data = {
                'status': 'success',
                'data': {
                    'id': prop.id,
                    'name': prop.name,
                    'description': prop.description,
                    'price': prop.price,
                    'state': prop.state if hasattr(prop, 'state') else ('available' if prop.available else 'rented')
                }
            }
            return request.make_response(
                json.dumps(data),
                headers={'Content-Type': 'application/json'}
            )
        except Exception as e:
            return request.make_response(
                json.dumps({'status': 'error', 'message': str(e)}),
                headers={'Content-Type': 'application/json'}
            )

class TenantController(http.Controller):

    @http.route('/api/tenants/<int:tenant_id>', type='http', auth='public', methods=['GET'], csrf=False)
    def get_tenant(self, tenant_id):
        tenant = request.env['real_estate.tenant'].sudo().browse(tenant_id)
        if not tenant.exists():
            return request.make_response(
                json.dumps({'status': 'error', 'message': 'Tenant not found'}),
                status=404,
                headers={'Content-Type': 'application/json'},
            )

        data = {
            'status': 'success',
            'data': {
                'id': tenant.id,
                'name': tenant.name,
                'email': tenant.email,
                'joined_date': fields.Date.to_string(tenant.date_joined) if tenant.date_joined else None,
            },
        }
        return request.make_response(
            json.dumps(data),
            headers={'Content-Type': 'application/json'},
        )


class LeaseController(http.Controller):

    @http.route('/api/leases/<int:lease_id>', type='http', auth='public', methods=['GET'], csrf=False)
    def get_lease(self, lease_id):
        leases = request.env['real_estate.lease'].sudo().browse(lease_id)
        if not leases.exists():
            return request.make_response(
                json.dumps({'status': 'error', 'message': 'lease not found'}),
                status=404,
                headers={'Content-Type': 'application/json'},
            )

        data = {
            'status': 'success',
            'data': {
                'id': leases.id,
                'tenant name': leases.tenant_id.name,
                'property name': leases.property_id.name,
                'start_date': str(leases.start_date) if leases.start_date else None,
                'end_date': str(leases.end_date) if leases.end_date else None,
            },
            'maintenance_requests': leases.maintenance_ids.mapped('name'),
            'payment_requests': leases.payment_ids.mapped('name'),
        },
        
        return request.make_response(
            json.dumps(data),
            headers={'Content-Type': 'application/json'},
        )


class ContactController(http.Controller):

    @http.route('/api/contacts/', type='http', auth='public', methods=['GET'], csrf=False)
    def get_contact(self):
        tenants = request.env['res.partner'].sudo().search([('is_tenant', '=', True)])
        if not tenants:
            return request.make_response(
                json.dumps({'status': 'error', 'message': 'No tenants found'}),
                status=404,
                headers={'Content-Type': 'application/json'},
            )

        data = {
            'status': 'success',
            'data': {
                'contact_name': tenants.mapped('name'),
            },
        }

        return request.make_response(
            json.dumps(data),
            headers={'Content-Type': 'application/json'},
        )



    @http.route('/api/tenants/<int:tenant_id>/leases', type='http', auth='none', methods=['GET'], csrf=False)
    def list_tenant_leases(self, tenant_id):
        authorization_token = request.httprequest.headers.get('Authorization', '')
        print(authorization_token)
        if authorization_token != f'Bearer {TOKEN}':
            return request.make_json_response({'status': 'error', 'message': 'Unauthorized'}, status=401)

        tenant = request.env['real_estate.tenant'].sudo().browse(tenant_id).exists()
        if not tenant:
            return request.make_json_response({
                'status': 'error', 
                'message': 'Tenant not found'}, 
                status=404)

        leases = request.env['real_estate.lease'].sudo().search([('tenant_id', '=', tenant_id)])
        return request.make_json_response({
            'status': 'success',
            'data': [{
                'id': lease.id,
                'name': lease.name,
                'property': lease.property_id.name,
                'start_date': fields.Date.to_string(lease.start_date),
                'end_date': fields.Date.to_string(lease.end_date),
                'monthly_rent': lease.monthly_rent,
                'state': lease.state,
            } for lease in leases],
        })


from datetime import datetime
from odoo import http, fields
from odoo.http import request

class RealEstateAPI(http.Controller):

    @http.route('/api/leases', type='http', auth='none', methods=['GET'], csrf=False)
    def list_leases_by_date(self, **kwargs):
        authorization_token = request.httprequest.headers.get('Authorization', '')
        if authorization_token != f'Bearer {TOKEN}':
            return request.make_json_response(
                {'status': 'error', 'message': 'Unauthorized'},
                status=401
            )

        date_from = kwargs.get('from')  
        date_to = kwargs.get('to')     

        domain = []

        try:
            if date_from:
                datetime.strptime(date_from, '%Y-%m-%d')
                domain.append(('start_date', '>=', date_from))
            if date_to:
                datetime.strptime(date_to, '%Y-%m-%d')
                domain.append(('start_date', '<=', date_to))
        except ValueError:
            return request.make_json_response(
                {
                    'status': 'error',
                    'message': 'Invalid date format. Use YYYY-MM-DD.'
                },
                status=400
            )

        leases = request.env['real_estate.lease'].sudo().search(domain)

        return request.make_json_response({
            'status': 'success',
            'count': len(leases),
            'data': [{
                'id': lease.id,
                'name': lease.name,
                'tenant': lease.tenant_id.name,
                'property': lease.property_id.name,
                'start_date': fields.Date.to_string(lease.start_date) if lease.start_date else None,
                'end_date': fields.Date.to_string(lease.end_date) if lease.end_date else None,
                'monthly_rent': lease.monthly_rent,
                'state': lease.state,
            } for lease in leases],
        })