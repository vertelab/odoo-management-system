## Context

### Vad som finns

`law_acknowledgement` (pushad, `29cef5c` → `274e94a` i `odoo-knowledge` för
`document_law`, och `548dfdb` i `odoo-management-system` för själva modulen) ger:

```
law.acknowledgement
  employee_id, law_id, version, acknowledged_on, is_stale,
  role_ids, method, evidence, attachment_ids, resume_line_id
```

`version` kopieras från `law_id.rss_subtitel` vid kvitteringstillfället.
`is_stale` är en compute som jämför `version` mot `law_id.rss_subtitel`.
Sex roller seedade (`all_staff`, `serving_manager`, `order`, `own_control`,
`fire`, `management`). Record rules: egna poster för `base.group_user`,
företagsvitt för chefer.

`agreement_legal` (OCA 18.0) ger på `agreement`:

```python
version  = fields.Integer(default=1, copy=False)
revision = fields.Integer(default=0, copy=False)   # ökar vid VARJE write
previous_version_agreements_ids  # gamla versioner, active=False
parent_agreement_id

def create_new_version(self):
    rec.copy(default=rec._get_old_version_default_vals())  # gamla → inaktiv
    rec.update({"version": rec.version + 1})               # nya → nästa
    return super().write({"revision": 0})
```

`agreement` (basmodulen) har **ingen** version — bara `start_date`, `end_date`,
`signature_date`. Versionen kommer enbart från `agreement_legal`.

`agreement_gdpr` beror idag på `agreement` + `gdpr_inventory` (inte
`agreement_legal`) och bevakar `end_date` via `_get_agreement_coverage()`.

### Tre versionmarkörer, tre semantiker

| Objekt | Markör | Typ | Vad den betyder |
|---|---|---|---|
| `document.law` | `rss_subtitel` | Char | Riksdagens senaste ändrings-SFS |
| `gdpr.law.article` | `valid_from`/`valid_to` | Date | artikelns giltighetsperiod |
| `agreement` | `version`/`revision` | Integer | affärsversion / sparningsräknare |

De går inte att jämföra med varandra. En generisk modell kan därför inte äga
jämförelselogiken — den måste fråga källan.

## Goals / Non-Goals

**Goals:**

- En kvitteringsmodell som kan peka på lag, GDPR-artikel och avtal.
- `is_stale` som fungerar för alla tre, utan att modellen känner till dem.
- Behålla `law_acknowledgement` fungerande under migreringen.
- Täppa luckan: ett giltigt biträdesavtal som ingen läst.

**Non-Goals:**

- Ingen generisk "document"-modell. Vi adresserar befintliga modeller via
  `res_model`/`res_id`, vi slår inte ihop dem.
- Ingen kvittering på `dms.file`. Möjligt senare, men DMS-filer har ingen
  version som `document_version` äger stabilt.
- Ingen signering. Det är `sign` / `sign_vrtl`.
- Ingen automatisk kvittering. En människa måste ha läst.

## Decisions

### D1. `res_model` / `res_id`, inte en ForeignKey per källtyp

**Varför:** Antalet källtyper växer. En FK per typ (`law_id`, `agreement_id`,
`article_id`) ger N nollbara kolumner och en `CHECK`-constraint som måste
uppdateras varje gång en typ tillkommer.

**Hur:** `res_model` (Char, t.ex. `document.law`) + `res_id` (Integer) +
`res_name` (Char, kopierad för visning). Det är Odoos eget mönster
(`ir.attachment`, `mail.message`).

**Avvägning:** Vi tappar databasnivå-integritet. En borttagen lag lämnar
kvitteringen pekande på ingenting. Motåtgärd: `res_name` kopieras vid skapandet,
så posten är läsbar även om källan försvinner, och en cron flaggar föräldralösa.

### D2. Versionen är en sträng som källan formaterar

**Varför:** `rss_subtitel` är `"t.o.m. SFS 2025:300"`. `agreement` har `2` och
`7`. Att tvinga in båda i ett heltal eller ett datum förstör information.

**Hur:** `version` (Char) sätts av källan via ett interface:

```python
class AcknowledgementSource(models.AbstractModel):
    _name = "document.acknowledgement.source"
    def _ack_version_label(self):
        """Return the human-readable version marker, or False."""
```

`document.law` → `rss_subtitel`. `agreement` → `"v%s.%s" % (version, revision)`.
`gdpr.law.article` → `"%s–%s" % (valid_from, valid_to)`.

`is_stale` jämför `version` mot `källa._ack_version_label()`.

