# mgmtsystem-policy Specification

## Purpose
TBD - created by archiving change unify-mgmtsystem-models. Update Purpose after archive.
## Requirements
### Requirement: Policy model with standard discriminator
The system SHALL provide a unified `mgmtsystem.policy` model with a `standard` field, `system_id` linking to a management system, and `_inherit` of `mail.thread` and `mail.activity.mixin`.

#### Scenario: Create quality policy for ISO 9001
- **WHEN** a user creates a policy with `standard = '9001'`, `name = 'Quality Policy 2026'`, and links it to the quality management system
- **THEN** the policy is stored and associated with the correct standard and system

#### Scenario: Create environmental policy for ISO 14001
- **WHEN** a user creates a policy with `standard = '14001'`
- **THEN** ISO 9001 views do not display the 14001 policy unless explicitly filtering across standards

### Requirement: Policy versioning and review cycle
The system SHALL provide `version` (Char), `approved_date` (Date), and `review_date` (Date) fields for policy lifecycle management.

#### Scenario: Policy due for review
- **WHEN** a policy has `review_date` earlier than today's date
- **THEN** the system SHALL allow filtering or highlighting of policies due for review

### Requirement: Policy linked to responsible user
The system SHALL provide a `responsible_id` Many2one to `res.users` for assigning policy ownership.

#### Scenario: Assign policy owner
- **WHEN** a policy is assigned `responsible_id = <user>`
- **THEN** the user is notified via mail.thread and appears as responsible in the policy view

### Requirement: Standard-specific policy views
The system SHALL support per-standard menu items that filter policies by `standard`, so each ISO module manages its own policies by default.

#### Scenario: SAM module shows only ISO 45001 policies
- **WHEN** a user opens the SAM/45001 policy menu
- **THEN** only policies with `standard = '45001'` are displayed

