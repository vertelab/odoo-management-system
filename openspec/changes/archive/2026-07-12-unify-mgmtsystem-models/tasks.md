## 1. New Module: mgmtsystem_clause

- [x] 1.1 Create module structure: `__manifest__.py`, `__init__.py`, `models/`, `views/`, `security/`, `data/`
- [x] 1.2 Define `mgmtsystem.clause` model with fields: `name`, `clause_number`, `standard` (Selection), `system_id` (M2o mgmtsystem.system), `parent_id` (M2o self), `description` (Html), `sequence` (Integer), `display_name` (computed)
- [x] 1.3 Implement `_compute_display_name` combining `clause_number` and `name`
- [x] 1.4 Create `mgmtsystem.clause` tree, form, and search views
- [x] 1.5 Create `ir.model.access.csv` with read/write for mgmtsystem users
- [x] 1.6 Add XML data files with default clauses for each ISO standard (9001, 14001, 22000, 27001, 42001, 45001) including Annex A controls for 27001 and 42001
- [x] 1.7 Add menu items and window actions per standard with `domain="[('standard', '=', 'XXXX')]"` in context

## 2. New Module: mgmtsystem_gap

- [x] 2.1 Create module structure with `depends: ['mgmtsystem', 'mgmtsystem_clause', 'mgmtsystem_action']`
- [x] 2.2 Define `mgmtsystem.gap` model: `name`, `system_id`, `standard` (Selection), `date` (Date), `responsible_id` (M2o res.users), `state` (Selection: draft/in_progress/completed), `line_ids` (O2m gap.line), `company_id`
- [x] 2.3 Define `mgmtsystem.gap.line` model: `gap_id` (M2o), `clause_id` (M2o mgmtsystem.clause), `status` (Selection: conformant/non_conformant/partially_conformant/not_applicable), `evidence` (Html), `comment` (Text), `action_ids` (M2m mgmtsystem.action)
- [x] 2.4 Create views: gap form with inline line tree, gap tree, search
- [x] 2.5 Create security access rules
- [x] 2.6 Add menu items per standard with domain-filtered actions

## 3. New Module: mgmtsystem_policy

- [x] 3.1 Create module structure with `depends: ['mgmtsystem', 'mail']`
- [x] 3.2 Define `mgmtsystem.policy` model: `name`, `system_id`, `standard` (Selection), `description` (Html), `version` (Char), `approved_date` (Date), `review_date` (Date), `responsible_id` (M2o res.users), `company_id`. Inherit `mail.thread` + `mail.activity.mixin`
- [x] 3.3 Create views: policy form, tree, search, kanban
- [x] 3.4 Create security access rules
- [x] 3.5 Add menu items per standard with domain-filtered actions

## 4. New Module: mgmtsystem_soa

- [x] 4.1 Create module structure with `depends: ['mgmtsystem', 'mgmtsystem_clause']`
- [x] 4.2 Define `mgmtsystem.soa` model: `name`, `system_id`, `standard` (Selection restricted to 27001/42001), `date`, `state` (Selection: draft/in_progress/completed), `line_ids` (O2m soa.line), `company_id`. Inherit `mail.thread` + `mail.activity.mixin`
- [x] 4.3 Define `mgmtsystem.soa.line` model: `soa_id` (M2o), `clause_id` (M2o mgmtsystem.clause with domain on Annex A standards), `applicable` (Boolean), `implemented` (Boolean), `justification` (Text), `evidence` (Html)
- [x] 4.4 Create views: soa form with inline line tree (columns: clause, applicable checkbox, implemented checkbox, justification), soa tree, search
- [x] 4.5 Create security access rules
- [x] 4.6 Add XML data with Annex A clause records for ISO 27001:2022 (A.5-A.8) and ISO 42001:2023
- [x] 4.7 Add menu items for 27001 and 42001 with domain-filtered actions

## 5. Deprecate Old Models

