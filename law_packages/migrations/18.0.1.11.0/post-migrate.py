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

"""Fill system_id on package lines, and copy it onto the imported laws.

Same reason as the Applies From migration: the data files carry
noupdate="1", so new values never reach an existing installation.

Category decides the system, because a law is rarely relevant "in general" —
the Work Environment Act belongs to the work environment system, the
Environmental Code to the environmental one.

The xmlid lookup goes through ir.model.data rather than env.ref(): the target
record may live in a module that is installed but whose data this migration
runs before.
"""

import logging

_logger = logging.getLogger(__name__)

# category -> xmlid of the management system
CATEGORY_TO_SYSTEM = {
    "employment": "mgmtsystem_health_safety.system_audit",
    "safety": "mgmtsystem_health_safety.system_audit",
    "environmental": "mgmtsystem_environment.system_environment",
    "data": "law_packages.system_info_security",
    "food": "mgmtsystem_quality.system_quality",
    "product": "mgmtsystem_quality.system_quality",
}


def _resolve(cr, xmlid):
    module, _, name = xmlid.partition(".")
    cr.execute("""
        SELECT res_id FROM ir_model_data
        WHERE module = %s AND name = %s AND model = 'mgmtsystem.system'
    """, (module, name))
    row = cr.fetchone()
    return row[0] if row else None


def migrate(cr, version):
    if not version:
        return

    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'bpm_law_package_line' AND column_name = 'system_id'
    """)
    if not cr.fetchall():
        _logger.info("law_packages: no system_id column, skipping")
        return

    resolved = {}
    cr.execute("""
        SELECT id, category FROM bpm_law_package_line
        WHERE system_id IS NULL AND category IS NOT NULL
    """)
    rows = cr.fetchall()
    if not rows:
        _logger.info("law_packages: every line already has a system")
        return

    filled = 0
    for line_id, category in rows:
        xmlid = CATEGORY_TO_SYSTEM.get(category)
        if not xmlid:
            continue
        if xmlid not in resolved:
            resolved[xmlid] = _resolve(cr, xmlid)
        system_id = resolved[xmlid]
        if not system_id:
            continue
        cr.execute(
            "UPDATE bpm_law_package_line SET system_id = %s WHERE id = %s",
            (system_id, line_id))
        filled += 1

    _logger.info(
        "law_packages: filled system on %s of %s lines", filled, len(rows))

    # Copy onto the laws that are already imported, so the management system
    # sees them without re-applying the package.
    cr.execute("""
        UPDATE document_law dl
           SET system_id = line.system_id
          FROM bpm_law_package_line line
         WHERE dl.rss_beteckning = line.sfs_number
           AND dl.system_id IS NULL
           AND line.system_id IS NOT NULL
    """)
    _logger.info("law_packages: copied system onto %s laws", cr.rowcount)
