"""BPM Law Packages — Pre-configured law sets for business types.

Provides:
    bpm.law.package — A named collection of relevant laws for a business type
    bpm.law.package.line — Individual law within a package (SFS number, name, category)

Integration:
    res.company — Select active packages per company
    res.config.settings — UI to choose business type packages

The system auto-creates document.law records when a package is activated.
"""

import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

# ── Law categories ─────────────────────────────────────────

LAW_CATEGORIES = [
    ("corporate", "Company Law"),
    ("accounting", "Accounting & Auditing"),
    ("employment", "Employment & Work Environment"),
    ("tax", "Tax & VAT"),
    ("data", "Data Protection & Privacy"),
    ("environmental", "Environmental"),
    ("product", "Product Safety & Liability"),
    ("food", "Food & Beverage"),
    ("alcohol", "Alcohol & Tobacco"),
    ("premises", "Premises & Building"),
    ("ip", "Intellectual Property"),
    ("marketing", "Marketing & Consumer"),
    ("safety", "Safety & Security"),
    ("transport", "Transport & Logistics"),
    ("other", "Other"),
]

BUSINESS_TYPES = [
    ("consulting", "Consulting Firm"),
    ("law_firm", "Law Firm / Advokatbyrå"),
    ("manufacturing", "Manufacturing"),
    ("restaurant", "Restaurant"),
    ("retail", "Retail Store / Butik"),
    ("webshop", "Web Shop / E-handel"),
    ("elevator", "Elevator / Hissföretag"),
    ("construction", "Construction / Bygg och anläggning"),
    ("accounting", "Accounting Firm / Redovisningsbyrå"),
    ("insurance", "Insurance Broker / Försäkringsförmedlare"),
]

# Size categories according to Swedish law thresholds
SIZE_CATEGORIES = [
    ("micro", "Micro (0-4 employees)"),
    ("small", "Small (5-49 employees)"),     # Skyddsombud required
    ("medium", "Medium (50-249 employees)"),  # Arbetsmiljökommitté, DPO recommended
    ("large", "Large (250+ employees)"),       # Full compliance, sustainability reporting
]

# Size thresholds that trigger specific requirements
SIZE_THRESHOLDS = [
    ("5_employees", "5+ employees — Skyddsombud required (AML 6:2)"),
    ("10_employees", "10+ employees — Arbetsanpassning/rehab (AFS 2020:5)"),
    ("50_employees", "50+ employees — Arbetsmiljökommitté (AML 6:8)"),
    ("250_employees", "250+ employees — Hållbarhetsrapport (ÅRL 6:10)"),
    ("3_more_2yr", ">3 employees avg 2yr, >1.5M balance, >3M revenue — Revisionsplikt"),
    ("250_emp_40m", "250+ emp or 40M+ revenue — GDPR DPO required"),
]


