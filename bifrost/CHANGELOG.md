# Changelog

All notable changes to Bifrost are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.53.0] – 2026-12-03

### Glowing devices on the map (design round "Glowing devices")
- **TV:** while it is on, the screen lights up in cyan. The wall behind and the floor in front glow softly. The blurred green spot is gone.
- **Projector:** the screen shows a picture in colours. The beam and the floor in front take these colours.
- **New furniture "Monitor" and "Wall display":** a blue screen that glows on the desk, the wall and the floor.
- **New furniture "Fireplace":** the opening glows orange and flickers. The floor in front gets warm light.
- **New furniture "Aquarium":** the tank glows, with a cool light around it.
- **Jacuzzi:** while the pump runs, a cool glow lies around the water.
- Each new piece takes an on entity: a switch, a power sensor (above 5 W), a media player, a light or a heating climate.

## [0.52.0] – 2026-12-03

### Light on the map like design round 5
- **Spot:** a wide, soft cone. The floor gets a soft pool and a wide spill in the spot colour. The bright white dot is gone.
- **Ceiling lamp:** a large light bell from the ceiling to the floor. The bell stays inside its room.
- **LED strip:** no straight band. A soft glow lights the floor along the strip and the foot of the furniture. The room takes a little of the LED colour.
- **Ceiling strip:** the walls glow from above. The room takes some of the strip colour.
- **Floor lamp:** a larger pool on the floor and more light on the near wall.
- **New lamp kind "Globe floor lamp":** a floor lamp with a bright globe. Choose it in the map editor under "Kind of lamp".

### Design
- New design round "Glowing devices": TV, projector, screens, fireplace, aquarium and jacuzzi (`docs/design/geraete-licht-1.html`).
- Light mockups: ids come from a counter, not from `Math.random` (CodeQL).

## [0.51.0] – 2026-12-03

### Last 24 hours (Status)
- **Bigger chart.** The house bar is 54 px high and shows the state word in each long part.
- **Time of every change.** Below the bar, each change shows its time. Close times go to the next row.
- **Flags with names.** Above the bar, each coming and going has a flag: arrow, time and name. Flags never overlap and stay inside the card. More than 4 rows: the rest shows in the lanes, and a line counts them.
- **One lane per person.** Below the bar, each person of the household has a lane. Thick = home, thin dotted line = away. A person without a device has a hatched lane, marked "Estimate".
- **Names for doors.** A door move gets the name of the person whose phone changed within ±5 min. The two moves become one. Else Bifrost names the people without a device who fit, as "Estimate". Else "Somebody". The name is only for the display. The decision and Heimdall never use it.
- **No gap at the left edge.** The bar starts with the state before the 24 h window.
- Every bar, flag and lane has a tooltip. On a phone, the chart scrolls inside the card.
- Demo: an example day with states, phones and doors.

### Zones (outside areas)
- Outside areas are now called "Zone" in German and English. Spots (sofa, bed) keep the word "Platz" / "spot".
- Zones are clearly visible on the map, in the editor and on the dashboard card: light green-grey hatch, 2 px dashed edge, name as a chip.
- The zone fill has a contrast of at least 1.3 against the page in light and dark mode. Motion and people colours still show on top.
- The Light and Grey map presets and every card style use the new zone colours.

### Dashboard card
- The card gets a new app language at once. Before, the change came only with the next 5-minute update.
- If Home Assistant does not answer at the first start, Bifrost asks for the language again later. Bifrost no longer stores "en" for ever.
- A test makes sure that every card text exists in German and English.
- Low walls ("Half", "¾"): doors (2 m) and windows (sill to top) now show at their real height. This is true for "In the wall" and "Cut out", in all three 3D looks and in the app 3D view. High walls do not change.
- Floor maps (OG, UG chips) are 1.5× bigger. They go to the largest free corner of the card, never on the house or an outside zone. A narrow card keeps its small chips.

### Floor openings (stair hole, open space)
- New: a floor map can have floor openings. A floor opening is a place without a floor: a stair hole or an open space.
- New: Bifrost finds the stair hole from the stairs. A stair on a lower floor that goes up cuts a hole into the floor above, at the same place.
- The stair hole is a suggestion. Move it, change it or delete it. "Restore the suggestion" brings it back.
- New tool "Floor opening" in step 3 of the map editor. Drag a rectangle and pick the kind: stair hole or open space.
- The app checks each floor opening: inside the floor, at least 0.3 m, at most 20 per floor. The bridge checks the same.
- Map 2D: a floor opening is calm grey with an arrow down. A stair hole also shows its steps.
- 3D in the app and in the dashboard card, all 3 styles: the floor has a real hole. A low railing (0.9 m) stands on the open edges.
- Locating: an open space has no room cells. Motion in a stair hole counts as "on the stairs".
- Demo: the demo house has a stair from the ground floor to the upper floor.

### Gateways
- A gateway is now only a device that Home Assistant lists as a Bluetooth scanner, or that sent Bluetooth data.
- Other devices with Bluetooth (for example a display) are Bluetooth devices. The editor shows them under "Other" with the Bluetooth symbol.
- Bifrost keeps each gateway that it heard once. A gateway that is offline after a restart stays a gateway.
- Before the first Bluetooth data, a possible gateway is grey ("Not heard yet"). Locating does not use it.
- A device placed earlier as a gateway keeps its place. The map and the card show it as a Bluetooth device. The editor shows one hint.
- "Place all gateways" places only real gateways.
- The list "Could be gateways" no longer shows devices that only have a Bluetooth connection.

### "Why here?" for a located person
- New: each located person has a "Why here?" button. Find it on the People page (open the person), in the live map list and in Locating → Devices nearby.
- The popup shows the floor and room, and the next 2 places with percent.
- One row per gateway shows two bars: measured reception and expected reception at this place.
- The popup lists silent gateways that should hear the phone here.
- The popup shows the motion sensor that helped and the age of the data.
- One "What helps" line gives a tip. Examples: record measuring points in two rooms, place a gateway on a floor, walk past a motion sensor.
- dB values, addresses, the learned transmit correction and the floor votes are only under "Details".
- Display only. The popup changes nothing in locating.
- API: `GET /api/why?person=<name>` (read only, name validated, 404 when the person is not located).

## [0.50.0] – 2026-12-03

### Design and app pages
- **Map → Live:** one "View" button opens a panel with three groups: names, light and shadow, display. The 2D/3D switch stays visible.
- **Map → Edit:** the start page shows one small preview per floor. Tap a preview to open the editor.
- **Sensor categories:** the app shows line symbols, not emoji. Lists show the category name only.
- **Safety check:** while somebody is home, open points are grey. The text says that this is normal.
- **Day score:** the card shows first how much of the day is judged. The big percent shows from 6 h on.
- **Design button:** on a phone, the banner shows only the symbol. The full name is the tooltip.
- **Suggestions:** each suggested sensor has one switch. The extra "No" link is gone.
- **People without a device:** the app shows "Probably home" or "Probably away" with a grey "Estimate" mark. Doors, motion and the learned routine make the estimate. Visitors get no estimate. The decision and the safety check never use it.
- **Clean-up:** the app has fewer render steps and no dead code for the old map style "Glass & Aurora" and the old people page. The behaviour stays the same.

### Fixes
- **B3:** the app uses one number format, not two.
- **B4:** a new gateway shows "measuring …" for 3 min, not "–".
- **B5:** the 24 h band ignores points in the future.
- **B6:** sensor texts use "sensor" or "release", never "signal".

### Performance
- The app sends the UI page with gzip and an ETag. The browser gets the page again only when it changed (304). The page is 275 KB instead of 904 KB.
- API answers of 1 KB or more are sent with gzip when the browser accepts it. API answers stay "no-store".
- `/api/live` sends only the changes. The browser names its version (`?since=`). The app answers with the changed values. A typical poll is now about 0.4 KB instead of 95 KB.
- The dashboard card no longer draws while the house is calm. It draws again on each new event. It animates only while an effect moves. In a calm house, the CPU load of the card drops from about 35 ms/s to about 2 ms/s.

### Patterns
- **Asleep needs a quiet hold.** Bifrost names "Asleep" only after 20 min without a sign of somebody awake. Signs are motion inside and the awake hints. Before that, the reason says "asleep in N min". No more short stripes in the 24 h bar. The 0.48 rule (share of the people home) stays.
- **Learned sleep window with a margin.** A learned window (3 or more bedtimes) starts 60 min earlier and ends 120 min later. Late nights and long weekend mornings are inside. An evening without motion is not night. The default window 22:30–06:30 has no margin.
- **Workday, weekend and days off.** A calendar word with a holiday meaning ("Ferien", "Urlaub", "vacation", multi-day day-type words) marks days off. Days off get their own routines. They never blur the workday times. Each routine applies only on its kind of day. Old routine ids stay.
- **Usual return per person.** Bifrost learns when each person usually comes home, per kind of day. People shows "Workday: usually back at 17:40 ± 10 min". When a person is much later (at least 60 min and 3 spreads), Bifrost sends one push per person and day. The push uses the topic "Patterns" and follows its switch.
- **Routines as one sentence.** The routine list shows one plain sentence in German or English, for example "On workdays at about 07:40, Person A leaves the house – usually after: Front door, then Garage door." The detail keeps the full chain.
- **The alarm system teaches Bifrost.** Shell set by a person means "home" until the next change (at most 12 h). An alarm panel set to "armed home" or "armed night" or "disarmed" by a person (code or NFC just before) means "home". Bifrost uses these labels only in hindsight, never in the live decision. A change by an automation teaches nothing (echo guard). Status → "How Bifrost works" shows how many labels came from the alarm system.

### Locating
- **Damping per ceiling and per wall.** Bifrost learns one damping value for each pair of floors. A wooden ceiling and a concrete ceiling now get different values. Bifrost also learns a value for each inner wall between two rooms. An open wall does not count.
- **Floor first, then room.** Bifrost picks the floor first. The 3 strongest gateways give a small extra vote. The shown floor stays until another floor leads clearly. Then Bifrost picks the room on that floor.
- **Night spots.** A phone that lies still from 23:00 to 06:00 lies in a bedroom. Bifrost proposes the room once. After "Yes", each calm night gives one weak calibration point there. Answer under Experts → Locating fine-tuning → Locating: help.
- **Uncertainty ring.** A person on the map now has a dashed ring in the people colour. The ring grows with the uncertainty. A "?" shows when two rooms are almost equal. This applies to the app map and the dashboard card.
- **Phone as iBeacon.** Bifrost finds the "BLE Transmitter" sensor of the HA Companion app (Android). It links the beacon to the phone and its person. It uses the measured power until it learns its own value. A short guide shows how to switch the transmitter on.
- **Fix:** the inner-wall count read only half of the map cells. It now reads every cell.
- **Measured on a synthetic 3-floor house** (example data, wood and concrete ceilings): floor hits 54 % → 83 %, room hits 31 % → 72 % after learning. Floor jumps of a still phone: 14 → 10.

### Gateways
- **Gateway health over 7 days.** Locating → Gateways shows a chart: one row per gateway and one field per day. The colour shows how much of the day the gateway heard something. Tap a field to see the gaps and the longest gap.
- **Push when a gateway is silent.** Bifrost sends one message when a gateway hears nothing for more than 30 minutes. It sends no message when no gateway is heard (that is a bridge or stream problem). Settings → Messages has a new switch "Gateway silent".
- **Two gateways at one place.** When two gateways hear the same devices with almost the same strength for a long time, Bifrost suggests to move one. Pairs that the map already shows at one place get no hint.
- **Passive Bluetooth scan.** When a gateway gets hardly any device names while the other gateways get many, Bifrost says that its scan is probably passive. It tells you how to set "Active" in the Shelly integration. Home Assistant shows this mode as no entity, so this is a guess from the data.

### Data traffic
- **Week chart.** Experts → Raw data → Data traffic shows the messages per hour of the last 7 days, with axis words and a "How to read" line.
- **Chatty sensors.** A sensor that sends at least 6 messages per minute and 5 times its usual number shows in a list for one hour. A sudden rise of all messages (3 times the usual hour) shows a warning.
- **Weekly sync.** Once a week, at the nightly sync, Bifrost reads all states once. It finds entities without a registry entry (YAML without `unique_id`). They show as New. "Scan now" never starts this read.

### Backup
- **Backup of map and settings.** Settings → Backup & language has a new card. "Download" saves one JSON file with maps, floor plans, calibration points, people, door roles, proofs, push switches, sensor status and other settings. Learned data is not in it.
- **Restore.** Bifrost checks the whole file first and writes nothing when one part is wrong (unknown kind, wrong id, too large, invalid sensor status). It keeps a copy of the old settings. Restart the app after a restore. A house export file from older versions also works. `POST /api/backup/import` needs the `X-Bifrost-Request` header; the body is limited to 24 MB.

### Demo
- The demo history stops at "now" (before, it ran about 4 weeks into the future).
- The demo server shows German room and floor names (Flur, Küche, Erdgeschoss …). `BIFROST_DEMO_LANG=en` shows English names and an English UI.

### Small fixes
- Times in the app follow the language of the app (13:01:47, not 1:01:47 PM).
- The shadow-mode banner has no emoji.

## [0.49.0] – 2026-12-03

### Changed
- **Read only what Bifrost needs.** Bifrost reads used and suggested sensors live. It no longer reads all states of Home Assistant every 30 s.
- The live stream uses `subscribe_entities` with a list of sensors. Home Assistant sends only changes of these sensors.
- The origin of a change (person, app, automation, timer, device) stays the same as before.
- A new sensor gets one snapshot. Bifrost then reads nothing more until you switch it on or assign it to a person.
- A new sensor never becomes suggested or used by itself. It waits under the filter chip "New".
- A sensor that is off is no longer read. Its learned data stays.
- A sensor that is disabled in Home Assistant is never read. Setup shows "Disabled by …".
- A change in a registry (entity, device, area, floor) updates only that entry. It no longer starts a full scan.
- One full sync runs each night (default 03:30) and with "Scan now". It reads the registries and finds missed sensors.
- The log names new sensors only once, when Bifrost finds them.

### Added
- **Experts → Raw data → Data traffic:** sensors read (used, suggested, for people and map), messages and KB per minute, last and next full sync.
- Setting "Read suggested live" (default on). Off: suggested sensors get one snapshot, like new ones.
- Setting "Time of the nightly sync" (default 03:30).
- Setup → Sensors: the filter chip "New (n)".

### Fixed
- A silent gateway shows 0 per minute in the chart after 2 min of silence. Before, it kept its last value.
- "Fine locating" no longer says "damping fixed by house type". It says "still at the start value".

## [0.48.0] – 2026-12-03

### Changed
- Dashboard card: there are now 3 styles: Standard, Clay model and Diorama. Each style opens in 3D.
- Dashboard card: a 2D / 3D switch is at the top of the card. The style stays when you switch.
- Dashboard card: walls are one solid block. Corners and joints have no seams, steps or double caps.
- Dashboard card: walls, doors, windows, furniture, stairs and symbol stands are drawn in the correct depth order.
- Dashboard card: furniture no longer disappears when you change the view, the style or the floor.
- Dashboard card: the floor maps are next to the house: higher floors top left, lower floors bottom left. They are 3D in 3D and 2D in 2D.
- Dashboard card: the Content tab has clear groups with a short description. The symbol of each row has its state colour.
- Dashboard card: all settings texts are in German or English. The card uses the language of the app; YAML `language:` wins.
- Dashboard card: lights look more real in 3D. A spot is a narrow cone with a bright pool on the floor. A ceiling lamp fills the room with soft light.
- Dashboard card: an LED strip lights a band along its line. A floor strip also lights the floor, the foot of the wall and the foot of near furniture.
- Dashboard card: an RGB lamp shows its real colour in the cone, the pool and the symbol.
- Dashboard card: the card draws less. It uses gradients instead of big blur filters. It draws 24 frames per second only while something moves, else 8. It stops when it is not on the screen.
- Old card configs with removed styles (signal, glass, modell, stockwerke, rueckblick) load without an error. They show the style Standard.
- Dashboard card (3D): the alarm line follows the top of the outer walls. It is thin with a soft glow. It no longer crosses walls or the pergola.
- Dashboard card (3D): a room with light and nobody in it shows a tint and a dashed line on its floor, inside the walls.
- Dashboard card (3D): room names lie on free floor, after walls and furniture. If there is no free floor, the name is on a small plate. Walls and furniture never cut a name.
- Dashboard card: a lit room is clearly lit. A warm light covers the floor, brighter near the lamp. The inner faces of its walls catch the light.
- Dashboard card: spots, ceiling lamps and floor LED strips are brighter. A floor strip also lights the lower edge of near walls and furniture.
- Dashboard card (3D): the stands of people are in the depth order. A wall in front covers them.
- Dashboard card: the floor maps sit 24 px left of the house. They never cover it.
- **The 3 percentages as one chart**: one bar with awake at home, asleep and away, a bracket "Somebody there" over the first two, values with labels below.
- **24 h bar**: arrows above the bar show who left or came and which door was used – also people without a phone. A line below gives the count.
- **Safety → Events**: "New" is the default. Rated or explained events go to the "Archive".
- **Patterns**: no "Learn now" button. Bifrost always learns; without patterns it says so.
- **Pets**: one switch yes or no. With yes, every motion sensor follows with its own switch. The kind of pet is gone (an old setting means "yes").
- **Banner:** The Bifrost banner now goes over the full width at the top. The menu is below it.
- **Design rules:** `DESIGN.md` §6 holds the design principles of the card settings. Every UI change is checked against it before a push.
- **Gateway:** The app says "Gateway" for every device that reports Bluetooth, for example a Shelly, an ESPHome proxy or an Awtrix display.
- **Gateways page:** One row per gateway with a symbol, "Sends data" ✓/✗ and "Used" ✓/✗. A green check shows a gateway that is ok. The list shows the same gateways as the map editor.
- **Gateway chart:** The chart has a title, axis words, a unit and a "How to read" line.
- **Devices nearby:** Devices are in the groups of the Bluetooth library. Filter chips, a search field and short rows make the list easier to read.
- **People:** One clear list. Tap a person to see the sources and the buttons.
- **Ways removed:** The sub-page "Ways" and its code are gone. Old links open People.
- **Experts:** "Our day" is now an Experts page. The calendar has its own Experts page.
- **Accuracy:** Each release check has a plain sentence, for example what "0 detected departures" and "0 wrong empty" mean. The day chart and the calibration chart have axis words and a "How to read" line.
- **Fine locating:** The page shows what it is, how good it is now, what you can do and what Bifrost learns by itself. Expert values are in a closed section.
- **Settings → Sensors:** Sensors are in groups that you can open and close. A search field and filter chips help. Details of a sensor open with one tap. Less-used filters are behind "More filters".
- **Settings → Notifications:** Clean layout. A switch for each kind of push: security, unusual patterns, windows left open, doorbell, visitors, Bluetooth while away, new sensors and source outage. Bifrost stores the switches and sends no push of a kind that is off. A test push is always sent.
- Map editor: the five steps are now big cards at the top. Each card shows its number, title and one short line.
- Map editor: the title "Edit map" is on the left, not in the middle.
- Map editor: step "Devices" has one tool per kind: Gateways, Lights, Sensors, Media, Climate & blinds, Other.
- Map editor: the list on the right shows only the chosen kind, with the tabs "Not placed" and "Placed".
- Map editor: every scanner that reports Bluetooth counts as a gateway. This includes an Awtrix display.
- Map editor: step "Furnish" holds furniture only. Lamps are in the kind "Lights".
- Map editor: walls have a real thickness. The outer wall is 30 cm, a wall between rooms is 14 cm.
- Map editor: an open wall piece cuts the wall line. You see each passage at once.
- Map editor: room names sit in the top-left corner of the room. They no longer cover devices.
- Map editor: "Map colours" opens over the full width. The text says that the colours set the app map and the dashboard card.
- Map editor: on a phone (390 px) the map shows above the list. Nothing is cut off on the right.

