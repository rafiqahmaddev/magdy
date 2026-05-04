# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ProductManufacturer(models.Model):
    _name = 'product.manufacturer'
    _description = 'Product Manufacturer / Producer'
    _order = 'name'

    name = fields.Char(string='Name', required=True, translate=True)
    active = fields.Boolean(default=True)
    product_ids = fields.One2many('product.template', 'manufacturer_id', string='Products')
    product_count = fields.Integer(compute='_compute_product_count', string='# Products')

    @api.depends('product_ids')
    def _compute_product_count(self):
        for rec in self:
            rec.product_count = len(rec.product_ids)

    def action_view_products(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Products',
            'res_model': 'product.template',
            'view_mode': 'tree,form',
            'domain': [('manufacturer_id', '=', self.id)],
        }