class BPMLawPackage(models.Model):
    """A pre-configured set of relevant laws for a business type.

    Example: "Consulting Firm" package contains Aktiebolagslagen,
    Bokföringslagen, GDPR, etc.
    """

    _name = "bpm.law.package"
    _description = "Law Package"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    description = fields.Text(
        string="Description",
        help="What kind of business this package is for",
    )
    business_type = fields.Selection(
        BUSINESS_TYPES, string="Business Type",
        help="Primary business type this package targets",
    )
    size_category = fields.Selection(
        SIZE_CATEGORIES, string="Recommended For",
        help="Company size this package is most relevant for. "
             "Larger packages include all laws from smaller sizes.",
        default="small",
    )
    active = fields.Boolean(default=True)

    # ── Package contents ────────────────────────────────────

    line_ids = fields.One2many(
        "bpm.law.package.line", "package_id", string="Laws",
    )
    law_count = fields.Integer(
        compute="_compute_law_count", string="Number of Laws",
    )

    # ── Which sources this package needs ────────────────────
    #
    # A package tells you which publishers it depends on: the restaurant
    # package needs Riksdagen for the statutes, Livsmedelsverket for LIVSFS
    # and EUR-Lex for the hygiene regulation. Declaring it here means the
    # sources can be checked before an import, not discovered halfway.

    source_ids = fields.Many2many(
        "document.law.source", string="Sources",
        compute="_compute_source_ids", store=True, readonly=False,
        help="The publishers this package draws on. Derived from the lines, "
             "but editable to declare a source before its first line exists.",
    )

    # ── Track which companies use this package ──────────────

    company_ids = fields.Many2many(
        "res.company", "bpm_law_package_company_rel",
        "package_id", "company_id",
        string="Active For Companies",
        help="Companies that have activated this package",
    )

    @api.depends("line_ids")
    def _compute_law_count(self):
        for rec in self:
            rec.law_count = len(rec.line_ids)

    @api.depends("line_ids.source_id")
    def _compute_source_ids(self):
        for rec in self:
            rec.source_ids = rec.line_ids.mapped("source_id")

    def action_apply_to_company(self):
        """Fetch every law in this package into document.law.

        The package carries the SFS designation, not the law text. Fetching
        goes through document_law.import_law_by_designation() so the record
        gets the real Riksdagen document id (sfs-2006-804), the full text and
        the current "t.o.m. SFS ..." marker. Writing the record by hand here
        produced a stub whose rss_dok_id was the bare designation, which did
        not collide with the imported record and left two rows for one law.

        Agencies without a Riksdagen feed (Arbetsmiljöverket, Livsmedelsverket,
        Boverket) cannot be fetched this way; those lines are reported back
        instead of silently skipped.
        """
        self.ensure_one()
        company = self.env.company
        law_model = self.env["document.law"].with_company(company)

        self.company_ids = [(4, company.id)]

        created = updated = 0
        unchanged = 0
        manual = []

        for line in self.line_ids:
            sfs = (line.sfs_number or "").strip()
            if not sfs or not sfs[0].isdigit():
                # AFS 2023:12, LIVSFS 2014:4, EG 852/2004 ... not in the
                # Riksdagen catalogue.
                manual.append(line.name)
                continue
            try:
                result = law_model.import_law_by_designation(sfs)
            except UserError:
                manual.append(line.name)
                continue
            if result == "created":
                created += 1
            elif result == "updated":
                updated += 1
            else:
                unchanged += 1

            record = law_model.search(
                [("company_id", "=", company.id), ("rss_beteckning", "=", sfs)],
                limit=1,
            )
            if record:
                line.document_law_id = record.id
                if line.source_id and record.source_id != line.source_id:
                    record.source_id = line.source_id
                # The line wins: an explicit system on the package line is a
                # statement about this business type, and should correct a law
                # that was imported without one.
                if line.system_id and record.system_id != line.system_id:
                    record.system_id = line.system_id

        message = _(
            "'%(package)s': %(created)d nya, %(updated)d uppdaterade, "
            "%(unchanged)d oförändrade."
        ) % {
            "package": self.name,
            "created": created,
            "updated": updated,
            "unchanged": unchanged,
        }
        if manual:
            message += " " + _(
                "%(count)d rader kräver manuell hämtning (myndighetsföreskrift "
                "eller EU-förordning): %(names)s"
            ) % {
                "count": len(manual),
                "names": ", ".join(manual),
            }

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Package Applied"),
                "message": message,
                "type": "warning" if manual else "success",
                "sticky": bool(manual),
            },
        }