### Added
- Dashboard card: wall height "¾" (between half and high). YAML: `walls: three_quarter`.
- Dashboard card: setting "Doors and windows": "Cut out" (a gap in the wall) or "In the wall" (the wall stays whole). YAML: `openings: cut | shown`.
- Dashboard card: setting "Symbols" in Look. Select Automatic, Chip, Glass bubble, Drop, Clay pin or Cube. YAML: `icon_style:`.
- Dashboard card: YAML `view: 3d | 2d`.
- A spot symbol for spots (lamps and LED strips with spots), in the card and in the app.
- Map editor: "Place (n)" for gateways, door and window sensors, and blinds of the chosen kind.
- Map editor: a search field per kind.

### Removed
- Dashboard card: the styles Signal, Glass & Aurora, Model, Floors and Replay. Their code is gone.
- Dashboard card: the replay (time line, history, events list) with all its code.
- Dashboard card: the Floors tab in the settings.
- **Guest mode** with its switch, its API and `binary_sensor.bifrost_guest_mode` (removed from Home Assistant once). Guest helpers of your own in HA still work as a "someone home" mode.
- **House type** (wood / solid). Damping starts with one start value and is learned per house; the transmit strength per device and the offset per gateway are learned too.
- Map editor: the menu "More". Suggestion is in step "Rooms". Versions are in the top bar. 3D, see-through, names, grid, magnet, mouse wheel and colours are in "View".
- Map editor: the button that hid the side pane.

### Fixed
- **Asleep at night**: a whole night could stay "home" (24 h bar all green). "Asleep" needed p(home) × p(sleep) ≥ 70 %, so a learned p(home) under 82 % never gave "asleep". Now the share of the people at home who sleep counts (≥ 70 %), and "asleep" is as sure as "somebody is there".
- **Awake hints at night**: an open window no longer keeps the house awake. A door keeps it awake only for 30 min after it opened. A light switched on by hand keeps it awake for 45 min (was 2 h).
- **Presence zones**: motion sensors that usually stay on for 10 min or more (presence blocks, whole floors) are found by themselves. They show "somebody is home", but they never wake the night.
- **People, not devices**: "People at home" counts persons. Three phones or sensors of one person are one person. A device without a person is shown apart.
- **Hero**: the ring and the line "Somebody there" show the same number.
- **Sensor suggestions**: a window that stays shut (room air system) is no sensor problem while other windows open now and then. A busy motion sensor (for example 69× instead of 12× a day) is no sensor problem. Only a sensor that flaps (on for seconds) or fires more than 500× a day is one.
- No English left in the German list of Bifrost entities (window entry, zones, places, patterns).

## [0.47.1] – 2026-12-03

### Fixed
- Card, style Signal: doors and windows are real gaps in the wall. A closed door or window is grey; open is orange.
- Card, style Signal: an open door shows an orange swing arc. An open window shows an orange line in the gap.
- Card, styles Diorama and Clay model: doors are real gaps with a threshold. An open door has an orange threshold.
- Card, styles Diorama and Clay model: windows have a sill, glass and a lintel. An open window is orange.
- App 3D view: the room names on the floor are bigger (12–20 px). A long name that does not fit gets "…".
- Walls "high": only the current floor has high walls. The other floors keep half walls, so no floor hides another one.

### Changed
- Card, style Signal: the radio cloud around a person is three contour lines in blue. There is no blur.
- Card, style Glass & Aurora: each room is a frosted glass tile with round corners (22 px) over the colour gradient.
- Card at less than 560 px: calm things are small grey dots. Active things keep their symbols (20–28 px).
- Card at less than 560 px: the status line under a room name shows one value.
- App: the floor badge top right is gone. The heading above the map shows the floor name. The card keeps its badge.

## [0.47.0] – 2026-12-03

### Added
- **Floor switch** on the live map of the app and on the dashboard card, in every map style.
- The current floor is big in the middle. Its short name (for example EG) is top right.
- The other floors are small previews on the left. Higher floors are at the top, lower floors at the bottom.
- The nearest floor is next to the middle. The previews show the room outlines, people (teal) and open items (orange).
- With many floors the previews stack and scroll. At 390 px the previews show only the short name.
- A click on a preview fades and shrinks the map (300 ms). The new floor then grows out of its preview (500 ms).
- With "reduce motion" in the system, the floor change is a fade only.
- Keyboard: arrow up and arrow down change the floor while the map has the focus. Text fields are not affected.
- The hint "maybe on another floor" now changes to that floor.

### Changed
- App: the live map shows one floor and the previews instead of all floors below each other. The option "Floors side by side" keeps the old grid.
- Card: the floor previews moved from the right to the left. The map moves right, so the previews never cover it.
- The stacked 3D view and time travel stay as their own views. With one floor there is no switch.

## [0.46.0] – 2026-12-03

### Added
- **3D map styles** (Map → Colours → Map style): Diorama and Clay model. Editing stays 2D.
- **Diorama** shows every room in its strong room colour with white walls. Doors are gaps in the wall; an open door has an orange threshold.
- Diorama windows have a sill, glass and a lintel. An open window is orange. Furniture stands as blocks in the room tone; beds have pillows.
- **Clay model** is a matt white model without room colours. Only states have colour: motion green, light on warm, open orange.
- **Pin rule** in 3D: a device on furniture stands on the furniture. All heads are at one height (1.55 m, people 1.75 m).
- The stand is at least 0.45 m above the top it stands on. A pin is never in a wall. Pool, pergola, jacuzzi and car are no furniture.
- **Stand** (on/off) and **Walls** (flat, half, high) in the map bar of the app and in the card settings. The app stores them for this device.
- Walls: flat is 0.2 m, half is the cut height (default), high is the full wall. At high, walls toward the viewer stay half.
- Card YAML: `style: diorama` or `style: clay`, `stand: true|false` and `walls: flat|half|high`. Wrong values show a clear error.

### Changed
- Icon style Automatic: Diorama uses the drop and Clay model uses the clay pin.
- The card style `modell` stays: the 3D model in the colours of the preset.
- A map style in 3D opens the live map of the app in 3D.
- In 3D the pins are drawn after the walls. A wall never cuts a pin.

## [0.45.0] – 2026-12-03

### Added
- **Map style** (Map → Colours): Signal or Glass & Aurora. The style sets the form of the map. The colour preset stays.
- **Signal** is the default and the look of the editor. It shows grey plates on a base plate and fine grey furniture lines. An active room has a glow in its state colour.
- **Glass & Aurora** shows frosted glass rooms over a colour gradient. Big room names sit bottom left. A green dot marks an active room.
- **Status line per room:** choose up to 3 values in the map builder (room → Status line). The default is people · light · open.
- The status line shows under the room name in the app and on the dashboard card. Calm values stay hidden.
- **Map bar** under the live map: 2D or 3D, the shadow (preset, off, soft, strong) and Glow. The app stores shadow and glow for this device.
- Dashboard card: the settings show the same 2D/3D, shadow and glow choices. New YAML keys `shadow:` and `glow:`.

### Changed
- Card YAML `style:` now uses `signal` and `glass`. The old names `aurora` and `glas` keep working. Without `style:` the card uses the map style of the app.
- Without glow, the map has no blur filter. Lamps and rooms keep their state colour.
- Card icons now have one size on the screen: the head is 20 to 28 px at every card width.
- The calm glass bubble has a grey rim, so it is clear on light backgrounds.
- Names under people on the app map are bigger (12 px).

## [0.44.0] – 2026-12-03

### Added
- **Icon style** (Map → Colours): five designs for devices and people on the map. Choose Automatic, Chip, Glass bubble, Drop, Clay pin or Cube.
- Automatic fits the look: Neon uses the chip, Light uses the drop and Grey uses the clay pin.
- Each design shows the states with the 0.42 colours. Calm is grey. Motion, light on, open, attention and people use their state colour.
- On the app map, an active motion sensor pulses. With "reduce motion" on the device, the pulse stops.
- The dashboard card uses the same designs. The card YAML key `icon_style:` overrides the app setting for one card.
- Symbols and names keep the same size on the screen at every zoom.

### Changed
- The white disc pins of Light and Grey are now the drop and the clay pin.
- Lists keep the round discs with the group colour.

## [0.43.0] – 2026-12-03

### Changed
- **Map editor in the order of the work.** A step bar with 5 tabs: 1 Floors & size, 2 Rooms, 3 Doors, windows & stairs, 4 Devices, 5 Furnish.
- Each step shows only its tools. "Delete" and "More" are in every step. You can go back to each step at any time.
- A "Next step" button goes to the next tab. A short hint under the tabs says what to do in this step.
- A house without rooms starts at step 1. The editor remembers the last step on this device.
- A step that is done shows a check mark. The old setup box above the map is gone; its checks are now on the tabs.
- **View** (right of the tabs): 3D preview, see-through, colours and names. Map size and floor position moved from "More" to step 1.
- On the phone, the other steps show only their number.

## [0.42.0] – 2026-12-02

### Changed
- **Map colours: colour = state, shape = device.** The map uses exactly 6 state colours: people teal, motion green, open orange, light on amber, radio blue, attention magenta.
- **Everything calm is grey:** furniture, stairs, pergola, closed doors, lamps that are off and sensors without an event. Also in the Neon preset.
- Orange means only "open". Garage doors and climate devices are no longer orange.
- Receivers are blue; a silent receiver is magenta. Bluetooth devices on the map are blue; family devices are teal. Lists keep the group colour.
- Warnings on the card (heating with an open window, light on with nobody there, air, protection) use the attention colour.
- **One line symbol set** (24 px grid, 1.8 px stroke, round ends) for the app map, the dashboard card and lists. The 100 Bluetooth symbols use the same stroke.

### Added
- The design file of the new map design is in `docs/design/kartendesign-final.html` (example data only).

## [0.40.0] – 2026-12-02

### Added
- **Three map presets: Neon, Light and Grey.** One choice sets every map colour, light and dark. Neon is the look from before, with all layers.
- **Light:** white walls with a soft shadow. Every room has one pastel colour; furniture and stairs in the room use a deeper tone of it. Devices are white pins with a coloured symbol.
- **Grey:** house, walls and furniture in light grey (dark grey in dark mode). Only devices, lamps, people and states keep their colours.
- **Real doors and windows in Light and Grey:** the wall is cut; a door has a wood leaf on its hinge with a thin swing line; a window has a white frame and light-blue glass. In 3D they stand on the low walls. Open doors and windows take the state colour.
- **Day and night (all looks):** in the evening every room without light gets dark, walls and furniture too. A room with light stays bright and warm; the lamp light adds up and shines out of the windows.
- **Light and Grey show only the important things:** no Bluetooth devices, receivers, grid, location cloud, values under names, blinds, weather or room chips; small room names; in 3D low, thick walls so you see into every room.
- **The presets work everywhere:** the app map, the app 3D view and every dashboard card style, also the 3D "Model" style. Light and Grey draw thick, solid walls and no neon glow.
- **Own colours per preset.** Each preset keeps its own changes. The button "Default for …" sets the colours of this preset back.
- **Shadow: Off, Soft or Strong (Map → Colours).** Soft shadows like a model house: along the walls inside the rooms, under furniture and under the house. Each preset has its own shadow (Neon: Off, Light and Grey: Soft). It works in the app map, the 3D view and every card style.

### Changed
- **Clearer menu.** Computer and tablet: a side rail with icons; Settings and Experts below a line. Phone: a bottom bar with Home · Map · People · Safety · More. Pages are tabs with a blue line. Every page shows its title and the question it answers.
- New users start with the Light preset. Own colours from before 0.40 stay on Neon.

### Fixed
- Map → Edit now shows the saved preset at once, also after a reload.
- Map → Colours: a click on a preset tile no longer stops with a script error.

## [0.39.0] – 2026-12-02

### Changed
- **Design "HA clear" for the whole app.** Flat cards with a thin line and a light shadow, radius 12. HA blue for main buttons and selected items; neon colours only for data (states, people, lamps, charts, map). The map keeps its glow in dark mode.
- **5 font sizes only** (28 · 20 · 16 · 14 · 12) outside the map; numbers use tabular digits. Map labels keep their small sizes.
- **One component set:** buttons (main, normal, text, danger, small), switch 44 × 26, slider, segmented choice, chips, status pill with a dot, card header with a round icon, KPI tile. DESIGN.md lists the tokens and rules.
- **Home:** the hero shows a ring with how sure Bifrost is (the same number as the probability block), then three small cards: people home, last activity, alarm recommendation.

### Added
- **Locating → Receivers:** summary pills per status and a bar chart of messages per minute per receiver, with a tooltip.
- **Experts → Accuracy:** a line chart of the hit rate per day and the calibration as dots on the diagonal, both with tooltips and validated colours (light and dark).
- **Settings → Sensors:** "Bifrost suggests" inbox – suggested sensors grouped by room, a bar for how sure Bifrost is, a switch to use one and a "No" button to ignore it.

## [0.38.0] – 2026-12-02

### Changed
- **New menu.** Seven areas that each answer one question, plus Experts at the end: Home (Now, Today) · Map (Live, Edit) · People (People, Paths) · Locating (Receivers, Measuring points, Devices nearby) · Routines (Our everyday life, Sequences) · Safety (Events, Questions for you, Alarm system) · Settings (Sensors, Messages, House & pets, Tips, Backup & language) · Experts (Accuracy, Learning, Patterns in detail, Locating fine-tuning, Raw data).
- **Technical pages under Experts.** Accuracy and release, learning, the paths table, locating fine-tuning (method, dB, cells), all entities, sensor check, outages and numbers moved there. The simple pages keep what you need every day.
- **Plain words.** Receiver (was gateway/proxy), measuring points (was calibration), sensors (was signals), events (was incidents), questions for you, tips, hit rate, sensor weights, checked afterwards, spot (was zone), outer wall (was hull). GLOSSARY.md lists every word.
- **Bluetooth split up.** "Locating → Receivers" shows each receiver with its status and the minimap; "Devices nearby" shows the devices; the fine settings are under Experts.
- **One menu for the map.** The map's own tabs Live / Configuration / Signal are gone; the menu has them.

