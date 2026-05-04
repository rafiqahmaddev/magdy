# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HbReceivingReportLine(models.Model):
    _name = 'hb.receiving.report.line'
    _description = 'Receiving Report Line'
    _order = 'picking_id, sequence, id'

    picking_id = fields.Many2one(
        'stock.picking', string='Receipt', required=True, ondelete='cascade', index=True
    )
    move_id = fields.Many2one(
        'stock.move', string='Stock Move', ondelete='set null', index=True
    )
    sequence = fields.Integer(string='Seq', default=10)

    # Product information (pre-filled from move)
    product_id = fields.Many2one('product.product', string='Product', required=True)
    description = fields.Char(string='Description')
    packing = fields.Text(
        string='Packing',
        related='product_id.product_tmpl_id.packing',
        readonly=True,
        store=False,
    )

    # Invoice quantities (pre-filled from bigger UOM module fields on the move)
    invoice_qty_boxes = fields.Float(string='Invoice Qty (Box)', digits='Product Unit of Measure')
    invoice_qty_pieces = fields.Float(string='Invoice Qty (Piece)', digits='Product Unit of Measure')

    # Dates
    expiry_date = fields.Date(string='Expiry Date')
    manufacturer_date = fields.Date(string='Mfr. Date')

    # Arrived quantities (manual)
    arrived_qty_boxes = fields.Float(string='Arrived (Box)', digits='Product Unit of Measure')
    arrived_qty_pieces = fields.Float(string='Arrived (Piece)', digits='Product Unit of Measure')

    # Samples (manual — used in Extra/Short calculation)
    samples_qty = fields.Float(string='Samples (Box)', digits='Product Unit of Measure')

    # Medical analysis (manual)
    medical_analysis_cartons = fields.Float(string='Med. Analysis (Ctn)', digits='Product Unit of Measure')
    medical_analysis_pieces = fields.Float(string='Med. Analysis (Pc)', digits='Product Unit of Measure')

    # Damage (manual)
    damage_cartons = fields.Float(string='Damage (Ctn)', digits='Product Unit of Measure')
    damage_pieces = fields.Float(string='Damage (Pc)', digits='Product Unit of Measure')

    # Clear agent (manual — line level only, header field omitted per spec)
    clear_agent_cartons = fields.Float(string='Clear Agent (Ctn)', digits='Product Unit of Measure')
    clear_agent_pieces = fields.Float(string='Clear Agent (Pc)', digits='Product Unit of Measure')

    # Calculated fields
    extra_short = fields.Float(
        string='Extra / Short',
        compute='_compute_extra_short',
        store=True,
        digits='Product Unit of Measure',
    )
    extra_short_type = fields.Selection(
        [('extra', 'Extra'), ('short', 'Short'), ('none', 'None')],
        string='E/S',
        compute='_compute_extra_short',
        store=True,
    )

    @api.depends('arrived_qty_boxes', 'samples_qty', 'invoice_qty_boxes')
    def _compute_extra_short(self):
        for line in self:
            diff = (line.arrived_qty_boxes + line.samples_qty) - line.invoice_qty_boxes
            line.extra_short = abs(diff)
            if diff > 0:
                line.extra_short_type = 'extra'
            elif diff < 0:
                line.extra_short_type = 'short'
            else:
                line.extra_short_type = 'none'
