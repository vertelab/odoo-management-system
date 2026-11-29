## 1. Neutral basmodul — `document_ack`

- [x] 1.0 Verifiera att `dms` och övriga moduler i `odoo-document` inte tvingas
      in i `hr`-beroendet — bara `document_ack` ska bero på `hr` (design.md D7)
- [x] 1.1 Skapa `document_ack` i `odoo-document` med `hr` som enda beroende
- [x] 1.2 Abstrakt modell `document.acknowledgement.source` med
      `_ack_version_label()` och `_ack_version_detail()`
- [x] 1.3 Modell `document.acknowledgement`: `employee_id`, `res_model`, `res_id`,
      `res_name`, `version`, `version_detail`, `acknowledged_on`, `role_ids`,
      `method`, `evidence`, `attachment_ids`, `note`, `resume_line_id`
- [x] 1.4 `_compute_is_stale()` som frågar källan om aktuell version
- [x] 1.5 `_check_source_implemented()` — vägra okänd modell
- [x] 1.6 Record rules: egna poster för `base.group_user`, företagsvitt för chefer
- [x] 1.7 Roller: bara `all_staff` och `management` seedas här; branschroller
      flyttas till `hr_certificate_*` (design.md O3). Använd `noupdate="0"` så
      de kan avvecklas.

## 2. Källimplementationer

- [x] 2.1 `document.law` implementerar `_ack_version_label()` → `rss_subtitel`
- [x] 2.2 `agreement` (via brygga) implementerar `_ack_version_label()` → `"v%s" % version`
- [x] 2.3 `agreement` `_ack_version_detail()` → `"v%s.%s" % (version, revision)`
- [x] 2.4 Normalisera strängar (trim, kollapsa mellanslag) före jämförelse
- [x] 2.5 Test: verklig `rss_subtitel` från Riksdagen ger stabil jämförelse
- [x] 2.6 `gdpr.inventory` implementerar `_ack_version_label()` →
      `"<lawsection_ref> | <purpose_limitation>"` (design.md O1b)
- [x] 2.7 Test: byte av `lawsection_id` gör kvitteringen stale; byte av
      `purpose_limitation` gör den också stale
- [x] 2.8 `gdpr.law.article` **implementeras inte** som källa — se design.md O1

## 3. Migrering av `law_acknowledgement`

- [x] 3.1 `law.acknowledgement` → `_inherit` med `_table = "document_acknowledgement"`
- [x] 3.2 `law_id` som compute som läser/skriver `res_id` när
      `res_model = 'document.law'`
- [x] 3.3 Verifiera att befintliga poster är läsbara efter uppgradering
- [x] 3.4 Kör befintliga tester oförändrade — de ska vara gröna utan ändring
- [x] 3.5 Skriv avvecklingsnot i `__manifest__.py` med måldatum

## 4. `agreement_gdpr` — versionsberoendet

- [x] 4.1 Lägg `agreement_legal` i `depends`
- [x] 4.2 Verifiera att `_get_agreement_coverage()` fortfarande bara ser aktiva
      versioner (standard-ORM filtrerar `active=False`)
- [x] 4.3 Test: `create_new_version()` gör gamla versionen inaktiv och osynlig
      för bevakningen
- [x] 4.4 Dokumentera i design.md att historiken medvetet faller ur bevakningen

## 5. Kvitteringsbrygga för avtal

- [x] 5.1 Ny modul `agreement_acknowledgement` i `odoo-agreement`
- [x] 5.2 Beroenden: `document_ack`, `agreement_legal`
- [x] 5.3 `agreement` får `acknowledgement_ids` och `ack_outstanding_count`
- [x] 5.4 Vy på avtalet: vilka i personalen som läst gällande version
- [x] 5.5 `agreement_gdpr` visar kvitteringstäckning på inventeringen
- [x] 5.6 **Inget godkännandeflöde** i denna modul — godkännande hör till
      `base_tier_validation` (design.md O2). Verifiera att modellen inte har
      `state`-fält eller `action_approve`.

## 6. Tester

- [x] 6.1 Enhetstest: `is_stale` för alla källtyperna
      (`document.law`, `agreement`, `gdpr.inventory`)
- [x] 6.2 Enhetstest: föräldralös kvittering (källan raderad) är läsbar
- [x] 6.3 Behörighetstest: anställd ser bara egna poster (spara förväntat fel
      med `env.cr.savepoint()` — en `UniqueViolation`/`AccessError` aborterar
      annars hela transaktionen i odoo shell)
- [x] 6.4 Integrationstest: DPA version 1 kvitteras → `create_new_version()` →
      kvitteringen blir stale
- [x] 6.5 Integrationstest: GDPR-behandling kvitteras → `lawsection_id` byts →
      kvitteringen blir stale
- [x] 6.6 Kör `openspec validate generic-document-acknowledgement`

## 7. Avslut

- [x] 7.1 Verifiera att alla tre besluten (O1, O2, O3) är implementerade
- [x] 7.2 Kontrollera att `document_ack` inte har något godkännandeflöde
- [x] 7.3 Kontrollera att bara `all_staff` och `management` seedas i basmodulen
- [x] 7.4 Kontrollera att bara `document_ack` — inte `dms` — beror på `hr`
- [x] 7.5 Kör `openspec validate generic-document-acknowledgement`
