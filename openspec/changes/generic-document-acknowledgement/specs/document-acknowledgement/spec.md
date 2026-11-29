## ADDED Requirements

### Requirement: A person's commitment to a document version is recorded

The system SHALL record that a person has been informed of a specific version of
a document, for any document that can report its own version marker.

An acknowledgement SHALL carry: the person, the document, the version read, and
the date. A record without a version SHALL NOT be accepted — a tick that cannot
answer "which version" is not evidence.

The person SHALL be an employee record, not a login account. An acknowledgement
follows the employment, not the user account.

#### Scenario: Acknowledgement records the version in force
- **WHEN** an acknowledgement is created for a document
- **THEN** the version field is filled with the document's current version marker
- **AND** the record stores that value, not a reference to it

#### Scenario: Version is copied, not read live
- **WHEN** the source document is later amended
- **THEN** the acknowledgement still shows the version that was read
- **AND** the amendment is visible only through the stale flag

#### Scenario: Acknowledgement without a version is refused
- **WHEN** an acknowledgement is created for a document that reports no version
- **THEN** the record is refused with a message naming the document

#### Scenario: The party is an employee, not a user
- **WHEN** an acknowledgement is created
- **THEN** it references an `hr.employee` record
- **AND** it does not reference a `res.users` record
- **AND** the reason is that a user account outlives the employment it belongs to

#### Scenario: Ending an employment removes its acknowledgements
- **WHEN** an employee record is deleted
- **THEN** the acknowledgements referencing it are deleted with it
- **AND** no acknowledgement is left without a person

### Requirement: Documents of different kinds are addressable

The system SHALL address the acknowledged document by model and id, so that
laws, processing activities and contracts share one acknowledgement model.

A document that is not known to the system SHALL NOT be acknowledged.

#### Scenario: A law can be acknowledged
- **WHEN** an acknowledgement is created against a `document.law` record
- **THEN** the version marker is the law's `rss_subtitel`

#### Scenario: A contract can be acknowledged
- **WHEN** an acknowledgement is created against an `agreement` record
- **THEN** the version marker is the agreement's business version
- **AND** the revision is stored separately for traceability

#### Scenario: A processing activity can be acknowledged
- **WHEN** an acknowledgement is created against a `gdpr.inventory` record
- **THEN** the version marker is the legal basis reference together with the
  purpose limitation

#### Scenario: A regulation article is not a source
- **WHEN** an acknowledgement is attempted against a `gdpr.law.article` record
- **THEN** it is refused
- **AND** the message points to the processing activity instead
- **AND** the reason is that a regulation article has no version to go stale

#### Scenario: An unknown model is refused
- **WHEN** an acknowledgement is created against a model that does not implement
  the acknowledgement source interface
- **THEN** the record is refused

### Requirement: Staleness is detected against the current version

The system SHALL flag an acknowledgement as stale when the document's current
version differs from the version that was read.

Staleness SHALL be computed, not stored as a manual flag.

#### Scenario: Amendment makes the acknowledgement stale
- **WHEN** the source document's version marker changes
- **THEN** every acknowledgement of the previous version is flagged stale

#### Scenario: Renewal clears staleness
- **WHEN** a new acknowledgement is created for the current version
- **THEN** the person is no longer reported as stale for that document

#### Scenario: A revision alone does not make it stale
- **WHEN** a contract's revision increases but its version does not
- **THEN** existing acknowledgements remain valid

### Requirement: Coverage can be asked per document and per person

The system SHALL answer, for a document, which people are missing an
acknowledgement, which hold an outdated one, and which are current.

The system SHALL answer, for a person, which documents addressed to their roles
are outstanding.

#### Scenario: Missing is distinguished from stale
- **WHEN** coverage is queried for a document
- **THEN** people with no acknowledgement are reported as missing
- **AND** people with an outdated acknowledgement are reported as stale
- **AND** the two lists are separate

#### Scenario: Roles narrow the requirement
- **WHEN** a document requires acknowledgement from a set of roles
- **THEN** only people holding those roles are counted in the coverage

#### Scenario: A person sees their own outstanding documents
- **WHEN** a person's record is opened
- **THEN** the count of outstanding acknowledgements for their roles is shown

### Requirement: Acknowledgement records are access controlled

An acknowledgement is personal data. An ordinary employee SHALL only read their
own acknowledgements. Managers SHALL read those of their company.

#### Scenario: Employee sees only their own
- **WHEN** an employee without a manager role opens the acknowledgement list
- **THEN** only their own records are visible

#### Scenario: Manager sees the company
- **WHEN** a manager opens the acknowledgement list
- **THEN** records for all employees in the company are visible

### Requirement: Acknowledgement is not approval

An acknowledgement SHALL NOT carry an approval workflow. It records that a
person has been informed; it does not record that anyone consented on behalf of
the organisation.

Approval of an agreement SHALL be handled by a validation module, not by the
acknowledgement model.

#### Scenario: No approval state exists
- **WHEN** an acknowledgement record is inspected
- **THEN** it has no approval state field
- **AND** it has no approve or reject action

#### Scenario: Approval is a separate concern
- **WHEN** an organisation needs an agreement approved before it is valid
- **THEN** that is configured on the agreement through the validation module
- **AND** the acknowledgement model is unaffected

#### Scenario: Reading is not consenting
- **WHEN** an employee acknowledges a data processing agreement
- **THEN** the record states that the employee has read it
- **AND** the record does not state that the organisation has accepted it

### Requirement: Acknowledging a document can be mirrored to the CV

The system SHALL be able to write an acknowledgement to the employee's CV line,
reusing the certificate fields when the certification module is installed.

#### Scenario: Acknowledgement appears on the CV
- **WHEN** an acknowledgement is created for an employee
- **THEN** a CV line is created naming the document and the date

#### Scenario: Mirroring is not duplicated
- **WHEN** an acknowledgement already has a CV line
- **THEN** no second line is created
