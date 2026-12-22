import odoo
from odoo import http, fields
from odoo.http import request
import json
import hmac
from functools import wraps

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