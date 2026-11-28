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
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class LawAckRole(models.Model):
    """A group of staff that has to know a law.

    The role exists so coverage can be asked per group rather than per
    person: "everyone who handles food" is a legal category, not a job
    title. A person can hold several roles.
    """

    _name = "law.ack.role"
    _description = "Law acknowledgement role"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(
        required=True,
        help="Stable identifier used in data and reports, e.g. 'all_staff'.",
    )
    sequence = fields.Integer(default=10)
    description = fields.Text(
        help="What this group has to know, and the legal basis for it.",
    )
    active = fields.Boolean(default=True)


class LawAcknowledgement(models.Model):
    """One person has been informed of one version of one law.

    Deliberately not a boolean on the employee. A tick carries no version, so
    it cannot answer whether the person knows the act as it stands today.
    """

    _name = "law.acknowledgement"
    _description = "Law acknowledgement"
    _order = "acknowledged_on desc, id desc"
    _inherit = ["mail.thread"]

    name = fields.Char(compute="_compute_name", store=True)

    employee_id = fields.Many2one(
        "hr.employee", string="Employee", required=True, ondelete="cascade",
        index=True,
    )
    department_id = fields.Many2one(
        related="employee_id.department_id", store=True, readonly=True,
    )
    company_id = fields.Many2one(
        related="employee_id.company_id", store=True, readonly=True,
    )

    law_id = fields.Many2one(
        "document.law", string="Law", required=True, ondelete="restrict",
        index=True,
    )
    law_beteckning = fields.Char(
        related="law_id.rss_beteckning", store=True, readonly=True,
    )

    # ── The version that was read ───────────────────────────
    #
    # rss_subtitel is document_law's own version marker ("t.o.m. SFS
    # 2025:300"). Copying it at acknowledgement time is what makes the record
    # comparable later: the law's current subtitel moves, this one does not.

    version = fields.Char(
        string="Version read",
        required=True,
        help="The law's 't.o.m. SFS ...' marker at the time of reading.",
    )
    current_version = fields.Char(
        related="law_id.rss_subtitel", readonly=True,
        string="Version in force",
    )
    is_stale = fields.Boolean(
        compute="_compute_is_stale", store=True,
        help="The law has been amended since this acknowledgement.",
    )

    acknowledged_on = fields.Date(
        required=True, default=fields.Date.context_today, index=True,
    )
    role_ids = fields.Many2many(
        "law.ack.role", string="Roles",
        help="Which groups this acknowledgement covers for this person.",
    )

    # ── How ─────────────────────────────────────────────────
    method = fields.Selection(
        selection=[
            ("briefing", "Genomgång på plats"),
            ("e_learning", "E-learning / prov"),
            ("self_study", "Egen inläsning"),
            ("external", "Extern utbildning"),
        ],
        default="briefing", required=True,
    )
    evidence = fields.Char(
        help="Provresultat, intyg, deltagarlista — det som styrker att "
             "genomgången ägt rum.",
    )
    attachment_ids = fields.Many2many(
        "ir.attachment", string="Attachments",
        help="Deltagarlista, provresultat, signerad kvittering.",
    )
    note = fields.Text()

    resume_line_id = fields.Many2one(
        "hr.resume.line", string="CV line", readonly=True,
        help="Set when the acknowledgement was also written to the CV.",
    )

    _sql_constraints = [
        (
            "employee_law_version_uniq",
            "UNIQUE(employee_id, law_id, version)",
            "Den här personen har redan kvitterat exakt den här versionen.",
        ),
    ]

    @api.depends("employee_id", "law_id", "version")
    def _compute_name(self):
        for rec in self:
            rec.name = "%s — %s (%s)" % (
                rec.employee_id.name or "",
                rec.law_id.rss_beteckning or rec.law_id.rss_titel or "",
                rec.version or "",
            )

    @api.depends("version", "law_id.rss_subtitel")
    def _compute_is_stale(self):
        for rec in self:
            rec.is_stale = bool(
                rec.law_id.rss_subtitel
                and rec.version
                and rec.law_id.rss_subtitel != rec.version
            )

    @api.onchange("law_id")
    def _onchange_law_id(self):
        """Pre-fill the version with the one currently in force."""
        for rec in self:
            if rec.law_id:
                rec.version = rec.law_id.rss_subtitel or ""

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("version") and vals.get("law_id"):
                law = self.env["document.law"].browse(vals["law_id"])
                vals["version"] = law.rss_subtitel or ""
        records = super().create(vals_list)
        for rec in records:
            rec._mirror_to_resume_line()
        return records

    def _mirror_to_resume_line(self):
        """Write the acknowledgement to the employee's CV.

        hr_skills_certificate already stores certificate_number and
        certificate_issuer on hr.resume.line. Reusing them keeps one place
        for "what has this person been trained in" instead of two.
        """
        line_type = self.env["hr.resume.line.type"].search(
            [("name", "ilike", "certification")], limit=1
        )
        for rec in self:
            if rec.resume_line_id or not rec.employee_id:
                continue
            rec.resume_line_id = self.env["hr.resume.line"].create({
                "employee_id": rec.employee_id.id,
                "name": "Läst: %s" % (
                    rec.law_id.rss_titel or rec.law_id.rss_beteckning
                ),
                "date_start": rec.acknowledged_on,
                "line_type_id": line_type.id if line_type else False,
                "description": rec.note or "",
            }).id

    def action_refresh_to_current(self):
        """Record a fresh acknowledgement of the version now in force."""
        for rec in self:
            current = rec.law_id.rss_subtitel
            if not current or current == rec.version:
                continue
            self.create({
                "employee_id": rec.employee_id.id,
                "law_id": rec.law_id.id,
                "version": current,
                "role_ids": [(6, 0, rec.role_ids.ids)],
                "method": rec.method,
                "acknowledged_on": fields.Date.context_today(self),
                "note": "Uppdaterad efter lagändring (tidigare: %s)" % rec.version,
            })
        return True
