# OTGW → Weheat zonder fysieke thermostaat

Een praktische handleiding en een kleine Python-referentie om een **Weheat-warmtepomp
via een OpenTherm Gateway (OTGW) aan te sturen zonder aangesloten kamerthermostaat**.

Het project benut het bestaande zelfstandige bedrijf van de OTGW-firmware. Software
levert de waarden die normaal van een thermostaat komen. Het voorbeeld gebruikt vaste
testwaarden; een eigen regeling kan later echte sensoren en een berekende
CV-aanvoertemperatuur leveren.

## Opstelling

```mermaid
flowchart LR
    S["Software: kamerwaarden en CV-waterdoel"] <-->|"TCP, één client"| G["OTGW"]
    T["Thermostaataansluiting: leeg"] --- G
    G <-->|"Boilerzijde naar thermostaat-OT-ingang"| W["Weheat-binnenunit"]
```

De OTGW-aansluiting met de naam **Boiler/CV** gaat naar de **OpenTherm-thermostaatingang**
van de Weheat-binnenunit. De OTGW-thermostaataansluiting blijft leeg.
De afzonderlijke OpenTherm-aansluiting van Weheat voor een eventuele gasketel is een
andere aansluiting.

## Wat is in de praktijk getest?

- Weheat Blackbird P60 met vloerverwarming.
- Klassieke PIC-OTGW met PIC-firmware **6.8**.
- ESP Easy R147 als seriële TCP-server, 9600 baud, 8N1, poort 6638.
- Lege thermostaataansluiting en gatewaymodus `GW=1`.
- Weheat herkende de aangeboden thermostaatwaarden.
- Na omschakeling naar OpenTherm nam Weheat het softwarematige CV-waterdoel over.
- Herhaalde commandoreeksen en het opruimen zijn fysiek bevestigd.

Andere modellen en hardware-uitvoeringen zijn niet met dit project getest.
Zie [validatie en grenzen](docs/validation.md).

## De doorslaggevende ontdekking: voeding en detectie

In de geteste opstelling stond de voeding op ongeveer **18,5 V**.
De OTGW zag de lege thermostaatzijde elektrisch daardoor niet als leeg en begon
geen zelfstandige OpenTherm-berichtenreeks.

Een interne meting gaf ongeveer 112 meeteenheden, terwijl de detectiegrens rond
128 lag. Na het instellen van de voeding op **24 V** lag de meting boven de grens
en verschenen uitgaande `R…`-berichten én antwoorden `B…` van Weheat.

**24 V is een bevinding voor deze hardware-uitvoering.** Gebruik de voorgeschreven
voeding van jouw eigen gateway. Een andere OTGW-uitvoering kan een ander
voedingsontwerp hebben. Verander de interne detectiedrempel niet om een verkeerde
voedingsspanning te maskeren.

## Welke gegevens biedt de software aan?

| Commando | Betekenis | Voorbeeld |
|---|---|---|
| `GW=1` | Gatewaymodus; zelfstandig bedrijf bij een als leeg herkende thermostaatzijde | `GW=1` |
| `BS=19` | Gewenste **kamertemperatuur** | 19 °C |
| `RT=19` | Gemeten kamertemperatuur | 19 °C |
| `AA=16` | Kamerinstelling periodiek in de zelfstandige berichtenreeks opnemen | bericht 16 |
| `AA=24` | Kamertemperatuur periodiek opnemen | bericht 24 |
| `CS=25` | Gevraagde **CV-aanvoertemperatuur** | 25 °C |
| `CH=1` / `CH=0` | Verwarming wel/niet vrijgeven | statusbericht 0 |

**`BS` is hier de kamerinstelling. `CS` is het CV-waterdoel.**
Geen van beide stelt de temperatuur van het tapwatervat in.

