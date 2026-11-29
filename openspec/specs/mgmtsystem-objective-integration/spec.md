# mgmtsystem-objective-integration Specification

## Purpose
TBD - created by archiving change unify-mgmtsystem-models. Update Purpose after archive.
## Requirements
### Requirement: Standards use OCA mgmtsystem.objective via inheritance
The system SHALL require all standard modules (9001, 14001, 22000, 42001) to use OCA's `mgmtsystem.objective` model instead of their own `iso*.objective` models. Per-standard extensions SHALL be done via `_inherit`.

#### Scenario: ISO 9001 extends mgmtsystem.objective with clause reference
- **WHEN** `mgmtsystem_9001` is installed
- **THEN** the module extends `mgmtsystem.objective` via `_inherit`, adding a `clause_ids` Many2many field with `domain="[('standard', '=', '9001')]"`

#### Scenario: ISO 14001 extends mgmtsystem.objective with KPI description
- **WHEN** `mgmtsystem_14001` is installed
- **THEN** the module extends `mgmtsystem.objective` via `_inherit`, adding `kpi_description` (Char) and `clause_ids` with `domain="[('standard', '=', '14001')]"`

### Requirement: Deprecated iso*.objective models marked inactive
The system SHALL mark existing `iso9001.objective`, `iso14001.objective`, `iso22000.objective`, and `iso42001.objective` models with `_auto = False` and documentation pointing to `mgmtsystem.objective` as the replacement.

#### Scenario: Deprecated model does not create table
- **WHEN** the module is upgraded
- **THEN** `iso9001.objective` no longer creates a database table, but the Python class remains to prevent ORM errors on existing database references

### Requirement: OCA indicators accessible from standard objectives
The system SHALL ensure that OCA's `mgmtsystem.indicator` model (One2many on `mgmtsystem.objective`) is available when standard modules extend the objective model, so standards benefit from indicator tracking without duplicating it.

#### Scenario: Add KPI indicator to a quality objective
- **WHEN** a user creates an indicator on a quality objective linked to ISO 9001
- **THEN** the indicator is stored in `mgmtsystem.indicator` with `objective_id` pointing to the `mgmtsystem.objective` record, and can track values over time

### Requirement: Standard-specific objective views
The system SHALL provide per-standard menu items for objectives that filter by the `system_id` or clause standard, so each ISO module manages its own objectives by default.

#### Scenario: ISO 22000 objectives filtered by food safety system
- **WHEN** a user opens the ISO 22000 objectives menu
- **THEN** only objectives linked to the food safety management system (or with clauses having `standard = '22000'`) are displayed

