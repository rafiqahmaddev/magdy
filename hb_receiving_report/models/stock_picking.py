# -*- coding: utf-8 -*-
import base64
import io

from odoo import _, api, fields, models

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    # ── Logistic Report Header Fields ──────────────────────────────────────
    hb_report_producer_id = fields.Many2one(
        'product.manufacturer',
        string='Producer',
        help='Manufacturer / producer of the received goods.',
    )
    hb_report_consignee_id = fields.Many2one(
        'res.company',
        string='Consignee',
        default=lambda self: self.env.company,
    )
    hb_report_carrier_id = fields.Many2one(
        'hb.carrier',
        string='Carrier',
    )
    hb_report_port_landing = fields.Char(string='Port of Landing')
    hb_report_port_discharge = fields.Char(string='Port of Discharge')
    hb_report_container_20ft = fields.Integer(string='20ft Containers')
    hb_report_container_40ft = fields.Integer(string='40ft Containers')
    hb_report_container_type = fields.Selection(
        [('normal', 'Normal'), ('refrigerated', 'Refrigerated')],
        string='Container Type',
        default='normal',
    )

    # ── Report Lines ────────────────────────────────────────────────────────
    hb_report_line_ids = fields.One2many(
        'hb.receiving.report.line',
        'picking_id',
        string='Receiving Report Lines',
    )
    hb_report_lines_populated = fields.Boolean(
        string='Lines Populated',
        default=False,
        copy=False,
        help='Set to True once lines have been auto-populated from stock moves.',
    )

    # ── Auto-populate Lines ─────────────────────────────────────────────────
    def action_populate_receiving_lines(self):
        """Create receiving report lines from validated stock moves.
        Existing lines are kept; only moves without a matching line are added.
        """
        self.ensure_one()
        existing_move_ids = self.hb_report_line_ids.mapped('move_id').ids
        lines_to_create = []

        for move in self.move_ids.filtered(lambda m: m.state == 'done'):
            if move.id in existing_move_ids:
                continue

            # Expiry date: take the earliest from move lines that have a lot with expiration
            expiry = False
            lot_expiries = move.move_line_ids.mapped('lot_id.expiration_date')
            valid_expiries = [d for d in lot_expiries if d]
            if valid_expiries:
                expiry = min(valid_expiries)

            lines_to_create.append({
                'picking_id': self.id,
                'move_id': move.id,
                'product_id': move.product_id.id,
                'description': move.product_id.name,
                'invoice_qty_boxes': move.qty_uom_id_bigger_int or 0.0,
                'invoice_qty_pieces': move.qty_uom_id_smaller_int or 0.0,
                'expiry_date': expiry,
            })

        if lines_to_create:
            self.env['hb.receiving.report.line'].create(lines_to_create)

        self.hb_report_lines_populated = True
        return True

    # ── Print PDF ───────────────────────────────────────────────────────────
    def action_print_receiving_pdf(self): 
        self.ensure_one()
        return self.env.ref(
            'hb_receiving_report.action_report_hb_receiving_pdf'
        ).report_action(self)

    # ── Print XLSX ──────────────────────────────────────────────────────────
    def action_print_receiving_xlsx(self):
        self.ensure_one()
        if not xlsxwriter:
            raise ValueError(_('XlsxWriter library is not installed.'))

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Receiving Report')

        # ── Formats
        title_fmt = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#1F4E79', 'font_color': '#FFFFFF',
        })
       
        header_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#1F4E79', 'font_color': '#FFFFFF',
            'border': 1, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
        })
        label_fmt = workbook.add_format({'bold': True})
        value_fmt = workbook.add_format({'border': 1})
        number_fmt = workbook.add_format({'border': 1, 'num_format': '#,##0.##'})
        extra_fmt = workbook.add_format({'border': 1, 'font_color': '#00B050'})
        short_fmt = workbook.add_format({'border': 1, 'font_color': '#FF0000'})
        date_fmt = workbook.add_format({'border': 1, 'num_format': 'yyyy-mm-dd'})

        # ── Column widths
        col_widths = [5, 30, 15, 12, 10, 10, 10, 10, 8, 12, 12, 15, 15, 12, 12, 12, 12, 12]
        
        for i, w in enumerate(col_widths):
            sheet.set_column(i, i, w)

        row = 0
        #sheet.set_row(row, 25, title_empty_fmt)
        sheet.merge_range(row, 0, row, 17, 'RECEIVING REPORT', title_fmt)
        row += 1

        # ── Report header meta
        meta = [
            ('Report No.', self.name or ''),
            ('Receipt Date', str(self.date_done.date()) if self.date_done else ''),
            ('Producer', self.hb_report_producer_id.name or ''),
            ('Consignee', self.hb_report_consignee_id.name or ''),
            ('Carrier', self.hb_report_carrier_id.name or ''),
            ('Port of Landing', self.hb_report_port_landing or ''),
            ('Port of Discharge', self.hb_report_port_discharge or ''),
            ('20ft Containers', str(self.hb_report_container_20ft)),
            ('40ft Containers', str(self.hb_report_container_40ft)),
            ('Container Type', dict(self._fields['hb_report_container_type'].selection).get(
                self.hb_report_container_type, '')),
        ]
        
        left_meta = [
            ('Report No.', self.name or ''),
            ('Receipt Date', str(self.date_done.date()) if self.date_done else ''),
            ('Producer', self.hb_report_producer_id.name or ''),
            ('Consignee', self.hb_report_consignee_id.name or ''),
            ('Container Type', dict(self._fields['hb_report_container_type'].selection).get(
                self.hb_report_container_type, '')),
        ]
        right_meta = [
            ('Carrier', self.hb_report_carrier_id.name or ''),
            ('Port of Landing', self.hb_report_port_landing or ''),
            ('Port of Discharge', self.hb_report_port_discharge or ''),
            ('20ft Containers', str(self.hb_report_container_20ft)),
            ('40ft Containers', str(self.hb_report_container_40ft)),
        ]
        for i, ((ll, lv), (rl, rv)) in enumerate(zip(left_meta, right_meta)):
            sheet.merge_range(row, 0, row, 1, ll, label_fmt)   # col A-B — label
            sheet.merge_range(row, 2, row, 7, lv, value_fmt)   # col C-H — value
            # col I, J empty
            sheet.merge_range(row, 10, row, 11, rl, label_fmt)
            sheet.merge_range(row, 12, row, 17, rv, value_fmt)  # col N-R — value) 
            row += 1


        
        # Row 1 headers height
        sheet.set_row(row, 20)
        sheet.set_row(row + 1, 20)

        # Single columns — merge 2 rows
        sheet.merge_range(row, 0, row+1, 0, '#', header_fmt)
        sheet.merge_range(row, 1, row+1, 1, 'Product', header_fmt)
        sheet.merge_range(row, 2, row+1, 2, 'Packing', header_fmt)
        sheet.merge_range(row, 7, row+1, 7, 'Samples', header_fmt)
        sheet.merge_range(row, 10, row+1, 10, 'E/S', header_fmt)
        sheet.merge_range(row, 17, row+1, 17, 'Expiry Date', header_fmt)

        # Group headers — merge 2 cols
        sheet.merge_range(row, 3, row, 4, 'Invoice', header_fmt)
        sheet.merge_range(row, 5, row, 6, 'Arrived', header_fmt)
        sheet.merge_range(row, 8, row, 9, 'Extra / Short', header_fmt)
        sheet.merge_range(row, 11, row, 12, 'Med. Ctn', header_fmt)
        sheet.merge_range(row, 13, row, 14, 'Damaged', header_fmt)
        sheet.merge_range(row, 15, row, 16, 'CA', header_fmt)

        # Sub headers row 2
        sheet.write(row+1, 3, 'Box', header_fmt)
        sheet.write(row+1, 4, 'Pcs', header_fmt)
        sheet.write(row+1, 5, 'Box', header_fmt)
        sheet.write(row+1, 6, 'Pcs', header_fmt)
        sheet.write(row+1, 8, 'Ctn', header_fmt)
        sheet.write(row+1, 9, 'Pc', header_fmt)
        sheet.write(row+1, 11, 'Ctn', header_fmt)
        sheet.write(row+1, 12, 'Pc', header_fmt)
        sheet.write(row+1, 13, 'Ctn', header_fmt)
        sheet.write(row+1, 14, 'Pc', header_fmt)
        sheet.write(row+1, 15, 'Ctn', header_fmt)
        sheet.write(row+1, 16, 'Pc', header_fmt)

        row += 2

        # ── Data rows
        es_map = {'extra': 'Extra', 'short': 'Short', 'none': ''}
        for seq, line in enumerate(self.hb_report_line_ids.sorted('sequence'), start=1):
            es_fmt = extra_fmt if line.extra_short_type == 'extra' else (
                short_fmt if line.extra_short_type == 'short' else value_fmt
            )
            sheet.write(row, 0, seq, number_fmt)
            sheet.write(row, 1, line.product_id.display_name or '', value_fmt)
            sheet.write(row, 2, line.description or '', value_fmt)
            sheet.write(row, 3, line.packing or '', value_fmt)
            sheet.write(row, 4, line.invoice_qty_boxes, number_fmt)
            sheet.write(row, 5, line.invoice_qty_pieces, number_fmt)
            sheet.write(row, 6, line.arrived_qty_boxes, number_fmt)
            sheet.write(row, 7, line.arrived_qty_pieces, number_fmt)
            sheet.write(row, 8, line.samples_qty, number_fmt)
            sheet.write(row, 9, line.extra_short, es_fmt)
            sheet.write(row, 10, es_map.get(line.extra_short_type, ''), es_fmt)
            sheet.write(row, 11, line.medical_analysis_cartons, number_fmt)
            sheet.write(row, 12, line.medical_analysis_pieces, number_fmt)
            sheet.write(row, 13, line.damage_cartons, number_fmt)
            sheet.write(row, 14, line.damage_pieces, number_fmt)
            sheet.write(row, 15, line.clear_agent_cartons, number_fmt)
            sheet.write(row, 16, line.clear_agent_pieces, number_fmt)
            if line.expiry_date:
                sheet.write_datetime(row, 17, line.expiry_date, date_fmt)
            else:
                sheet.write(row, 17, '', value_fmt)
            row += 1

        workbook.close()
        xlsx_data = output.getvalue()

        attachment = self.env['ir.attachment'].create({
            'name': f'receiving_report_{self.name}.xlsx'.replace('/', '_'),
            'type': 'binary',
            'datas': base64.b64encode(xlsx_data),
            'res_model': 'stock.picking',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
