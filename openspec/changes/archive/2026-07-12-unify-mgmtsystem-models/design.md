## Context

OCA:s `mgmtsystem`-ramverk tillhandahåller generiska modeller för ledningssystem (`mgmtsystem.system`, `mgmtsystem.objective`, `mgmtsystem.action`, `mgmtsystem.audit`, etc.). Standarder som ISO 9001 och ISO 45001 är tänkta att vara ren konfiguration ovanpå dessa generiska modeller — OCA:s `mgmtsystem_quality` består exempelvis enbart av XML-data.

Vertels implementation divergerade: varje standardmodul (`mgmtsystem_9001`, `mgmtsystem_14001`, `mgmtsystem_22000`, `mgmtsystem_27001`, `mgmtsystem_42001`) definierar sina egna separata modeller för clause, gap, gap line, policy, och objective — med nästan identisk fältstruktur men olika modellnamn. Modulerna deklarerar `depends: ['base', 'mail']` och är helt frånkopplade från OCA-basen. Resultatet är ~20 onödiga databastabeller och omöjlig cross-standard rapportering.

Målet är att unifieda shared concepts (clause, gap, policy, soa) i egna moduler med `standard` som diskriminatorfält, återansluta till OCA:s modeller där de finns (objective, action, audit, system), och bara behålla verkligt domänspecifika modeller per standard.

## Goals / Non-Goals

**Goals:**
- Skapa unified `mgmtsystem.clause`, `mgmtsystem.gap` (+ `.gap.line`), `mgmtsystem.policy`, `mgmtsystem.soa` (+ `.soa.line`)
- Återanslut samtliga standardmoduler till OCA:s `mgmtsystem`-bas via `depends`
- Ersätt `iso*.objective` med `mgmtsystem.objective` (extenda per standard vid behov)
- Alla standardmoduler ska routa genom `mgmtsystem.system` som nav
- Uppdatera views, security, menus för att peka på unified models

**Non-Goals:**
- Data migration från befintliga `iso*`-tabeller (separat change)
- Ändra domänspecifika modeller (process, aspect, haccp, aisystem etc.)
- Ändra OCA:s befintliga modeller (endast _inherit-extends)
- Borttagning av deprecated modeller (de markeras, ej raderas)
- Ändringar i moduler utanför mgmtsystem_* (law, security_alert, etc.)

## Decisions

### D1: Unified modeller använder `standard` som Selection-fält

**Val**: Varje unified modell (clause, gap, policy, soa) har ett `standard`-fält av typen `fields.Selection` som diskriminerar mellan ISO-standarder.

**Alternativ övervägt**: Arvsmönster (`_inherits`) där varje standard extendar en abstrakt bas. Förkastat eftersom:
- Fälten är verkligen identiska — inget behov av per-standard-tabeller
- Selection ger enklare cross-standard queries (`search([('standard', 'in', ['9001', '14001'])])`)
- Enklare UI: filtrera på standard istället för att byta menyer

**Selection-värden**: `[('9001', 'ISO 9001'), ('14001', 'ISO 14001'), ('22000', 'ISO 22000'), ('27001', 'ISO 27001'), ('42001', 'ISO 42001'), ('45001', 'ISO 45001')]`

### D2: Nya moduler som egna Odoo-moduler, inte inbakade i mgmtsystem

**Val**: `mgmtsystem_clause`, `mgmtsystem_gap`, `mgmtsystem_policy`, `mgmtsystem_soa` blir separata installer-bara moduler.

**Alternativ övervägt**: Baka in allt i `mgmtsystem_9001` eller en ny `mgmtsystem_shared`. Förkastat eftersom:
- Separata moduler följer OCA:s modulära mönster
- Möjliggör selektiv installation (t.ex. clause utan gap om man bara vill ha referensdata)
- Tydligare ägarskap och versionshantering
- `mgmtsystem_clause` kan installeras utan att någon standardmodul är installerad

### D3: `mgmtsystem.objective` extendas per standard, ersätts inte

**Val**: `iso*.objective` tas bort. Standarden extendar OCA:s `mgmtsystem.objective` via `_inherit` för att lägga till `clause_ids` med rätt `standard`-domän.

**Behållen funktionalitet från Vertels objectives**:
- `kpi_description` — finns inte i OCA:s modell → läggs via `_inherit` i respektive standardmodul
- `iso*_clause_ids` → ersätts av `clause_ids` (M2m till `mgmtsystem.clause` med `domain="[('standard', '=', '<standard>')]"`)

**OBS**: OCA:s `mgmtsystem.objective` har redan `indicator_ids` (O2m `mgmtsystem.indicator`) och state machine — detta är rikare än Vertels nuvarande implementation.

### D4: SoA unified med Annex A-kontrollista per standard

**Val**: `mgmtsystem.soa` har `standard`-fält, `mgmtsystem.soa.line` pekar på `mgmtsystem.clause` (Annex A-klausuler) med status-fält.

**Struktur**:
```
mgmtsystem.soa
├── name, system_id, standard, date, state
└── line_ids: O2m mgmtsystem.soa.line

mgmtsystem.soa.line
├── soa_id, clause_id (M2o mgmtsystem.clause)
├── applicable: boolean
├── implemented: boolean
├── justification: Text (varför ej applicable)
└── evidence: Html
```

**Alternativ övervägt**: Behålla separata `iso27001.soa` och `iso42001.soa`. Förkastat eftersom SOA är ett standardiserat ISO-koncept med identisk struktur oavsett standard.

### D5: Deprecated modeller markeras, raderas inte

**Val**: Befintliga modeller (`iso9001.clause`, etc.) får `_auto = False` och en kommentar som pekar till ersättningsmodellen. Views och menus tas bort, men Python-klasserna finns kvar för att Odoo ORM inte ska klaga på saknade tabeller vid uppgradering.

**Radering sker i separat change efter att data migrerats.**

## Risks / Trade-offs

- **[Risk] Views med `standard`-domän kan bli röriga** → Varje standardmodul får egna `action`- och `menu`-definitioner med `domain="[('standard', '=', '9001')]"` i `context`. En gemensam "alla standarder"-vy finns för admin.
- **[Risk] OCA:s `mgmtsystem.objective` saknar `kpi_description`** → Läggs via `_inherit` i respektive standardmodul. Inget brott mot OCA:s API.
- **[Risk] `mgmtsystem.security.control` (27001) och `iso42001.control` har liknande namn men olika domäner** → Behålls separata. Ingen unification här.
- **[Risk] SOA-line kopplas till `mgmtsystem.clause` vilket kräver att Annex A-klausuler finns som clause-records** → Varje SoA-modul måste tillhandahålla default-data med Annex A-klausuler för sin standard.
- **[Trade-off] Mindre "ren" per-standard separation** → Fördelen (cross-standard queries, färre tabeller, OCA-kompatibilitet) överväger nackdelen (mindre isolation mellan standarder).
