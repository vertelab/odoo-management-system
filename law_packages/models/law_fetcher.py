# Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import logging

import requests

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class LawFetcher(models.TransientModel):
    """Hämtar en föreskrift och kontrollerar att den finns.

    Adressen kommer från document.law.source, inte från en dict här. Tidigare
    fanns url_template på två ställen — här och i källmodellen — och de kunde
    glida isär utan att någon märkte det. Nu finns den på ett ställe, och den
    här wizarden är en konsument av den.

    Den laddar inte ner innehållet: document.law äger lagposten, och en PDF är
    ett dokument — inte en lagtext vi kan söka i.
    """

    _name = 'law.fetcher'
    _description = 'Hämta föreskrift'

    source_id = fields.Many2one(
        'document.law.source', string='Källa', required=True,
        domain="[('url_template', '!=', False)]",
        help='Källan avgör adressen. Endast källor med en URL-mall kan '
             'hämta automatiskt.',
    )
    designation = fields.Char(
        string='Beteckning', required=True,
        placeholder='t.ex. 2023:3 eller 2025:11',
        help='År:nummer, med eller utan myndighetsprefix.',
    )
    url = fields.Char(string='URL', compute='_compute_url')
    available = fields.Boolean(string='Filen finns', readonly=True)
    http_status = fields.Integer(string='HTTP-status', readonly=True)
    checked = fields.Boolean(readonly=True)

    @api.depends('source_id', 'designation')
    def _compute_url(self):
        for rec in self:
            rec.url = rec._build_url()

    def _build_url(self):
        """Adressen, från källans mall.

        Källan äger både mall och prefixavskalning — se
        document.law.source._url_for. Att bygga URL:en här hade varit att
        återinföra den andra sanningen.
        """
        self.ensure_one()
        if not self.source_id or not self.designation:
            return False
        return self.source_id._url_for(self.designation)

    def action_check(self):
        """Kontrollera att filen finns, utan att ladda ner den.

        HEAD räcker: vi vill veta om sökvägen är rätt, inte läsa innehållet.
        En föreskrift är ofta flera hundra kilobyte och behöver inte passera
        Odoo för att vi ska veta att den finns.
        """
        self.ensure_one()
        if not self.url:
            raise UserError(_(
                'Kunde inte bygga en adress av %(designation)s hos '
                '%(source)s. Kontrollera att beteckningen är år:nummer.',
            ) % {
                'designation': self.designation,
                'source': self.source_id.name,
            })
        try:
            response = requests.head(self.url, timeout=15, allow_redirects=True)
        except requests.RequestException as exc:
            raise UserError(_('Kunde inte nå %s: %s') % (self.url, exc)) from exc
        self.write({
            'http_status': response.status_code,
            'available': response.status_code == 200,
            'checked': True,
        })
        # The source records the outcome, so a broken template is visible
        # where the template lives rather than only in this transient record.
        self.source_id.write({
            'last_sync': fields.Datetime.now(),
            'last_status': '%s — HTTP %s' % (
                self.designation, response.status_code),
        })
        if response.status_code != 200:
            raise UserError(
                _('Filen finns inte (%(status)s): %(url)s')
                % {'status': response.status_code, 'url': self.url}
            )
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