**Avvägning:** `revision` ökar vid varje `write()` — även ett stavfel i
beskrivningen gör kvitteringen inaktuell. Det är **för** känsligt för
`version`-jämförelse. Se D3.

### D3. Jämför på `version`, lagra `revision` som spår

**Varför:** `revision` är ett redigeringsspår, inte en affärsversion. Om en
anteckning rättas ska inte alla kvitteringar bli inaktuella.

**Hur:** `version` = `"v2"` (från `agreement.version`). `version_detail` (Char)
= `"v2.7"` för revisionsspår, sparat men **ingår inte i `is_stale`**.

Det var detta du valde i punkt 2 — `version`, inte `version+revision`.

### D4. `agreement_gdpr` får `agreement_legal` i beroendet

**Varför:** Utan `agreement_legal` har avtalet ingen `version`. Att kvittera på
ett avtal utan version är att kvittera på "avtalet" som abstraktion — vilket är
exakt den meningslösa bock vi byggde bort för lagarna.

**Hur:** `'depends': ['agreement_legal', 'gdpr_inventory']`.

**Avvägning:** `agreement_legal` är tyngre (klausuler, bilagor, stages,
eskalering). Det drar in UI som en GDPR-brygga inte behöver. Alternativet —
kopiera `version`-fältet in i `agreement_gdpr` — förkastat: då finns två
versionsbegrepp på samma avtal.

**Bieffekt, avsiktlig:** `agreement_legal` lägger `previous_version_agreements_ids`
med `active=False`. Standard-ORM filtrerar bort dem, så
`_get_agreement_coverage()` räknar bara aktuella versioner. Det är rätt för
"gäller avtalet?" och fel för "vad stod i avtalet när Anna kvitterade?" — och
det är precis varför kvitteringen kopierar versionssträngen i stället för att
läsa den live.

### D5. Korsberoendet mellan repon — modellen flyttas till en neutral basmodul

**Varför:** `agreement_gdpr` ligger i `odoo-agreement`. `document.acknowledgement`
skulle hamna i `odoo-management-system`. `odoo-agreement` kan inte bero på
`odoo-management-system` — det är fel riktning; management-system är en
tillämpning, inte en plattform.

**Hur:** Kvitteringsmodellen flyttas till en ny, liten modul `document_ack`
i `odoo-document`:

```
odoo-document/document_ack          ← modellen, rollerna, record rules
        ▲                    ▲
        │                    │
law_acknowledgement    agreement_acknowledgement
(odoo-management-system)  (odoo-agreement)
        │                    │
   document_law          agreement_legal
```

Beroenden pekar nedåt, ingen cykel. `odoo-document` är redan det repo som äger
dokumentbegreppet (`dms`, `document_version`).

**Alternativ som förkastades:**

| Alternativ | Varför inte |
|---|---|
| Lägg bryggan i `odoo-management-system` | Då äger management-system kunskap om `agreement` — fel domän |
| Låt `odoo-agreement` bero på `odoo-management-system` | Management-system är nedströms; cykeln blir ohållbar |
| Duplicera modellen i båda | Två register som glider isär — exakt vad `agreement_gdpr` undvek för avtal |

### D6. `law.acknowledgement` blir ett vy-lager, inte en tabell

**Varför:** Modulen är pushad och installerad i test. Att byta modellnamn rakt av
kräver migrering.

**Hur:** `law.acknowledgement` behålls som `_inherit` med `_table = "document_acknowledgement"`
och en `law_id`-compute som läser/skriver `res_id` när `res_model =
'document.law'`. Ingen datamigrering krävs — samma tabell, nytt namn.

**Avvägning:** Två namn på samma tabell är förvirrande och ska bort. Modulen
avvecklas när ingen installation ligger kvar.

### D7. `document_ack` får `hr` som beroende

**Beslut:** `document_ack` i `odoo-document` beror på `hr`.

**Varför:** Kvitteringen knyter en **person** till en version. Utan `hr.employee`
finns ingen person att knyta — bara en `res.users`, och en användare är en
inloggning, inte en anställd. En konsult som slutat har kvar sin användare men
inte sin anställning; kvitteringen ska följa anställningen, inte kontot.

```
  res.users      ← kan logga in     (finns kvar efter anställningens slut)
  hr.employee    ← är anställd      (rätt part för en kvittering)
```

`employee_id` med `ondelete='cascade'` är också det som gör att en avslutad
anställning tar med sig kvitteringarna — vilket är rätt: en kvittering utan
person är meningslös.

