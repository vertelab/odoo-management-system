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

"""Move law.ack.role rows into document.ack.role.

Two role tables existed: law.ack.role from the first version of this module,
and document.ack.role from document_ack. The generic one seeded only
all_staff and management; the four trade roles lived only in the old table.

Matching is on code, not on id: all_staff and management exist in both, and
the other four exist only in the old one. A role whose code is already present
is not duplicated — the existing row wins, and any relation that pointed at
the old row is repointed at the new one.

Idempotent: running it twice finds nothing left to move.
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return

    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'law_ack_role'
    """)
    if not cr.fetchall():
        _logger.info("law_ack_role: no old table, nothing to migrate")
        return

    # 1. Copy the roles that exist only in the old table.
    cr.execute("""
        INSERT INTO document_ack_role
            (name, code, sequence, description, active,
             create_uid, create_date, write_uid, write_date)
        SELECT
            la.name, la.code, la.sequence, la.description, la.active,
            la.create_uid, la.create_date, la.write_uid, la.write_date
        FROM law_ack_role la
        WHERE NOT EXISTS (
            SELECT 1 FROM document_ack_role da WHERE da.code = la.code
        )
    """)
    copied = cr.rowcount
    _logger.info("law_ack_role: copied %s new roles", copied)

    # 2. Repoint the employee relation. hr_employee_law_ack_role_rel is the
    #    old m2m; document_ack_role_hr_employee_rel is the new one.
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'hr_employee_law_ack_role_rel'
    """)
    if cr.fetchall():
        cr.execute("""
            INSERT INTO document_ack_role_hr_employee_rel
                (hr_employee_id, document_ack_role_id)
            SELECT rel.hr_employee_id, da.id
            FROM hr_employee_law_ack_role_rel rel
            JOIN law_ack_role la ON la.id = rel.law_ack_role_id
            JOIN document_ack_role da ON da.code = la.code
            WHERE NOT EXISTS (
                SELECT 1 FROM document_ack_role_hr_employee_rel x
                WHERE x.hr_employee_id = rel.hr_employee_id
                  AND x.document_ack_role_id = da.id
            )
        """)
        _logger.info(
            "law_ack_role: repointed %s employee role links", cr.rowcount)

    # 3. Repoint the law relation. document_law_law_ack_role_rel is the old
    #    m2m behind ack_required_role_ids on document.law.
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'document_law_law_ack_role_rel'
    """)
    if cr.fetchall():
        cr.execute("""
            INSERT INTO document_ack_role_document_law_rel
                (document_law_id, document_ack_role_id)
            SELECT rel.document_law_id, da.id
            FROM document_law_law_ack_role_rel rel
            JOIN law_ack_role la ON la.id = rel.law_ack_role_id
            JOIN document_ack_role da ON da.code = la.code
            WHERE NOT EXISTS (
                SELECT 1 FROM document_ack_role_document_law_rel x
                WHERE x.document_law_id = rel.document_law_id
                  AND x.document_ack_role_id = da.id
            )
        """)
        _logger.info(
            "law_ack_role: repointed %s law role links", cr.rowcount)

    # 4. Repoint the acknowledgement relation, if the old one ever held rows.
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'law_ack_role_law_acknowledgement_rel'
    """)
    if cr.fetchall():
        cr.execute("""
            INSERT INTO document_ack_role_document_acknowledgement_rel
                (document_acknowledgement_id, document_ack_role_id)
            SELECT rel.law_acknowledgement_id, da.id
            FROM law_ack_role_law_acknowledgement_rel rel
            JOIN law_ack_role la ON la.id = rel.law_ack_role_id
            JOIN document_ack_role da ON da.code = la.code
            WHERE NOT EXISTS (
                SELECT 1
                FROM document_ack_role_document_acknowledgement_rel x
                WHERE x.document_acknowledgement_id = rel.law_acknowledgement_id
                  AND x.document_ack_role_id = da.id
            )
        """)
        _logger.info(
            "law_ack_role: repointed %s acknowledgement role links",
            cr.rowcount)

    cr.execute("SELECT count(*) FROM document_ack_role")
    _logger.info(
        "law_ack_role: %s roles now in document_ack_role", cr.fetchone()[0])
