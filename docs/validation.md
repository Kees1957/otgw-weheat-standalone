# Validatie en grenzen

## Fysiek aangetoond

De werkwijze is in één installatie beproefd: een Weheat Blackbird P60 met
vloerverwarming, klassieke PIC-OTGW met firmware 6.8 en een ESP Easy R147
seriële TCP-server.

De lege thermostaatzijde werd bij ongeveer 18,5 V voeding niet correct herkend.
Na correctie naar de voor deze uitvoering bedoelde 24 V ging de OTGW zelfstandig
zenden en antwoordde Weheat. Weheat herkende de aangeboden thermostaat en volgde
na omschakeling naar OpenTherm de externe CV-watervraag.

De oorspronkelijke implementatie is in Home Assistant gebruikt. Drie herhaalde
communicatiereeksen, bevestigde opruiming en meerdere actieve verversingscycli
zijn gecontroleerd. De hier opgenomen commandolaag is daarvan afgeleid;
de zelfstandige CLI is aanvullend met simulaties getest en is niet afzonderlijk
als volledige CLI op de fysieke installatie getest.

## Wat een bevestiging bewijst

| Waarneming | Betekenis |
|---|---|
| TCP-poort bereikbaar | Netwerkverbinding mogelijk |
| `PR: A=OpenTherm Gateway 6.8` | PIC-firmware antwoordt |
| `BS: 19.00` | OTGW heeft de seriële opdracht bevestigd |
| `R…` | Een uitgaand OpenTherm-verzoek wordt gerapporteerd |
| Geldig `B…`-antwoord | Het aangesloten toestel antwoordt op de bus |
| Weheat-app toont thermostaat en extern waterdoel | Herkenning en praktische overname van de vraag |

Een seriële commando-ACK alleen bewijst nog niet dat Weheat de waarde heeft
ontvangen of voor de regeling gebruikt.

## Niet aangetoond

- Ondersteuning van alle Weheat-modellen of alle gatewayvarianten.
- Een exacte Honeywell-thermostaatemulatie.
- Lokale besturing van het tapwatervat.
- Energiebesparing of optimaal comfort.
- Een algemeen juiste stooklijn voor andere woningen.

De vaste voorbeeldwaarden vormen geen zelflerende thermostaat.
