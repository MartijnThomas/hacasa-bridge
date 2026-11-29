# Testverslag 2.0.2

Getest met Python 3.14 en Home Assistant 2026.10.4, met geblokkeerde netwerktoegang.

**45 tests geslaagd**. De legacy-waarschuwingsmigratie heeft 100% statementdekking in de eerdere dekkingsrun; de registratiecorrectie is daarnaast functioneel getest.

De naamgevingstest gebruikt bestaande registry-ID's en controleert de werkelijk gepubliceerde friendly_name: Bomen (totaal), Hazelaar en Grassen, zonder apparaatprefix. Een variant controleert behoud van een eigen gebruikersnaam. Korte namen worden via de officiële entity registry ingesteld omdat de legacy-friendly_name die HaCasa leest anders alsnog het apparaat voorvoegt; eigen namen worden herkend en niet overschreven. De export blijft dezelfde bestaande ID's bevatten.

Een registratieregressietest gebruikt de echte Home Assistant-filterfunctie die de integratie-/exportkeuzelijst voedt. De manifestregistratie is nu `service`: de bridge wordt gevonden met de frontendfilter `device/hub/service` en niet met de helperfilter. Hiermee wordt de concrete oorzaak van de lege exportkeuzelijst afgedekt; uitsluitend server-side exports testen was hiervoor niet voldoende.

Het bronformulier gebruikt expliciete dropdownselectors. Tests controleren de compacte veldvolgorde, afwezigheid van oude pollenconcentratievelden, vertaalbare uitgeschakelde keuze, behoud van bestaande bronnen en normalisatie naar een lege bronwaarde. De Home Assistant-frontendimplementatie bevestigt dat expliciete dropdownmodus geen radiolijst gebruikt en selectoropties op waarde vertaalt; een visuele test in de gebruikersinstallatie blijft nodig na bijwerken/herstarten.

Kleenex is gecontroleerd tegen de openbare broncode van 1.6.7 (commit `e91f107ee03bf4e14aa0b9e4f04f3286deb3f7c5`). Tests controleren providerklassen, datums, storingen, ontbrekende morgeninformatie en alle drie pollengroepen. Een gecombineerde test registreert zes fictieve detailsoorten uit bomen, grassen en kruiden, ieder met concentratie én niveau, en controleert precies zes geëxporteerde adapters zonder vaste soortenlijst.

In-/uitschakelen, hernoemen en verwijderen van bronnen wordt in een echte Home Assistant-testomgeving verwerkt. Hernoemde bridge-entiteiten worden correct geëxporteerd. Een niet geladen Kleenex-installatie leidt tot een veilige setup-herhaling, niet tot een verzonnen nulwaarde.

Configuratiemigratie verwijdert de oude pollenbronvelden zonder registryvermeldingen of recordergegevens te wissen. De oude concentratieadapter is volledig verwijderd. Tests voor die verwijderde implementatie zijn vervallen. Nieuwe exports bevatten altijd `outPollen`, ook leeg, zodat de HaCasa-import oude selecties kan vervangen.

AQI-selectie, opties/herladen, NL Weather-schema, ernstcodes, geldigheid, bronstoringen, herstel en diagnostiek blijven getest. De waarschuwingmigratie bewaart ID, eigen naam en gebied en weigert nog geladen legacy-sensoren te verplaatsen.

De echte `outsideSources`, `pollenToday` en `POLLEN_WORD`-functies uit de gecontroleerde HaCasa-fork zijn met synthetische waarden uitgevoerd voor expliciete sensorselecties en 1/2/3-klassen. Geen live Kleenex-verzoek of visuele test in de installatie van de gebruiker uitgevoerd. De lokale Kleenex-coordinatorvorm blijft een expliciete compatibiliteitsafhankelijkheid.

CI voert tests, lint, opmaakcontrole, hassfest en HACS-validatie uit. Brands en officiële HACS-opname zijn niet aangevraagd.
