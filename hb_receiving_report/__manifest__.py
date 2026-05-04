# -*- coding: utf-8 -*-
{
    'name': 'HB Receiving Report',
    'version': '17.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Receiving report with logistic information, containers, and discrepancy tracking',
    'description': """
        Adds a Logistic Information tab to validated receipts allowing users to:
        - Record producer, carrier, ports, container details
        - Auto-populate line items from validated stock moves (invoice qty in boxes/pieces)
        - Manually enter arrived quantities, medical analysis, damage, samples
        - Automatically calculate Extra / Short discrepancies
        - Print PDF and XLSX receiving reports
        - Add packing hierarchy text to products
    """,
    'author': 'HB Group',
    'depends': [
        'stock',
        'product',
        'base',
        'uom',
        # 'zero_stock_qty_other_unit',
    ],
    'data': [
        'security/hb_receiving_report_security.xml',
        'security/ir.model.access.csv',
        'views/product_manufacturer_views.xml',
        'views/hb_carrier_views.xml',
        'views/stock_picking_views.xml',
        'report/hb_receiving_report_actions.xml',
        'report/hb_receiving_report_pdf_template.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
