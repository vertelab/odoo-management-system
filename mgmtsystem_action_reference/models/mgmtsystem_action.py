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

from odoo import api, fields, models

# What an action can point at. Deliberately a short list: a reference field
# that accepts every model in the database is a field nobody fills in
# consistently, and the link becomes useless.
SOURCE_MODELS = [
    "document.page",        # policy, rutin, kunskapsdokument
    "document.law",         # lag eller förordning
    "mgmtsystem.nonconformity",
    "mgmtsystem.audit",
    "mgmtsystem.hazard",
    "mgmtsystem.review",
    "agreement",            # avtal, biträdesavtal
    "project.task",
]


class MgmtsystemAction(models.Model):
    """The document that caused the action."""

    _inherit = "mgmtsystem.action"

    source_reference = fields.Reference(
        selection=lambda self: self._source_model_selection(),
        string="Referens",
        help="Dokumentet som föranledde åtgärden — en policy, en avvikelse, "
             "en lag. Länken går att klicka på när fältet är ifyllt.",
    )
    source_name = fields.Char(
        string="Referensnamn", readonly=True,
        help="Namnet kopierat vid tillfället. Gör åtgärden läsbar även om "
             "dokumentet senare tas bort.",
    )

    @api.model
    def _source_model_selection(self):
        """Only the models that exist in this installation."""
        selection = []
        for model_name in SOURCE_MODELS:
            if model_name not in self.env:
                continue
            model = self.env[model_name]
            selection.append((model_name, model._description))
        return selection

    @api.onchange("source_reference")
    def _onchange_source_reference(self):
        """Copy the display name when the reference changes.

        An onchange, not a compute: the name is a point-in-time copy, and a
        compute would rewrite it whenever the document was renamed — which
        would make the stored value meaningless.
        """
        for action in self:
            if not action.source_reference:
                action.source_name = False
                continue
            action.source_name = action.source_reference.display_name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("source_reference") and not vals.get("source_name"):
                vals["source_name"] = self._resolve_reference_name(
                    vals["source_reference"])
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("source_reference") and not vals.get("source_name"):
            vals["source_name"] = self._resolve_reference_name(
                vals["source_reference"])
        return super().write(vals)

    @api.model
    def _resolve_reference_name(self, reference):
        """'document.page,12' -> the record's display name, or False."""
        try:
            model_name, res_id = (reference or "").split(",", 1)
        except ValueError:
            return False
        if model_name not in self.env or not res_id.isdigit():
            return False
        record = self.env[model_name].browse(int(res_id)).exists()
        return record.display_name if record else False
