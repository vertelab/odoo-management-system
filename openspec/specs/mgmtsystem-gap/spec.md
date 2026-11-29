# mgmtsystem-gap Specification

## Purpose
TBD - created by archiving change unify-mgmtsystem-models. Update Purpose after archive.
## Requirements
### Requirement: Gap analysis model with standard discriminator
The system SHALL provide a unified `mgmtsystem.gap` model for ISO gap analysis, with a `standard` field linking it to a specific ISO standard and a `system_id` linking to a management system.

#### Scenario: Create gap analysis for ISO 27001
- **WHEN** a user creates a gap analysis with `standard = '27001'` and links it to the information security management system
- **THEN** the gap analysis is stored with the correct standard and system associations

### Requirement: Gap analysis line referencing unified clauses
The system SHALL provide `mgmtsystem.gap.line` where each line references a `mgmtsystem.clause` record and includes a compliance status.

#### Scenario: Gap line with non-conformant status
- **WHEN** a gap line is created for clause "5.1 Leadership" with `status = 'non_conformant'` and `comment = 'No documented leadership commitment'`
- **THEN** the line stores the clause reference, status, and comment

### Requirement: Compliance status options
The system SHALL support the following statuses on gap lines: `conformant`, `non_conformant`, `partially_conformant`, `not_applicable`.

#### Scenario: Mark clause as not applicable
- **WHEN** a gap line for clause "8.3 Design and development" is set to `status = 'not_applicable'`
- **THEN** the clause is excluded from conformance calculations for this gap analysis

### Requirement: Gap line linked to actions
The system SHALL allow gap lines to be linked to `mgmtsystem.action` records via a Many2many field, so non-conformant clauses can have corrective actions assigned.

#### Scenario: Non-conformant clause gets corrective action
- **WHEN** a gap line with `status = 'non_conformant'` has an action added via `action_ids`
- **THEN** the action is linked to both the gap line and the clause for traceability

### Requirement: Evidence and comments on gap lines
The system SHALL provide `evidence` (Html) and `comment` (Text) fields on gap lines for documenting compliance evidence and auditor notes.

#### Scenario: Upload evidence for conformant clause
- **WHEN** a gap line for clause "7.2 Competence" is marked `conformant` and evidence is provided as HTML describing training records
- **THEN** the evidence is stored and displayed in the gap line detail view

