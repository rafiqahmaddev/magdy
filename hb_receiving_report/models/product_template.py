# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    packing = fields.Text(
        string='Packing',
        help='Packing hierarchy description, e.g. "4x30x2" (cases × boxes × pieces). '
             'For display reference only — no automatic calculation.'
    )
    manufacturer_id = fields.Many2one(
        'product.manufacturer',
        string='Manufacturer / Producer',
        help='The manufacturer or producer of this product.',
    )
