# Bifrost

Bifrost tells you whether anybody is home – with a confidence and the reasons. It learns your house by itself and never controls your alarm system.

[English](#english) · [Deutsch](#deutsch)

## English

### First steps
1. Start the app and open **Bifrost** in the sidebar. The language follows Home Assistant; change it in **Setup**.
2. **Setup** – Bifrost has already scanned your Home Assistant and switched on the signals it is sure about. Go through **Optimisations** (one suggestion per signal) and the **Suggested** filter; **Why?** shows the reasons, “Which category for what?” explains the categories. Filter by status, category, floor, area, integration or kind, or show only signals without area, without owner or with an optimisation – the filters are remembered.
3. **People** – add everybody who lives here by name, children without phones too. No Home Assistant users are needed.
4. **Setup** – assign phones and calendars with **Belongs to**; give keypad/NFC/“last user” entities the category **Access** and assign the users they report. The card **What Bifrost sees in your home** shows which kinds of signals were found and what they enable.
5. Assign your sensors to **areas** (and areas to **floors**) in Home Assistant – the **House** tab is built from them.
6. Let Bifrost learn for a few days. It runs in **shadow mode** and does not trigger anything.

### Navigation (0.15)
Six areas at the top, each with its sub-tabs as a row of pills below. Bifrost remembers the last sub-tab per area, and every sub-tab has its own address (e.g. `#house/signal`), so a link can open it directly.
- **Overview** – *Now* · *Heimdall* (“May the house be empty?”, guest mode) · *Bifrost* (what Bifrost is processing, learning).
- **House** – *Live map* · *Configuration* · *Signal & calibration* · *Bluetooth* (moved here from Setup) · *What is happening*.
- **People** – *People* · *Movements*.
- **Patterns** – *Everyday life* · *Routines* · *Detectors & calendar*.
- **Safety** – *Incidents* · *Questions* · *Balance*.
- **Settings** (formerly Setup) – *Signals* · *Bifrost entities* · *Notifications* · *Suggestions* · *Language & maintenance*.

The sections below describe the content; their old tab names map to the areas above.

### Tabs
- **Status** – the result with a percentage for Home, Asleep and Away (and how Bifrost calculated it; below 70 % the result is *Unclear*, also in Home Assistant), reasons, “Is Bifrost wrong?” right under the result (one tap: say what is true – Bifrost finds the reason itself, and corrections fade as it learns; *Overview → Bifrost* shows how often it was wrong), “May the house be empty?” checklist, people, suspicious entry, guest mode.
- **People** – everybody in the household with their sources and how visible they are; unknown people inside. *Assign devices* on a person assigns phones, trackers, calendars and Bluetooth devices – the same assignment as in Setup. With *Show all signals* any signal can belong to a person as a hint (a sleep mode, a bed sensor): on = home, off says nothing.
- **House** – the house map in three tabs, all floors at once: **Live** shows who is where (family as a phone with the name) and which rooms are active; **Configuration** shows gateways, sensors, Bluetooth devices, doors and windows – **Edit map** per floor: draw rooms (several rectangles join into one room and are drawn as one shape after saving), *Zone* (terrace, pool, path to the entrance – never counts as inside; a room that exists in Home Assistant, like a terrace, can be ticked *Show as zone on the map* instead), *Hull* (the outline of the house, e.g. with an attached garage – drawn as one line around the outside; gaps up to about 0.7 m between rooms are closed), stairs, doors, windows (they follow the wall; *Turn 45°* turns a selected one), *Place device* for gateways and sensors, *Floor plan* to layer up to four pictures (move, size in % of the floor width, rotation around the centre, opacity). **The editor**: top bar with floor, ↶ ↷, ✕ and *Save*; tool bar at the bottom with *Select*, *Room*, *Door/window*, *Device* and *More*; a setup guide shows what is still missing. *Floor plan → Measure* sizes a picture by one line of known length; *More → Map size* grows or shrinks the map per side (left/top move everything along). *Save* cuts away the empty margin, so only rooms and areas remain up to the edge. *Place devices* puts gateways, motion and presence sensors, buttons, lights and more into the room of their HA area – one button per kind; door and window sensors become contacts on the right wall (windows on outer walls, inner doors towards the neighbour room) with their own symbol (door, garage door, window, opening) that shows *open* on the live map. Selecting a device shows its name, entity, area and state; *Show names* labels all of them, and the list below the editor selects them. *Bifrost's suggestion* only adds missing rooms unless you choose *Replace everything*. Every saved change is a version: *Versions* per floor shows the last 50 (pin to keep), with preview, restore and undo. Settings → Backup & language exports and imports the whole house configuration (with floor plan pictures). All floors are drawn at one scale – 1 m is equally long on every map. Changing a floor's width or depth stretches the drawing along (switch *Stretch the drawing along* off to change only the size); **Signal** shows in colour how well Bifrost can locate, on a grey map. Below: **What is happening** – the last hour as a lane per area – then live signals, the last path, gaps.
- **Patterns** – learning progress, then Blocks · People · Routines. Open a pattern: a chain with lines, OR / AND groups, companions and sub-patterns that open inline; *Simple* or *Technical*. Switch **As an entity in Home Assistant** on to use it in your own automations. Detectors (baseline, paths) and calendar words at the end.
- **Incidents** – what did not fit, bundled into a chain approach → access → inside → identity with a score. Questions and suggestions are answered here (*Yes / No / Maybe / Don't know*, optionally with a name).
- **Balance** – key figures, hindsight, calibration and the release gate. **Setup** – language, what Bifrost sees in your home, guide, optimisations, Bluetooth help, filters and all entities; **Data** at an entity shows its state, attributes and 24 h history from Home Assistant.

### Access system (optional)
Keypad, NFC, fingerprint or smart lock: give the entity that reports who unlocked the category **Access** in Setup (smart locks are read automatically). The reported users appear right under the entity; assign each to a person, mark it as **household code**, ignore it – or leave it unassigned (still counts as “someone authorised”). “Denied” never explains an entry.

### Bluetooth with Shelly (optional)
Bluetooth needs the **Bifrost Bridge** since 0.25 (see below).
Since 0.25.2 every receiver shows once, with its HA device name and area. Bifrost matches a receiver to its HA device by the MAC (Bluetooth MAC = Wi-Fi MAC +2, +0 or +1). A rename in HA reaches Bifrost within about 10 s.
Two gateways at most 0.5 m apart (e.g. two Shellys in one box) count as one place for locating (0.25.3). The map shows "2×".
Shellys with Bluetooth hear phones, but they do not create entities for them – in Home Assistant they are **Bluetooth proxies**. Home Assistant turns what they hear into entities, and Bifrost reads those:
1. In the Shelly integration switch on the **Bluetooth scanner** of each Shelly (passive is enough) and assign every Shelly to an **area**.
2. **iPhone:** add the Home Assistant integration **Private BLE Device** and enter the iPhone's IRK (Identity Resolving Key). It creates a tracker with `source_type: bluetooth_le`. The key stays in Home Assistant – Bifrost no longer stores keys.
3. **Room per person (optional):** the add-on integration **Bermuda** (HACS) reports the nearest area of each device. Bifrost uses it as a room source.
4. **Tags and Android:** the integration **iBeacon Tracker**; Android phones can send as a beacon via the Companion app.
5. In **Setup** assign the new tracker (or Bermuda's area sensor) to the person with **Belongs to**.

How to get an iPhone's IRK: on a Mac paired with the iPhone, search *Keychain Access* for “Bluetooth” and copy the *Remote IRK*; alternatively an ESP32 with ESPresense has an enrolment mode.

### Visibility per person
Bifrost works out by itself how well it can see each person, from the sources assigned in Setup – using the Home Assistant standard `source_type` of a tracker, not the integration's name:
- **Well visible** – a GPS phone, Bluetooth with a room, or a code/NFC user.
- **Partly visible** – only Wi-Fi (`router`) or Bluetooth without a room: “away” counts only after a longer time.
- **Invisible** – no own source (e.g. a child without a phone): counts as home until facts say otherwise. Without people in the household the alarm signal stays blocked.

### New sensors and notifications
New entities are highlighted as **New** in Setup and announced on Status, so none is overlooked. In the Setup card **Notifications** pick your phone (a notify service of the Home Assistant app) – Bifrost then sends a message once for every batch of new sensors. Entities disabled in Home Assistant are hidden; the filter *Disabled in HA* shows them.

Energy, water and air values (power, CO₂, humidity) never count as somebody being there – only their jumps (shower, cooking) help patterns.

### Signal value
Bifrost judges every used signal by itself: **Valuable**, **Helps a little**, **Brings nothing**, **Slow** (stays on for long – typically a summary zone from another system) or **Still learning**. The verdict and its reason stand at the entity in Setup; the filters *Brings nothing* and *Slow* show them all. Bifrost only suggests switching such a signal off – you decide. In the House tab they are archived; **Show archived** brings them back.

### Who switched it?
Bifrost reads the Home Assistant context of every change: by hand, via app or by an automation. A light switched by an automation – or by a timer Bifrost learned (same time on 5 of the last 14 days, e.g. a Loxone timer) – is not a person. Humidity jumps, CO₂ rises, power spikes and running water count as events.

### Safety
After an entry the house stays “not empty” for 15 minutes. “Empty” needs every person away, no unknown people inside, the last one out detected (confirmed from outside or by a phone leaving – quiet alone is no proof), healthy data and Bifrost running for at least 10 minutes. If the safety check itself fails, Bifrost never says “empty”. A door opened from outside while everybody is away or asleep, with no explanation, is a **suspicious entry** (option `suspicious_entry_level`). `binary_sensor.bifrost_empty_confirmed` only turns on with option `alarm_signal` **and** a green balance (30 days, ≥ 20 departures, 0 wrong “empty”, data health ≥ 90 %). Bifrost never disarms anything.

### Learning from hindsight
Bifrost learns only from what is certain afterwards – never from its own live decision: quiet between a confirmed exit and an entry was *certainly empty*; activity inside, or quiet after which activity resumes without anybody coming in (e.g. a child upstairs), was *certainly home*. From this it learns one weight per signal (the **evidence scale**) and shows on **Status** a percentage for Home, Asleep and Away. **Balance** shows the hindsight summary and whether the percentages were right. To test on your own data, copy the database from `/data` and run `python3 tools/backtest.py bifrost.db` – everything stays on your machine.

### Entities
`sensor.bifrost_p_home`, `sensor.bifrost_p_asleep`, `sensor.bifrost_p_away`, `binary_sensor.bifrost_<slug>` (patterns you switched on), `sensor.bifrost_home_status`, `binary_sensor.bifrost_house_empty`, `sensor.bifrost_confidence`, `sensor.bifrost_reason`, `sensor.bifrost_data_health`, `sensor.bifrost_expected_return`, `binary_sensor.bifrost_anomaly`, `binary_sensor.bifrost_guest_mode`, `binary_sensor.bifrost_suspicious_entry`, `binary_sensor.bifrost_empty_confirmed`, `sensor.bifrost_open_questions`, `sensor.bifrost_unknown_people`, `sensor.bifrost_person_<id>`, `sensor.bifrost_score_24h`, `sensor.bifrost_alarm_recommendation`.

Example automation (notification only):
```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.bifrost_suspicious_entry
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "Bifrost: suspicious entry at {{ state_attr('binary_sensor.bifrost_suspicious_entry', 'door') }}"
```

### Tips
- Put motion sensors inside **and** outside next to every entrance – then Bifrost sees the direction.
- Give iPhones a **fixed Wi-Fi address** for your home network (Settings → Wi-Fi → (i) → Private Wi-Fi Address: Fixed).
- Switch robots, pets and outdoor sensors off in Setup if they are not detected automatically.

### Note
Entities created by an app through the REST API disappear after a Home Assistant restart until Bifrost publishes them again (within one update interval).

### Bifrost's entities
The **Bifrost Bridge** (HACS) carries Bifrost's entities under the device **Bifrost**. Before the bridge answers the first time, Bifrost writes them via `/api/states`. Since 0.37 there is no MQTT fallback.
- `binary_sensor.bifrost_empty_confirmed` is never left on by accident: it is written *off* on start, stop and errors; on a crash every Bifrost entity becomes *unavailable*. For an alarm system: arm only while it is **on** (unavailable counts as not empty). In the fallback mode also check the attribute `valid_until`.
- **After the update to 0.12 – check in HA:** Settings → Devices → *Bifrost* shows all entities; old Bifrost states are removed automatically, leftovers are listed in Setup → *Bifrost entities* with a remove button; dashboards that used old entities may need the entity picked again.

### Bifrost Bridge (0.25, needed for Bluetooth)
Home Assistant gives an app only the values of the strongest gateway. The **Bifrost Bridge** integration gives Bifrost the values of all gateways.
1. Open **HACS → ⋮ → Custom repositories**.
2. Add `https://github.com/magi1982/bifrost`, type **Integration**.
3. Install **Bifrost Bridge**.
4. Restart Home Assistant.
5. Open **Settings → Devices & services → Add integration → Bifrost Bridge**.

The bridge reads Bluetooth only. It carries Bifrost's own entities and adds `binary_sensor.bifrost_bridge_connected`. It sends nothing out of Home Assistant. It sends changes every 0.5 s; the option *Send interval* also offers 0.25 s. Without the bridge, Bluetooth locating, calibration and Bluetooth signals are off. Saved calibration points and placements stay stored. Locating → Receivers shows the state and a *Check again* button.

### New in 0.53
- **Glowing devices:** a TV, a projector, a monitor, a wall display, a fireplace and an aquarium glow on the map while they are on. Add them in the map editor under "Furnish" and choose their on entity.

### New in 0.52
- **Light on the map:** spots have a wide, soft cone. Ceiling lamps have a large light bell. LED strips give a soft glow instead of a straight band. A lit strip tints its room a little.
- **Globe floor lamp:** a new kind of lamp. Choose it in the map editor under "Kind of lamp".

### New in 0.51
- **Last 24 hours (Status):** bigger chart. Flags show who came or went, with time and name. One lane per person. Every change shows its time. Names are only for the display.
- **Zones:** outside areas are now called "Zone". They are clearly visible on the map, in the editor and on the card.
- **Dashboard card:** it gets the app language at once. With low walls, doors and windows show at full height. The floor maps are 1.5× bigger and sit in the largest free corner.
- **Floor openings:** a stair cuts a hole into the floor above (a suggestion you can change). The new tool "Floor opening" in editor step 3 draws a stair hole or an open space. 3D shows a real hole with a railing.
- **Gateways:** only a device that Home Assistant lists as a Bluetooth scanner, or that sent Bluetooth data, is a gateway. Other Bluetooth devices (for example a display) are Bluetooth devices.
- **"Why here?":** a button per located person opens a popup. It shows the reception per gateway, silent gateways, the motion sensor that helped and one tip. Display only.

### New in 0.50
- **Map → Live:** one "View" button holds all display options. **Map → Edit** starts with a small preview per floor.
- **Safety check:** grey while somebody is home – red only when it matters. The day score first shows how many hours are judged.
- **People without a device:** "Probably home / away", marked as an estimate. The decision never uses it.
- **Faster:** the page loads with gzip and comes from the cache when it did not change. The live view sends only changes. The dashboard card stops drawing when the house is calm.
- **Asleep** comes after 20 min without awake signs, inside the learned sleep window.
- **Kinds of day:** routines for workday, weekend and days off (calendar words like "holiday"). Routines read as one sentence.
- **Usual return** per person, with a push when somebody is much later (topic "Patterns").
- **Alarm system as a teacher:** arming at home by a person teaches "home" – only in hindsight, never live.
- **Locating:** damping per floor pair and for inner walls is learned (wooden ceilings!). Floor first, then the room. A dashed ring and "?" show an unsure position. A phone lying still at night can teach the bedroom. Android phones can send as an iBeacon (BLE transmitter of the Companion app) – see Experts → Fine locating.
- **Gateways:** 7-day health grid, push after 30 min of silence (own switch), hint for two gateways at the same place, warning for a probable passive scan.
- **Data traffic:** week chart and a list of chatty sensors. YAML entities without `unique_id` are found once a week.
- **Backup:** Settings → Backup & language saves the map and the settings as one file and reads it back.

### New in 0.49
- **Read only what Bifrost needs:** Bifrost reads used and suggested sensors live. It no longer reads all states every 30 s.
- **New sensors** get one snapshot. They wait under the filter chip "New" until you switch them on or assign them to a person.
- **Off** stops the reading at once. Learned data stays. Sensors disabled in Home Assistant are never read ("Disabled by …").
- **Registry changes** update only the changed entry. One full sync runs each night (default 03:30) and with "Scan now".
- **Experts → Raw data → Data traffic** shows what Bifrost reads and about how many KB per minute. Set "Read suggested live" and the sync time there.

### New in 0.48
- **Home:** "Asleep" works again at night. The share of the people at home who sleep counts. An open window and long presence zones no longer keep the night awake.
- **Home:** "People at home" counts persons, not devices. The ring and the bar show the same number. One bar shows awake at home, asleep and away.
- **Home:** the 24 h bar shows arrows when somebody left or came and which door was used.
- **Removed:** guest mode, the "Learn now" button (Bifrost always learns), the house type (damping is learned), the kind of pet, the page "Ways", the card replay.
- **Safety → Events:** "New" is the default; handled events go to the "Archive".
- **Pets:** one switch yes/no; with yes, one switch per motion sensor.
- **App:** the banner goes over the full width, the menu is below it. Every page follows one design (DESIGN.md §6).
- **Gateways:** a gateway is a device that Home Assistant lists as a Bluetooth scanner, or that sends Bluetooth data. Other devices with Bluetooth (for example a display) are Bluetooth devices. Before the first Bluetooth data, a possible gateway is grey ("Not heard yet") and is not used for locating. The overview shows "Sends data" ✓/✗ and "Used" ✓/✗ per gateway. Charts have axis words and a "How to read" line.
- **Devices nearby:** groups from the Bluetooth library, a search and filter chips.
- **Experts:** "Our day" and "Calendar" are own pages. Plain sentences explain "0 detected departures" and "0 wrong empty". "Fine locating" says what it is and what you can do.
- **Settings:** sensors in groups with a search; one switch per kind of push in Notifications.
- **Map editor:** five big steps at the top; one tool per kind of device (Gateways, Lights, Sensors, Media, Climate & blinds, Other); "Furnish" is furniture only; walls have a real thickness; "More" is gone (its parts are in "View", the top bar and step "Rooms"). "Map colours" sets the app map and the dashboard card.
- **Dashboard card:** 3 styles (Standard, Clay model, Diorama), each opens in 3D, a 2D/3D switch at the top. Walls flat, half, ¾ or high. Doors and windows cut out or in the wall. Icon style selectable. Lights light the room (spot cones, floor LED strips). Floor maps next to the house. Settings in German or English. Old styles load as Standard.

### New in 0.47.1
- On the dashboard card, doors and windows are real gaps in the wall. Closed is grey; open is orange.
- In Diorama and Clay model, windows have a sill, glass and a lintel. An open door has an orange threshold.
- In Signal, the radio cloud around a person is three blue contour lines.
- In Glass & Aurora, each room is a frosted glass tile with round corners.
- In the 3D view of the app, the room names are bigger. With walls "high", only the current floor has high walls.
- The floor name of the app map is in the heading. The badge top right is gone.
- On a narrow card, calm things are small grey dots. Active things keep their symbols.

### New in 0.47
- The live map shows one floor big. Its short name is top right.
- The other floors are small previews on the left: higher floors at the top, lower floors at the bottom.
- Tap a preview to change the floor. The new floor grows out of the preview.
- Use arrow up or arrow down to change the floor while the map has the focus.
- To see all floors at the same time, select **Floors side by side** (wide screens) or the stacked 3D view.
- The dashboard card has the same switch on the left. With one floor there is no switch.

### New in 0.46
- Map → Colours → **Map style** has two 3D styles: **Diorama** and **Clay model**. Editing stays 2D.
- Diorama shows the rooms in strong room colours with white walls, real doors and windows, and furniture blocks.
- Clay model is a matt white model. Only states have colour: motion green, light on warm, open orange.
- In 3D a device on furniture stands on the furniture. All symbols are at the same height.
- The map bar has **Stand** and **Walls** (flat, half, high). Stand off: the symbols float with a shadow dot.
- Card YAML: `style: diorama` or `style: clay`, `stand: false` and `walls: flat|half|high`.

### New in 0.45
- Map → Colours → **Map style**: Signal or Glass & Aurora. The style sets the form of the map. The colours stay.
- Signal shows grey plates and fine furniture lines. Glass & Aurora shows frosted glass rooms over a colour gradient.
- Edit a room → **Status line**: choose up to 3 values, for example people, temperature or light.
- The status line shows under the room name on the map and on the dashboard card. Calm values stay hidden.
- The **map bar** under the live map has 2D/3D, the shadow and Glow. Glow off gives a calm map without blur.
- Card YAML: `style: signal` or `style: glass`. The old names `aurora` and `glas` keep working.
- Card YAML: `shadow: off|soft|strong` and `glow: false` set the map bar for one card.

### New in 0.44
- Map → Colours → **Icon style**: how devices and people look on the map.
- Choose Automatic, Chip, Glass bubble, Drop, Clay pin or Cube. Automatic fits the look.
- Calm devices are grey. Active devices use their state colour.
- In the card YAML, `icon_style: drop` (or another design) overrides the app setting for this card.

### New in 0.43
- Map → Edit has 5 steps: Floors & size, Rooms, Doors, windows & stairs, Devices, Furnish.
- Do the steps in this order. You can go back to each step.
- Each step shows only its tools. "Next step" opens the next tab.
- "View" shows the 3D preview, see-through, colours and names.

### New in 0.42
- The map uses 6 colours. Each colour has one meaning: teal = people, green = motion, orange = open, amber = light on, blue = radio and locating, magenta = attention.
- Everything calm is grey: furniture, stairs, closed doors and sensors without an event.
- Receivers and Bluetooth devices on the map are blue. The symbol shows the kind of device. Lists keep the group colour.
- All map symbols use one line style. The app, the card and the lists show the same symbols.

### New in 0.40
- Map → Edit → Colours of the map: choose a look – Neon, Light or Grey. It applies to the map, the 3D view and the dashboard card.
- Light and Grey are calm: they show only rooms, people, lamps, doors, windows and warnings. Use Neon to see every layer.
- Day and night: in the evening, rooms without light are dark. Rooms with light shine warm.
- Shadow: choose Off, Soft or Strong under Map → Colours. The shadows lie along the walls, under furniture and under the house.
- Change single colours of a look. "Default for …" sets this look back.
- New menu: a side rail on the computer, a bottom bar with "More" on the phone.

### New in 0.39
- One calm design like Home Assistant: flat cards, one set of buttons and switches, 5 font sizes. Neon colours show data only.
- Home: a ring shows how sure Bifrost is. Three small cards show people home, last activity and the alarm recommendation.
- Locating → Receivers: a bar per receiver shows how many messages it sends. Point at a bar for details.
- Experts → Accuracy: a line shows the hit rate per day. Dots show whether the percentages are right.
- Settings → Sensors: "Bifrost suggests" lists suggested sensors by room. Switch on what Bifrost should use.

### New in 0.38
- New menu: Home · Map · People · Locating · Routines · Safety · Settings · Experts. Every area answers one question; technical pages are under Experts.
- Plain words: receiver (was gateway/proxy), measuring points (was calibration), sensors (was signals), events (was incidents), questions for you, tips. See GLOSSARY.md.
- Old links and bookmarks still open the right page.

### New in 0.37
- Gateways show whether they are used for locating (green used, orange not placed, red silent, grey no data).
- Visitors stand at the entrance on the dashboard card; a named visitor can send a push when they come.
- Bifrost learns the damping of ceilings and walls from 8 calibration points; the Signal view shows the measured coverage.
- Lamps and LED strips light their room; the projector beam is visible; the projector moves closer or farther.
- Locating prefers the house: missed adverts count less, the garden needs 60 %; a device names an unplaced gateway that hears it best.
- Kitchen rows and islands with or without hob and sink; LED strips at the floor go behind furniture.
- MQTT is gone: install the Bifrost Bridge for Bifrost's entities.

### New in 0.36.8
- Map editor: gateways and Bluetooth devices in two groups, filtered to this floor; "Show all" shows every floor.
- Turn: 90° per tap, four taps make a full circle.
- Map colours: the colour you change lights up in a bigger map.

### New in 0.36.7
- Floor position → Measure: draw a line along an outer wall, type its real length; the whole plan converts (width or length).

### New in 0.36.6
- Map editor: the page keeps its place after placing; "Back to the list" returns there.
- 3D: furniture and walls are sorted by depth.
- Long lists open with a search at the top. Room values: "automatic" or "none". Pergola colour.
- Floor position: "Convert to real metres" after changing width or length.

### New in 0.36.5
- Map → Edit → "Weather and outdoor light": pick brightness, radiation, PV, weather, rain, hail, temperature and wind. Measured values drive "Time of day" and the rain on the maps.

### New in 0.36.4
- Bluetooth proxy: blue Bluetooth logo with a dashed ring. Bluetooth device: its own symbol in its group colour.
- "Not placed yet": proxies and Bluetooth devices are two groups. Only proxies are grouped on the map.
- Last 24 hours: the time of every change with its line below the band.
- Pool and jacuzzi: filter (jets, bubbles), heating (red heater), cover. Screen + projector as one element.
- Card: mode "Time of day" (sun and weather). Open windows keep their frame. Motion as a soft glow.
- Map colours: a small preview map.
- Card: doors without a sensor show as a passage (switch "Doors without a sensor as a passage"). People never push labels.
- App design "Time of day": light or dark by sun and weather. Pool pump and heating may be a Vistapool select or sensor.
- People: "Has no smartphone" – no warning for a person without a phone.
- Calibration shows only placed Bluetooth proxies.

### New in 0.36.3
- Show the floor below or above: its walls and stairs are magnets for room edges.
- Grid 1 cm and 5 cm; the grid choice also shows for a selected room.

### New in 0.36.2
- A floor plan picture shows only in the editor. Outside the editor, every floor has solid floors.
- A sofa turned by 90° keeps its back at the long side.
- Dragging a device shows a small card with name, area and entity.
- Floor position: drag moves only the see-through floor, in fine steps.

### New in 0.36.1
- Spots show as small lamp discs, like the other lamps.
- "Another lamp (same light)" clones a lamp. After placing a device its menu opens at once.
- "Floor position": width and length, "Measure" along an outer wall, and the floor below or above in violet.
- Zoom in steps of 10 %.
- Dashboard card: finer lines and walls; switches for the values under the room name, at the water and the light % under the lamp.
- Tool "Wall": draw a single wall inside a room.
- Furniture looks like furniture (sofa, bed, table with chairs, kitchen, bath …).
- "Light on, nobody there": the room gets a yellow dashed outline.
- Card settings → Content → "Day and night": outside dark at dusk and at night by the sun.
- Map colours: "Change light and dark together", both modes side by side.

### New in 0.36
- Furniture "Corner sofa": choose its corner and seat depth.
- Furniture "Pergola": link the cover of the louvred roof and a blind per side. The dashboard card shows their positions.
- Pool and jacuzzi: add up to 6 values (cover, temperature, pH, redox). The dashboard card shows them on the water.

### New in 0.35.1
- The handles for the size of a room or a piece of furniture keep their size at every zoom.
- After you place a device, the list stays open at the same place. Every row shows the full name and the entity.
- "Opens inwards" means into the house on every wall. An open window keeps its frame.
- Plan editor → "More" → "Colours of the map": pick the colours while you edit.
- Select a door or window: "This is" sets door, window or garage door. "Sensor" links its contact sensor. A window can be "floor-length".
- Arrow keys move every selected object: 1 cm, with Shift 10 cm.
- Long lists in the right pane have a search field.
- Select a room: "Values of the room" sets its temperature, humidity and more values for the dashboard card.
- "Floor position" → "Size": make a floor a little bigger or smaller so its outer walls lie on the floor below. Nothing on the plan moves.
- A spot light with several spots: set the lamp to "Spot", then "Several spots".

### New in 0.35
- "Not placed yet" offers every light and device of the house: also lights without an area or with the status "Suggested". The group "Without an area" is on every floor. Use the switch to see every floor. The search gives the reason when a device is placed elsewhere or hidden.
- Media players (Alexa, TV, speakers), thermostats, blinds without a window and switches can be placed.
- Windows open like doors: turn, tilt and turn, tilt only, sliding, double. A window without a sensor only shows its blind.
- Stairs can go round a corner. Mark a stair "connects to the floor below" only when it really connects. The floor position follows the outer walls; in the see-through view you drag the floor below.
- Every lamp has its own glow. Set its size and strength in the right pane.
- Map → Edit → "Colours of the map": pick the colours for light and dark. The dashboard card uses them too.
- The map shows only Bluetooth devices you placed and devices that move through the house.
- Dashboard card: values under the room name, light % under the lamp, no Bluetooth groups, no blind symbols, real wall height, the same scale on every floor (switch "Same scale").

### New in 0.34
- Map symbols are the same size on every screen, also when zoomed or in full screen.
- Windows: the size changes only the width, the depth stays.
- Plan editor: the right pane shows what you selected, with fields for position and size. With nothing selected it shows an overview of the floor. On a phone it opens from the bottom.
- A motion sensor shows its coverage only when you select it (or with "Show the coverage of every motion sensor").

### New in 0.33
- **Awake at night:** a light switched on by hand, motion in the last 30 min, an open door or somebody briefly outside keeps the house "home" – never "asleep".
- **Short way out:** went out from inside and came back through the same door or window within 30 min → an info, no alarm (options `short_exit`, `short_exit_minutes`).
- **Rate incidents** (Safety → Events): "It was me / us", "Visitor", "Pet / disturbance", "Don't know", "Really suspicious", and a name. Also as push buttons and as the HA event `bifrost_rate_incident`. After 3 confirmations Bifrost proposes a narrow exception – it never applies without a way out from inside.
- **Inside, outside, transition** come from the house map first (Settings → Sensors shows the source; choose the side per area there). Mark a garage or porch as "transition" in the editor.
- **Slow motion sensors:** a sensor that is still on counts as approach; "stuck?" only far beyond its own time.

### New in 0.32.1
- `sensor.bifrost_home_status` says "unclear" (German "Unklar") instead of "unknown" when Bifrost is not sure. Change automations that test "unknown".
- The option `use_learning` is gone. Bifrost always learns.

### New in 0.32
- **One 3D house:** each floor has a height above the reference and a room height (Plan editor → More → Floor position; empty = level × 2.8 m and 2.5 m). "Suggest the position" puts the stairs on the stairs of the floor below and shows the deviation. You confirm, and nothing changes by itself. The layer button lets the floor below shine through.
- **3D view:** House → Live map → 3D. The floors are stacked and slightly pulled apart. Turn in 90° steps. Tap a floor for its 2D map.
- **Motion sensors with coverage:** select a placed motion sensor and pick the mount. A ceiling sensor covers a circle (default 4 m). A wall sensor covers a cone with a direction and an angle (default 10 m, 100°). Walls cut the area, doors and open walls do not.
- **Locating as a probability map** (Locating → Receivers → Locating): Bifrost scores every cell of the house and of the garden (default 15 m around the house). It uses the gateways that hear a device, the gateways that do not, the floors between, the outer wall and motion sensors. A motion sensor helps every device whose own signal fits, never a device in another room. The live map shows a cloud, a circle for the uncertainty, a hint for another floor and "Why here?". "Automatic" uses the map unless your calibration points show that it is worse.
- **Construction, cell, garden:** wood or solid (ceiling and outer-wall loss), cell size 0.5–2 m, garden 0–40 m. Bifrost learns the transmit strength of each device and warns when one gateway is the strongest almost everywhere.
- **Minimap:** "Where does a new gateway help?" shows the uncertainty per floor and the 3 best places with the gain.
- **Old outages:** Bifrost rebuilds Loxone and HA restarts from before 0.28.1 out of the stored events. Experts → Raw data → Outages shows them as "reconstructed". Their gaps no longer count against single sensors.
- **Hot water and showers** (Settings → Sensors): pick the hot water outlet and the return sensor. Hot water for at least 4 min and a humidity jump in a bathroom within ±10 min is a shower. It counts as "someone is home" for 20 min. Circulation pulses and thermal disinfection are no draw.

### New in 0.31
- **Plan editor:** the tools sit in four groups (Draw, Openings, Place, Tools). A selected rectangle has eight handles. Dashed guide lines show when an edge lines up with another room. Right click or long press opens a menu: copy, rotate, hide, delete. Lamps, LED strips and devices are entities, so you cannot copy them.
- **Draft:** unsaved work stays in this browser for 7 days. After a reload, the editor offers "Load draft". The browser warns before you close the page with changes.
- **3D preview** and, on a phone, a button that folds the side pane away. When zoomed, drag the empty map to move it.
- **New furniture:** pool and jacuzzi (link: the pump switch), parking space (link: the car tracker). The card shows moving water while the pump runs, the water temperature (a temperature sensor with pool, jacuzzi, whirlpool or spa in its id) and the car when it is home.
- **Card:** at night, while the alarm recommendation is "shell", the outer walls of the entrance floor glow. A visitor sign at the front door during a visit or after a ring. Warnings in the room: "window open, heating on" and "light on, nobody there" (30 min). The popup of a light has a button to switch it. The card never switches anything else.
- **Options:** `bluetooth`, `doorbell_push`, `window_left_push` and `visit_quiet_minutes` are now in the app options.

### New in 0.30
- **Holiday mode with a visitor:** switch on your away / holiday mode by hand. Every entry is then a visit. When the visitor has gone out and the house stays quiet for 10 min, the house is empty again – with a push. `binary_sensor.bifrost_visit` shows a visit. Loxone can arm the alarm from "empty confirmed".

### New in 0.29
- **Fresh air** (`sensor.bifrost_fresh_air`): CO₂ / eCO₂ above 1000 ppm – air the room. **Windows left open** (`binary_sensor.bifrost_window_left_open`): open windows when the house turns away or asleep; a push while away.
- **Settings → Sensors:** a signal with a finding shows the reason and "Switch off for a test"; a switched-off signal keeps the reason.
- **Pets:** one card with every motion sensor – tick where pets get.
- **Plan editor:** search, hide any device, bedside lamp, spot group, mirror cabinet / nightstand / TV board with their device, duplicate, sizes, keyboard and Ctrl + wheel zoom.
- **Dashboard card:** night, rain and snow, blinds, moon while asleep, the doorbell, a flickering TV, a smooth change of floors.

### New in 0.28.1
- **Outages of a source** (Experts → Raw data → Outages of sources): when many entities of one integration go away at once (a Loxone restart, an HA restart), Bifrost holds its decision and never says "empty". The list shows each source for 24 h and 7 days.
- **Sensor check** (Experts → Raw data → Sensor check): each signal in use is checked every 6 h. Apply a finding with one tap, or press "Not right".
- **Doorbell:** a ring explains the next entry (2 min). While everybody is away, a ring sends a push.

### New in 0.28
- **Plan editor** (Map → Edit → Edit): tools at the top, the context on the right (below the map on a phone): rooms with their devices, "Not placed yet", furniture and the details of your selection.
- **Place a device:** drag it from "Not placed yet" onto the map. On a phone, tap it, then tap the map. Bifrost places nothing by itself any more.
- **Lamps and LED strips:** select a light on the map. Choose ceiling lamp, pendant, floor lamp or spot. "As an LED strip" makes a line: drag its points, add points (up to 20) or lay it "Round the room", choose ceiling, wall or floor.
- **Furniture:** tab "Furniture", drag a piece into a room. Drag the corner handle for the size; "Rotate 90°" turns it.
- **Hide a light:** the × next to a light, or "Hide" in its details. Hidden lights show on no map and never count as "light on".
- **Open a wall:** tool "Open wall", then tap the wall between two rooms. Tap again to close it.
- **Dashboard card:** room names on the inside of a far wall, one colour and one size; one value plate per room (°C, %, kW); lamps, LED strips and furniture in every style.

### New in 0.27.4
- **The app finds the bridge again by itself.** It checks the bridge at its start. After an HA restart it tries again after 5, 10, 20, 40, then every 60 s.
- After each new connection, the maps, Bluetooth and all entities come back at once.
- **MQTT is gone** once the bridge carries the entities. While the bridge is away, the safety entities become unavailable (the safe side).
- The Status tab shows "Bridge not connected – maps and Bluetooth are missing" with the time of the next try.
- `binary_sensor.bifrost_bridge_connected` (from the bridge) shows whether the app is connected.

### New in 0.27.1
- **Windows** are safety only. They never count for home or away. A window that opens while nobody is home is an incident (high) with a push. Bifrost switches nothing.
- **Shell at night**: only while Bifrost says "asleep". A short wake-up (less than 20 min) keeps it; longer activity or the morning ends it.
- **Mode "away"** switched on by a person is a strong hint for "empty". Activity after it makes Bifrost careful again.
- **Door questions**: your answer counts as a strong hint. Many new openings that show another role can change it again.
- **Entities through the Bifrost Bridge**: install the bridge 0.27.1 and restart Home Assistant. Bifrost moves its entities from MQTT to the bridge once; the entity ids stay. Without the bridge Bifrost shows a red suggestion.
- **Pattern entities** keep their key when you rename them. Switched off in Bifrost, they disappear from Home Assistant.
- **Arriving soon**: typical arrival times show in `sensor.bifrost_home_status` (attribute `arriving_soon`).
- The option `use_learning` is gone – Bifrost always learns.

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
- **Suggestions in two kinds** (Settings → Tips): red **"Blocks Bifrost"** first (a setting or sensor that makes "away", "asleep", learning or the alarm impossible), then **"Improve"**. Every card names the room, what Bifrost saw (numbers, time span) and what happens when you apply it.
- **People without a device** never block "away". The house sensors decide. For the alarm ("empty confirmed") Bifrost then needs a door to the outside after the last entry.
- **Probably away**: when only the learned signals say the house is empty (no phone left, no door), Bifrost says "probably away". It becomes "away" after the release gate. "House empty" stays off.
- **Pets**: when every device is away, motion where pets get is no person (pets cannot open doors). Set per floor where pets cannot get. Pets no longer wake the night.
- **Modes** count only when a person switched them. A schedule (same minute every day) or an automation never counts. A sleep switch of one person or of "children" is a hint for them, not the whole house.
- **Learning** never stops on an all-day calendar entry, and every learning step runs on its own. A failed step shows as a red suggestion.
- **Patterns**: "off" steps count (lights off, door closed). Bedtimes come from the facts. Everyday patterns keep their id after learning again.

### New in 0.26
- **Scorecard** (Status): what Bifrost said in the last 24 h next to what hindsight knows for sure. Also `sensor.bifrost_score_24h`.
- **Asleep** without a sleep switch: night window + 30 min without motion inside, with people home.
- **Since when** (Status): the state shows since when it holds and the last changes with their reason.
- **Bluetooth trackers** (Settings → Sensors): judged by "last seen", not by their state. Set the timeout per tracker and mark foreign devices.
- **Numbers** (Settings → Sensors): Bifrost learns the normal of every number and finds "in use". The live switch is off by default.
- **Alarm system** (Settings → Sensors): `sensor.bifrost_alarm_recommendation` (off / shell / armed) for your alarm system; pick the entities with the real state and "switched by". Only a person's change is proof. Bifrost never disarms.
- **Signals list**: one line per signal says how Bifrost uses it.

### Live list and fixed devices as a reference (0.25.4)
- **Below the live map** a list shows everything the map shows, by floor and room: people, Bluetooth devices and placed sensors with their state. Open a row for the details. Tap a row: its dot pulses. Tap a dot: its row opens.
- **Room from HA**: a fixed Bluetooth device with an HA area shows in that room. The measured room is a check; if both differ for 10 min, the row turns orange.
- **Place fixed devices on the map** (plan editor → Bluetooth): each one becomes a calibration point that Bifrost keeps fresh. The more fixed devices you place (TV, thermometer, speaker), the better phones and watches are located.
- **Room fingerprint**: fixed devices with only an HA area tell Bifrost what the gateways see in that room. Bifrost uses it as a second opinion for the room and to spot a moved gateway.
- Switch off "Use as a reference" for a device that is not reliable. Bifrost leaves out clear outliers itself.

### Noise sources, proofs, moves while away (0.24)
- **Noise sources** (orange): robot vacuums and mowers – never a person. Bifrost learns which motion sensors a running robot triggers; motion only there is *Unclear*, never *empty*.
- **Proofs** (lime): only you make a signal a proof and choose which state proves *away* or *home* (e.g. a mode "away" pressed when leaving). Never learned, certain in hindsight; live, Heimdall still checks. Not the alarm "armed" – Bifrost will arm it itself in future.
- **Bluetooth moves while away** (Locating → Receivers, *Moves while away*): a known device moving inside means somebody is home; an unknown device moving inside is a suspected entry. A device still for 24 h: Bifrost asks whether to hide it.
- **Push for strange patterns** (Settings → Messages, on by default, at most 5 a day).
- **Gateways**: "last heard" and adverts per minute per gateway; a warning names silent gateways.
- **Plan editor**: zoom (buttons or two fingers), full screen ⛶, arrows to nudge the selection.

### Window while everybody sleeps (0.23)
- Motion inside first, then a window opens: fine. A quiet house, a window opens, then motion inside: **alarm** – a push and `binary_sensor.bifrost_window_entry` on for 30 minutes. A window in a quiet house with nothing after it: a push only. Windows and doors that are no entrance; Bifrost only reports.
- Every everyday pattern (*Patterns → Everyday*) has the switch *Create entity*: on while the pattern is happening.

### Pets (0.22.1)
- *Settings → House & pets*: with pets, motion alone at sensors pets reach is *Unclear*, never *empty*. Per motion sensor *Pets reach it* (off for sensors mounted high). After *That's wrong* a chip *🐾 Pet* lets the motion of that moment learn faster.

### Operating modes (0.22)
- **Operating mode: someone home** (guest, sleep, night) – while on, “empty” is impossible.
- **Operating mode: away** (holiday, away) – a hint that nobody is home.
- **Operating mode: other** – every other mode (party, cleaning, cinema, home office …). No fixed rule: Bifrost learns from hindsight whether it speaks for home, away or nothing; for a select helper every option counts on its own. Setup suggests helpers with “mode” in their name.
- **Echo guard**: never feed back what an automation sets from Bifrost's own result (e.g. Loxone “away” when Bifrost reports “empty”) – Bifrost would confirm itself. Bifrost detects such signals (they change within 5 minutes after its own entities), marks them “Follows Bifrost – not learned”, asks once and never learns from them; an alarm armed right after Bifrost's signal is no proof of “empty” unless a person used a code or NFC.

### Bluetooth, calibration and zones (0.13)
- **Locating → Receivers** lists what your gateways hear – one row per device; *Heard by n gateways* shows every Shelly/proxy that hears it with its own signal strength. Positions are refreshed every 2 s, filtered and shown as gliding dots with an error circle; **Calmness** (calm / normal / fast) sets how quickly a dot follows. Give your phone's IRK to HA's *Private BLE Device* so it shows with your name. **Names** come from Home Assistant first (a device in the device registry), then from the advertised name (the longest one seen) and from a bundled list of about 4000 manufacturers (Nordic Semiconductor's *bluetooth-numbers-database*, BSD-3; ≈ marks a guess); iBeacons keep one row when their address changes. An opened device shows **why it is in its room** – a room change needs 2 fixes there or a position 0.5 m inside. The gateway list shows each gateway's **offset** in dB, learned from the calibration points. On the live map every recognised device has one of **100 symbols** (coloured disc, white glyph, one colour per group; unknown devices are white circles); family devices keep the teal disc with the symbol of their device and the person's name. The switch **Short name / Full name** above the map chooses the labels.
- **Map → Edit → Edit map**: place every gateway exactly (*Place device*), draw **zones** (sofa, desk …).
- **House → Signal → Start calibration**: choose your phone, walk to each numbered point, tap *Measure*. Afterwards positions use these fingerprints; the floor buttons show the expected accuracy.
- Entities: `binary_sensor.bifrost_zone_<name>` (occupancy) and `sensor.bifrost_<person>_location`.

### Everyday life (0.14)
**Patterns → Everyday life** shows what repeats in your home: sequences, phases, weekly rhythm, couplings and timers – named from the facts, renamable and hideable. It needs about two weeks of data. *Different from usual today* points out a missing phase or a device that has been on far longer than usual.

## Deutsch

### Erste Schritte
1. App starten und **Bifrost** in der Seitenleiste öffnen. Die Sprache folgt Home Assistant; umstellen im **Setup**.
2. **Setup** – Bifrost hat dein Home Assistant schon gescannt und die sicheren Signale eingeschaltet. **Optimierungen** durchgehen (ein Vorschlag pro Signal) und den Filter **Vorgeschlagen** prüfen; **Warum?** zeigt die Gründe, „Welche Kategorie wofür?“ erklärt die Kategorien. Filtern nach Status, Kategorie, Stockwerk, Bereich, Integration oder Art, oder nur Signale ohne Bereich, ohne Besitzer oder mit Optimierung zeigen – die Filter werden gemerkt.
3. **Personen** – alle, die hier wohnen, mit Namen anlegen, auch Kinder ohne Handy. Benutzer in Home Assistant braucht es nicht.
4. **Setup** – Handys und Kalender mit **Gehört zu** zuordnen; Code-/NFC-/„letzter Benutzer“-Entitäten die Kategorie **Zutritt** geben und die gemeldeten Benutzer zuordnen. Die Karte **Was Bifrost bei dir sieht** zeigt, welche Arten von Signalen gefunden wurden und was damit möglich wird.
5. Sensoren in Home Assistant **Bereichen** zuweisen (und Bereiche **Stockwerken**) – daraus entsteht der Tab **Haus**.
6. Bifrost ein paar Tage lernen lassen. Es läuft im **Schattenmodus** und löst nichts aus.

### Navigation (0.15)
Oben sechs Bereiche, darunter jeweils die Unterreiter als Pillen-Reihe. Bifrost merkt sich pro Bereich den zuletzt geöffneten Unterreiter, und jeder Unterreiter hat eine eigene Adresse (z. B. `#house/signal`), damit ein Link ihn direkt öffnen kann.
- **Übersicht** – *Jetzt* · *Heimdall* („Darf das Haus leer sein?“, Gästemodus) · *Bifrost* (was Bifrost verarbeitet, Lernen).
- **Haus** – *Live-Karte* · *Konfiguration* · *Signal & Einmessen* · *Bluetooth* (vom Setup hierher umgezogen) · *Was passiert*.
- **Personen** – *Personen* · *Bewegungen*.
- **Muster** – *Alltag* · *Abläufe* · *Detektoren & Kalender*.
- **Sicherheit** – *Vorfälle* · *Fragen* · *Bilanz*.
- **Einstellungen** (bisher Setup) – *Signale* · *Bifrost-Entitäten* · *Benachrichtigungen* · *Vorschläge* · *Sprache & Wartung*.

Die Abschnitte unten beschreiben die Inhalte; ihre alten Tab-Namen entsprechen den Bereichen oben.

### Tabs
- **Status** – das Ergebnis mit Prozent für Daheim, Schläft und Weg (und wie Bifrost gerechnet hat; unter 70 % heisst das Ergebnis *Unklar*, auch in Home Assistant), Gründe, „Liegt Bifrost falsch?“ direkt darunter (ein Tipp: sagen, was stimmt – den Grund findet Bifrost selbst, und Korrekturen verblassen, je mehr es lernt; *Experten → Lernen* zeigt, wie oft es sich getäuscht hat), Checkliste „Darf das Haus leer sein?“, Personen, verdächtiger Eintritt, Gästemodus.
- **Personen** – alle im Haushalt mit ihren Quellen und wie sichtbar sie sind; Unbekannte im Haus. *Geräte zuordnen* bei einer Person ordnet Handys, Tracker, Kalender und Bluetooth-Geräte zu – dieselbe Zuordnung wie im Setup. Mit *Alle Signale zeigen* kann jedes Signal einer Person als Hinweis gehören (Schlafmodus, Bettsensor): an = daheim, aus sagt nichts.
- **Haus** – die Hauskarte in drei Reitern, alle Stockwerke zugleich: **Live** zeigt, wer wo ist (Familie als Handy mit Namen) und welche Räume aktiv sind; **Konfiguration** zeigt Gateways, Melder, Bluetooth-Geräte, Türen und Fenster – **Karte bearbeiten** pro Stockwerk: Räume zeichnen (mehrere Rechtecke werden ein Raum und nach dem Speichern als eine Fläche gezeichnet), *Zone* (Terrasse, Pool, Weg zum Eingang – zählt nie als innen; ein Raum, den es in Home Assistant gibt, z. B. eine Terrasse, kann stattdessen *Auf der Karte als Zone* angehakt werden), *Hülle* (Umriss des Hauses, z. B. mit angebauter Garage – eine Linie aussen herum; Lücken bis etwa 0,7 m zwischen Räumen werden geschlossen), Treppe, Türen, Fenster (sie richten sich nach der Wand; *Drehen 45°* dreht eine ausgewählte), *Gerät setzen* für Gateways und Melder, *Grundriss* um bis zu vier Bilder übereinanderzulegen (verschieben, Grösse in % der Stockwerksbreite, Drehung um die Mitte, Deckkraft). **Der Editor**: oben Stockwerk, ↶ ↷, ✕ und *Speichern*; unten die Werkzeuge *Auswählen*, *Raum*, *Tür/Fenster*, *Gerät* und *Mehr*; eine Einrichtungs-Hilfe zeigt, was noch fehlt. *Grundriss → Messen* bringt ein Bild über eine Linie bekannter Länge auf die richtige Grösse; *Mehr → Kartengrösse* vergrössert oder verkleinert die Karte pro Seite (links/oben verschiebt alles mit). *Speichern* schneidet den leeren Rand weg, sodass nur Räume und Bereiche bis an den Rand bleiben. *Geräte setzen* setzt Gateways, Bewegungs- und Präsenzmelder, Taster, Lichter und mehr in den Raum ihres HA-Bereichs – ein Knopf pro Art; Tür- und Fensterkontakte kommen als Kontakte an die passende Wand (Fenster an Aussenwände, Innentüren zum Nachbarraum) mit eigenem Symbol (Tür, Garagentor, Fenster, Öffnung), das auf der Live-Karte *offen* zeigt. Ein ausgewähltes Gerät zeigt Name, Entität, Bereich und Zustand; *Namen anzeigen* beschriftet alle, die Liste unter dem Editor wählt sie aus. *Vorschlag von Bifrost* ergänzt nur fehlende Räume, ausser du wählst *Alles ersetzen*. Jede gespeicherte Änderung ist eine Version: *Versionen* pro Stockwerk zeigt die letzten 50 (Anheften behält sie), mit Vorschau, Wiederherstellen und Rückgängig. Unter Einstellungen → Sprache & Wartung lässt sich die ganze Hauskonfiguration exportieren und importieren (mit Grundriss-Bildern). Alle Stockwerke sind im gleichen Massstab gezeichnet – 1 m ist auf jeder Karte gleich lang. Breite oder Tiefe ändern skaliert die Zeichnung mit (*Zeichnung mitskalieren* ausschalten, um nur die Grösse zu ändern); **Signal** zeigt farbig auf grauer Karte, wie gut Bifrost orten kann. Darunter: **Was gerade passiert** – die letzte Stunde als Spur pro Bereich – dann Live-Signale, letzter Weg, Lücken.
- **Mustererkennung** – Lernfortschritt, dann Bausteine · Personen · Abläufe. Ein Muster öffnen: eine Kette mit Linien, ODER-/UND-Gruppen, Begleitern und Unter-Mustern, die direkt aufklappen; *Einfach* oder *Technisch*. **Als Entität in Home Assistant** einschalten, um es in eigenen Automationen zu nutzen. Am Ende Detektoren (Grundlinie, Wege) und Kalenderwörter.
- **Vorfälle** – was nicht passte, gebündelt zu einer Kette Annäherung → Zugang → drinnen → Identität mit Score. Fragen und Vorschläge beantwortest du hier (*Ja / Nein / Vielleicht / Weiss nicht*, optional mit Namen).
- **Bilanz** – Kennzahlen, Rückblick, Kalibrierung und die Freigabe. **Setup** – Sprache, was Bifrost bei dir sieht, Anleitung, Optimierungen, Bluetooth-Hilfe, Filter und alle Entitäten; **Daten** bei einer Entität zeigt Zustand, Attribute und den Verlauf der letzten 24 Stunden aus Home Assistant.

### Zugangssystem (optional)
Code-Tastatur, NFC, Fingerabdruck oder smartes Schloss: Gib der Entität, die meldet, wer aufgeschlossen hat, im Setup die Kategorie **Zutritt** (smarte Schlösser liest Bifrost automatisch). Die gemeldeten Benutzer erscheinen direkt darunter; ordne jeden einer Person zu, markiere ihn als **Familien-Code**, ignoriere ihn – oder lass ihn offen (zählt trotzdem als „jemand mit Berechtigung“). „Verweigert“ erklärt nie einen Eintritt.

### Bluetooth mit Shelly (optional)
Bluetooth braucht seit 0.25 die **Bifrost Bridge** (siehe unten).
Seit 0.25.2 erscheint jeder Empfänger einmal, mit seinem HA-Gerätenamen und Bereich. Bifrost ordnet einen Empfänger über die MAC seinem HA-Gerät zu (Bluetooth-MAC = WLAN-MAC +2, +0 oder +1). Eine Umbenennung in HA kommt nach etwa 10 s in Bifrost an.
Zwei Gateways höchstens 0,5 m auseinander (z. B. zwei Shellys in einer Dose) zählen für die Ortung als ein Ort (0.25.3). Die Karte zeigt „2×“.
Shellys mit Bluetooth hören Handys, legen dafür aber keine Entitäten an – in Home Assistant sind sie **Bluetooth-Proxys**. Home Assistant macht aus dem Gehörten Entitäten, und die liest Bifrost:
1. In der Shelly-Integration bei jedem Shelly den **Bluetooth-Scanner** einschalten (passiv reicht) und jeden Shelly einem **Bereich** zuordnen.
2. **iPhone:** in Home Assistant die Integration **Private BLE Device** hinzufügen und den IRK (Identity Resolving Key) des iPhones eintragen. Sie legt einen Tracker mit `source_type: bluetooth_le` an. Der Schlüssel bleibt in Home Assistant – Bifrost speichert keine Schlüssel mehr.
3. **Raum pro Person (optional):** die Zusatz-Integration **Bermuda** (HACS) meldet für jedes Gerät den nächsten Bereich. Bifrost nutzt das als Raum-Quelle.
4. **Tags und Android:** die Integration **iBeacon Tracker**; Android-Handys können über die Companion-App selbst als Beacon senden.
5. Im **Setup** den neuen Tracker (oder den Bereich-Sensor von Bermuda) mit **Gehört zu** der Person zuordnen.

So kommst du an den IRK eines iPhones: Auf einem Mac, der mit dem iPhone gekoppelt ist, in der *Schlüsselbundverwaltung* nach „Bluetooth“ suchen und den *Remote IRK* kopieren; alternativ hat ein ESP32 mit ESPresense einen Anlern-Modus.

### Sichtbarkeit pro Person
Bifrost leitet selbst ab, wie gut es eine Person sieht – aus den im Setup zugeordneten Quellen, anhand des Home-Assistant-Standards `source_type` eines Trackers, nicht am Namen der Integration:
- **Gut sichtbar** – Handy mit GPS, Bluetooth mit Raum oder ein Code-/NFC-Benutzer.
- **Mittel sichtbar** – nur WLAN (`router`) oder Bluetooth ohne Raum: „weg“ gilt erst nach längerer Zeit.
- **Unsichtbar** – keine eigene Quelle (z. B. ein Kind ohne Handy): gilt als daheim, bis Fakten dagegen sprechen. Ohne Personen im Haushalt bleibt das Alarm-Signal gesperrt.

### Neue Sensoren und Benachrichtigungen
Neue Entitäten sind im Setup als **Neu** markiert und werden im Status angezeigt – so übersiehst du keine. In der Setup-Karte **Benachrichtigungen** wählst du dein Handy (Benachrichtigungsdienst der Home-Assistant-App) – Bifrost schickt dann für neue Sensoren einmal eine Nachricht. In Home Assistant deaktivierte Entitäten sind ausgeblendet; der Filter *In HA deaktiviert* zeigt sie.

Energie-, Wasser- und Luftwerte (Strom, CO₂, Feuchte) zählen nie als „jemand ist da“ – nur ihre Sprünge (Dusche, Kochen) helfen den Mustern.

### Wert pro Signal
Bifrost bewertet jedes genutzte Signal selbst: **Wertvoll**, **Hilft wenig**, **Bringt nichts**, **Träge** (bleibt lange an – meist eine zusammengefasste Zone aus einem anderen System) oder **Lernt noch**. Urteil und Grund stehen im Setup bei der Entität; die Filter *Bringt nichts* und *Träge* zeigen alle. Bifrost schlägt das Ausschalten nur vor – du entscheidest. Im Haus-Tab sind sie archiviert; **Archivierte anzeigen** holt sie zurück.

### Wer hat geschaltet?
Bifrost liest bei jeder Änderung den Home-Assistant-Context: von Hand, per App oder durch eine Automation. Ein Licht, das eine Automation geschaltet hat – oder eine gelernte Zeitschaltung (gleiche Zeit an 5 der letzten 14 Tage, z. B. in Loxone) – ist keine Person. Feuchte-Sprünge, steigendes CO₂, Strom-Spitzen und laufendes Wasser zählen als Ereignisse.

### Sicherheit
Nach einem Eintritt bleibt das Haus 15 Minuten „nicht leer“. „Leer“ braucht alle Personen weg, keine Unbekannten im Haus, den erkannten letzten Rausgehenden (von aussen bestätigt oder durch ein Handy, das geht – Ruhe allein beweist nichts), gesunde Daten und dass Bifrost seit mindestens 10 Minuten läuft. Schlägt die Sicherheitsprüfung selbst fehl, sagt Bifrost nie „leer“. Wird eine Tür von aussen geöffnet, während alle weg sind oder schlafen, und nichts erklärt es, ist das ein **verdächtiger Eintritt** (Option `suspicious_entry_level`). `binary_sensor.bifrost_empty_confirmed` schaltet nur mit der Option `alarm_signal` **und** grüner Bilanz ein (30 Tage, ≥ 20 Abfahrten, 0 falsches „leer“, Datengesundheit ≥ 90 %). Bifrost schaltet nie etwas unscharf.

### Lernen aus dem Rückblick
Bifrost lernt nur aus dem, was im Nachhinein sicher ist – nie aus der eigenen Live-Entscheidung: Ruhe zwischen bestätigtem Austritt und Eintritt war *sicher leer*; Aktivität drinnen oder Ruhe, nach der es drinnen weitergeht, ohne dass jemand hereinkam (z. B. ein Kind oben), war *sicher daheim*. Daraus lernt es ein Gewicht pro Signal (die **Evidenz-Waage**) und zeigt im **Status** Prozente für Daheim, Schläft und Weg (`sensor.bifrost_p_home`, `sensor.bifrost_p_asleep`, `sensor.bifrost_p_away`). Die **Bilanz** zeigt den Rückblick und ob die Prozente gestimmt haben. Zum Testen mit eigenen Daten die Datenbank aus `/data` kopieren und `python3 tools/backtest.py bifrost.db` ausführen – alles bleibt auf deinem Rechner.

### Tipps
- Bei jedem Eingang einen Bewegungsmelder innen **und** aussen – dann sieht Bifrost die Richtung.
- iPhones im Heimnetz eine **feste WLAN-Adresse** geben (Einstellungen → WLAN → (i) → Private WLAN-Adresse: Fest).
- Roboter, Haustiere und Aussensensoren im Setup ausschalten, falls Bifrost sie nicht selbst erkennt.

### Bifrosts Entitäten
Die **Bifrost Bridge** (HACS) trägt Bifrosts Entitäten unter dem Gerät **Bifrost**. Bevor die Bridge zum ersten Mal antwortet, schreibt Bifrost sie über `/api/states`. Seit 0.37 gibt es keinen MQTT-Rückfall mehr.
- `binary_sensor.bifrost_empty_confirmed` bleibt nie versehentlich an: beim Start, Stopp und bei Fehlern wird es *aus* geschrieben; bei einem Absturz werden alle Bifrost-Entitäten *nicht verfügbar*. Für eine Alarmanlage: nur scharf schalten, solange es **an** ist (nicht verfügbar zählt als nicht leer). Im Rückfall-Modus zusätzlich das Attribut `valid_until` prüfen.
- **Nach dem Update auf 0.12 – in HA prüfen:** Einstellungen → Geräte → *Bifrost* zeigt alle Entitäten; alte Bifrost-Zustände entfernt Bifrost selbst, Reste stehen im Setup unter *Bifrost-Entitäten* mit „Entfernen“; Dashboards mit alten Entitäten brauchen evtl. eine neue Auswahl.

### Bifrost Bridge (0.25, nötig für Bluetooth)
Home Assistant gibt einer App nur die Werte des stärksten Gateways. Die Integration **Bifrost Bridge** gibt Bifrost die Werte aller Gateways.
1. Öffne **HACS → ⋮ → Benutzerdefinierte Repositories**.
2. Füge `https://github.com/magi1982/bifrost` hinzu, Typ **Integration**.
3. Installiere **Bifrost Bridge**.
4. Starte Home Assistant neu.
5. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Bifrost Bridge**.

Die Bridge liest Bluetooth nur. Sie trägt die Entitäten von Bifrost und legt `binary_sensor.bifrost_bridge_connected` an. Sie sendet nichts aus Home Assistant hinaus. Sie sendet alle 0,5 s die Änderungen; die Option *Sendeintervall* bietet auch 0,25 s. Ohne Bridge sind Bluetooth-Ortung, Einmessen und Bluetooth-Signale aus. Gespeicherte Messpunkte und Platzierungen bleiben. Ortung → Empfänger zeigt den Zustand und den Knopf *Erneut prüfen*.

### Neu in 0.53
- **Leuchtende Geräte:** TV, Beamer, Bildschirm, Wanddisplay, Kamin und Aquarium leuchten auf der Karte, solange sie an sind. Füge sie im Karten-Editor unter „Einrichten“ hinzu. Wähle dann ihre Ein-Entität.

### Neu in 0.52
- **Licht auf der Karte:** Spots haben einen breiten, weichen Kegel. Deckenleuchten haben eine grosse Lichtglocke. LED-Streifen geben einen weichen Schein statt eines geraden Bands. Ein leuchtender Streifen färbt seinen Raum leicht.
- **Kugel-Stehlampe:** eine neue Art von Lampe. Wähle sie im Karten-Editor unter „Art der Lampe“.

### Neu in 0.51
- **Letzte 24 Stunden (Status):** grösseres Diagramm. Fahnen zeigen, wer kam oder ging, mit Uhrzeit und Name. Eine Spur pro Person. Jeder Wechsel zeigt seine Uhrzeit. Die Namen sind nur für die Anzeige.
- **Zonen:** Aussenbereiche heissen jetzt „Zone“. Man sieht sie klar auf der Karte, im Editor und auf der Karte im Dashboard.
- **Dashboard-Karte:** Sie übernimmt die App-Sprache sofort. Bei niedrigen Wänden zeigen Türen und Fenster ihre volle Höhe. Die Stockwerk-Minikarten sind 1,5× grösser und liegen in der grössten freien Ecke.
- **Bodenöffnungen:** Eine Treppe schneidet ein Loch in das Stockwerk darüber (ein Vorschlag, den du ändern kannst). Das neue Werkzeug „Bodenöffnung“ in Editor-Schritt 3 zeichnet ein Treppenloch oder einen Luftraum. 3D zeigt ein echtes Loch mit Geländer.
- **Gateways:** Ein Gateway ist nur ein Gerät, das Home Assistant als Bluetooth-Scanner führt oder das Bluetooth-Daten gesendet hat. Andere Bluetooth-Geräte (zum Beispiel ein Display) sind Bluetooth-Geräte.
- **„Warum hier?“:** Ein Knopf pro georteter Person öffnet ein Fenster. Es zeigt den Empfang pro Gateway, stille Gateways, den Bewegungsmelder, der geholfen hat, und einen Tipp. Nur Anzeige.

### Neu in 0.50
- **Karte → Live:** Ein Knopf „Ansicht“ enthält alle Anzeige-Optionen. **Karte → Bearbeiten** beginnt mit einer kleinen Vorschau pro Stockwerk.
- **Sicherheits-Check:** grau, solange jemand daheim ist – rot nur, wenn es zählt. Die Trefferquote zeigt zuerst, wie viele Stunden beurteilt sind.
- **Personen ohne Gerät:** „Wahrscheinlich daheim / weg“, als Schätzung markiert. Die Entscheidung nutzt sie nie.
- **Schneller:** Die Seite lädt mit gzip und kommt aus dem Cache, wenn sie gleich blieb. Die Live-Ansicht sendet nur Änderungen. Die Dashboard-Karte zeichnet nicht, wenn das Haus ruhig ist.
- **Schläft** kommt nach 20 min ohne Wach-Zeichen, im gelernten Schlaffenster.
- **Arten von Tagen:** Abläufe für Werktag, Wochenende und freie Tage (Kalenderwörter wie „Ferien“). Abläufe stehen als ein Satz da.
- **Übliche Rückkehr** pro Person, mit Push, wenn jemand viel später ist (Thema „Muster“).
- **Alarmanlage als Lehrer:** Scharf-daheim durch eine Person lehrt „daheim“ – nur im Rückblick, nie live.
- **Ortung:** Dämpfung pro Stockwerkspaar und für Innenwände wird gelernt (Holzdecken!). Zuerst das Stockwerk, dann der Raum. Ein gestrichelter Ring und „?“ zeigen eine unsichere Lage. Ein Handy, das nachts ruhig liegt, kann das Schlafzimmer lehren. Android-Handys können als iBeacon senden (BLE-Sender der Companion-App) – siehe Experten → Ortung fein.
- **Gateways:** Zustand über 7 Tage, Push nach 30 min Stille (eigener Schalter), Hinweis auf zwei Gateways am gleichen Ort, Warnung bei wahrscheinlich passivem Scan.
- **Datenverkehr:** Wochendiagramm und eine Liste gesprächiger Sensoren. YAML-Entitäten ohne `unique_id` werden einmal pro Woche gefunden.
- **Sicherung:** Einstellungen → Sicherung & Sprache speichert Karte und Einstellungen als eine Datei und liest sie wieder ein.

### Neu in 0.49
- **Nur lesen, was Bifrost braucht:** Bifrost liest genutzte und vorgeschlagene Sensoren live. Es liest nicht mehr alle 30 s alle Zustände.
- **Neue Sensoren** bekommen einen Schnappschuss. Sie warten unter dem Filter „Neu“, bis du sie einschaltest oder einer Person zuordnest.
- **Aus** beendet das Lesen sofort. Gelerntes bleibt. In Home Assistant deaktivierte Sensoren liest Bifrost nie („Deaktiviert von …“).
- **Änderungen in den Registern** ändern nur den geänderten Eintrag. Ein voller Abgleich läuft jede Nacht (Standard 03:30) und mit „Jetzt scannen“.
- **Experten → Rohdaten → Datenverkehr** zeigt, was Bifrost liest und etwa wie viele KB pro Minute. Dort stellst du „Vorgeschlagene live lesen“ und die Zeit des Abgleichs ein.

### Neu in 0.48
- **Zuhause:** „Schläft“ geht nachts wieder. Es zählt der Anteil der Personen daheim, die schlafen. Ein offenes Fenster und lange Präsenz-Zonen halten die Nacht nicht mehr wach.
- **Zuhause:** „Personen daheim“ zählt Personen, nicht Geräte. Ring und Balken zeigen dieselbe Zahl. Ein Balken zeigt wach daheim, schläft und weg.
- **Zuhause:** Der 24-h-Balken zeigt Pfeile, wenn jemand ging oder kam, und durch welche Tür.
- **Entfernt:** Gästemodus, der Knopf „Jetzt lernen“ (Bifrost lernt immer), die Bauweise (die Dämpfung wird gelernt), die Art des Haustiers, die Seite „Wege“, der Rückblick der Karte.
- **Sicherheit → Ereignisse:** Standard ist „Neu“; bearbeitete Ereignisse liegen im „Archiv“.
- **Haustiere:** ein Schalter ja/nein; bei ja ein Schalter pro Bewegungsmelder.
- **App:** Das Banner geht über die ganze Breite, das Menü steht darunter. Jede Seite folgt einem Design (DESIGN.md §6).
- **Gateways:** Ein Gateway ist ein Gerät, das Home Assistant als Bluetooth-Scanner führt oder das Bluetooth-Daten sendet. Andere Geräte mit Bluetooth (z. B. ein Display) sind Bluetooth-Geräte. Vor den ersten Bluetooth-Daten ist ein möglicher Gateway grau („Noch nicht gehört“) und hilft der Ortung nicht. Die Übersicht zeigt pro Gateway „Liefert Daten“ ✓/✗ und „Genutzt“ ✓/✗. Diagramme haben Achsenwörter und eine Zeile „So liest du es“.
- **Geräte in der Nähe:** Gruppen aus der Bluetooth-Bibliothek, Suche und Filter-Chips.
- **Experten:** „Unser Alltag“ und „Kalender“ sind eigene Seiten. Einfache Sätze erklären „0 erkannte Abfahrten“ und „0 falsch leer“. „Ortung fein“ sagt, was es ist und was du tun kannst.
- **Einstellungen:** Sensoren in Gruppen mit Suche; in Mitteilungen ein Schalter pro Push-Art.
- **Karten-Editor:** fünf grosse Schritte oben; ein Werkzeug pro Geräteart (Gateways, Lichter, Sensoren, Medien, Klima & Storen, Andere); „Einrichten“ nur für Möbel; Wände mit echter Dicke; „Mehr“ ist weg (die Teile sind unter „Ansicht“, in der oberen Leiste und im Schritt „Räume“). „Farben der Karte“ gilt für die App-Karte und die Dashboard-Karte.
- **Dashboard-Karte:** 3 Stile (Standard, Ton-Modell, Diorama), jeder öffnet in 3D, oben ein Schalter 2D/3D. Wände flach, halb, ¾ oder hoch. Türen und Fenster ausgeschnitten oder in der Wand. Icon-Stil wählbar. Lichter beleuchten den Raum (Spot-Kegel, LED-Streifen am Boden). Stockwerk-Karten neben dem Haus. Einstellungen auf Deutsch oder Englisch. Alte Stile laden als Standard.

### Neu in 0.47.1
- Auf der Dashboard-Karte sind Türen und Fenster echte Lücken in der Wand. Geschlossen ist grau, offen ist orange.
- In Diorama und Ton-Modell haben Fenster eine Brüstung, Glas und einen Sturz. Eine offene Tür hat eine orange Schwelle.
- In Signal ist die Funkwolke um eine Person drei blaue Höhenlinien.
- In Glas & Aurora ist jeder Raum eine Milchglas-Kachel mit runden Ecken.
- In der 3D-Ansicht der App sind die Raumnamen grösser. Mit Wänden „hoch“ hat nur das aktuelle Stockwerk hohe Wände.
- Der Stockwerkname der App-Karte steht in der Überschrift. Das Schild oben rechts ist weg.
- Auf einer schmalen Karte sind ruhige Dinge kleine graue Punkte. Aktive Dinge behalten ihr Symbol.

### Neu in 0.47
- Die Live-Karte zeigt ein Stockwerk gross. Sein Kurzname steht oben rechts.
- Die anderen Stockwerke sind kleine Vorschauen links: höhere oben, tiefere unten.
- Tippe auf eine Vorschau, um das Stockwerk zu wechseln. Das neue Stockwerk wächst aus der Vorschau.
- Pfeil hoch oder Pfeil runter wechselt das Stockwerk, wenn die Karte den Fokus hat.
- Für alle Stockwerke zugleich wähle **Stockwerke nebeneinander** (breiter Bildschirm) oder die gestapelte 3D-Ansicht.
- Die Dashboard-Karte hat denselben Wechsler links. Mit einem Stockwerk gibt es keinen Wechsler.

### Neu in 0.46
- Karte → Farben → **Kartenstil** hat zwei 3D-Stile: **Diorama** und **Ton-Modell**. Bearbeiten bleibt 2D.
- Diorama zeigt die Räume in kräftigen Raumfarben mit weissen Wänden, echten Türen und Fenstern und Möbel-Blöcken.
- Ton-Modell ist ein mattweisses Modell. Nur Zustände sind farbig: Bewegung grün, Licht an warm, offen orange.
- In 3D steht ein Gerät auf einem Möbel auf dem Möbel. Alle Symbole sind auf derselben Höhe.
- Die Kartenleiste hat **Ständer** und **Wände** (flach, halb, hoch). Ständer aus: die Symbole schweben mit einem Schattenpunkt.
- Karten-YAML: `style: diorama` oder `style: clay`, `stand: false` und `walls: flat|half|high`.

### Neu in 0.45
- Karte → Farben → **Kartenstil**: Signal oder Glas & Aurora. Der Stil legt die Form der Karte fest. Die Farben bleiben.
- Signal zeigt graue Platten und feine Linien für Möbel. Glas & Aurora zeigt Räume aus Mattglas über einem Farbverlauf.
- Raum bearbeiten → **Statuszeile**: Wähle bis zu 3 Werte, zum Beispiel Personen, Temperatur oder Licht.
- Die Statuszeile steht unter dem Raumnamen, auf der Karte und auf der Dashboard-Karte. Ruhige Werte bleiben verborgen.
- Die **Kartenleiste** unter der Live-Karte hat 2D/3D, den Schatten und Leuchten. Ohne Leuchten ist die Karte ruhig und ohne Weichzeichner.
- Karten-YAML: `style: signal` oder `style: glass`. Die alten Namen `aurora` und `glas` gehen weiter.
- Karten-YAML: `shadow: off|soft|strong` und `glow: false` stellen die Kartenleiste für eine Karte ein.

### Neu in 0.44
- Karte → Farben → **Icon-Stil**: wie Geräte und Personen auf der Karte aussehen.
- Wähle Automatisch, Chip, Glas-Blase, Tropfen, Ton-Pin oder Würfel. Automatisch passt zum Aussehen.
- Ruhige Geräte sind grau. Aktive Geräte zeigen ihre Zustandsfarbe.
- In der Karten-YAML überschreibt `icon_style: drop` (oder ein anderes Design) die App-Einstellung für diese Karte.

### Neu in 0.43
- Karte → Bearbeiten hat 5 Schritte: Stockwerke & Grösse, Räume, Türen, Fenster & Treppen, Geräte, Einrichten.
- Mache die Schritte in dieser Reihenfolge. Du kannst zu jedem Schritt zurück.
- Jeder Schritt zeigt nur seine Werkzeuge. „Nächster Schritt“ öffnet den nächsten Tab.
- „Ansicht“ zeigt 3D-Vorschau, Durchscheinen, Farben und Namen.

### Neu in 0.42
- Die Karte nutzt 6 Farben. Jede Farbe hat eine Bedeutung: Türkis = Personen, Grün = Bewegung, Orange = offen, Bernstein = Licht an, Blau = Funk und Ortung, Magenta = Achtung.
- Alles Ruhige ist grau: Möbel, Treppen, geschlossene Türen und Sensoren ohne Ereignis.
- Empfänger und Bluetooth-Geräte sind auf der Karte blau. Das Symbol zeigt die Art des Geräts. Listen behalten die Gruppenfarbe.
- Alle Kartensymbole haben einen Linienstil. App, Karte und Listen zeigen dieselben Symbole.

### Neu in 0.40
- Karte → Bearbeiten → Farben der Karte: Wähle einen Look – Neon, Hell oder Grau. Er gilt für die Karte, die 3D-Ansicht und die Dashboard-Karte.
- Hell und Grau sind ruhig: Sie zeigen nur Räume, Personen, Lampen, Türen, Fenster und Warnungen. Wähle Neon für alle Ebenen.
- Tag und Nacht: Am Abend sind Räume ohne Licht dunkel. Räume mit Licht leuchten warm.
- Schatten: Wähle unter Karte → Farben „Aus“, „Weich“ oder „Stark“. Die Schatten liegen an den Wänden, unter Möbeln und unter dem Haus.
- Ändere einzelne Farben eines Looks. „Standard für …“ setzt diesen Look zurück.
- Neues Menü: eine Leiste links am Computer, unten eine Leiste mit „Mehr“ am Handy.

### Neu in 0.39
- Ein ruhiges Design wie Home Assistant: flache Karten, ein Satz Knöpfe und Schalter, 5 Schriftgrössen. Neonfarben zeigen nur Daten.
- Zuhause: Ein Ring zeigt, wie sicher Bifrost ist. Drei kleine Karten zeigen Personen daheim, letzte Aktivität und die Alarm-Empfehlung.
- Ortung → Empfänger: Ein Balken pro Empfänger zeigt, wie viele Meldungen er sendet. Zeige auf einen Balken für Details.
- Experten → Genauigkeit: Eine Linie zeigt die Trefferquote pro Tag. Punkte zeigen, ob die Prozente stimmen.
- Einstellungen → Sensoren: „Bifrost schlägt vor“ listet vorgeschlagene Sensoren nach Raum. Schalte ein, was Bifrost nutzen soll.

### Neu in 0.38
- Neues Menü: Zuhause · Karte · Personen · Ortung · Gewohnheiten · Sicherheit · Einstellungen · Experten. Jeder Bereich beantwortet eine Frage; technische Seiten stehen unter Experten.
- Klare Wörter: Empfänger (war Gateway/Proxy), Messpunkte (war Einmessen), Sensoren (war Signale), Ereignisse (war Vorfälle), Rückfragen, Tipps. Siehe GLOSSARY.md.
- Alte Links und Lesezeichen öffnen weiter die richtige Seite.

### Neu in 0.37
- Gateways zeigen, ob die Ortung sie nutzt (grün genutzt, orange nicht platziert, rot still, grau keine Daten).
- Besuch steht auf der Dashboard-Karte am Eingang; ein benannter Besuch kann beim Kommen einen Push senden.
- Bifrost lernt die Dämpfung von Decken und Wänden ab 8 Messpunkten; die Signal-Ansicht zeigt die gemessene Abdeckung.
- Lampen und LED-Streifen beleuchten ihren Raum; der Lichtkegel des Beamers ist sichtbar; der Beamer geht näher oder weiter weg.
- Die Ortung bevorzugt das Haus: verpasste Signale zählen weniger, der Garten braucht 60 %; ein Gerät nennt einen nicht platzierten Gateway, der es am besten hört.
- Küchenzeilen und Inseln mit oder ohne Kochfeld und Spülbecken; LED-Streifen am Boden liegen hinter den Möbeln.
- MQTT ist weg: Installiere die Bifrost Bridge für Bifrosts Entitäten.

### Neu in 0.36.8
- Karten-Editor: Gateways und Bluetooth-Geräte in zwei Gruppen, gefiltert auf dieses Stockwerk; „Alle zeigen“ zeigt alle Stockwerke.
- Drehen: 90° pro Tipp, vier Tipps ergeben eine volle Runde.
- Farben der Karte: Die Farbe, die du änderst, leuchtet in einer grösseren Karte auf.

### Neu in 0.36.7
- Lage der Stockwerke → Messen: Zieh eine Linie entlang einer Aussenwand und gib die echte Länge ein; der ganze Plan wird umgerechnet (Breite oder Länge).

### Neu in 0.36.6
- Karten-Editor: Die Seite bleibt nach dem Platzieren stehen; „Zurück zur Liste“ führt an die alte Stelle zurück.
- 3D: Möbel und Wände sind nach Tiefe sortiert.
- Lange Listen öffnen mit einer Suche oben. Raum-Werte: „automatisch“ oder „keine“. Farbe für die Pergola.
- Lage der Stockwerke: „In echte Meter umrechnen“ nach dem Ändern von Breite oder Länge.

### Neu in 0.36.5
- Karte → Bearbeiten → „Wetter und Licht draussen“: Wähle Helligkeit, Strahlung, PV, Wetter, Regen, Hagel, Temperatur und Wind. Gemessene Werte steuern „Tageszeit“ und den Regen auf den Karten.

### Neu in 0.36.4
- Bluetooth-Proxy: blaues Bluetooth-Logo mit gestricheltem Ring. Bluetooth-Gerät: eigenes Symbol in seiner Gruppenfarbe.
- „Noch nicht platziert“: Proxys und Bluetooth-Geräte sind zwei Gruppen. Auf der Karte werden nur Proxys gruppiert.
- Letzte 24 Stunden: Die Zeit jedes Wechsels steht mit Linie unter dem Balken.
- Pool und Jacuzzi: Filter (Düsen, Luftblasen), Heizung (roter Heizstab), Abdeckung. Leinwand + Beamer als ein Element.
- Karte: Modus „Tageszeit“ (Sonne und Wetter). Offene Fenster behalten ihren Rahmen. Bewegung als weicher Schein.
- Kartenfarben: eine kleine Vorschau-Karte.
- Karte: Türen ohne Sensor erscheinen als Durchgang (Schalter „Türen ohne Sensor als Durchgang“). Personen schieben keine Texte weg.
- App-Design „Tageszeit“: hell oder dunkel nach Sonne und Wetter. Pumpe und Heizung von Pool und Jacuzzi dürfen eine Vistapool-Auswahl oder ein Sensor sein.
- Personen: „Hat kein Smartphone“ – keine Warnung für eine Person ohne Handy.
- Einmessen zeigt nur platzierte Bluetooth-Proxys.

### Neu in 0.36.3
- Blende den Stock darunter oder darüber ein: Seine Wände und Treppen ziehen Raumkanten an (Magnet).
- Raster 1 cm und 5 cm; die Rasterwahl steht auch beim gewählten Raum.

### Neu in 0.36.2
- Ein Grundriss-Bild erscheint nur im Editor. Ausserhalb haben alle Stockwerke volle Böden.
- Ein um 90° gedrehtes Sofa hat die Lehne an der langen Seite.
- Beim Ziehen eines Geräts erscheint eine kleine Karte mit Name, Raum und Entität.
- Lage der Stockwerke: Ziehen bewegt nur den durchsichtigen Stock, in feinen Schritten.

### Neu in 0.36.1
- Spots erscheinen als kleine Lampen-Scheiben, wie die anderen Leuchten.
- „Weitere Leuchte (gleiches Licht)“ klont eine Leuchte. Nach dem Platzieren öffnet sich das Menü des Geräts sofort.
- „Lage der Stockwerke“: Breite und Länge, „Messen“ entlang einer Aussenwand und das Stockwerk darunter oder darüber in Violett.
- Zoom in 10-%-Schritten.
- Dashboard-Karte: feinere Linien und Wände; Schalter für die Werte unter dem Raumnamen, am Wasser und das Licht-% unter der Leuchte.
- Werkzeug „Wand“: Zieh eine einzelne Wand in einen Raum.
- Möbel sehen wie Möbel aus (Sofa, Bett, Tisch mit Stühlen, Küche, Bad …).
- „Licht an, niemand da“: Der Raum bekommt einen gelben, gestrichelten Rand.
- Karten-Einstellungen → Inhalt → „Tag und Nacht“: draussen dunkel in der Dämmerung und nachts, nach der Sonne.
- Kartenfarben: „Hell und dunkel gleich ändern“, beide Modi nebeneinander.

### Neu in 0.36
- Möbel „Ecksofa“: Wähle seine Ecke und die Sitztiefe.
- Möbel „Pergola“: Verknüpfe den Storen des Lamellendachs und pro Seite einen Storen. Die Dashboard-Karte zeigt ihre Position.
- Pool und Jacuzzi: Füge bis zu 6 Werte hinzu (Abdeckung, Temperatur, pH, Redox). Die Dashboard-Karte zeigt sie auf dem Wasser.

### Neu in 0.35.1
- Die Anfasser für die Grösse eines Raums oder Möbels bleiben bei jedem Zoom gleich gross.
- Nach dem Platzieren bleibt die Liste offen und an derselben Stelle. Jede Zeile zeigt den ganzen Namen und die Entität.
- „Öffnet nach innen“ heisst an jeder Wand: ins Haus. Ein offenes Fenster behält seinen Rahmen.
- Plan-Editor → „Mehr“ → „Farben der Karte“: Wähle die Farben direkt beim Bearbeiten.
- Wähle eine Tür oder ein Fenster aus: „Das ist“ stellt Tür, Fenster oder Garagentor ein. „Sensor“ verknüpft den Kontakt. Ein Fenster kann „bodentief“ sein.
- Die Pfeiltasten verschieben jedes ausgewählte Objekt: 1 cm, mit Umschalt 10 cm.
- Lange Listen im rechten Fenster haben ein Suchfeld.
- Wähle einen Raum aus: „Werte im Raum“ legt Temperatur, Feuchte und weitere Werte für die Dashboard-Karte fest.
- „Lage der Stockwerke“ → „Grösse“: Mach ein Stockwerk ein wenig grösser oder kleiner, bis seine Aussenwände auf dem Stockwerk darunter liegen. Auf dem Plan verschiebt sich nichts.
- Ein Licht mit mehreren Spots: Stelle die Leuchte auf „Spot“, dann „Mehrere Spots“.

### Neu in 0.35
- „Noch nicht platziert“ zeigt alle Lichter und Geräte des Hauses: auch Lichter ohne Bereich oder mit Status „Vorgeschlagen“. Die Gruppe „Ohne Bereich“ steht auf jedem Stockwerk. Mit dem Schalter siehst du alle Stockwerke. Die Suche nennt den Grund, wenn ein Gerät woanders platziert oder ausgeblendet ist.
- Mediaplayer (Alexa, TV, Lautsprecher), Thermostate, Storen ohne Fenster und Schalter lassen sich platzieren.
- Fenster öffnen wie Türen: drehen, drehen und kippen, nur kippen, schieben, zweiflüglig. Ein Fenster ohne Sensor zeigt nur seine Storen.
- Treppen können um die Ecke gehen. Markiere eine Treppe nur dann als „Verbindet mit dem Stockwerk darunter“, wenn sie wirklich verbindet. Die Lage der Stockwerke folgt den Aussenwänden; in der Durchsicht ziehst du das Stockwerk darunter.
- Jede Leuchte hat ihren eigenen Lichtschein. Grösse und Stärke stellst du im rechten Fenster ein.
- Karte → Bearbeiten → „Farben der Karte“: Wähle die Farben für hell und dunkel. Die Dashboard-Karte nutzt sie auch.
- Die Karte zeigt nur Bluetooth-Geräte, die du platziert hast, und Geräte, die im Haus wandern.
- Dashboard-Karte: Werte unter dem Raumnamen, Licht-% unter der Leuchte, keine Bluetooth-Gruppen, keine Storen-Symbole, echte Wandhöhe, gleicher Massstab auf allen Stockwerken (Schalter „Gleicher Massstab“).

### Neu in 0.34
- Die Symbole auf der Karte sind auf jedem Bildschirm gleich gross, auch gezoomt und im Vollbild.
- Fenster: Die Grösse ändert nur die Breite, die Tiefe bleibt.
- Plan-Editor: Das rechte Fenster zeigt, was du ausgewählt hast, mit Feldern für Lage und Grösse. Ist nichts ausgewählt, zeigt es eine Übersicht des Stockwerks. Auf dem Handy öffnet es sich von unten.
- Ein Bewegungsmelder zeigt seinen Erfassungsbereich nur, wenn du ihn auswählst (oder mit „Erfassungsbereiche aller Melder zeigen“).

### Neu in 0.33
- **Wach in der Nacht:** Ein Licht, das von Hand eingeschaltet wurde, Bewegung in den letzten 30 Min., eine offene Tür oder jemand, der kurz draussen ist, hält das Haus auf „daheim“ – nie „schläft“.
- **Kurzer Ausgang:** Von innen hinaus und innerhalb von 30 Min. durch dieselbe Tür oder dasselbe Fenster zurück → eine Info, kein Alarm (Optionen `short_exit`, `short_exit_minutes`).
- **Vorfälle bewerten** (Sicherheit → Ereignisse): „Das war ich / wir“, „Besuch“, „Tier / Störung“, „Weiss nicht“, „Echt verdächtig“ und ein Name. Auch als Push-Knöpfe und als HA-Ereignis `bifrost_rate_incident`. Nach 3 Bestätigungen schlägt Bifrost eine enge Ausnahme vor – sie gilt nie ohne Ausgang von innen.
- **Innen, aussen, Übergang** kommen zuerst aus der Hauskarte (Einstellungen → Signale zeigt die Quelle; dort wählst du die Seite pro Bereich). Markiere Garage oder Windfang im Editor als „Übergang“.
- **Träge Bewegungsmelder:** Ein Melder, der noch an ist, zählt als Annäherung; „hängt?“ erst weit über seiner eigenen Zeit.

### Neu in 0.32.1
- `sensor.bifrost_home_status` zeigt „unclear“ (Deutsch „Unklar“) statt „unknown“, wenn Bifrost unsicher ist. Passe Automationen an, die auf „unknown“ prüfen.
- Die Option `use_learning` ist weg. Bifrost lernt immer.

### Neu in 0.32
- **Ein 3D-Haus:** Jedes Stockwerk hat eine Höhe über der Referenz und eine Raumhöhe (Plan-Editor → Mehr → Lage der Stockwerke; leer = Stockwerk × 2,8 m und 2,5 m). „Lage vorschlagen“ legt die Treppe auf die Treppe darunter und zeigt die Abweichung. Du bestätigst, nichts ändert sich von selbst. Der Ebenen-Knopf lässt das Stockwerk darunter durchscheinen.
- **3D-Ansicht:** Haus → Live-Karte → 3D. Die Stockwerke liegen gestapelt und leicht auseinandergezogen. Drehe in 90°-Schritten. Tippe auf ein Stockwerk für seine 2D-Karte.
- **Bewegungsmelder mit Erfassungsbereich:** Wähle einen platzierten Bewegungsmelder und die Montage. Ein Decken-Melder deckt einen Kreis ab (Standard 4 m). Ein Wand-Melder deckt einen Kegel mit Richtung und Winkel ab (Standard 10 m, 100°). Wände schneiden den Bereich ab, Türen und offene Wände nicht.
- **Ortung als Wahrscheinlichkeitskarte** (Ortung → Empfänger → Ortung): Bifrost bewertet jede Zelle im Haus und im Garten (Standard 15 m um das Haus). Es nutzt die Gateways, die ein Gerät hören, die Gateways, die es nicht hören, die Decken dazwischen, die Aussenwand und Bewegungsmelder. Ein Bewegungsmelder hilft jedem Gerät, dessen eigenes Signal passt, nie einem Gerät in einem anderen Raum. Die Live-Karte zeigt eine Wolke, einen Kreis für die Unsicherheit, einen Hinweis auf ein anderes Stockwerk und „Warum hier?“. „Automatisch“ nutzt die Karte, ausser deine Messpunkte zeigen, dass sie schlechter ist.
- **Bauweise, Zelle, Garten:** Holz oder massiv (Abzug für Decke und Aussenwand), Zellgrösse 0,5–2 m, Garten 0–40 m. Bifrost lernt die Sendestärke jedes Geräts und warnt, wenn ein Gateway fast überall am stärksten ist.
- **Minimap:** „Wo hilft ein neues Gateway?“ zeigt die Unsicherheit pro Stockwerk und die 3 besten Orte mit dem Gewinn.
- **Alte Ausfälle:** Bifrost erkennt Loxone- und HA-Neustarts von vor 0.28.1 nachträglich aus den gespeicherten Ereignissen. Einstellungen → Ausfälle zeigt sie als „rekonstruiert“. Ihre Lücken zählen nicht mehr gegen einzelne Sensoren.
- **Warmwasser und Duschen** (Einstellungen → Signale): Wähle den Fühler am Warmwasser-Austritt und am Rücklauf. Warmwasser ab 4 Min. und ein Feuchte-Sprung in einem Bad innerhalb von ±10 Min. ist eine Dusche. Sie zählt 20 Min. als „jemand ist daheim“. Zirkulations-Takte und thermische Desinfektion sind kein Bezug.

### Neu in 0.31
- **Plan-Editor:** Die Werkzeuge stehen in vier Gruppen (Zeichnen, Öffnungen, Platzieren, Werkzeuge). Ein gewähltes Rechteck hat acht Griffe. Gestrichelte Hilfslinien zeigen, wenn eine Kante mit einem anderen Raum fluchtet. Rechtsklick oder langes Drücken öffnet ein Menü: Kopieren, Drehen, Ausblenden, Löschen. Lampen, LED-Streifen und Geräte sind Entitäten, darum kannst du sie nicht kopieren.
- **Entwurf:** Ungespeicherte Arbeit bleibt 7 Tage in diesem Browser. Nach dem Neuladen bietet der Editor „Entwurf laden“ an. Der Browser warnt, bevor du die Seite mit Änderungen schliesst.
- **3D-Vorschau** und auf dem Handy ein Knopf, der die Seitenleiste einklappt. Gezoomt: ziehe die leere Karte, um sie zu verschieben.
- **Neue Möbel:** Pool und Whirlpool (Verknüpfung: Schalter der Pumpe), Parkplatz (Verknüpfung: Tracker des Autos). Die Karte zeigt bewegtes Wasser, wenn die Pumpe läuft, die Wassertemperatur (ein Temperatursensor mit pool, jacuzzi, whirlpool oder spa in der ID) und das Auto, wenn es daheim ist.
- **Karte:** Nachts, wenn die Alarm-Empfehlung „Hülle“ ist, leuchten die Aussenwände des Eingangs-Stockwerks. Ein Besuchs-Zeichen an der Haustür während eines Besuchs oder nach dem Klingeln. Warnungen im Raum: „Fenster offen, Heizung an“ und „Licht an, niemand da“ (30 Min.). Das Popup einer Lampe hat einen Knopf zum Schalten. Sonst schaltet die Karte nichts.
- **Optionen:** `bluetooth`, `doorbell_push`, `window_left_push` und `visit_quiet_minutes` stehen jetzt in den App-Optionen.

### Neu in 0.30
- **Ferien-Modus mit Besuch:** Schalte deinen Abwesend- oder Ferien-Modus von Hand ein. Jeder Eintritt ist dann ein Besuch. Ist der Besuch hinaus und bleibt das Haus 10 Min. ruhig, ist es wieder leer – mit einem Push. `binary_sensor.bifrost_visit` zeigt einen Besuch. Loxone kann den Alarm über „leer bestätigt“ scharf schalten.

### Neu in 0.29
- **Frische Luft** (`sensor.bifrost_fresh_air`): CO₂ / eCO₂ über 1000 ppm – den Raum lüften. **Fenster offen gelassen** (`binary_sensor.bifrost_window_left_open`): offene Fenster, wenn das Haus „weg“ oder „schläft“; ein Push, wenn niemand daheim ist.
- **Einstellungen → Sensoren:** Ein Signal mit Befund zeigt den Grund und „Testweise ausschalten“. Ein ausgeschaltetes Signal behält den Grund.
- **Haustiere:** eine Kachel mit allen Bewegungsmeldern – markiere, wo Tiere hinkommen.
- **Plan-Editor:** Suche, jedes Gerät ausblenden, Nachttischleuchte, Spot-Gruppe, Spiegelschrank / Nachttisch / TV-Möbel mit ihrem Gerät, Kopieren, Masse, Tastatur und Zoom mit Strg + Mausrad.
- **Dashboard-Karte:** Nacht, Regen und Schnee, Rollläden, Mond beim Schlafen, die Klingel, ein flimmernder Fernseher, ein sanfter Wechsel der Stockwerke.

### Neu in 0.28.1
- **Ausfälle von Quellen** (Experten → Rohdaten → Ausfälle von Quellen): Gehen viele Entitäten einer Integration gleichzeitig weg (Loxone- oder HA-Neustart), hält Bifrost die Entscheidung und sagt nie „leer“. Die Liste zeigt jede Quelle für 24 h und 7 Tage.
- **Sensor-Prüfung** (Experten → Rohdaten → Sensor-Prüfung): Bifrost prüft alle 6 h jedes genutzte Signal. Übernimm einen Befund mit einem Tippen, oder tippe „Stimmt nicht“.
- **Klingel:** Ein Klingeln erklärt den nächsten Eintritt (2 Min.). Ist niemand daheim, sendet ein Klingeln eine Push-Nachricht.

### Neu in 0.28
- **Plan-Editor** (Karte → Bearbeiten → Bearbeiten): Werkzeuge oben, rechts der Kontext (am Handy unter der Karte): Räume mit ihren Geräten, „Nicht platziert“, Möbel und die Details der Auswahl.
- **Gerät platzieren:** Ziehe es aus „Nicht platziert“ auf die Karte. Am Handy: antippen, dann auf die Karte tippen. Bifrost platziert nichts mehr von selbst.
- **Lampen und LED-Streifen:** Wähle ein Licht auf der Karte. Wähle Deckenlampe, Pendel, Stehlampe oder Spot. „Als LED-Streifen“ macht eine Linie: Ziehe die Punkte, füge Punkte hinzu (bis 20) oder lege ihn „Rund um den Raum“, wähle Decke, Wand oder Boden.
- **Möbel:** Reiter „Möbel“, ziehe ein Möbel in einen Raum. Ziehe den Griff an der Ecke für die Grösse; „Drehen 90°“ dreht es.
- **Licht ausblenden:** das × neben einem Licht oder „Ausblenden“ in seinen Details. Ausgeblendete Lichter erscheinen auf keiner Karte und zählen nie als „Licht an“.
- **Wand öffnen:** Werkzeug „Wand öffnen“, dann auf die Wand zwischen zwei Räumen tippen. Nochmals tippen schliesst sie.
- **Dashboard-Karte:** Raumnamen an der Innenseite einer hinteren Wand, in einer Farbe und einer Grösse; ein Werte-Schild pro Raum (°C, %, kW); Lampen, LED-Streifen und Möbel in jedem Stil.

### Neu in 0.27.4
- **Die App findet die Bridge wieder von selbst.** Sie prüft die Bridge beim Start. Nach einem HA-Neustart versucht sie es nach 5, 10, 20, 40, dann alle 60 s.
- Nach jeder neuen Verbindung kommen Karten, Bluetooth und alle Entitäten sofort zurück.
- **MQTT fällt weg**, sobald die Bridge die Entitäten trägt. Fehlt die Bridge, werden die Sicherheits-Entitäten „nicht verfügbar“ (die sichere Seite).
- Der Status-Tab zeigt „Bridge nicht verbunden – Karten und Bluetooth fehlen“ mit der Zeit des nächsten Versuchs.
- `binary_sensor.bifrost_bridge_connected` (von der Bridge) zeigt, ob die App verbunden ist.

### Neu in 0.27.1
- **Fenster** sind nur Sicherheit. Sie zählen nie für daheim oder weg. Öffnet sich ein Fenster, während niemand daheim ist, ist das ein Vorfall (hoch) mit Push. Bifrost schaltet nichts.
- **Hülle in der Nacht**: nur, solange Bifrost „schläft“ sagt. Ein kurzes Aufwachen (unter 20 Min.) hält sie; längere Aktivität oder der Morgen beenden sie.
- **Modus „Abwesend“**, von einer Person eingeschaltet, ist ein starker Hinweis auf „leer“. Aktivität danach macht Bifrost wieder vorsichtig.
- **Türfragen**: Deine Antwort zählt als starker Hinweis. Viele neue Öffnungen, die etwas anderes zeigen, können sie wieder ändern.
- **Entitäten über die Bifrost Bridge**: Installiere die Bridge 0.27.1 und starte Home Assistant neu. Bifrost zieht seine Entitäten einmal von MQTT zur Bridge um; die Entitäts-IDs bleiben. Ohne Bridge zeigt Bifrost einen roten Vorschlag.
- **Muster-Entitäten** behalten ihre Kennung, wenn du sie umbenennst. In Bifrost ausgeschaltet, verschwinden sie aus Home Assistant.
- **Kommt bald heim**: typische Ankunftszeiten stehen in `sensor.bifrost_home_status` (Attribut `arriving_soon`).
- Die Option `use_learning` ist weg – Bifrost lernt immer.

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
- **Vorschläge in zwei Arten** (Einstellungen → Tipps): zuerst rot **„Blockiert Bifrost“** (eine Einstellung oder ein Sensor macht „weg“, „schläft“, das Lernen oder den Alarm unmöglich), dann **„Verbessern“**. Jede Karte nennt den Raum, was Bifrost gesehen hat (Zahlen, Zeitraum) und was beim Übernehmen passiert.
- **Personen ohne Gerät** blockieren „weg“ nie. Die Haussensoren entscheiden. Für den Alarm („leer bestätigt“) braucht Bifrost dann eine Tür nach draussen nach dem letzten Eintritt.
- **Wahrscheinlich weg**: Sagen nur die gelernten Signale, dass das Haus leer ist (kein Handy weg, keine Tür), zeigt Bifrost „wahrscheinlich weg“. Nach der Freigabe wird daraus „weg“. „Haus leer“ bleibt aus.
- **Haustiere**: Sind alle Geräte weg, ist Bewegung, wo Tiere hinkommen, kein Mensch (Tiere öffnen keine Türen). Stelle pro Stockwerk ein, wo keine Tiere hinkommen. Tiere wecken die Nacht nicht mehr.
- **Modi** zählen nur, wenn eine Person sie schaltet. Ein Zeitplan (jeden Tag zur gleichen Minute) oder eine Automation zählt nie. Ein Schlafschalter einer Person oder der „Kinder“ ist ein Hinweis für sie, nicht fürs ganze Haus.
- **Lernen** stoppt nie mehr bei einem ganztägigen Kalendertermin, und jeder Lernschritt läuft für sich. Ein fehlgeschlagener Schritt erscheint als roter Vorschlag.
- **Muster**: „Aus“-Schritte zählen (Licht aus, Tür zu). Schlafenszeiten kommen aus den Fakten. Alltagsmuster behalten ihre ID nach dem Neu-Lernen.

### Neu in 0.26
- **Zeugnis** (Status): was Bifrost in den letzten 24 h gesagt hat, neben dem, was der Rückblick sicher weiss. Auch als `sensor.bifrost_score_24h`.
- **Schläft** ohne Schlaf-Schalter: Nachtzeit + 30 Min. ohne Bewegung im Haus, Personen daheim.
- **Seit wann** (Status): der Zustand zeigt, seit wann er gilt, und die letzten Wechsel mit Grund.
- **Bluetooth-Tracker** (Einstellungen → Sensoren): nach „zuletzt gesehen“ bewertet, nicht nach ihrem Zustand. Timeout pro Tracker einstellen, fremde Geräte markieren.
- **Zahlen** (Einstellungen → Sensoren): Bifrost lernt das Normal jeder Zahl und erkennt „in Gebrauch“. Der Live-Schalter ist am Anfang aus.
- **Alarmanlage** (Einstellungen → Sensoren): `sensor.bifrost_alarm_recommendation` (off / shell / armed) für deine Alarmanlage; wähle die Entitäten mit dem echten Zustand und „geschaltet von“. Nur eine Schaltung durch eine Person ist ein Beweis. Bifrost schaltet nie aus.
- **Signal-Liste**: eine Zeile pro Signal sagt, wie Bifrost es nutzt.

### Live-Liste und feste Geräte als Referenz (0.25.4)
- **Unter der Live-Karte** zeigt eine Liste alles, was die Karte zeigt, nach Stockwerk und Raum: Personen, Bluetooth-Geräte und gesetzte Sensoren mit Zustand. Öffne eine Zeile für die Details. Tippst du auf eine Zeile, pulsiert ihr Punkt. Tippst du auf einen Punkt, öffnet sich seine Zeile.
- **Raum aus HA**: Ein festes Bluetooth-Gerät mit HA-Bereich erscheint in diesem Raum. Der gemessene Raum dient als Kontrolle; weichen beide 10 min ab, wird die Zeile orange.
- **Feste Geräte auf die Karte setzen** (Plan-Editor → Bluetooth): Jedes wird ein Messpunkt, den Bifrost selbst aktuell hält. Je mehr feste Geräte du setzt (TV, Thermometer, Lautsprecher), desto besser ortet Bifrost Handys und Uhren.
- **Raum-Fingerabdruck**: Feste Geräte mit nur einem HA-Bereich zeigen Bifrost, was die Gateways in diesem Raum sehen. Bifrost nutzt das als zweite Meinung für den Raum und um ein verschobenes Gateway zu erkennen.
- Schalte „Als Referenz nutzen“ bei einem unzuverlässigen Gerät aus. Klare Ausreisser lässt Bifrost selbst weg.

### Störquellen, Beweise, Bewegung bei Abwesenheit (0.24)
- **Störquellen** (orange): Saug- und Mähroboter – nie eine Person. Bifrost lernt, welche Bewegungsmelder ein laufender Roboter auslöst; Bewegung nur dort ist *Unklar*, nie *leer*.
- **Beweise** (lime): Nur du machst ein Signal zum Beweis und wählst, welcher Zustand *weg* oder *daheim* beweist (z. B. Modus „abwesend“ beim Gehen gedrückt). Nie gelernt, im Rückblick sicher; live prüft Heimdall weiter. Nicht der Alarm „scharf“ – den schaltet künftig Bifrost.
- **Bluetooth-Bewegung bei Abwesenheit** (Ortung → Empfänger, *Bewegung bei Abwesenheit*): Ein bekanntes Gerät bewegt sich im Haus → jemand ist daheim; ein unbekanntes → Verdacht auf Einbruch. Steht ein Gerät 24 h still, fragt Bifrost, ob es ausgeblendet werden soll.
- **Push bei ungewöhnlichen Mustern** (Einstellungen → Mitteilungen, standardmässig an, höchstens 5 pro Tag).
- **Gateways**: pro Gateway „zuletzt gehört“ und Meldungen pro Minute; eine Warnung nennt stille Gateways.
- **Plan-Editor**: Zoom (Knöpfe oder zwei Finger), Vollbild ⛶, Pfeile zum Feinschieben der Auswahl.

### Fenster, während alle schlafen (0.23)
- Zuerst Bewegung im Haus, dann geht ein Fenster auf: in Ordnung. Haus ruhig, Fenster geht auf, danach Bewegung im Haus: **Alarm** – eine Push-Nachricht und `binary_sensor.bifrost_window_entry` 30 Minuten an. Fenster im ruhigen Haus und danach nichts: nur eine Push-Nachricht. Fenster und Türen, die kein Eingang sind; Bifrost meldet nur.
- Jedes Alltagsmuster (*Muster → Alltag*) hat den Schalter *Entität anlegen*: an, solange das Muster gerade läuft.

### Haustiere (0.22.1)
- *Einstellungen → Haus & Haustiere*: Mit Haustieren ist Bewegung allein bei Meldern, die Tiere erreichen, *Unklar*, nie *leer*. Pro Bewegungsmelder *Tiere erreichen ihn* (aus bei hoch montierten Meldern). Nach *Stimmt nicht* lässt der Knopf *🐾 Tier* die Bewegung dieses Moments schneller lernen.

### Betriebsmodi (0.22)
- **Betriebsmodus: jemand daheim** (Gäste, Schlaf, Nacht) – solange an, ist „leer“ unmöglich.
- **Betriebsmodus: abwesend** (Ferien, weg) – ein Hinweis, dass niemand da ist.
- **Betriebsmodus: Sonstige** – alle anderen Modi (Party, Putzen, Kino, Homeoffice …). Keine feste Regel: Bifrost lernt aus dem Rückblick, ob er für daheim, weg oder nichts spricht; bei einem Auswahl-Helfer zählt jede Option einzeln. Das Setup schlägt Helfer mit „Modus“ im Namen vor.
- **Echo-Schutz**: Nie zurückgeben, was eine Automation aus Bifrosts eigenem Ergebnis setzt (z. B. Loxone „abwesend“, wenn Bifrost „leer“ meldet) – Bifrost würde sich selbst bestätigen. Bifrost erkennt solche Signale (sie ändern sich innert 5 Minuten nach seinen eigenen Entitäten), markiert sie „Folgt Bifrost – nicht gelernt“, fragt einmal und lernt nie daraus; ein Alarm, der direkt nach Bifrosts Meldung scharf geht, beweist „leer“ nur, wenn kurz davor ein Mensch Code oder NFC benutzt hat.

### Bluetooth, Einmessen und Bereiche (0.13)
- **Ortung → Empfänger** zeigt, was deine Gateways hören – eine Zeile pro Gerät; *Von n Gateways gehört* zeigt jeden Shelly/Proxy, der es hört, mit eigener Signalstärke. Positionen werden alle 2 s berechnet, gefiltert und als gleitende Punkte mit Genauigkeits-Kreis gezeigt; **Ruhe** (ruhig / normal / schnell) bestimmt, wie rasch ein Punkt folgt. Trag den IRK deines Handys in HA *Private BLE Device* ein, dann erscheint es mit deinem Namen. **Namen** kommen zuerst aus Home Assistant (ein Gerät im Geräteregister), dann aus dem gesendeten Namen (der längste gewinnt) und aus einer mitgelieferten Liste mit rund 4000 Herstellern (*bluetooth-numbers-database* von Nordic Semiconductor, BSD-3; ≈ heisst geschätzt); iBeacons behalten eine Zeile, wenn ihre Adresse wechselt. Ein aufgeklapptes Gerät zeigt, **warum es in seinem Raum ist** – ein Raumwechsel braucht 2 Messungen dort oder eine Position 0,5 m im Raum. Die Gateway-Liste zeigt pro Gateway den **Ausgleich** in dB, gelernt aus den Einmess-Punkten. Auf der Live-Karte hat jedes erkannte Gerät eines von **100 Symbolen** (farbiger Kreis, weisses Zeichen, eine Farbe pro Gruppe; unbekannte Geräte sind weisse Kreise); Geräte der Familie behalten den türkisen Kreis mit dem Symbol ihres Geräts und dem Namen der Person. Der Schalter **Kurzname / Voller Name** über der Karte wählt die Beschriftung.
- **Karte → Bearbeiten → Karte bearbeiten**: jeden Gateway genau setzen (*Gerät setzen*), **Bereiche** zeichnen (Sofa, Schreibtisch …).
- **Haus → Signal → Einmessen starten**: Handy wählen, zu jedem nummerierten Punkt gehen, *Messen* tippen. Danach nutzen die Positionen diese Fingerabdrücke; die Stockwerk-Knöpfe zeigen die erwartete Genauigkeit.
- Entitäten: `binary_sensor.bifrost_zone_<name>` (Präsenz) und `sensor.bifrost_<person>_location`.

### Alltagserkennung (0.14)
**Mustererkennung → Alltagserkennung** zeigt, was sich bei euch wiederholt: Abläufe, Phasen, Wochenrhythmus, Kopplungen und Zeitschaltuhren – aus den Fakten benannt, umbenennbar und ausblendbar. Braucht etwa zwei Wochen Daten. *Heute anders als sonst* zeigt eine ausgefallene Phase oder ein Gerät, das viel länger an ist als sonst.

