# -*- coding: utf-8 -*-
from odoo import fields, models


class HbCarrier(models.Model):
    _name = 'hb.carrier'
    _description = 'Carrier (Shipping / Freight)'
    _order = 'name'

    name = fields.Char(string='Carrier Name', required=True, translate=True)
    active = fields.Boolean(default=True)
