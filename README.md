# HaCasa Bridge

Lokale koppeling voor HaCasa Nova en de fork `coasting24/HaCasa`, branch `fork-improvements`. **Versie 2.0.2: Kleenex is de enige pollenbron.** De oude concentratieadapter en MeteoSwiss-afleiding zijn verwijderd. De bridge doet geen externe API-verzoeken.

| Gegevens | Bron |
| --- | --- |
| Luchtkwaliteitsmetingen en optionele US AQI | [ILM Air Quality](https://github.com/MartijnThomas/air-quality-pollen) |
| Pollenvoorspellingen en risiconiveaus | [Kleenex Pollen Radar / Scottex](https://github.com/MarcoGos/kleenex_pollenradar) |
| Weer en officiële KNMI-waarschuwingen | [NL Weather](https://github.com/PaulVanSchayck/ha-nl-weather) |
| Omzetting pollen/waarschuwingen naar HaCasa en configuratie-export | HaCasa Bridge |

AQI wordt direct uit de bron gebruikt, niet gekopieerd of opnieuw berekend. Een installatie kan alleen pollen, alleen waarschuwingen of een combinatie bevatten; ILM Air Quality is niet verplicht voor Kleenex.

## Installeren en instellen zonder bestanden te uploaden

**Correctie in 2.0.1:** de bridge staat nu als service-integratie geregistreerd, niet als helper. Dat verhelpt het ontbreken op de integratiepagina en in de exportkeuzelijst. Voeg geen extra bridge toe om een lege exportkeuzelijst te omzeilen.

Wil je eerdere dubbele exemplaren opruimen en opnieuw beginnen? Verwijder uitsluitend de oude **HaCasa Bridge**-vermeldingen bij Helpers vóór de update, of onder Integraties na de update/herstart. Verwijder niet Kleenex, ILM Air Quality of NL Weather. Werk daarna bij, herstart, voeg één nieuwe bridge toe en kies je bronnen. Deze handleiding verwijdert zelf geen configuratie of geschiedenis.

1. Installeer **Kleenex Pollen Radar** via HACS en herstart Home Assistant.
2. Voeg Kleenex toe via **Instellingen → Apparaten & diensten**. Stel daar je eigen regio en plaats/postcode in.
3. Open het Kleenex-apparaat en schakel de gewenste pollensoorten in. Detailentiteiten zijn standaard uitgeschakeld. De concentratie, het niveau of beide mogen aan staan.
4. Voeg `https://github.com/MartijnThomas/hacasa-bridge` toe bij **HACS → Custom repositories**, categorie **Integration**. Download/update **HaCasa Bridge 2.0.2** en herstart.
5. Voeg HaCasa Bridge toe of open **Configureer** bij de bestaande bridge. Kies de **Kleenex-installatie**. Kies eventueel ook een US AQI-bronsensor en de NL Weather-tekst-/waarschuwingssensor met `alerts`.
6. Open **Ontwikkelaarstools → Acties → HaCasa Bridge: HaCasa-configuratie exporteren** en selecteer je bridge.
7. Bewaar de JSON-tekst uit het antwoordveld `configuration` als `hacasa-settings.json` op je computer.
8. Open **HaCasa → Instellingen → Importeren**, kies het bestand en selecteer de weerkaart **Weerinfo**. Vernieuw de pagina.

Dit is een browserimport: geen toegang tot het Home Assistant-bestandssysteem nodig. Minimum: Home Assistant 2026.10.0. HaCasa Bridge is een HACS custom repository, geen officiële HACS-listing.

Het bronformulier gebruikt compacte keuzelijsten voor **Luchtkwaliteit**, **Weerwaarschuwingen** en **Pollen**, met **Niet gebruiken** als uitgeschakelde keuze. Oude dagelijkse concentratievelden zijn niet meer aanwezig. Bij toevoegen staat de optionele import uit een oudere ILM-installatie onderaan.

Zie je nog radiolijsten of de vijf oude concentratievelden? Controleer de geïnstalleerde versie in HACS, werk bij, herstart Home Assistant en open een nieuw configuratievenster. Vernieuw zo nodig ook de browser; een al geopend oud formulier wordt niet automatisch vervangen.

## Alle ingeschakelde pollensoorten

De bridge ontdekt **alle ingeschakelde pollenentiteiten van de gekozen Kleenex-installatie** uit de Home Assistant entity registry:

- De groepen bomen, grassen en kruiden.
- Alle door Kleenex aangemaakte detailsoorten binnen die groepen, ongeacht de soortnaam. Er is geen lijst beperkt tot els, berk, gras, bijvoet en ambrosia.
- Concentratie- en niveauparen leveren samen één HaCasa-sensor. Een ingeschakelde niveausensor heeft voorrang; een uitsluitend ingeschakelde concentratiesensor werkt ook via de lokaal opgehaalde providerklasse.
- Plaats-, coördinaten-, datum- en andere diagnostische sensoren worden niet geëxporteerd. Uitgeschakelde bronnen tellen niet mee.
- In-/uitschakelen, hernoemen en verwijderen van bronnen wordt lokaal automatisch verwerkt. **Exporteer en importeer opnieuw na het wijzigen van soorten**, omdat HaCasa een vaste lijst sensor-ID's bewaart.

De bridge voegt geen soorten toe die Kleenex zelf niet levert. Beschikbare soorten verschillen per regio en providerrespons. Schakel de gewenste detailentiteiten eerst in bij Kleenex; niet alleen de drie groepssensoren.

## Korte namen in Weerinfo

Vanaf 2.0.2 heten de pollenregels bijvoorbeeld **Hazelaar**, **Berk** en **Brandnetel**, zonder herhaald ‘HaCasa Bridge’, ‘pollen’ of ‘Kleenex’. De groepen heten **Bomen (totaal)**, **Grassen (totaal)** en **Kruiden (totaal)**; de soortfamilie Poaceae wordt **Grassen**. Groepsnamen volgen de Home Assistant-taal; overige soortnamen komen uit Kleenex.

Alle ingeschakelde groepen en detailsoorten blijven beschikbaar. Groepstotalen zijn dus geen extra soort: de toevoeging ‘totaal’ maakt dat onderscheid zichtbaar. Bronvermelding blijft in de sensorattributen. Bestaande sensor-ID's, waarden en de HaCasa-selectie veranderen niet; voor deze naamverbetering hoef je niet opnieuw te importeren. Handmatig gekozen eigen sensornamen worden niet overschreven. Herstart na bijwerken Home Assistant en vernieuw HaCasa.

## Betekenis van de waarden

De providerklassen worden vertaald naar de gecontroleerde HaCasa-schaal: **low → 1, moderate → 2, high / very-high → 3**. Kleenex heeft geen aparte afwezigheidsklasse. Daarom is 'laag' niet hetzelfde als nul; een lage pollenregel kan ook buiten het seizoen zichtbaar blijven.

De oorspronkelijke `ppm`-waarden worden niet geïnterpreteerd als `grains/m³` en niet met eigen concentratiegrenzen opnieuw ingedeeld. De bridge gebruikt alleen de providerclassificatie; geen MeteoSwiss-afleiding, tweede pollenprovider of extra netwerkverzoek.

Vandaag en morgen worden op kalenderdatum geselecteerd in de Home Assistant-tijdzone. Zonder geldige actuele classificatie is de sensor `unavailable`, niet nul. Ontbrekende morgeninformatie blijft `null`. De HaCasa-fork kan een ontbrekende morgenwaarde als nul tonen; dat is een beperking van die fork.

Dit zijn providerverwachtingen, geen door de bridge vastgestelde lokale metingen of officiële KNMI-pollenwaarschuwingen. Kleenex is een onofficiële integratie voor de providerwebsite/API. De koppeling leest diens bestaande lokale coordinatorgegevens en is gecontroleerd tegen versie **1.6.7**, commit `e91f107ee03bf4e14aa0b9e4f04f3286deb3f7c5`. Een wijziging in dat interne formaat kan een bridge-update vereisen.

## Overstappen van oudere versies

Volg [de migratiehandleiding](docs/MIGRATION.md). Bestaande Kleenex-bridge-ID's, AQI-selecties en NL Weather-koppelingen blijven behouden. Oude concentratiebronvelden worden verwijderd; de bijbehorende oude pollenindices stoppen met bijwerken. Geen automatische omzetting van oude modelhistorie naar Kleenex en geen verwijdering van recorderdata of registryvermeldingen.

De export stuurt altijd `outPollen` mee, ook als lege lijst. Na import worden oude pollenkeuzes vervangen. Bestaande AQI- en waarschuwingsselecties worden alleen meegestuurd als ze zijn ingesteld. Hernoemde adapter-ID's worden correct geëxporteerd. De export wijzigt geen dashboard: HaCasa bewaart instellingen per gebruiker.

## Weerwaarschuwingen

Kies de NL Weather-sensor met een `alerts`-lijst, niet de `weather.*`-entiteit of kaartafbeelding. De bridge zet deze om naar `warning_count` en `warning_N_*`, met behoud van geel/oranje/rood, teksten en begin/eindtijd. Verlopen items verdwijnen uiterlijk bij de volgende minuutcontrole. Bronfouten worden niet gepresenteerd als 'geen waarschuwingen'.

NL Weather bepaalt locatie en periode; de bridge haalt geen andere KNMI-gebieden of periodes op. Oude nog niet geladen waarschuwingsentiteiten kunnen bij import met behoud van ID, eigen naam en gebied worden overgezet. Die legacy-import importeert geen oude pollenbron meer.

## Privacy, tests en licentie

Alle omzetting gebeurt lokaal. Geen API-sleutels, eigen pollen-API, hardgecodeerd woonadres of persoonlijke coördinaten. Locatie-instellingen en externe aanvragen blijven bij Kleenex, NL Weather en de gekozen AQI-bron. Diagnostiek bevat alleen ingestelde koppelingstypen en aantallen, geen bron-ID's, soortnamen uit de providerrespons of locatiegegevens.

Tests blokkeren het netwerk en controleren alle groepen en dynamische detailsoorten, classificaties, actualiteit, bronstoringen, registrywijzigingen, export, configuratiemigratie en behoud van bestaande waarschuwingen. Zie [testverslag](docs/TEST_REPORT.md). CI bevat tests, lint, opmaakcontrole, hassfest en HACS-validatie. Officiële HACS-opname/Brands is niet aangevraagd.

Code: [MIT](LICENSE). Bronvermelding blijft behouden. Er is geen officiële affiliatie met Kleenex, Scottex, HaCasa, KNMI of Home Assistant.
