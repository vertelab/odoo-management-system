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
    'name': 'Management System: Law Acknowledgement',
    'version': '3.0',
    'summary': 'Who read which version of which law, and when.',
    'category': 'Management',
    'description': """
Law Acknowledgement
===================

    mgmtsystem_law connects a law to actions, hazards and documents. It does
    not connect a law to a person. That is the gap this module fills.

    The question a supervisory authority actually asks is not "has Anna read
    the Alcohol Act". It is "has Anna read the version that applies now". A
    tick in a spreadsheet cannot answer that, because it carries no version
    and no date.

    So an acknowledgement here is three things:

        employee     who
        law          which act
        version      the law's rss_subtitel at the time ("t.o.m. SFS 2025:300")
        date         when

    Because document_law refreshes rss_subtitel from Riksdagen whenever the
    act is amended, every acknowledgement can be compared against the law's
    current version. When the act changes, the acknowledgement goes stale on
    its own — nobody has to remember to look.

    Acknowledgement is not certification. A certificate (hr_skills_certificate)
    proves a competence, with an issuer and a number. An acknowledgement only
    records that a person has been informed. The alcohol licence needs the
    former; the fourteen allergens need the latter.

    Features:

        - Per-person, per-law, per-version acknowledgement
        - Stale detection against the law's current version
        - Role tags (all staff, serving manager, order, own control, fire)
        - Coverage report: who is missing which acknowledgement
        - Optional hr.resume.line so it shows on the employee's CV

    DEPRECATED as of 2.0, reduced in 3.0. The model is a view over
    document.acknowledgement from document_ack, sharing its table. law.ack.role
    and the duplicate overrides of document.law and hr.employee were removed in
    3.0 — the migration copied the four trade roles into document.ack.role and
    repointed every relation, so only the model name remains.

    Remove this module once no installation reports it as installed; nothing is
    lost, because it has no table of its own.
    """,
    'author': 'Vertel Sverige AB',
    'website': 'https://vertel.se',
    'license': 'AGPL-3',
    'depends': [
        'document_law',
        'mgmtsystem_law',
        'document_ack',
        'hr',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/law_acknowledgement.xml',
        'views/document_law.xml',
        'views/menu.xml',
    ],
    'application': False,
    'installable': True,
    'auto_install': False,
}
