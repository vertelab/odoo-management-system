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

"""Move law_acknowledgement rows into document_acknowledgement.

The old table had law_id; the new one has res_model / res_id. Both carry the
same data, so this is a column fill rather than a row copy — but the tables
are separate, so the rows are inserted into the new one and the old one is
dropped afterwards.

Idempotent: running it twice finds nothing left to move.
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return

    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'law_acknowledgement'
    """)
    old_columns = {row[0] for row in cr.fetchall()}
    if not old_columns:
        _logger.info("law_acknowledgement: no old table, nothing to migrate")
        return

    cr.execute("SELECT count(*) FROM law_acknowledgement")
    total = cr.fetchone()[0]
    if not total:
        _logger.info("law_acknowledgement: old table is empty")
        return

    # Rows already in the new table (by employee + law + version) are skipped,
    # so a partially completed migration can be re-run safely.
    cr.execute("""
        INSERT INTO document_acknowledgement
            (employee_id, department_id, company_id, res_model, res_id,
             res_name, version, method, evidence, acknowledged_on, note,
             create_uid, create_date, write_uid, write_date)
        SELECT
            la.employee_id, la.department_id, la.company_id,
            'document.law', la.law_id,
            COALESCE(dl.rss_titel, la.law_beteckning, ''),
            la.version, la.method, la.evidence, la.acknowledged_on, la.note,
            la.create_uid, la.create_date, la.write_uid, la.write_date
        FROM law_acknowledgement la
        LEFT JOIN document_law dl ON dl.id = la.law_id
        WHERE la.law_id IS NOT NULL
          AND NOT EXISTS (
              SELECT 1 FROM document_acknowledgement da
              WHERE da.employee_id = la.employee_id
                AND da.res_model = 'document.law'
                AND da.res_id = la.law_id
                AND da.version = la.version
          )
    """)
    moved = cr.rowcount

    # The many2many to the old role table has to follow the rows.
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'law_acknowledgement_law_ack_role_rel'
    """)
    if cr.fetchall():
        cr.execute("""
            INSERT INTO document_acknowledgement_document_ack_role_rel
                (document_acknowledgement_id, document_ack_role_id)
            SELECT da.id, rel.law_ack_role_id
            FROM law_acknowledgement la
            JOIN law_acknowledgement_law_ack_role_rel rel
              ON rel.law_acknowledgement_id = la.id
            JOIN document_acknowledgement da
              ON da.employee_id = la.employee_id
             AND da.res_model = 'document.law'
             AND da.res_id = la.law_id
             AND da.version = la.version
            WHERE NOT EXISTS (
                SELECT 1 FROM document_acknowledgement_document_ack_role_rel x
                WHERE x.document_acknowledgement_id = da.id
                  AND x.document_ack_role_id = rel.law_ack_role_id
            )
        """)

    _logger.info(
        "law_acknowledgement: moved %s of %s rows into "
        "document_acknowledgement", moved, total)
