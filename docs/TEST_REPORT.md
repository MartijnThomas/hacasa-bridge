# Testverslag 2.0.0

Getest met Python 3.14 en Home Assistant 2026.10.4, met geblokkeerde netwerktoegang.

**40 tests geslaagd**, **98%** statementdekking. De legacy-waarschuwingsmigratie heeft 100% statementdekking.

Kleenex is gecontroleerd tegen de openbare broncode van 1.6.7 (commit `e91f107ee03bf4e14aa0b9e4f04f3286deb3f7c5`). Tests controleren providerklassen, datums, storingen, ontbrekende morgeninformatie en alle drie pollengroepen. Een gecombineerde test registreert zes fictieve detailsoorten uit bomen, grassen en kruiden, ieder met concentratie én niveau, en controleert precies zes geëxporteerde adapters zonder vaste soortenlijst.

In-/uitschakelen, hernoemen en verwijderen van bronnen wordt in een echte Home Assistant-testomgeving verwerkt. Hernoemde bridge-entiteiten worden correct geëxporteerd. Een niet geladen Kleenex-installatie leidt tot een veilige setup-herhaling, niet tot een verzonnen nulwaarde.

Configuratiemigratie verwijdert de oude pollenbronvelden zonder registryvermeldingen of recordergegevens te wissen. De oude concentratieadapter is volledig verwijderd. Tests voor die verwijderde implementatie zijn vervallen. Nieuwe exports bevatten altijd `outPollen`, ook leeg, zodat de HaCasa-import oude selecties kan vervangen.

AQI-selectie, opties/herladen, NL Weather-schema, ernstcodes, geldigheid, bronstoringen, herstel en diagnostiek blijven getest. De waarschuwingmigratie bewaart ID, eigen naam en gebied en weigert nog geladen legacy-sensoren te verplaatsen.

De echte `outsideSources`, `pollenToday` en `POLLEN_WORD`-functies uit de gecontroleerde HaCasa-fork zijn met synthetische waarden uitgevoerd voor expliciete sensorselecties en 1/2/3-klassen. Geen live Kleenex-verzoek of visuele test in de installatie van de gebruiker uitgevoerd. De lokale Kleenex-coordinatorvorm blijft een expliciete compatibiliteitsafhankelijkheid.

CI voert tests, lint, opmaakcontrole, hassfest en HACS-validatie uit. Brands en officiële HACS-opname zijn niet aangevraagd.