- [x] 5.1 Mark `iso9001.clause` as deprecated: set `_auto = False`, keep Python class, add docstring pointing to `mgmtsystem.clause`
- [x] 5.2 Mark `iso14001.clause` as deprecated
- [x] 5.3 Mark `iso22000.clause` as deprecated
- [x] 5.4 Mark `iso27001.clause` as deprecated
- [x] 5.5 Mark `iso42001.clause` as deprecated
- [x] 5.6 Mark `sam.iso_clause` as deprecated in `mgmtsystem_sam`
- [x] 5.7 Mark all `iso*.gap` and `iso*.gap.line` models as deprecated (9001, 14001, 22000, 27001, 42001)
- [x] 5.8 Mark all `iso*.policy` models as deprecated (9001, 14001, 22000, 27001, 42001)
- [x] 5.9 Mark `sam.policy` as deprecated
- [x] 5.10 Mark `iso27001.soa` and `iso27001.soa.line` as deprecated
- [x] 5.11 Mark `iso42001.soa` and `iso42001.soa.line` as deprecated

## 6. Replace iso*.objective with mgmtsystem.objective

- [x] 6.1 In `mgmtsystem_9001`: extend `mgmtsystem.objective` via `_inherit`, add `clause_ids` (M2m mgmtsystem.clause, domain standard=9001) and `kpi_description` (Char). Remove `iso9001.objective` model, views, security
- [x] 6.2 In `mgmtsystem_14001`: extend `mgmtsystem.objective`, add `clause_ids` (domain standard=14001) + `kpi_description`. Remove `iso14001.objective`
- [x] 6.3 In `mgmtsystem_22000`: extend `mgmtsystem.objective`, add `clause_ids` (domain standard=22000) + `kpi_description`. Remove `iso22000.objective`
- [x] 6.4 In `mgmtsystem_42001`: extend `mgmtsystem.objective`, add `clause_ids` (domain standard=42001) + `kpi_description`. Remove `iso42001.objective`
- [x] 6.5 Mark deprecated iso*.objective models with `_auto = False`

## 7. Update Standard Module Dependencies and Views

- [x] 7.1 `mgmtsystem_9001`: update `depends` to `['mgmtsystem', 'mgmtsystem_clause', 'mgmtsystem_gap', 'mgmtsystem_policy']`. Remove views for deprecated models. Add views for unified clause/gap/policy filtered to standard=9001. Add mgmtsystem.objective extend view.
- [x] 7.2 `mgmtsystem_14001`: update `depends` to `['mgmtsystem', 'mgmtsystem_clause', 'mgmtsystem_gap', 'mgmtsystem_policy']`. Same view migration as 7.1 for 14001 domain.
- [x] 7.3 `mgmtsystem_22000`: update `depends` to `['mgmtsystem', 'mgmtsystem_clause', 'mgmtsystem_gap', 'mgmtsystem_policy']`. Same for 22001.
- [x] 7.4 `mgmtsystem_27001`: update `depends` to `['mgmtsystem', 'mgmtsystem_clause', 'mgmtsystem_gap', 'mgmtsystem_policy', 'mgmtsystem_soa']`. Same for 27001. Add SoA views.
- [x] 7.5 `mgmtsystem_42001`: update `depends` to `['mgmtsystem', 'mgmtsystem_clause', 'mgmtsystem_gap', 'mgmtsystem_policy', 'mgmtsystem_soa']`. Same for 42001. Add SoA views.
- [x] 7.6 `mgmtsystem_sam`: update `depends` to include `['mgmtsystem_clause', 'mgmtsystem_policy']`. Replace `sam.iso_clause` references with `mgmtsystem.clause` (domain standard=45001). Replace `sam.policy` with `mgmtsystem.policy` (domain standard=45001).

## 8. Validation and Cleanup

- [x] 8.1 Verify all modules install without errors on clean Odoo 18 database
- [x] 8.2 Verify standard-specific views show only their own standard's data
- [x] 8.3 Verify cross-standard admin view shows all standards' clauses/gaps/policies
- [x] 8.4 Verify `mgmtsystem.objective` extension fields (clause_ids, kpi_description) appear in views
- [x] 8.5 Verify SoA views work with pre-populated Annex A clause data
- [x] 8.6 Verify deprecated models do not create tables but do not cause import errors
- [x] 8.7 Run existing test suites to verify no regressions in untouched modules
