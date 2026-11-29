# Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
"""The management review counts incidents, not every deviation.

The defect: `incident_statistics` had no `incident_type` filter, AND
`incident_type` had `default='near_miss'`. Together they made every quality
deviation in the database a workplace incident in the review. Fixing only the
filter would have changed nothing — the default had to go too.

These tests assert both halves, because either one alone reintroduces the bug.
"""

from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestIncidentStatistics(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Nonconformity = cls.env["mgmtsystem.nonconformity"]
        cls.partner = cls.env["res.partner"].create({"name": "Reporter"})

    def _deviation(self, name, incident_type=None):
        """Create a deviation.

        `incident_type` is OMITTED when None — not set to False. That is the
        whole point: the defect was a DEFAULT, and passing False explicitly
        would bypass it. A test that sets the field to False passes whether or
        not the default exists, which is the same as not testing it.
        """
        values = {
            "name": name,
            "description": "Test",
            "partner_id": self.partner.id,
            "responsible_user_id": self.env.user.id,
            "manager_user_id": self.env.user.id,
        }
        if incident_type is not None:
            values["incident_type"] = incident_type
        return self.Nonconformity.create(values)

    def test_quality_deviation_has_no_incident_type(self):
        """The default that stamped every deviation as a near miss is gone."""
        deviation = self._deviation("Kvalitetsavvikelse")
        self.assertFalse(
            deviation.incident_type,
            "a quality deviation was given an incident type by default — the "
            "review will count it as a workplace incident",
        )

    def test_incident_type_is_set_when_stated(self):
        incident = self._deviation("Tillbud", incident_type="near_miss")
        self.assertEqual(incident.incident_type, "near_miss")

    def test_statistics_count_only_incidents(self):
        self._deviation("Kvalitetsavvikelse")
        self._deviation("Annan kvalitetsavvikelse")
        self._deviation("Tillbud", incident_type="near_miss")
        review = self.env["mgmtsystem.review"].create(
            {"year": 2026, "name": "Genomgång 2026",
               "date": "2026-01-01"}
        )
        self.assertEqual(
            review.incident_statistics,
            1,
            "the review counted quality deviations as workplace incidents",
        )

    def test_statistics_are_zero_without_incidents(self):
        self._deviation("Bara kvalitet")
        review = self.env["mgmtsystem.review"].create(
            {"year": 2026, "name": "Genomgång 2026",
               "date": "2026-01-01"}
        )
        self.assertEqual(review.incident_statistics, 0)
