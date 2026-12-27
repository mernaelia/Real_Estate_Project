# -*- coding: utf-8 -*-
import io
import base64
import xlsxwriter
from odoo import models, fields


class LeaseReportWizard(models.TransientModel):
    _name = 'lease.report.wizard'
    _description = 'Lease Report Wizard'

    date_from = fields.Date(string='Date From', required=True, default=fields.Date.today)
    date_to = fields.Date(string='Date To', required=True, default=fields.Date.today)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('at_risk', 'At Risk'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ], string='Lease Status')
    property_type = fields.Selection([
        ('apartment', 'Apartment'),
        ('house', 'House'),
        ('villa', 'Villa'),
        ('commercial', 'Commercial'),
    ], string='Property Type')

    property_id = fields.Many2one('real_estate.property', string='Property')
    tenant_id = fields.Many2one('real_estate.tenant', string='Tenant')

    excel_file = fields.Binary(string='Excel File', readonly=True)
    excel_filename = fields.Char(string='Filename', readonly=True)

    def action_generate_report(self):
        """Generate Excel leases report, like rent.roll.wizard flow."""
        self.ensure_one()

        domain = [
            ('start_date', '<=', self.date_to),
            '|',
            ('end_date', '>=', self.date_from),
            ('end_date', '=', False),
        ]
        if self.state:
            domain.append(('state', '=', self.state))
        if self.property_id:
            domain.append(('property_id', '=', self.property_id.id))
        if self.tenant_id:
            domain.append(('tenant_id', '=', self.tenant_id.id))
        if self.property_type:
            domain.append(('property_id.property_type', '=', self.property_type))

        leases = self.env['real_estate.lease'].search(domain, order='start_date desc')

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center',
            'valign': 'vcenter', 'bg_color': '#4472C4', 'font_color': 'white'})
        header_format = workbook.add_format({
            'bold': True, 'bg_color': '#D9E1F2', 'border': 1,
            'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        category_format = workbook.add_format({
            'bold': True, 'bg_color': '#FFC000', 'border': 1, 'font_size': 11})
        data_format = workbook.add_format({'border': 1})
        currency_format = workbook.add_format({'num_format': '$#,##0.00', 'border': 1})
        date_format = workbook.add_format({'num_format': 'yyyy-mm-dd', 'border': 1})
        total_format = workbook.add_format({
            'bold': True, 'bg_color': '#E2EFDA',
            'num_format': '$#,##0.00', 'border': 1})
        label_format = workbook.add_format({'bold': True, 'border': 1})

        worksheet = workbook.add_worksheet('Leases')
        worksheet.set_column('A:A', 16)
        worksheet.set_column('B:B', 25)
        worksheet.set_column('C:C', 20)
        worksheet.set_column('D:D', 15)
        worksheet.set_column('E:F', 12)
        worksheet.set_column('G:G', 12)
        worksheet.set_column('H:I', 14)

        row = 0
        worksheet.merge_range(row, 0, row, 8,
            f'Lease Report ({self.date_from} to {self.date_to})', title_format)
        worksheet.set_row(row, 25)
        row += 2

        headers = ['Lease Reference', 'Property', 'Tenant', 'Monthly Rent',
                   'Start Date', 'End Date', 'Duration (M)',
                   'Lease Status']
        for col, header in enumerate(headers):
            worksheet.write(row, col, header, header_format)
        worksheet.set_row(row, 30)
        row += 1

        state_selection = dict(self.env['real_estate.lease']._fields['state'].selection)

        if leases:
            states_in_data = sorted(set(leases.mapped('state')))
        else:
            states_in_data = [self.state] if self.state else []

        grand_total = 0

        for lease_state in states_in_data:
            state_label = state_selection.get(lease_state, lease_state or '')
            worksheet.write(row, 0, (state_label or '').upper(), category_format)
            worksheet.merge_range(row, 1, row, 8, '', category_format)
            row += 1

            subtotal = 0
            group_leases = leases.filtered(lambda l: l.state == lease_state)
            group_leases = group_leases.sorted(key=lambda l: l.start_date or fields.Date.today())
            for lease in group_leases:
                worksheet.write(row, 0, lease.name or '', data_format)
                worksheet.write(row, 1, lease.property_id.name or '', data_format)
                worksheet.write(row, 2, lease.tenant_id.name or '', data_format)
                worksheet.write(row, 3, lease.monthly_rent or 0.0, currency_format)
                worksheet.write(row, 4, lease.start_date, date_format)
                worksheet.write(row, 5, lease.end_date or '', date_format)
                worksheet.write(row, 6, lease.duration_months or 0, data_format)
                worksheet.write(row, 7, state_selection.get(lease.state, ''), data_format)
                subtotal += lease.monthly_rent or 0.0
                row += 1

            worksheet.write(row, 2, f'{state_label} Subtotal:', total_format)
            worksheet.write(row, 3, subtotal, total_format)
            worksheet.merge_range(row, 4, row, 8, '', total_format)
            row += 1
            grand_total += subtotal

        if not leases:
            worksheet.merge_range(row, 0, row, 8, 'No leases found for the selected criteria.', data_format)
            row += 1

        row += 1
        grand_total_format = workbook.add_format({
            'bold': True, 'font_size': 12, 'bg_color': '#70AD47',
            'font_color': 'white', 'num_format': '$#,##0.00', 'border': 2})
        worksheet.write(row, 2, 'GRAND TOTAL:', grand_total_format)
        worksheet.write(row, 3, grand_total, grand_total_format)
        worksheet.merge_range(row, 4, row, 8, '', grand_total_format)

        row += 3
        stats_header = workbook.add_format({'bold': True, 'font_size': 11, 'bg_color': '#D9E1F2'})
        worksheet.write(row, 0, 'SUMMARY STATISTICS', stats_header)
        row += 1

        total_leases = len(leases)
        active_leases = len(leases.filtered(lambda l: l.state == 'active'))
        worksheet.write(row, 0, 'Total Leases:', label_format)
        worksheet.write(row, 1, total_leases, data_format)
        row += 1
        worksheet.write(row, 0, 'Active Leases:', label_format)
        worksheet.write(row, 1, active_leases, data_format)
        row += 1
        worksheet.write(row, 0, 'Total Monthly Rent:', label_format)
        worksheet.write(row, 1, grand_total, currency_format)
        row += 1
        percent_format = workbook.add_format({'num_format': '0.00%', 'border': 1})
        active_rate = (active_leases / total_leases) if total_leases else 0
        worksheet.write(row, 0, 'Active Rate:', label_format)
        worksheet.write(row, 1, active_rate, percent_format)

        workbook.close()

        output.seek(0)
        self.excel_file = base64.b64encode(output.read())
        self.excel_filename = f'Lease_Report_{self.date_from}_{self.date_to}.xlsx'

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'lease.report.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'views': [(False, 'form')],
            'target': 'new',
        }










