# -*- coding: utf-8 -*-
{
    'name': "real_estate",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
    Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'crm', 'mail','portal','base_automation'],  # Add 'crm' and 'mail' alongside your existing dependencies
    # always loaded
    'data': [  # Add this line to include the tenant_views.xml file
        'security/security.xml',
        'Data/website_menu_data.xml',
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/templates.xml',
        'views/property_views.xml',
        'views/tenant_views.xml',
        'wizard/maintenance_wizard.xml',
        'wizard/payment_wizard.xml',
        'views/lease_views.xml', 
        'views/crm_lead_view.xml', 
        'views/contact_view.xml', 
        'Data/data.xml',
        'views/configuration.xml',
        'views/payment_view.xml',
        'views/maintenance.xml',
        'views/property_templates.xml',
        'views/tenant_templates.xml' ,
        'views/portal_templates.xml',
        'views/potral_payment_templates.xml',
        'views/portal_maintenance.xml',
        'Data/mail_template_data.xml',
        'Data/lease_automation.xml',
        'Data/maintenance_mail_data.xml',
        'wizard/bulk_change_lease_state.xml',
        'wizard/bulk_change_lease_state.xml',
        'wizard/lease_report_wizard.xml',
        'report/property_report.xml',
        'report/report.xml',
        'report/lease_report.xml',
        'report/tenant_report.xml',
        'views/menu.xml',  # Add this line to include the crm_views.xml file

        
    ],

        'external_dependencies': {
        'python': ['xlsxwriter'],  # or 'openpyxl'
    }, 
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}

