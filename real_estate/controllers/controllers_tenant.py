from odoo import http
from odoo.http import request
from werkzeug.urls import url_quote
from odoo.addons.portal.controllers.portal import CustomerPortal

class TenantController(http.Controller):

    @http.route('/tanent', type='http', auth='public', website=True)
    def tanent_listing(self, **kw):
        property_type = kw.get('property_type')
        city = kw.get('city')
        phone = kw.get('phone')
        name = kw.get('name')
        email = kw.get('email')

        domain = []
        if name:
            domain.append(('name', 'ilike', name))
        if phone:
            domain.append(('phone', 'ilike', phone))
        if email:
            domain.append(('email', 'ilike', email))
        if city:
            domain.append(('city', 'ilike', city))
        if property_type:
            domain.append(('property_type', '=', property_type))

        Tenant = request.env['real_estate.tenant'].sudo()
        tenants = Tenant.search(domain)

        property_types = []
        if 'property_type' in Tenant._fields:
            selection = Tenant._fields['property_type'].selection
            property_types = [{'id': k, 'name': v} for k, v in selection]

        return request.render('real_estate.tenant_listing_page', {
            'tenants': tenants,
            'property_types': property_types,
            'search_filters': kw,
        })




