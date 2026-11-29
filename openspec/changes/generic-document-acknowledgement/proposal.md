## Why

`law_acknowledgement` records that a person has read a specific **version** of a
specific law: employee + law + version + date. That shape is not specific to
laws. It is the shape of any obligation where someone must be able to prove that
a person knew what a document said **at the time they acted on it**.

Three systems already carry the same need with three different version markers:

| Object | Model | Version marker | Built? |
|---|---|---|---|
| Lag (SFS) | `document.law` | `rss_subtitel` ("t.o.m. SFS 2025:300") | ✅ `law_acknowledgement` |
| Behandling (GDPR) | `gdpr.inventory` | `lawsection_ref` + `purpose_limitation` | ❌ |
| Avtal (biträdesavtal) | `agreement` + `agreement_legal` | `version` + `revision` | ❌ |

`gdpr.law.article` är **inte** en källa. En förordningsartikel är statisk — den
har ingen version att bli stale mot, och inventeringen pekar redan på den via
`lawsection_id`. Det som ska kvitteras är ansvaret för behandlingen, inte
läsningen av en artikel. Se design.md O1.

The gap is sharpest for the data processing agreement. `agreement_gdpr` monitors
`end_date` and blocks activation when the agreement has lapsed — but a DPA is
not static. Article 28.2 requires authorisation for each sub-processor, and
28.3 requires that the processor acts on **documented instructions**. When those
instructions change, the agreement changes. The current bridge sees the same
`end_date` and reports nothing.

A valid DPA that nobody has read is compliance on paper. Article 32 requires
that the people performing the processing have appropriate competence; an
inventory whose DPA is current but whose staff do not know its limits is not
compliant, it is merely documented.

`agreement_legal` already provides `version`, `revision` and
`parent_agreement_id`, with `create_new_version()` preserving the old version as
an inactive copy. The version marker exists; nothing consumes it.

## What Changes

- `law.acknowledgement` is generalised to `document.acknowledgement`, addressed
  by `res_model` / `res_id` rather than a hard `law_id`, and carrying the
  version marker as a string (`version`) plus a comparable current value
  (`current_version`).
- The existing `law.acknowledgement` model is kept as a compatibility shim so
  the already-pushed `law_acknowledgement` module keeps working during
  migration; new code writes `document.acknowledgement`.
- `agreement_gdpr` gains `agreement_legal` as a dependency, so a DPA has a
  `version` at all.
- `agreement` gets an acknowledgement bridge: who in the organisation has read
  the version of the agreement now in force.
- `gdpr.inventory` becomes an addressable source, so a processing activity can
  be acknowledged — the person responsible confirming they know its legal basis.
- Acknowledgement and approval are kept apart: the model records that a person
  has read something, never that the organisation has accepted it. Approval of
  an agreement stays with `base_tier_validation`.

## Capabilities

### New Capabilities

- `document-acknowledgement`: a generic record that a person has committed to a
  specific version of a document, regardless of whether that document is a law,
  a processing activity, or a contract. Includes the version comparison, the
  stale detection, the coverage query, and the role grouping.

### Modified Capabilities

- `agreement-gdpr-bridge`: the bridge now depends on `agreement_legal` and gains
  acknowledgement coverage for the processing agreement. The existing
  validity monitoring is unchanged.

## Impact

**Kod:** `odoo-management-system` (`law_acknowledgement` → generalised), och
`odoo-agreement` (`agreement_gdpr` får `agreement_legal` i beroendet +
kvitteringsbrygga).

**Beroende:** `agreement_legal` (OCA 18.0) tillkommer i `agreement_gdpr`.
`agreement_legal` drar in `agreement_legal`-beroenden (klausuler, bilagor,
eskaleringssteg) — tyngre än `agreement` ensamt.

`document_ack` beror på `hr` (design.md D7). Det ger `odoo-document` ett
HR-beroende det inte haft — men bara i **en** av repots moduler. `dms` och
övriga är oförändrade, så en kund som bara vill ha dokumenthantering påverkas
inte. Personen i en kvittering är en `hr.employee`, inte en `res.users`: ett
konto överlever anställningen, en kvittering ska inte göra det.

**Juridik:** GDPR art. 28.2 (underbiträden), 28.3 (dokumenterade instruktioner),
32 (kompetens). Kombinerat med art. 5.2 (ansvarsskyldighet — att kunna *visa*
efterlevnad).

**Risk:** medelhög. Modulnamnet `law_acknowledgement` är redan pushat och
installerat i test. En generalisering rör en modell som nyligen gått i bruk.
Kompatibilitetsshimmet är inte gratis — det är teknisk skuld som ska bort så
snart ingen installation ligger kvar på det gamla namnet.

**Beroenderiktning:** `agreement_gdpr` ligger i `odoo-agreement` men skulle nu
behöva `document.acknowledgement` som bor i `odoo-management-system`. Det är en
korsberoende mellan två repon som inte funnits tidigare. Det måste avgöras i
design — antingen flyttas kvitteringsmodellen till en neutral plats, eller så
ligger bryggan i `odoo-management-system` i stället. **Detta är change-postens
största öppna fråga.**
