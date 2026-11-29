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

"""DEPRECATED — kept as a view over document.acknowledgement.

law.acknowledgement was the first version of this model, before the shape was
recognised as generic. It now shares the table with document.acknowledgement
and adds nothing but a law-shaped API:

    law_id        reads and writes res_id when res_model is document.law
    law_beteckning  the law's designation
    role_ids      the generic role relation, under the old name

RETIREMENT: remove this module once no installation reports it as installed.
Check with:

    env['ir.module.module'].search([('name','=','law_acknowledgement'),
                                    ('state','=','installed')])

The table is not duplicated — this model has no table of its own — so
uninstalling it loses nothing that document_ack does not already hold.
"""

import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class LawAckRole(models.Model):
    """DEPRECATED — use document.ack.role.

    Kept so existing data and references resolve. The two are not the same
    table: law.ack.role still has its own rows from before the split, and the
    migration copies the relation but not the role records themselves. A
    follow-up should merge them; until then this model is read-only in
    practice.
    """

    _name = "law.ack.role"
    _description = "Law acknowledgement role (deprecated)"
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
    """DEPRECATED — a law-shaped view over document.acknowledgement.

    No table of its own: _table points at the generic model's table, so the
    two names are one set of rows. That is what makes the migration a column
    fill rather than a copy.
    """

    _name = "law.acknowledgement"
    _description = "Law acknowledgement (deprecated)"
    _table = "document_acknowledgement"
    # _auto=False is what lets two models share a table: Odoo's relation check
    # accepts a shared schema only when one of the models is non-auto. Without
    # it, every Many2many raises "use the same table and columns".
    _auto = False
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

    # ── The generic columns ───────────────────────────────────────────
    #
    # Sharing a table does not share fields: each model declares its own, and
    # they map onto the same columns. These two are the ones the generic
    # model actually stores; law_id is a view over them.

    res_model = fields.Char(
        string="Document type", index=True,
    )
    res_id = fields.Integer(
        string="Document", index=True,
    )
    res_name = fields.Char(string="Document name")
    version_detail = fields.Char()

    # ── The law-shaped API ────────────────────────────────────────────

    # Not stored: the column that carries this is res_id. A stored compute
    # would ask the ORM for a law_id column that does not exist in the shared
    # table — which is what the first run after migration hit.
    law_id = fields.Many2one(
        "document.law", string="Law", ondelete="restrict",
        compute="_compute_law_id", search="_search_law_id", readonly=False,
        help="Reads and writes res_id when res_model is document.law.",
    )
    law_beteckning = fields.Char(
        related="law_id.rss_beteckning", readonly=True,
    )

    version = fields.Char(
        string="Version read", required=True,
        help="The law's 't.o.m. SFS ...' marker at the time of reading.",
    )
    current_version = fields.Char(
        related="law_id.rss_subtitel", readonly=True,
        string="Version in force",
    )
    is_stale = fields.Boolean(
        compute="_compute_is_stale", search="_search_is_stale",
        help="The law has been amended since this acknowledgement. Not "
             "stored: the marker lives on document.law and cannot be depended "
             "on across models.",
    )

    acknowledged_on = fields.Date(
        required=True, default=fields.Date.context_today, index=True,
    )
    # Not a Many2many of its own: two models sharing a table cannot each own a
    # relation table — Odoo raises "use the same table and columns". The data
    # lives in document.acknowledgement.role_ids.
    #
    # document.acknowledgement.role_ids points at document.ack.role, not at
    # law.ack.role. The old role records are left in place; the migration
    # copies the relation, not the role table. Merging the two role tables is
    # a separate job, noted in the module docstring.
    role_ids = fields.Many2many(
        "document.ack.role", string="Roles",
        help="Alias of document.acknowledgement.role_ids.",
    )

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
        help="Alias of document.acknowledgement.attachment_ids.",
    )
    note = fields.Text()

    resume_line_id = fields.Many2one(
        "hr.resume.line", string="CV line", readonly=True,
        help="Set when the acknowledgement was also written to the CV.",
    )

    # ── Bridge to the generic columns ─────────────────────────────────

    @api.depends("res_id", "res_model")
    def _compute_law_id(self):
        for rec in self:
            rec.law_id = rec.res_id if rec.res_model == "document.law" else False

    @api.depends("employee_id", "law_id", "version")
    def _compute_name(self):
        for rec in self:
            rec.name = "%s — %s (%s)" % (
                rec.employee_id.name or "",
                rec.law_id.rss_beteckning or rec.law_id.rss_titel or "",
                rec.version or "",
            )

    def _search_is_stale(self, operator, value):
        """Delegate the filter to the generic model."""
        generic_ids = self.env["document.acknowledgement"].search(
            [("is_stale", operator, value)]).ids
        return [("id", "in", generic_ids)]

    def _search_law_id(self, operator, value):
        """Filter by law through the generic columns."""
        return [
            ("res_model", "=", "document.law"),
            ("res_id", operator, value),
        ]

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
        """Write through to the generic columns.

        A record created through this model must be indistinguishable from one
        created through document.acknowledgement, or the two names would drift
        apart inside the same table.
        """
        for vals in vals_list:
            if vals.get("law_id") and not vals.get("res_id"):
                vals["res_id"] = vals["law_id"]
                vals["res_model"] = "document.law"
            if not vals.get("version") and vals.get("law_id"):
                law = self.env["document.law"].browse(vals["law_id"])
                vals["version"] = law.rss_subtitel or ""
            if not vals.get("res_name") and vals.get("law_id"):
                law = self.env["document.law"].browse(vals["law_id"])
                vals["res_name"] = law.display_name
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("law_id") and not vals.get("res_id"):
            vals["res_id"] = vals["law_id"]
            vals["res_model"] = "document.law"
        return super().write(vals)

    def _mirror_to_resume_line(self):
        """Delegated: the generic model owns the CV mirroring."""
        return self.env["document.acknowledgement"].browse(
            self.ids)._mirror_to_resume_line()

    def action_refresh_to_current(self):
        """Delegated: the generic model owns the refresh."""
        return self.env["document.acknowledgement"].browse(
            self.ids).action_refresh_to_current()
