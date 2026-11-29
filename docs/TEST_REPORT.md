# Testverslag

Getest met Python 3.14 en Home Assistant 2026.10.4, met geblokkeerde netwerktoegang.

**38 tests geslaagd**, **98%** statementdekking. De migratiemodule heeft 100% statementdekking.

Gecontroleerd: waarschuwingenschema, ernstcodes en geldigheid; bronstoringen en herstel; pollenklassegrenzen en ontbrekende data; config flow, opties, herladen en unload; export met hernoemde sensor-ID's; diagnostiek zonder bron-ID's.

De migratietests registreren echte legacy-entiteiten in Home Assistant en zetten deze over met de bedoelde entity-registryfunctie. Entity-ID, eigen naam, gebied en de daarmee verbonden geschiedenisverwijzing blijven behouden. Een nog geladen legacy-entiteit wordt niet verplaatst. Zowel een pollenindex als een waarschuwingssensor is gecontroleerd.

De algemene dataintegratie heeft een afzonderlijke testset. Beide repositories krijgen eigen tests, lint, hassfest en HACS-validatie. Een visuele test in de installatie van de gebruiker is niet uitgevoerd. Brands en een officiële HACS-listing zijn niet aangevraagd.
