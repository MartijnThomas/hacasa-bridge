# Testverslag

Getest met Python 3.14 en Home Assistant 2026.10.4, met geblokkeerde netwerktoegang.

**54 tests geslaagd**, **98%** statementdekking voor versie 1.1.0. De migratiemodule heeft 100% statementdekking.

Kleenex is gecontroleerd tegen de openbare broncode van versie 1.6.7 (commit `e91f107ee03bf4e14aa0b9e4f04f3286deb3f7c5`). Tests gebruiken uitsluitend fictieve data en controleren groepen, willekeurige detailsoorten, ingeschakelde concentratie-/niveausensoren, ontdubbelen, diagnostische uitsluiting, datumselectie, ontbrekende morgeninformatie, fouten en verlopen data. Ook automatisch herladen na inschakelen, uitschakelen, hernoemen en verwijderen van bronentiteiten is getest, evenals export met hernoemde bridge-entiteiten. De bridge wacht bij opstarten op een nog niet geladen Kleenex-installatie.

De echte `outsideSources`, `pollenToday` en `POLLEN_WORD`-functies uit de gecontroleerde HaCasa-fork zijn lokaal uitgevoerd met synthetische sensorwaarden: expliciete `outPollen`-selecties en de 1/2/3-index werken. Er is geen live Kleenex-verzoek gedaan en er is geen bestaande Kleenex-configuratie van de gebruiker uitgelezen. De vorm van diens lokale coordinatorgegevens is een expliciete compatibiliteitsafhankelijkheid.

Gecontroleerd: waarschuwingenschema, ernstcodes en geldigheid; bronstoringen en herstel; pollenklassegrenzen en ontbrekende data; config flow, opties, herladen en unload; export met hernoemde sensor-ID's; diagnostiek zonder bron-ID's.

De migratietests registreren echte legacy-entiteiten in Home Assistant en zetten deze over met de bedoelde entity-registryfunctie. Entity-ID, eigen naam, gebied en de daarmee verbonden geschiedenisverwijzing blijven behouden. Een nog geladen legacy-entiteit wordt niet verplaatst. Zowel een pollenindex als een waarschuwingssensor is gecontroleerd.

De algemene dataintegratie heeft een afzonderlijke testset. Beide repositories krijgen eigen tests, lint, hassfest en HACS-validatie. Een visuele test in de installatie van de gebruiker is niet uitgevoerd. Brands en een officiële HACS-listing zijn niet aangevraagd.
