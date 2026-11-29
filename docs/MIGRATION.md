# Migreren van de gecombineerde ILM-integratie

Vanaf **Air Quality & Pollen 2.0.0** zitten de databronnen en HaCasa-koppelingen in aparte repositories. De nieuwe bridge behoudt bestaande adapter-ID's wanneer je de import gebruikt.

## Volgorde

1. Voeg `https://github.com/MartijnThomas/hacasa-bridge` als **Integration** toe aan HACS en download de integratie.
2. Werk de bestaande databron bij naar **Air Quality & Pollen 2.0.0**. De repository heet nu `https://github.com/MartijnThomas/air-quality-pollen`; de oude GitHub-URL verwijst door. Verwijder de bestaande Home Assistant-configuratievermelding niet. Als HACS de nieuwe naam nog niet herkent, controleer/ververs de repositoryinformatie en gebruik de nieuwe URL voor de custom repository.
3. Herstart Home Assistant. De dataintegratie levert nu alleen meetwaarden, AQI en pollenconcentraties. Oude adapterentiteiten kunnen tijdelijk niet beschikbaar zijn.
4. Voeg **HaCasa Bridge** toe via **Instellingen → Apparaten & diensten → Integratie toevoegen**.
5. Selecteer bij **Bestaande Air Quality & Pollen-installatie importeren** je bestaande station/vermelding. Geef de bridge eventueel een naam.
6. Bevestig. De ingeschakelde bronopties worden overgenomen en oude pollenindex-/waarschuwingsentiteiten worden naar de bridge overgezet.
7. Controleer de bronnen. Exporteer indien nodig de nieuwe HaCasa-configuratie via `hacasa_bridge.export_config` en importeer deze via HaCasa-instellingen.

## Wat blijft behouden?

- De Home Assistant-dataintegratie behoudt het domein `ilm_eindhoven`, de bestaande configuratie, meet-ID's, AQI-ID's en pollenconcentratie-ID's. Alleen de zichtbare integratie- en repositorynaam worden algemener.
- De bridge migreert geregistreerde oude pollenindex- en waarschuwings-ID's met de daarvoor bedoelde Home Assistant-registerfunctie. Bestaande entity-ID's, eigen namen en gebieden blijven behouden. Geschiedenis blijft via dezelfde entity-ID gekoppeld.
- Bestaande HaCasa-selecties blijven bruikbaar wanneer zij naar deze behouden ID's verwijzen. De export houdt ook rekening met eerder hernoemde sensoren.
- Eerder opgeslagen bronopties blijven in de dataconfiguratie bewaard voor deze eenmalige import; ze worden daar niet meer uitgevoerd of aangeboden als nieuwe dashboardfunctionaliteit.

## Wat verandert?

- Pollenconcentraties krijgen het algemene attribuut **`concentration_tomorrow`**. `state_tomorrow` met de 0–3-index wordt uitsluitend door HaCasa Bridge gemaakt.
- De oude actie `ilm_eindhoven.hacasa_pollen_config` vervalt. Gebruik **`hacasa_bridge.export_config`**, waarmee ook AQI en waarschuwingen kunnen worden geëxporteerd.
- Nieuwe installatie zonder import maakt nieuwe adaptersensoren. Gebruik daarom de import als je oude adaptergeschiedenis en selecties wilt behouden.
- Lege oude apparaten kunnen in het register achterblijven. Verwijder geen apparaat dat nog meet- of modelsensoren bevat.

## Wanneer de migratie wacht

Als de oude adapterentiteiten nog actief geladen zijn, wacht de bridge met instellen. Installeer eerst Air Quality & Pollen 2.0.0 en herstart volledig. De bridge verplaatst geen actieve sensoren onder een nog draaiende oude integratie vandaan.

Als de databronnen niet ingeschakeld zijn, worden ze niet automatisch ingeschakeld door de bridge. Activeer AQI/pollen eerst bij de databron of kies handmatig andere compatibele bronnen. Er worden geen dashboards of configuratiebestanden stilzwijgend aangepast.
