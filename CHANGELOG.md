# Wijzigingen

## 1.1.0

- Optionele Kleenex-installatie kiezen; automatisch alle ingeschakelde pollengroepen en detailsoorten lokaal koppelen.
- Concentratie-/niveauparen ontdubbelen; diagnostische en uitgeschakelde bronnen uitsluiten.
- Providerklassen laag/matig/hoog/zeer hoog omzetten naar HaCasa 1/2/3/3, zonder eenheden of concentratiegrenzen te verwarren.
- Vandaag/morgen op datum selecteren, ongeldige of verlopen bron niet als nul presenteren.
- Bronwijzigingen automatisch verwerken; opnieuw exporteren/importeren na gewijzigde HaCasa-soortselectie.
- Bestaande AQI-, NL Weather- en dagelijkse concentratiekoppelingen blijven ondersteund.

## 1.0.0

- Zelfstandig afgesplitst van ILM Eindhoven 1.3.0.
- Lokale pollenindices, NL Weather-waarschuwingomzetting en gezamenlijke HaCasa-configuratie-export.
- Eigen config flow, opties, diagnostiek, HACS-bestanden en CI.
- Import en entity-registrymigratie uit Air Quality & Pollen met behoud van bestaande entity-ID's, namen en gebiedstoewijzing.
- Geen externe API, afhankelijkheid van een specifieke weerprovider of duplicatie van AQI-/pollenbronverzoeken.
