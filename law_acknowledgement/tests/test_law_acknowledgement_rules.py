# Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
"""Who may read whose acknowledgement.

An acknowledgement is personal data: it says that a named person has read a
named policy. The rule bug this guards against was real and silent — both
record rules carried `groups=base.group_user` with `perm_read=True`, and Odoo
ORs rules within a group, so the company rule WIDENED the own-records rule.
Every employee could read everyone's acknowledgement, and the comment in the
file claimed the opposite.

These tests assert the three cases that matter, with a real user in each role.
A rule test that runs as the superuser proves nothing: the superuser bypasses
rules entirely.
"""

from odoo.tests import new_test_user, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestLawAcknowledgementRules(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "Company B"})

        cls.user_a = new_test_user(
            cls.env,
            login="ack_employee_a",
            groups="base.group_user",
            company_id=cls.company_a.id,
            company_ids=[(6, 0, cls.company_a.ids)],
        )
        cls.user_b = new_test_user(
            cls.env,
            login="ack_employee_b",
            groups="base.group_user",
            company_id=cls.company_b.id,
            company_ids=[(6, 0, cls.company_b.ids)],
        )
        cls.manager = new_test_user(
            cls.env,
            login="ack_manager",
            groups="base.group_user,hr.group_hr_manager",
            company_id=cls.company_a.id,
            company_ids=[(6, 0, cls.company_a.ids)],
        )

        cls.employee_a = cls.env["hr.employee"].create(
            {"name": "Employee A", "user_id": cls.user_a.id,
             "company_id": cls.company_a.id}
        )
        cls.employee_b = cls.env["hr.employee"].create(
            {"name": "Employee B", "user_id": cls.user_b.id,
             "company_id": cls.company_b.id}
        )
        cls.employee_a2 = cls.env["hr.employee"].create(
            {"name": "Employee A2", "company_id": cls.company_a.id}
        )

        cls.ack_a = cls._acknowledgement(cls.employee_a)
        cls.ack_a2 = cls._acknowledgement(cls.employee_a2)
        cls.ack_b = cls._acknowledgement(cls.employee_b)

    @classmethod
    def _acknowledgement(cls, employee):
        """An acknowledgement needs something acknowledged.

        `res_id` is required — a record that says "this person has read" must
        name what they read. A document.law is created once and shared.
        """
        if not getattr(cls, "_law", None):
            # Search first: document_law has unique(company_id, rss_dok_id),
            # and the test database already holds this act from the import.
            # Creating it unconditionally hit that constraint.
            cls._law = cls.env["document.law"].search(
                [("rss_dok_id", "=", "sfs-2018-218")], limit=1
            ) or cls.env["document.law"].create(
                {"rss_dok_id": "sfs-2018-218", "rss_titel": "Dataskyddslag"}
            )
        return cls.env["law.acknowledgement"].create(
            {
                "employee_id": employee.id,
                "acknowledged_on": "2026-01-01",
                "res_id": cls._law.id,
                "res_model": "document.law",
                "res_name": cls._law.display_name,
                "version": cls._law.rss_subtitel or "2026:1",
            }
        )

    # ── an employee sees only their own ──────────────────────────────
    def test_employee_sees_only_their_own(self):
        visible = (
            self.env["law.acknowledgement"]
            .with_user(self.user_a)
            .search([])
        )
        self.assertEqual(visible, self.ack_a)

    def test_employee_cannot_read_a_colleagues_record(self):
        visible = (
            self.env["law.acknowledgement"]
            .with_user(self.user_a)
            .search([("id", "=", self.ack_a2.id)])
        )
        self.assertFalse(
            visible,
            "an employee could read a colleague's acknowledgement — the "
            "company rule widened the own-records rule",
        )

    # ── a manager reads the company, not another company ─────────────
    def test_manager_sees_the_whole_company(self):
        visible = (
            self.env["law.acknowledgement"]
            .with_user(self.manager)
            .search([])
        )
        self.assertIn(self.ack_a, visible)
        self.assertIn(self.ack_a2, visible)

    def test_manager_does_not_see_another_company(self):
        visible = (
            self.env["law.acknowledgement"]
            .with_user(self.manager)
            .search([])
        )
        self.assertNotIn(
            self.ack_b,
            visible,
            "a manager could read another company's acknowledgement",
        )

    # ── nobody reads across companies ────────────────────────────────
    def test_employee_of_another_company_sees_nothing_of_ours(self):
        visible = (
            self.env["law.acknowledgement"]
            .with_user(self.user_b)
            .search([])
        )
        self.assertNotIn(self.ack_a, visible)
        self.assertNotIn(self.ack_a2, visible)
        self.assertIn(self.ack_b, visible)

    # ── the company rule must not grant read ─────────────────────────
    def test_company_rule_does_not_grant_read(self):
        """The regression guard. If this rule grants read again, the own-records
        rule is widened by it and every employee sees everyone."""
        rule = self.env.ref(
            "law_acknowledgement.rule_law_acknowledgement_company"
        )
        self.assertFalse(
            rule.perm_read,
            "the multi-company rule grants read — Odoo ORs it with the "
            "own-records rule, so it widens instead of constraining",
        )

    def test_own_records_rule_still_grants_read(self):
        rule = self.env.ref("law_acknowledgement.rule_law_acknowledgement_own")
        self.assertTrue(rule.perm_read)
