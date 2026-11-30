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

"""Fill Applies From on package lines that were seeded without it.

The package data files carry noupdate="1" so a customer's own edits survive an
upgrade — which also means the new size_category values in those files never
reach an existing installation. This migration fills them by SFS number.

Only rows where size_category is empty are touched. A customer who has set it
themselves keeps their value.
"""

import logging

_logger = logging.getLogger(__name__)

# The same table as in the data files. Kept here rather than imported: a
# migration must not depend on code that may change after it has run.
THRESHOLDS = {
    # 50 anställda — arbetsmiljökommitté (AML 6:8)
    "1977:1160": ("medium", "50_employees"),
    "1977:1166": ("medium", "50_employees"),
    # 10 anställda — arbetsanpassning/rehab (AFS 2020:5)
    "1982:80": ("small", "10_employees"),
    "1982:673": ("small", "10_employees"),
    "1977:480": ("small", "10_employees"),
    "2008:567": ("small", "10_employees"),
    # 250 anställda — hållbarhetsrapport (ÅRL 6:10)
    "1995:1554": ("large", "250_employees"),
    # AFS — myndighetsföreskrifter
    "AFS 2023:1": ("small", "5_employees"),
    "AFS 2023:3": ("micro", False),
    "AFS 2023:10": ("micro", False),
    "AFS 2023:11": ("micro", False),
    "AFS 2023:12": ("micro", False),
    "AFS 2023:13": ("micro", False),
}

DEFAULT_SIZE = "micro"


def migrate(cr, version):
    if not version:
        return

    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'bpm_law_package_line'
          AND column_name = 'size_category'
    """)
    if not cr.fetchall():
        _logger.info("law_packages: no size_category column yet, skipping")
        return

    cr.execute("""
        SELECT id, sfs_number FROM bpm_law_package_line
        WHERE size_category IS NULL
    """)
    rows = cr.fetchall()
    if not rows:
        _logger.info("law_packages: every line already has Applies From")
        return

    filled = 0
    for line_id, sfs_number in rows:
        size, threshold = THRESHOLDS.get(
            (sfs_number or "").strip(), (DEFAULT_SIZE, None))
        cr.execute("""
            UPDATE bpm_law_package_line
               SET size_category = %s, size_threshold = %s
             WHERE id = %s
        """, (size, threshold, line_id))
        filled += 1

    _logger.info(
        "law_packages: filled Applies From on %s of %s lines",
        filled, len(rows))
