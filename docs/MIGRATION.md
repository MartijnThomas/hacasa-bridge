# Overstappen naar Kleenex als enige pollenbron

Deze handleiding geldt voor **ILM Air Quality 3.0.0** (voorheen Air Quality & Pollen) en **HaCasa Bridge 2.0.0**. De historische repository-URL en het Home Assistant-domein van de luchtkwaliteitsintegratie blijven gelijk.

## Volgorde zonder toegang tot het bestandssysteem

1. Installeer Kleenex Pollen Radar via HACS, herstart en configureer regio en plaats/postcode in Kleenex.
2. Schakel bij het Kleenex-apparaat alle gewenste detailsoorten in. Concentratie of niveau is voldoende; beide aan levert geen dubbele bridge-sensor.
3. Werk HaCasa Bridge bij naar 2.0.0 en de luchtkwaliteitsintegratie naar 3.0.0. Herstart Home Assistant. Verwijder je bestaande ILM- of bridge-configuratie niet.
4. Open **Instellingen → Apparaten & diensten → HaCasa Bridge → Configureer** en kies je Kleenex-installatie. AQI en NL Weather blijven beschikbaar.
5. Voer **HaCasa Bridge: HaCasa-configuratie exporteren** uit in **Ontwikkelaarstools → Acties**.
6. Bewaar de JSON uit `configuration` als tekstbestand op je computer. Importeer via **HaCasa → Instellingen → Importeren** en vernieuw Weerinfo.
7. Controleer eigen automatiseringen en kaarten die nog naar oude pollenconcentraties of pollenindices verwijzen. Kies daarvoor zelf passende nieuwe Kleenex-/bridge-entiteiten.

Als Kleenex al in Bridge 1.1.0 was ingesteld, blijft die selectie behouden. Opnieuw exporteren/importeren verwijdert eventuele oude modelpollenregels uit de HaCasa-selectie.

## Wat verandert?

- ILM Air Quality haalt geen pollen meer op. De oude optie `pollen` wordt verwijderd.
- HaCasa Bridge verwijdert oude `pollen_*`-bronvelden en maakt geen concentratie-afgeleide MeteoSwiss-indices meer.
- De nieuwe bron is uitsluitend de gekozen Kleenex-installatie. Alle ingeschakelde pollengroepen en detailsoorten worden lokaal ontdekt.
- Oude pollenentiteiten kunnen als niet-beschikbaar achterblijven. Dat is verwacht, geen mislukte pollenaanvraag.
- Kleenex-sensoren behouden hun eigen identiteit en geschiedenis; er wordt geen oude modelreeks onder een nieuwe providernaam voortgezet.
- De bridge-export bevat altijd `outPollen`, ook een lege lijst wanneer geen pollenbron is geselecteerd. Zo kan de import oude selecties wissen.

## Wat blijft behouden?

ILM-stationkeuze, configuratie-ID's, meetentiteiten, US AQI-ID's en NL Weather-koppelingen blijven behouden. Reeds bestaande Kleenex-bridge-ID's uit 1.1.0 veranderen niet. Er worden geen recordergegevens of oude registryvermeldingen automatisch verwijderd; normale bewaartermijnen van Home Assistant blijven gelden.

Verwijder geen volledig apparaat dat nog actieve luchtkwaliteits-, AQI- of waarschuwingsentiteiten bevat. Je kunt oude losse pollenentiteiten na controle handmatig opruimen; dat is niet nodig om de nieuwe bron te gebruiken.

## Import uit de oude gecombineerde ILM-installatie

Heb je nog geen bridge, voeg die toe en kies optioneel je bestaande ILM-installatie bij de import. Alleen ingestelde AQI-/NL Weather-bronnen worden nog overgenomen. Kies Kleenex afzonderlijk voor pollen. Oude waarschuwingentiteiten worden alleen verplaatst als ze niet meer actief onder de oude integratie geladen zijn; werk daarom eerst de databron bij en herstart.

De bridge zet een nieuwe provider nooit stilzwijgend op een oude pollen-ID. Een automatische één-op-éénmigratie zou verschillende eenheden, classificaties en gegevensbronnen ten onrechte als dezelfde meetreeks behandelen.
