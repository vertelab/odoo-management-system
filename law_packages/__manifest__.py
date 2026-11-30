# -*- coding: utf-8 -*-
{
    'name': 'BPM: Law Packages',
    'version': '18.0.1.13.0',
    'summary': 'Pre-configured law packages for different business types.',
    'category': 'Management',
    'description': """
Law Packages for Business Types
===============================

Provides pre-configured packages of relevant Swedish laws (SFS) for
different business types. Users select their business type(s) in
Settings and the corresponding laws are loaded into the management
system's law monitoring module.

Business types included:
- Consulting Firm (Konsultbyrå)
- Manufacturing Company (Tillverkande företag)
- Restaurant (Restaurang)

Features:
- Select one or multiple business type packages in Settings
- Laws are automatically linked to document.law records
- Each law includes SFS number, name, category, and relevance note
- Integration with mgmtsystem_law for management system tracking
    """,
    'author': 'Vertel Sverige AB',
    'website': 'https://vertel.se',
    'license': 'AGPL-3',
    # The four standard modules are here so the package lines can reference
    # their systems by xmlid. A law is rarely relevant "in general": the Work
    # Environment Act belongs to the work environment system, the
    # Environmental Code to the environmental one.
    'depends': [
        'mgmtsystem_law',
        'document_law',
        'mgmtsystem_quality',
        'mgmtsystem_environment',
        'mgmtsystem_health_safety',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/law_package_consulting.xml',
        'data/law_package_manufacturing.xml',
        'data/law_package_restaurant.xml',
        'data/law_package_law_firm.xml',
        'data/law_package_construction.xml',
        'data/law_package_accounting.xml',
        'data/law_package_insurance.xml',
        'data/law_package_retail.xml',
        'data/law_package_webshop.xml',
        'data/law_package_elevator.xml',
        'views/law_package_views.xml',
        'views/law_fetcher_views.xml',
        'views/law_package_wizard_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'application': False,
    'installable': True,
    'auto_install': False,
}
