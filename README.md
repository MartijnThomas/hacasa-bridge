# HaCasa Bridge

Een zelfstandige Home Assistant-integratie voor lokale koppelingen met HaCasa Nova en de fork `coasting24/HaCasa` (`fork-improvements`). Geen externe API, API-sleutels of eigen weerservice.

**Versie 1.0.0.** De databronnen blijven in hun eigen integraties:

| Verantwoordelijkheid | Integratie |
| --- | --- |
| ILM-fijnstof, NO₂ en UFP | [Air Quality & Pollen](https://github.com/MartijnThomas/air-quality-pollen) |
| Open-Meteo/CAMS AQI en pollenconcentraties | Air Quality & Pollen |
| Officiële KNMI-waarschuwingen en weersverwachting | [NL Weather](https://github.com/PaulVanSchayck/ha-nl-weather) |
| Pollenindices 0–3, waarschuwingenformaat en HaCasa-export | **HaCasa Bridge** |

Gestandaardiseerde AQI wordt rechtstreeks uit de bron gebruikt, zonder extra AQI-kopie of berekening. De bridge kan ook worden geïnstalleerd zonder Air Quality & Pollen, bijvoorbeeld uitsluitend voor NL Weather-waarschuwingen.

## Installeren via HACS

1. Open **HACS → menu → Custom repositories**.
2. Voeg `https://github.com/MartijnThomas/hacasa-bridge` toe, categorie **Integration**.
3. Download **HaCasa Bridge** en herstart Home Assistant.
4. Open **Instellingen → Apparaten & diensten → Integratie toevoegen → HaCasa Bridge**.
5. Kies bestaande lokale bronsensoren of importeer een bestaande Air Quality & Pollen-vermelding. Een streepje betekent uit.

Home Assistant 2026.10.0 of nieuwer is vereist. Dit is een HACS custom repository; een officiële HACS-listing is niet aangevraagd.

## Overstappen van ILM-versie 1.x

**Verwijder je bestaande ILM-integratie of sensoren niet.** Volg [de migratiehandleiding](docs/MIGRATION.md). De oude GitHub-repository `ilm-eindhoven` heet nu `air-quality-pollen`; het Home Assistant-domein van de databron blijft bewust gelijk.

Na bijwerken van de databron naar **2.0.0** en herstarten kun je in de bridge de bestaande vermelding importeren. Dan worden de oude pollenindex- en waarschuwingsentiteiten via Home Assistants entity registry naar deze integratie overgezet, met behoud van hun entity-ID en daarmee hun bestaande geschiedenisverwijzing. Eigen namen en gebiedstoewijzingen worden behouden. De migratie weigert nog geladen oude adapters te verplaatsen: werk eerst de bron bij en herstart.

## Welke sensoren kiezen?

- **AQI:** een bron met `device_class: aqi`, bijvoorbeeld **US AQI (model)** van Air Quality & Pollen. De gecontroleerde fork gebruikt drempels van de Amerikaanse AQI-schaal; kies daarvoor US AQI.
- **Waarschuwingen:** de NL Weather-tekst-/waarschuwingssensor met een `alerts`-lijst. Kies niet de `weather.*`-entiteit, niveausensor of kaartafbeelding.
- **Pollen:** voor iedere gewenste soort de dagelijkse **concentratiesensor**, niet een al berekende index. De bron moet `grains/m³`, `pollen_species`, `aggregation: local calendar day mean`, `forecast_date` en `concentration_tomorrow` leveren. Het oudere `state_tomorrow` wordt ook als invoer ondersteund.

Ondersteunde pollensoorten: els, berk, gras, bijvoet en ambrosia. De bronnen kunnen later via **Configureer/Opties** worden aangepast. Iedere bridge-vermelding kan een eigen combinatie bronnen hebben.

## Koppelen aan HaCasa

Voor alleen luchtkwaliteit of waarschuwingen kun je in HaCasa rechtstreeks de AQI-bron en de nieuwe bridge-waarschuwingssensor kiezen bij **Weerinfo: luchtkwaliteit** en **Weerinfo: waarschuwingen**.

Voor pollen of om alles in één keer in te stellen:

1. Open **Ontwikkelaarstools → Acties**.
2. Kies **HaCasa Bridge: HaCasa-configuratie exporteren** (`hacasa_bridge.export_config`) en selecteer je bridge-vermelding.
3. Bewaar de JSON-tekst uit het antwoordveld **`configuration`** als een gewoon tekstbestand `hacasa-settings.json` op je computer.
4. Open **HaCasa → Instellingen → Importeren** en selecteer dat bestand. Kies de weerkaart **Weerinfo** en vernieuw de pagina.

De uitvoer bevat alleen de ingestelde `outAqi`, `outWarn` en/of `outPollen`-velden, met de werkelijke sensor-ID's, ook na hernoemen. De export verandert zelf geen dashboardinstellingen. HaCasa voegt de import samen met bestaande instellingen; alleen de meegestuurde selecties worden vervangen. Het is een browserimport, geen toegang tot het Home Assistant-bestandssysteem. Instellingen worden per HaCasa-gebruiker bewaard.

## Pollen: betekenis en beperkingen

De bridge haalt zelf geen pollen op. Zij zet volledige dagelijkse concentraties voor vandaag en morgen om naar 0–3. De grenzen zijn afgeleid van [MeteoSwiss-daggemiddelden](https://www.meteoswiss.admin.ch/dam/jcr:43b4f361-8bc1-4af7-a232-c126de0f2f80/Belastungsklassen-der-allergenen-Pollenarten_E.pdf):

| Soort | Matig vanaf | Hoog vanaf |
| --- | --- | --- |
| Els / berk | 11 | 70 |
| Gras | 20 | 50 |
| Bijvoet | 6 | 15 |
| Ambrosia | 6 | 11 |

Waarden zijn gemiddelde pollenkorrels per m³ per lokale kalenderdag. Nul geeft index 0; positief onder de eerste grens geeft 1; vanaf de eerste grens 2; vanaf de tweede grens 3. MeteoSwiss-klassen hoog en zeer hoog zijn samengevoegd voor de HaCasa-weergave. Dit is een dashboardafleiding, geen officiële DWD- of Nederlandse gezondheidsindex.

De bronvermelding en het onderscheid tussen modeldata en metingen worden behouden. Ontbrekende morgenwaarden, verkeerde eenheden, een verkeerde soort of een verlopen dag leveren `unavailable`, geen nul. Bij nul voor vandaag én morgen verbergt de fork de pollenregel bewust.

## Waarschuwingen

De bridge zet NL Weather-`alerts` om naar `warning_count` en `warning_N_*`, met behoud van geel/oranje/rood, tekst en begin/eindtijd. Verlopen items worden uiterlijk bij de volgende minuutcontrole verwijderd. Een onbeschikbare of ongeldige bron wordt geen vals bericht dat er geen waarschuwingen zijn.

NL Weather bepaalt de locatie en actieve periode. De kaart kan ook andere gebieden of toekomstige waarschuwingen tonen; die hoeven niet in de lokale tekstsensor te staan. De bridge breidt de waarschuwingen niet zelf uit naar andere locaties of periodes.

## Privacy, tests en licentie

Alle verwerking gebeurt lokaal in Home Assistant. Geen netwerkverzoeken, API-sleutels, hardgecodeerde locatie of persoonlijke sensor-ID's in deze repository. Diagnostiek bevat alleen welke soorten koppelingen zijn ingesteld, zonder bron-ID's.

De tests blokkeren het netwerk en controleren bronformaten, storingen, herstel, export, opties en migratie van bestaande entity-ID's, namen en gebieden. Beide repositories hebben eigen CI met tests, hassfest en HACS-validatie. De Brands-controle is voor custom-repositoryontwikkeling overgeslagen; officiële HACS-opname is een apart traject.

Code: [MIT](LICENSE). De waarschuwingen blijven KNMI-data via NL Weather (CC BY 4.0); modeldata behouden de bronvermelding van de geselecteerde integratie. De pollenclassificatie is aangepast op basis van MeteoSwiss. Er is geen officiële affiliatie met HaCasa, KNMI, MeteoSwiss of Home Assistant.
