# Foutzoeken

## Geen uitgaande R-berichten

Controleer of de OTGW in gatewaymodus staat en de lege thermostaatzijde
daadwerkelijk elektrisch als leeg herkent. Een bevestiging van `GW=1` alleen
is daarvoor geen bewijs. Controleer de voeding aan de hand van de documentatie
van de exacte hardware-uitvoering.

In onze opstelling was te lage voeding de doorslaggevende oorzaak.

## Wel R-berichten, geen B-antwoorden

Controleer de aansluiting: de Boiler/CV-kant van de OTGW hoort op de
OpenTherm-thermostaatingang van de Weheat-binnenunit. Controleer ook de
gekozen regelmethode. Een correcte PIC-firmwareversie bewijst nog geen
werkende verbinding met het toestel.

## Weheat meldt geen thermostaat

Zorg dat de software al actief is voordat je in de Weheat-app naar OpenTherm
omschakelt. Controleer seriële bevestigingen én daadwerkelijke busantwoorden.
De gemeten kamerwaarde, kamerinstelling en het CV-waterdoel zijn afzonderlijke
berichten.

## AA of opruimen niet bevestigd

Laat slechts één client de seriële TCP-server gebruiken. Controleer of een
andere applicatie automatisch opnieuw verbindt.

Bij een timeout is onbekend of een opdracht is uitgevoerd. Voeg daarom niet
blind opnieuw `AA=16` of `AA=24` toe. Maak de betreffende eigen vermelding
eerst gecontroleerd leeg. De voorbeeldcode doet dit.

`DA: NF` is een bruikbaar antwoord: het bevestigt dat de betreffende
vermelding niet meer aanwezig is. Helemaal geen antwoord bevestigt dat niet.

Een opruimfout wordt niet verborgen. Laat de eigen Weheat-terugvalregeling
beschikbaar en controleer de actuele bedrijfsstatus in de app.

## Kamertemperatuur versus CV-water versus tapwater

- `RT`: gemeten kamerwaarde.
- `BS`: gewenste kamerwaarde in zelfstandig OTGW-bedrijf.
- `CS`: gevraagde temperatuur van het CV-water.
- Een gewenste tapwatertemperatuur van bijvoorbeeld 55 °C hoort niet automatisch
  als `CS` naar een vloerverwarmingsinstallatie te worden gestuurd.

## Kan ik dit naast Home Assistant gebruiken?

Ja, als één proces eigenaar van de OTGW-verbinding is en de gegevens doorgeeft.
Start niet tegelijkertijd deze CLI en een andere client voor dezelfde
seriële TCP-server. De persoonlijke HA-configuratie uit de proefopstelling
is niet in deze repository opgenomen.
