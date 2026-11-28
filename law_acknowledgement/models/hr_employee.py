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

import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    """Which law groups this person belongs to.

    The role a person holds decides what they must know, so it belongs on
    the employee and not on the individual acknowledgement. A kitchen
    porter and a serving manager do not need the same acts.
    """

    _inherit = "hr.employee"

    law_ack_role_ids = fields.Many2many(
        "law.ack.role", string="Law roles",
        help="Staff groups this person belongs to. Decides which laws the "
             "coverage report expects an acknowledgement for.",
    )
    law_acknowledgement_ids = fields.One2many(
        "law.acknowledgement", "employee_id", string="Law acknowledgements",
    )
    law_ack_outstanding_count = fields.Integer(
        compute="_compute_law_ack_outstanding", string="Outstanding laws",
        help="Laws addressed to this person's roles where the acknowledgement "
             "is missing or was written against an older version.",
    )

    @api.depends("law_ack_role_ids", "law_acknowledgement_ids",
                 "law_acknowledgement_ids.is_stale")
    def _compute_law_ack_outstanding(self):
        law_model = self.env["document.law"]
        for employee in self:
            if not employee.law_ack_role_ids:
                employee.law_ack_outstanding_count = 0
                continue
            laws = law_model.search([
                ("ack_required_role_ids", "in", employee.law_ack_role_ids.ids),
            ])
            outstanding = 0
            for law in laws:
                own = employee.law_acknowledgement_ids.filtered(
                    lambda a, l=law: a.law_id == l
                )
                if not own or not any(
                    a.version == law.rss_subtitel for a in own
                ):
                    outstanding += 1
            employee.law_ack_outstanding_count = outstanding
