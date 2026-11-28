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

from odoo import _, api, fields, models

_logger = logging.getLogger(__name__)


class DocumentLaw(models.Model):
    """Which groups must know this law, and who has acknowledged it."""

    _inherit = "document.law"

    ack_required_role_ids = fields.Many2many(
        "law.ack.role", string="Must be known by",
        help="The staff groups that have to be informed of this act. Drives "
             "the coverage report: everyone in these groups should have a "
             "current acknowledgement.",
    )
    acknowledgement_ids = fields.One2many(
        "law.acknowledgement", "law_id", string="Acknowledgements",
    )
    acknowledgement_count = fields.Integer(
        compute="_compute_acknowledgement_stats",
    )
    acknowledgement_stale_count = fields.Integer(
        compute="_compute_acknowledgement_stats",
    )

    @api.depends("acknowledgement_ids", "acknowledgement_ids.is_stale")
    def _compute_acknowledgement_stats(self):
        for rec in self:
            rec.acknowledgement_count = len(rec.acknowledgement_ids)
            rec.acknowledgement_stale_count = len(
                rec.acknowledgement_ids.filtered("is_stale")
            )

    def action_view_acknowledgements(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Acknowledgements — %s") % (self.rss_beteckning or self.rss_titel),
            "res_model": "law.acknowledgement",
            "view_mode": "list,form",
            "domain": [("law_id", "=", self.id)],
            "context": {"default_law_id": self.id},
        }

    def action_acknowledge_for_employee(self):
        """Open a prefilled acknowledgement form for this law."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("New acknowledgement"),
            "res_model": "law.acknowledgement",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_law_id": self.id,
                "default_version": self.rss_subtitel or "",
            },
        }

    def _acknowledgement_coverage(self):
        """Who is missing a current acknowledgement for this law.

        Returns a dict with the people who hold none of the required roles
        excluded, split into missing / stale / ok. Advisory authorities ask
        "who has not been informed", so the missing list is the useful one.
        """
        self.ensure_one()
        employees = self.env["hr.employee"].search([
            ("company_id", "=", self.company_id.id),
        ])
        if self.ack_required_role_ids:
            employees = employees.filtered(
                lambda e: e.law_ack_role_ids & self.ack_required_role_ids
            )

        current = self.rss_subtitel
        acks = self.acknowledgement_ids
        by_employee = {}
        for ack in acks:
            by_employee.setdefault(ack.employee_id.id, []).append(ack)

        missing, stale, ok = self.env["hr.employee"], self.env["hr.employee"], self.env["hr.employee"]
        for employee in employees:
            own = by_employee.get(employee.id, [])
            if not own:
                missing |= employee
            elif any(a.version == current for a in own):
                ok |= employee
            else:
                stale |= employee
        return {
            "missing": missing,
            "stale": stale,
            "ok": ok,
            "required": employees,
        }
