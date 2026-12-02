# -*- coding: utf-8 -*-
##############################################################################
#
#    Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################

{
    'name': 'Management System: Action Reference',
    'version': '1.0',
    # Version ledger: 18.0 = Odoo version. 1 = Major. Non regressionable code.
    # 0 = Minor. 1 = Bug fixes
    'summary': 'Point an action at the document that triggered it.',
    'category': 'Management',
    'description': '''
Management System: Action Reference
====================================

    An action often exists because of something: a policy that was revised, an
    audit finding, a nonconformity, a law that changed. The action records what
    to do, but not what caused it — so the trace back to the source is lost the
    moment the person who wrote it moves on.

    A reference field with a model and an id:

        source_model    which kind of document
        source_id       which one
        source_name     its name, copied at the time

    Odoo's Reference field stores model and id in one column and gives a
    clickable link for free in list and form. `source_name` is copied rather
    than computed, so the action stays readable if the document is deleted —
    "the policy that no longer exists" is worse than a stale name.

    WHY NOT mgmtsystem.action.reference: that field already exists and holds
    the action's own running number. This one is called source_reference to
    keep the two apart.

    Features:

        - source_reference on mgmtsystem.action, under Extra Information
        - A clickable link in the list when it is set
    ''',
    'author': 'Vertel Sverige AB',
    'website': 'https://vertel.se/apps/odoo-management-system/mgmtsystem_action_reference',
    'license': 'AGPL-3',
    'depends': [
        'mgmtsystem_action',
    ],
    'data': [
        'views/mgmtsystem_action_views.xml',
    ],
    'application': False,
    'installable': True,
    'auto_install': False,
}