class BPMLawPackageLine(models.Model):
    """A single law within a package."""

    _name = "bpm.law.package.line"
    _description = "Law Package Line"
    _order = "category, sequence, name"

    package_id = fields.Many2one(
        "bpm.law.package", string="Package",
        required=True, ondelete="cascade",
    )
    name = fields.Char(
        string="Law Name", required=True,
        help="Full name of the law, e.g. 'Aktiebolagslag (2005:551)'",
    )
    sfs_number = fields.Char(
        string="SFS Number", required=True, index=True,
        help="Swedish Code of Statutes number, e.g. '2005:551'",
    )
    department = fields.Char(
        string="Department/Agency",
        help="Issuing government department, e.g. 'Justitiedepartementet'",
    )
    category = fields.Selection(
        LAW_CATEGORIES, string="Category", required=True,
    )
    description = fields.Text(
        string="Relevance Note",
        help="Why this law is relevant for this business type",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    # ── Size-based applicability ────────────────────────────

    size_category = fields.Selection(
        SIZE_CATEGORIES, string="Applies From",
        help="Company size at which this law becomes especially relevant. "
             "Used to filter packages based on company size.",
    )
    size_threshold = fields.Selection(
        SIZE_THRESHOLDS, string="Trigger Threshold",
        help="Specific legal threshold that activates this requirement",
    )
    min_employees = fields.Integer(
        string="Min Employees",
        help="Minimum number of employees for this requirement to apply",
    )

    # ── Where the text comes from ───────────────────────────
    #
    # A row with an SFS number is fetched from Riksdagen by default, but
    # "2023:508" and "AFS 2023:3" are not in the statute register at all.
    # Without a source the importer can only report them as manual; with one
    # it knows where to look.

    source_id = fields.Many2one(
        "document.law.source", string="Source",
        help="Where this law is published. Leave empty to resolve by "
             "designation — Riksdagen for SFS, manual otherwise.",
    )

    # ── Which management system the law belongs to ──────────
    #
    # A law is rarely relevant "in general": the Work Environment Act belongs
    # to the work environment system, the Environmental Code to the
    # environmental one. Without this the package imports laws with no system
    # and the management system has nothing to file them under.

    system_id = fields.Many2one(
        "mgmtsystem.system", string="System",
        help="The management system this law belongs to. Copied onto the law "
             "when the package is applied.",
    )

    # ── Link to actual law record ───────────────────────────

    document_law_id = fields.Many2one(
        "document.law", string="Law Record",
        help="Linked document.law record (auto-created on activation)",
        readonly=True,
    )


# ── Lagen.nu / Lagrummet.se Import ─────────────────────────

SFS_LAW_DATABASE = {
    "1977:1160": {
        "name": "Arbetsmiljölag (1977:1160)",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/1977:1160",
        "keywords": ["arbetsmiljö", "skydd", "sam"],
    },
    "2005:551": {
        "name": "Aktiebolagslag (2005:551)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/2005:551",
        "keywords": ["bolag", "aktiebolag", "styrelse"],
    },
    "1999:1078": {
        "name": "Bokföringslag (1999:1078)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/1999:1078",
        "keywords": ["bokföring", "redovisning"],
    },
    "1995:1554": {
        "name": "Årsredovisningslag (1995:1554)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/1995:1554",
        "keywords": ["årsredovisning", "årsbokslut"],
    },
    "2023:200": {
        "name": "Mervärdesskattelag (2023:200)",
        "department": "Finansdepartementet",
        "lagennu_url": "https://lagen.nu/2023:200",
        "keywords": ["moms", "mervärdesskatt"],
    },
    "1999:1229": {
        "name": "Inkomstskattelag (1999:1229)",
        "department": "Finansdepartementet",
        "lagennu_url": "https://lagen.nu/1999:1229",
        "keywords": ["skatt", "inkomst"],
    },
    "2008:567": {
        "name": "Diskrimineringslag (2008:567)",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/2008:567",
        "keywords": ["diskriminering", "jämställdhet"],
    },
    "2006:804": {
        "name": "Livsmedelslag (2006:804)",
        "department": "Landsbygds- och infrastrukturdepartementet",
        "lagennu_url": "https://lagen.nu/2006:804",
        "keywords": ["livsmedel", "mat", "hygien"],
    },
    "2010:1622": {
        "name": "Alkohollag (2010:1622)",
        "department": "Socialdepartementet",
        "lagennu_url": "https://lagen.nu/2010:1622",
        "keywords": ["alkohol", "servering", "tillstånd"],
    },
    "1998:808": {
        "name": "Miljöbalk (1998:808)",
        "department": "Klimat- och näringslivsdepartementet",
        "lagennu_url": "https://lagen.nu/1998:808",
        "keywords": ["miljö", "avfall", "kemikalier"],
    },
    "2008:486": {
        "name": "Marknadsföringslag (2008:486)",
        "department": "Finansdepartementet",
        "lagennu_url": "https://lagen.nu/2008:486",
        "keywords": ["marknadsföring", "reklam"],
    },
    "1960:729": {
        "name": "Upphovsrättslag (1960:729)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/1960:729",
        "keywords": ["upphovsrätt", "immaterialrätt", "copyright"],
    },
    "2018:218": {
        "name": "Lag med kompletterande bestämmelser till EU:s dataskyddsförordning (2018:218)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/2018:218",
        "keywords": ["gdpr", "dataskydd", "personuppgifter"],
    },
    "1982:80": {
        "name": "Lag om anställningsskydd (1982:80)",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/1982:80",
        "keywords": ["las", "anställning", "uppsägning"],
    },
    "2010:900": {
        "name": "Plan- och bygglag (2010:900)",
        "department": "Landsbygds- och infrastrukturdepartementet",
        "lagennu_url": "https://lagen.nu/2010:900",
        "keywords": ["bygglov", "byggnad"],
    },
    "1915:218": {
        "name": "Avtalslag (1915:218)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/1915:218",
        "keywords": ["avtal", "fullmakt"],
    },
    "2010:1011": {
        "name": "Lag (2010:1011) om brandfarliga och explosiva varor",
        "department": "Försvarsdepartementet",
        "lagennu_url": "https://lagen.nu/2010:1011",
        "keywords": ["brandfarlig", "explosiv", "heta arbeten"],
    },
    "2003:778": {
        "name": "Lag (2003:778) om skydd mot olyckor",
        "department": "Försvarsdepartementet",
        "lagennu_url": "https://lagen.nu/2003:778",
        "keywords": ["brandskydd", "lso", "räddningstjänst"],
    },
    "2016:732": {
        "name": "Elsäkerhetslag (2016:732)",
        "department": "Klimat- och näringslivsdepartementet",
        "lagennu_url": "https://lagen.nu/2016:732",
        "keywords": ["el", "elsäkerhet"],
    },
    "2011:338": {
        "name": "Plan- och byggförordning (2011:338)",
        "department": "Landsbygds- och infrastrukturdepartementet",
        "lagennu_url": "https://lagen.nu/2011:338",
        "keywords": ["bygglov", "pbf"],
    },
    "1977:1166": {
        "name": "Arbetsmiljöförordning (1977:1166)",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/1977:1166",
        "keywords": ["arbetsmiljö", "sam", "anmälan"],
    },
    "1982:673": {
        "name": "Arbetstidslag (1982:673)",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/1982:673",
        "keywords": ["arbetstid", "övertid", "dygnsvila"],
    },
    "1977:480": {
        "name": "Semesterlag (1977:480)",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/1977:480",
        "keywords": ["semester", "semesterlön"],
    },
    "1998:899": {
        "name": "Förordning (1998:899) om miljöfarlig verksamhet och hälsoskydd",
        "department": "Klimat- och näringslivsdepartementet",
        "lagennu_url": "https://lagen.nu/1998:899",
        "keywords": ["miljöfarlig", "anmälan", "tillstånd"],
    },
    "1998:901": {
        "name": "Förordning (1998:901) om verksamhetsutövares egenkontroll",
        "department": "Klimat- och näringslivsdepartementet",
        "lagennu_url": "https://lagen.nu/1998:901",
        "keywords": ["egenkontroll", "miljö"],
    },
    "2020:614": {
        "name": "Avfallsförordning (2020:614)",
        "department": "Klimat- och näringslivsdepartementet",
        "lagennu_url": "https://lagen.nu/2020:614",
        "keywords": ["avfall", "byggavfall", "sortering"],
    },
    "2006:263": {
        "name": "Lag (2006:263) om transport av farligt gods",
        "department": "Landsbygds- och infrastrukturdepartementet",
        "lagennu_url": "https://lagen.nu/2006:263",
        "keywords": ["adr", "farligt gods", "transport"],
    },
    "2004:451": {
        "name": "Produktsäkerhetslag (2004:451)",
        "department": "Klimat- och näringslivsdepartementet",
        "lagennu_url": "https://lagen.nu/2004:451",
        "keywords": ["produktsäkerhet", "ce", "marknadskontroll"],
    },
    "1992:18": {
        "name": "Produktansvarslag (1992:18)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/1992:18",
        "keywords": ["produktansvar", "skadestånd", "strikt"],
    },
    "2004:347": {
        "name": "Prisinformationslag (2004:347)",
        "department": "Finansdepartementet",
        "lagennu_url": "https://lagen.nu/2004:347",
        "keywords": ["pris", "prisinformation"],
    },
    "2018:1200": {
        "name": "Kamerabevakningslag (2018:1200)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/2018:1200",
        "keywords": ["kamera", "bevakning", "gdpr"],
    },
    "1993:1617": {
        "name": "Ordningslag (1993:1617)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/1993:1617",
        "keywords": ["ordning", "offentlig plats", "tillställning"],
    },
    "1985:716": {
        "name": "Konsumenttjänstlag (1985:716)",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/1985:716",
        "keywords": ["konsumenttjänst", "hantverk", "garanti"],
    },
    "2014:227": {
        "name": "Lag (2014:227) om färdigställandeskydd",
        "department": "Justitiedepartementet",
        "lagennu_url": "https://lagen.nu/2014:227",
        "keywords": ["färdigställandeskydd", "konkurs", "garanti"],
    },
    "2006:985": {
        "name": "Lag (2006:985) om energideklaration för byggnader",
        "department": "Landsbygds- och infrastrukturdepartementet",
        "lagennu_url": "https://lagen.nu/2006:985",
        "keywords": ["energideklaration", "energiprestanda"],
    },
    "1999:678": {
        "name": "Lag (1999:678) om utstationering av arbetstagare",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/1999:678",
        "keywords": ["utstationering", "ue", "id06"],
    },
    "2017:319": {
        "name": "Förordning (2017:319) om utstationering av arbetstagare",
        "department": "Arbetsmarknadsdepartementet",
        "lagennu_url": "https://lagen.nu/2017:319",
        "keywords": ["utstationering", "anmälan"],
    },
    "2016:1145": {
        "name": "Lag (2016:1145) om offentlig upphandling",
        "department": "Finansdepartementet",
        "lagennu_url": "https://lagen.nu/2016:1145",
        "keywords": ["upphandling", "lou", "offentlig"],
    },
    "2016:1147": {
        "name": "Lag (2016:1147) om upphandling av koncessioner",
        "department": "Finansdepartementet",
        "lagennu_url": "https://lagen.nu/2016:1147",
        "keywords": ["upphandling", "koncession"],
    },
    "1978:160": {
        "name": "Lag (1978:160) om vissa rörledningar",
        "department": "Klimat- och näringslivsdepartementet",
        "lagennu_url": "https://lagen.nu/1978:160",
        "keywords": ["rörledning", "ledning"],
    },
}


class BPMLawImport(models.TransientModel):
    """Import laws from external sources (lagen.nu, lagrummet.se).

    Provides pre-populated SFS law metadata with lagen.nu URLs.
    Acts as a seed database for the law monitoring system.
    """

    _name = "bpm.law.import"
    _description = "Law Import from External Sources"

    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company,
    )
    source = fields.Selection(
        [("lagennu", "lagen.nu"), ("lagrummet", "lagrummet.se")],
        default="lagennu",
    )
    sfs_numbers = fields.Text(
        string="SFS Numbers",
        help="One SFS number per line (e.g. 1977:1160). Leave empty to import all known laws.",
    )

    def action_import(self):
        """Import laws from the pre-populated database or external source."""
        self.ensure_one()

        if self.sfs_numbers:
            sfs_list = [s.strip() for s in self.sfs_numbers.split("\n") if s.strip()]
        else:
            sfs_list = list(SFS_LAW_DATABASE.keys())

        created = 0
        skipped = []

        for sfs in sfs_list:
            law = SFS_LAW_DATABASE.get(sfs)
            if not law:
                skipped.append(sfs)
                continue
            # Go through the same helper as every other import path. Writing
            # the record by hand here produced a stub whose rss_dok_id was the
            # bare designation ("2018:218"), which did not collide with the
            # imported record ("sfs-2018-218") — so one law became two rows.
            # The helper normalises the id, fetches the text and upserts.
            try:
                result = self.env["document.law"].with_company(
                    self.company_id
                ).import_law_by_designation(sfs)
            except Exception as exc:  # noqa: BLE001 — one law must not stop the run
                _logger.warning(
                    "law_packages: could not import %s: %s", sfs, exc)
                skipped.append(sfs)
                continue
            if result == "created":
                created += 1

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Import Complete"),
                "message": _("Imported %d laws from %s.") % (
                    created,
                    dict(self._fields["source"].selection).get(self.source, self.source),
                ),
                "type": "success",
            },
        }

    def action_open_lagennu(self, sfs_number):
        """Open lagen.nu in browser for a specific law."""
        law = SFS_LAW_DATABASE.get(sfs_number, {})
        url = law.get("lagennu_url", f"https://lagen.nu/{sfs_number}")
        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "new",
        }
