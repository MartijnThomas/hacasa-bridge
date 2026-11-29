# Wijzigingen

## 2.0.2

- Korte pollennamen zonder apparaatprefix of herhaalde providertekst, bijvoorbeeld Hazelaar en Berk.
- Nederlandse/Engelse groepsnamen met ‘totaal’; Poaceae krijgt de herkenbare naam Grassen.
- Bestaande entity-ID's, unieke ID's, aangepaste namen, bronvermelding en HaCasa-selecties blijven behouden.
- Regressietests voor bestaande registraties en de werkelijk gepubliceerde friendly_name.

## 2.0.1

- Registratie gecorrigeerd van helper naar service-integratie, zodat de bridge onder Integraties en in de exportkeuzelijst verschijnt.
- Compacte expliciete keuzelijsten in plaats van uitgerekte radiolijsten.
- Vertaald ‘Niet gebruiken’ in plaats van een onduidelijk streepje.
- Logische volgorde: naam bij toevoegen, luchtkwaliteit, weerwaarschuwingen, pollen; optionele legacy-import onderaan.
- Toelichting per bron en behoud van bestaande selecties; oude concentratievelden blijven verwijderd.

## 2.0.0

- Kleenex is de enige pollenbron; dagelijkse concentratieadapter, vijf oude bronvelden en MeteoSwiss-classificatie verwijderd.
- Alle ingeschakelde Kleenex-detailsoorten binnen bomen, grassen en kruiden blijven dynamisch ondersteund, zonder soortenwhitelist.
- Configuratiemigratie verwijdert oude pollenvelden maar behoudt Kleenex, AQI en NL Weather.
- Export bevat altijd outPollen (eventueel leeg) om oude HaCasa-selecties te vervangen.
- Bestaande Kleenex-ID's blijven gelijk; oude modelhistorie wordt niet stilzwijgend hernoemd of gewist.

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