Volgens de [Weheat-uitleg over regelingsmethoden](https://support.weheat.nl/s/article/regelingsmethoden-opentherm-aan-uit-stooklijn?language=nl_NL)
volgt Weheat bij OpenTherm de gevraagde watertemperatuur. De kamerwaarden worden
weergegeven, maar vormen op zichzelf geen complete kamerregeling.
Op stooklijn berekent Weheat het waterdoel zelf; bij OpenTherm moet de externe
regelaar dat doel leveren.

## Snel beginnen

Python **3.11 of nieuwer** is nodig. Het voorbeeld gebruikt uitsluitend de
Python-standaardbibliotheek.

1. Zorg dat één proces eigenaar is van de OTGW-verbinding. Stop een andere
   OTMonitor-, Domoticz- of HA-OTGW-client voordat je dit voorbeeld gebruikt.
2. Laat Weheat voor het voorbereiden op stooklijn staan.
3. Start vanuit de repository een begrensde communicatietest:

```sh
python -m otgw_weheat \
  --host otgw.local \
  --room-temperature 19 \
  --room-setpoint 19 \
  --duration 60
```

Vervang `otgw.local` door jouw gatewayadres. Na de melding dat de waarden actief
zijn, kun je in de Weheat-app naar **OpenTherm** omschakelen.

Zonder `--heating` stuurt het voorbeeld `CH=0` en een lage watervraag van
**10 °C**. Dat beschrijft de externe verwarmingsvraag; het schakelt de eigen
vorstbeveiliging of tapwaterfuncties van het toestel niet uit.

Een korte test met een expliciet CV-waterdoel:

```sh
python -m otgw_weheat \
  --host otgw.local \
  --room-temperature 19 \
  --room-setpoint 19 \
  --flow-setpoint 25 \
  --heating \
  --duration 60
```

Kies een waterdoel dat past bij de installatie. De voorbeeldcode begrenst de
verwarmingsvraag op 10–38 °C; dit is een grens van het voorbeeld, geen
algemene productspecificatie van Weheat.

De looptijd begint na de eerste configuratie. Het bevestigen van die
configuratie en het opruimen kunnen extra tijd kosten. `Ctrl+C` probeert
eveneens de tijdelijke instellingen op te ruimen.

## Voortdurende aansturing

De OTGW genereert zelfstandig de OpenTherm-berichtenreeks. Het voorbeeld
ververst de instelwaarden ongeveer iedere **30 seconden**.

Voor een blijvende thermostaat is daarnaast een regelalgoritme nodig dat actuele
kamerwaarden en een passende CV-aanvoertemperatuur aanlevert. De zelflerende
woningregeling uit de oorspronkelijke installatie is geen onderdeel van dit
kleine referentieproject.

De OTGW-firmware laat een `CS`-override verlopen als deze niet tijdig wordt
ververst. Bij een procescrash is bevestigde softwarematige opruiming niet
gegarandeerd; behoud de eigen terugvalregeling van het toestel.

## Betrouwbare communicatie

In de geteste opstelling ontbraken soms seriële commandobevestigingen. De
precieze oorzaak daarvan is niet vastgesteld. De referentiecode bevat:

- Eén gebufferde TCP-verbinding.
- Geserialiseerde opdrachten met een rusttijd.
- Verwerking van antwoorden die over netwerkpakketjes zijn verdeeld.
- Controle op ontvangen bevestigingen.
- Begrensde herhaling van dezelfde instelopdracht bij een ontbrekend antwoord.
- Een nieuwe verbinding na een time-out, zodat een laat antwoord niet voor de
  volgende opdracht wordt aangezien.

Een timeout is **geen** `NF` (“niet gevonden”). `AA` wordt niet blind
herhaald: het kan al zijn uitgevoerd terwijl alleen de bevestiging ontbreekt.
De software maakt eerst de eigen ID-vermelding gecontroleerd leeg en voegt die
dan opnieuw toe.

Dit voorbeeld reserveert de alternatieve ID's **16 en 24** voor zichzelf.
Andere alternatieve ID's worden niet opgeruimd.

## Stoppen en opruimen

Bij normaal stoppen worden `CH=0`, `CS=0`, `BS=0` en `RT=0` aangeboden.
De eigen lijstvermeldingen 16 en 24 worden verwijderd tot een bevestigde `NF`.
Als één opruimactie mislukt, worden de overige acties nog geprobeerd en wordt
de fout zichtbaar gemeld.

## Tapwater / boiler

Het voorbeeld bestuurt het tapwatervat niet en verstuurt geen `SW`- of
`HW`-opdrachten. In de geteste installatie gaf het uitlezen van bericht 56
(tapwatersetpoint) `UNKNOWN_DATAID` terug. Daarmee is tapwaterbesturing via
deze koppeling niet aangetoond. Het bestaande Weheat-tapwaterprogramma blijft
de basis.

## Tests

```sh
python -m unittest discover -s tests -v
```

De tests gebruiken nagebootste antwoorden en een lokale TCP-server. Ze maken
geen verbinding met een echte warmtepomp. GitHub Actions is voorbereid om deze
tests op Python 3.11, 3.12 en 3.13 te draaien.

## Bronnen

- [OTGW: zelfstandig bedrijf](https://otgw.tclcode.com/standalone.html)
- [OTGW: firmware en commando's](https://otgw.tclcode.com/firmware.html)
- [OTGW: achtergrond en thermostaatdetectie](https://otgw.tclcode.com/background.html)
- [OTGW: foutzoeken en voeding](https://otgw.tclcode.com/debugging.html)
- [Weheat: OpenTherm, aan/uit en stooklijn](https://support.weheat.nl/s/article/regelingsmethoden-opentherm-aan-uit-stooklijn?language=nl_NL)

Dit is een onafhankelijk praktijkproject. Een softwarelicentie is nog niet gekozen.