**Riktningsändring för repot:** `odoo-document` är idag ett rent dokumentrepo
utan HR-beroende. Det får ett nu. Det är ett **medvetet** beslut, inte en
bieffekt.

**Alternativ som förkastades:**

| Alternativ | Varför inte |
|---|---|
| `res.users` i stället för `hr.employee` | En användare är ett konto, inte en anställning. Kvitteringen skulle överleva anställningens slut och tappa sin mening. |
| `res_model`/`res_id` även för personen | Mer indirektion utan vinst — det finns bara en persontyp i systemet, och den är `hr.employee`. |
| Lägga `document_ack` i `odoo-hr` i stället | Då äger HR ett dokumentbegrepp. `odoo-document` är rätt hem för "dokument"; `hr` är rätt beroende för "person". |

**Konsekvens:** `odoo-document` får `hr` i sin beroendekedja. Alla installationer
av `odoo-document` drar därmed in `hr`. Det är acceptabelt — `hr` är en
basmodul som redan finns i varje installation som har personal.

**Kontroll före implementation:** verifiera att `odoo-document` inte redan har
moduler som *inte* tål `hr` i beroendekedjan (t.ex. en ren DMS-installation utan
personalmodul). Om så: överväg att lägga `document_ack` som en **egen modul i
`odoo-document`-repot** men utan att övriga moduler i repot beror på den.

```
  odoo-document/
    ├── dms/             ← oförändrad, inget hr-beroende
    ├── dms_field/       ← oförändrad
    └── document_ack/    ← NY, beror på hr
          ↑
          bara den som vill kvittera installerar den
```

Det är den modulära gränsen: **repot** får ett `hr`-beroende, men bara i **en**
av dess moduler. En kund som bara vill ha DMS påverkas inte.

## Risks / Trade-offs

| Risk | Mitigering |
|---|---|
| **Strängjämförelse är skör** (`"t.o.m. SFS 2025:300"` vs `"t.o.m. SFS 2025:300 "`) | Trimma och normalisera i `_ack_version_label()`; testa med verklig data från Riksdagen |
| **`revision` gör allt inaktuellt** | D3 — jämför bara på `version` |
| **Föräldralösa kvitteringar** när källan raderas | `res_name` kopieras; cron flaggar `res_id` som inte längre resolver |
| **Korsberoendet mellan repon** | D5 — modellen i `odoo-document`, båda bryggorna beroende nedåt |
| **`agreement_legal` drar in tung UI** | Accepterat; alternativet är två versionsbegrepp |
| **`law_acknowledgement` blir teknisk skuld** | Dokumenterad avvecklingsplan i tasks.md |
| **`res_model`/`res_id` utan DB-integritet** | Samma avvägning som `ir.attachment`; accepterat mönster i Odoo |
| **`odoo-document` får `hr` i beroendekedjan** | D7 — bara modulen `document_ack` beror på `hr`; `dms` och övriga är oförändrade. Verifiera före implementation att ingen ren DMS-installation tvingas in i `hr`. |

## Open Questions

Alla tre är nu besvarade. Se "Beslut på open questions" nedan.

---

## Beslut på open questions

### O1. `gdpr.law.article` utgår som källa — `gdpr.inventory` används

**Beslut:** Källtypen är `gdpr.inventory`, inte `gdpr.law.article`.

**Varför:** Inventeringen pekar redan på den rättsliga grunden via
`lawsection_id` → `gdpr.lawsection.article_ref` ("6.1(f)"), och `article_ref`
resolverar mot `gdpr.law.article`. Kopplingen *behandling → person → artikel*
finns alltså redan; en kvittering på artikeln vore ett fjärde lager ovanpå ett
som håller.

Avgörande är att en GDPR-artikel är **statisk** — det finns ingen version att
bli stale mot. Hela `is_stale`-mekanismen blir verkningslös. Den meningsfulla
frågan är inte "har Anna läst artikel 6.1(f)" utan "vet Anna att den här
behandlingen vilar på 6.1(f) och att hon är ansvarig för den" — och det är en
kvittering på behandlingen.

```
  FEL:   employee + gdpr.law.article + "6.1(f)"    ← förordningstext
  RÄTT:  employee + gdpr.inventory  + version      ← förbinder sig till ansvar
```

**Följd:** `gdpr.inventory` har ingen naturlig versionsmarkör idag. Se O1b.

### O1b. `gdpr.inventory` versionsmarkör — `lawsection_id` + `purpose_limitation`

**Beslut:** Versionen är `"<lawsection_ref> | <purpose_limitation>"`.