### Fixed
- Old links and bookmarks (for example #house/ble or #setup/signals) open the right new page.

## [0.37.0] – 2026-12-02

### Added
- **Gateway status.** Every gateway shows whether it is used for locating: "Sends data · used" (green), "Sends data · not placed – not used" (orange), "Silent" (red) or "No Bluetooth data" (grey). You see it in the map editor (list and a dot on the map icon) and under House → Bluetooth. A gateway that is not on the map is not used, so devices near it end up in the wrong room.
- **Visitors on the map.** A named visitor at home, or unknown people, stand as an orange token at the entrance they used (else at the front door) on the dashboard card.
- **Push for named visitors.** People of the kind "visitor" have the switch "Push when they come" (off by default). Bifrost sends one message per visit.
- **Learned damping.** Bifrost learns how much a ceiling and the outer wall weaken the Bluetooth signal from your calibration points and the points from motion sensors (from 8 points, 0–20 dB). House → Bluetooth → Locating shows the values.
- **Signal map from measurements.** The Signal view shows a soft area around each calibration point and each motion point: lime = 3 or more gateways hear it, orange = 2, red = 1 or none.
- **Echo signal as a proof.** The echo question has a third answer: "Yes – keep it as a proof". Only what a person switches counts as a proof.
- **Build a kitchen.** A kitchen row and an island each have the switches "Hob" and "Sink": a cooking island with a hob, rows with or without a sink. The hob is a dark glass plate with four rings.
- **Projector closer or farther.** The screen has the buttons "closer" and "farther" (25 cm steps).

### Changed
- **Light looks real.** A lamp tints its whole room softly and has a bright core under it. An LED strip throws light on the floor of the room, has a soft bloom, a coloured glow and a bright core, and breathes a little.
- **Projector beam.** The beam is cyan with thin edges and is visible on light and dark floors; the projector is a small device with a lens.
- **Motion points stay.** The points from motion sensors (one phone near a motion sensor that fires) are kept over a restart.

### Fixed
- **Locating: the house first.** A gateway that misses one advert counts much less (×0.06 instead of ×0.02) – Shelly and ESP proxies skip adverts often. Garden cells and outside areas get a small penalty per look, and "garden" is named only with 60 % of the probability outside. Before, a phone with weak signals often ended up in the garden.
- **Hint at the phone.** When the gateway that hears a device best is not on the map, the device says so: "The gateway … hears it best – it is not on the map."
- **LED strips behind furniture.** A strip at the floor or on the wall is hidden behind the furniture in front of it; its light still falls on the floor.
- **Turned furniture on the card.** The dashboard card now keeps the turn of a piece of furniture (0.36.8 turned it only in the app). Thin parts on top (hob, sink, cushions) are no longer covered by the block below.

### Removed
- **MQTT.** The MQTT fallback is gone: the Bifrost Bridge carries Bifrost's entities. Before the bridge answers the first time, Bifrost writes them via /api/states.

## [0.36.8] – 2026-12-02

### Fixed
- **Gateways and Bluetooth devices per floor.** The map editor lists "Gateways (Bluetooth proxies)" and "Bluetooth devices" as two groups. Each group shows the ones of this floor; "Show all" adds the other floors and the ones without an area.
- **No false gateways.** An ESP or Shelly device that sends no Bluetooth data (e.g. a clock with ESP32 firmware) is no longer offered as a gateway. Without any Bluetooth data yet, every candidate stays.
- **Turn a full circle.** "Turn" moves furniture by 90° each time; four turns make a full circle. Before, a sofa or a screen only switched between two positions. The projector now stands in front of its screen on the dashboard card.
- **Day band times.** The band "Last 24 hours" shows a time only for a real change. Repeated points of the same state and states shorter than 10 minutes get no time of their own. Before, hundreds of points at the start hid every later change.
- **Map colours: see what you change.** A bigger map stays next to the list (on a phone above it). Every colour sits in its own frame; the colour you point at or change lights up; the rest fades. The hex field follows the colour picker.

## [0.36.7] – 2026-12-02

### Fixed
- **Measuring changes the plan.** "Measure" in "Floor position" now converts the whole plan of the floor to the real length you type: measure the width (horizontal line), then the length (vertical line). Before, only the floor in the house was stretched – the plan kept its old size (e.g. 8.26 m instead of 9 m) – and an earlier stretch counted twice. The floor stays at its place in the house.

## [0.36.6] – 2026-12-02

### Fixed
- **Placing keeps your place.** In the map editor the page no longer jumps to the top after placing a device; "Back to the list" returns to the same place in the list – also on a phone, where tapping a device first scrolls to the map.
- **"Back to the list" on a phone.** The button now sits at the top of the menu sheet; before, the sheet covered it.
- **Furniture and walls in 3D.** Each piece is drawn just before the first wall in front of it: a wall no longer lies over a bathtub that stands in front of it, and a wall in front still covers what stands behind it.
- **Search in every long list.** Tap a list with more than 8 entries: it opens with a search field at the top that filters at once (arrow keys and Enter work; on a phone it opens as a sheet). The search field above the list is gone.
- **Room values: "none".** Temperature and humidity of a room offer "automatic" or "none (show nothing)" at the top.
- **Pergola colour.** The pergola has its own colour under map colours.
- **Real metres after resizing a floor.** Width or length in "Floor position" stretches the floor only in the house – sizes on its plan were then no real metres (a "4 m" pergola). The new button "Convert to real metres" converts the whole plan and sets width and length back to 100 %; nothing moves in the house.
- **One card view for every floor.** The card stored its view (style, light/dark, turn, layers) per floor, so one floor could stay flat while the others showed 3D. The view is now stored once for all floors; an old per-floor view is taken over once.
- **Smaller values at pool and jacuzzi.** Temperature, pH and redox on the water use the small value size (9 px) – a value, not a title.
- **Design rules written down.** `DESIGN.md` holds the principles, colours, font and icon sizes and interaction rules; every UI or card change follows it.

## [0.36.5] – 2026-12-02

### Added
- **Weather and outdoor light (House → Configuration).** Pick outdoor brightness (lx), solar radiation (W/m²), PV power, the weather entity, precipitation, hail, outdoor temperature and wind; Bifrost offers fitting entities. Measured values count first: "Time of day" in the app and on the dashboard card uses brightness, then radiation, then sun and weather; while the PV system produces it is day. A rain or hail sensor above 0 shows rain on the card – below 0.5 °C snow.

## [0.36.4] – 2026-12-02

### Changed
- **Bluetooth proxies and Bluetooth devices look different.** A proxy (receiver, e.g. a Shelly or an ESPHome Atom) keeps the blue Bluetooth logo and gets a dashed radio ring. A placed Bluetooth device shows its own symbol in its group colour (TV, tag, sensor …) and its name – in the app editor and on the dashboard card.
- **Only proxies are grouped.** The badge "2×" counts proxies at one place; Bluetooth devices never join it.
- **"Not placed yet" lists them apart.** "Bluetooth proxies (receivers)" and "Bluetooth devices (fixed)" are two groups, so you choose each kind on its own.
- **Lighter stairs in 3D.** Steps are light and solid; see-through faces no longer stack up to a dark violet block.
- **Pool and jacuzzi come alive.** New fields "Heating" and "Cover" next to "Filter / pump". While the filter runs, the pool shows water flowing from its jets and the jacuzzi a few air bubbles drifting with the current. Heating on: a heater glows red in the water. The cover lies over the water as far as it is closed (with slats). The pump may now be a switch, binary sensor, input boolean or fan (e.g. from Vistapool).
- **Screen + projector.** One element: the screen hangs at the wall (any size), the projector at the ceiling a chosen distance in front of it. While its entity is on or playing, a cone of light shines on the glowing screen.
- **Open windows keep their frame.** A white frame with blue glass stays in the wall while the sash opens (3D and flat).
- **Motion without a green room edge.** A soft green glow around the sensor fades within two minutes; waves show while it sees motion.
- **Card mode "Time of day".** Next to Auto, Light and Dark: the card turns light or dark by the sun and the weather – fog, clouds, rain and snow make it darker; fog also lays a soft haze over the map.
- **Map colours: a preview.** A small map in the chosen colours shows what changes; with "light and dark together" both modes stand side by side, the one being edited is marked.
- **Times in "Last 24 hours" with a line each.** Close changes form a stair (earlier lower, later higher), so the order stays readable and no line crosses a text.
- **People walk without pushing.** Moving people no longer push room names or other labels aside – they simply walk through the 3D house.
- **Doors without a sensor are passages.** On the card a door without a door contact shows as an opening (frame only, no leaf). The switch "Doors without a sensor as a passage" (Content, on by default) turns it off.
- **Vistapool and other pool technique.** Filter / pump and heating may also be a select or a sensor (status like "running", "filtering", "heating", or a power above 5 W). The pickers list every entity that looks like pool technique (pool, jacuzzi, Vistapool, filter, pump, heating, cover) first.
- **App design "Time of day".** The design button of the app (Auto, Light, Dark) has a fourth choice: light or dark by the sun and the weather of Home Assistant, like the dashboard card. The choice is remembered.
- **"Has no smartphone" for a person.** A child without a phone, for example: Bifrost then expects no source, shows "no smartphone" instead of the warning "no source", and the setup counts the person as done.
- **Calibration shows only proxies.** The live list and the counts while calibrating show only Bluetooth proxies placed on a map, one row per proxy.
- **No "Baseline per signal" card.** Bifrost still uses the baseline in the background for patterns; the card said little and is gone.

## [0.36.3] – 2026-12-02

### Changed
- **Walls on top of each other match.** With the floor below or above shown (violet), its walls, stairs and hull are magnets: a room edge snaps onto them when moving or resizing – on every side, not only right and bottom.
- **Finer grid.** Grid steps 1 cm and 5 cm next to 10, 25 and 50 cm. The grid choice also shows when a room is selected, next to "Show floor below / above".

## [0.36.2] – 2026-12-02

### Fixed
- **Every floor looks the same on the app map.** A floor with a floor plan picture showed its floors see-through (grey in dark mode). The picture is a drawing aid: it now shows only in the editor, and the floors outside the editor are solid on every floor.
- **Turned furniture.** A sofa turned by 90° had its back and cushions across the short side. Now a sofa, kitchen or cupboard stands with a long side at the wall; a bed or WC with a short side.
- **Dragging a device onto the map.** The picture under the finger was the whole list row – a bar as wide as the screen. Now it is a small card with name, area and entity.
- **Floor position: drag only the floor.** With "Floor position" open, the pointer only moves the see-through floor – it no longer selects devices or rooms. Without a floor shown, a hint says to show the floor below or above first. Dragging moves at half speed (about 1 cm per pixel); outer walls snap only within 10 cm instead of 30 cm, so the floor no longer jumps.

## [0.36.1] – 2026-12-02

### Changed
- **Spots look like the other lamps.** On the dashboard card (flat and 3D) and on the app map each spot is a small round lamp disc with the lamp symbol – in the light's colour when it is on – instead of a dot with a dark ring.
- **Clone any lamp.** "Another lamp (same light)" turns a lamp into two lamps of the same light (e.g. two ceiling lamps on one switch); drag each to its place and add more. For a spot the button stays "Several spots".
- **The menu opens right after placing.** Drag a device onto the map and its properties open at once (lamp type, glow …). "← Back to the list" returns to "Not placed yet" at the same place.
- **Floor position: width, length, measuring and the floors around.** Width and length of a floor are set on their own (0.5 % per step, Shift 0.1 %). "Measure": draw a line along an outer wall and type its real length – Bifrost corrects the width (horizontal line) or the length (vertical line). Two clear buttons show the floor below or above in violet; the same buttons show for a selected room.
- **Zoom in steps of 10 %** on the dashboard card and in the plan editor (before 150 % and 125 % steps).
- **Map colours arrive at once.** The app sent a new map to the card only when a floor changed; new colours waited up to 5 minutes. Every colour row now has the neon presets, "Pick freely" and a hex field.
- **Dashboard card: finer and calmer.** The same line width on every floor (lines no longer get thicker on a smaller floor). Walls in 3D have a soft gradient, a finer top line and side edges where a wall ends or is cut; flat walls are thinner. In 3D a lamp (pole, disc, %) is drawn above walls and doors. Room names keep off pool, jacuzzi and pergola.
- **Choose what to see where.** New switches in the card settings: "Values under the room name", "Values at the water", "Light % under the lamp".
- **Single walls inside rooms.** The new tool "Wall" draws a wall piece inside a room (e.g. a T-shaped bathroom); horizontal and vertical lines snap. Tap to select, arrow keys move it, "Delete" removes it. The app map and the dashboard card draw it, in 3D as a real wall.
- **Furniture looks like furniture.** Sofa with back, arms and cushions; bed with headboard, pillows and blanket; table with legs and chairs; desk with screen; kitchen with hob and sink; cupboards with door lines; bath, shower, WC and sink with water. Flat and 3D on the card, top view in the app editor.
- **"Light on, nobody there" shows its room.** The room gets a pulsing yellow dashed outline; the hint stays inside the room.
- **Day and night switch.** The card darkens the outside at dusk and at night (by `sun.sun`), lit windows glow outside. The new switch "Day and night" in the card settings (Content) turns it off.
- **Map colours for light and dark together.** "Change light and dark together" (on by default) writes a colour to both modes; both colour rows show side by side.
- **Lighter stairs in 3D.** Stair sides are see-through and no longer a dark violet block.

## [0.36.0] – 2026-12-02

### Added
- **Corner sofa:** a new piece of furniture that fills its rectangle as an L. Choose the corner (top left … bottom left) and the seat depth. The dashboard card draws it as an L, in 3D as two blocks.
- **Pergola:** a frame with posts, a louvred roof and a blind per side. Link the cover of the roof and, per side (top, right, bottom, left), its own blind or none; set the height (2–4 m). The dashboard card shows the louvres open, tilted or closed (tilt when the cover reports it) and each side blind down to its position; closed blinds darken the area under it a little. A tap opens the roof or a side.
- **Values at the water:** a pool or jacuzzi takes up to 6 more entities – the cover (closed: it lies over the water with a lock), water temperature, pH, redox … The dashboard card shows them as one line on the water, orange when redox is below 650 mV or pH outside 6.8–7.8.

## [0.35.1] – 2026-12-02

### Fixed
- **Huge resize handles when zoomed.** The handles of a selected room, stair or piece of furniture and the points of an LED strip grew with the zoom of the plan editor. Now they keep their size on the screen at every zoom, like the symbols. `tools/gui_check.py` measures them too.
- **Placing from the list.** After you drop a device on the map, the list "Not placed yet" stays open at the same place. A note says what you placed, with "Edit" and "Undo". Every row shows the full name, the area and the entity – nothing is cut off.
- **Windows open the right way.** "Opens inwards" now always opens into the house, on every wall; before, the direction depended on how the window lay on the map. The same holds for doors and in the dashboard card. An open window keeps its frame in the wall.
- **Colours of the map in the editor.** "More" → "Colours of the map" opens the colours right in the plan editor (before only at the bottom of House → Configuration).
- **Door or window, and its sensor.** Select a door or window on the map: "This is" switches between door, window and garage door (Home Assistant's device class can be wrong – a front door sensor that reports "window" was drawn as a window). "Sensor" links any door or window sensor of Home Assistant, also one Bifrost does not use yet. The properties show right after you draw a door, in every tool.
- **Floor-length windows.** A window can be marked "floor-length": the dashboard card draws it down to the floor in 3D, its blind too.
- **The pane follows the kind.** "This is" (door / window / garage door) stands at the top; right below it only the choices of that kind: how a door opens, how a window opens (and floor-length), a garage door only width and sensor.
- **Arrow keys move everything.** Furniture, stairs, the hull, zones and LED strips move with the arrow keys like doors and devices (1 cm, with Shift 10 cm), and their pane has the arrow buttons too.
- **Search in long lists.** Every choice list in the right pane with more than 8 entries (sensor, blind, linked device …) has a search field above it.
- **Values of a room chosen by you.** Select a room in the plan editor: "Values of the room" picks its temperature and humidity sensor and up to 6 more values (CO₂, redox …). The dashboard card shows them under the room name and no longer takes the first temperature of the area – often a device (e.g. an energy meter) that only gets warm.
- **Floor position works again.** A style rule made every symbol in "Floor position" 150 px big, so the panel was unusable. Fixed.
- **Size of a floor in the house.** "Floor position" has "Size − / +" (0.5 % per step, with Shift 0.1 %) when a plan was drawn a little too big or small and the outer walls do not lie on top of each other. Only the floor's place in the house changes – rooms, devices, doors and furniture stay where they are on the plan.
- **"Floor above reference" is now "Height of the floor"**, with a plain hint: how many metres this floor lies above the ground floor (ground floor 0, upper floor e.g. 2.8, basement e.g. −2.8).
- **Several spots of one light.** A lamp set to "Spot" has the button "Several spots": it becomes a row of 3 spots of the same light; drag each point to its place and add more.

## [0.35.0] – 2026-12-02

### Fixed
- **Lights missing in "Not placed yet".** The list showed only entities that Bifrost uses, and only when their HA area belongs to the floor. Lights with the status "Suggested", lights without an HA area and lights of other floors were never offered. Now every light of Home Assistant is offered. A group "Without an area" is on every floor. A switch shows the lights and devices of every floor. The search finds every device of the house and gives the reason when one is not offered: placed on a floor, hidden, or area on another floor.
- **Fixed Bluetooth devices drawn at a gateway.** A located device is drawn on the app map and the dashboard card only when the owner placed it, or when it moves through the house (phones and watches of people, tags and beacons, devices seen in two or more rooms). Everything else stays in House → Bluetooth.

### Added
- **Windows open like doors:** turn, tilt and turn, tilt only, sliding, double – with side and direction. A window without a sensor only shows its blind and never counts as open.
- **Media and more on the map:** every media player (Alexa / Echo, TV, speaker), thermostats, blinds without a window, switches and plugs can be placed. A playing TV or speaker glows on the live map; the dashboard card uses the placed spot.
- **Stairs round a corner:** a stair can be straight, round a corner or with a turn. It goes up or down, names its floor and can be marked "connects to the floor below". The dashboard card draws real steps in 3D.
- **Lay floors on top of each other by hand:** the suggestion puts the outer walls on top of each other. Stairs decide only when one is marked as connecting, and only then a warning shows. In the see-through view the floor below follows the mouse or a finger and snaps to the outer walls. A 3D check shows both floors.
- **Every lamp has its own glow:** size (0.5–8 m) and strength (10–200 %) per lamp and LED strip. In 3D a floor lamp stands with pole and shade, a pendant hangs, a spot throws a cone; the glow stays in its room and lights the nearby walls.
- **Colours of the map** (House → Configuration): walls, floors, doors, windows, outside, furniture, stairs, glow, motion and people – light and dark separately, with neon presets and a reset. The app map and the dashboard card use them.
- **Cupboards:** sideboard, shelf and built-in cupboard with their real heights.
- **Editor:** the mouse wheel zooms toward the pointer (a switch keeps the old way), up to 8×; the fit button also works in full screen. A gateway that is not placed gets a hint with "place it". A door shows its role (learned, entrance or inside only) – a choice here is the owner's answer. Doors and windows say which side is outside.

### Changed
- **Dashboard card:** temperature and kW stand under the room name (flat and 3D), the number of Bluetooth devices too ("Bluetooth 6", tap for the list). The light level stands under its lamp while it is on. No value plate in the middle of a room. No group discs for Bluetooth devices: people and named devices get a small symbol, unknown devices only with the switch "Unknown devices". No blind symbol at each window – the blind stays visible in the window and the popup. The popup of a lamp names its type. The walls use the real height of each floor. "Same scale" (on by default) shows every floor at the same metres per pixel.
- **"More" in the editor** lists only what the tool bar does not have: size of the map, floor position, a new suggestion, versions.

## [0.34.0] – 2026-12-02

### Fixed
- **Giant symbols on wide screens.** The size of map symbols came from a guessed width (capped at 1600 px) and grew with every zoom step; the "3×" badge was not scaled at all. Now every map measures its real width after each render, a window change, full screen and each zoom step: discs, names, numbers and handles are about 24 px on every screen. Unknown Bluetooth devices at one spot share one disc with a number.
- **Window size changes only the width.** Windows, openings, sliding doors and garage doors keep the depth of a 75 cm window.
- **Motion sensor coverage no longer covers the whole map.** Only the selected sensor shows its area (the own room clear, the reach through doors faint); a switch shows all of them.

### Changed
- **The right pane of the plan editor follows the tool and the selection.** "Select" with nothing selected: a hint and an overview of the floor (rooms, outside areas, doors, windows, devices, not placed). Something selected: its properties with fields for X, Y, width and depth – a change moves it at once, dragging updates the fields, undo covers both. Stairs say whether they lie above the stairs below; gateways say that damping is learned. "Place device" and furniture show the device list as before; drawing tools show their help. A tap selects an object in every tool (only "Select" moves it). On a phone the properties open as a sheet from the bottom.
- `tools/gui_check.py` measures the map symbols at 390, 1 280, 1 920 and 2 560 px (live, editor, full screen, after a resize) and reports anything above 32 px.

## [0.33.0] – 2026-12-02

### Fixed
- **"Asleep" while somebody is awake.** A real night: motion 4 min ago, a light switched on by hand and still on, a person out on the terrace – and Bifrost said "asleep". Now "awake" hints block a derived "asleep": motion inside in the last 30 min, a light or device switched on by a person (for at most 2 h), an open door or window, somebody who went out from inside. The last inside motion is restored from the stored events after a restart (never "empty = quiet"). The reason names the last motion: "Night time, last motion inside at 00:12".

### Added
- **Short way out:** motion inside → a door or window opens → motion outside (a new "on", or a slow outside sensor that is still on). While the person is outside the house stays "home – somebody briefly outside". Coming back through the same opening within 30 min (option `short_exit_minutes`) is an info, no alarm – unless somebody came through another entrance in between. Option `short_exit` switches it off.
- **Rate incidents:** Safety → Incidents has buttons on every card – "It was me / us" (person optional), "Visitor", "Pet / disturbance", "Don't know", "Really suspicious" – and an optional name ("Smoking break"). The same as push buttons on the window alarm and as the HA event `bifrost_rate_incident` (`incident`, `verdict`, optional `person`, `name`). Rated incidents are explained, filterable and can be changed. "Me" and "visitor" are learning labels (somebody was home). The false-alarm rate is shown; from 60 % (at least 5 ratings) the guard gets quieter and says so.
- **Named patterns and known exceptions:** the same pattern again shows "looks like 'Smoking break' (confirmed 3×)" and scores lower. After 3 confirmations Bifrost proposes a narrow exception (this opening, this time of day, only after a way out from inside) – visible and deletable under "Known exceptions". An exception never explains an entry without a way out from inside.
- **Slow motion sensors:** the typical on time is learned per sensor. An outside sensor that is still on when a door or window opens counts as approach. "Stuck?" only when a sensor stays on more than 3 × its own 90th percentile and more than 30 min.
- **Inside, outside, transition from the house map:** a placed sensor takes its side from its own floor's map (inside room or hull → inside; outside room → outside; a room marked "transition" → transition). Without a place: the owner's choice per area, an HA area label `inside` / `outside` / `transition`, an outside floor (name or `mdi:tree`), a room of the area on a map, the area name, or the area's placed sensors. Learned behaviour only fills gaps; a contradiction becomes a question. Transition counts as approach, never as "somebody inside". Setup → Signals shows every sensor's side with its source and lets you choose the side per area; rooms can be marked "transition" in the editor.

## [0.32.1] – 2026-12-02

### Changed
- **`sensor.bifrost_home_status` says "unclear" instead of "unknown"** when Bifrost is not sure. Home Assistant reads "unknown" as "no value". The bridge shows the states in the language of Home Assistant (German or English). Automations that test "unknown" must test "unclear" now.
- **The option `use_learning` is gone from the app options.** It was never read; Bifrost always learns.

### Removed
- Unused code: old trust, pattern and calendar-statistics store functions, three unused helpers, the API routes `/api/correct/candidates`, `/api/layout/reset` and `/api/map/reset`, and five unused UI functions. Nothing changes in the app.

## [0.32.0] – 2026-12-02

### Added
- **One 3D house:** `elevation_m` and `height_m` per floor (defaults: level × 2.8 m, 2.5 m); `to_house` / `to_floor` with the same turn rule as the dashboard card; "Suggest the position" puts the stairs of a floor on the stairs below and shows the deviation; a warning when stairs do not line up; the floor below shines through in the editor.
- **3D view** of all floors on the live map: stacked, slightly pulled apart, turn in 90° steps, tap a floor for its 2D map.
- **Motion sensors with coverage:** mount (ceiling circle or wall cone with direction, angle and range), cut at walls, through doors and open walls; shown in the editor; a hint for motion sensors that are not placed.
- **Locating as a probability map** (`gridloc.py`): every cell of the house and the garden is scored with a path-loss model (3D distance, ceiling and outer-wall loss by construction), a robust Student-t likelihood, "not heard" as information, a forward filter (walking speed, floors only on stairs, inside ↔ outside near doors) and motion sensors as soft anchors for every device whose own signal fits (most likely assignment, never exclusive, never guessed). Results: floor and room probabilities, best cell, uncertainty, "on the stairs", reasons. Method automatic / classic / probability map; automatic compares both over the calibration points (leave one out).
- **Garden:** cells up to 15 m around the house (setting 0–40 m), the side of the house from the gateways that hear the device.
- **Self-learning:** transmit strength per device from the strongest values over days; a gateway that is the strongest almost everywhere gets a damping proposal; clear anchor moments become weak calibration points.
- **Live map:** a probability cloud per device, the uncertainty circle, a hint when a device is probably on another floor, and "Why here?" (gateways that hear it, gateways that do not, the anchor, floor and room probabilities).
- **Minimap** (House → Bluetooth): expected error per cell and the top 3 places for one more gateway with the gain in floor hits and metres.
- **Hot water and showers:** pick the hot water outlet and return sensors in Setup → Signals; a draw of at least 4 min plus a humidity jump in a bathroom within ±10 min is a shower and counts as "someone is home" for 20 min; hot water alone is a weaker hint; circulation pulses (learned as a timer) and thermal disinfection are ignored. The events appear as named steps.
- **Dashboard card:** the jacuzzi is a box on the ground (about 0.95 m), the pool lies in the ground.

### Fixed
- **Old source outages found afterwards:** outages from before 0.28.1 (Loxone or HA restarts) are rebuilt from the stored gap events with the live rule, marked "reconstructed" and kept for the 60-day learning window. Their gaps no longer show as "unavailable" hints of single sensors in Setup → Optimizations; a sensor that drops out on its own keeps its hint. Setup → Outages shows how many were rebuilt.

## [0.31.0] – 2026-12-02

### Added
- **Plan editor:** all tools visible in four groups (Draw, Openings, Place, Tools); eight handles on every selected rectangle; dashed guide lines when an edge lines up with another room; a context menu on right click or long press (copy, rotate, hide, delete); a draft in the browser for 7 days with "Load draft" after a reload and a warning before the page closes; bigger room names; a 3D preview; a button that folds the side pane on a phone; drag the empty map to move it when zoomed. Lamps, LED strips and devices are entities and cannot be copied.
- **Furniture with water and a car:** pool and jacuzzi (linked to the pump switch) and a parking space (linked to the car tracker or a binary sensor).
- **Dashboard card:** water moves while the pump runs and shows its temperature; the car shows on its parking space when it is home; the outer walls of the entrance floor glow at night while the alarm recommendation is "shell"; a visitor sign at the front door during a visit or after a ring with the door open; room warnings "window open, heating on" and "light on, nobody there" (30 min); a switch button in the popup of a light. The card switches nothing else.
- **Options:** `bluetooth`, `doorbell_push`, `window_left_push` and `visit_quiet_minutes` are declared in the app options.

### Fixed
- `sensor.bifrost_person_<id>` is written once per run; `person_entities: false` is respected for `person.*` too.
- Sleep words are whole words everywhere: "bedroom" or "Weihnacht" is no sleep mode any more.
- The daily score forgives a few minutes of delay at an arrival, like hindsight does.
- Raw Bluetooth tracker changes are no longer stored as edges; only the learned "last seen" edges count, never for foreign trackers.
- An unavailable distance or RSSI sensor no longer counts as "seen". A new tracker seen only far away is "unknown", not "home".
- A phone resolved by Private BLE Device is matched by its current address.
- A vague Bluetooth advert no longer replaces a known label (Apple, iBeacon …).
- `binary_sensor.bifrost_suspicious_entry` respects the suspicious entry level for Bluetooth moves too.
- With `publish_entities: false`, zone, location and window entry entities are not written any more.
- `people_home` lists each person once.
- New data-rate sensors (rx/tx per network client) are no longer reported as new signals.
- Two missing texts in the UI ("saved", main menu).

## [0.30.0] – 2026-12-02

### Added
- **Holiday mode with a visitor.** While a person has switched on the away / holiday mode (e.g. "house in deep sleep" in Loxone), every entry is a visit – never a suspicious entry.
  - The access code names the visitor, if known.
  - A door opening during the visit followed by 10 min without motion or manual use: the visitor has left. The house counts as empty again, and a push says "The visitor left at 14:32 – the house is empty again."
  - Motion more than a minute after the door means the visitor is still inside. Still activity 60 min after the last door: one push "still there?".
  - `binary_sensor.bifrost_visit` is on while a visitor is in the house. The Status tab shows the visit.
  - Bifrost never arms or disarms anything: Loxone arms the alarm from "empty confirmed" and the alarm recommendation.

## [0.29.0] – 2026-12-01

### Added
- **Fresh air:** a CO₂ or eCO₂ sensor (e.g. on an ESP32) above 1000 ppm says "air the room", above 1400 ppm "air it now"; the hint ends below 900 ppm. `sensor.bifrost_fresh_air` lists the rooms; the dashboard card shows a sign in the room.
- **Windows left open:** when the house turns "away" or "asleep" with open windows, `binary_sensor.bifrost_window_left_open` turns on, and a push goes out while everybody is away.
- **Switch a signal off for a test:** each signal with a finding of the sensor check shows its reason and a button "Switch off for a test". A signal switched off this way keeps the reason in plain words and a button "Switch on again".
- **Pets in one card:** the pets card lists every motion sensor in use, by room – tick where pets get.
- **Plan editor:** search in "Not placed yet"; hide any device (not only lights); bedside lamp; spot group (one light, several spots); furniture with a device – mirror cabinet and nightstand with their light, TV board with its TV; "Duplicate"; the size of the selected room or furniture on the map; Ctrl+Z / Ctrl+Y, Ctrl+D, Delete, Esc; zoom with Ctrl + mouse wheel or a trackpad pinch.
- **Dashboard card:** night and dusk from `sun.sun` (outside gets dark, lit windows glow outside); rain or snow outside from the weather entity; closed blinds darken their room; a moon on the beds while Bifrost says "asleep"; a swinging bell at the front door after a ring; the TV on a TV board flickers while it plays; a mirror cabinet or nightstand glows with its light; spot groups; a short flight between floors.

## [0.28.1] – 2026-12-01

### Fixed
- **Restarts of a source no longer look like activity or access.** A Loxone save restarts the Miniserver: all its entities are "unavailable" for up to a minute and come back with their old value.
  - The same value after a gap is no edge and no access. A real change during the gap counts once.
  - The old "last user" text, a restored event time stamp or a change of an attribute only is no new access any more.
  - One door with three access entities (event, user text, "access ok") counts as one access.
- **Sensor doctor:** gaps that belong to an outage of the whole source no longer count for the single sensor. A sensor that drops on its own gets a hint from 5 drops or 30 min per day, with the numbers in the text.
- A gap no longer ends a mode (e.g. "away") and never reaches duplicate detection or the live view.

### Added
- **Outages of a source:** 5 or more entities of one integration (or half of them) that go away within 10 s are one outage. An HA restart is an outage too.
  - Bifrost keeps its last decision, 10 points less sure, and never says "empty" or "empty confirmed" while a source is out.
  - After 10 min without return it is a normal data gap. An outage of the access system longer than that sends one push.
  - Setup shows the outages of the last 24 h and 7 days per source. Minimum entities, time window and hold time are settings.
- **Sensor check** (Setup): every 6 h Bifrost checks each signal in use – does it help, is the category right, does it do harm. It finds sensors that fire while the house was certainly empty, presence groups, timers, windows marked as doors, outdoor motion, signals that say nothing and signals without information. Each finding has its numbers and one button; "Not right" hides it.
- **Doorbell:** a ring is "a visitor at the door". A door that opens up to 2 min later is a visitor, no suspicious entry. While everybody is away, a ring sends a push.

## [0.28.0] – 2026-11-30

### Added
- **Plan editor like a configurator.** The tool bar is at the top. On the right is the context: the rooms of the floor with their devices, "Not placed yet", furniture and the details of what you select. On a phone the context is below the map.
- **Drag and drop.** Drag a device from "Not placed yet" onto the map. On a phone, tap it and then tap the map.
- **Lamps and LED strips.** Every light of Home Assistant can go on the map. A lamp is a ceiling lamp, pendant, floor lamp or spot. "As an LED strip" turns a light into a line of 2 to 20 points at the ceiling, on the wall or on the floor. "Round the room" lays it once round the room; every point stays movable. Lamps and strips glow in their real colour and brightness, in the app and in the dashboard card.
- **Furniture.** Kitchen row, kitchen island, dining table, sofa, bed, wardrobe, desk, bathtub, shower, WC and wash basin. Drag a piece into a room. The corner handle sets the size, "Rotate 90°" turns it. In the 3D styles furniture is a low block at its real height. Furniture never counts for any logic.
- **Hide a light.** A light you hide shows on no map and never counts as "light on". Light groups never count as a lamp.

### Changed
- **Nothing is placed by itself any more.** Devices of an area wait in "Not placed yet". "Place all in their room" stays under "Device".
- **Open a wall with one tap.** Tool "Open wall", then tap the wall between two rooms: the whole wall opens. Tap again to close it. Drag along the wall to open only parts.
- **Dashboard card, room names:** in the 3D styles on the inside of a far wall (an inner wall when it is almost as good), in one colour for all rooms and in one size (the size most names fit). A name that does not fit gets smaller.
- **Dashboard card, room values:** one plate per room with temperature (in its colour), humidity and power. In the 3D styles it sits in the far corner of the room.

### Fixed
- The details of a selection no longer cover the map. The resize handle at the bottom right of a room is always free.
- A light group or a status light no longer shows a room as "light on" when you hide it.
- A test no longer fails at night ("asleep" instead of "home" in guest mode).

## [0.27.4] – 2026-11-30

### Fixed
- **The app finds the Bifrost Bridge again by itself.** After a restart of Home Assistant, the maps and Bluetooth stayed empty for a long time.
  - One link now serves Bluetooth, the dashboard card and Bifrost's own entities. The app checks the bridge at its start.
  - When the bridge is not there, the app tries again after 5, 10, 20, 40 and then every 60 s. It never gives up.
  - After each new connection, the app subscribes again and sends the map, the live dots and all entities at once.
  - A Bluetooth stream without data for 120 s counts as lost, and the app connects again.
- The bridge ends its open connections when it is reloaded. Before, the app could wait on a silent stream forever.
- No more "_2" entities: once the bridge carries Bifrost's entities, a failed write waits for the next connection. It never goes to MQTT or the REST API.

### Changed
- **MQTT is not used any more once the bridge carries the entities.** It is not even started. The safety entities become unavailable by themselves while the bridge is away, which is the safe side.

### Added
- Log lines "Bifrost Bridge connected (version, gateways)", "Bifrost Bridge lost: reason – reconnect in x s" and card channel errors as warnings.
- Status tab: the banner "Bridge not connected – maps and Bluetooth are missing" with the time of the next try.
- `binary_sensor.bifrost_bridge_connected`: the bridge itself shows whether the app is connected (on/off). It stays correct when the app is gone.

## [0.27.3] – 2026-11-30

### Added
- **Only lights that are on** (dashboard card, settings → Content → Lights): lights that are off are not drawn at all. The option `lights: on_only` sets it in the card. Default: all lights, as before.

### Changed
- **Room names**: they no longer look like devices.
  - Dashboard card, styles Modell and Stockwerke: the name is written on the wall of the room that faces you. It follows the wall and gets smaller or hides when it does not fit.
  - Dashboard card, styles Aurora, Glas and Rückblick, and the app's live map: the name is written on the floor of the room in large, faint letters.
  - The room info (people, °C, light %) stays, without the name.

## [0.27.2] – 2026-11-30

### Added
- **Width per door and window**: select a single door, window, garage door, sliding door or gate in the plan editor. Enter its width in cm (40–600 cm) or drag the handles at both ends; the width snaps to the editor grid. A new item starts with door 90 cm, window 120 cm, double door 160 cm, garage door or gate 250 cm.
- The live map, the plan editor and the dashboard card (all five styles) draw every door and window at its own width. The app sends the width to the card through the Bifrost Bridge.
- **Blinds belong to their window**: pick the blind (cover) in the window's settings. A blind with the same name as the window contact in the same area is linked by itself. The blind shows on its window in every map.
- **Dashboard card zoom**: buttons + and −, pinch, Ctrl + wheel and a fit button; drag to move when zoomed in. Each card remembers its zoom in this browser. Option `zoom:` sets the start value.

### Changed
- Blinds that were placed as own devices move onto the nearest window in the same room (within 1 m). The others stay and can be linked in the window's settings.
- Sensors, lights, media and climate devices with an HA area appear in their room by themselves. Drag a device to the exact place and save. The place buttons are only left for gateways, doors and windows, and blinds.
- The device list in the plan editor shows only the devices of the floor you edit. "Show all" shows the others.

### Fixed
- Dashboard card: the "Content" tab of the settings showed rows cut off; the whole sheet scrolls now.
- Dashboard card: outdoor areas and their names were cut off at the right edge; the whole drawing fits into the card.
- Dashboard card: Bluetooth bubbles and blind labels no longer overlap each other or room names.

## [0.27.1] – 2026-11-30

### Changed
- **Windows are safety only**: a window never counts for home or away (live decision, learned scale, hindsight). A window that opens while the house is empty or probably empty is an incident (high) with a push. Bifrost switches nothing.
- **Alarm recommendation "shell"**: only while Bifrost says "asleep" – never in the evening before. A short wake-up at night (less than 20 min) keeps it; longer activity, somebody leaving or the end of the learned night ends it.
- **Mode "away"** switched on by a person is a strong hint for "empty" (never a proof). Activity after it makes Bifrost careful again. A mode switched by a schedule or an automation never counts.
- **Door questions**: your answer now counts – as a strong hint (like 20 observations). Only many new openings that clearly show another role change it again.
- **Entities through the Bifrost Bridge**: when the bridge 0.27.1 is installed, Bifrost removes its MQTT entities once and publishes everything through the bridge with the same entity ids. Safety entities expire there, too (fail closed). MQTT stays as a fallback in this release only. A missing bridge is a red suggestion.
- **Pattern entities** have a fixed key from the pattern id: renaming in Bifrost or Home Assistant keeps the entity and your automations. Switched off in Bifrost, the entity is removed from Home Assistant. A name you give it in Home Assistant shows in Bifrost.
- **Arriving soon**: typical arrival times show as "arriving soon" (attribute `arriving_soon` of `sensor.bifrost_home_status`). Information only – never "empty".

### Removed
- Option `use_learning`: Bifrost always learns. An old value in the options is ignored.

### Fixed
- Typical times were lost after a restart (weekday stored as text).

## [0.27.0] – 2026-11-30

### Added
- **Floor maps on a Home Assistant dashboard**: the Bifrost Bridge brings the card `custom:bifrost-floor-card`. Add it to any dashboard, also on a wall tablet and in the HA app.
  - Five styles: Aurora, Glas, Modell, Stockwerke and Rückblick.
  - The gear opens the settings: Look (style, light/dark, turn 90°), Content (layers and presets) and Floors.
  - One icon per sensor: a coloured disc with a white symbol. Lights show their real colour.
  - Windows and doors: closed calm grey-blue, open red, tilted orange. Alarms are always red; the icon tells the kind.
  - The protection state comes from one entity (shell = violet hull, armed = red hull). Bifrost only reads it.
  - The data comes through HA's own WebSocket for the logged-in user. There is no extra port and no token.
- **Bigger maps on a tablet**: from 700 px on, the House tab uses up to 1600 px. One floor per row; the switch "Floors side by side" keeps the old layout. A map uses at most 80 % of the screen height.
- **Grid on the live map**: lines every 1 m and 0.5 m. The switch "Grid" is on from 700 px on.
- **Full screen for the live map**: one floor fills the screen. Swipe or use the arrows for another floor. Esc closes it. Tap a dot to see its details. The screen stays on where the browser allows it.
- **Plan editor**:
  - Grid steps 10 cm, 25 cm, 50 cm or free.
  - A magnet snaps an edge to another wall within 15 cm.
  - Arrow keys move the selection by 1 cm (10 cm with Shift).
  - Bifrost finds gaps under 15 cm between rooms and closes them with one button.
  - Door type per door: swing, sliding, double or gate; hinge left or right; opens inwards or outwards; width.
  - Floor position (More → Floor position): turn and move a floor until it lies over the floor below.
  - Open walls (More → Edit walls): an open kitchen can be two HA areas but one real room. Open wall pieces are not drawn.

### Changed
- Two areas joined by an open wall count as one real room: motion in both is not counted as two people, and a Bluetooth device changes between them with one confirmation less.
- The Bifrost Bridge needs the HA integrations `frontend` and `http` (both are always part of HA).

## [0.26.2] – 2026-11-30

### Fixed
- **Learning stopped every few hours**: all-day calendar entries are dates without a time zone and crashed calendar learning. Everything after it (routines, timing, suggestions, the inbox) was never learned. Dates now mean local midnight, and every learning step runs on its own. A failed step shows as a red suggestion.
- **Learning blocked the decision**: learning now runs in its own thread, never twice at the same time. "Learn now" starts it and the page waits until it is done.
- **"Empty confirmed" after a restart**: after an MQTT reconnect or an HA restart Bifrost replayed a cached "on". Fail-safe now also writes "off" into the cache, and a reconnect never replays "on" while Bifrost is failed safe.
- **Alarm recommendation** fails closed like the safety entities ("off" on start, stop, error and a hung loop; it expires).
- **Reconnects** after a few HA restarts waited 120 s each time. The wait now resets after a working connection, and one bad event never closes the stream.
- **Bluetooth zones** switch off when the bridge drops; two zones with the same name on two floors get different entities.
- **Rules no longer say "unclear" because of data health alone**, and a hard rule (sleep switch, guest mode, proof) is never made "unclear".
- `sensor.bifrost_expected_return` sends no invalid "unknown" any more; `all_reasons` uses the language of the state.
- A pattern entity that cannot be computed never breaks the evaluation; a vanished pattern turns "off".

### Added
- **Two kinds of suggestions**: red "Blocks Bifrost" and "Improve". Every card shows the room, the state, what Bifrost saw and what happens when you apply it. New checks: learning stopped, pets set but every sensor counts as "pets reach it", a person's source almost never home, a mode switched by a timer, a person's sleep switch counted for the whole house, a mode on for over 24 h, motion stuck on, no entrance after 7 days, no signal free of pets, data health below 90 %.
- **Probably away**: the learned scale may say the house is empty when the rules cannot tell. It shows as "probably away" until the release gate is passed, then as "away". It is judged as strictly as "away".
- **Floor or zone presence groups**: a motion signal that stays on for long keeps counting for "home", but no longer keeps the night awake.
- **Pets per floor**: "pets reach this floor" for all motion sensors of a floor at once.
- **Routines "almost there"**: plans that are seen often but are not precise enough yet are kept as candidates.

### Changed
- **People without a device** never block "away"; the house sensors decide. For "empty confirmed" Bifrost then needs a seen exit after the last entry.
- **Pets**: with every device away, motion where pets get is no person. In hindsight such motion is weak, so a pet no longer turns a whole absence into "home". Pet motion does not wake the night.
- **Modes count only when a person switched them.** A sleep switch of one person or a group is a hint for them, not the house's sleep mode.
- A light that goes on within 2 s after a motion sensor counts as automation, not as a person.
- **The learned scale uses more signals**: off edges (light off, door closed, TV off) and "in use" jumps. PV, battery, grid, heat pump and wallbox never count.
- **Routines**: off steps count; a plan is judged only where its goal was possible; bedtimes come from three quiet hours at night, not from Bifrost's own "asleep".
- **Everyday life**: episodes last at most 30 min (each pattern keeps its own time), re-learned patterns keep their id, robots and Bifrost's own entities are never learned, entry and exit are different steps.
- **Suggestions no longer propose** switching off windows, rare doors or robots, or making a person's sleep switch the house's sleep mode. Answered questions no longer block new ones.
- The echo guard records only the entities other systems act on.

## [0.26.0] – 2026-11-30

### Fixed
- **Asleep without a sleep switch**: at night Bifrost said "home" instead of "asleep" when no sleep switch was on. Now "home" becomes "asleep" when the learned night window and 30 min without motion inside make "asleep" likely (at least 70 %). Motion inside wakes the house again.
- **Bluetooth trackers that keep "home"**: an iBeacon or BLE tracker can keep "home" for hours after the device left. Bifrost now judges every Bluetooth tracker by "last seen" (see Added).
- **Signals list**: the list was slow with many signals. Translations are cached, the list shows 80 rows at a time with "Show more", and the search waits until you stop typing.

### Added
- **Daily scorecard**: every learning run compares what Bifrost said in the last 24 h with what hindsight knows for sure – right, wrong "empty", wrong "home", unclear. Shown on the Status tab and as `sensor.bifrost_score_24h` (% right).
- **Golden days**: whole days and nights are replayed through the real pipeline in the tests. A change that makes a day worse fails. `tools/record_golden.py` records an anonymised real day from a copy of your database.
- **State with a memory**: the Status tab shows since when the state holds and the last changes with their reason. Falling asleep needs 5 min of "asleep"; a short "unclear" dip keeps "home". "Away" and "somebody is here" always count at once.
- **Bluetooth trackers by "last seen"** (Setup → Signals): last seen from the Bifrost Bridge or the tracker's own distance and signal sensors, never from the tracker state.
  - Not seen for longer than the timeout (default 3 min, per tracker) = away.
  - The distance rose over 10 m and then the signal stopped = "probably left", after 60 s.
  - Foreign devices (for example a neighbour's car with the same beacon UUID) are learned or marked by you and never count.
- **Numbers relative to their own normal**: power, data rate, CO₂, humidity, water and counters. Bifrost learns the normal of every number (3 days) and creates "in use" when a value is clearly above it. This helps patterns and hindsight. Servers and phones never count. A switch "Numbers in the live decision" (off by default) lets a TV or laptop in use count like media – it can only prevent "empty".
- **Alarm system in both directions**:
  - `sensor.bifrost_alarm_recommendation`: off / shell (everybody asleep for 15 min, no motion) / armed (= house empty confirmed).
  - Setup → Signals → Alarm system: pick the entity with the real state and the entity "switched by". Only a change by a person is proof: armed = the house was empty, switched off = somebody came home.
  - Bifrost never writes the real state and never disarms anything.
- **How Bifrost uses a signal**: every row in the Signals list says it in one line – counts directly, only for patterns, number with its normal, or not used.
- **People**: everything assigned to a person shows with a readable name, also signals that only show "home" (for example a laptop).

### Changed
- `service.py` is split into parts (house map, Bluetooth, Bluetooth freshness, publishing) without a change in behaviour.
- Data rate sensors are suggested as signals (servers and network devices are ignored).

## [0.25.4] – 2026-11-29

### Added
- **List below the live map**: everything the map shows, grouped by floor and room – people, Bluetooth devices and the placed sensors with their state.
  - A row opens with details: why this room, accuracy and method, strongest gateway, number of gateways, last heard, HA room.
  - Filters: All · People · Fixed · Changing · Sensors.
  - A tap on a row makes its dot pulse on the map; a tap on a dot opens its row.
- **Room from HA**: Bifrost now stores the HA area of Bluetooth devices, not only the name. A fixed device with an HA area shows in that room; the measured room shows as a check. If both differ for 10 min, the row says so in orange.
- **Fixed devices as a reference**:
  - **Placed on the map** (plan editor, tab Bluetooth): the device becomes a calibration point at its exact spot. Bifrost keeps it fresh (median of the last 6 h) and uses it like a manual point. The row shows how far from its spot it is measured; if that jumps for an hour, Bifrost asks "Was this device moved?".
  - **HA area only**: a room fingerprint per room (median per gateway over 7 days). It is a second opinion for the room of moving devices, a drift check per gateway, and fills gaps in the gateway offsets.
  - Only good references count: fixed address, ≥ 2 gateways, known for a day, not switched off. From three devices in a room on, a device far off the room's median is left out, with the reason.
  - A switch per device: "Use as a reference".
- **Check values** above the list: "7 of 9 fixed devices in their room" and the median error of placed devices.

### Changed
- The plan editor's Bluetooth tab lists fixed devices with their HA room first, sorted by room.

## [0.25.3] – 2026-11-29

### Changed
- **Gateways at the same place count as one place**: placed gateways on one floor at most 0.5 m apart form a group.
  - Locating uses the mean of the group's values. If one member hears nothing, the other one counts alone.
  - The centre calculation takes the 3 strongest places, not 2 gateways of one box. The shown accuracy depends on the number of places.
  - The fingerprint merges the live values and the calibration points the same way.
  - The gateway list says "same place as …"; the map shows "2×" at such a gateway.
  - Old calibration points stay valid. Positions near a group can move a little.

## [0.25.2] – 2026-11-29

### Changed
- **One gateway entry per real receiver**:
  - Only devices with their own MAC or Bluetooth address and without a parent device are gateway candidates. The three phases of a Pro 3EM no longer show as three gateways.
  - A receiver goes to its HA device by the device ID (when HA gives it), else by the MAC: +2 first (ESP32 Shellys), then +0, then +1. +3 is no longer a match.
  - A matched receiver is not offered again as its own entry.
- **HA names for gateways**: the gateway list, the map and the device rows show the HA device name and area. The name the receiver reports shows only when no HA device matches.
- A gateway placed under either ID counts as placed and is no longer listed under "not placed yet". A gateway already placed keeps its place.

### Fixed
- **Renames reach Bifrost**:
  - A rename in HA (device, entity or area) starts a new scan 10 s later, not only once a day.
  - A gateway renamed in HA arrives through the bridge at once.
  - A Bluetooth device that sends a new name shows it. A shortened advert still never replaces the full name.

## [0.25.1] – 2026-11-29

### Added
- **Bifrost Bridge logo**: the integration brings its own icon and logo (light and dark) in `brand/`. Home Assistant 2026.3 or newer shows them; older versions show the placeholder.
- **Bridge diagnostics** in House → Bluetooth: messages and values received, values taken, age of the values, reconnects and the last error.

### Fixed
- A short break of the bridge stream no longer empties the device list.
- One bad value no longer stops the bridge stream; Bifrost drops only that value.
- An error while locating is now shown and logged as a warning, not hidden in the debug log.
- **German on iPhone**: category names and the area and integration filters in Setup showed in English in the native picker. They are now translated when the page is built.

## [0.25.0] – 2026-11-29

### Added
- **Bifrost Bridge** – a new Home Assistant integration in the same repository (HACS → Custom repositories, type Integration):
  - It reads the Bluetooth values of every gateway, not only of the strongest one.
  - It sends a snapshot, then only the changes, every 0.5 s (0.25 s as an option).
  - It sends the real advert time, so Bifrost knows how old each value is.
  - It reads only, creates no entities and sends nothing out of Home Assistant. Its WebSocket commands need an admin user.
- **Bridge state** in House → Bluetooth: missing, not set up, old version, error or connected, with the steps and a *Check again* button. Overview and Setup show a short hint while Bluetooth is on and the bridge is not connected.

### Changed
- **Bluetooth needs the Bifrost Bridge.** Without it, locating, calibration and Bluetooth signals are off. Saved calibration points and placements stay stored.
- A value disappears at once when the bridge says the gateway no longer has the device.
- The gateway count comes from the bridge's gateway list, as in Home Assistant.
- In *fast*, the map follows within about 1–2 s.

## [0.24.0] – 2026-11-29

### Added
- **Noise sources** – a new special category (orange):
  - Robot vacuums and mowers go there straight from the scan.
  - While one runs, Bifrost learns which motion sensors it triggers. Motion only there is *Unclear*, never "home" for sure and never "empty".
  - Hindsight leaves those motions out, so a cleaning robot no longer breaks an empty stretch.
  - Before anything is learned, any motion-only moment while it runs is *Unclear*.
- **Proofs** – a new special category (lime), set only by you:
  - You choose which state proves *away* or *home*, e.g. a mode "away" pressed when leaving.
  - Never weighed in the evidence balance; certain in hindsight.
  - Live, Heimdall still checks: activity after the proof or a phone at home makes it *Unclear*.
  - A proof that follows Bifrost (echo) does not count.
- **Special categories in colour**: operating modes violet, proofs lime, noise sources orange, access cyan – row edge and filter chips in Setup.
- **Bluetooth moves while everyone is away**:
  - a known device (bound to a person) moving from room to room means somebody is home – no "empty", and one push for family devices;
  - an unknown device with a fixed address moving inside raises *suspicious entry* (source bluetooth) with a push.
  - Only with ≥ 2 gateways, the old room held ≥ 30 s and a motion sensor nearby; otherwise info. A rotating address is info only.
  - A device still for 24 h triggers one question: "fixed device? hide it on the live map".
  - Setting *Moves while away*: off / info only / normal.
- **Push for strange patterns** (Setup → Notifications, on by default):
  - a short message for an unexplained entry, a contradiction, a rare time or a missing routine;
  - rare/missing not between 22 and 7 h, at most 5 a day.
- **Gateway diagnostics**: every gateway shows "last heard" and adverts per minute; a warning names gateways silent for 10 minutes and says where to check in HA. The "types" line shows device types instead of long names.
- **Plan editor**:
  - zoom buttons and two-finger zoom/pan;
  - full screen (Esc or ⛶ to leave);
  - arrows to nudge a selected room rectangle, device or door/window – doors and windows only along their wall.

### Changed
- **Simple language**: long hints are short sentences now, English hints use active voice, and Bluetooth receivers are called *gateways* everywhere. A new `GLOSSARY.md` lists one word per thing.
- **Operating mode: other** is the new name of *Operating mode: Bifrost learns* (user feedback) – it is for every other mode; what it does stays the same.
- **Who set it**: a change made by an automation or a timer is marked, also for select helpers. Operating modes changed that way are never learned from; only a person's change counts.
- **When Home Assistant does not answer** (e.g. while it restarts): a clear message with the time since then, a new try every 10 s instead of every update interval, and the last result is shown greyed out as *Out of date*. Bifrost never says "empty" meanwhile.

## [0.23.0] – 2026-11-29

### Added
- **Window while everybody sleeps – the order decides** (user feedback):
  - motion inside first, then a window opens → fine (somebody inside opened it);
  - the house was quiet, a window opens, then motion inside → **alarm**: a push, an entry in *Incidents* and `binary_sensor.bifrost_window_entry` on for 30 minutes;
  - a window opens in a quiet house and nothing follows → a push, no alarm.
  - Applies to windows and to doors that are no entrance. With pets, motion before the window at sensors pets reach does not count as a person; motion after it still raises the alarm. Bifrost only reports – the siren is up to an automation.
- **Every everyday pattern can become an entity**: sequences, phases, weekly rhythms, couplings and timers get the same switch *Create entity* as routines (`binary_sensor.bifrost_everyday_…`). The entity is on while the pattern is happening – a phase in its hours, a sequence or a timer around its usual time, a coupling while B is expected after A. The attributes hold area, times and days.

## [0.22.1] – 2026-11-28

### Added
- **Saving a map cuts away the empty margin** (user feedback): only rooms, outside areas, zones, stairs, doors/windows and devices stay, up to the edge (0.25 m grid). Everything moves along – plan pictures and this floor's Bluetooth calibration points too; *Versions* brings back the old size.
- **Pets** (user feedback):
  - *Setup → Language & maintenance → Pets in the house* (none / cat / dog / other). With pets, motion alone at sensors that pets reach is **Unclear** instead of *Home* – never *empty*.
  - Every motion sensor gets **Pets reach it** in Setup → Signals; switch it off for sensors mounted high or in closed rooms.
  - After *That's wrong* (it was empty), a chip **🐾 Pet** shows for 10 s. One tap gives the motion sensors of the last 15 minutes the blame (they learn faster, fading like every correction) and a pet mark; no tap changes nothing.
- **Any signal can belong to a person** (user feedback): *Assign devices* at a person has a switch **Show all signals** – operating modes ("sleep mode of …"), bed sensors, the light in their room and more. Such a signal is only a **hint**: on = the person is home, off says nothing (never "away"). Phones and trackers keep home/away as before. In Setup, *Belongs to* also shows for operating modes.

### Fixed
- Moving a sleep mode to a person failed with "this entity cannot belong to a person".
- "n new sensors found" counted ignored or disabled entities (hidden in the list) – user feedback: "11 new" but the filter showed none. It now counts only what is worth a look, *Have a look* clears the search and other filters so every new one shows, and the log names the new entities.
- Deselecting a filter in Setup → Signals no longer empties the list (same cause as the empty list fixed in 0.22.0).

## [0.22.0] – 2026-11-28

### Added
- **Third operating mode "Bifrost learns"** for all other modes of a house (party, cleaning, cinema, home office …): no fixed rule – it never blocks and never confirms "empty". Bifrost learns from hindsight whether it speaks for home, away or nothing, and the result shows in "How Bifrost calculates". For select helpers every option is its own signal ("House mode = Party"). Setup suggests helpers named "mode"/"Modus" (never included automatically).
- **Echo guard – Bifrost never learns from its own result**:
  - Bifrost remembers every change of its own binary entities. A mode or security signal that changes within 5 minutes after them (≥ 3 times, ≥ 70 % of its changes) "follows Bifrost" – for example a Loxone operating mode set from `empty_confirmed`.
  - Such a signal is never learned from (evidence, hindsight, patterns) and not used for the decision.
  - The entity shows "Follows Bifrost – not learned", and Bifrost asks once ("No – a person sets it" lets it be learned again).
  - An alarm armed away within 5 minutes after Bifrost's "empty confirmed" is no proof of "empty" in hindsight, unless a person used a code or NFC just before.
  - The release gate waits until every such signal is confirmed.
  - Operating modes and *Security* show a warning to use only states that a person sets.

### Changed
- The three mode categories are now called **Operating mode: someone home**, **Operating mode: away** and **Operating mode: Bifrost learns**.

### Fixed
- **Setup → Signals stayed empty** since 0.15: the menu kept its area in the same place as the area filter of the list ("0 of 20 entities"). A filter saved that way is cleaned up.

## [0.21.0] – 2026-11-28

### Added
- **Better Bluetooth names** (ideas from reading the code of the HA integration *Bermuda*):
  - a device that Home Assistant knows (device registry) shows its HA name, your own name first;
  - **company list** with about 4000 manufacturers from Nordic Semiconductor's *bluetooth-numbers-database* (BSD-3 licence, bundled – Bifrost never downloads anything); a specific brand beats generic ones (Apple, Google, chip makers); `tools/update_ble_ids.py` refreshes it;
  - the **longest name wins** – shortened adverts no longer overwrite the full name; control characters are removed;
  - **iBeacons** are recognised; their id stays the same when the address changes, so a beacon keeps one row and one calm position.
- **100 device symbols** on the live map and in the Bluetooth list, in the map's "Voll" style: a coloured disc with a white glyph, one colour per group (personal & computer, entertainment, tags & keys, sensors, household, health, mobility); unknown devices stay white circles. Bifrost picks the symbol from the Apple message type, words in the name, the Bluetooth service and the company id.
- **Short or full names** on the live map – a switch above the map (remembered in the browser). Short: the person, the HA name, a short model ("Flip 6", "AirPods"), brand + type ("Samsung TV") or the type; the same name twice in a room gets "·2". Full: the HA or advertised name in two lines.
- **Family devices** keep the teal disc but show the symbol of their device (iPhone, watch, earbuds …) with the person's name.
- **Room with a reason**: a device changes room only after 2 fixes in the new room or once it is 0.5 m inside it; the opened device shows why ("In Kitchen since 21:40 · 2 fixes there").
- **Gateway offset**: each gateway gets a dB correction learned from the calibration points (shown in the gateway list); it evens out loud and quiet Shellys where Bifrost estimates without enough calibration points.

### Changed
- **Calmer and quicker signal filter**: a device coming closer is followed at once, one moving away slowly (noise nearly always makes a device look further away); a single reading that would mean moving away faster than 3 m/s is limited.
- A gateway not heard for more than 10 s no longer picks the floor or the strongest gateway.
- When a phone (IRK) or iBeacon changed its address, only the current one is listed – no double rows for two minutes.
- **Smaller accuracy circles**: the circle now shows the spread of the matching calibration points (at least 0.5 m) instead of 1.5 times it; without calibration it is 1.2–2 m instead of 2.5–4 m (user feedback: locating is better than the circle said).
- A phone known by its IRK but not assigned to a person is shown on the live map as a **phone with its name**, no longer as a white dot (user feedback).

### Fixed
- Three company ids were wrong, so these devices were never recognised by brand: Bose (0x009E), JBL/Harman (0x0057) and Tesla (0x022B).

## [0.20.0] – 2026-11-28

### Changed
- **New plan editor – tidy and easy**: instead of 12 tools and about 15 buttons on one page there is
  - a **top bar** with only the floor, ↶ ↷, ✕ and *Save* (✕ asks before discarding changes),
  - a **tool bar at the bottom** with five big tools: *Select*, *Room* (room or outside area), *Door/window*, *Device*, *More*,
  - one **sheet** at a time above the tool bar: *Device* lists every kind with "n not placed", places them all or one by one by tapping the map, and shows the devices on this map; *More* holds zone, outside area, stairs, hull, floor plan, map size, Bifrost's suggestion, versions, delete tool, grid and names; tapping a room, door or device opens its details with *Turn*, *Add a rectangle*, *Show as outside area* and *Remove*,
  - a **setup guide** above the map while something is missing – floor plan, rooms, doors & windows, devices, zones – "2 of 5 done", each step opens the right tool; can be hidden.

### Added
- **Measure a floor plan picture**: *Floor plan → Measure*, drag a line between two known points of the picture and type its real length – the picture gets the right size; the line's start stays in place, rotation is kept.
- **Grow or shrink the map per side**: *More → Map size*, + / − for top, left, right and bottom in steps of 0.25 / 0.5 / 1 / 2 m. Growing left or top moves everything along – rooms, zones, doors, devices, plan pictures and this floor's Bluetooth calibration points – so the house stays where it is; shrinking only removes empty space and says what is in the way.

## [0.19.2] – 2026-11-28

### Fixed
- **Doors and windows stay in the wall**: they only snapped to a wall when placed within 0.8 m of it, and moving them did not snap at all. Now placing and moving always puts them on the nearest wall, and they turn with it (vertical wall = 90°); a diagonal direction set by hand (45°/135°) is kept.
- **Bluetooth: every device shows how many gateways hear it**: *Heard by n gateways ▾* is now on every row (also *Heard by 1 gateway*), and opening it lists each Shelly/proxy with its signal strength – before, the button only appeared when two or more heard the device.
- **Older doors and windows turn by themselves**: ones saved before 0.18.1 on a vertical wall are drawn vertical and get the direction stored with the next save.

## [0.19.1] – 2026-11-28

### Fixed
- **"Home" with less than 70 %**: the result showed "Home" while the card said "only 66 % sure – below 70 % Bifrost stays careful". Now the rule holds everywhere: home, asleep and away are only named when Bifrost is at least 70 % sure; otherwise the state is **Unclear** – on the Overview and in Home Assistant (`sensor.bifrost_home_status`). For "home" the certainty is that somebody is there (home + asleep). Arriving and leaving stay as they are. Unclear never counts as empty.

## [0.19.0] – 2026-11-28

### Changed
- **Doors and windows are contacts on a wall**: a door/window sensor is no longer a free device with the door icon but a contact on the wall of its room, with its kind from Home Assistant's `device_class` – door, garage door, window or opening. Contacts placed as devices before are moved onto walls automatically when the map is loaded (a new version "Contacts moved onto walls"; restore brings the old state back). Drawn doors and windows without a sensor stay as they are.
- **Plan symbols in neon**: door = leaf with a quarter arc (orange), garage door = segmented bar (violet), window = double line (cyan), opening = bar (teal); they turn with the wall. On the live map a contact shows **open** (leaf swung open, glowing, "open") and *unavailable* (dashed).
- **Doors & windows go to the right wall**: windows and garage doors only on outer walls, entrance doors on an outer wall, other doors on the wall to the neighbour room Bifrost has learned paths to; several contacts of a room are spread over its walls, at least 0.75 m apart, never on the same point.

### Added
- **Info strip for the selected device**: name, entity, HA area, kind, state and since when, the room it stands in on the map – with a hint when that is not its HA area. Every symbol also has a tooltip.
- **Show names** (on while editing, remembered): a short name under every device and contact on the map.
- **List of the devices on this map** below the editor, grouped by kind with their room: a click selects the device on the map, a selection on the map highlights its row; devices of this floor that are not placed yet are listed with *Place*.

## [0.18.1] – 2026-11-28

### Added
- **Doors and windows can be turned**: on a vertical wall they now stand vertical by themselves; a selected door or window has a *Turn 45°* button (0° / 45° / 90° / 135°). The direction is saved with the map.

### Fixed
- **Bluetooth: only a few gateways "hearing" and few devices**: Bifrost keeps at most 1500 Bluetooth devices. When that was full it dropped every new device – and with it forgot that the gateway had just heard something, so most gateways looked silent. Now the gateway always counts as alive, and a full list makes room by forgetting the device heard longest ago.
- **The list filled up within a day**: Find My tags and devices with a non-resolvable private address change their address every few minutes but were kept like fixed devices for 90 days. They now count as changing addresses (forgotten after 15 minutes), and a fixed address that was only seen briefly is forgotten after an hour. Entries of this kind saved by older versions are dropped on start.

## [0.18.0] – 2026-11-28

### Fixed
- **"Bifrost's suggestion" deleted the hand-drawn map** of a floor without asking (rooms, zones, doors/windows, device positions, plan settings) – since 0.13. It no longer deletes anything: a dialog shows what would change, *Only add what is missing* is the default and *Replace everything* needs a second click; nothing is saved before *Done*, and the editor's ↶ undoes it. The old reset endpoints now keep a version instead of deleting.

### Added
- **Versions of the house configuration**: every saved change of a floor's map (save, suggestion, placing devices, import, restore) is a version with time, source and a short summary ("2 rooms changed, 5 devices moved"). The last 50 per floor are kept; pin and name versions to keep them for good. House → Configuration → *Versions* per floor: list, preview on the map, *Restore* (two clicks, creates a new version – nothing is lost) and a 10-second *Undo* bar. A map saved before 0.18 is kept as "State before versions" on the first change.
- **Put devices into their areas** – one button per kind in *Edit map → Place devices*: gateways, motion, presence, doors & windows, buttons, lights, blinds, access, media and climate sensors, each with the number that can be placed. Devices go into the room of their Home Assistant area (largest rectangle, 0.5 m from the edge, 0.75 m apart, on the 0.25 m grid; doors and windows onto a wall). Placed devices stay unless *Also re-place* is ticked; devices without an area or whose area is not drawn are listed with the reason.
- **Back up the house configuration** (Settings → Language & maintenance): export all maps, the calibration points and – by default – the floor plan pictures as one JSON file; import checks everything first (schema, picture type and size, 16 MB limit), writes each floor as a new version and keeps areas that no longer exist in Home Assistant as outside areas, listed in the report.
- API: `/api/map/suggest`, `/api/map/place`, `/api/map/place_counts`, `/api/map/versions`, `/api/map/version`, `/api/map/restore`, `/api/map/pin`, `/api/house/export`, `/api/house/import`.

## [0.17.0] – 2026-11-28

### Changed
- **"That's wrong" in one tap**: the owner only says what is true – home, away or asleep. Bifrost no longer asks which signal fooled it.
- **Bifrost finds the reason itself**: the signals that pushed the decision the wrong way at that moment share the blame by how strongly they pushed (without a learned evidence scale yet: the signals that changed just before). A signal blamed on three different days becomes a question (motion: disturbance?).
- **Corrections fade**: a correction counts ½ after the half-life – about 30 days while Bifrost has learned little, down to 7 days once the learning progress is full; under 10 % it no longer counts and Bifrost's own patterns apply. This applies to the trust of signals and trackers and to hindsight (a faded correction is a weaker truth). The release gate stays strict: a wrong "empty" blocks for 30 days.

### Added
- **How often Bifrost was wrong** (Overview → Bifrost): number of corrections (total, last 30 days), each correction with the reason Bifrost found and how much it still counts, and the signals that fooled Bifrost most with their remaining weight.
- API: `/api/corrections`.
- **Assign devices from the person**: People → *Assign devices* on each person lists phones, trackers, calendars and Bluetooth devices with a tick box and a search. It is the same assignment as in Setup – change it in either place; a device that belongs to someone else says so, and assigning switches an unused signal on.

## [0.16.1] – 2026-11-28

### Changed
- **Exact room frames while editing**: in *Edit map* every room – not only the selected one – shows its frame with square corners and without the gap to its neighbours, so edges can be laid exactly onto each other. After *Save* the rooms are drawn rounded and merged as before.

### Fixed
- **Stairs were nearly invisible**: they were drawn as a thin, half-transparent dashed line, so drawing one looked like nothing happened. Stairs are now a violet area with step lines.
- **Windows and doors were hard to pick**: the hit area was only the small bar (about 24 × 6 px on a phone). Each door and window now has a generous invisible hit area (about 37 × 26 px).

## [0.16.0] – 2026-11-28

### Added
- **Bluetooth positions: as exact as possible, without flicker.**
  - *Exact*: per gateway the median of the last 10 s plus a light filter (a single outlier – a body between phone and Shelly – does not count); a gateway that stops hearing a device fades out over 30 s instead of dropping out at once; the fingerprint match weights nearer calibration points more and lands between them; an error circle around the dot shows how sure the position is.
  - *Calm*: positions are refreshed every 2 s (before: only with the decision, every 30 s); the measured position is low-pass filtered, the dot only starts moving outside a dead band and then goes all the way at walking speed at most; a floor change needs agreeing results (or the old floor's gateways no longer hear the device).
  - *Smooth*: dots glide across the map with easing instead of popping up; a re-render continues the movement where it is; a floor change fades out on the old floor and in on the new one. Respects "reduce motion".
  - **Calmness** setting in House → Bluetooth: *Calm* (calmest map), *Normal* (default), *Fast* (for quick automations), each with a description.
  - Tests: noisy standstill (±0.6 m) shown within ±0.3 m, a 3 m move followed within 10 s, never faster than walking, no floor flip from one outlier, outlier and drop-out filters.

### Fixed
- Every floor map has its own id – before, all floors shared one, so room colours of later floors could come from the first floor.

### Changed
- **Rooms of several rectangles merge into one shape** on the map (Live, Configuration, Signal): touching or overlapping rectangles of the same room are drawn as one area with one outline and rounded corners – no more inner borders in an L-shaped hall. While editing, the rectangles stay separate so each one can be selected, moved and resized; they merge after *Save*.

- **A room can be shown as an outside area**: *Edit map → Draw room*, pick the room, tick *Show as outside area on the map* – e.g. a terrace that is a room in Home Assistant. It stays the HA area (its sensors and activity still show), but the map draws it dashed, leaves it out of the house outline (so the house has its real size) and never counts it as inside.

### Fixed
- **Bluetooth list: one row per device again**: devices of the same type (e.g. several iPhones without IRK) were wrongly grouped into one row. Now every device has its own row, and *Heard by n gateways* opens every gateway that hears this device with its own signal strength, strongest first. A short line counts the types (e.g. iPhone 3 · AirPods 1).
- **House outline (hull) only around the outside**: the hull was drawn as a thick border around every rectangle; with a floor plan picture (see-through fills) or gaps between rooms these borders showed as dark lines between all rooms. It is now one outline around the whole floor; gaps up to about 0.7 m are closed.

## [0.15.3] – 2026-11-28

### Fixed
- **Finer drawing grid**: rooms, doors and devices snap to **0.25 m** instead of 0.5 m (switch the grid off for 5 cm steps). The grid lines (every 0.5 m, stronger every metre) are now drawn over the rooms so you can line them up.
- **Rooms stay on the grid after saving**: the map was stored rounded to 0.1 m, which moved edges like 3.25 m off the grid; it is now stored to the centimetre.

## [0.15.2] – 2026-11-28

### Fixed
- **Changing a floor's size** (e.g. to 11 × 9 m) no longer leaves the rooms off the grid or outside the map: with *Stretch the drawing along* (on by default) rooms, stairs, hull, zones, doors, windows, devices and plan pictures are scaled to the new size, edges rounded to the grid so neighbouring rooms stay joined. Switch it off to only change the size. Calibration points are not moved – calibrate again after a big change.

## [0.15.1] – 2026-11-28

### Changed
- **Areas and sub-tabs look the same**: both rows are neon pills (the area row a little larger); the active one is tinted in the area's colour.
- **Floor plan picture size in %**: 100 % = as wide as the floor's map. The picture grows and shrinks around its **centre** (like turning), with fine buttons −10 % / −1 % / +1 % / +10 % and a field for the percentage; *Left/Top* cover the whole allowed range.
- **All floors at one scale**: 1 m is equally long on every floor map – a ground floor with its garden is drawn larger than a smaller upper floor.

### Fixed
- *Overview* and *Settings* were not marked as the active area.

## [0.15.0] – 2026-11-28

### Changed
- **Navigation with areas and sub-tabs**: six areas at the top – Overview, House, People, Patterns, Safety, Settings – each with its sub-tabs as a row of pills below, in the area's neon colour. Bifrost remembers the last sub-tab per area; every sub-tab has its own address (`#area/sub`), e.g. `#house/signal`. A sub-tab without content says so instead of showing an empty page.
- **Moved**: Bluetooth nearby (with the gateways that send nothing) from Setup to House → Bluetooth; Questions and Balance into Safety; the house map's own Live/Configuration/Signal switch is now the House sub-tabs; Setup is now **Settings**, split into Signals, Bifrost entities, Notifications, Suggestions and Language & maintenance.
- `tools/gui_check.py` checks every area/sub-tab.

## [0.14.0] – 2026-11-28

### Added
- **Everyday life** (Patterns tab): patterns beyond arriving, leaving and sleeping, found in the last 28 days on three time scales – **sequences** (steps in the same order within minutes; automatic follow-ups like motion → light are merged; only the longest chains are kept), **phases** (a room active for hours on weekdays or weekends), **weekly rhythm** (only on one weekday, e.g. cleaning on Tuesday), **couplings** (B follows A by a fixed delay, e.g. dishwasher after cooking) and **timers** (switch on to the minute – never counted as activity). Names are built from the facts (time, rooms, devices); rename or hide each one. **Different from usual today** shows a phase that did not happen or a device on far longer than usual. Random activity produces no patterns (tested); 110,000 events take about a second in the learning run.
- **Bluetooth gateways that send nothing**: Setup → Bluetooth nearby lists the Shellys and ESPHome devices that are not a gateway, with the reason – Bluetooth scanning switched off in HA (with the path), a model without Bluetooth (Gen1, battery devices) or ESPHome without `bluetooth_proxy`.
- API: `/api/everyday` (rename/hide validated: pattern id, name ≤ 60 characters).

### Changed
- **Bluetooth list grouped**: entries with the same identity (e.g. several changing iPhone addresses) form one row with the count and the strongest gateway; *Show all* lists each entry with its own signal strength (dBm and bar) and gateway.
- **Floor plan pictures**: rooms are see-through over a picture (almost invisible while you adjust the picture), the picture turns around its **centre** with buttons ↺/↻ 90°, 1° and 0.1°, *Straight* and *Fit to the floor*; a frame shows the selected picture.
- **Everyday sequences and couplings** use the same chain design as the routines (steps as nodes with "then").

## [0.13.0] – 2026-11-28

### Added
- **Bluetooth nearby** (Setup): everything your Shellys and Bluetooth proxies hear, read from Home Assistant's advertisement stream. Phones with an IRK (HA *Private BLE Device*) show their name, all others a short type (iPhone, AirPods, Android, Samsung TV, BTHome sensor …) – "≈" marks an estimate. Shows present devices only, fixed or changing address, best gateway and signal; hide single devices or all house devices; recording can be switched off. Changing addresses are never stored, fixed ones are forgotten after 3 months without a signal.
- **Positions on the map**: every present device is placed – with calibration by fingerprints over all gateways of the house (works with wooden ceilings), otherwise at the weighted centre of the strongest gateways. Family phones appear with their name where they are.
- **Calibration** (House → Signal → *Start calibration*): pick the IRK phone (or a tag with a fixed address), Bifrost proposes numbered points per room and outside area; stand on the pulsing point, tap *Measure* – 20 s, live signal per gateway, quality, next point. Accuracy per floor (±m) from leave-one-out.
- **Zones** (map tool *Zone*: sofa, desk, bed …): each becomes `binary_sensor.bifrost_zone_<name>` (occupancy) – on while a family phone is inside (20 s in, 60 s out), attribute `people`.
- **Where is everybody**: `sensor.bifrost_<person>_location` (room, outside area or floor) for every person with an IRK phone; the People tab shows the last 10 movements.
- API: `/api/bluetooth`, `/api/calib`, `/api/calib/start`, `/api/calib/delete` (validated: addresses, floors, points inside the floor, sizes).

### Changed
- **House map**: floors without a name ("unassigned") are no longer shown; a floor whose areas are all drawn as outside areas on another floor (e.g. the garden on the ground floor) is shown on that map only.

### Fixed
- **The map no longer stalls.** Floor plan pictures were sent with `no-store`, so the browser loaded every picture again on every redraw (every 5 s and on every mouse move while editing). Pictures now carry a version in their URL and are cached; the live view checks for pictures without reading them; the 5-second refresh pauses while you edit and skips redraws when nothing changed.
- Bifrost's own MQTT entities were reported as "new sensors" – they are now recognised by their unique id and ignored.

## [0.12.0] – 2026-11-27

### Added
- **MQTT Discovery.** With the Mosquitto broker installed, Bifrost publishes all its entities via MQTT under one device **Bifrost** – each with a `unique_id` (renamable, assignable to an area), the right class and unit, retained values (there right after an HA restart) and an availability topic. Credentials come from the Supervisor (`services: mqtt:want`); without a broker Bifrost keeps writing via `/api/states`. MQTT client written with the standard library only.
- **Setup card "Bifrost entities"** – every entity with value, last update and the MQTT status; switch each one **on/off** (off = removed cleanly from HA, Bifrost keeps computing it internally); filters all / on / off / by kind. Replaces the entity list in the ⓘ info window.
- **Clean-up**: once MQTT works, Bifrost removes its old `/api/states` entities itself; leftovers are listed in the card with a remove button.

### Security
- **No stale "house empty confirmed".** On start, on stop, after an error in the evaluation, when Home Assistant is unreachable and when the loop hangs (watchdog), `empty_confirmed` and `house_empty` are written **off** first. With MQTT: a Last Will makes every entity *unavailable* on a crash, a clean stop sends *offline*, and `expire_after` catches a hung Bifrost. Every entity carries `updated_at` and `valid_until`.
- Switching off a safety entity needs a confirmation and writes "not empty" first.

## [0.11.0] – 2026-11-27

### Added
- **House map with three tabs**, all floors shown at once (one below the other, side by side on large screens):
  - **Live** (default) – only people: family members as a phone icon with their name in their room, rooms light up by what happens.
  - **Configuration** – only technology: Bluetooth gateways (blue Bluetooth logo), motion sensors, contacts, Bluetooth devices (white circles), doors and windows; **Edit map** per floor.
  - **Signal** – the map in grey, only the coverage in colour (accurate / room level / rough / weak), estimated from the gateway positions; calibration comes next.
- **Drawing**: rooms as rectangles in metres – several rectangles of one room join into one shape (L- or T-shaped hallways); **outside areas** (path to the entrance, terrace, pool, pergola … – an HA area or a free name) that never count as "in the house"; the **hull** – the outline of the house, drawable too (e.g. an attached garage), by default taken from the rooms; stairs, doors, windows (snap to the nearest wall); select, move, resize, delete, undo/redo, 0.5 m grid, floor size.
- **Place devices exactly**: gateways (Shelly Gen2+, ESPHome proxies from the HA device registry), motion sensors and contacts; unplaced gateways are pointed out.
- **Floor plan pictures**: up to four per floor, each moved, scaled, rotated and made transparent so ground floor with garden, upper floor and basement line up.
- New look "Aurora" in light and dark mode with round icons of the same size. Your 0.9 room layout is taken over automatically.
- API: `/api/map`, `/api/map/reset`, `/api/floorplan` with `layer` (validated: known floor and areas, outside names checked, sizes, at most 240 rectangles, 40 hull rectangles, 240 devices, 4 pictures).

## [0.10.3] – 2026-11-27

### Added
- **New sensors are never overlooked.** Entities that appear after the first scan are highlighted as **New** in Setup (filter *New*, button *Seen*, *Mark all as seen*) and announced on the Status tab.
- **Push message to your phone** when new sensors appear: pick a notify service of Home Assistant (e.g. the Home Assistant app on your iPhone) in the new Setup card *Notifications*, with a test button. Each new sensor is announced once.
- Setup: entities disabled in Home Assistant are hidden by default; the filter *Disabled in HA* shows them.
- Status: card **What Bifrost processes** – events in the last hour and 24 hours, live connection, last and next learning run, how far the evidence scale and hindsight are.
- Calendar words: what was read in the last learning run (entries per calendar, calendars that failed) and words that are almost learned.
- The list of Bifrost's own entities moved from the Status tab into the **ⓘ** info window in the header.
- Status order: *Last 24 hours* now sits right below the state card; *What Bifrost processes* and *Guest mode* moved to the bottom. Data quality and people home moved into *What Bifrost processes* (no more duplicate numbers).
- *May the house be empty?* explains itself: one line per rule, what blocks “empty” right now, and why the rules exist (no wrong “empty” for the alarm signal).

### Fixed
- **A blind left open or a light left on no longer means “home”.** Manual use (lights, blinds, thermostats) counts as *activity right now* only within 5 minutes of the change – before, an open blind could keep Bifrost on “Home” all day while every phone was away.
- The state card no longer shows “Home” and “Unclear” at the same time: below 70 % it now says “Only 66 % sure – below 70 % Bifrost stays careful.”
- **Energy, water and air values are no longer activity.** A power sensor that keeps changing made a room look busy (e.g. a technical room) and kept the house “not empty”. These values now only add context – as jumps they still support patterns – and never light up a room or count as somebody being there.

## [0.10.2] – 2026-11-27

### Fixed
- Setup: an entity that is disabled in Home Assistant but still used by Bifrost (e.g. a phone tracker that UniFi disabled) could not be switched off. Switching off now always works; only switching on stays blocked while the entity is disabled in Home Assistant.
- Setup: switching an entity off made it vanish at once from the list (the filter “All” hides ignored entities), so the switch seemed to do nothing. A row you just switched now stays visible with its new state.
- Tapping a locked switch (entity disabled in Home Assistant, e.g. camera motion that Reolink or UniFi Protect disable by default) now explains why and where to enable it, instead of doing nothing.

## [0.10.1] – 2026-11-27

### Changed
- **“That's wrong” sits right under the state** in the result card on the Status tab. It offers only the states Bifrost did not say (e.g. *Away* and *Asleep* when it says *Home*), then optionally what fooled it.
- States of signals (on, off, open …) are translated in the German UI.
- **Painting rooms is clearer**: every room has its own colour while editing, the room you edit is highlighted (the others dimmed) and named with its number of cells; tools *Paint*, *Erase* and *Pick a room* (tap a room in the plan), *Undo*; rooms not placed yet are marked.
- The “That's wrong” button per person is gone – corrections are made once, on the Status tab.

### Added
- **Data** button at every entity in Setup: a pop-up with the current state, the attributes and the last 24 hours of history from Home Assistant, plus what Bifrost makes of it (category, value, events, weight). Tokens, codes and keys in attributes are never shown.

## [0.10.0] – 2026-11-27

### Added
- **Signal value**: Bifrost judges every used signal by itself – *Valuable*, *Helps a little*, *Brings nothing*, *Slow* or *Still learning* – from what it learned: how well the signal tells home and empty apart (evidence scale), how often it changes, how long it stays on (summary zones from other systems stay on long and are *slow*), duplicates and dead sensors. The verdict and its reason are shown at every entity in Setup.
- Setup filters **Brings nothing** and **Slow** with counts; “What Bifrost sees” also counts the valuable signals per kind.
- Optimisation “Brings nothing – switch off?” / “Slow – switch off?”. Bifrost only suggests; you decide.
- House tab: signals that bring nothing or are slow are archived – hidden from rooms, the lane and the area cards; **Show archived** brings them back.

## [0.9.1] – 2026-11-27

### Added
- **What is happening right now** (House tab): the last hour as a lane per area – every event a dot, detected entries and exits as lines, events triggered by an automation or a schedule hollow.

### Removed
- The old 0.3 pattern view, the timeline and dashboard views with their APIs (`/api/timeline`, `/api/dashboard`, `/api/deviations`) and the old pattern-chain styles – about 30 KB less in the UI.

## [0.9.0] – 2026-11-27

### Added
- **House: rooms on your floor plan.** Per Home Assistant floor every area is a room on a fine grid. Bifrost suggests a first layout (rooms people walk between sit next to each other); you pick a room and paint its cells – any shape, also L-shaped or slanted. Each room is coloured by what happens: grey quiet/no signal, green motion, orange window/door open, yellow light, magenta media. **One floor plan picture per floor** can lie underneath (PNG/JPEG, max. 2 MB, stored locally).
- **People in their room** when a room source (e.g. Bermuda) is clear and steady for 2 minutes – otherwise shown as “in the house”.
- **Incidents** (tab *Incidents*): deviations that belong together are bundled into one chain – approach → access → inside → identity – with a score, and can be answered right there.
- **Two more detectors**: a **baseline** per signal and hour of the week (a firing at an hour where it never fires becomes the deviation *rare*) and a **path matrix** between areas; indoor motion while the house is empty without any door becomes a *contradiction*.
- **Routines per habit**: departures, arrivals and bedtimes are grouped by time of day and working day/weekend first, so one goal can have several plans (e.g. work in the morning, shopping at noon); the same habit on other days is merged.
- **Patterns as entities**: switch single patterns on as `binary_sensor.bifrost_<slug>` for your own automations (routines on when complete, entry/exit as a short pulse). The slug survives re-learning; a pattern that disappears becomes *unavailable*. Information only – never used for “house empty confirmed”.
- **Learning progress** card on the patterns tab: what is learned, what is almost there, newly found patterns, “Learn now”.

### Changed
- **7 tabs instead of 11**: Status · People · House · Patterns (with calendar words and the detectors) · Incidents (deviations and questions) · Balance · Setup. Timeline and dashboard are gone; the last 24 hours stay on Status.

## [0.8.0] – 2026-11-27

### Changed
- **Bifrost learns from hindsight, not from itself.** Every few hours it looks back and splits the history into *certainly empty* (confirmed exit → quiet → entry, alarm “armed away”), *certainly home* (activity inside; quiet after which activity resumes without anybody coming in – e.g. a child without a phone upstairs) and *unclear*. Routines, calendar words, inside/outside, disturbances and departures learn only from this and from your corrections – never from Bifrost's own live decision.
- **Evidence scale instead of hand-made confidence.** Every signal gets a learned weight (how much more often it fires when somebody is home than when the house is empty). The live estimate is the sum of what is true right now – explainable on the Status tab. It may only make Bifrost more careful: below 70 % “empty” it says *Unknown*; it never turns a rule decision into “empty”.
- Signals that fire as often when the house is empty (animals, robots, drafts) are no longer counted as activity – learned from hindsight instead of the old trust score. “That's wrong – this fooled Bifrost” makes a signal count less on the scale.
- The release gate counts departures confirmed in hindsight, and **“empty” while somebody was certainly inside counts as a wrong “empty”** like an owner's correction.

### Added
- **Status shows a percentage for every state**: Home, Asleep and Away (together 100 %), the current decision above, “in progress” when a routine runs, and how Bifrost calculated it.
- Entities `sensor.bifrost_p_home`, `sensor.bifrost_p_asleep`, `sensor.bifrost_p_away`.
- **Balance**: hindsight summary (hours certainly home / empty / unclear, departures, wrong “empty” in hindsight) and a calibration chart – when Bifrost said “x % empty”, how often was it really empty.
- **Backtesting on your own data**: `tools/backtest.py` runs the hindsight labeller over a copy of your database locally and compares it with Bifrost's past decisions.
- Realistic simulator: a child without a phone who stays upstairs, a flapping Wi-Fi tracker, animals.

### Removed
- The trust learner that judged signals by Bifrost's own decisions.

## [0.7.0] – 2026-11-27

### Security
- **Heimdall fails closed.** If the safety check itself fails, Bifrost never says “empty” and `binary_sensor.bifrost_empty_confirmed` stays off.
- **The guard survives restarts.** Unknown people, the last entry and exit and an open suspicion are saved. For 10 minutes after a start Bifrost collects before it may say “empty”.
- **An exit needs proof.** Quiet after a door is no longer an exit – every house has rooms without sensors. An exit needs an outside sensor right after the door or a phone leaving; otherwise it is “door used, direction open”.
- Only an exit that no known person explains lowers the “unknown people” counter.
- An access value nobody assigned counts as a medium explanation (enough by day, not at night) instead of a strong one.
- “That's wrong” on a wrong “empty” marks somebody unknown inside until a confirmed exit.
- The release gate for the alarm signal also needs at least one person in the household.

### Added
- **Visibility per person** (well / partly / invisible), worked out from the assigned sources with the Home Assistant standard `source_type` instead of a list of integration names.
- **Setup card “What Bifrost sees in your home”**: per kind of signal how many entities exist and what they enable – recognised by Home Assistant standards, never by vendor. Alarm panels, Bluetooth trackers, Bermuda area sensors and camera person counts are recognised.
- **Bluetooth help in Setup**: Shellys as Bluetooth proxies, iPhones via *Private BLE Device*, rooms via *Bermuda*. Bermuda area sensors can belong to a person.
- **New pattern chain**: steps as tiles with real connecting lines – a fork for OR, a join for AND, dashed lines for companions; sub-patterns open inline with their own lines; Simple (plain sentences) and Technical (entity → state, time spans, shares). Neon accents in light and dark.
- Pattern ids stay the same when a pattern is re-learned with the same goal and mostly the same steps.

### Changed
- **Bluetooth keys (IRK) are no longer stored in Bifrost.** They belong in Home Assistant (*Private BLE Device*). Keys stored by older versions are listed masked with a button to delete them.
- The calendar tab shows the learned calendar words and what they mean.
- Pattern titles and steps are translated (no more English in the German UI).

### Removed
- The 0.3 pattern miner (replaced by routines) with its `binary_sensor.bifrost_pattern_*` entities, the 0.3 calendar learner (replaced by calendar words) and unused Bluetooth-fingerprint / CO₂ code.

## [0.6.0] – 2026-11-27

### Changed
- **Roles are gone.** In Setup you only choose on/off, the category and – for phones and calendars – who it belongs to. Bifrost derives by itself how a signal counts, from the category, the name and what it learned (e.g. which door is really an entrance).
  - New categories **Mode: someone home** (guest, sleep, night – “empty” is impossible while on), **Mode: away** (holiday/away – a clue for empty) and **Access** (keypad, NFC, fingerprint, “last user”). The old “Modes” category is split into the two modes.
  - Signals you had set to “Noise” are switched off; old roles are migrated automatically on the next scan.
  - The guide in Setup now explains the categories (“Which category for what?”).
  - Optimisations only suggest on/off and category.
- **Better filters in Setup**: status and category chips with counts, floor, area, integration and kind, “No area”, “No ‘Belongs to’”, “With optimisation”, sorting and a reset button. Filters are remembered in the browser.

### Fixed
- The optimisation card closed too early, so the second suggestion appeared outside the card.

## [0.5.3] – 2026-11-27

### Changed
- **“That's wrong” now teaches something and sits where you need it** – right under the result on the Status tab, and per person in the People tab.
  - Whole house: pick what is really true. A wrong “empty” or a wrong “home” counts in the balance (a wrong “empty” blocks the alarm signal).
  - Then optionally tap **what fooled Bifrost** from the signals that changed in the last 30 minutes: that signal loses trust; a motion sensor that fired while nobody was home also gets the question “animal or disturbance?”.
  - Per person: “home” or “away”. The person's phones that said otherwise lose reliability; after three mistakes they only count as a weak source.
  - Bifrost tells you after each correction what it learned.

### Fixed
- Corrections made in the same instant overwrote each other.
- The suspicious-entry banner showed the entity id instead of its name.

## [0.5.2] – 2026-11-27

### Fixed
- Setup: entity ids, areas and integrations were cut off with “…”; the full text now wraps.
- Setup: calendars, phones and trackers that were only *suggested* had no “Belongs to” dropdown. It now shows for every such entity, and assigning it to a person or the household switches it on.

### Added
- Setup shows **who disabled** an entity in Home Assistant (its integration, you, its device or the integration itself) and where to enable it again. UniFi, for example, disables trackers of devices that were offline during setup.
- Teslas are recognised by their Bluetooth name (“S” + 16 hex characters + “C”) as a car near the house.

### Changed
- Vehicles have no “Belongs to”: a car at home does not mean its driver is home. The pattern recognition learns “car comes home → person comes home” by itself.

## [0.5.1] – 2026-11-27

### Security
- **Own AppArmor profile** (`apparmor.txt`): based on Docker's default container profile, plus restrictions Bifrost never needs – no raw or packet sockets, no mounts, its own code is read-only at runtime, no access to SSH keys, `/ssl` or writes to `/share`. Raises the Home Assistant security rating from 7 to 8 (the maximum) once the app is installed.

## [0.5.0] – 2026-11-27

### Changed
- **One place for every source: Setup.** Setup says *what* a signal is and *who it belongs to*; the People tab only holds the name, the kind (household / regular visitor) and “may be home alone”, plus a read-only overview of each person's sources.
  - Phones, trackers and calendars get a **“Belongs to”** dropdown right at the entity; calendars can belong to the **whole household**.
  - New role **“Identity”** for entities that report *who* it was (keypad, NFC, fingerprint, “last user” sensors). The scanner suggests it from the name; Optimisations point it out; the role guide explains it.
  - Every reported user or **user number** is listed under its entity and assigned to a person, marked as **household code**, ignored – or left unassigned, which still counts as “someone authorised”.
  - **Bluetooth keys (iPhone IRK)** have their own card in Setup with label and owner; keys are never shown again.
- Existing data is migrated automatically (NFC user → access users, IRK on the person → Setup key, access entities from 0.4.1 → role Identity).

### Added
- **Smart locks** (Nuki, Yale, August, …): when a lock unlocks, Bifrost reads who did it from the lock's attributes (`changed_by`, user). Locking stays an ordinary signal.
- **Unlocks are learned steps**: every unlock becomes its own event with reader and person (or “household” / “authorised”), so routines learn e.g. “garage gate → keypad garage · person → cloakroom” even without entry detection. Unlock counts per person in the People tab.
- **Access denied** (“denied”, “verweigert”, “invalid”, …) is never an explanation; it is recorded as an unexplained deviation.

### Security
- Only a fixed list of lock attributes is read (and cut to 40 characters); everything else from the event is dropped. All new endpoints validate entity ids, person ids, values and keys.

## [0.4.2] – 2026-11-27

### Added
- **Setup → Optimisations** – Bifrost checks every scanned signal against what works best and suggests one change per entity, each applied or hidden on its own (no “apply all”): doors to the outside → Trigger, windows → Evidence, floor-length windows and sliding doors to garden or terrace → Trigger if people walk through them, motion sensors switched off → on, guest and sleep modes → Blocker, robots → Noise, alarm → Truth, calendars → Context, signals disabled in Home Assistant or found by the sensor doctor → off. Once Bifrost has learned how a door is used (entrance or only opened from inside), that wins over the name.

### Fixed
- Door contacts that Home Assistant lists with the device class “window” (very common) were never treated as doors when learning entrances. The name now wins: “front door”, “Haustüre”, “Garagentor”, sliding doors and floor-length windows to the garden or terrace are learned as possible entrances; the scanner suggests them as Trigger right away.

## [0.4.1] – 2026-11-27

### Changed
- **People** – phones, trackers and calendars are picked from a dropdown and shown as chips, instead of a long list of all entities.
- **Access system instead of “NFC at the keypad”** – optional and generic (keypad code, NFC, fingerprint). Pick the entity that reports who unlocked; Bifrost lists the users it has seen and you assign them to a person in a dropdown – no typing. A user can belong to only one person. Matching is by whole word.
- **Shared household code** – a code the whole family uses can be marked as shared: it explains an entry (“somebody from the household”) without being assigned to a person.
- **Setup** – new guide “Which role for what?” with the meaning of every role and a recommendation per signal type. The **Signals** tab is gone (it showed the same as Setup), and so is the “Use all suggestions” button.

### Fixed
- In Setup some switches jumped back after the German translation: the role dropdown sent the translated name. Dropdowns now always send the internal value; switching on a signal without a category asks for one first.
- Category names in Setup dropdowns were still English.

## [0.4.0] – 2026-11-27

### Added
- **Live event stream** – Bifrost subscribes to state changes over the Home Assistant WebSocket API and keeps the exact time and order of every used sensor (short door openings included). Edges are debounced, unavailable states count as gaps, duplicate sensors are detected. Option `event_stream` (on).
- **Pattern recognition** – one tab with three pattern types, learned automatically for any house:
  - **Blocks** – neighbouring sensors and walking times (house map), inside/outside sensors, entrances with direction, door roles (entrance / opened from inside only), known disturbances, sensor doctor and a capability check.
  - **People** – how each person comes home, built from their sources.
  - **Routines** – chains with THEN / AND / OR / optional / NOT steps, companions, weekday, time and calendar-word conditions, precision replay, value test, merge and budget against pattern sprawl, live progress.
- **People tab** – people live only in Bifrost (no Home Assistant users). Per person: trackers, calendars, NFC user, iPhone IRK (masked, never returned), “may be home alone”. Unknown people are counted as “at least N”.
- **Guard** – fixed safety rules for “may the house be empty?” (fresh entry, everybody accounted for, no unknown people, last one out, data health) and **suspicious entry** detection; at night a weak explanation (Bluetooth/Wi-Fi) is not enough. Option `suspicious_entry_level` (2).
- **Deviations and Questions** – expected-but-missing, unexplained, rare and contradicting events; questions and suggestions with a daily budget (3/5), safety first, grouped, answered Yes / No / Maybe / Don't know, optional labels, expiry after 7 days, known exceptions.
- **House tab (live)** – floors and areas from Home Assistant as tiles; every used signal with its last change, refreshed every 5 seconds. Areas that are active right now light up. Shows the last path through the house (e.g. garage → garage door → cloakroom → hallway), people at home, and gaps (door without sensor, area without signal, signal without area, sensor doctor). Simple / Technical switch: Technical adds entity ids, states, origin, learned neighbours with walking times, entrances, exceptions and the optional floor plan (PNG/JPEG, max 2 MB).
- **Who switched it?** – Bifrost reads the Home Assistant context of every change: by hand (device), via app (user) or by an automation (parent). Lights, blinds or media switched by an automation – or by a timer Bifrost learned (same time on 5 of the last 14 days, e.g. a Loxone timer) – no longer count as a person.
- **Slow values as events** – humidity jump (shower), CO₂ rise, power spike above base load and water flow become events for the live view and the pattern recognition; trends are shown next to the value.
- **Language setting** – German or English for the whole app and the texts in the Bifrost entities. On first start Bifrost uses the Home Assistant language; switch it any time in Setup.
- **Calendar learning 2.0** – all words (≥ 5 occurrences) are learned with their effect (house empty, per person, day type, missing routines); a block list keeps sensitive words out; full titles are never stored.
- **Timing and location** – typical arrival/departure per person and weekday; BLE fingerprint and access point place as groundwork for ESP32 scanners.
- **Balance tab** – key figures and a release gate. `binary_sensor.bifrost_empty_confirmed` only turns on with option `alarm_signal` (off) and a green gate (30 days, ≥ 20 departures, 0 wrong “empty”, health ≥ 90 %). Bifrost never disarms.
- **“That's wrong”** correction on the Status tab (home / away / asleep) stored as a label.
- New entities: `binary_sensor.bifrost_suspicious_entry`, `binary_sensor.bifrost_empty_confirmed`, `sensor.bifrost_open_questions`, `sensor.bifrost_unknown_people`, `sensor.bifrost_person_<id>` (option `person_entities`).
- One design system for the whole app (icons, buttons, chips, cards, Simple / Technical switch) in light and dark.
- `tools/demo_server.py` and `tools/gui_check.py` – demo household with example data and an automated GUI check (text overflow, squeezed columns, clickable buttons, JavaScript errors, English text left in the German UI) in light, dark and phone width.

### Changed
- The **Patterns** tab is replaced by **Pattern recognition**.
- Events are stored with a kind and in UTC; a generic object store holds the learned model.

### Security
- The Home Assistant context is only read to tell person, app and automation apart; user ids are never stored.
- New write endpoints require the `X-Bifrost-Request` header and JSON, every field is validated (length, format); the floor plan has its own 3 MB body limit and is checked for PNG/JPEG signatures. IRKs are never logged, exported or sent to the browser.

## [0.3.0] – 2026-11-26

### Added
- **Patterns tab** – Bifrost finds steps that happen again and again, in the same order, in the hour before you leave, come home or go to sleep (e.g. calendar entry → front door → phone leaves). Shown as a step chain in a "cyber" style: timeline with T-minus times, accuracy ring, key figures, live progress and a plain-language summary. Suggested after 5+ observations with at least 85 % accuracy; switch each pattern on or off. Mining runs every 6 hours or on demand ("Find patterns now").
- **Drift check** – a switched-on pattern whose accuracy drops by more than 10 points, or that is no longer found, is marked "Changed".
- **Pattern entities** – `binary_sensor.bifrost_pattern_<id>` for every switched-on pattern (on when all steps happened; attribute `progress`). A matched pattern is also listed as a reason; it never changes the decision on its own.
- **Calendars tab** – Bifrost compares the entries of the last 6 weeks with its own decisions and learns which keywords mean "nobody is home". Active entries with such a keyword are listed as a reason. Full titles are never stored, only single keywords and counts. New option `learn_calendars` (on by default).

## [0.2.0] – 2026-11-26

### Added
- **Dashboard tab** – how the last 14 days went (share of each state per day), average confidence per day, "Is learning helping?" (Away decisions that ended within 15 minutes, fewer is better) and a sensor trust list.
- **Timeline tab** – every change of a used signal and every Bifrost decision of the last 24 hours, grouped by hour, filterable by category.
- **Learning per sensor** – Bifrost checks every signal against confirmed periods (same state for 30 minutes with at least 85 % confidence). Sensors that keep firing while the house is empty (pets, robots, drafts) stop counting as activity once they have 5+ observations and less than 30 % trust. New option `use_learning` (on by default).
- **Guest mode** – switch in the Status tab; while on, Bifrost never says the house is empty.
- **Faster setup** – "Use all suggestions" per category in Signals; filter by area and integration in Setup.
- **New entities** – `sensor.bifrost_expected_return` (typical return time on this weekday, learned from the last 8 weeks), `binary_sensor.bifrost_anomaly` (activity while every tracked phone is away), `binary_sensor.bifrost_guest_mode`, `sensor.bifrost_person_*` (home/away per person).

### Changed
- Times in the timeline use the 24-hour format; new logo in the app bar.

## [0.1.5] – 2026-11-26

### Fixed
- Switching entities on/off and changing category or role in Setup did not save through Home Assistant Ingress (request bodies arrive chunked). Chunked bodies are now supported, still limited to 4 KB.
- Saving now shows a short confirmation or error message (alerts are blocked in the Home Assistant app).

## [0.1.4] – 2026-11-26

### Fixed
- Switches from network integrations (UniFi, FRITZ!Box, Omada, MikroTik, Pi-hole, AdGuard, OPNsense, pfSense) are ignored. A guest Wi-Fi switch was wrongly treated as guest mode and kept the house "Home" forever.

## [0.1.3] – 2026-11-26

### Fixed
- App did not start ("No Home Assistant token available"): the start script now passes the Supervisor environment to the app (`with-contenv`), with a fallback that reads the token from the s6 container environment.

## [0.1.2] – 2026-11-26

### Security
- **Fail closed:** Bifrost no longer reports "Away"/house empty without phone or person trackers, without activity sensors, or when less than 60 % of the selected signals are available. It reports "Unknown" instead.
- An included entity that disappears from Home Assistant now counts as unavailable and lowers data health.
- Confidence is capped at 80 % when only one activity sensor confirms the result.
- POST requests require a JSON content type and the `X-Bifrost-Request` header (CSRF protection).
- Web server limits parallel connections (16) and times out idle connections (10 s).
- Entity overrides are only stored for entities found by the scanner.

### Fixed
- A motion sensor that just switched off now counts as recent activity (previously ignored, which could shorten the waiting time before "Away").

## [0.1.1] – 2026-11-26

### Added
- App icon and logo: a three-coloured bridge (fire, gold, sky) from your home to the stars.

## [0.1.0] – 2026-11-26

### Added
- First experimental Home Assistant app (ingress panel, light and dark theme).
- **Scanner**: reads all entities, devices and areas from Home Assistant (enabled, disabled and unavailable).
- **Sensor configurator**: suggests a category (12 categories) and a role (Evidence, Trigger, Context, Blocker, Noise, Truth) for every entity, with plain-language reasons. Users can switch entities on/off and correct the guess; corrections are kept.
- **Decision engine** (rules, no learning yet): Home, Asleep, Leaving, Away, Arriving, Unknown, with confidence, reasons and data health.
- **Entities for your automations**: `sensor.bifrost_home_status`, `binary_sensor.bifrost_house_empty`, `sensor.bifrost_confidence`, `sensor.bifrost_reason`, `sensor.bifrost_data_health`.
- **Shadow mode** (default on): Bifrost only observes. It never arms or disarms anything.
- Options: update interval, phone-away wait, no-motion wait, shadow mode, publish entities, log level.
- 24-hour history of detected states (local SQLite, 90 days retention).
- CI: tests, ruff, bandit, Home Assistant app linter, secret scan, Dependabot.
