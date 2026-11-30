# -*- coding: utf-8 -*-
"""Fill source on package lines, on the packages, and on imported laws.

Prefix decides the source: AFS belongs to Arbetsmiljöverket, BFS to Boverket,
EG/EU to EUR-Lex. A row with an SFS number needs no source — Riksdagen is the
default and is resolved by designation.

Same noupdate="1" reason as the previous migrations: the data files carry it
so a customer's edits survive, which also means new values never reach an
existing installation. The many2many between package and source is written
here too, because a stored compute on a m2m does not backfill on upgrade.
"""

import logging

_logger = logging.getLogger(__name__)

PREFIX_TO_XMLID = {
    "AFS": "document_law.source_arbetsmiljoverket",
    "BFS": "document_law.source_boverket",
    "ELSÄK-FS": "document_law.source_elsakerhetsverket",
    "LIVSFS": "document_law.source_livsmedelsverket",
    "EG": "document_law.source_eurlex",
    "EU": "document_law.source_eurlex",
    "Advokatsamfundet": "document_law.source_manual",
}


def _resolve(cr, xmlid):
    module, _, name = xmlid.partition(".")
    cr.execute("""
        SELECT res_id FROM ir_model_data
        WHERE module = %s AND name = %s AND model = 'document.law.source'
    """, (module, name))
    row = cr.fetchone()
    return row[0] if row else None


def migrate(cr, version):
    if not version:
        return

    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'bpm_law_package_line' AND column_name = 'source_id'
    """)
    if not cr.fetchall():
        return

    # 1. Line -> source
    cr.execute("""
        SELECT id, sfs_number FROM bpm_law_package_line
        WHERE source_id IS NULL AND sfs_number IS NOT NULL
    """)
    rows = cr.fetchall()

    resolved = {}
    filled = 0
    for line_id, sfs_number in rows:
        value = (sfs_number or "").strip()
        if value[:1].isdigit():
            continue  # SFS — Riksdagen resolves by designation
        for prefix, xmlid in PREFIX_TO_XMLID.items():
            if value.startswith(prefix):
                if xmlid not in resolved:
                    resolved[xmlid] = _resolve(cr, xmlid)
                if resolved[xmlid]:
                    cr.execute(
                        "UPDATE bpm_law_package_line SET source_id = %s "
                        "WHERE id = %s", (resolved[xmlid], line_id))
                    filled += 1
                break

    _logger.info(
        "law_packages: filled source on %s of %s non-SFS lines",
        filled, len(rows))

    # 2. Package -> sources, derived from its lines. The stored compute on the
    #    m2m does not backfill on upgrade, so it is written here.
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'bpm_law_package_document_law_source_rel'
    """)
    if cr.fetchall():
        cr.execute("""
            INSERT INTO bpm_law_package_document_law_source_rel
                (bpm_law_package_id, document_law_source_id)
            SELECT DISTINCT line.package_id, line.source_id
            FROM bpm_law_package_line line
            WHERE line.source_id IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1 FROM bpm_law_package_document_law_source_rel x
                  WHERE x.bpm_law_package_id = line.package_id
                    AND x.document_law_source_id = line.source_id
              )
        """)
        _logger.info(
            "law_packages: linked %s package/source pairs", cr.rowcount)

    # 3. Copy onto the laws already imported.
    cr.execute("""
        UPDATE document_law dl
           SET source_id = line.source_id
          FROM bpm_law_package_line line
         WHERE dl.rss_beteckning = line.sfs_number
           AND dl.source_id IS NULL
           AND line.source_id IS NOT NULL
    """)
    _logger.info("law_packages: copied source onto %s laws", cr.rowcount)