```python
def _ack_version_label(self):
    self.ensure_one()
    ref = self.lawsection_ref or ""          # "6.1(f)"
    purpose = (self.purpose_limitation or "").strip()
    return f"{ref} | {purpose}" if ref or purpose else False
```

**Varför inte `write_date`:** samma fälla som `agreement.revision` — varje
ovidkommande redigering gör alla kvitteringar inaktuella.

**Varför inte en ny `version`-Integer:** den måste ökas manuellt, och då glöms
den. `lawsection_id` och `purpose_limitation` är de fält som **faktiskt**
utgör den rättsliga grunden — ändras de, ändras grunden, och kvitteringen ska
bli inaktuell. Det är innehållsligt, inte tekniskt.

**Avvägning:** att skriva om `purpose_limitation` i kosmetiskt syfte gör
kvitteringarna inaktuella. Accepterat — fältet är `required` och ska beskriva
gränsen för behandlingen, inte vara en anteckningsruta. Normalisering (trim,
kollapsa mellanslag) i `_ack_version_label()` mildrar.

### O2. Kvittering och godkännande separeras

**Beslut:** `document.acknowledgement` gör **bara** kvittering. Godkännande av
avtalet hör till `base_tier_validation`.

```
  BITRÄDESAVTALET HAR TVÅ PUBLIKER

  1. KUNDEN (personuppgiftsansvarig)  ← godkänner      art. 28.1
     base_tier_validation

  2. BYRÅNS PERSONAL (biträdet)       ← har läst      art. 28.3, 32
     document.acknowledgement
```

| | Godkännande | Kvittering |
|---|---|---|
| Fråga | *Får vi ingå det här avtalet?* | *Vet Anna vad det säger?* |
| Aktör | Organisationen | Individen |
| Lagrum | art. 28.1 | art. 28.3, 32 |
| Modell | `base_tier_validation` | `document.acknowledgement` |
| Riktning | Uppåt (eskalering) | Nedåt (information) |
| Kan nekas | Ja | Nej — man har läst eller inte |

**Fälla som undviks:** en modell med både `employee_id` och `state`-flöde som
kan "godkännas" eller "avvisas" är en halv arbetsflödesmotor inuti en
kvitteringsmodell, och den krockar med `base_tier_validation` när kunden vill ha
eskaleringssteg. `base_tier_validation` finns redan i fyra repon
(`odoo-account`, `odoo-event`, `odoo-hr`, `odoo-sign`).

**Konkret:** `agreement_acknowledgement` har **inget** godkännandeflöde. Vill
kunden ha godkännande lägger de `base_tier_validation` på `agreement` — separat
modul.

### O3. Rollerna i två nivåer

**Beslut:** `document_ack` seedar bara `all_staff` och `management`. Bransch-
rollerna flyttas till respektive `hr_certificate_*`.

```
  document_ack          all_staff, management      ← universella
       │
       ├── hr_certificate_restaurant
       │     serving_manager, order, own_control, fire
       │
       └── hr_certificate_construction
             bas_p, bas_u, fallskydd, heta_arbeten  (som certifieringar)
```

**Varför:** `serving_manager` betyder ingenting i en byggfirma. `all_staff` och
`management` gör det i varje verksamhet — alla har personal som ska känna till
det mest basala, och en ledning som bär ansvaret.

⚠️ **Fälla:** rollerna i `document_ack` får **inte** seedas med `noupdate="1"`
om de ska kunna flyttas. Då sitter de fast i kundens databas och kan inte
avvecklas. Använd `noupdate="0"` för de två basrollerna, eller flytta dem via
en migrering.

**Bieffekt:** `fire` (brandskyddsansvarig) är relevant för alla branscher men
heter olika. Beslut: den ligger kvar i `hr_certificate_restaurant` tills en
gemensam `hr_certificate_safety` finns. Att flytta den nu vore att bygga för
nästa steg innan det är känt.

---

## Konsekvens för tasks.md

Följande tasks ändras av besluten:

| Task | Ändring |
|---|---|
| 2.3 (`gdpr.law.article` som källa) | **Struken** — ersätts av `gdpr.inventory` |
| 2.x (ny) | `gdpr.inventory` implementerar `_ack_version_label()` enligt O1b |
| 1.7 (roller) | Bara två roller seedas; resten flyttas |
| 5.x (agreement_acknowledgement) | Inget godkännandeflöde — uttryckligen uteslutet |
| 7.1–7.3 (öppna frågor) | **Strukna** — besvarade |
