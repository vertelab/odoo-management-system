# mgmtsystem-soa Specification

## Purpose
TBD - created by archiving change unify-mgmtsystem-models. Update Purpose after archive.
## Requirements
### Requirement: SoA model with standard discriminator
The system SHALL provide a unified `mgmtsystem.soa` model for Statement of Applicability, with `standard` field supporting at minimum `'27001'` and `'42001'`, linked to `mgmtsystem.system` via `system_id`.

#### Scenario: Create SoA for ISO 27001
- **WHEN** a user creates a Statement of Applicability with `standard = '27001'`
- **THEN** the SoA is stored and available for 27001-specific views

#### Scenario: Create SoA for ISO 42001
- **WHEN** a user creates a Statement of Applicability with `standard = '42001'`
- **THEN** the SoA is stored in the same table but only visible in 42001-specific views by default

### Requirement: SoA line referencing Annex A clauses
The system SHALL provide `mgmtsystem.soa.line` where each line references a `mgmtsystem.clause` record representing an Annex A control, with `applicable` (Boolean), `implemented` (Boolean), `justification` (Text), and `evidence` (Html) fields.

#### Scenario: Mark Annex A control as applicable and implemented
- **WHEN** a SoA line for Annex A control "A.5.1 Information security policies" is set to `applicable = True` and `implemented = True`
- **THEN** the control appears as fully compliant in the SoA overview

#### Scenario: Mark Annex A control as not applicable with justification
- **WHEN** a SoA line for Annex A control "A.11.2.7 Secure disposal" is set to `applicable = False` with `justification = 'No physical media used — all infrastructure is cloud-based'`
- **THEN** the control is excluded from compliance calculations and the justification is visible to auditors

### Requirement: SoA state management
The system SHALL provide a `state` field on `mgmtsystem.soa` with at minimum `draft`, `in_progress`, and `completed` statuses.

#### Scenario: Complete an SoA
- **WHEN** all applicable SoA lines have been reviewed and the user sets `state = 'completed'`
- **THEN** the SoA is marked as finalized and further edits require explicit state change

### Requirement: Default Annex A data per standard
The system SHALL include XML data files providing default `mgmtsystem.clause` records for Annex A controls, keyed by `standard`, so SoA modules can be installed with pre-populated control lists.

#### Scenario: Install 27001 SoA with pre-populated controls
- **WHEN** `mgmtsystem_soa` is installed alongside `mgmtsystem_27001`
- **THEN** Annex A controls for ISO 27001:2022 (clauses A.5 through A.8) are available as `mgmtsystem.clause` records with `standard = '27001'`

