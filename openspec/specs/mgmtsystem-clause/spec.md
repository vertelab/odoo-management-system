# mgmtsystem-clause Specification

## Purpose
TBD - created by archiving change unify-mgmtsystem-models. Update Purpose after archive.
## Requirements
### Requirement: Clause model with standard discriminator
The system SHALL provide a unified `mgmtsystem.clause` model with a `standard` Selection field that identifies the ISO standard each clause belongs to.

#### Scenario: Create a clause for ISO 9001
- **WHEN** a user creates a clause record with `standard = '9001'`, `clause_number = '4.1'`, and `name = 'Understanding the organization and its context'`
- **THEN** the clause is stored in the `mgmtsystem_clause` table and associated with ISO 9001

#### Scenario: Create a clause for ISO 27001
- **WHEN** a user creates a clause record with `standard = '27001'`, `clause_number = '5.1'`, and `name = 'Leadership and commitment'`
- **THEN** the clause is stored in the same table but with `standard = '27001'`

### Requirement: Hierarchical clause structure
The system SHALL support parent-child relationships between clauses using a `parent_id` self-referencing Many2one field, enabling nested clause numbering (e.g., 4 → 4.1 → 4.1.1).

#### Scenario: Clause with children
- **WHEN** a clause "4.1" has two child clauses "4.1.1" and "4.1.2" linked via `parent_id`
- **THEN** the parent displays its child clauses, and each child references its parent

### Requirement: Clause linked to management system
The system SHALL allow each clause to be optionally linked to a `mgmtsystem.system` record via `system_id`.

#### Scenario: Clause scoped to a specific system
- **WHEN** a clause is linked to a `mgmtsystem.system` named "ISO 9001 Quality System"
- **THEN** the clause is only visible within that system's context when filtering by system

### Requirement: Computed display name
The system SHALL compute a `display_name` field combining `clause_number` and `name` (e.g., "4.1 Understanding the organization and its context") and use it as `_rec_name`.

#### Scenario: Display name computed
- **WHEN** a clause has `clause_number = '8.3'` and `name = 'Design and development'`
- **THEN** `display_name` SHALL be "8.3 Design and development"

### Requirement: Standard-specific clause filtering
The system SHALL support filtering clauses by `standard` in views and domain expressions, so each standard module only sees its own clauses by default.

#### Scenario: ISO 9001 menu shows only 9001 clauses
- **WHEN** a user opens the ISO 9001 clause menu
- **THEN** only clauses with `standard = '9001'` are displayed

### Requirement: Standard-specific clause references from domain models
The system SHALL allow domain-specific models (e.g., `iso14001.aspect`) to reference clauses via Many2many with a domain filter on `standard`.

#### Scenario: Environmental aspect linked to ISO 14001 clauses
- **WHEN** an `iso14001.aspect` record adds clauses via its `clause_ids` Many2many field
- **THEN** only clauses with `standard = '14001'` are selectable in the dropdown

