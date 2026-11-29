## Why

Varje ISO-standardmodul (9001, 14001, 22000, 27001, 42001) definierar sina egna identiskt strukturerade modeller för clause, gap, gap line, policy, och objective. Detta ger ~20 onödiga databastabeller, omöjliggör cross-standard rapportering, och tvingar fram copy-paste vid buggfixar och nya standarder. OCA:s `mgmtsystem`-bas har redan generiska modeller (objective, action, audit, system) som är designade för att delas — men Vertels moduler använder dem inte. Detta åtgärdar den arkitektoniska skulden genom att unifieda shared concepts och återansluta till OCA:s bas.

## What Changes

- **Ny modul `mgmtsystem_clause`**: Unified `mgmtsystem.clause` med `standard`-fält som ersätter samtliga `iso*.clause` och `sam.iso_clause` (6 tabeller → 1)
- **Ny modul `mgmtsystem_gap`**: Unified `mgmtsystem.gap` + `mgmtsystem.gap.line` som ersätter samtliga `iso*.gap`/`.gap.line` (5+5 tabeller → 1+1)
- **Ny modul `mgmtsystem_policy`**: Unified `mgmtsystem.policy` som ersätter `iso*.policy` och `sam.policy` (6 tabeller → 1)
- **Ny modul `mgmtsystem_soa`**: Unified `mgmtsystem.soa` + `mgmtsystem.soa.line` som ersätter `iso27001.soa`/`.soa.line` och `iso42001.soa`/`.soa.line` (2+2 tabeller → 1+1)
- **Återanslut `mgmtsystem.objective`**: `iso9001/14001/22000/42001.objective` tas bort — använd OCA:s `mgmtsystem.objective` med `_inherit`-extends per standard vid behov (4 tabeller bort)
- **Alla standardmoduler får `depends: ['mgmtsystem', ...]`**: Idag beror de bara på `['base', 'mail']` — helt frånkopplade från OCA-basen
- **`mgmtsystem.system` blir navet**: Alla clause/gap/policy/objective/audit/action knyts till rätt system via `system_id`
- **Domänspecifika modeller bevaras**: `iso9001.process`, `iso14001.aspect`, `iso22000.haccp`, `iso42001.aisystem`, `sam.consultation` etc. — dessa har ingen generisk motsvarighet
- **Befintliga modeller markeras som deprecated**: `iso*.clause/gap/policy/objective` får `_auto = False` och dokumentation om migreringsväg. Data migration hanteras i separat change.

## Capabilities

### New Capabilities

- `mgmtsystem-clause`: Unified ISO clause management med standard-nyckel, hierarkiskt träd (parent_id), och koppling till mgmtsystem.system
- `mgmtsystem-gap`: Unified gap analysis (clause-by-clause compliance assessment) med status, evidence, och action-länkning
- `mgmtsystem-policy`: Unified policy management per management system med versionering och review-cykel
- `mgmtsystem-soa`: Unified Statement of Applicability för Annex A-baserade standarder (27001, 42001) med control-status och implementation tracking
- `mgmtsystem-objective-integration`: Återanslutning av samtliga standarders målhantering till OCA:s mgmtsystem.objective med indikatorer

### Modified Capabilities

(Inga — det finns inga existerande specs att modifiera)

## Impact

- **Affected modules**: `mgmtsystem_9001`, `mgmtsystem_14001`, `mgmtsystem_22000`, `mgmtsystem_27001`, `mgmtsystem_42001`, `mgmtsystem_sam`
- **New modules**: `mgmtsystem_clause`, `mgmtsystem_gap`, `mgmtsystem_policy`, `mgmtsystem_soa`
- **Deprecated models**: Samtliga `iso*.clause`, `iso*.gap`, `iso*.gap.line`, `iso*.policy`, `iso*.objective`, `sam.iso_clause`, `sam.policy`, `iso27001.soa`, `iso27001.soa.line`, `iso42001.soa`, `iso42001.soa.line`
- **Dependencies**: Nya moduler beror på `mgmtsystem` (OCA-bas). Standardmoduler får `depends` uppdaterade.
- **Views**: Samtliga vyer för deprecated modeller måste pekas om till nya unified models
- **Security**: Nya `ir.model.access.csv` för unified models
- **Data migration**: **INTE** i denna change — hanteras separat
