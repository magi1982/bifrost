# Bifrost

**Local, explainable presence detection for Home Assistant.**
*Is anybody home?* Bifrost combines all the signals your home already has – phones, motion, doors, windows, modes, media, calendars – into one clear answer with a confidence and the reasons behind it.

> ⚠️ **Experimental (v0.10).** Bifrost runs in *shadow mode*: it observes, learns and explains. The only signal it can ever give your alarm is “house empty confirmed” – and only after you switch it on and the balance has been green for 30 days. Bifrost never disarms anything.

[🇬🇧 English](#english) · [🇩🇪 Deutsch](#deutsch)

---

## English

### What Bifrost does
1. **Scans** your Home Assistant: every entity, device and area – including disabled and unavailable ones. Since 0.49 it reads only used and suggested sensors live; new sensors get one snapshot, disabled ones are never read.
2. **Sorts** every entity into one of 15 categories (Motion, Doors & windows, Manual use, People & devices, Network, Media, Climate, Energy, Vehicles & tags, Operating mode: someone home, Operating mode: away, Operating mode: other, Calendar, Security, Access). You only decide **on/off**, the **category** and, for phones and calendars, who it **belongs to**. There are no roles to set: Bifrost derives by itself how a signal counts – from the category, the name and what it learned (for example which door is really an entrance). A switched-off signal is simply not used.

3. **Decides**: Home · Asleep · Leaving · Away · Arriving · Unknown – with a confidence (0–100 %) and plain-language reasons.
4. **Publishes** the result as entities you can use anywhere:

   | Entity | Content |
   |---|---|
   | `sensor.bifrost_home_status` | home / asleep / leaving / away / arriving / unclear |
   | `binary_sensor.bifrost_house_empty` | `on` when the house is empty |
   | `sensor.bifrost_confidence` | confidence in % |
   | `sensor.bifrost_reason` | main reason (all reasons as attribute) |
   | `sensor.bifrost_data_health` | share of selected signals that are available |
   | `sensor.bifrost_expected_return` | typical return time on this weekday (learned) |
   | `binary_sensor.bifrost_anomaly` | `on` when there is activity while every tracked phone is away |
   | `binary_sensor.bifrost_guest_mode` | Bifrost guest mode |
   | `sensor.bifrost_person_*` | home / away per person |

5. **Learns** how reliable every sensor is. A sensor that keeps firing while the house is confirmed empty (a pet, a robot, a draft) stops counting as activity.

### How Bifrost thinks (since 0.4)
Bifrost listens live to every used sensor (exact time and order, short door openings included) and works in three parts:

| Part | Question | What it does |
|---|---|---|
| **Pattern recognition** | *What is normal here?* | Learns by itself, for any house: **Blocks** (which sensors are neighbours, which are inside or outside, which doors are entrances and from which side they are opened), **People** (who comes home how – phone, NFC code, Bluetooth key) and **Routines** (recurring chains like *garage door → cloakroom → phone home*, with AND / OR / optional steps, companions, weekdays, times and calendar words). Anything that does not fit lands in **Deviations**. |
| **Guard** | *May the house be empty?* | Fixed safety rules: after an entry the house stays “not empty” for 15 minutes; “empty” needs every person away, no unknown people inside, the last one out detected and healthy data. A door opened from outside while everybody is away or asleep, with no explanation, is a **suspicious entry**. |
| **Result** | *What does Home Assistant get?* | The decision, the reasons and the entities below. |

**Learning from hindsight (since 0.8).** Bifrost never learns from its own live decision. Every few hours it looks back: a quiet stretch between a confirmed exit and an entry was *certainly empty*; activity inside – or a quiet stretch after which activity resumes without anybody coming in – was *certainly home*; the rest is *unclear* and not used. From this it learns an **evidence scale** – one weight per signal – and shows a **percentage for every state** (Home, Asleep, Away). The scale can only make Bifrost more careful. `tools/backtest.py` runs the same hindsight over a copy of your database and shows how often Bifrost said “empty” while somebody was inside.

**People live only in Bifrost** – no Home Assistant users are needed. The People tab holds only names, the kind (household or regular visitor) and “may be home alone”. Everything technical is assigned in **Setup**, right at the entity: phones, trackers and calendars get a “Belongs to” dropdown (calendars can belong to the whole household); entities in the category **Access** (keypad, NFC, fingerprint, “last user”) and smart locks list the users they reported, which you assign to a person, mark as household code or ignore – unassigned unlocks still count as “someone authorised”. iPhone Bluetooth keys (IRK) live in Home Assistant (**Private BLE Device**); Bifrost reads the trackers – see the Bluetooth help card in Setup. From the assigned sources Bifrost works out how **visible** each person is (well / partly / invisible, using the HA standard `source_type`). Children without phones are welcome: they count as home until facts say otherwise, and entries Bifrost cannot explain count as “unknown – at least N”.

**Questions instead of guessing.** When Bifrost is unsure it asks – at most 3 questions and 5 suggestions a day, safety first. You answer *Yes / No / Maybe / Don't know* and can name the reason (“animals”, “cleaner”). Answers become known exceptions; “don't know” is asked again later.

**Who switched it?** Bifrost reads the Home Assistant context of every change. A light switched by an automation – or by a timer it learned, e.g. one in Loxone – is not a person. Humidity jumps, CO₂ rises and power spikes count as events too.

**Language.** German or English, set in Setup. On first start Bifrost uses the Home Assistant language.

**Balance.** Bifrost keeps score: wrong “empty”, detected empty time, suspicions and false alarms. The `alarm_signal` option only takes effect once the release gate is green (30 days in shadow mode, 20 detected departures, 0 wrong “empty”, data health ≥ 90 %, at least one person in the household).

New entities: `binary_sensor.bifrost_suspicious_entry`, `binary_sensor.bifrost_empty_confirmed` (only with `alarm_signal`), `sensor.bifrost_open_questions`, `sensor.bifrost_unknown_people`, `sensor.bifrost_person_<id>`.

### New in 0.36
- Corner sofa, pergola with louvred roof and side blinds, values at pool and jacuzzi (cover, pH, redox, temperature).

### New in 0.35
- Every light and device can be placed (also without an area); windows open like doors; stairs round a corner; a glow per lamp; your own map colours; only placed or moving Bluetooth devices on the map; the dashboard card shows values under the room name and one scale on all floors.

### New in 0.34
- Map symbols stay the same size on every screen; the editor's right pane shows the selected object; windows change only their width.

### New in 0.33
- No more "asleep" while somebody is up; a short way out through the same door or window is no alarm.
- Rate incidents (also by push); Bifrost learns named patterns. Inside / outside / transition come from the house map.

### New in 0.32
- One 3D house: floor heights, a position suggestion (stairs on stairs), the floor below shines through in the editor, a 3D view of all floors.
- Locating as a probability map, inside and in the garden; motion sensors with their coverage help; a minimap shows where a new gateway helps most.
- Showers from hot water and bathroom humidity count as "someone is home".
- Old Loxone/HA restarts are found afterwards: no more false "unavailable" hints per sensor.

### New in 0.31
- Plan editor: all tools in groups, handles on every side, guide lines, a context menu, a saved draft, a 3D preview.
- Card: pool and jacuzzi with water and temperature, the car on its parking space, a visitor sign, room warnings, a light switch in the popup.

### New in 0.30
- Holiday mode with a visitor: entries are visits; when the visitor has left and the house is quiet for 10 min, it is empty again (push, `binary_sensor.bifrost_visit`).

### New in 0.29
- Fresh air from CO₂/eCO₂, windows left open, "switch off for a test" with the reason, all pet settings in one card.
- Editor: search, hide anything, bedside lamp, spots, furniture with a device, keyboard and zoom. Card: night, weather, blinds, moon, doorbell, flickering TV.

### New in 0.28.1
- Restarts of a source (Loxone, HA) are one outage: no false access, no sensor warnings, the decision is held and never "empty".
- Sensor check in Setup (help, category, harm) and the doorbell as "a visitor at the door".

### New in 0.28
- Plan editor like a configurator: tools on top, context on the right, drag and drop from "Not placed yet" – nothing is placed by itself any more.
- Lamps (4 kinds), LED strips (ceiling, wall, floor) and furniture on the map; lamps and strips glow in their real colour; hide lights you do not want.
- Open a wall with one tap. Dashboard card: names on far walls in one colour and size, one value plate per room.

### New in 0.27.4
- The app finds the Bifrost Bridge again by itself after an HA restart (tries again every 5–60 s); maps, Bluetooth and entities come back at once.
- MQTT is gone once the bridge carries the entities. New: status banner and `binary_sensor.bifrost_bridge_connected`.

### New in 0.27.1
- Windows are safety only: a window that opens while nobody is home is an incident. "Shell" holds through a short wake-up at night.
- Mode "away" by a person is a strong hint; your door answers count; "arriving soon" from typical times.
- Entities through the Bifrost Bridge (MQTT only as a fallback in this release); pattern entities keep their key and are removed when switched off.

### New in 0.27
- **Dashboard card** (needs the Bifrost Bridge 0.27): add a card with this YAML. Change the look with the gear in the card.
  ```yaml
  type: custom:bifrost-floor-card
  floor: Ground floor        # the HA floor name
  style: aurora              # aurora, glas, modell, stockwerke or rueckblick
  color: auto                # auto, light or dark
  rotate: 0                  # 0 or 90
  hide: []                   # e.g. [grid, devices]
  protection: alarm_control_panel.home   # optional; default: the alarm entity from Setup
  ```
  The card reads lights, motion, windows, doors, covers, media, climate, power and alarm sensors from HA by area. Bifrost sends only the map and the dots of people and Bluetooth devices. The card shows no floor plan picture.
- **Tablet**: the House tab uses the full width; one floor per row; switches "Grid", "Floors side by side" and "Full screen".
- **Editor**: grid 10/25/50 cm or free, magnet 15 cm, arrow keys 1 cm (Shift 10 cm), "close small gaps", door type, floor position, open walls.
- **Width per door and window**: select a single item in the plan editor. Enter the width in cm or drag the handles at both ends. All maps and the dashboard card draw it at that width.
- **Blinds on their window**: pick the blind in the window's settings. A blind with the same name as the window contact is linked by itself.
- **Devices appear in their room** when they have an HA area. Drag them to the exact place and save.
- **Dashboard card zoom**: + / −, pinch, Ctrl + wheel, fit. Option `zoom:` sets the start value.
- **Only lights that are on**: switch in the card settings (Content → Lights) or option `lights: on_only`.
- **Room names** are written on the wall (Modell, Stockwerke) or on the floor (Aurora, Glas, Rückblick, app live map).

### New in 0.26.2
- Red **"Blocks Bifrost"** suggestions with the room, the numbers and the effect, then "Improve".
- People without a device never block "away"; **"probably away"** from the learned signals until the release gate is passed.
- Pets per floor; modes count only when a person switched them; learning never stops on all-day calendar entries.

### New in 0.26
- **Scorecard** (Status): what Bifrost said in the last 24 h next to what hindsight knows for sure. Also `sensor.bifrost_score_24h`.
- **Asleep** without a sleep switch: night window + 30 min without motion inside, with people home.
- **Since when** (Status): the state shows since when it holds and the last changes with their reason.
- **Bluetooth trackers** (Setup → Signals): judged by "last seen", not by their state. Set the timeout per tracker and mark foreign devices.
- **Numbers** (Setup → Signals): Bifrost learns the normal of every number and finds "in use". The live switch is off by default.
- **Alarm system** (Setup → Signals): `sensor.bifrost_alarm_recommendation` (off / shell / armed) for your alarm system; pick the entities with the real state and "switched by". Only a person's change is proof. Bifrost never disarms.
- **Signals list**: one line per signal says how Bifrost uses it.

### Tabs
| Tab | What you see |
|---|---|
| **Status** | Current result with a percentage for Home, Asleep and Away, reasons, “That's wrong”, “May the house be empty?” checklist, people, suspicious entry, guest mode, last 24 hours |
| **People** | Names, kind, “may be home alone” and how visible each person is from their sources; unknown people inside |
| **House** | Rooms per floor on a grid over your own floor plan, coloured by what happens, people in their room; live signals, last path, gaps. *Technical* adds entity ids, origin, learned connections and entrances |
| **Patterns** | Learning progress; Blocks · People · Routines as chains with lines (OR / AND / companions, sub-patterns open inline, Simple / Technical); switch a pattern on as an entity; detectors (baseline per signal, paths between areas); calendar words |
| **Incidents** | What did not fit, bundled into chains (approach → access → inside → identity) with a score; questions and suggestions – Yes / No / Maybe / Don't know |
| **Balance** | Key figures, hindsight, “are the percentages right?” and the release gate for the alarm signal |
| **Setup** | Language, “What Bifrost sees in your home”, value per signal (valuable / brings nothing / slow) with filters, guide, optimisations, Bluetooth help, filters, scanner and configurator for all entities incl. “Belongs to” and reported users |

### Installation
1. In Home Assistant open **Settings → Apps → App store → ⋮ → Repositories**.
2. Add `https://github.com/magi1982/bifrost`.
3. Install **Bifrost**, start it and open it from the sidebar.
4. Go to **Setup** and look at the suggestions. Switch on what Bifrost may use, correct wrong guesses. That's it.

#### Bifrost Bridge
Bluetooth needs the **Bifrost Bridge** integration from the same repository. Home Assistant gives an app only the values of the strongest gateway; the bridge gives Bifrost the values of all gateways.
1. Open **HACS → ⋮ → Custom repositories**, add `https://github.com/magi1982/bifrost`, type **Integration**.
2. Install **Bifrost Bridge** and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration → Bifrost Bridge**.

The bridge reads Bluetooth only, carries Bifrost's own entities and sends nothing out of Home Assistant.

### Options
| Option | Default | Description |
|---|---|---|
| `update_interval` | 30 s | How often Bifrost re-evaluates |
| `phone_away_minutes` | 10 | How long all phones must be away before "Away" |
| `no_motion_minutes` | 15 | How long without activity before "Away" |
| `shadow_mode` | on | Only observe – never trigger anything |
| `publish_entities` | on | Create the `bifrost_*` entities |
| `learn_calendars` | on | Learn which calendar entries mean nobody is home (keywords only, titles are never stored) |
| `event_stream` | on | Listen live to sensor changes (exact time and order) |
| `suspicious_entry_level` | 2 | 0 = off, 1 = report in the app, 2 = also turn on `binary_sensor.bifrost_suspicious_entry` |
| `person_entities` | on | One `sensor.bifrost_person_<id>` per person |
| `alarm_signal` | off | Allow `binary_sensor.bifrost_empty_confirmed` once the balance is green. Never disarms. |
| `log_level` | info | Logging detail |

### Privacy & security
Everything stays in your home. No cloud, no telemetry, no dependencies outside the Python standard library. The UI is only reachable through Home Assistant (Ingress), and the app runs with its own AppArmor profile (security rating 8 of 8). See [SECURITY.md](SECURITY.md).

### Roadmap
Backtests on real data and the release gate on real data, then the signal to the alarm system (1.0). Loxone read-only connector for alarm state and NFC users. See [NEXT.md](NEXT.md).

---

## Deutsch

### Was Bifrost macht
1. **Scannt** dein Home Assistant: alle Entitäten, Geräte und Bereiche – auch deaktivierte und nicht verfügbare. Ab 0.49 liest es nur genutzte und vorgeschlagene Sensoren live; neue Sensoren bekommen einen Schnappschuss, deaktivierte liest es nie.
2. **Sortiert** jede Entität in eine von 15 Kategorien (Bewegung, Türen & Fenster, Manuelle Bedienung, Personen & Geräte, Netzwerk, Medien, Klima, Energie, Fahrzeuge & Tags, Betriebsmodus: jemand daheim, Betriebsmodus: abwesend, Betriebsmodus: Sonstige, Kalender, Sicherheit, Zutritt). Du entscheidest nur **ein/aus**, die **Kategorie** und bei Handys und Kalendern, wem sie **gehören**. Rollen gibt es nicht mehr: Bifrost leitet selbst ab, wie ein Signal zählt – aus Kategorie, Name und Gelerntem (z. B. welche Tür wirklich ein Eingang ist). Ein ausgeschaltetes Signal wird einfach nicht genutzt.

3. **Entscheidet**: Home · Asleep · Leaving · Away · Arriving · Unknown – mit Sicherheit in Prozent und verständlichen Gründen.
4. **Stellt das Ergebnis als Entitäten bereit**, die du in eigenen Automationen und Dashboards nutzen kannst (Tabelle oben).
5. **Lernt**, wie zuverlässig jeder Sensor ist. Ein Sensor, der immer wieder auslöst, während das Haus nachweislich leer ist (Haustier, Saugroboter, Durchzug), zählt nicht mehr als Aktivität.

### Wie Bifrost denkt (ab 0.4)
Bifrost hört live auf jeden genutzten Sensor (genaue Uhrzeit und Reihenfolge, auch kurze Türöffnungen) und arbeitet in drei Teilen:

| Teil | Frage | Was er tut |
|---|---|---|
| **Mustererkennung** | *Was ist hier normal?* | Lernt selbst, in jedem Haus: **Bausteine** (welche Sensoren Nachbarn sind, was innen und aussen ist, welche Türen Eingänge sind und von welcher Seite sie geöffnet werden), **Personen** (wer wie heimkommt – Handy, NFC-Code, Bluetooth-Schlüssel) und **Abläufe** (wiederkehrende Ketten wie *Garagentor → Garderobe → Handy daheim*, mit UND / ODER / optionalen Schritten, Begleitern, Wochentagen, Uhrzeiten und Kalenderwörtern). Was nicht passt, landet in **Abweichungen**. |
| **Wächter** | *Darf das Haus leer sein?* | Feste Sicherheitsregeln: Nach einem Eintritt bleibt das Haus 15 Minuten „nicht leer“; „leer“ braucht alle Personen weg, keine Unbekannten im Haus, erkannten letzten Rausgehenden und gesunde Daten. Eine Tür, die von aussen geöffnet wird, während alle weg sind oder schlafen, ohne Erklärung, ist ein **verdächtiger Eintritt**. |
| **Ergebnis** | *Was bekommt Home Assistant?* | Die Entscheidung, die Gründe und die Entitäten unten. |

**Lernen aus dem Rückblick (ab 0.8).** Bifrost lernt nie aus der eigenen Live-Entscheidung. Alle paar Stunden schaut es zurück: Ruhe zwischen bestätigtem Austritt und Eintritt war *sicher leer*; Aktivität drinnen – oder Ruhe, nach der es drinnen weitergeht, ohne dass jemand hereinkam – war *sicher daheim*; der Rest ist *unklar* und wird nicht genutzt. Daraus lernt es eine **Evidenz-Waage** – ein Gewicht pro Signal – und zeigt **Prozente pro Zustand** (Daheim, Schläft, Weg). Die Waage kann Bifrost nur vorsichtiger machen. `tools/backtest.py` wendet den Rückblick auf eine Kopie deiner Datenbank an und zeigt, wie oft Bifrost „leer“ sagte, obwohl jemand drinnen war.

**Personen gibt es nur in Bifrost** – Benutzer in Home Assistant braucht es nicht. Im Tab Personen stehen nur Namen, die Art (Haushalt oder regelmässiger Besuch) und „darf allein daheim sein“. Alles Technische ordnest du im **Setup** direkt bei der Entität zu: Handys, Tracker und Kalender bekommen ein Dropdown „Gehört zu“ (Kalender auch „ganze Familie“); Entitäten der Kategorie **Zutritt** (Code, NFC, Fingerabdruck, „letzter Benutzer“) und smarte Schlösser zeigen die gemeldeten Benutzer, die du einer Person zuordnest, als Familien-Code markierst oder ignorierst – nicht zugeordnetes Aufschliessen zählt trotzdem als „jemand mit Berechtigung“. Bluetooth-Schlüssel (IRK) von iPhones gehören in Home Assistant (**Private BLE Device**); Bifrost liest die Tracker – siehe die Bluetooth-Hilfe im Setup. Aus den zugeordneten Quellen leitet Bifrost ab, wie **sichtbar** eine Person ist (gut / mittel / unsichtbar, anhand des HA-Standards `source_type`). Kinder ohne Handy gehören dazu: Sie gelten als daheim, bis Fakten dagegen sprechen, und Eintritte, die Bifrost nicht erklären kann, zählen als „Unbekannte – mindestens N“.

**Fragen statt raten.** Wenn Bifrost unsicher ist, fragt es – höchstens 3 Fragen und 5 Vorschläge am Tag, Sicherheit zuerst. Du antwortest *Ja / Nein / Vielleicht / Weiss nicht* und kannst den Grund benennen („Ratten“, „Putzfrau“). Antworten werden zu bekannten Ausnahmen; „Weiss nicht“ wird später nochmals gefragt.

**Wer hat geschaltet?** Bifrost liest bei jeder Änderung den Home-Assistant-Context. Ein Licht, das eine Automation geschaltet hat – oder eine gelernte Zeitschaltung, z. B. in Loxone – ist keine Person. Feuchte-Sprünge, steigendes CO₂ und Strom-Spitzen zählen ebenfalls als Ereignisse.

**Sprache.** Deutsch oder Englisch, einstellbar im Setup. Beim ersten Start übernimmt Bifrost die Sprache von Home Assistant.

**Bilanz.** Bifrost führt Buch: falsches „leer“, erkannte leere Zeit, Verdachte und Fehlalarme. Die Option `alarm_signal` wirkt erst, wenn die Freigabe grün ist (30 Tage Schattenmodus, 20 erkannte Abfahrten, 0 falsches „leer“, Datengesundheit ≥ 90 %, mindestens eine Person im Haushalt).

Neue Entitäten: `binary_sensor.bifrost_suspicious_entry`, `binary_sensor.bifrost_empty_confirmed` (nur mit `alarm_signal`), `sensor.bifrost_open_questions`, `sensor.bifrost_unknown_people`, `sensor.bifrost_person_<id>`.

### Neu in 0.36
- Ecksofa, Pergola mit Lamellendach und Seitenstoren, Werte an Pool und Jacuzzi (Abdeckung, pH, Redox, Temperatur).

### Neu in 0.35
- Jedes Licht und Gerät lässt sich platzieren (auch ohne Bereich); Fenster öffnen wie Türen; Treppen um die Ecke; ein Lichtschein pro Leuchte; eigene Kartenfarben; nur platzierte oder wandernde Bluetooth-Geräte auf der Karte; die Dashboard-Karte zeigt Werte unter dem Raumnamen und einen Massstab für alle Stockwerke.

### Neu in 0.34
- Die Kartensymbole bleiben auf jedem Bildschirm gleich gross; das rechte Fenster im Editor zeigt das ausgewählte Objekt; Fenster ändern nur ihre Breite.

### Neu in 0.33
- Kein „schläft“ mehr, wenn jemand wach ist; ein kurzer Ausgang durch dieselbe Tür oder dasselbe Fenster ist kein Alarm.
- Vorfälle bewerten (auch per Push); Bifrost lernt benannte Muster. Innen / aussen / Übergang kommen aus der Hauskarte.

### Neu in 0.32
- Ein 3D-Haus: Höhe pro Stockwerk, ein Vorschlag für die Lage (Treppe über Treppe), das Stockwerk darunter scheint im Editor durch, eine 3D-Ansicht aller Stockwerke.
- Ortung als Wahrscheinlichkeitskarte, innen und im Garten; Bewegungsmelder mit Erfassungsbereich helfen; eine Minimap zeigt, wo ein neues Gateway am meisten bringt.
- Duschen aus Warmwasser und Bad-Feuchte zählen als „jemand ist daheim“.
- Alte Loxone-/HA-Neustarts werden nachträglich erkannt: keine falschen „nicht verfügbar“-Hinweise pro Sensor mehr.

### Neu in 0.31
- Plan-Editor: alle Werkzeuge in Gruppen, Griffe an allen Seiten, Hilfslinien, ein Kontextmenü, ein gespeicherter Entwurf, eine 3D-Vorschau.
- Karte: Pool und Whirlpool mit Wasser und Temperatur, das Auto auf seinem Parkplatz, ein Besuchs-Zeichen, Raum-Warnungen, ein Lichtschalter im Popup.

### Neu in 0.30
- Ferien-Modus mit Besuch: Eintritte sind Besuche; ist der Besuch weg und das Haus 10 Min. ruhig, ist es wieder leer (Push, `binary_sensor.bifrost_visit`).

### Neu in 0.29
- Frische Luft aus CO₂/eCO₂, offen gelassene Fenster, „testweise ausschalten“ mit Grund, alle Haustier-Einstellungen in einer Kachel.
- Editor: Suche, alles ausblenden, Nachttischleuchte, Spots, Möbel mit Gerät, Tastatur und Zoom. Karte: Nacht, Wetter, Rollläden, Mond, Klingel, flimmernder Fernseher.

### Neu in 0.28.1
- Neustarts einer Quelle (Loxone, HA) sind ein Ausfall: kein falscher Zutritt, keine Sensor-Warnungen, die Entscheidung bleibt und ist nie „leer“.
- Sensor-Prüfung im Setup (Nutzen, Kategorie, Schaden) und die Klingel als „Besuch an der Tür“.

### Neu in 0.28
- Plan-Editor wie ein Konfigurator: Werkzeuge oben, Kontext rechts, Drag-and-drop aus „Nicht platziert“ – nichts wird mehr von selbst platziert.
- Lampen (4 Arten), LED-Streifen (Decke, Wand, Boden) und Möbel auf der Karte; Lampen und Streifen leuchten in ihrer echten Farbe; ungewollte Lichter ausblenden.
- Wand mit einem Tippen öffnen. Dashboard-Karte: Namen an hinteren Wänden in einer Farbe und Grösse, ein Werte-Schild pro Raum.

### Neu in 0.27.4
- Die App findet die Bifrost Bridge nach einem HA-Neustart von selbst wieder (neuer Versuch alle 5–60 s); Karten, Bluetooth und Entitäten kommen sofort zurück.
- MQTT fällt weg, sobald die Bridge die Entitäten trägt. Neu: Status-Banner und `binary_sensor.bifrost_bridge_connected`.

### Neu in 0.27.1
- Fenster sind nur Sicherheit: Öffnet sich ein Fenster, während niemand daheim ist, ist das ein Vorfall. Die „Hülle“ hält bei einem kurzen Aufwachen in der Nacht.
- Modus „Abwesend“ durch eine Person ist ein starker Hinweis; deine Türantworten zählen; „kommt bald heim“ aus typischen Zeiten.
- Entitäten über die Bifrost Bridge (MQTT nur noch als Reserve in dieser Version); Muster-Entitäten behalten ihre Kennung und verschwinden beim Ausschalten.

### Neu in 0.27
- **Dashboard-Karte** (braucht die Bifrost Bridge 0.27): Füge eine Karte mit diesem YAML hinzu. Ändere das Aussehen mit dem Zahnrad in der Karte.
  ```yaml
  type: custom:bifrost-floor-card
  floor: Erdgeschoss         # der Name des HA-Stockwerks
  style: aurora              # aurora, glas, modell, stockwerke oder rueckblick
  color: auto                # auto, light oder dark
  rotate: 0                  # 0 oder 90
  hide: []                   # z. B. [grid, devices]
  protection: alarm_control_panel.haus   # optional; sonst die Alarm-Entität aus Einstellungen
  ```
  Die Karte liest Licht, Bewegung, Fenster, Türen, Rollläden, Medien, Klima, Strom und Alarm-Sensoren pro Bereich aus HA. Bifrost sendet nur die Karte und die Punkte von Personen und Bluetooth-Geräten. Die Karte zeigt kein Grundriss-Bild.
- **Tablet**: Der Tab Haus nutzt die volle Breite; ein Stockwerk pro Zeile; Schalter „Raster“, „Stockwerke nebeneinander“ und „Vollbild“.
- **Editor**: Raster 10/25/50 cm oder frei, Magnet 15 cm, Pfeiltasten 1 cm (Umschalt 10 cm), „Kleine Lücken schliessen“, Öffnungsart der Tür, Lage der Stockwerke, offene Wände.
- **Breite pro Tür und Fenster**: Wähle ein einzelnes Element im Plan-Editor aus. Gib die Breite in cm ein oder zieh die Griffe an beiden Enden. Alle Karten und die Dashboard-Karte zeichnen es in dieser Breite.
- **Rollläden am Fenster**: Wähle den Rollladen in den Einstellungen des Fensters. Ein Rollladen mit dem gleichen Namen wie der Fensterkontakt wird selbst verbunden.
- **Geräte stehen in ihrem Raum**, wenn sie einen HA-Bereich haben. Zieh sie an die genaue Stelle und speichere.
- **Zoom in der Dashboard-Karte**: + / −, zwei Finger, Strg + Mausrad, Einpassen. Die Option `zoom:` setzt den Startwert.
- **Nur eingeschaltete Lichter**: Schalter in den Karten-Einstellungen (Inhalt → Licht) oder Option `lights: on_only`.
- **Raumnamen** stehen an der Wand (Modell, Stockwerke) oder auf dem Boden (Aurora, Glas, Rückblick, Live-Karte der App).

### Neu in 0.26.2
- Rote Vorschläge **„Blockiert Bifrost“** mit Raum, Zahlen und Wirkung, danach „Verbessern“.
- Personen ohne Gerät blockieren „weg“ nie; **„wahrscheinlich weg“** aus den gelernten Signalen, bis die Freigabe bestanden ist.
- Haustiere pro Stockwerk; Modi zählen nur, wenn eine Person sie schaltet; das Lernen stoppt nie mehr bei ganztägigen Kalenderterminen.

### Neu in 0.26
- **Zeugnis** (Status): was Bifrost in den letzten 24 h gesagt hat, neben dem, was der Rückblick sicher weiss. Auch als `sensor.bifrost_score_24h`.
- **Schläft** ohne Schlaf-Schalter: Nachtzeit + 30 Min. ohne Bewegung im Haus, Personen daheim.
- **Seit wann** (Status): der Zustand zeigt, seit wann er gilt, und die letzten Wechsel mit Grund.
- **Bluetooth-Tracker** (Setup → Signale): nach „zuletzt gesehen“ bewertet, nicht nach ihrem Zustand. Timeout pro Tracker einstellen, fremde Geräte markieren.
- **Zahlen** (Setup → Signale): Bifrost lernt das Normal jeder Zahl und erkennt „in Gebrauch“. Der Live-Schalter ist am Anfang aus.
- **Alarmanlage** (Setup → Signale): `sensor.bifrost_alarm_recommendation` (off / shell / armed) für deine Alarmanlage; wähle die Entitäten mit dem echten Zustand und „geschaltet von“. Nur eine Schaltung durch eine Person ist ein Beweis. Bifrost schaltet nie aus.
- **Signal-Liste**: eine Zeile pro Signal sagt, wie Bifrost es nutzt.

### Tabs
| Tab | Was du siehst |
|---|---|
| **Status** | Aktuelles Ergebnis mit Prozent für Daheim, Schläft und Weg, Gründe, „Stimmt nicht“, Checkliste „Darf das Haus leer sein?“, Personen, verdächtiger Eintritt, Gästemodus, letzte 24 Stunden |
| **Personen** | Namen, Art, „darf allein daheim sein“ und wie sichtbar jede Person durch ihre Quellen ist; Unbekannte im Haus |
| **Haus** | Räume pro Stockwerk auf einem Raster über deinem eigenen Grundriss, eingefärbt nach dem, was passiert, Personen in ihrem Raum; Live-Signale, letzter Weg, Lücken. *Technisch* zeigt zusätzlich Entitäts-IDs, Herkunft, gelernte Verbindungen und Eingänge |
| **Mustererkennung** | Lernfortschritt; Bausteine · Personen · Abläufe als Ketten mit Linien (ODER / UND / Begleiter, Unter-Muster klappen auf, Einfach / Technisch); Muster als Entität einschalten; Detektoren (Grundlinie pro Signal, Wege zwischen Bereichen); Kalenderwörter |
| **Vorfälle** | Was nicht passte, gebündelt zu Ketten (Annäherung → Zugang → drinnen → Identität) mit Score; Fragen und Vorschläge – Ja / Nein / Vielleicht / Weiss nicht |
| **Bilanz** | Kennzahlen, Rückblick, „Stimmen die Prozente?“ und die Freigabe für das Alarm-Signal |
| **Setup** | Sprache, „Was Bifrost bei dir sieht“, Wert pro Signal (wertvoll / bringt nichts / träge) mit Filtern, Anleitung, Optimierungen, Bluetooth-Hilfe, Filter, Scanner und Konfigurator für alle Entitäten inkl. „Gehört zu“ und gemeldeter Benutzer |

### Installation
1. In Home Assistant **Einstellungen → Apps → App Store → ⋮ → Repositories** öffnen.
2. `https://github.com/magi1982/bifrost` hinzufügen.
3. **Bifrost** installieren, starten und über die Seitenleiste öffnen.
4. Im Tab **Setup** die Vorschläge prüfen, freigeben oder korrigieren. Fertig.

#### Bifrost Bridge
Bluetooth braucht die Integration **Bifrost Bridge** aus demselben Repository. Home Assistant gibt einer App nur die Werte des stärksten Gateways; die Bridge gibt Bifrost die Werte aller Gateways.
1. Öffne **HACS → ⋮ → Benutzerdefinierte Repositories**, füge `https://github.com/magi1982/bifrost` hinzu, Typ **Integration**.
2. Installiere **Bifrost Bridge** und starte Home Assistant neu.
3. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Bifrost Bridge**.

Die Bridge liest Bluetooth nur, trägt die Entitäten von Bifrost und sendet nichts aus Home Assistant hinaus.

### Optionen
| Option | Standard | Beschreibung |
|---|---|---|
| `update_interval` | 30 s | Wie oft Bifrost neu bewertet |
| `phone_away_minutes` | 10 | So lange müssen alle Handys weg sein, bevor „Away“ gilt |
| `no_motion_minutes` | 15 | So lange ohne Aktivität, bevor „Away“ gilt |
| `shadow_mode` | an | Nur beobachten – nie etwas auslösen |
| `publish_entities` | an | Die `bifrost_*`-Entitäten anlegen |
| `learn_calendars` | an | Lernen, welche Kalendereinträge bedeuten, dass niemand da ist (nur Stichwörter, Titel werden nie gespeichert) |
| `event_stream` | an | Live auf Sensoränderungen hören (genaue Zeit und Reihenfolge) |
| `suspicious_entry_level` | 2 | 0 = aus, 1 = in der App melden, 2 = zusätzlich `binary_sensor.bifrost_suspicious_entry` einschalten |
| `person_entities` | an | Ein `sensor.bifrost_person_<id>` pro Person |
| `alarm_signal` | aus | `binary_sensor.bifrost_empty_confirmed` erlauben, sobald die Bilanz grün ist. Schaltet nie unscharf. |
| `log_level` | info | Detailgrad der Protokolle |

### Datenschutz & Sicherheit
Alles bleibt zu Hause. Keine Cloud, keine Telemetrie, keine Fremdbibliotheken. Die Oberfläche ist nur über Home Assistant erreichbar (Ingress), und die App läuft mit eigenem AppArmor-Profil (Sicherheitsbewertung 8 von 8). Bifrost schaltet eine Alarmanlage **nie** unscharf. Details in [SECURITY.md](SECURITY.md).

### Ausblick
Backtests und Freigabe auf echten Daten, dann das Signal an die Alarmanlage (1.0). Loxone-Anbindung (nur lesen) für Alarmzustand und NFC-Benutzer. Siehe [NEXT.md](NEXT.md).

---
MIT License

Bundled data / Mitgelieferte Daten: the Bluetooth company list comes from Nordic Semiconductor's [bluetooth-numbers-database](https://github.com/NordicSemiconductor/bluetooth-numbers-database) (BSD-3-Clause, see `bifrost/app/bifrost_app/data/LICENSE.ble_ids.txt`) / die Bluetooth-Herstellerliste stammt aus dieser Datenbank (BSD-3-Clause).
