# Glossary – one word per thing / Glossar – ein Wort pro Sache

All texts (app, DOCS, README, changelog) use these words and no synonyms.
Alle Texte (App, DOCS, README, Changelog) nutzen diese Wörter und keine Synonyme.

| Thing | English | Deutsch | Not / Nicht |
|---|---|---|---|
| Device that Home Assistant lists as a Bluetooth scanner (Shelly, ESP32, Bluetooth proxy) or that sends Bluetooth data to Bifrost – 0.51: a display with Bluetooth is a Bluetooth device, not a gateway | gateway | Gateway | receiver / Empfänger, proxy / Proxy, scanner (only as the name of the HA or Shelly setting "Bluetooth scanner") |
| Motion or presence sensor | motion sensor | Bewegungsmelder (short: Melder) | detector |
| Any Home Assistant entity Bifrost can use | sensor | Sensor | signal / Signal, input, source |
| How well receivers hear a place | reception | Empfang | signal / Signal |
| Bifrost's "house empty confirmed" for the alarm system | release | Freigabe | alarm signal / Alarm-Signal |
| House state: nobody inside | empty | leer | vacant |
| Person or state: not at home | away | weg | absent / abwesend (only in mode names) |
| Person or state: at home | home | daheim | present / zu Hause |
| State Bifrost cannot decide | Unclear | Unklar | unknown / unbekannt |
| Labelling the past (learning) | checked afterwards | nachträglich geprüft | hindsight / Rückblick |
| Playing the day back on the map | replay | Zeitreise | Rückblick |
| Share of right hours | hit rate | Trefferquote | scorecard / Zeugnis |
| Weight of each sensor in the decision | sensor weights | Gewicht der Sensoren | evidence scale / Evidenz-Waage |
| A state that proves away or home, set by a person | sure sign | sicheres Zeichen | proof / Beweis |
| Robot or other thing that triggers motion sensors | noise source | Störquelle | interference |
| Mode helper (home, away, other) | operating mode | Betriebsmodus | mode helper |
| A sensor that only follows Bifrost's own result | follows Bifrost | folgt Bifrost | echo / Echo |
| Measuring Bluetooth per place | measuring points | Messpunkte | calibration / Einmessen, training |
| 0.51: A place on a floor map without a floor (stair hole or open space) | floor opening | Bodenöffnung | void / Deckenloch, cut-out |
| 0.51: The floor opening above a stair | stair hole | Treppenloch | stairwell / Treppenauge |
| 0.51: A floor opening over a lower room (gallery, high room) | open space | Luftraum | void, atrium |
| Something unusual Bifrost reports | event | Ereignis | incident / Vorfall |
| Bifrost asks the owner | question for you | Rückfrage | – |
| Hint how to improve | tip | Tipp | optimisation / Optimierung, suggestion |
| Home Assistant area | area | Bereich | zone (for an area) |
| Room drawn on the house map | room | Raum | – |
| An outside area on the map (terrace, pool, path); never counts as "in the house" | zone | Zone | outside area / Aussenbereich |
| A marked place on the map (sofa, bed) | spot | Platz | zone / Zone (for a spot) |
| The outside walls of the house on the map | outer wall | Aussenwand | hull / Hülle |
| What Bifrost learns as normal | routines | Gewohnheiten | patterns / Muster (only in "Muster im Detail") |
| Technical pages | Experts | Experten | advanced mode |

**Menu (0.38):** Zuhause (Jetzt, Heute) · Karte (Live, Bearbeiten) · Personen (Personen, Wege) · Ortung (Gateways, Messpunkte, Geräte in der Nähe) · Gewohnheiten (Unser Alltag, Abläufe) · Sicherheit (Ereignisse, Rückfragen, Alarmanlage) · Einstellungen (Sensoren, Mitteilungen, Haus & Haustiere, Tipps, Sichern & Sprache) · Experten (Genauigkeit, Lernen, Muster im Detail, Ortung fein, Rohdaten).
English: Home (Now, Today) · Map (Live, Edit) · People (People, Paths) · Locating (Receivers, Measuring points, Devices nearby) · Routines (Our everyday life, Sequences) · Safety (Events, Questions for you, Alarm system) · Settings (Sensors, Messages, House & pets, Tips, Backup & language) · Experts (Accuracy, Learning, Patterns in detail, Locating fine-tuning, Raw data).

## Writing rules (ASD-STE100, simplified)
- One instruction per sentence, at most 20 words.
- A description sentence has at most 25 words.
- Active voice; instructions in the imperative.
- One word means one thing (see the table).
