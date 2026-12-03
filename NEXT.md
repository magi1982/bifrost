# NEXT – roadmap

## 1 · Status
- **0.2.0** – released and running (rules, per-sensor trust, dashboard, timeline).
- **0.3.0** – built and tested, **not released yet** (simple patterns, calendar keywords).
- **0.4.0** – built and tested, **not released yet**: the roadmap 0.4–1.0 below is implemented in one go (163 tests, synthetic household, GUI check). Still open, see the `⏳` marks: Loxone read-only connector (alarm state, NFC user), push question, real ESP32/IRK scanners, CO₂ test, backtesting on real data. The alarm signal stays off until the release gate is green on real data.
- Everything below is the agreed concept. It is built **one version at a time**; every version is released only after the maintainer's OK.

## 2 · Principles
- **Works in any house.** Nothing house-specific is hard-coded (rooms, doors, names). Bifrost observes, discovers, proposes with a reason ("in 23 of 25 cases …") and the owner confirms. Only what cannot be measured is asked once.
- **Safe first.** Rather "Unknown" than a wrong "empty". A wrong "home" is only inconvenient.
- **Patterns consist of facts only**, never of opinions – no circular learning.
- **Never disarms**, never controls the alarm system directly.
- **Local and private.** All data stays in the app's own storage; no full calendar titles; keys (IRK) never in logs, exports or code.
- **No hand-written special cases.** Only generic mechanisms are coded; concrete names ("phone forgotten", "cleaner") come from the owner.

## 3 · Overall logic – three parts

```
Data ──▶ PATTERN RECOGNITION ──▶ GUARD ──▶ RESULT
         learns everything        fixed      status, %, questions,
         🧱 Blocks                rules      later signal to alarm
         👤 People                (never
         🔁 Routines               learned)
         ⚠ Deviations
             ▲                                   │
             └──────────── labels ◀──────────────┘
```

Every minute three questions, in this order:
1. **Is somebody certainly home?** (facts: entry detected, indoor motion, a person's phone home, sleep or guest mode) → yes = Home / Asleep, done. No vote needed.
2. **May the house be empty at all?** (guard: every person accounted for, unknowns = 0, last-out rule, data healthy) → no = Unknown with reason, done.
3. **How sure and how fast?** (routines, timing and deviations give a calibrated %) → ≥ 90 % Empty · 75–90 % push question · below Unknown.

In parallel the guard watches entries: an entry nothing explains becomes a hint → warning → (later) signal.

## 4 · Terms
- Tab **Pattern recognition** (DE: Mustererkennung) with three types:
  - 🧱 **Blocks** (Bausteine) – how the house works, valid for everyone: entries/exits per door, door direction, neighbours and walking times, garden, known disturbances.
  - 👤 **People** (Personen) – a block plus an identity (phone, BLE/IRK, NFC user, tag) = who.
  - 🔁 **Routines** (Abläufe) – habits with conditions (weekday, time window, calendar words).
- ⚠ **Deviations** (Abweichungen) are **not a pattern type** but a list of moments that did not fit (open / explained). Answering one turns it into a pattern or exception: e.g. a cleaner → person "regular visitor" + routine; animals → block of kind "disturbance" (shown as known exception). Unanswered ones stay open or expire.
- **Goal** of a pattern: arriving, leaving, at home, going to sleep, getting up, house.
- **Chain parts:** THEN (order, time span min–typical–max) · AND (any order within a window) · OR (one of) · NOT (must not happen for a while) · COMPANION (any time in a window) · OPTIONAL (usually present).
- **Nesting:** a type may contain smaller types and its own type (block in block, routine in routine), never upwards; the type follows from the content. No pattern contains itself. UI expands ~4 levels inline, deeper via "Open". The word "level" is not used in the UI.
- Tab **People** (Personen) – the only place where persons are defined (no HA persons/users needed).

## 5 · Roadmap
### 0.4 · Understand
- Event pre-processing (§6.1) and own long event history.
- People tab with sources per person; person ledger incl. "unknown: at least N".
- Blocks: entries/exits, inside/outside, door direction, door profiles, neighbours + walking times, duplicates, disturbances; sensor doctor.
- House map (learned graph) in a "House" tab.
- Suggestions + Questions inbox (answers Yes / No / Maybe / Don't know).
- Pattern recognition tab: overview, filters, collapsible sub-patterns, "Open", step/sensor/logic counters.
- Learning phase, restart behaviour, capability check, re-evaluation on new sources.
### 0.5 · Safe and true
- Guard rules (§6.3), explanation strength, suspicious-entry levels 1–2.
- Labels: hindsight, "That's wrong" button ✅, ⏳ push question, ⏳ Loxone read-only (alarm state, NFC with user).
- Balance tab ✅; simulator household as release test ✅; ⏳ backtesting on real data.
### 0.6 · Learn
- Routines 2.0 with all chain parts and pattern hygiene (§6.2.4).
- Calendar learning 2.0, day type, holidays.
- Timing (arrival times, durations), "arriving soon" / "leaving soon".
- Deviations: expectation list, rarity, learned negatives, contradictions, owner labels.
### 0.7 · Where in the house
- BLE fingerprints and access point place ✅ (logic); ⏳ real ESP32 scanners with IRK identities.
- Optional floor plan ✅; ⏳ CO₂ "breathing" signal (logic ready, test on real data first).
### 1.0 · Act
- Release gate: 30 days shadow mode, ≥ 20 departures, 0 wrong "empty", data health ≥ 90 %.
- Signal "house empty confirmed" and "suspicion" as entities ✅ (off by default); ⏳ wiring to the alarm system in Loxone. **Never disarm.**


### 0.53 · Glowing devices like the design round (maintainer 03.12.: "die leuchten und kino und so sind auch gut kannst du auch machen und push") – design source `docs/design/geraete-licht-1.html`
**Scope** (card 3D and 2D; gradients only; a device glows only while it is on):
- **TV = TB:** the screen lights up in cyan, with a soft glow on the wall behind and on the floor in front.
- **Projector = BD:** the screen shows a picture in colours (magenta, violet, cyan, orange); the beam and the floor in front take these colours.
- **Screens = MB:** new furniture "monitor" (on a desk) and "wall display": a blue screen, a glow on the desk, the wall and the floor.
- **Warmth and water = HB:** new furniture "fireplace" (orange opening that flickers, warm glow in front) and "aquarium" (lit tank, cool glow); a running jacuzzi has a cool glow around it.
**Entities/UI:** editor step "Furnish" gets the 4 new pieces; each takes an on entity (switch, power sensor above 5 W, media player, light or heating climate).
**Limits:** the picture on the projector screen is a colour gradient, not the real picture. A face that looks away from the viewer shows its top edge only.
**Tests:** model (app + bridge) accepts the kinds and links; same shapes in app and card; glow per design pick.

### 0.52 · Light like the design round 5 (maintainer 03.12.: "ok passt mach das") – design source `docs/design/licht-vorschlaege-5.html`
**Scope** (card 3D and 2D, all map styles; gradients only, no blur filter; light stays inside its room):
- **Spot = SK:** wider cone (floor radius about 0.8 m), soft pool, no bright dot; a wide spill (about 2.8 m) in the spot colour.
- **Ceiling lamp = CF:** a large light bell from the ceiling to the floor (floor radius about 2.2 m), clipped to the room box; a larger warm pool on the floor.
- **LED strip = LI:** no straight band. A soft glow on the floor along the strip and at the foot of the furniture; the room takes a little of the LED colour.
- **Ceiling strip = WD:** the strip at the ceiling edge lights the walls from above; the room takes some of its colour.
- **Floor lamp = FF / FE:** a larger pool on the floor (about 3.2 m) and some light on the near wall. New lamp kind **"globe"** (floor lamp with a globe) next to "floor" (with a shade).
**Entities/UI:** no new entity. Editor: lamp kind "Globe floor lamp / Kugel-Stehleuchte". Card setting: none (the old look is gone).
**Limits:** one colour per strip (HA gives one colour); the RGB gradient of the mockup stays a mockup.
**Tests:** model accepts "globe" (app + bridge), card version, card renders each lamp kind without errors (light/dark, 390 px).
**Next (design round):** TV, projector and other glowing things – `docs/design/geraete-licht-1.html`.

### 0.51 · "Last 24 hours" with names, visible zones, card fixes (maintainer 03.12.) – chosen: proposals 1 + 2, all 5 parts ("Alle 5 bauen" 03.12.) + part F floor openings + part G gateways + part H "Why here?"; name "Zone", flags and lanes together
Mockup: `docs/design/verlauf-24h-vorschlaege.html` (5 proposals, example data). The maintainer likes 1 (lanes per person) and 2 (flags with names).

**Scope**
- Status → "Last 24 hours" becomes bigger: one house bar 54 px high with the state word inside each long part.
- **Change times:** below the bar, the time of every change of the house state ("23:10" in the sleep colour). Close times move to a second line.
- **Flags (proposal 2):** above the bar, one flag per coming or going: arrow, time, name. Flags never overlap: they go to the next row and stay inside the card.
- **Lanes (proposal 1):** below the bar, one lane per person: thick = home, thin dotted = away; the arrows sit on the lane. A person without a device gets a hatched lane, marked "Estimate".
- Combination (decided): flags above the bar and lanes below, both at the same time.
- Every bar, flag and arrow has a tooltip: time, name, door, duration. Axis words every 3 h, "now" on the right, a "How to read" line.
- Phone (390 px): the chart scrolls inside the card; the page never scrolls sideways.

**Names (new logic)**
- Today a name exists only when a phone or tracker changed (`moves_24h`: `who`). A Loxone door gives only the door.
- New: `who_guess` for a door event: the person whose phone left or came within ± 5 min; else the person without a device whose routine fits ("Estimate"); else "Somebody".
- Display only. The decision and Heimdall never use the guess.

**Limits**
- At most 200 moves in 24 h (as today). More than 3 flag rows: the oldest flags fold into "+n".
- Colours: the chart colours `--c-home/sleep/away/leave` and `--people`; no new colours.

**Part B · Outside areas become "Zones" and are clearly visible (maintainer 03.12.)**
- Cause: the outside fill `--hm-out` (#edf6ef light, #0f1a1c dark) is almost the page colour, so terrace, pool and jacuzzi disappear on the map.
- Name: "Aussenbereich" / "Outside area" becomes **"Zone"** / **"Zone"** everywhere (editor tool, hints, lists, card, DOCS, GLOSSARY). "Platz" (sofa, bed) keeps its name.
- Look: a clear fill (a light hatch of a calm green-grey, light and dark mode), a 2 px dashed edge and the name as a chip like a room name. The same in the app map, the editor and the dashboard card (DESIGN.md principle 2). No state colour.
- A zone with motion or people still shows the state colours on top (as today).
- Decided: the word is "Zone" (HA GPS zones never show on the Bifrost map).
- Tests: the name key exists in German and English; no "Aussenbereich" left in the UI; contrast of the fill against the page ≥ 1.3 in light and dark.

**Part C · Dashboard card: settings in German (maintainer 03.12.)**
- Seen: "Card settings", "Look", "Walls", "Doors and windows" and the chips ("lights", "1 open") are English on a German install.
- The card picks its language like this: YAML `language:`, then the language of the Bifrost app (`lang` in the map), then Home Assistant.
- Weak points found:
  1. The map is sent again only when floors, colours or weather change (`svc_card.py`, key without `lang`), otherwise every 5 min. A language change reaches the card late.
  2. On the first start the app takes the HA language. When HA does not answer, the app stays English (`_initial_language`).
  3. An older Bridge drops `lang`.
- Fix: `lang` goes into the change key, so a language change is sent at once. The settings panel uses the same language as the card. A test checks that every card text exists in German and English.
- Check on the real install: Bifrost → Settings → Backup & language = German? Bridge version = 0.50?

**Part D · Card 3D: doors and windows at full height with low walls (maintainer 03.12.: "cut out and in the wall")**
- Today, with the walls "Half" or "¾", a door or window is cut at the wall height. This happens with both settings.
- New, for both settings, a door or window always shows at its real height: a door 2.0 m, a window from its sill to its top. It rises above a low wall.
  - "In the wall": frame, door leaf and glass at full height.
  - "Cut out": the gap in the wall plus the frame at full height, so the opening stays readable above the low wall.
- With "High" walls nothing changes.
- The same in all 3 styles (Standard, Clay model, Diorama) and in the 3D view of the app.
- Tests: the drawn height of a door or window does not depend on the wall setting (both opening settings); depth order: an opening above a low wall never covers a person pin.

**Part E · Card: the floor minimaps in the free space and bigger (maintainer 03.12.)**
- Today the minimaps (OG, UG) sit 24 px left of the house and land on the outside zones (garden).
- New: they go to the largest free corner of the card, outside the ground of all zones, never on the house or a zone. Size 1.5 × today (at least 64 px wide).
- On a narrow card (< 500 px), they move to a row above the map, as today.
- Tests: the minimap box never overlaps the ground box of the floor; size at least 64 px.

**Part F · Floor openings: stair hole, gallery, open space (maintainer 03.12.: "Automatisch + Werkzeug", in 0.51)**
- Today the upper floor has a closed floor over the stairs.
- **Automatic:** stairs on a lower floor with `to` = upper floor cut a **stair hole** into the upper floor at the same place (floors are aligned). Shown as a suggestion; the owner can move, resize or delete it.
- **Tool "Floor opening"** in editor step 3 (doors, windows, stairs): draw a rectangle without a floor – for a gallery or an open space ("Luftraum") over the living room. Model field `floor_open` per floor: list of rectangles, each with `kind` stair | open, validated like rooms (inside the floor, max count).
- **Map 2D:** the opening shows the floor below in a calm grey with the stair steps and an arrow ↓; no state colour.
- **Card and app 3D:** a real hole in the floor plate with a low railing on its open edges; the stairs below are visible through it. All 3 styles.
- **Locating:** the opening is not floor area of the upper floor (no room cell). Motion in it counts as "on the stairs" (the way between floors).
- Tests: automatic hole from linked stairs (aligned position), validation (inside, count), no room cells in the opening, card draws the hole in every style.

**Part G · Gateway only when HA lists it as a Bluetooth scanner (maintainer 03.12.: "Awtrix is just a Bluetooth device")**
- Cause: `housemap.scanner_candidates` takes every HA device with a Shelly/ESP maker, the Shelly or ESPHome platform, or a "bluetooth" connection. The editor drops it only when it is marked "not heard". So a display like Awtrix shows as a gateway.
- New rule: a gateway is a device that HA lists as a Bluetooth scanner (the Bridge sends this list as `scanners` with `source` and `device_id`), or a source that forwarded adverts.
- Every other device with Bluetooth (Awtrix, watches, tags) is a Bluetooth device: editor kind "Other", the map shows its Bluetooth symbol, never the blue gateway look.
- Before the first Bluetooth data (new install): possible gateways show grey with "not heard yet"; they never count as gateways for locating.
- A gateway already placed on the map that is not a scanner: it stays where it is, becomes a Bluetooth device, and the editor shows one hint.
- Fix the 0.48 wording in GLOSSARY.md, DOCS (EN/DE) and the gateway hint text ("displays like Awtrix" goes away).
- Tests: a device with a Bluetooth connection that is not in the scanner list is not a gateway; a Shelly in the list is; a placed non-scanner keeps its place as a Bluetooth device.

**Part H · "Why here?" for a located person (maintainer 03.12.)**
- Each located person (People, map popup, Locating) gets a button "Why here?" that opens a popup.
- Content, all from data Bifrost already has (`gridloc` `why`, floor vote, room shares):
  - result: floor and room, and the 2–3 next candidates with percent ("EG Hallway 55 % · OG Office 30 %");
  - one row per gateway: measured strength next to the expected strength at the chosen place (as a bar, not only dB; dB in "Details");
  - silent gateways that should hear the phone at that place;
  - the anchor that helped (motion sensor, night spot, calibration point), the learned TX correction, the age of the data;
  - one "What helps" line: e.g. "Make a calibration round in Office (3–4 points)" when two floors are close, "Place a gateway on this floor" when a floor has none.
- Display only; it changes nothing in locating.
- Tests: popup data for a person with a near tie between two floors gives the calibration tip; texts de + en; no raw address outside "Details".

**Open questions**
- Lanes only for people of the household; visitors keep their flags (default, can change later).

**Tests**
- `who_guess`: phone within ± 5 min, no phone → routine, nothing → "Somebody"; never in the decision.
- Flag rows never overlap and stay inside the width; change times staggered.
- gui_check: light, dark, 390 px; tooltips; German and English.

### 0.50 · Proposals after the full review (maintainer 03.12.) – chosen: all 29 + bugs B3–B6 ("mach es" 03.12.) – built in 0.50.0
Review of 0.49.0: demo on port 8786 (every page, light, dark, 390 px, `gui_check` clean), card demo in the 3 styles, API sizes, `backtest.py` on the demo database, code of the core modules. Effort S/M/L, value high/med/low.

**Bugs found**
- B1 **Fixed in the review:** a gateway that went silent kept its last "messages per minute" in the chart (`blehub.py:756`, the rate is only updated by the next advert). Now 0 after 2 min of silence. Test: `tests/test_v050_review.py`.
- B2 **Fixed in the review:** Experts → Fine locating still said "damping fixed by build type" (text key `loc_loss_fixed`); the house type is gone since 0.48. Now "still at the start value".
- B3 `fmtNum` exists twice in `index.html` (lines ~3306 and ~4529). The second one wins everywhere, so whole numbers show as "12,0" in older views. Keep one rule (no ",0" for whole numbers). S · med.
- B4 The gateway chart shows "–" for every gateway during the first 1–2 min after a start, with no hint (`bluetooth.py:316`, the rate needs one full minute window). Show "measuring …" instead. S · low.
- B5 The 24 h bar draws every history entry, also entries after "now" (the demo writes history into the future; a wrong clock can do it too). Clip to the last 24 h. S · low.
- B6 Daily text still uses the word "Signal" ("Schalte ein Signal ein …" in Settings → Sensors) although GLOSSARY.md forbids it. S · low.

**Design and GUI**
1. **Map → Live: one "View" menu like the card.** Today 3 rows of chips (short/full name, 2D/3D, shadow × 4, glow, grid, floors side by side, full screen). Same menu as the card settings (DESIGN.md §6). M · high.
2. **Map → Edit start page: small floor previews.** Today each floor is drawn full size (2,600 px page in the demo); an "Edit map" button per floor. Show previews in a grid, one tap opens the editor. S · med.
3. **Line symbols instead of emoji** in Settings → Sensors (🚶 🚪 👆 📱) and other lists. The rule "one line symbol set" (DESIGN.md §2) is broken there. S · med.
4. **Safety check without a wall of red.** While somebody is home, 6 of 7 rows are red "!" – correct, but alarming. Grey "not needed now" while home; red only when Bifrost is about to say "empty". S · high.
5. **Accuracy card "100 % right" over 50 min.** With 23 h "truth unknown" the big number says little. Show the covered hours first ("judged: 50 min of 24 h") and the number only from 6 h on. S · med.
6. **Banner at 390 px:** "Design: Automatisch" breaks into 2 lines. Use an icon button with a menu. S · low.
7. **Switch rows with a "Nein" link** next to the switch (Bifrost suggests) – two controls for one choice. Keep the switch only. S · low.
8. **People without a device** ("Kind A · Kein Gerät") show no state at all. Show "probably home / probably away" from doors, motion and their routine, with a grey "estimate" mark. M · high.

**Performance**
9. **gzip + ETag for `index.html`** (903 KB, sent in full on every open through Ingress; no compression). About 180 KB with gzip, 0 KB when unchanged. S · high.
10. **Card idle at 0 frames.** The card draws 8 full frames per second when nothing moves (`bifrost-floor-card.js:2676`, 10–15 ms each in 3D). Draw the still house once into a cached layer; animate only glow/pulse with CSS; 0 frames when calm. M · high (wall tablets, battery).
11. **`/api/live` is 94 KB** and is loaded again after every editor action. Send only the changed floor or a diff; keep static map parts in a versioned cache. M · med.
12. **`index.html` has 8 chained `render` wrappers** (`_render … _render48`) and 417 re-assigned functions. Merge them into one render per page and delete dead code (old Glass/replay texts, old people page). Faster first paint, fewer bugs like B3. L · med.

**Patterns**
13. **Sleep with a minimum length and the learned window.** "Asleep" should need 20 min in a row and lie in the learned sleep window (± 2 h); short naps on the sofa stay "home". Avoids stripes in the 24 h bar. S · high.
14. **Weekday vs weekend vs holiday patterns.** Routines are learned per hour of week; the calendar words ("Ferien") are not used as a switch between pattern sets yet. Use a holiday set when a calendar word says so. M · high.
15. **"Expected return" per person** in the app (the entity exists): "Person A usually back at 17:40 ± 20 min". With a push when somebody is very late and the house is still armed. S · med.
16. **Patterns page: one sentence per routine** instead of step chains with sensor names ("Motion living → Motion hallway → …"). The steps go into "Details". S · med.
17. **Learn from the alarm system:** each manual arm/disarm (with "switched by") is a free label for "empty / home". Use it in hindsight with high weight. M · high.

**Gateways**
18. **Gateway health per day:** uptime, gaps and restarts per gateway as a small 7-day strip; a push when a gateway is silent for more than 30 min (setting). S · high.
19. **Gateway placement check:** two gateways that always hear the same devices with the same strength are probably in one place – suggest to move one; uses the minimap score. M · med.
20. **Shelly scanner settings check:** read active/passive scan and interval from the Shelly entities when present and warn about passive mode (fewer adverts). S · med.

**Positioning**
21. **Learn damping per wall and per floor pair**, not one value for "ceiling" and "outer wall" (`gridloc.py:27`). In a wooden house the ceiling damping is small and differs by place. Use the motion-sensor points that already exist. M · high.
22. **Night anchor:** a phone that lies still from 23:00 to 06:00 is in a known bedroom (after one confirmation). Each night gives free calibration points. S · high.
23. **Floor decision first, room second.** Decide the floor with a separate vote (strongest gateways per floor, stairs as the only path), then the room. Fewer jumps between floors. M · high.
24. **Show the uncertainty on the map:** a person pin gets a small ring that grows with the uncertainty; "?" when two rooms are almost equal. S · med.
25. **Phone as iBeacon:** guide to enable the HA Companion app's BLE transmitter (fixed TX power) – far better than random phone adverts; detect it automatically. S · high.

**Other**
26. **Data traffic card with a week chart** (0.49 shows only the current values) and a warning when events per minute rise suddenly (a chatty sensor). S · med.
27. **Entities only in states (YAML without unique_id)** are not found by the nightly sync (gap noted in 0.49). Read the full state list once per week at night, only to find such entities. S · low.
28. **Backup of the map and settings** as one download, and restore – today versions exist per floor only. S · med.
29. **Demo data cleanup:** the demo writes history into the future and uses English room names; use German/English per language and stop at "now". S · low.

### 0.49 · Read only what Bifrost needs (maintainer 03.12., measured in the real HA: ~3,400 entities, ~340 used, ~58 GB through the Supervisor proxy) – built in 0.49.0
**Found in the code (03.12.):**
- `evaluate()` reads **all states** (`GET /api/states`, ~3,400 entities with attributes) every `update_interval` (30 s). This is the largest part of the traffic.
- Every `*_registry_updated` event starts a **full scan** after `REGISTRY_WAIT_S` (registries + all states). HA sends these events often, so the scan runs every few minutes.
- The live stream subscribes to **all** `state_changed` events and drops most of them.

**Target – read per status:** Active → live · Suggested → live (setting "Read suggested signals live", default on; off = like New) · New → one snapshot, then nothing · Off → nothing · disabled in HA (`disabled_by`) → never read, Setup shows "Disabled by …". New entities never become Suggested or Active by themselves; only "Activate" or a person assignment (`set_owner`) adds them to the stream. "Off" removes them at once; learned data stays.

**Steps:**
1. **State cache:** one in-memory table of the read entities, filled by the stream. `evaluate()`, `_seed_edges()` and the Bluetooth freshness read this table, never `/api/states`.
2. **Live stream:** `subscribe_entities` with `entity_ids` = Active + Suggested. Its compressed state carries the context in `c`: a string (only the id) when parent_id and user_id are empty, else an object `{id, parent_id, user_id}` – so `live.py` keeps the origin (person / app / automation / timer / device). A test with recorded frames decides; if it fails, `subscribe_trigger` with a state trigger over the list. The reason goes into CLAUDE.md. Attribute diffs (`+`/`-`) update the cache, so attributes are not sent again each time.
3. **Change of the list:** a new subscription after 2 s of quiet (debounce). The new one starts before the old one ends; the first full answer fills the cache without new edges (like `_seed_edges` today). No event is lost, the history stays.
4. **Registries:** at start one full sync (`config/entity_registry/list_for_display` if HA has it, else `list`; devices, areas, floors) – **no states of all entities**. Then live on `entity_registry_updated` (create/update/remove), `device_registry_updated`, `area_registry_updated`, `floor_registry_updated`: only the changed entry is updated (name, area, `disabled_by`). A new entity gets one `GET /api/states/<id>`, the guess (%, category, "Why?"), status New. Filter chip "New (n)".
5. **Safety net:** one full sync each night (setting, default 03:30) and the "Scan now" button (`/api/scan`). Both read registries + states only of entities that are not New, Off or disabled.
6. **Log:** "New entities waiting…" only for entities found for the first time.
7. **Experts → "Data traffic" card:** read entities (active / suggested), events per minute, about KB per minute, last and next full sync.
8. The Bifrost Bridge stays as it is.

**Tests (demo data):** registry event → exactly one snapshot, status New, not in the subscription · Activate → in, Off → out, data stays · disabled in HA → never read, Setup text · Suggested → in (setting off → not) · origin app/automation/device/timer as before (compressed `c` string and object) · no full scan from registry events and no `/api/states` in `evaluate()` · nightly sync finds missed entities · rebuilding the subscription loses no event.

### 0.48 · Big clean-up: clear app, 3 card styles, new map builder, true sleep (maintainer 03.12.; "so mach das mal" = mach es) – built in 0.48.0
Built as one version in 4 work packages. Every UI part follows DESIGN.md §6 (the look of the card settings).

**A · Dashboard card**
- Exactly 3 styles: **Standard** (today's model), **Clay model**, **Diorama**. Each opens in 3D; a 2D/3D switch sits at the top of the card. The other styles and their code go.
- **Replay goes**, with all its code (card, feed, tests).
- Walls: flat · half · ¾ · high. New option "Doors and windows": **cut** (gap in the wall, like Clay) or **shown** (drawn in the wall). Both work in every style.
- Card settings: tab "Floors" goes (the floor switch is on the map). Tab "Content" in German or English like HA, in clear groups with a short description per switch, the same look as "Look".
- Floor switch: no previews at the card edge; one small mini map per other floor (3D in 3D, 2D in 2D) near the top-left and bottom-left corner of the house.
- Performance: draw less (cache static layers, no blur filters on big areas, redraw only on change).

**B · Status, people count, sleep, clean-up in the logic**
- Analyse "nobody asleep last night" and "24 h only green"; fix the cause. Leaving people (doors) must show in the day bar.
- "Home" on the hero and the value below must be the same number.
- People count: several sensors of one person count as one person.
- The 3 percentages as a clearer graphic.
- **Guest mode goes**, with all its code and the entity.
- Patterns: no "Learn now" button; Bifrost always learns. Without patterns: a hint "Bifrost learns – this takes some days".
- Safety → Events: default filter "New"; an "Archive" button for handled events.
- Suggestions: no "sensor problem" for windows that open seldom (room air system) while some window opens now and then; no "sensor problem" for a motion sensor that is only busier than usual.
- Pets: one switch "Pets yes/no"; with yes the motion sensors follow with a switch each. The kind of pet goes.
- House type (wood / solid) goes: the damping per gateway and device is learned.
- No mixed German and English anywhere (also entity names like "window entry while asleep").

**C · App shell and pages**
- Banner over the full width (logo, version, design, info); the menu starts below it.
- DESIGN.md §6: the design principles of the card settings for the whole app; check every change against it before a push.
- "Empfänger" / "receiver" is "Gateway" everywhere (gateway = every device that reports Bluetooth, also displays like Awtrix).
- People area: clearer design; "Ways" goes (no value for the owner).
- Gateways: charts with a title, axis words and a sentence what they mean; overview with one row per gateway: icon, "delivers data" ✓/✗, "is used" ✓/✗; every gateway that the map editor knows is in it.
- Nearby devices: grouped with the Bluetooth library (kind, symbol, known/unknown, family), search, clear lists.
- "Our everyday" moves to Experts. Calendar gets its own Experts page.
- Settings → Sensors: grouped, searchable, short. Settings → Notifications: switches for push on unusual patterns and other Bifrost analyses.
- Experts: explain "0 departures found" and "0 wrong empty"; the calibration chart gets axis words and a "how to read" line; "Fine locating" gets a clear structure (what, why, what to do).

**D · Map builder**
- Steps big and clear at the top; "More" goes (its parts move to "View" and the step that needs them).
- Step "Devices" becomes kinds: Gateways, Lights, Media, Sensors, Doors and windows…; the right list shows only that kind.
- Step "Furnish" = furniture only (lamps are in "Lights"); every tool does something.
- Rooms and walls are clearly visible (solid wall lines, room fill); a wall opening is a door or a passage with a clear tool.
- "Map colours" explains that it sets the app map and the dashboard card.
- Page title not in the middle; the right pane is never cut off.

Tests: per package; full suite, ruff, bandit, gui_check (light, dark, 390 px). Open questions: none – defaults chosen and listed in the changelog.

### 0.39 · Design "HA clear" for the whole app (chosen 02.12.) – built in 0.39.0
**Scope**
- Design tokens in one place (CSS variables): card radius 12 px, flat cards with a thin line and a light shadow, HA blue (#03a9f4) for main buttons and selected items; neon colours only for data (states, people, lamps, charts, map).
- Exactly 5 font sizes (28 · 20 · 16 · 14 · 12), Roboto/system font; numbers with tabular digits.
- One component set: buttons (main / normal / text / danger / small), switch, slider, segmented choice, chips, status pill (dot + word), input, card header with round icon, KPI tile.
- Pages rebuilt with the components, content unchanged: Home (hero with ring, 3 small cards), Today, Locating (summary pills, bar chart per receiver), Safety (one question per card), Settings (rows like HA settings), Sensors (inbox "Bifrost suggests", grouped by room, strength bar + switch, details in a sheet), Experts (KPIs, line chart hit rate per day, calibration dots, then tables).
- Routines (patterns): same content, only the new cards and colours.
- Charts with hover tooltips, validated colours (light #2f8f00 · #7429d1 · #0094b3 · #d86400, dark #2fb00a · #b44dff · #00a0bb · #f07510).
- Light, dark and automatic (follows HA) as today.
**Not in 0.39**: the map itself (stays), the map editor steps (0.40).
**DESIGN.md** gets the tokens, sizes and component rules first.
**Tests**: tokens present; no font size outside the 5; every page renders in light/dark/390 px without overflow (gui_check); charts have aria labels and tooltips.
**Open question**: keep the neon glow on the map in dark mode (yes, proposed) while the rest of the app is flat.

### Idea · One harmonised design (requested 02.12.) – maintainer chose **B HA clear** (02.12.)
Three variants delivered as HTML (each light, dark and automatic = follows Home Assistant): **A Neon glass** (glass cards, soft neon glow, round buttons – closest to the house map), **B HA clear** (flat, calm, like Home Assistant; neon only for data), **C Cockpit** (dense, thin lines, monospace numbers, coloured card edge – for wall tablets).
Common rules for all: 5 font sizes only (28 · 20 · 16 · 14 · 12), one button set (one filled main button per card, danger in red), switches, sliders, segmented choices and chips in one style, status = dot + word.
Page proposals: Home → hero card with ring + 3 small cards; Today → timeline + 4 numbers; Map → view menu, room sheet; Map edit → the 5 steps of 0.41; People → tiles + sheet; Receivers → summary + bar chart per receiver; Measuring points → progress rings; Devices nearby → groups, 5-bar signal; Safety → one question per card; Sensors → "Bifrost suggests" inbox, grouped by room, strength bar + switch, details in a sheet; Settings → iOS-like rows; Experts → numbers, then charts (hit rate per day, "are the percentages right?" dots on the diagonal), then tables. Routines (patterns) keep their content, only the new look.
Chart colours checked with the colour validator: light #2f8f00 · #7429d1 · #0094b3 · #d86400, dark #2fb00a · #b44dff · #00a0bb · #f07510 (the bright neon stays for glow, not for chart fills).

### 0.40 · Map presets and a clearer menu (maintainer 02.12.) – built in 0.40.0
**Map presets** (app map and dashboard card, light and dark; one choice sets all map colour keys, each colour can still be changed):
1. **Neon (today)** – the current look and the owner's own colours stay unchanged.
2. **Light** – thick white walls with a soft shadow, a strong floor colour per room, devices as white pins with a coloured symbol. Fewer distractions than today.
3. **Grey** – floors, furniture and walls light grey (not beige); only devices, lamps, people and states keep their colours. Dark mode: dark grey.
Exception to the neon rule in CLAUDE.md, wished by the maintainer: preset 3 is grey on purpose; the controls stay neon.
**Menu**: areas in a side rail with icons (computer/tablet) or a bottom bar with Home · Map · People · Safety · More (phone); pages as tabs with a blue line (HA style); a page title plus the question the area answers; Settings and Experts below a line; counters on the area and on the tab.
**Limits**: no new map functions; links (#area/page) stay the same.
**Decided**: new users start with Light; a house with own colours from before 0.40 stays Neon. Each preset keeps its own colours and has a "Default" button. All presets work in the app map, the app 3D view and every card style (also "Model"). After the first review (maintainer 02.12.): Light and Grey are much simpler – room tone for everything in a room, white pins, no technical layers, low walls in 3D. Second review: real doors and windows, better light, dark rooms at night (day/night mode). Third review: a shadow option per preset (Off / Soft / Strong) like a model house. Map editor steps moved to 0.41.
**Tests**: presets set all keys light and dark; card and app use the same preset; menu in light/dark/390 px (gui_check); old links still work.
Mockup: presets.html (02.12.).

### 0.41 → 0.43 · Map editor in the order of the work (maintainer 02.12.; "mach es" for 0.41–0.46 on 03.12.) – built as 0.43.0
The maintainer: first sizes and rooms, then one thing after the other; put all floors on top of each other right at the start.
Steps (the same order as tabs, free to jump back):
1. **Floors & sizes** – all floors at once: outer size per floor (measure one wall), floor height, plan picture per floor; **stack the floors** (stairs over stairs, see-through) before any room is drawn.
2. **Rooms** – per floor: rooms from HA areas, outside areas, inner walls; spots (sofa, bed).
3. **Doors, windows & stairs** – openings on the walls, stairs that link the floors (already aligned in step 1).
4. **Devices** – receivers first (needed for locating), then motion sensors, contacts, lights, media; Bifrost suggests the room; plan check with "Fix".
5. **Furnish** – furniture, lamps, LED strips.
"View" (3D, see-through, colours, grid) is not a step: a small menu on the right of the step bar.
Inspector on the right, context menu with 6 entries, mini toolbar at the selection – as in the HTML concept.
**Built in 0.43.0:** step bar with 5 tabs (`PE_STEPS`), tools per step, "Delete" and "More" in every step, "Next step", hint per step, last step per device, check marks from the old setup guide (the guide box is gone), "View" menu (3D, see-through, colours, names). Defaults chosen: lamps are placed in step 5 with the device list; "grid" has no switch yet, so "View" shows names instead; inspector, context menu and mini toolbar stay as they were (no new 6-entry menu, no plan check with "Fix" beyond the motion warning).
Decision (03.12., maintainer away – default chosen): the steps are always tabs; a house without floors starts at step 1, and each step has a "Next step" button. No separate wizard.
**Version numbers (03.12.):** 0.42.0 is already out, so the next steps must have higher numbers (HA offers no update to a lower one): map editor = 0.43, icon designs = 0.44, 2D map styles = 0.45, 3D map styles = 0.46, floor switch = 0.47.

### 0.42–0.47 · New map design: colours, icons, house styles, floor switch (maintainer 02.12.) – built in 0.42.0–0.47.0
Source: the design file `bifrost-kartendesign-final.html` (example data only; goes to `docs/design/kartendesign-final.html` in step 0.42) and the prompt "neues Kartendesign".
Wish of the maintainer: closer to what the map already does today, and split into **colours**, **icons** and **house (map styles)**, plus the floor switch.

**What we already have (base for every step)**
- 0.40 presets: Neon, Light (room colour, white walls, real doors/windows, white pins, shadow), Grey (calm, only states coloured). They work in the app map, the app 3D view and every card style.
- Card styles: Aurora (2D), Glass (2D), Model (3D iso), Floors (stacked 3D), Time travel (replay).
- Shadow option (off/soft/strong), day and night, lamp light, low walls in 3D, room names on the floor.
- So: **Diorama ≈ Light + Model**, **Ton-Modell ≈ Grey + Model in matt white**, **Signal ≈ app 2D map in grey plates**, **Glas & Aurora ≈ card style Glass**. We change and finish these – we do not start again.

**Part A · Colours – "colour = state, shape = device" (step 0.42)**
- Exactly 6 state colours, one meaning each, as CSS variables `--people --motion --open --lightc --radio --alert` (light and dark values from the design; source stays the neon palette):
  people (teal) · motion now (lime) · open: door/window/gate/blind (orange) · light on (amber; RGB lamps in their real colour) · radio and locating (blue) · attention/problem (magenta).
- Everything calm is grey: furniture, walls, motion sensors without motion, closed doors.
- One colour table in the code (`STATE_COLORS` in the app and in the card) – a test checks that no other colour is used for a state on the map.
- Old double meanings go away: orange only "open" (no more climate, "not placed", garage); receiver ok = blue, silent = magenta; Bluetooth group colours leave the map (the symbol shows the group; lists keep a small mark).
- `CLAUDE.md` "Colours" and "House map icons" are rewritten to this concept (text below, shown to the maintainer first).
- Limits: room colours (Light/Diorama) are not state colours – they stay area colours, never one of the 6.

**Part B · Icons (steps 0.42 + 0.43)**
- 0.42 – **one line symbol set**: 24 px grid, 1.8 px stroke, round ends, `currentColor` (person, phone, receiver, motion, door, window, garage door, lamp, LED, spot, thermostat, speaker, TV, socket, blind, access, Bluetooth, tag, unknown, alarm, stairs, car). The 100 Bluetooth symbols of `bleicons.py` are redrawn in the same stroke. Same set in the app, the card and lists.
- 0.43 (built in 0.44.0) – **five icon designs**, each with the states calm / motion / light on / open / attention / person + name:
  1. Signal chip (circle; calm grey; active = coloured ring + halo; motion pulses; name as a chip),
  2. Glass bubble (glass ball with a highlight; active = filled; glow can be off),
  3. Drop pin (white drop like SmartThings; active = filled; the tip is on the place) – this replaces today's white disc pins of Light,
  4. Clay pin (white disc on a thin stand; active = only ring + symbol),
  5. Cube pin (rounded square on a stand; for the optional 3D Glass).
- Symbols and names have **the same size on the screen (≈ 24 px)** at every map size, zoom and screen width (counter-scale like today's `--u`).
- New setting **"Icon style"**: Automatic (fits the map style) or one fixed design. Description: "How devices and people look on the map."

**Part C · House – map styles (steps 0.44 + 0.45)**
- New setting **"Map style"** with 4 final styles (+1 optional). Map style = look of the house; icon style and colours (Part A/B) are separate. Saved for the app and per dashboard card (card YAML `style:`).
- 0.44 – **2D**:
  - **A · Signal** (default, also the editor look): grey plates on a base plate, rooms with a joint, furniture as fine grey lines, doors/windows as wall gaps (open = orange arc/line), real light glow, active room with a green inner glow, radio cloud as contour lines, **status line per room** ("21.5° · Light on · Motion", "Window open", "1 person"). Built from today's app map and card style Aurora.
  - **C · Glass & Aurora**: frosted-glass tiles (radius ≈ 22) over a colour gradient, soft light spots (people teal, motion green, light warm), glass bubbles, big room names bottom left with a green dot when active. Built from today's card style Glass.
- 0.45 – **3D (view only; editing stays 2D)**:
  - **D · Diorama** (was "Puppenhaus"): every room in its strong room colour (not pastel), white walls with real openings (door = gap, open = orange threshold; window = sill + glass + lintel, open = orange), furniture as blocks in the room tone, beds with pillows, soft floor shadow, drop pins, room names flat on the floor. Built from Light + Model.
  - **I · Ton-Modell**: matt white architecture model, no room colours; only states colour (active room light green, light warm, open orange), clay pins. Built from Grey + Model.
  - **B · 3D Glass** (optional, only after A, C, D, I): half-high glass walls, neutral blocks, cube pins.
  - **Pin rule (all 3D styles)**: a device on furniture stands on the furniture (foot at furniture height); all pin heads at the same height (≈ 1.55 m, people a bit higher); the stand is only as long as needed (at least 0.45 m above the top); never in a wall; pool and pergola do not count as furniture. Stand off: the head floats, with a small shadow dot on the place. Drop pins stand with the tip on the top or the floor.
  - **Map bar switches**: "Stand" (3D), "Glow" (light glow, aurora, icon glow, LED glow; without glow the map stays fully readable; no blur/glow element in the SVG), "Walls: flat · half · high" (default half; flat ≈ 0.2 m, half = today's cut height, high ≈ 2.5 m but the walls towards the viewer stay half-high). Stored per device / dashboard. Must fit at 390 px.

**Part D · Floor switch (step 0.47, every style) – built in 0.47.0**
- The current floor big in the middle, its short name (EG/OG/UG) top right; the other floors as small previews on the left: higher ones top left, lower ones bottom left, the nearest closest to the middle; works with 2, 3, 4+ floors (stack, scroll when there is little space).
- Click on a preview: the map fades and shrinks a little (≈ 300 ms), the new floor grows out of its preview (≈ 500 ms, ease-out); `prefers-reduced-motion`: fade only.
- Keyboard: previews are buttons with `aria-label`; arrow up/down changes the floor. The stacked 3D view ("Floors") stays as its own view.

**Decisions of the maintainer (02.12.)**
- **Presets and map styles stay two settings.** Preset = colours (Neon, Light, Grey, own colours, shadow). Map style = form (Signal, Glass & Aurora, Diorama, Clay model). Every combination works.
- **Every preset in 2D and 3D.** The map bar gets a **2D/3D switch** and a **shadow slider** (off … strong; the preset value stays the default).
- **"Puppenhaus" is called "Diorama"** (strong room colours, 3D).
- **Status line per room: the user chooses** in the map builder per room, up to 3 values from a list: people, temperature, humidity, light, motion, open (door/window/gate), media, CO2/air, power, blinds. Default: people · light/motion · open.
- **Time travel and stacked floors stay** as their own views next to the map styles; the new floor switch comes on top.
- **Order: both** – the map editor (0.41) and the map design (0.42–0.46) run side by side, step by step.
- The 0.40 day and night stays as an option ("Day/night" switch). The design dropped draft G only as a map style, not as a function.

**Data model**
- `housemap` map data stays unchanged (rooms, hull, doors/windows with length, furniture with kind and size). New only: default heights per furniture kind for 3D (as `h` in the design) and the setting entries `map_style`, `icon_style`, `stand`, `glow`, `walls` (validated: fixed lists; app API `api/map/colors` gets these keys; the bridge checks the same lists).

**Limits**
- Stdlib only, all SVG, no JS library (no three.js). 3D is an isometric drawing, not a real 3D engine.
- The editor stays 2D in the Signal look.
- Old card YAML (`style: aurora|glas|modell|stockwerke|rueckblick`) keeps working (mapped to the new names).

**Open questions for the maintainer**
- None left; building starts after "mach es".

**Tests (per step)**
- Colour table: every state has exactly one colour; calm devices are grey; no Bluetooth group colour on the map.
- Symbol set: every symbol has stroke 1.8 on a 24 grid; all 100 `bleicons` symbols exist in the new set.
- Icon size: `tools/gui_check.py` measures 20–28 px at 390/1280/1920/2560 px in every style.
- Pin rule: device on the kitchen island → foot on the island, head as high as the others; stand off → floating head + shadow dot.
- Glow off → no blur/glow element in the SVG.
- Walls flat/half/high: heights as above; front outer walls half-high at "high".
- Floor switch: previews top/bottom left for UG/EG/OG, keyboard, no overflow at 390 px.
- Settings: validation of every new key (app + bridge), old card YAML still works.
- GUI check light, dark, DE/EN, 390/1280/1920/2560 px; screenshots of every style.

**Steps (each one testable and releasable)**
- 0.42 Colours + line symbol set + CLAUDE.md + design file in `docs/design/`.
- 0.44 (was 0.43) Icon designs + setting "Icon style" + same size on screen. – **built in 0.44.0**, defaults chosen while the maintainer was away:
  - Auto: Neon → chip, Light → drop, Grey → clay. Bubble and cube only by choice (cube is for the later 3D Glass).
  - One global setting (not per preset), stored with the map colours; `api/map/colors` takes `icon_style`; card YAML `icon_style:` wins for one card.
  - App map: drop, clay and cube stand on the place (the head is lifted); the name sits under the foot. Motion pulses (CSS, off with reduced motion).
  - Card: the head stays on the point (names, badges and taps keep their place); drop/clay/cube draw a short tip or stand below. No pulse in the card (it draws per frame).
  - Lists (live list, devices) keep the round disc with the group colour. The 3D pin rule (foot on furniture, same head height) stays for 0.46.
- 0.45 (was 0.44) Map styles 2D: Signal (status line chosen per room) + Glass & Aurora; setting "Map style"; map bar: 2D/3D switch, shadow slider, "Glow". – **built in 0.45.0**, defaults chosen while the maintainer was away:
  - Setting "Map style" with the map colours (`api/map/colors` takes `map_style`): `signal` (default, stored only when it differs) or `glass`. 0.46 adds `diorama` and `clay` to the same list (`housemap.MAP_STYLES` = bridge `MAP_STYLE_IDS` = card/app `MAP_STYLES`).
  - Card YAML `style:` = `signal` | `glass` | `modell` | `stockwerke` | `rueckblick`; old `aurora`/`glas` still work. No `style:` = the map style of the app. Time travel and stacked floors stay their own views.
  - Status line: per room `status` (max 3 of people, temp, hum, light, motion, open, media, air, power, blinds), validated in the app and the bridge. No `status` = default people · light · open; in the default line "light" shows motion when no light is on. Calm values are left out (an empty line shows nothing). In the card the status line shows in Signal only, followed by the 0.35 values (without doubles).
  - App status values come from the room signals (people from the avatars; temperature, humidity, CO2 ≥ 1000, power ≥ 50 W found by name). Picker: map builder → room → "Status line" (chips, max 3, "Default").
  - Signal (app, Neon preset): grey plates, white/dark joint, active room in its state colour (glow in dark mode), furniture as fine grey lines, the radio cloud as rings. White/Grey presets keep their plates.
  - Glass & Aurora (app): aurora from radial gradients (no blur), frosted tiles radius 22, light spot per active room (people teal, motion green, light amber), big name bottom left with a green dot. Card: the existing Glass style plus name bottom left + green dot.
  - Map bar (app, live map): 2D | 3D, Shadow (Preset/Off/Soft/Strong) and Glow, stored per device in localStorage `bifrost.map.shadow` / `bifrost.map.glow` (try/catch). Card: same in the settings (look tab) and as YAML `shadow:` / `glow:`.
  - Glow off: no blur filter in the SVG (app: no `hmblur`, no lamp halos; card: `bl`, `bl2`, `blob` and their elements removed). Shadow filters only exist when a shadow is on.
  - Icons: card heads 20–28 px at every width (radius 12 px × 0.85…1.12 per kind, 1 icon unit = 1 screen px); app heads 25 px; app person names 12 px. Calm glass bubble with a grey rim.
  - ~~Open for later: doors/windows as real wall gaps and contour-line clouds in the card Signal style; frosted radius-22 tiles in the card Glass style.~~ **Done in 0.47.1.**
- 0.46 (was 0.45) Map styles 3D: Diorama + Ton-Modell, pin rule, switches "Stand" and "Walls"; then optional 3D Glass. – **built in 0.46.0**, defaults chosen while the maintainer was away:
  - Map style list = `signal`, `glass`, `diorama`, `clay` (app, bridge, card; a test checks it). Diorama and Clay model are 3D looks of the card style "Model" (`iso`); the old card style `modell` stays as the 3D model in the colours of the preset (not an alias of a new look).
  - The app setting Diorama/Clay opens the app live map in 3D (stacked floors as a model). The 2D map keeps its look; editing stays 2D.
  - Diorama: floor in the room colour (58 % light / 62 % dark), white walls, furniture in the room tone, drop pins. Clay model: matt white, colour only for active rooms (motion green, light warm, open orange), clay pins. Icon style Automatic follows the look.
  - Pin rule (card, app, `housemap.pin_place` for the tests): foot on furniture (`FURN_H` like the design file; cupboard = wall height; pool/pergola/jacuzzi/car do not count), head 1.55 m, people 1.75 m, stand ≥ 0.45 m, 0.25 m from every wall. Pins are drawn after the walls (card) and after all floors (app).
  - Stand: on by default; off = the head floats with a shadow dot. Walls: half by default (0.42 × wall); flat 0.2 m; high = full wall, but outer walls in front of the house centre stay half. Also for the old "Model".
  - Stored: app per device (`bifrost.map.stand` / `bifrost.map.walls`, try/catch); card per view (local storage) and YAML `stand:` / `walls:` (validated, clear error).
  - App 3D: room edges as walls with door gaps (open = orange threshold) and windows (sill, glass, lintel; open = orange); room names flat on the floor.
  - Later: optional 3D Glass (glass tiles + cube pins) – still open. ~~Real wall gaps for doors in the card~~ **done in 0.47.1** (threshold, sill, glass, lintel).
- **0.47.1 polish – built** (03.12.): card Signal wall gaps (open = orange arc/line, closed = grey) and contour-line radio cloud; card Glass frosted tiles (radius 22); card Diorama/Clay doors as gaps with threshold, windows with sill + glass + lintel; app 3D room names 12–20 px after the walls; walls "high" only on the current floor (app; the card shows one floor); narrow card (< 560 px): calm things as grey dots, one status value; app floor badge removed (the heading shows the name), card badge kept. **Still open:** 3D Glass style; the card 3D room names on the floor are still small; the first app render can open 2D before the map style arrives (3D then needs one tap); multi-rectangle rooms in the card Glass tiles have no outline.
- 0.47 (was 0.46) Floor switch for every style – **built in 0.47.0**. Defaults chosen on 03.12. (maintainer away):
  - App live map: the switch replaces the list of all floors below each other. The option "Floors side by side" (wide screens) keeps the old grid; the 3D view and full screen stay.
  - Card: the existing floor previews moved from right to left (top group, spacer, bottom group); the old floor tabs show only when the previews are off.
  - Order rule: one function in the card (`floorSwitchOrder`) and the app (`fswOrder`), checked by a test; outside-only floors count as level −0.5.
  - 390 px: a narrow column (46 px card / 52 px app) with the short name only; the map moves right and is never covered.
  - The current floor in the app is stored per device (`bifrost.fswFloor`, try/catch); start = level 0. No new setting.
  - The hint "maybe on another floor" changes the floor instead of scrolling.
  - Tests: tests/test_v047.py (order for UG/EG/OG and 5 floors, card = app, arrow keys, aria, reduced motion, one floor, texts).

**Proposed new text for `CLAUDE.md` (Colours + house map icons) – shown before it is changed**
> **Colours: colour = state, shape = device.** Exactly 6 state colours from the neon palette (`--people` teal, `--motion` lime, `--open` orange, `--lightc` amber or the real RGB colour, `--radio` blue, `--alert` magenta), each with one meaning. Everything calm is grey (furniture, walls, sensors without an event, closed doors). Light mode saturated, dark mode with glow. Room colours (area colours) are not state colours.
> **House map icons:** one line symbol set (24 px grid, 1.8 px stroke) for everything incl. the 100 Bluetooth symbols (`bleicons.py`); the design (chip, bubble, drop, clay pin, cube) follows the map style or the setting "Icon style". Calm = grey symbol, active = state colour. People: teal with the symbol of their device and the name as a chip. Unknown Bluetooth devices: grey "unknown" symbol (magenta while nobody is at home). Icons and names are always ≈ 24 px on the screen.

### Idea · New navigation, plain names, map editor in modes (requested 02.12.) – navigation and names built in 0.38.0, map editor see 0.39
Analysis: today 6 areas with 21 sub-tabs, the map has its own inner tabs Live/Configuration/Signal again, about 100 editor controls; "Signal" has 3 meanings, "Rückblick" 2, gateway/proxy/receiver 3 words for one thing; English left in German texts. Others: Device Floorplan (steps measure → rooms → devices, explorer to place/placed/new, inspector with folded sections), Easy Floorplan (plan check with one-click fixes), Floor3DX (pick in the picture), HA removes its global "Advanced mode", Apple/Google reduce to 3 tabs.
Proposal (HTML prototype delivered in the chat):
- **Areas**: Home (Now, Today) · Map (Live, Edit) · People (Who is where, Manage) · Locating (Receivers, Measuring points, Devices nearby) · Routines (Different today, Our everyday life) · Safety (Events, Questions for you, Alarm system) · Settings (Sensors, Messages, House & pets, Backup & language) · **Experts** (Accuracy, Learning, Locating fine, Raw data) – separate, at the bottom, no global switch. Phone: 5 tabs (Home, Map, People, Safety, More).
- **Names**: Gateway/Proxy → Empfänger (receiver); Einmessen → Messpunkte setzen; Signale → Sensoren; Heimdall → Sicherheits-Check; Bilanz → Genauigkeit; Rückblick (learning) → Nachträglich geprüft, (card) → Zeitreise; Zeugnis → Trefferquote; Evidenz-Waage → Gewicht der Sensoren; Echo → Folgt Bifrost; Beweise → Sichere Zeichen; Vorfälle → Ereignisse; Zone → Platz; Hülle → Aussenwand; one word each for delete, turn, blinds. All into GLOSSARY.md.
- **Map editor**: 5 modes in work order (Build · Furnish · Devices · Plan & sizes · View), max 8 big buttons each (one-row ribbon); library on the left ("not on the map yet", room suggested); inspector on the right with 2–4 folded sections and a one-line summary; mini toolbar at the selection (3–4 actions); context menu one level, 6 entries in a fixed order (Edit · Duplicate · Turn · one typical · Hide · Delete) with shortcuts; status line with plan check and "Fix"; first start = 5-step wizard. Visible controls ~45 → ~16.
- **Steps**: 0.38 names + navigation · 0.39 map editor modes/inspector/context menu/plan check · 0.40 wizard, tap = act, room sheet, search · later real 3D, replay, scan import.

### Idea · The best house map (requested 02.12.) – waiting for the maintainer's choice
Comparison with Picture Elements, ha-floorplan, floor3d-card (and forks), Home Assistant 3D Floorplan, Easy/Device Floorplan, ESPresense Companion (HTML delivered in the chat). Bifrost's chance: no other map joins presence, locating, safety and control. Proposals, in the suggested order:
1. **Tap = act, a room = a remote** – tap a lamp to switch it; tap a room for a sheet with everything in it; swipe to the next room; long press for the history.
2. **Editor in 5 steps** – outer size · rooms from HA areas · doors/windows · devices (room suggested) · furniture from templates; expert tools under "More".
3. **Real 3D as a second view** – Bifrost builds the 3D model from its own plan (no Sweet Home 3D), free orbit, real occlusion, sun and shadows; three.js loads only when chosen, the SVG stays the default.
4. **Time travel and heat map** – a slider replays the day; a weekly heat map of where most happens.
5. **Scan import** (Apple RoomPlan / LiDAR or a Sweet Home 3D file) and **6. wall-tablet mode** (full screen, dark at night, reduced motion, list for screen readers, measured on an old tablet).
Each one gets its own section here before it is built.

### 0.37 · Decided by the maintainer (02.12.) – yes/no list – built in 0.37.0 (with gateway status, visitors, light, projector steps)
Answers to the open points of the full chat review:
- **Yes – build now (0.37):**
  1. **Visitors on the map** – an unknown or named Bluetooth device near an entrance shows as a visitor token at that entrance (live map and card); it disappears when the device is gone.
  2. **Push for named visitors** – per named visitor a switch "push when they come" (default off); one push per visit, through the push target of Setup.
  3. **Learned wall and ceiling damping** – calibration points teach one damping value per wall type and per ceiling (wood house!) instead of the fixed values; limits 0–20 dB, falls back to the fixed values with too few points.
  4. **Signal map from calibration points** – the Signal tab shows the measured coverage around each point (good / weak / none) next to the estimate.
  5. **Calibration without walking** – a motion sensor fires and only one phone is near: that moment becomes a calibration point (weak weight, only for placed sensors with a known room).
  6. **Echo signal → suggest "Proofs"** – a signal that only follows Bifrost gets the suggestion "move to Proofs" with one tap.
  7. **Remove the MQTT fallback** – the bridge is required for Bifrost's entities; MQTT code, option and tests go.
- **Later (stay here):** regular visitors (postman, cleaner) by Bluetooth; calendar words in pattern names; local LLM names patterns.
- **No:** linking a wall button to a mode.
- **Laptop session (read only, no code):** bridge shows 0 devices; three lux sensors unavailable; list of the real sensors; light error in the 3D bathroom.
**Tests**: visitor token appears/clears; push once per visit and only when switched on; damping fit with synthetic points (converges, clamps, falls back); signal map cells from points; motion anchor only with one phone near; echo suggestion; no MQTT import left.

### Next version · Bluetooth check – which Bluetooth entities make sense (requested 27.11.)
Goal: with Shelly proxies, Private BLE Device, Bermuda or iBeacon a house quickly gets dozens of Bluetooth entities (one distance and one signal strength per scanner and device, trackers for TVs, watches, neighbours' phones). Bifrost recognises by itself which of them help and suggests the rest to switch off.

**Kinds Bifrost recognises (HA standards, integration as fallback)**
- *Presence of a device*: `device_tracker` with `source_type: bluetooth_le` (Private BLE Device, iBeacon) → useful as a person source.
- *Room of a device*: Bermuda "Area" sensor → useful as a room source (already used for avatars).
- *Distance / signal strength per scanner*: Bermuda `distance_to_*`, `*_rssi`, Private BLE `*_signal_strength` / `*_estimated_distance` → raw values; noisy, Bifrost does not need them once a tracker or area exists → suggest switching off.
- *Scanner itself*: Shelly / ESP Bluetooth proxy entities → not a signal of presence.

**Checks per Bluetooth device (learned, no setting)**
- *Moves with a person*: comes home / leaves within minutes of a phone or an access code that belongs to a person (co-occurrence ≥ 80 % over ≥ 5 arrivals) → suggest "belongs to <person>".
- *Stationary*: practically always "home" for weeks, never away (TV, speaker, a fridge, the neighbour's device behind the wall) → "not a person – switch off?".
- *Rarely seen / flapping*: appears briefly and disappears (passers-by, random addresses) → "brings nothing".
- *Room reliability*: how often the area changes within a minute (ping-pong between two scanners) → if high, the room is shown only as "in the house" (already the avatar rule) and the source counts as weak.
- *Coverage*: rooms that no scanner ever reports → hint "no Bluetooth scanner here".

**UI**
- Setup card "Bluetooth" (replaces the help card when Bluetooth entities exist): devices found, per device the verdict (person source / room source / stationary / rarely seen / raw value) and the suggested action; one-tap "belongs to" suggestion.
- The existing filters "Brings nothing" / "Slow" also cover Bluetooth raw values.

**Limits**
- iPhones only appear with their IRK in Private BLE Device; without it they are random addresses and can only be "rarely seen".
- Co-occurrence needs a few arrivals per person (about a week).

**Open questions**
1. Suggest switching off raw distance/RSSI entities in one go ("switch off all 24 raw values"), or one by one?
2. Should a stationary device that is "home" exactly when somebody is home (e.g. a laptop) be offered as a weak person source?

**Tests**: classification of Bermuda / Private BLE / iBeacon entity names and attributes, co-occurrence suggestion on the simulator, stationary and flapping devices, room ping-pong, GUI check.

**Extension (27.11.) · Raw devices the Shellys hear – "what is that?"**
Most devices the Shelly proxies hear never become an entity. Home Assistant still sees their advertisements (Settings → Bluetooth → advertisement monitor). Bifrost reads them read-only over the WebSocket (`bluetooth/subscribe_advertisements` – to be verified on the maintainer's HA version) and shows them in a Setup card **"Bluetooth devices nearby"**:
- **What it is** – from public identifiers, no guessing of persons: manufacturer from the company ID in the manufacturer data (e.g. 0x004C Apple, 0x0075 Samsung, 0x0006 Microsoft, 0x00E0 Google), service UUIDs (Fast Pair, Find My, Tile, BTHome, Xiaomi), Apple message type (iPhone/Watch "nearby", AirPods, Find My tag), the advertised name if any, TX power.
- **Where** – which Shelly hears it best and the signal strength (≈ room), how stable that is.
- **How often** – first/last seen, share of the day present, home/away rhythm compared with the phones; random-address devices are grouped ("12 changing Apple addresses") instead of listed one by one.
- **Verdict and action** – stationary (TV, speaker, neighbour) / moves with a person → "belongs to …?" / passer-by. If a device is useful, Bifrost says how to turn it into an entity (iBeacon, Private BLE Device with IRK, BTHome, Bermuda).
- **Privacy** – addresses stay in the app's own storage, are shown shortened, never exported or logged; devices seen < 3 times in a week are forgotten.
Limits: iPhones and modern Android phones rotate their address every ~15 min – without an IRK they can be counted and typed ("an Apple phone"), not identified. Needs the Bluetooth integration in HA with the Shellys as proxies (active scanning gives names).

**Concept v2 (27.11.) · Setup section "Bluetooth nearby" – what we can use it for** – mockup: private artifact "Bifrost Bluetooth"
*Data path.* Read-only WebSocket subscription to HA's advertisements. Advertisements arrive many times per second, so Bifrost aggregates in memory per device and minute (best scanner, RSSI, seen yes/no) and stores 5-minute buckets only. Caps: 500 devices, 14 days; a device unseen for 14 days is forgotten unless the owner named it. **Off by default** – switch "Record Bluetooth surroundings" with an explanation.

*Recognisable or not.* Each device gets "recognisable: yes / until restart / no" from its address type: public or static addresses (TVs, speakers, sensors, car kits, scanners, many fitness bands) are stable; phones rotate (resolvable private) and are only counted per type ("3 Apple phones nearby") – never followed.

*Groups (learned, no setting)*
- **House devices** – stationary, heard all day by the same scanner (TV, speakers, BTHome sensors). Use: scanner health ("Shelly garage no longer hears the freezer sensor").
- **Moves with a person** – comes and goes with a phone or code ≥ 80 % → "belongs to …?". Use: extra person source (watch, car kit, earbuds).
- **Regular visitors** – not stationary, seen on ≥ 3 different days in 4 weeks, stays < 30 min, first heard by an outdoor or entrance scanner, often at similar times (e.g. Mon–Fri 10:15–10:25). The owner names them ("Post", "Cleaner", "Grandma"). Use: explains an "unknown person" at the door, identity step in the incident chain ("approach: Post"), optional push "Post was here 10:22", `binary_sensor.bifrost_visitor_<slug>`.
- **Passers-by** – seen once or twice, weak signal, outdoor scanner only → hidden, only counted.
- **Phones nearby (anonymous)** – number of rotating Apple/Android phones in the house now vs. usual; a weak extra presence clue that needs no IRK (cannot see children without a phone, never decides alone).

*UI (Setup → "Bluetooth nearby")*: KPI row (scanners, devices now, regular visitors, phones nearby); filter chips per group; per device: type icon and label from public identifiers (manufacturer, Apple message type, service UUID, name), best scanner ≈ room with signal bar, 7-day rhythm strip, visits and typical time, verdict pill, actions *Name*, *Belongs to person*, *Ignore*, *Use as entity* (explains iBeacon / Private BLE Device / BTHome / Bermuda).

*Position (triangulation, 27.11.).* Every advertisement carries the scanner (source) and its RSSI, so for one device Bifrost gets a vector "Shelly hall −62, Shelly living −71, Shelly door outside −80 …". Geometric trilateration (RSSI → metres → circles) is poor indoors (walls, bodies, antenna direction, ±5–10 dB noise) – Bifrost uses **fingerprints** instead and learns them itself:
- each room gets a typical RSSI vector; calibrated automatically from stationary devices in rooms with a known area (TV in the living room) and from moments when only one room's motion sensor fires while a device is heard;
- a device is placed in the room whose fingerprint is nearest (k-nearest neighbours), with a confidence; below it only "in the house" / "outside" (same avatar rule as today);
- the most useful answer is **inside or outside**: a visitor device at the front door vs. in the hallway; this works with two scanners per entrance (one outside, one inside);
- optional: if the Shellys are placed on the floor-plan grid (House tab), the position is drawn as a soft dot between them – shown as an area, never as an exact point.
Accuracy to expect: room level (2–5 m) with ≥ 3 scanners hearing the device; Shelly scanning misses packets, so positions are smoothed over ~30 s. Rotating phones can be placed for as long as their address lasts (~15 min) – enough for "2 phones in the upper floor", never for following a person.
*Limits.* No guarantee: a postman is only found if they carry something with a stable address (handheld scanner, van, band); rotating phones are not recognisable. Bluetooth reach goes through walls – a neighbour can look like a "house device".
*Privacy.* Third-party devices are recorded only as type + shortened address, never exported, logged or sent anywhere; names come only from the owner; forgotten after 14 days. The owner is responsible for informing regular visitors where the law asks for it.
*Open questions.* Place the Shellys on the floor plan, or is their HA area enough? Off by default – yes? Retention 14 days – ok? Push for named visitors ("Post was here") – yes/no? Use "phones nearby" as a weak evidence signal or only display it?
*Tests.* Aggregation and caps; address-type → recognisable; grouping on a simulated week (TV, watch with a person, Mon–Fri visitor, passers-by, rotating phones); forgetting after 14 days; naming creates the visitor entity; no address in logs; GUI check light/dark/390 px.

### Done in 0.10.0 · Signal value – which sensors help, which are useless (requested 27.11.)
Decisions: only suggest switching off; useless/slow signals disappear from the House tab, a separate button shows the archived ones.
Goal: Bifrost reads every entity and learns by itself which signals help to tell "home" from "empty" – and which bring nothing (e.g. aggregated presence zones from another system that stay "on" for a long time, sensors that hardly change). Filterable in Setup.

**What Bifrost measures per signal (no setting needed)**
- *Information*: the evidence weight learned from hindsight (how much more often it fires when somebody is home than when empty). Near 0 = says nothing.
- *Activity*: state changes per day; *hold*: typical time it stays "on". A presence zone that stays on for an hour after the last person left is slow and says little about "right now".
- *Timeliness*: does it fire early in a path (first after a door) or only long after other sensors – aggregated zones come late.
- *Duplicate*: fires almost always together with another sensor (already detected) – one of the two is enough.
- *Doctor*: dead, chatty, often unavailable (already detected).

**Verdict per signal** (shown as a pill, with the reason): **Valuable** · **Helps a little** · **Brings nothing** · **Slow (zone)** · **Too few data**.

**Setup**
- New filter chips "Brings nothing" and "Slow / zone" next to the existing filters; the counts show at a glance how many signals are useless.
- Optimisation suggestion "Switch off – brings nothing (reason)". Bifrost never switches off by itself – the owner decides (option: later automatically after 30 days?).
- Card "What Bifrost sees" shows per kind how many are valuable.

**Limits**
- Needs hindsight labels: until the evidence scale is ready the verdict is "too few data" (except dead/chatty/duplicate, which work from day one).
- A sensor that only matters for one rare situation (e.g. a garden door in summer) may look useless in winter – the verdict uses the last 8 weeks and says so.

**Open questions**
1. Only suggest switching off, or also switch off automatically after a while?
2. Should signals that bring nothing still appear in the House tab (greyed out) or disappear there too?

**Tests**: verdicts on the simulator (a slow zone sensor that stays on for an hour, a dead sensor, a duplicate, a valuable motion sensor), filter counts, optimisation text DE/EN, GUI check.

### Done in 0.7.0 – 0.9.1 · Plan from the full review and proposal v2 (agreed 27.11., built 27.11.)
Done in 0.9.1: event lane per area (House tab), old 0.3 views, timeline/dashboard and the old chain CSS removed. Still open: tuning of the hindsight thresholds on real data (Balance shows the result).

Mockup: proposal page "Bifrost Vorschlag" (private artifact, example data). Decisions of the maintainer: avatars in rooms yes, one floor plan per floor, status shows Home / Asleep / Away + "in progress", Bifrost's own IRK store goes away (IRKs live in HA's Private BLE Device).

**Core idea:** Bifrost must not learn from its own decisions. Truth comes from hindsight facts, "That's wrong" and answers. Several detectors (like a security operations centre) check each other; Heimdall keeps the last word for "empty".

#### 0.7 · Safe foundation, HA standards, chain design
- Safety fixes (see "Safety fixes from the review" below): guard failure ⇒ Unknown + guard not ok; persist guard state + "Unknown – collecting" after restart; only an unexplained exit lowers unknowns; unmapped access value = medium, not strong; "That's wrong" on a wrong "empty" sets unknowns ≥ 1; exit only with confirmation (outside motion, phone leaves, lock from outside, car leaves) – otherwise "door used, direction open".
- **Visibility per person, derived automatically** from the assigned sources: good (GPS phone `source_type: gps`, BLE with room, code/NFC), medium (`source_type: router`, BLE without room), invisible (no source). Strength from the HA standard `source_type`, no longer from a list of integration names. Invisible persons count as home until facts say otherwise (learned companionship "leaves with person B", calendar words with the name, confirmed exit). People tab shows a visibility bar and the sources.
- **Setup card "What Bifrost sees in your home"**: per kind (motion, doors, locks/access, phones, Bluetooth, light/buttons, media, air/water, power, calendars, modes, alarm panel, cameras, robots/cars) the number found and what it enables. Recognition by domain, `device_class`, `source_type`, unit, area, floor – never by vendor. New standard sources: `alarm_control_panel` (armed away = strong "empty" label), camera person counts (count > 0 = motion), Bermuda area sensors (room per person), `event.*` button presses.
- **Remove Bifrost's own IRK store** (`/api/irk`, Bluetooth key card): iPhones via HA "Private BLE Device" (key stays in HA) → `device_tracker` with `source_type: bluetooth_le`; rooms via Bermuda (HACS); tags via iBeacon Tracker. Shellys are only Bluetooth proxies. Migration: if keys are stored, show a banner with the steps and a "Delete keys" button; never export keys. Docs (EN/DE) get a "Bluetooth with Shelly" how-to.
- **Pattern chain design (new)**: header card with KPIs, step tiles with icon and share, real connecting lines (fork for OR, join for AND, dashed for companions), groups "OR · one of them", "AND · all, any order", "COMPANION", optional dashed, NOT red, ✓ on done steps of a running routine, sub-patterns expand inline with their own lines. Simple (plain sentences) / Technical (entity → state, spans, shares). Neon accents, light and dark, HA look. The word "level" stays out of the UI.
- Clean-up: remove `patterns.py` (0.3 miner) – its `binary_sensor.bifrost_pattern_*` move to "patterns as entities"; remove `calendars.py` (calendar tab uses calwords); move unused `location.py` parts back to NEXT; remove `s1–s3.png`; structured reasons instead of regex translation for new texts; fix English leftovers in the German UI.
- Stable pattern ids (kept on re-learning with same goal and ≥ 80 % token overlap).

#### 0.8 · Truth instead of self-confirmation
- **Hindsight labeller**: every night the past day is split into certainly empty (confirmed exit → no indoor activity at all → entry), certainly home (indoor activity, modes), unclear. All learning (routines, calendar words, inside/outside, disturbances, durations, signal weights) uses only these labels plus owner labels and answers. `learning.py` trust-from-decisions is removed.
- **Evidence scale**: per signal a learned weight (log-odds), summed and explainable; calibration chart in Balance. The rule engine stays as fallback.
- **Status shows a probability per state**: Home / Asleep / Away with % (sum 100 %), the top state above; "in progress: leaving 60 %" when a chain runs; "Unclear" when no state reaches 70 % or Heimdall blocks, always with the reason. Entities `sensor.bifrost_p_home`, `sensor.bifrost_p_asleep`, `sensor.bifrost_p_away`.
- Realistic simulator (persons without phone, flapping trackers, rooms without sensors, animals) and local backtesting against the stored event history.

#### 0.9 · Control room and house
- **House tab**: per HA floor the HA areas become rooms on a fine grid (36 × 24), first arranged from learned neighbours. The owner picks a room and paints its cells (any shape, e.g. L-shaped hallway), eraser. Neon outline and fill by state: grey quiet / no signal, green motion, orange window/door open, yellow light, magenta media, red unexplained. Label with name, sensor counts, last activity. **One floor plan image per floor** as background (stored locally, max 2 MB, validated). **Person avatars** in the room when a room source (Bermuda) exists. Tap → details: signals with origin, learned paths to neighbours.
- Detectors: baseline per signal × hour of week (rarity in bits → deviation "rare"), path matrix (Markov transitions; impossible jumps and new paths → "contradiction"), routines clustered first (several plans per goal, per person), drift.
- **Incidents** bundle detector hits into one chain: approach → access → inside → identity, score, answers "That was us / Don't know / Unknown".
- Patterns as HA entities (section below), learning-progress card, tabs 11 → 7 (Status · People · House · Patterns · Incidents · Balance · Setup).

#### Tests (all versions)
Guard failure fails closed; guard state survives restart; exit/unknown counting; visibility from `source_type`; IRK migration banner and delete; source catalogue counts; chain rendering (OR/AND/companion lines, expand, simple/technical); hindsight labels on synthetic days; evidence weights and calibration; probabilities sum to 100; cell painting, floor plan validation (type, size); avatars only with a room source; GUI check light/dark/390 px, DE/EN.

### Done in 0.9.0 · Recognised patterns as HA entities (requested 27.11.) – REST entities, MQTT later
Goal: every pattern Bifrost recognises (blocks, people, routines) can be published as its own Home Assistant entity, so owners can use it in their own automations (e.g. "departure in progress" → turn off the heating early, "entry via garage" → light in the hallway).

**Setup**
- New section "Patterns as entities" in Setup: one row per recognised pattern with a switch "Create entity" (default **off**), the entity id that will be used, and the current state.
- Same switch on each pattern card in Pattern recognition (shortcut, same setting).
- Global option `pattern_entities` (on/off) in the app config; off removes all pattern entities.
- Only confirmed patterns can be published (not "suggested" / "not voting yet").

**Entities per pattern type**
- 🔁 Routine → `binary_sensor.bifrost_<slug>`: `on` while the chain is complete (within its window), attributes `progress` (e.g. 3/5), `goal`, `who`, `precision`, `last_seen`, `expected_next` (from timing).
- 🔁 Routine, optional second entity → `sensor.bifrost_<slug>_progress` in % for "arriving soon / leaving soon" automations.
- 🧱 Block entry/exit per door → `binary_sensor.bifrost_<slug>` pulses `on` for a short hold (e.g. 60 s) after a detected entry/exit, attributes `door`, `direction`, `explained`, `who` (person id only if person entities are on).
- 👤 Person → already exists as `sensor.bifrost_person_<slug>`; the switch is shown here too, so all is in one place.
- The existing 0.3 patterns (`binary_sensor.bifrost_pattern_<id>`) move into the same mechanism (migration: enabled → entity on).

**Stable entity ids (important)**
- Today a routine id is a hash of its tokens: a new or replaced sensor changes the id and would break the owner's automations.
- Proposal: when the owner switches the entity on, Bifrost stores a **slug** (default from goal + door/person, editable, `[a-z0-9_]`, unique). When a pattern is re-learned, the new version keeps the slug if it is the same pattern (same goal, ≥ 80 % token overlap – the hygiene rule we already use). If the pattern disappears, the entity becomes `unavailable` with attribute `reason: pattern no longer recognised` and a hint appears in Questions; it is never silently reassigned.

**Limits / decisions needed**
- Entities created via the HA REST API (`set_state`) have no unique_id: not editable in the HA UI and gone after an HA restart until Bifrost publishes again (same as today's entities). Alternative MQTT discovery would give real entities but needs a broker and a client (not stdlib). Proposal: keep REST, document it; MQTT later as an option.
- Safety: pattern entities are information only. They never feed `empty_confirmed` and the docs say clearly: do not use them to disarm.
- Privacy: friendly names may contain person/door names – stay local in HA, never in logs; example data only in docs/tests.
- Budget: max e.g. 30 pattern entities, update only on change (plus every 15 min).

**Open questions for the maintainer**
1. Do blocks (entry/exit per door) get an entity too, or only routines?
2. Pulse (short `on`) or `event` entity style for entries/exits?
3. Progress sensor in % – wanted, or is the attribute enough?

**Tests:** slug stability on re-learning, unavailable when pattern disappears, switch off removes entity, migration of 0.3 patterns, validation of the slug input, UI check (light/dark, 390 px, DE/EN).

### Done in 0.7.0 · Safety fixes from the review (27.11.)
Found in a code review; recommended **before** new features:
1. Guard fail-open: if `brain.tick()` raises, the plain rule decision is used and `guard_ok = all([])` is True → must be Unknown + guard not ok.
2. Guard state (`unknown_min`, last entry/exit, suspicion) is in memory only → persist it; after a restart Unknown – collecting for N minutes (promised in §6.3, not built).
3. Every exit lowers `unknown_min`, also when a known person leaves → only an unexplained exit lowers it.
4. An unmapped access value (`unknown`) counts as a **strong** explanation → weak until the owner maps it; "denied" detection by keywords is fragile.
5. Learned "unreliable" confirms itself (ignored → Away stays stable → fires again → less trust) → labels from independent facts, and a way back.
6. No household defined → people check passes → block `empty_confirmed` in the gate until the household is defined.
7. Smaller: reasons translated by regex on English text (structured reasons would be safer), `service.py` god class, night = hour < 6 fixed, stale engine docstring, old screenshots `s1–s3.png` in the repo root.

### Idea · Learning progress (requested 27.11.)
- Card "Learning progress" at the top of Pattern recognition: learning since, events collected (today/total), last and next learning run, button "Learn now".
- "Almost there": candidates below the thresholds with progress bars – routines (seen x of 5, precision), entrances (openings with direction x of 5), neighbours (count, walking time), people timing (weekdays learned), calendar words (x of 5).
- "Newly detected": patterns that just passed, with date; badge "New" for 7 days in the lists.
- Simple / Technical: Technical shows thresholds and tokens/entity ids.
- Optional entity `sensor.bifrost_learning` (done / in progress).
- Needs: routines.mine and blocks.learn keep candidates instead of discarding them; first-seen date per pattern.


### Idea · Any home, not just ours (review 27.11.)
What homes typically have, and where Bifrost still has gaps:
- **Smart locks** (Nuki, Yale, August, Loxone): who unlocked is often an *attribute* (`changed_by`, user) or an event, not the state. The access system must read attributes and `event.*` entities.
- **Apartments**: one entrance, no outside sensor, a shared staircase. Direction must work with door + inside motion only (motion before = leaving, after = arriving); staircase motion is outside.
- **Camera person detection** (Frigate, UniFi Protect, Reolink): often a *count* (`sensor.*_person_count`) – treat count > 0 like motion instead of dropping numbers.
- **Room presence** (mmWave zones like Aqara FP2, Bermuda/ESPresense BLE): area or zone sensors per person – use as person source with room.
- **Router-only phones** (UniFi, Fritz!Box, without app): flap when iPhones sleep – longer hold time per integration, warn about random MAC addresses.
- **Pets**: pet-immune vs. normal motion; a household setting "we have pets" that lowers trust in floor-level motion at night.
- **Shift work, home office, long holidays, holiday homes**: unknown-reset after 12 h and "away" thresholds per household; holiday mode from calendar.
- **Shared flats / roommates**: several households under one roof – "empty" per household is out of scope; say so in the docs.
- **Minimal homes** (only phones + a few lights): Bifrost must stay useful with phones and power spikes alone and say clearly what it cannot know.
- Onboarding: ask once "house or apartment? pets? alarm system? access system?" and tune defaults and suggestions.


### Done in 0.5.0 · Access events as learned steps (27.11.) – except: smart-lock `event.*` user fields vary by integration, check with real devices
- Every unlock becomes its own event and routine token: `access:<entity>:<user>` (reader + person or "household" for the shared code) – routines learn e.g. "garage gate → NFC garage Person A → cloakroom" even without entry detection.
- Match by user number as well as by name (numeric states from access entities are kept, not dropped).
- Detect "denied / verweigert / invalid / falsch" in the reported value: never an explanation; repeated denials → suspicion / question.
- Smart locks: read `changed_by` / user attributes and `event.*` entities (Nuki, Yale, August, Loxone).
- Per-person count also for unlocks, shared code counted as household.


### Done in 0.6.0 · Remove roles completely (27.11., extends "roles mostly automatic")
- Setup per signal: on/off, category, belongs to. Categories gain "Access" (was role Identity) and split "Modes" into "mode: someone home" (guest/sleep, was Blocker) and "mode: away" (holiday/away). Noise = switched off (robots auto-detected). Trigger = learned entrance or door name; Context/Truth from category.
- Migration: Noise → off, Identity → Access, Blocker → mode: someone home. Role guide removed; optimisations check categories only.

### Done in 0.6.0 · Roles mostly automatic (27.11.)
Today the user picks category **and** role. Since 0.4 Bifrost learns most of what roles express:
- Trigger ⇐ learned entrances (door roles); Noise ⇐ learned trust, origin (automation/timer); Context ⇐ category calendar/weather; Truth ⇐ alarm/lock; Identity ⇐ name/lock.
- Only **Blocker** (guest/sleep mode) is a hard rule the user must decide.
Proposal: the role follows from category + learning; Simple Setup shows only category, "Belongs to" and three switches (counts as activity / prevents "empty" / noise). Technical keeps the role dropdown as override. Engine: Trigger = learned entrance or door to the outside by name.

## 6 · Details

### 6.1 Data and pre-processing
- Sources: all included HA entities (state changes), calendars, device trackers, BLE, later Loxone read-only (individual detectors, alarm state, NFC user) and UniFi.
- **Rising edges only** as events (hold/overrun times ignored); learned **latency and time blur** per sensor; two triggers closer than the blur count as simultaneous.
- **Duplicates** (same detector via Loxone and HA) detected because they always fire together → merged.
- Debounce; unavailable/unknown handled as "no data", never as "off".
- Own event history (raw ~90 days, then counters only), times stored in UTC, windows learned in local time (DST-safe).

### 6.2 Pattern recognition (one engine)
#### 6.2.1 Blocks
- **Entries/exits:** outside motion → door → inside motion = in; inside → door → outside → silence = out. Without an inside sensor near a door the direction is "unknown".
- **Inside vs outside sensors:** fires before a door opens or while the house is confirmed empty → outside.
- **Door profiles:** per door/window and time of day: entries, exits, "opened from inside only" (ventilation, garden) → role suggested ("door B is only opened from inside – garden door?"). Main entrance by real use.
- **Neighbours and walking times:** A then B within seconds, repeatedly → neighbours with walking time; builds the **house map**. Learned without any home/away outcome.
- **Counting:** non-neighbours firing faster than any walk = at least two people (lower bound for the ledger).
- **Garden instead of away:** phone in zone, garden door used last, outdoor/garden activity.
- **Known disturbances:** isolated trigger without entry and without follow-up on neighbours (animals, robot) → disturbance block.
- **Sensor doctor:** dead sensors, chatty sensors, trackers almost never "home", phones with changing Wi-Fi address.
#### 6.2.2 People
- Defined only in the People tab: name (local), sources (tracker, IRK, calendars, NFC user, tag – or none), "may be home alone", type (household / regular visitor).
- **Ledger:** per person home / away / unclear, plus **unknown: at least N** (unexplained entry raises it, exit with silence lowers it).
- A person without any source counts as home until proven away (with an adult who may not leave them alone, schedule + exit, tag).
- **Explanation strength:** NFC strong · companion app with GPS medium · BLE/Wi-Fi weak; at night or at rare doors a weak explanation is not enough.
- Optional entities `sensor.bifrost_person_<slug>`; IRKs stored locally, masked, never logged.
#### 6.2.3 Routines
- Built from blocks and people events with conditions (weekday, time window, calendar words, day type).
- Similar chains are merged into one plan (AND/OR/optional/NOT), timing as spans; longer than 5 steps when the data supports it; rare but informative steps are kept (selection by information value).
- **Early detection:** a partly completed chain already says "arrival in progress" / "departure in progress".
- **Review:** new patterns are suggestions ("not voting yet") with Yes / No / Adjust / Later; "No" suppresses similar ones; drift (Page–Hinkley) asks again.
#### 6.2.4 Pattern hygiene
- Value test (better than its parts, lift / information gain) on top of ≥ 5 observations and ≥ 85 % precision.
- Maximal patterns only; near-duplicates merged; helpers used by only one parent are inlined; shared blocks show "used in N patterns".
- Budget per type and person; patterns not seen for weeks go to the archive.
- **No double counting:** per question only the most specific fully matched pattern counts; types never compete with their parts. Contradicting matches lower confidence → Unknown.
- **Re-evaluation:** when new devices, entities or sources appear (e.g. a new scanner, an IRK) the affected patterns are re-checked: better patterns are suggested, patterns that stop working are flagged. A replaced/renamed sensor is detected ("behaves like the old one") and re-mapping is suggested.
#### 6.2.5 Deviations ("Loki")
- Only **four generic kinds**: expected but missing · happened but unexplained · rare · contradiction (two sources disagree about the same person, door or room).
- **Fast:** event index (event → patterns containing it), expectation list (only patterns whose window is open now), frequency tables for rarity (−log p).
- **Learned negatives:** combinations never seen in N observations become taboo patterns, stronger with N.
- **Fixed contradictions:** indoor motion while confirmed empty without entry; motion in a room not reachable from any entrance; a phone seen via BLE at home while its GPS is far away; an unknown BLE device moving across indoor scanners while nobody is home.
- Messages are generated from the facts involved; the owner can **name** a deviation ("phone forgotten", "animal") and the same structure is recognised next time. Narrow exceptions only (this sensor, isolated, no entry) – never "ignore this sensor"; listed, deletable, re-checked.
#### 6.2.6 Calendar learning 2.0
- Learn every frequently used word (≥ 5) in the chosen calendars; effects: person away · person home · house empty · pattern does not happen · day type.
- Person attribution by names from the People tab; shared family calendars fully usable.
- All-day / multi-day entries = day context; recurring series = plan checked against reality (e.g. "school" during holidays).
- Only words and counters stored; editable block list for sensitive words (never learned, never shown).
#### 6.2.7 Timing
- Arrival/leave times per person and weekday as circular statistics ("usually 17:35 ± 20 min"), durations of states; feeds "arriving soon", `sensor.bifrost_expected_return` and the guard ("somebody is expected – do not suggest arming").

### 6.3 Guard (fixed rules, never learned)
- Recognised entry, indoor motion, sleep mode, guest mode → not empty immediately.
- Empty only if every person is accounted for, unknowns = 0, last-out rule fulfilled (exit through a learned entrance, then no indoor motion for N minutes), data health sufficient.
- After restart: "Unknown – collecting" until the ledger is reliable; learning phase: guard rules and quiet hints only.
- **Suspicious entry:** entry from outside that nothing explains (identity, NFC, guest mode, known routine) with enough strength → level 1 hint (push "was that you?"), level 2 warning (`binary_sensor.bifrost_suspicious_entry` for own automations), later level 3 signal to the alarm system. False-suspicion rate is tracked; the guard gets quieter automatically if it rises and says so.
- Never disarms; complements the alarm system when it is not armed.

### 6.4 Result, questions and UI
- Entities: state, confidence, reason, data health, guest mode, expected return, suspicious entry, open questions; per person optional.
- **Questions:** default recipient is the admin only (configurable); push only for safety, everything else in the Questions inbox (badge, optional weekly digest). Learn first, ask last; ranked by value; grouped; budget (e.g. 1 push/day outside safety, 3 inbox questions/day; modes ask more/normal/little); answers Yes / No / Maybe / Don't know ("Don't know" re-asks only when a similar event happens again, otherwise expires). Every question shows what happened.
- **"That's wrong" button** on the status (and as HA action) – strongest label.
- Tabs: Status · People · House · Pattern recognition (Blocks incl. known disturbances, People, Routines) · Deviations (open / explained) · Calendars · Signals · Questions · Suggestions · Balance · Timeline · Setup. Simple/Technical switch, ⓘ per step, light/dark, phone layout.
- Capability check per house ("direction ✓, people 1/5, guard limited") with missing hardware.
- Profiles cautious / normal / bold; details only in Technical mode. HA blueprints for reactions (later).

### 6.5 Learning and measurement
- Labels: hindsight (entry from outside before indoor motion confirms "empty"; indoor motion without entry refutes it), "That's wrong", push answers ("Maybe" = weak), Loxone alarm/NFC.
- Backtesting of every change against stored history before it may vote; KPIs: false "empty" per month (target 0), share of empty time detected, false suspicions per month, question load.
- Simulator with synthetic households (children without phones, pets, guests, shift work) as release tests.

### 6.6 Operations, privacy, security
- Resource limits (event volume, DB size, nightly incremental mining) shown in Setup; works on small HA hosts.
- Forget/reset per pattern, person, sensor, or everything; Bifrost data is part of HA backups.
- Admin-only app panel; per-person entities optional; retention configurable; export and delete.
- Every update: security check (input validation, permissions, no secrets, dependency and secret scans), tests green, privacy check, checklist.

## 7 · Names and icons
Three parts keep a name, shown as "Name · plain name" with one line icon each:
- **Muninn · pattern recognition** (with **Loki** as its deviation view)
- **Heimdall · guard**
- **Gjallarhorn · result / signal**

Retired as separate experts: Huginn, Verdandi, Skuld, Mímir, Forseti, Frigg, Yggdrasil, Himinbjörg, Ratatoskr – their jobs live inside the three parts.

## 8 · Not planned
- Neural networks (too few labels, no explanation); maybe much later as an optional separate app.
- A separate "second opinion" model – only as a later experiment in shadow mode.
- Patterns built from opinions; automatic disarming; HA persons/users as a requirement.

## 9 · Done
- **0.2** – dashboard, timeline, per-sensor trust, faster setup, own entities.
- **0.4** (not released) – live House tab (HA floors/areas, last path, gaps), who switched it (context + learned timers), slow values as events, language setting DE/EN, live stream, Blocks · People · Routines, People/House/Deviations/Questions/Balance tabs, guard and suspicious entry, calendar 2.0, timing, location groundwork, release gate, one design system DE/EN.
- **0.3** (not released) – patterns as processes (≤ 5 steps, ≥ 5 observations, ≥ 85 %), drift check, calendar keywords, tabs Patterns and Calendars.

### Idea · Learning-progress card (27.11.)
- Show per learner how much data it has: days of history, edges seen, calendar entries compared (needs ~6 weeks), words with ≥ 5 occurrences, patterns found and how often confirmed. So the user sees that Bifrost learns in the background even when nothing is "found" yet.

### Idea · Hint when few signals are used (27.11.)
- If manual activity (lights, buttons) is mostly only "suggested", show one optimisation: "Switch on lights and buttons – they are the best signal that someone is home." Same when motion is only available as aggregated zone sensors.

### Idea · Baseline that says something (27.11.) – waiting for "mach es"
Problem: the card *Baseline per signal* (Patterns → detectors) shows a 7×24 heat map for **one** signal picked from a drop-down. Nobody clicks through 90 signals, and a heat map alone answers no question.

Proposal – turn it around: Bifrost picks what matters, the heat map is only the detail.
- **"Unusual in the last 24 h"** (top of the card): at most 5 rows, sorted by rarity, e.g. *Motion basement · 03:12 · usually never at this hour (0 of 6 Tuesdays)*. Each row: signal, time, plain sentence, rarity as a small neon bar. Empty state: *Nothing unusual in the last 24 h.*
- **"A normal week in your house"**: one heat map for the whole house (all activity signals together, 7×24), with a marker on *now*. Answers "when is somebody usually active?" and shows at a glance what the routines are built on.
- **Detail on tap**: tapping a row (or a cell) opens the per-signal heat map in the existing data popup – no drop-down any more.
- Still learning: *Needs 7 days of data – {n} / 7* instead of an empty map.

Entities / API: no new entities; `/api/patterns` gets `unusual: [{entity_id, ts, rarity, seen, weeks}]` and `house_week: [168 values]` from `baseline.py` (already has `rarity()`).
Limits: rarity needs ≥ 2 weeks per hour slot to be meaningful; below that the row says *too little data*. Energy/air values stay excluded (only activity categories).
Open questions: show the *unusual* list also on Status? Threshold for "unusual" (proposal: rarity ≥ 0.9)?
Tests: unusual list ordering and threshold, house-week aggregation ignores energy/air, empty states; GUI check light/dark/390 px.

### Idea · Bifrost learns what each sensor is good for (27.11.) – waiting for "mach es"
Today `value.py` judges every signal against **one** question: does it tell "home" from "empty"? A window contact then looks useless (opened twice a week), although it is one of the most important sensors against a **break-in**. One verdict per signal is too little – a sensor can be weak for one job and strong for another.

Proposal: a **value per purpose**, learned for every signal, no setting needed.

| Purpose | What it answers | How Bifrost learns it (from data it already has) |
|---|---|---|
| **Presence** | home or empty right now? | evidence weight vs. hindsight, changes per day, hold time (as today) |
| **Patterns** | is it part of routines (leaving, arriving, going to bed)? | how often it appears in learned routines and paths (`routines.py`, path matrix), timing precision |
| **Security** | would it notice an intruder? | position on the shell (`blocks.py`: outside / entrance / inside-next-to-door), it is a door, window, lock or outdoor motion, and how rarely it fires while the house is *certainly empty* (quiet when empty = every trigger counts) |
| **Context** | does it say *when* something will happen? | calendar words, alarm clocks, modes (as today) |

- Every signal gets a small row of verdicts, e.g. *Window living room · Presence: little · Patterns: nothing · Security: **valuable***.
- Suggestions follow the purpose: a signal is only proposed for "off" if it is weak for **every** purpose. Windows stay, even if they say nothing about presence.
- Setup gets a filter per purpose; the Patterns tab shows which sensors carry the routines; the Incidents tab lists the sensors that guard the shell ("these 7 sensors would see an intruder", "back door has no sensor that sees inside").
- Gaps become questions/tips: "Your terrace door has a contact but no motion sensor behind it – an intruder through the terrace would only be seen as 'door opened'."

Limits: security value is a judgement of **coverage**, not a learned intrusion detector – Bifrost never claims to replace the alarm system. Learning needs ≥ 7 days and some hindsight "certainly empty" hours; before that the verdict is "learning".
**Decided (27.11.):**
- Windows are **ignored for presence** (no evidence weight, never "activity right now").
- **Window alarm:** a window on the ground floor or basement (floor level ≤ 0 from the HA floor registry, or set in the House tab) that opens while the house is *empty* or everybody is *asleep* is a **high-severity incident** at once (no waiting, no pattern needed): incident chain "access → window", push message via the notify service, `binary_sensor.bifrost_window_alarm` on. Bifrost only reports – it never arms, disarms or triggers the siren itself; the owner can use the entity in an automation.
- Upper floors: reported as a normal incident, not as an alarm.
Open questions: security coverage as its own card (house outline) or a list? Window alarm also while *leaving* (last person just went out)? Ignore a window that was opened from inside shortly before everybody fell asleep (tilted for the night)?
Tests: window contact = presence little / security valuable; outdoor motion = security valuable; summary zone = presence slow; "off" suggestion only if weak everywhere; GUI check light/dark/390 px.

### Idea · Free patterns – more than arriving, leaving and sleeping (27.11.) – waiting for "mach es"
Today Bifrost only searches patterns **for a goal** (arrival, departure, bedtime): it looks at the hour before each one. Everything else that repeats in the house is not looked for.

Proposal: a second, **goal-free** search over the same facts (edges, block events, person events, energy/water jumps):
- **Recurring sequences** – chains that happen again and again in the same order, e.g. *coffee machine → kitchen light → blinds up* (morning), *TV off → hallway light → bathroom* (evening).
- **Weekly rhythms** – something that happens on fixed days/times, e.g. *cleaner: Tuesday 09:00–12:00, door code + motion everywhere*, *washing machine mostly Saturday*, *children home Wednesday 11:45*.
- **Machines and timers** – things that repeat to the minute without a person (pool pump, robot, timer lights) → marked as "machine", so they never count as activity.
- **Habits that break** – a learned rhythm that does not happen today (*the coffee machine did not run this morning although somebody is home*) or a device left on (*basement light on for 3 h, usually 10 min*).

**Naming without cloud (27.11.)**: Bifrost cannot "understand" a pattern, it only knows facts. The name proposal is built from them: kind + time + rooms + the most telling devices, e.g. *Weekdays 06:40 · kitchen → bathroom · coffee machine*, *Tuesday 09–12 · entrance + motion everywhere*. If a calendar word regularly coincides with it, the word is used (*"Homeoffice"*, *"Ferien"*). Unknown patterns stay neutral (*Pattern 7 · Tue 09–12*) – exactly those may be the ones nobody thought of. The owner renames them once; the name sticks to the pattern's stable id. Optional, opt-in: if Home Assistant has a **local** conversation agent (e.g. Ollama), Bifrost can ask it for a nicer name – the facts never leave the house; without one nothing changes.
Every found pattern gets a plain name proposal, how often it was seen, when, and how precise it is; the owner can rename it, keep it as `binary_sensor.bifrost_<slug>` or hide it. Patterns that predict a state (e.g. "coffee machine = somebody is awake") also feed the evidence scale.
Limits: needs ≥ 2 weeks; at most ~20 proposals, sorted by how often and how regular; energy/water only as jumps.
Open questions: show free patterns in the Patterns tab as their own section ("Everyday life") or mixed with the routines? Push message for "habit broke" (e.g. light left on) – yes/no, or only on the Status page?
Tests: simulator with a weekly cleaner visit, a morning chain and a pool timer → three patterns found with the right kind; machine detection; "habit broke"; GUI check.

### Next version 0.11 · Everyday life, Bluetooth nearby, house map 2.0 (27.11.) – waiting for "mach es"
Decisions of the maintainer (27.11.): free patterns get their own section **"Alltagserkennung" (everyday life)** in the Patterns tab; the HA advertisement monitor is available; Bluetooth positions use the **house map**; the map editor gets better and lets the owner **place Shellys and advertising devices** on it.

**1 · Everyday life – finding patterns cleverly (not "everything")**
Patterns on **three time scales** – long ones (hours) are not too much, they are often the most telling:
- *Sequences* (minutes): chains inside an episode – morning routine, cooking, going to bed (method below).
- *Phases* (hours): every hour is described by a small profile (which rooms are active, which devices used, energy/water jumps, number of phones nearby). Hours that look alike are grouped (clustering); blocks of similar hours that come back are a phase: *home-office 08–17 (office motion, PC power, a coffee every ~2 h)*, *washing day Saturday 09–15 (washer, dryer, basement back and forth)*, *guests' evening 19–23 (dining room, music, more phones than usual)*.
- *Day types* (whole days): days are grouped by their phase sequence – *school day, home-office day, weekend at home, day away, holiday* – and linked with calendar words ("Ferien" → holiday type). Tomorrow's type can be predicted from the calendar.
- *Couplings* (across hours): B regularly follows A with a delay – *dishwasher ~40 min after cooking*, *bathroom 10 min after the alarm clock*, *lights off ~25 min after the TV*.
- *Breaks*: a phase or coupling that should happen today but does not (*no morning routine although it is a school day*), or a device on far longer than in its phase.
Ranking for all scales: how often × how regular × how surprising (lift vs. chance) × size (steps or hours); top 20, grouped by scale.
A fixed "at least 4 steps" would drop good short patterns and still keep noise. Instead Bifrost mines and then *filters by interest*:
- *Episodes*: the event stream is cut into episodes at quiet gaps (≥ 10 min without activity). Patterns are searched inside episodes only.
- *Facts that count as a step*: only person-made changes (origin person/app), block events, person events, energy/water jumps. Not counted: automation/timer changes, the off-edge of the same device, steps that always follow each other by physics or automation (hall motion → hall light within 2 s ≥ 95 %) – they are merged into one step.
- *Closed patterns only*: if "A → B → C → D" is found, its parts "A → B" and "B → C → D" are not shown separately unless they also happen often on their own.
- *Minimum*: ≥ 3 different devices in ≥ 2 rooms **or** ≥ 4 steps; seen on ≥ 5 days.
- *Score* = how often × how regular (time/weekday spread) × lift (happens together far more often than chance) × length bonus. The top 20 are shown, the rest behind "more".
- *Kinds*: daily routine (morning, cooking, evening), weekly rhythm (cleaner Tuesday, washing Saturday), machine (to the minute, no person → marked, never activity), broken habit (expected today but missing, or a device on much longer than usual).
- Each pattern: name proposal, steps as a chain (THEN/AND/OPTIONAL like the routines), when, how often, precision; actions *Rename*, *Keep as entity* (`binary_sensor.bifrost_<slug>`), *Hide*. Patterns that predict a state feed the evidence scale.

**2 · Bluetooth nearby** – as in the Bluetooth concept v2 above (groups, visitors, privacy, fingerprints).

**3 · House map 2.0**
- *Drawing*: rooms as rectangles by dragging (no painting cell by cell); **a room can be several joined rectangles** (L- or T-shaped hallways: select the room, draw another rectangle touching it → it becomes part of the same room, outline drawn as one shape); resize/move by handles, rename and colour; doors and windows as markers on walls; *stairs* as a special room that connects two floors; an *outside* zone (garden, street, drive) around the house; copy a floor as a start for the next one; zoom/pan on the phone; undo/redo.
- *Exact positions*: devices are placed freely (not on grid cells), stored as metres from the floor's corner, with the floor; the grid is only a snap help that can be switched off.
- *Placing devices*: a side list (bottom sheet on the phone) with tabs **Scanners** (Shellys and other Bluetooth proxies from HA), **Bluetooth devices** (from the advertisement monitor, stationary ones first), **Sensors** (motion, doors, windows). Drag onto the map or tap device → tap position. Placed devices show an icon; unplaced ones a hint "3 Shellys not placed yet".
- *Live layer*: Bluetooth positions as soft dots/areas, motion as glowing rooms (as today).
- *Visitors on the map*: an entry through an entrance (door block "entry" without a known phone or code) creates a **visitor token** at that door. It moves along with the next motion events on the learned path matrix (hall → kitchen …) and merges with a Bluetooth device that appeared at the outside scanner just before and now is heard inside ("visitor with a watch"). A named visitor (Post, Cleaner) shows its name. Limits: motion cannot tell two people apart – with several people in the house the token becomes an area ("visitor somewhere on the ground floor"); it disappears with an exit through an entrance or after the guard's unknown-person rules.

**4 · Triangulation across floors**
Floors damp Bluetooth strongly (a concrete slab ~10–20 dB), which helps:
1. *Floor first*: the floor whose scanners hear the device clearly best wins (strongest scanner and the sum of the top 2 per floor). Hysteresis: a floor change needs ~30 s or a stair/motion event on the new floor.
2. *Then the room*: fingerprint match only among the rooms of that floor; with placed scanners also a weighted centre of the strongest scanners of that floor, drawn as an area.
3. *Stairs*: if two floors are almost equal, the device is "on the stairs / between floors" – not guessed.
4. *Calibration*: placed stationary devices (TV, BTHome sensors) give each scanner a per-floor offset; motion in a single room gives fingerprint samples.
Needs ≥ 1 scanner per floor (better 2–3); the floor plan heights are not needed.
*Light construction (timber houses, wooden ceilings)*: a wooden ceiling damps only ~3–6 dB, so "strongest floor wins" is not reliable. Bifrost therefore does not hard-code the damping – it **learns per house** how well floors separate (from placed stationary devices and calibration samples) and picks the method:
- *Floors separate well* (concrete): floor first, then room (as above).
- *Floors separate poorly* (wood): one fingerprint over **all** scanners of the house (3D), so the floor comes out of the whole pattern, not from one scanner; the floor needs a confirmation (motion on that floor, stairs) before it changes; otherwise it says "in the house".
- *Scanner placement hint*: scanners stacked straight above each other cannot tell floors apart – Bifrost suggests offsets ("move the Shelly upper floor towards the other end of the house").
- *Calibration walk* (optional, 5 min): in the House tab the owner walks through the rooms with a known device (phone with the HA app or a placed Bluetooth tag) and taps "I am here" for ~30 s per room – gives clean fingerprints, especially where floors separate poorly.
- Bluetooth also travels further through wooden walls: more neighbours and passers-by are heard, so the "outside" zone and the passer-by filter matter more.

**4b · Map tabs and motion correlation (decided 27.11.)**
- The House map gets three tabs: **Live** (default – family phones with names, visitors, active motion sensors, occupied zones), **Configuration** (place gateways, motion sensors, doors, windows, zones; list of unplaced devices) and **Signal** (accuracy map, start calibrating). Calibration runs from the Signal tab.
- Motion sensors are placed on the map and used for calibration-free learning: a placed motion sensor that fires while a known device is heard gives a sample "device near this sensor / in this room". This is the main way floor changes are learned in a timber house – motion on the upper floor + device heard = sample for the upper floor.
- Tab contents (decided 27.11.): **Live** shows people only (family phones with names, visitors, occupied zones, active rooms) – no gateways, no motion sensors. **Configuration** shows technology only (gateways, motion sensors, Bluetooth devices, doors, windows) – no people. **Signal** draws map and rooms in neutral grey so only the coverage colours stand out.
- **Inside and outside**: the map covers house **and garden**. A *hull* line defines what is inside. *Outside areas* are drawn like rooms (path to the entrance, terrace, seating area, pergola, pool area, driveway …), are marked "outside", never count as "somebody is in the house", but help with arriving/leaving, visitors and calibration. Gateways and motion sensors can be placed outside too; calibration points cover the garden.
- Icons: round, all the same size. Every look must work in light and dark mode.
- **Chosen (27.11.)**: look 1 **"Aurora"** (light and dark) with the round icon set 1 **"Voll"**.
- **Zones** become entities like a motion sensor (`binary_sensor.bifrost_zone_<slug>`, device class occupancy).
- **Per person with IRK**: `sensor.bifrost_<person>_location` – the room, outside area or zone the person is in right now (history comes from HA's recorder). In Bifrost's People tab each such person gets a card with the **last 10 movements** (room → room with time).
- **House shape**: the hull is drawable like a room (several joined rectangles – e.g. an attached garage with its own door), proposed automatically from the outline of all inside rooms and editable.
- **Imported floor plans**: several pictures per floor can be layered; each can be moved, zoomed, rotated and made transparent, so ground floor with garden, upper floor and basement line up over each other (alignment shared across floors via two reference points).
- **All floors at once**: Bifrost shows every floor map one below the other; on a large display side by side as space allows.
- Earlier: round 3 proposals (artifact "Bifrost Kartenstudio 3": 5 looks light+dark × 5 round icon sets) – waiting for the maintainer's choice. Earlier: round 2 proposals (artifact "Bifrost Kartenstudio": 5 looks × 5 icon sets) – waiting for the maintainer's choice.

**5 · Calibration walk ("Einmessen", maintainer's idea 27.11.)** – after the map is drawn and the gateways are placed:
- Button **Calibrate** in the House tab. Bifrost proposes measuring points on the map – about one per 6–10 m², at least one per room, plus near stairs and entrances – floor by floor, shown as numbered dots.
- *Which device is measured* (decided 27.11.: chosen **before the start** from the list of IRK devices of HA's Private BLE Device, preselected: the last one used): the owner picks it once – best a phone that Bifrost can recognise (HA app with BLE transmitter on Android, an iPhone with its IRK in Private BLE Device) or any small Bluetooth tag with a fixed address carried in the hand. Bifrost checks before starting that the device is heard.
- *Measuring*: the owner stands on the shown point, taps **Measure**; Bifrost records 20 s of signal strength from every gateway (median, spread, how many gateways), shows a quality tick (good / weak / heard by < 3 gateways → "add a gateway nearby?") and moves on to the next point. Points can be skipped, repeated, or added by tapping the map.
- *Result*: a radio map per floor (fingerprints at known positions), an estimated accuracy from leave-one-out (*±1.4 m on the ground floor*), coverage gaps marked on the map ("upper floor east: only 1 gateway hears it"). Re-calibrate a single room later.
- *Wooden house*: points on every floor are what makes floors separable at all; Bifrost shows how well each floor separates after the walk.

**5b · "Show signal" – accuracy map after calibrating (maintainer's idea 27.11.)**
- Button **Show signal** in the House tab: a heat map over the floor like a Wi-Fi planner – green = position accurate (± < 1.5 m), yellow = room-level, red = only "in the house" or not heard. Computed from leave-one-out errors of the calibration points, the number of gateways that hear each spot and the wall model in between.
- Tap a red or yellow spot → **Measure here** adds a calibration point at exactly that place; the map updates after each measurement.
- Hints next to the map: "Garage: only 1 gateway – a Shelly near the back door would help"; per floor the share of the area that is accurate.

**5c · Zones on the map that become entities ("phones as motion sensors", maintainer's idea 27.11.)**
- New map tool **Zone**: draw a rectangle (or several joined, like rooms) anywhere – *Sofa*, *Desk*, *Bed parents*, *Front door inside*, *Driveway*. A zone may cross room borders and may lie outside.
- Each zone becomes `binary_sensor.bifrost_zone_<slug>` (device class *occupancy*): on while a tracked device of a family member is inside. Attributes: `people` (names), `devices`, `since`, `accuracy` (expected ± m at this spot). Optional per zone: one entity per person (`binary_sensor.bifrost_zone_sofa_alex`) and a count sensor.
- Usable in automations like any presence sensor – and Bifrost itself uses them as an extra, person-bound motion signal (with its learned value, never alone for "empty").
- Against flapping: enter after ~20 s inside, leave after ~60 s outside (adjustable per zone); a zone smaller than the local accuracy is flagged ("Desk is 1 × 1 m, accuracy here ± 2 m – make it bigger or measure more here").
- Only devices that are bound to a person (phone with HA app / IRK, watch, tag) count; anonymous or visitor devices never switch a zone, named visitors optionally.

**6 · Learning how walls and floors damp the signal (continuous)**
Every placed gateway and every calibration point fits a simple multi-wall model: *strength = transmit power − distance loss − Σ losses of the walls/ceilings crossed*. The rooms on the map give the walls; Bifrost fits one loss per wall type it can tell apart (outer wall, inner wall, ceiling) per house – so it learns e.g. "ceiling 4 dB, inner wall 3 dB" by itself. Afterwards it keeps learning without the owner: whenever exactly one room's motion sensor fires while a known device is heard, that is an extra sample at "somewhere in this room"; samples that contradict the model are dropped. The model fills the gaps between calibration points, the fingerprints stay the reference.

**Limits**: room-level accuracy; rotating phones are only placed while their address lasts (~15 min); everything stays local.
**Decided (27.11.)**: build straight away (no design round), in stages 0.11a map → 0.11b Bluetooth and visitors → 0.11c everyday life. Push for **named** visitors, switchable per visitor. Phones: family phones shown **with the family member's name** (HA app / Private BLE Device), other phones only counted.
**Decided (27.11.)**: calibration is done with the owner's phone resolved by its IRK (HA Private BLE Device).
**Retention, clarified**: rotating addresses (phones without IRK) are never stored per device – only counted per type and dropped after ~15 min. The 14 days apply only to devices with a fixed address (TVs, sensors, tags, watches, car kits, handheld scanners): how long Bifrost keeps one that stopped appearing, unless it was named.
**Decided (27.11.)**: Bluetooth surroundings are recorded **from the update on** (on by default, switch in Setup to turn it off).
**Identification shown per device (decided 27.11.)**:
- *With IRK* (HA Private BLE Device): the device/person name from HA, e.g. "iPhone Alex" – stable, positioned, usable for zones.
- *Without IRK*: the best type Bifrost can read from public data, with how sure it is:
  - Apple (company 0x004C) by message type: *iPhone / iPad / Mac nearby* (Nearby Info – iPhone vs. iPad vs. Watch is a guess and shown as "probably"), *AirPods* (proximity pairing, model readable, e.g. AirPods Pro), *Find My tag* (AirTag or offline device), *Apple TV / HomePod* (AirPlay);
  - Samsung (0x0075) and others mostly by their advertised name ("Galaxy Watch6", "[TV] Samsung 7 Series"); Google Fast Pair (FE2C) → Android earbuds/phone; Microsoft (0x0006) → Windows PC; Garmin, Fitbit, Xiaomi, Tile, BTHome by company id / service uuid;
  - name from the scan response when the Shellys scan actively.
- Always shown: shortened address, address type (fixed / changing), manufacturer, best scanner and signal.
- Rotating devices stay grouped and counted ("3 iPhones nearby"), never followed individually.
**Decided (27.11.)**: fixed-address devices that stopped appearing are deleted after **3 months** (named ones stay). The list shows **only devices present right now**; the positions of **all** of them are drawn directly on the map. Stationary devices (TV, speakers, sensors – learned as "house devices") can be hidden: one switch for all of them plus *Hide* per device; hidden devices still serve as scanner health check and calibration help. Labels as short as possible: "iPhone", "Android", "Watch", "AirPods", "Samsung TV" …; a guess gets a small "≈" mark instead of the word "probably".
**To discuss (reminder set for the maintainer)**: what Bifrost does when it says "everybody away" and a Bluetooth device moves inside the house.
**Status**: 0.11a + 0.11b (map with tabs Live/Configuration/Signal, Aurora look, garden with outside areas, drawable hull, floor plan layers, all floors at once) built in 0.11.0. 0.11c (Bluetooth nearby, calibration, zones, person location) built in **0.13.0**. Still open from the Bluetooth concept: visitor tokens on the map and named visitors with push, signal map from calibration samples (now: gateway estimate + sample dots), learned wall/ceiling damping, calibration-free samples from motion sensors. 0.11d (everyday life) built in **0.14.0**: sequences, phases, weekly rhythm, couplings, timers, breaks; rename/hide. Open: calendar words in names (everyday patterns as entities: built in 0.23.0), local LLM naming (opt-in). Map look: 6 proposals (artifact "Bifrost Kartenwerkstatt") – waiting for the maintainer's choice.
**Tests**: episode cutting and merged automation steps; closed-pattern filter; scoring on a simulated month (morning chain, cleaner Tuesday, pool timer, broken habit); floor decision with hysteresis and stairs; fingerprint room match; editor: rectangles, stairs, device placement saved per floor; GUI check light/dark/390 px.

### Next versions · Entity safety, MQTT Discovery, entity card (27.11.) – waiting for "mach es"
Problem (from the issue): Bifrost writes its entities with `POST /api/states`. If Bifrost stops writing – stop, crash, or an error in `evaluate()` – `binary_sensor.bifrost_empty_confirmed` stays `on` in HA. Checked in the code (0.11.0): nothing writes `off` on stop (`__main__.shutdown` only stops the loop), on an error in the loop (`run_forever` logs and waits) or on start; nothing marks a value as stale.

**1 · Safety: no stale "house empty confirmed" (priority: before every release, in any case before `empty_confirmed` is connected to Loxone)**
Three safeguards that also stay as the fallback without MQTT (proposal – the list was missing in the request):
1. *Fail closed on stop*: SIGTERM/SIGINT → write `empty_confirmed = off` and `house_empty = off` (short timeout) before the process ends.
2. *Fail closed on error and on start*: the first write after start is `off`; any exception in `evaluate()`/`publish()` or an unreachable HA → `off` at the next possible write. A watchdog thread writes `off` if no evaluation succeeded for 3 × the evaluate interval (hung loop).
3. *Freshness for the consumer*: every Bifrost entity carries `updated_at` and `valid_until` (now + 3 × interval); `empty_confirmed` only counts as on while `valid_until` is in the future. DOCS get a ready template / Loxone hint ("arm only if on **and** `valid_until` not passed"). This is the only guard that also covers a hard kill (`kill -9`, power loss) without MQTT.
Tests: stop → off; exception in evaluate → off; start → off first; watchdog → off; attributes present.

**2 · MQTT Discovery (decided: we do it)**
- *Access*: credentials of the Mosquitto broker come automatically from the Supervisor (`GET http://supervisor/services/mqtt`, needs `services: [mqtt:want]` in `config.yaml` – "want", so Bifrost still starts without a broker).
- *Device*: all entities under one device "Bifrost" with a `unique_id` each → renamable, assignable to an area. Existing entity ids are kept (`default_entity_id`), so automations keep working; the old `/api/states` entities disappear after the switch.
- *Classes*: zones as occupancy `binary_sensor`, person location as `sensor`, patterns and zones as `binary_sensor`, state/confidence/probabilities as `sensor` with units.
- *Crash*: `availability_topic` with Last Will `offline` → on a crash all entities become *unavailable* (and `empty_confirmed` is never `on`); additionally `expire_after` for a hung Bifrost.
- *Storage*: states are retained → there right after an HA restart; Bifrost re-sends discovery when HA announces `homeassistant/status = online`.
- *Fallback*: no broker → `/api/states` with the three safeguards from point 1.
- *Implementation*: standard library only – a small MQTT 3.1.1 client: CONNECT (user/password, Last Will), CONNACK, PUBLISH QoS 0/1 with retain, PUBACK, SUBSCRIBE (`homeassistant/status`), PINGREQ/PINGRESP keep-alive, DISCONNECT, reconnect with back-off. No TLS needed (internal Supervisor network).
- *Effort estimate*: client ≈ 300–400 lines, discovery mapping and entity registry ≈ 150–200, tests with an in-process fake broker ≈ 250 – about the size of one stage (like 0.11b). Risks: id migration (old ghost entities), broker restarts, HA versions without `default_entity_id` (fallback `object_id`).

**3 · Setup: card "Bifrost entities" with on/off**
- *List*: every entity Bifrost creates – name, id, kind, current value, last updated, MQTT status (connected / unavailable).
- *On/off per entity*: "off" = Bifrost stops publishing it and removes it cleanly from HA (empty retained discovery config; with `/api/states`: state `unavailable` and no more writes). Internally Bifrost keeps computing it, also for pattern recognition.
- *Safety entities* (`empty_confirmed`, `house_empty`): switching off only after a warning; Bifrost first writes "not empty", then removes them.
- *Filters*: all, on, off, by kind (state, zones, people, patterns, visitors).
- The entity list in the ⓘ info window is replaced by this card.

**4 · Pattern recognition**
- *No loop*: Bifrost's own `bifrost_*` entities stay excluded as input (already the case in the scan – kept and tested).
- *Internal path*: zones and person locations flow into pattern recognition directly inside Bifrost, not via HA.

**Decided (27.11.)**:
- No separate 0.11.1 – the safeguards become part of the MQTT design in **0.12**, which comes **before 0.11c** so the new entities (zones, person locations, visitors) are born as MQTT entities. Order: 0.12 → 0.11c → 0.11d. `empty_confirmed` is not connected to Loxone before 0.12.
- How MQTT covers point 1: a clean stop publishes `offline` itself (the Last Will only fires on a crash); on start Bifrost first publishes `empty_confirmed = off`, then `online` (a retained `on` from before a crash never comes back); a hung loop is caught by `expire_after`; a crash or power loss by the Last Will. The fallback via `/api/states` keeps the three cheap safeguards.
- Entity ids do **not** have to be kept (no automations yet) – clean new ids under the device "Bifrost".
- **Clean-up help**: on the switch Bifrost removes its old `/api/states` entities itself (`DELETE /api/states/<id>`), lists leftovers it cannot remove (e.g. old ids in dashboards) in the new entity card with a "remove" button, and DOCS get a short checklist (what to check in HA after the update).
**Status**: built in **0.12.0** (MQTT client `mqtt.py`, outlet `outlet.py` with safeguards and registry, Setup card, clean-up). Open for later: localised entity names in HA (names follow HA's language).
**Priority (original)**: point 1 before any release. Points 2 and 3 as the next version – proposal **0.12 before 0.11c**, because 0.11c adds many new entities (zones, person locations, visitors) that should be born as MQTT entities right away.
**Open questions**: the three safeguards as proposed? Freshness window 3 × interval (default interval 30 s → 90 s) ok? Keep the existing entity ids under MQTT? 0.12 before 0.11c?

### Navigation with menu and submenu (28.11.) – built in 0.15.0 as variant A (tabs + sub-tabs); Balance moved into Safety; Visitors/Sources sub-tabs and a separate Heimdall rules page are not built yet
Problem: seven flat tabs (Status, People, House, Patterns, Incidents, Balance, Setup) have grown; Setup and Status in particular hold unrelated cards (Bluetooth, entity switches, notifications, catalogue, IRK clean-up …), and new features land wherever there is space.

**Proposed structure (six areas, each with sub-sections; the same for every layout variant)**
1. **Overview** – *Now* (state, last 24 h, different from usual today, people at a glance) · *Safety* (may the house be empty?, guest mode, open incidents) · *Bifrost* (what Bifrost processes, learning progress).
2. **House** – *Live map* · *Configuration* · *Signal & calibration* · *Bluetooth* (moved from Setup) · *What is happening* (event lane, live signals, last path, gaps).
3. **People** – *People* · *Movements* · *Visitors* (planned) · *Sources & visibility*.
4. **Patterns** – *Everyday life* · *Routines* (blocks, persons, routines) · *Calendar words* · *Detectors* (rarity, paths).
5. **Safety** – *Incidents* · *Questions* · *Balance & release* · *Heimdall rules*.
6. **Settings** – *Signals* (entity list, catalogue, role guide) · *Bifrost entities* · *Notifications* · *Suggestions* · *Language & look* · *Info & maintenance* (version, old IRK keys).

**Layout variants** (mock-up: artifact "Bifrost Navigation"): A · tabs + sub-tabs (closest to today, best in the HA Ingress frame) · B · side bar with groups on wide screens, bottom bar + sheet on the phone · C · start page with live tiles, sub-tabs inside an area.
Every sub-section gets its own address (`#house/signal`), so a link or a notification can open it directly; the last opened sub-section per area is remembered.
**Open questions**: which variant? Keep "Balance" visible at top level until the alarm signal is released, or move it under Safety right away?
**Tests**: every former card reachable (no orphan), deep links, back/forward, GUI check of all sub-sections light/dark/390 px.

### Bluetooth positions: as exact as possible, without flicker (28.11.) – built in 0.16.0 (setting "Calmness" with calm / normal / fast)
**Today**: RSSI per gateway is smoothed with a simple average (70 % old / 30 % new, reset after 30 s silence); shown as whole dBm (BLE only reports whole dBm). The position is computed fresh on every evaluation – 3 nearest calibration points, plain mean, or the weighted centre of the gateways – with no smoothing over time. A gateway that misses one advert drops out after 60 s and counts as −100 dBm in the match, so the dot jumps.
**Exact**
- RSSI per gateway: median of the last ~10 s, then a light Kalman/EMA filter (robust against single outliers, e.g. a body between phone and Shelly).
- Gateway drop-outs: the last value fades towards −100 over ~30 s instead of falling at once.
- Fingerprint match weighted by distance (nearer calibration points count more), k = 3–5 depending on how many points exist; a fit between points instead of snapping to one point.
- The error radius (`err`) from the spread of the match, shown as a soft circle around the dot.
**Calm**
- Position filter with a walking-speed limit (max ~1.5 m/s): one noisy reading cannot throw the dot across the house.
- Dead band: the dot only moves when the new position differs by more than ~0.5 m or half the error radius.
- Floor change only after two agreeing results or ~15 s (stairs), unless the old floor's gateways no longer hear the device at all.
- Room/zone change keeps the hysteresis (20 s in / 60 s out); the movement list only records rooms that held.
- **Smooth movement on the map (maintainer: "smooth across the map, not popping up like a bad game")**: the dot is never re-drawn at a new place – it keeps its element and glides there with easing (requestAnimationFrame, ~1–2 s, speed capped at walking pace), also through rooms on the way; the map is updated more often (every ~2 s from the live stream) so the steps are small. A floor change fades the dot out on the old floor and in on the new one instead of popping. Re-rendering the map (polling) must not restart the animation or reset the dot.
**Limits**: phones without IRK change their address every ~15 min – a new address starts without history. In a timber house floors separate badly; more calibration points on the stairs help most.
**Setting**: "Calmness" (calm / normal / fast) with a description – calm for the map, fast for automations that react quickly. (Decide with the maintainer.)
**Tests**: synthetic walk with noisy RSSI (±6 dB) → spread of the shown position at standstill below 0.5 m, a real 3 m move followed within 10 s, no floor flip from a single outlier, drop-out of one gateway does not move the dot more than 1 m; existing calibration accuracy (leave-one-out) not worse.

### "That's wrong" without blame, corrections fade as patterns grow (28.11.) – built in 0.17.0 (half-life 30 → 7 days; history shows how often Bifrost was wrong)
**Maintainer**: the button must not ask who or what caused it – Bifrost has to learn that itself. The owner only says "wrong" and what is true (home / away / asleep). Corrections given while Bifrost is still learning must count strongly at first and fade over time once Bifrost recognises more patterns of its own.
**Today**: two steps – the true state, then "what fooled Bifrost" (a list of signals from the last 30 min). Every correction counts forever: the owner label is a STRONG truth in hindsight, a named culprit loses trust permanently (penalty × count), tracker mistakes add up for good.
**UI**: "That's wrong" → Home · Away · Asleep → done ("Thanks – Bifrost learns from it"). No second step. Same for a single person.
**Bifrost finds the reason itself**
- With the correction it stores the evidence of that moment: which signals pushed the decision and by how much (the "how it was calculated" parts).
- Blame is shared by weight: signals that pushed towards the wrong state get a soft penalty proportional to their share – no single culprit, no question.
- The hindsight learning re-checks the period: the corrected time becomes a truth segment, the evidence scale re-learns from it.
- A signal that keeps being blamed (several corrections, ≥ 3 days apart) becomes a question in the inbox ("Does the hall motion react to pets?") – only then.
**Fading** – a correction's weight = owner weight × fade:
- fade = ½^(age / half-life); half-life depends on how much Bifrost has learned by itself: ~30 days while hindsight has few certain hours, shortening to ~7 days once the learning progress card is full (enough certain home/empty hours, departures, patterns).
- Under ~0.1 the correction no longer counts for learning; it stays in the history.
- If Bifrost's own learned patterns agree with an old correction, nothing changes; if they disagree, the patterns win as the correction fades.
**Safety stays strict**: a wrong "empty" still blocks the alarm release for 30 days (balance gate) – that window does not fade faster.
**Open questions**: half-life values ok (30 → 7 days)? Should the history still show the old "what fooled Bifrost" picks from before?
**Tests**: one-tap correction stores truth + evidence snapshot; blame shared by weight (no culprit picked); weight halves after the half-life; half-life shortens with learning progress; old corrections stop counting under 0.1; wrong "empty" keeps blocking release for 30 days; repeated blame on one signal → one inbox question.

### Version 0.18 · House configuration with versions, a safe suggestion, devices into their areas (28.11., user feedback) – built in 0.18.0 (50 versions; one place button per kind; plan pictures in the export by default; suggestion and placing work in the editor, saved with "Done")
**Bug found (since 0.13, still in 0.17.0)** – checked in the code:
- *Edit map → Bifrost's suggestion* (`#hmReset`, i18n `hm_reset`) calls `api/map/reset` without asking; `service.reset_map()` → `store.del_obj("map", floor_key)` deletes the hand-drawn map of that floor for good (rooms, outside areas, zones, stairs, hull, doors/windows, device positions, plan-layer settings). Afterwards the automatic suggestion shows.
- Same pattern for the old grid layout: `api/layout/reset` → `del_obj("layout", …)`. No button in the UI calls it any more (the grid layout was replaced by the map in 0.13), but the endpoint is still reachable.
- Maps are written with `store.put_obj("map", …)` (`ON CONFLICT … DO UPDATE`) – no history, so no way back after a wrong click. Undo/redo exists only inside one editing session, until *Save*.
- Calibration points are not stored per floor but in one list (`calib_samples`); plan pictures are separate objects (`floorplan`, per layer).

**1 · Versions of the house configuration**
- *What*: per floor the whole map – rooms/rectangles, outside areas (incl. HA rooms shown as outside), zones, stairs, hull, doors/windows (`marks`), device positions, plan layers (position/size/rotation/opacity, not the pictures) – plus the calibration points of that floor.
- *When*: every change creates a version – *Save*, suggestion, auto-place, import, restore. Each with time, source (`save` / `suggestion` / `auto_place` / `import` / `restore`) and a short summary computed from the difference ("2 rooms changed, 5 devices moved", "zone added").
- *Storage*: new table `map_versions(kind, floor, version, data, created, source, label, pinned)`; `kind` = `map` (and `layout` for the old grid, read-only). The current map stays in `objects` for fast reads; a version is written in the same transaction.
- *Keep*: the last 50 versions per floor; pinned versions are never removed and can be named (≤ 40 characters). Size check: one map ≤ 64 KB (as today) → at most ~3.2 MB per floor.
- *UI* (House → Configuration, per floor): **Versions** – list (time, source, summary, pin, name), **Preview** (read-only map, differences highlighted: added neon lime, removed neon red, moved neon orange), **Restore** (creates a new version "restored from …" – nothing is lost). After every bigger action a toast with **Undo** (~10 s).
- *Export/Import* (Settings → Language & maintenance): the whole house configuration as one JSON file (all floors, zones, calibration points; plan pictures optional, as base64). Import and restore are checked against the current HA areas and floors: unknown areas are listed ("not in Home Assistant any more – kept as outside area / left out?"), never dropped silently.
- *Security*: import body ≤ 2 MB without pictures, ≤ 10 MB with; JSON schema validated with the existing `housemap.validate_map` per floor; pictures only PNG/JPEG with the existing image check; only POST with `X-Bifrost-Request`; no file paths from the import are used.

**2 · "Bifrost's suggestion" never breaks anything**
- No more overwrite without asking: a dialog with a preview and the difference.
- Two ways: **Only add what is missing** (default) – rooms not drawn yet are added at the suggested place, everything existing (rooms, zones, doors, windows, devices, stairs, hull) stays; **Replace everything with the suggestion** – only explicitly, with a warning ("Your drawing of this floor will be replaced – a version is kept").
- Before either: a version is saved automatically; afterwards a toast with **Undo**.
- Backend: `reset_map` / `reset_layout` no longer delete – they compute the suggestion and store it as a new version (source `suggestion`). The old destructive endpoints are replaced by `api/map/suggest` (`{floor, mode: "add" | "replace", preview: true|false}`).
- "Only add" never places a new room over an existing one: it takes free space in the suggested grid or, if none, a row below the drawing (the floor grows, the user moves it).

**3 · "Put devices into their areas"**
- Places Bluetooth gateways (Shelly, ESPHome proxy, Pi adapter – `housemap.scanner_candidates` knows their area), presence sensors and, on request, motion and door/window contacts by their HA area (entity area, else device area) into the matching room of the map.
- Dialog: choose kinds (Gateways / Presence / Motion / Contacts), preview on the map, confirm.
- Only devices not placed on this floor yet; placed ones stay (option "also re-place placed devices", off by default).
- Position: inside the room's rectangle (the largest one if several), at least 0.5 m from the edge, spread so icons do not overlap (grid of free spots, 0.75 m apart), snapped to the 0.25 m grid; outside areas the same. Doors/windows contacts go to the nearest wall of their room (as the door tool does).
- Devices without an area, or whose area is not drawn on any map: list **Cannot be placed** with the reason ("no area in HA", "area not drawn yet", "area on another floor that has no map").
- The result is a version (source `auto_place`) with **Undo**.

**Limits**: plan pictures are not versioned (only their layer settings) – they are big and rarely change; export can include them. Versions are local to this Bifrost; no cloud. Old grid layout (`layout`) is only kept for restore, not edited.
**Open questions**:
1. Keep 50 versions per floor, or count by age (e.g. 90 days)?
2. Should the destructive bug get a quick fix first (0.17.1: confirm dialog + automatic backup before "suggestion") while the full 0.18 is built?
3. Auto-place: also lights/switches with power measurement, or only sensors and gateways?
4. Export: plan pictures included by default or off?
**Tests**: suggestion "add" leaves every existing element unchanged (deep compare) and only adds missing rooms; before "replace" a version exists and restore brings the old map back exactly; reset endpoints no longer delete; versions capped at 50 (pinned kept); diff summary correct (added/removed/moved); export → import round trip identical, unknown areas reported, oversized or malformed JSON refused; auto-place: every position inside the right room (`placed()` returns the area), no two icons closer than 0.75 m, placed devices untouched, "cannot be placed" list with reasons; GUI check light/dark/390 px for the versions list, preview and both dialogs.

### Version 0.19 · Doors and windows as real contacts, named devices, the right wall (28.11., user feedback on 0.18.0) – built in 0.19.0 (contacts merged into marks; names on while editing; open windows only on the map)
**Observed**: after *Place devices → Doors & windows* window contacts get the same orange door symbol as door contacts, and a selected symbol does not say which sensor it is – so it cannot be moved to the right wall.
**Cause (checked)**: `mapversions.place()` stores only `{id, kind, x, y}` per device; the HA `device_class` (door / garage_door / window / opening) is lost, and the placeable sensor list in `live_view` only carries the category (`openings`). The editor shows icons without a name. At the same time there are two ways to show an opening: **marks** (door/window bars on a wall, already with an optional `entity_id`, validated by `housemap.validate_map`) and **placed contact devices** (free points with the door icon) – the same thing twice.

**Decision proposal – one element, not two**: a door/window contact *is* a mark on a wall. Placed contacts become marks with `entity_id` and a `contact` kind; free devices stay for gateways, motion/presence, buttons, lights, media, climate. Marks without an entity (a drawn door without a sensor) stay as today.
- Migration on load (no data lost): every placed device whose entity is an opening contact becomes a mark at the nearest wall of its room, kind from its `device_class`; the old device entry is removed in the same new version (source `migrate`) – restore can bring the old state back.

**1 · Tell door and window apart**
- `contact` = `door` | `garage_door` | `window` | `opening` (neutral), taken from the entity's `device_class` when placing and – for marks that only have an `entity_id` – looked up live, so existing ones are right too. Covers: `garage` → `garage_door`, `window`/`shutter`/`blind` covers stay devices (they are blinds, not contacts).
- Drawn on the wall in plan style, rotating with the wall (0.18.1 direction): **door** = leaf with a quarter arc (neon orange), **garage door** = wide segmented bar (neon violet), **window** = double line in the wall (neon cyan), **opening** = single neutral bar (neon teal). Live mode: *open* = leaf/arc swung open, glowing, plus a small "open" pill; *closed* = flat, no glow; *unavailable* = dashed. Same in light and dark.

**2 · Name the selected device**
- Selecting (tap/click) a device or contact opens an info strip under the map toolbar: name, entity, HA area, kind (door/window/…/motion…), current state and since when, the room it stands in on the map, and a warning if that room is not its HA area. Readable at 390 px (wraps, no truncated entity ids).
- Hovering (desktop) shows the same as a tooltip (`<title>`).
- Toggle **Show names** (per map, remembered): a small label under every device/contact symbol, shortened to ~14 characters, full name in the info strip.
- **List next to the map** (below it on the phone): all placed devices and contacts of this floor grouped by kind, with room; clicking an entry selects it on the map (and scrolls there), selecting on the map highlights the entry. Not-placed ones appear greyed with "place" → puts it into its room.

**3 · The right wall**
- Walls are computed from the union of the room's rectangles (same outline as the merged room shape): each wall segment is either **outer** (no other room behind it, or on the hull) or **inner** (borders a neighbour room, which one is known).
- **Windows and garage doors** only on outer walls. **Doors**: entrance doors (known from the learned entrances / door roles) on outer walls; other doors on an inner wall, preferring the neighbour room Bifrost has learned paths to (path matrix); if no inner wall exists, an outer one.
- Several contacts in one room are spread over different walls first, then along a wall at least 0.75 m apart – never two on the same point; snapped to the 0.25 m grid; direction from the wall.
- If a room has no suitable wall (e.g. a window in a room without an outer wall), the contact goes to the best other wall and is listed as "check the wall".

**Limits**: the right wall is a good first guess, not knowledge – the owner still moves the last ones; marks keep their direction in 45° steps (0.18.1). Bifrost does not learn wall positions from sensor timing in this version.
**Open questions**:
1. Merge placed contacts into marks (recommended) – or keep them as devices and only change the symbol?
2. *Show names* on by default while editing, or off?
3. Should an *open* window in live mode also show on the Overview (e.g. "2 windows open") – or stay on the map?
**Tests**: window entity → `contact: window` and window symbol, door → `door`, garage → `garage_door`, unknown class → `opening` – also for devices placed before the update (migration creates marks, removes the old devices, keeps a version, restore brings it back); selection info shows name, entity, area, kind and state; list ↔ map selection both ways; windows only on outer walls; entrance door on an outer wall, inner door between the two rooms with learned paths; no two contacts closer than 0.75 m; every contact on its room's wall (distance 0); GUI check light/dark/390 px incl. the info strip and the list.

### Floor plan to scale by one line, grow the map per side (28.11.) – built in 0.20.0 (the reference line is not stored; no second check line yet)
**Wish**: when loading a floor plan picture, draw a line on it, type its real length and the picture gets the right size by itself. Then add or remove space per side of the map (+ / −), e.g. to add the garden later.
**1 · Scale by a reference line** (Edit map → Floor plan, per picture layer)
- Button **Measure**: drag a line on the picture between two points you know (e.g. an outer wall dimension written on the plan), snapping to the picture, not to the grid; then type the real length in metres (e.g. 11.40).
- Bifrost sets the picture's size so that this line is exactly that long; the line's start point stays where it is (the picture grows/shrinks around it), rotation is kept (the length does not depend on it).
- Optional second line (**Check**): shows how far the plan is off in % (crooked scans, stretched photos); above 2 % a hint "the plan may be distorted".
- The line stays visible while the plan panel is open (neon cyan, with its length), is saved with the layer (`ref: {x1, y1, x2, y2, m}` in picture coordinates) and can be deleted.
**2 · Grow or shrink the map per side** (Edit map, next to width/depth)
- Four sides, each with **+** and **−** and a step (0.25 / 0.5 / 1 / 2 m, default 1 m).
- **+ right / + bottom**: the map gets bigger on that side.
- **+ left / + top**: the map gets bigger and *everything* moves along so nothing changes in the house – rooms, outside areas, zones, stairs, hull, doors/windows, devices, plan pictures and this floor's calibration points.
- **−** only removes empty space: if something lies in the strip that would disappear, the button says what ("2 rooms, 1 device in the way") and does nothing. Limits 2–80 m as today.
- Then draw the garden as an outside area in the new space.
**Limits**: the measured scale is only as good as the plan; the line is drawn by hand (zoom in for precision). Moving left/top changes positions in metres – Bluetooth calibration points of that floor move along, other floors stay.
**Open questions**: step default 1 m ok? Should "Measure" also offer to fit the map size to the plan (map = picture size)?
**Tests**: line of 300 px on a 1200 px wide picture, typed 3 m → picture width 12 m, start point unchanged, rotation unchanged; check line shows the deviation; + left by 2 m moves every element by +2 m in x (rooms, marks, devices, zones, stairs, hull, layers, calibration points) and keeps validate_map valid; − right blocked when a room touches the strip, allowed when empty; sizes stay within 2–80 m; undo works; GUI check light/dark/390 px.

### Plan editor redesign – tidy and easy (28.11.) – built in 0.20.0 as variant A with the setup guide from B; pinch zoom not yet; Cancel asks only when something changed
**Wish**: the whole plan editor must be really good: a tidy GUI, adding devices as one button, today there is too much on one House → Configuration page; very user-friendly.
**Today**: 12 tools (room, outside area, zone, hull, select, stairs, door, window, place device, floor plan, delete …) plus about 15 buttons and fields at once (undo/redo, grid, width/depth, stretch, done/cancel, suggestion, place devices, show names, turn, delete selection, info strip, device list, scanner/sensor/Bluetooth tabs, plan panel).
**Mock-up** (artifact "Bifrost Plan Editor", three clickable variants, light/dark, phone/wide):
- **A · Tool bar** – five big tools at the bottom (Select, Room, Door/Window, Device, More); top bar only floor ▾, ↶ ↷, Done. Tapping something opens one sheet with everything about it (inspector). Wide: rail on the left, inspector on the right.
- **B · Wizard** – five steps (Floor plan · Rooms · Doors & windows · Devices · Zones), each with its 1–3 actions and one sentence, ticks for done steps.
- **C · Plus button and layers** – the map gets nearly all space; one + adds anything; layer chips show/hide rooms, doors, devices, zones, plan; a selection bar for the chosen item.
**In every variant**: one **Add device** button (per kind with "n not placed", "place all", or one by one by tapping the map) replaces the device tabs, place panel and list; rarely used things go under **More** (hull, stairs, map size ± per side, grid, floor plan pictures with *Measure*, Bifrost's suggestion, versions); one **inspector** instead of info strip + turn + delete buttons; header only floor, undo/redo, Done ("Cancel" asks only when something changed); phone first: targets ≥ 44 px, tools at the bottom, pinch zoom.
**Recommendation**: A, plus B's steps as a guide while setup is not finished ("3 of 5 done – continue setup").
**Includes** (already proposed): floor plan *Measure* line, map ± per side.
**Open questions**: which variant? Pinch-zoom/pan on the phone needed from the start? Keep "Cancel" or only undo + Done?
**Tests**: every current tool reachable (no lost function), add device per kind and one by one, inspector shows name/area/state and turn/delete, wizard ticks, undo/redo across all actions, GUI check light/dark/390 px incl. sheets above the tool bar, no overlap of icons and labels.

### A Bluetooth device moves inside while Bifrost says "all away" (28.11., simplified) – built in 0.24.0 (not yet: a move as an automatic "That's wrong" for learning)
**Three cases**:
1. **The device lies still** (a forgotten phone, a TV, a sensor): it does not count. After 24 h at one spot Bifrost asks "fixed device?" and recommends hiding it on the live map (can be undone in the device list).
2. **A known device moves** (household or named visitor): someone is home. It counts like a motion sensor:
   - no "empty", and *empty confirmed* is withdrawn;
   - the patterns learn from it (like an automatic "That's wrong" for the away decision);
   - a push only for household devices: "Phone of X moves in the house although everyone is away".
3. **An unknown device moves inside**: a suspicion. `binary_sensor.bifrost_suspicious_entry` goes on (attribute `source: bluetooth`), with a push.

**"Moves"** means:
- the room changes, confirmed over ≥ 30 s;
- ≥ 2 inside gateways hear it;
- a floor change alone never counts (wooden ceilings);
- without a motion sensor nearby, info only.

**Setting**: "React to Bluetooth moves while away" – off / info / normal (default normal), with a description.
**Never**: Bifrost never disarms or arms anything.
**Limits**: rotating addresses (iPhones without IRK) start without history, so they count as unknown only after a confirmed move; without inside gateways this does nothing.

**Tests**:
- A still device or a jittering TV raises nothing.
- One question after 24 h; "yes" hides the device.
- A known device moving gives no "empty", withdraws *empty confirmed* and sends one push for household devices (not for visitors, not one per fix).
- An unknown device moving switches the entity on.
- A floor change alone does nothing.
- One gateway does nothing.
- No motion sensor nearby gives info only.
- The setting "off" turns everything off.

### Zoom, full screen and nudging in the plan editor (28.11., taken from the closed PR #17) – built in 0.24.0
**Why**: PR #17 (another session, based on an old main) is closed; most of it is already in 0.19/0.20. Three parts are still missing in the new editor.
**Scope**
- **Zoom and pan**:
  - two fingers zoom and pan the map while editing (pinch); on a computer, the mouse wheel with Ctrl;
  - buttons **+ / − / Fit** in the top bar's overflow or as small floating buttons at the map's corner;
  - the zoom is kept per floor while editing and reset by *Fit*;
  - snapping and the 0.25 m grid stay exact at every zoom;
  - targets stay ≥ 44 px on screen.
- **Full screen**:
  - a button ⛶ in the top bar makes the editor use the whole screen (top bar, map, tool bar, sheet);
  - ✕ / Esc / *Save* leave full screen;
  - falls back to a CSS full-page view where the browser refuses the Fullscreen API (HA app on iOS).
- **Nudge arrows** in the inspector for a selected room, door/window or device:
  - ← ↑ → ↓ move it by 0.25 m (0.05 m with the grid off);
  - each step is one undo step, merged when tapped quickly;
  - doors and windows stay on their wall: arrows along the wall move them, arrows across it do nothing.

**Limits**: one-finger drag keeps moving the selected item (pan only with two fingers or on empty map space after a long press); no rotation gesture.
**Tests**:
- the zoom keeps the grid exact (a screen-to-metre round trip at several zoom levels);
- nudging a door along its wall changes x or y only along the wall; across the wall nothing changes;
- undo/redo across nudges;
- the GUI check in light/dark/390 px with zoom 2×; full-screen enter/leave;
- no JS errors.

### Version 0.21 · Better Bluetooth names and calmer locating – lessons from Bermuda (28.11.) – built in 0.21.0 (company list from Nordic's BSD-3 database; three wrong company ids fixed)
**Source**: the code of the HA integration *Bermuda BLE Trilateration* was read (not run) and compared with Bifrost.
**Not taken over**:
- Bermuda's own IRK decryption: Bifrost leaves that to HA's *Private BLE Device*.
- Its address-type test: it treats random static addresses as rotating; Bifrost's test is right.
- Nearest-scanner rooms: Bifrost locates on the floor plan with calibration points.

**Names**
1. **HA names first**: a Bluetooth device that is in HA's device registry (connection `bluetooth`/`mac`) shows its HA name (*name_by_user* before *name*).
2. **Company list**:
   - **Nordic Semiconductor's *bluetooth-numbers-database*** (BSD-3 licence, about 4000 company ids, service UUIDs) is bundled as `bifrost_app/data/ble_ids.json`, made by `tools/update_ble_ids.py`;
   - the app never downloads anything; the licence text goes along;
   - Bifrost's own short labels stay first; a specific brand beats generic ones (Apple, Google, Microsoft, chip makers such as Nordic/Espressif/Realtek).
3. **The longest name wins**: shortened adverts no longer overwrite the full name; control characters are removed.
4. **iBeacon**: Apple type 0x02 is decoded (UUID, major, minor); the beacon id is a stable identity, so a position stays calm when the address changes; label "iBeacon".

**Locating**
5. **Asymmetric filter**: a stronger signal (closer) is taken fast, a weaker one (further away) slowly – noise nearly always makes a device look further away.
6. **Jump gate**: a single reading that would mean moving away faster than 3 m/s from a gateway is limited to that speed before the median.
7. **Gateway offset**:
   - each gateway gets a dB correction, learned from the calibration points (a path-loss fit over the known distances);
   - used where distances matter (the centre estimate without enough calibration points);
   - shown in the gateway list.
8. **Room change with hysteresis and a reason**: a device changes room only after ≥ 2 fixes in the new room, or once its position is ≥ 0.5 m inside it; the reason is shown at the device ("in the kitchen since 21:40 · 3 fixes, 1.2 m inside").
9. **Stale gateways do not decide**: a gateway not heard for more than 10 s may no longer pick the floor or the strongest gateway (it still fades out in the fingerprint as before).

**Limits**: names from the company list are a guess (≈); an iBeacon whose id changes on purpose cannot be followed; the gateway offset needs ≥ 3 calibration points that the gateway hears.
**Tests**:
- the HA name wins;
- the company list gives a name, and a specific brand beats a generic one;
- a short name does not overwrite a long one; control characters are removed;
- an iBeacon is decoded and two addresses with one beacon id give one row and one calm position;
- the asymmetric filter: up fast, down slow;
- the jump gate;
- the offset fit with synthetic data (a known +6 dB is found);
- the room hysteresis with a reason;
- a stale gateway does not pick the floor;
- `tools/update_ble_ids.py` output is valid; the licence is present.

### Device symbols and short names on the live map (28.11.) – built in 0.21.0 (two switch positions, no "no names" step; one colour per group; CLAUDE.md rule updated)
**Mock-up**: artifact "Bifrost Gerätesymbole" – 100 symbols in 8 groups.
**Style**: the "Voll" style of the house map – a coloured disc with a white glyph, one colour per group:
- personal & computer violet, entertainment magenta, tags cyan, sensors lime, household orange, health red, mobility yellow;
- teal stays for family and blue for gateways;
- only unknown devices stay white discs.

**Family**: the glyph follows the device (iPhone, watch, earbuds, ring …), the disc stays teal and the text is always the person's name.
**Switch above the live map**: *Short name* / *Full name*, remembered per browser.
- **Short name** (≤ 12 characters), the first that applies:
  1. the person;
  2. a short model name ("Flip 6", "Mi Band 8");
  3. brand + type word ("Sony TV");
  4. the type alone;
  5. "·2" for the same name in one room.
- **Full name**: the HA name or the advertised name, in at most two lines of 13 characters.

**Detection** per symbol: company id (checked against the bundled list), Bluetooth service, Apple message type, words in the advertised name – a table in `bluetooth.py`, tested per symbol.
**Open questions**:
- a third step "no names"?
- one colour per group (proposed), or one colour for all?
- change the CLAUDE.md rule "advertising Bluetooth devices = white circles" to "recognised devices in colour (Voll), unknown white"?
- are any types missing or not needed?

**Tests**:
- each of the 100 types is recognised from a sample advert;
- the short-name rules;
- a family device shows the person's name;
- the full name wraps into two lines;
- GUI check light/dark/390 px with both switch positions, no overlapping labels in the demo house.

### Operating modes: someone home, away, "Bifrost learns" (28.11.) – built in 0.22.0 (all three renamed to "Operating mode"; every select option is its own signal; promotion by a question not built yet)
**Today**:
- **Mode: someone home** (guest, sleep, night) blocks "empty".
- **Mode: away** (holiday, away) is a hint for "empty".
- Other modes of a house (party, cleaning, cinema, work from home, school holidays …) fit neither and end up ignored.

**New category** `mode_learn` – "Mode: other (Bifrost learns)":
- **Role "Context"**: no fixed rule, it never blocks and never confirms "empty".
- **Learning only**:
  - when the mode switches on, hindsight and the evidence balance learn whether it speaks for home, away or nothing – like motion or media signals today;
  - the learned weight shows at the entity ("speaks for home 70 %");
  - patterns can use it as a step ("cleaning mode on → cleaner comes").
- **Kinds of entities**:
  - `input_boolean`, `switch`, `input_select` (every option is its own signal: "House mode = Party");
  - a template `binary_sensor` with "mode" in its name.
- **Setup**:
  - Setup suggests the category for helpers whose name contains "mode"/"Modus" but not guest/sleep/away (status *suggested*, never included automatically);
  - in the category picker below *Mode: someone home* and *Mode: away*.

**Limits**: learning needs a few weeks with hindsight hours; a mode that is almost always on teaches nothing; Bifrost never acts on it by rule.
**Open questions**:
- the name "Mode: other" or "Mode: learning"?
- one signal per `input_select` option – yes?
- may a learned mode later be promoted by a question ("Cinema mode means someone is home – treat it as *Mode: someone home*?")?

**Tests**:
- the category exists with role Context;
- `engine` ignores it;
- `evidence` learns a positive or negative weight from synthetic hindsight;
- the classifier suggests "Partymodus", not "Gästemodus"/"Ferienmodus";
- `input_select` options as separate signals;
- the GUI picker in DE/EN, light/dark/390 px.

### Pets (28.11.) – built in 0.22.1: 1, 2 and 4 (setting, "pets reach it" per sensor, the 🐾 chip after "That's wrong"); 3 (pet tag) later
**What Bifrost does today**:
- **Learns by itself**: the evidence balance gives a motion sensor that fires as often when the house is certainly empty (hindsight) a weight ≤ 0 – it no longer counts.
- *Known disturbances*: a motion without a door and without a neighbour while nobody is home is counted. After 3 times Bifrost asks once ("disturbance?") and then ignores such single triggers of that sensor.
- **One-tap "That's wrong"** without a reason: the blame is shared by the signals that pushed the wrong way and fades.

**The gap**: a dog or cat walks through several rooms, so neighbouring sensors fire one after another and it looks like a person. Pets only cause a wrong "home", never a wrong "empty" – safe, but the alarm is not armed and the user has to tap "That's wrong".

**Proposal**:
1. **Setting "Pets in the house"** (none / cat / dog / other), with a description.
   - When set, motion alone (without a door, phone, manual action, media or access) can at most give **Unclear**, never a sure *Home* for "after everyone left";
   - a person sign is needed for *Home*.
2. **Per motion sensor "pets reach it"** (on by default when pets are set; off for sensors high up or in rooms the pet cannot enter). Only these sensors are treated as in 1.
3. **Pet tag** (BLE collar, Tractive): a device with the pet symbol masks motion in the room where the tag is – "that was the cat".
4. **"That's wrong" stays one tap**. Afterwards a small optional chip "🐾 Pet" shows for 10 s. Tapping it marks the signals of that moment as pet-triggered – they learn faster and the sensor is proposed for "pets reach it". No tap means the same as today.

**Open questions**: which of 1–4? Is 4 a good compromise ("no reason, but a quick button")?
**Tests**:
- a synthetic dog walking through 3 rooms while empty gives Unclear with pets set, Home without;
- a person sign (door, phone) still gives Home;
- the pet tag masks its room;
- the chip only adds, a plain tap stays as before.

### Echo guard – Bifrost must never learn from its own result (28.11.) – built in 0.22.0 (warning, echo detection, alarm proof only by a person, release gate line)
**Danger** (maintainer, 28.11.):
- Bifrost reports "empty confirmed" → Loxone sets *operating mode away* and arms the alarm.
- If that mode or that alarm state is fed back into Bifrost, Bifrost confirms itself:
  - the mode pushes the evidence balance towards "empty";
  - hindsight takes *armed away* as certain empty (today regardless of who armed it).
- That breaks the rule "all learning uses hindsight, never the live decision". The same holds for pattern entities that Bifrost publishes and another system turns into modes.
- Bifrost's own entities (`*.bifrost_*`, its MQTT entities) are already excluded; signals that *follow* Bifrost through another system are not.

**Proposal**:
1. **Warning in the UI** when a signal is set to one of the three operating modes or to *Security*:
   - "Only use a mode that a person sets, or one that does not depend on Bifrost. A mode or alarm that an automation sets from Bifrost's result (e.g. Loxone 'away' when Bifrost reports 'empty') would make Bifrost confirm itself – Bifrost detects this and then ignores it."
   - The same note goes into DOCS (EN/DE).
2. **Echo detection** per mode and security signal:
   - Bifrost counts how often a change of the signal follows its own published change (`house_empty` / `empty_confirmed` on or off) within 5 minutes.
   - At ≥ 3 times and ≥ 70 % the signal is marked **"follows Bifrost"**: it is no longer used for learning (evidence, hindsight, patterns) or for the decision.
   - Bifrost shows it at the entity and asks once in the inbox. The user can override only with "it is set by a person, not by Bifrost".
3. **Alarm as truth only when a person armed it**: *armed away* within 5 minutes after Bifrost's "empty confirmed" is **not** certain empty in hindsight. Armed by a person (code/NFC user, HA user) or long before Bifrost's signal still is.
4. **Shadow-mode check**: while Bifrost is in shadow mode, an echo cannot happen yet. The release gate (*Balance*) gets a line "No signal follows Bifrost".

**Limits**: an echo that takes longer than 5 minutes or comes only rarely may slip through – hence the warning (1) as well.
**Tests**:
- a synthetic Loxone mode that switches 1 minute after `empty_confirmed` is marked "follows Bifrost" and is no longer learned;
- *armed away* after Bifrost's signal is not certain empty, armed by a code user it is;
- a mode set by a person at random times stays;
- the warning text in DE/EN;
- a GUI check.

### Robot mask and "who set the mode" (28.11.) – built in 0.24.0 (mask learned per noise source; automated changes marked "auto"; wall-button linking not built)
**Robot (vacuum, mower)**:
- *Today*:
  - the robot entity itself is ignored (role Noise);
  - motion sensors that fire while the house is certainly empty slowly lose their weight;
  - up to 2 isolated motions keep an empty stretch empty.
- *Gap*: a robot driving through several rooms makes neighbouring sensors fire like a person:
  - live: "home" – safe, but no alarm;
  - in hindsight the empty stretch is lost for learning.
- *Proposal*: **robot mask** – while a vacuum/mower is `cleaning`/`returning` (+ 2 min), motion alone is not a person, and hindsight treats those motions as the robot. A door, phone, manual action, media or access still counts. If the integration reports the robot's room, only that room is masked.

**Who set a mode**:
- *Today*: HA tells for every change whether a person (app/dashboard), an automation or the device itself made it (`live.py` origin); Bifrost shows this but does not use it for modes.
- *Proposal*:
  1. An operating mode counts for learning and the decision only when **a person** set it (app, dashboard, wall button, code). A change made by an automation is ignored automatically – most modes will be automated in future. The echo guard stays for changes that come back through another system without an origin.
  2. A **person** pressing "away / alarm on" is a strong "leaving" fact for hindsight, like an alarm armed with a code. "Someone sleeps" pressed by a person is a strong "home".
  3. Wall buttons (Shelly/Loxone pushbuttons) that set a mode: the button press itself is the person sign – Setup suggests linking button → mode ("this button sets *away*").
- *Limit*: Loxone changes via PyLoxone carry no origin in HA. Either the Loxone button is its own entity in HA (pushbutton), or the "last user" text sensor (already planned) says who it was; otherwise only the echo guard catches automated Loxone changes.

**Tests**:
- the robot drives through 3 rooms while empty: no "home", and the hindsight stretch stays empty;
- the robot plus a door opening counts as home;
- a mode set by an automation is not learned, set from the app it is;
- "away" pressed by a person starts an empty stretch in hindsight.

### Special categories "Noise sources" and "Proofs", coloured apart (28.11., maintainer) – built in 0.24.0
**Noise sources** (new category, e.g. robot vacuum, mower, pool robot):
- Never activity.
- While a noise source is on, Bifrost learns which motion sensors it triggers (co-occurrence) and does not react to them then – the **robot mask** from above, learned instead of fixed.
- **Outside** (lawn mower): the mask is learned per sensor, so it covers outside motion sensors, approach chains and suspicious-entry checks as well – while the mower runs, the garden sensors it triggers are no approach.
- Robots move here from *Vehicles & tags*. **The scan puts them here directly** (maintainer, 28.11.): the domains `vacuum`/`lawn_mower` and clear words (robot vacuum, Roborock, Roomba, Deebot, mower …) – included automatically, no question.

**Proofs** (a **new** category – *Security* stays as it is, maintainer 28.11.). **Not** the alarm "armed" – Bifrost will arm in future, so that would be an echo (maintainer, 28.11.). A proof is a state that a person sets and that says e.g. **absent** (a mode "away" pressed by a person, a lock locked from outside with a code):
- Per entity a meaning per state, e.g. alarm `armed_away` = proof of **away**, `disarmed` = nothing.
- **Never learned as a signal** – a proof is not weighed in the evidence balance.
- **Only the owner makes a signal a proof** – by choosing the category *Proofs* in Setup, never the scan. That is the human statement "when this is set, a person set it" (Bifrost cannot see who pressed a Loxone button). With the category the owner picks the state and what it proves, e.g. `on` / option "Away" = **away**.
- A proof counts as certain (100 %) for hindsight and is never weighed. Live, Heimdall still checks: motion inside after the proof makes it *Unclear*, never "empty" (children without phones).
- The echo guard stays the safety net: a proof whose changes follow Bifrost's own result is no longer truth, and Bifrost asks.
- **Echo**: an entity that follows Bifrost (echo guard) is suggested for *Proofs*. There it is only shown ("Loxone took over: armed since 08:01"), never used as truth or for the decision.

**Colours**:
- the special categories get their own colour in Setup (chip, row edge, category picker):
  - operating modes violet;
  - proofs lime;
  - noise sources orange;
  - access cyan;
- the normal signals stay neutral.

**Open questions**:
- Is *Proofs* the renamed *Security*?
- Proofs only by a person as truth – yes?
- Are the colours right (mock-up first)?

**Tests**:
- a robot on → the motion sensors it triggers are ignored, others not;
- armed away by a code is truth, by an automation it is not;
- an echo entity is suggested for Proofs;
- a proof never gets an evidence weight;
- colours in light/dark.

### Push for strange patterns (28.11.) – built in 0.24.0 (on by default, at most 5 a day, rare/missing not at night)
- When something does not fit the learned everyday life (a deviation: unexplained entry, expected step missing, rare event, contradiction), a **push** goes through the chosen notify service. The texts come from the facts, like the questions ("Door opened at 03:12 – nobody expected, nobody home").
- **Only when it matters**:
  - a level per kind (info / important / alarm);
  - quiet hours;
  - at most n per day;
  - a "That's fine" in the push teaches Bifrost (the same as answering a deviation).
- **Never** a push for things that follow Bifrost itself (echo), robots (noise sources) or proofs set by a person.
- Link to the existing pieces: `questions.py` deviations, `notify_target`, the guard's suspicious entry, patterns as entities.

### Every pattern can become an entity; window entry while asleep (29.11., maintainer) – built in 0.23.0
**Patterns as entities, any kind**:
- *Today*: only the recognition patterns (Patterns → routines, detectors) have the switch "Create entity".
- *New*: the same switch on **every everyday pattern** (sequence, phase, weekly rhythm, coupling, timer) and on every pattern kind added later.
- The state is "running / due / idle", depending on the kind:
  - sequence: the steps are running;
  - phase: the time window is active;
  - weekly: today is the day;
  - coupling: waiting for B after A;
  - timer: due now.
- The attributes hold the next expected time, the last time and the steps.
- The echo guard keeps Bifrost from learning from what other systems do with these entities.

**Window while asleep – the order decides** (replaces the simple "window alarm"):
- Bifrost says *asleep*. It applies to every window and to doors that are no entrance.
- **Inside first, then the window**: motion inside (walking to the window), then the window opens → **fine** (somebody inside opened it, e.g. to smoke) – info only.
- **Window first, inside quiet before, then motion inside** → **alarm**:
  - an incident chain "window → inside", high level;
  - a push;
  - `binary_sensor.bifrost_window_entry` on.
- **Window opens, no motion before or after** → *important*, no alarm: a push "window opened at 03:12 while everyone sleeps", no siren entity.
- Windows: the same entry/exit logic as for doors (`blocks.classify_opening`): "quiet before" = no inside motion for ≥ 2 min before; "motion after" = within 2 min.
- Pets: pet-reachable motion before the window does not count as "a person walked there"; after the window it still raises the alarm (safety first).
- Bifrost only reports; the siren is up to an automation.

**Tests**:
- every everyday pattern kind gets the switch and an entity;
- asleep + motion → window: info;
- asleep + quiet → window → motion: alarm and entity on;
- asleep + quiet → window, nothing after: important, no alarm;
- the same while awake: nothing.

### Version 0.27 · House map: design proposals "Kartenstudio" (29.11., maintainer) – waiting for the choice of styles
**Result of three rounds** (artifact "Bifrost Kartenstudio", example data):
- **One map engine, ten styles.** Every style can show every layer, so every card works with every design.
  - Round 2: Aurora (light in the dark), Studio (soft tiles), Blueprint (exact plan), Modell (2.5D with walls), Puls (where life is).
  - Round 3: Glas (floating glass rooms), Sonnenlauf (daylight through the windows from `sun.sun`), Matrix (LED dot grid), Stockwerke (all floors stacked), Rückblick (timeline to rewind, ghost trails, event marks).
- **Dashboard card with a gear**: style, light/dark/auto, 15 layers (people, devices, gateways, light, motion & presence, windows & doors, covers, TV & music, climate colour, energy, robot, room infos, grid, sunlight, alarms). The card shows its config live (`type: custom:bifrost-floor-card`, `style`, `color`, `hide: [...]`).
- **Visual language per sensor**: light = a pool in the lamp's real colour, only in its room, size by brightness; motion = ripples from the sensor and fading footsteps; presence (mmWave) = radar fan with targets (people without a phone); TV = flicker light and level bars, speakers = sound arcs; window open = orange with airflow strokes, tilted yellow, closed cyan; door = leaf swings, lock badge; energy = particles flowing to the meter; cover = shadow with slats; robot = cleaned area gets lighter, grey dashed ripples; alarm = room pulses red; room info = glass chip (people, °C, light %, open windows, TV/music).
- Sizes: tablet, half dashboard, phone – the room infos shrink on small cards.

**Open**:
1. Which 3–4 styles go into the real card first? (Proposal: Aurora, Glas, Blueprint, Rückblick.)
2. Modell: room infos may cover people – push them aside.
3. Puls: show only the most frequent paths.
4. Built together with 0.26 (app → bridge channel); the editor grid wish (10 cm, magnet, close gaps) stays in 0.25.5.

**Rounds 4 and 5 (29.11., maintainer feedback in the artifact)**:
- Out: Blueprint, Studio, Matrix, Sonnenlauf, Puls, radar sweep, energy flow lines, sunlight. Kept: Aurora, Glas, Modell, Stockwerke, Rückblick.
- Liked (yes): settings sheet (tabs Aussehen · Inhalt · Stockwerke, presets), one icon per sensor (coloured disc, white glyph), header summary, outdoor areas, motion, presence without sweep, people, climate, TV/music, power badge without lines, room info.
- The map must work with **every** real map: rooms of several rectangles (L shapes), narrow halls, tiny rooms, long names, nested outdoor areas larger than the house, stairs, floor plan picture, 1–4 floors, an outdoor-only floor. Proven with six test houses built from the shapes of real maps (example names). Rules: walls come from the room outlines; room names search a free place, shrink to the name, or hide; Bluetooth devices close together become one bubble with a number; small cards scale the icons up.
- Windows and doors: closed = calm grey-blue, open = red with a ~1 s transition and running gaps, tilted = orange. Modell: glass sash in the wall, doors swing in 3D, slats for covers. Flat map: cover = only the icon with %.
- Alarms: always red, the icon tells the kind (fire with smoke, water, gas/CO orange waves, burglary: contact flashes, arrow into the room), header chip "Alarm: …".
- Protection display: shell armed (asleep) = violet hull with running dots; armed away = pulsing red hull, rooms darker. Read-only from one entity.
- Light colour: `rgb_color` / `rgbw_color` / `color_temp`, also Loxone lights that PyLoxone exposes as `light`.
- Floors: small floor rail on the side of the card (tap to switch); Stockwerke style = 3D floor plus the floor below as a dashed outline.

**New map fields needed for this (to be specified before code)**:
1. Per door mark: `opening` = `swing` | `slide` | `double` | `gate`, `hinge` = `left` | `right`, `swing` = `in` | `out`. The editor gets a small picker with a preview.
2. Per floor: `align` = `{turn: 0|90|180|270, dx, dy}` (metres) relative to the house frame, so every floor lines up (e.g. the terrace above the garage). Editor: tab "Stockwerke" with turn, arrows, reset and a dashed preview of the floor below.
3. Setup: optional protection entity (e.g. `alarm_control_panel`; states `armed_night` → shell, `armed_away` → armed) and alarm sensors by device class (smoke, moisture, gas, carbon_monoxide, tamper). Bifrost only reads them and never arms or disarms anything.
4. Card config: `rotate: 90`, layer `floors` (rail on/off).
5. **Open walls (maintainer, 29.11.: "open kitchen = 2 HA areas, but 1 real room")**: per floor `open` = list of wall pieces `[x1, y1, x2, y2]` that are not drawn.
   - Editor: mode "Wände bearbeiten" shows every interior wall cut into 0.5 m pieces; tap or drag over pieces toggles open/closed; "Alle Wände zeigen" resets. Only interior walls; the outer wall stays.
   - Map: no wall line there; optional layer `areaLines` draws a faint dotted area border. Rooms, room infos and sensors stay per HA area.
   - Server check (`housemap.validate_map`): at most ~200 pieces, axis-parallel, length 0.1–20 m, inside the floor, on an edge between two inside rooms; drop pieces that no longer touch a room edge after the plan changes.
   - Logic: two areas joined by an open wall are neighbours without a door (`blocks.py`); movement between them is normal and must not look like a jump. Bluetooth room changes across an open wall need less hysteresis. Light/motion in one area can be seen from the other (one real room) – check before using it for "where is someone".
   - Proposal in the artifact: test house "Haus mit grossem Garten", EG: kitchen and living room are open by default.

**Build plan 0.27.0 (30.11., maintainer: "mach es"; built together with 0.25.5 on branch `claude/maps-0.27`)**:
- **Scope**:
  1. 0.25.5 in the app: House tab up to 1600 px from 700 px on, one floor per row (switch "Floors side by side"), map height at most 80 % of the screen, grid on the live map (1 m / 0.5 m), full screen for the live map (floor arrows, swipe, Esc, wake lock, tap → small detail card).
  2. Editor: grid 10 cm / 25 cm / 50 cm / free, magnet 15 cm to other walls, arrows nudge 1 cm (Shift: 10 cm), "close small gaps" (< 15 cm) with one button.
  3. New map fields and their editor parts: door type, per-floor align, open walls (below).
  4. App → bridge channel for the card (map + live dots), and the Lovelace card `custom:bifrost-floor-card` with the five styles Aurora, Glas, Modell, Stockwerke, Rückblick, served by the bridge.
- **New map fields** (`housemap.validate_map`, all optional, old maps stay valid):
  - mark: `opening` = `swing` | `slide` | `double` | `gate`; `hinge` = `left` | `right`; `swing` = `in` | `out`; `len` = 0.4–6 m (default door 0.9 m, window 1.2 m).
  - floor: `align` = `{turn: 0|90|180|270, dx, dy}`, dx/dy −80…80 m.
  - floor: `open` = list of wall pieces `[x1, y1, x2, y2]`; at most 200; axis-parallel; length 0.1–20 m; inside the floor; must lie on an edge between two inside rooms (else dropped, also when the plan changes).
- **Logic**: `housemap.open_pairs(map)` → area pairs joined by an open wall. `blocks.min_people` treats sensors in such areas as neighbours (no 8 s minimum). Bluetooth: a room change between such areas needs one confirmation less.
- **Bridge (0.27)**:
  - `bifrost_bridge/card_publish` (admin, the app): `{map?, live?}`; validated in the pure module `card.py` (size ≤ 512 KB, at most 8 floors, 300 live dots, strings cut).
  - `bifrost_bridge/card_subscribe` (any logged-in user, read only): snapshot `{map, live}`, then each change. Data older than 2 min marks the dots as stale.
  - The bridge serves `/bifrost_bridge/bifrost-floor-card.js` and loads it in the frontend (`add_extra_js_url`).
- **App**: sends the map when it changes (or every 5 min) and live dots every 2 s while they change; only with the bridge ≥ 0.27.0. Live dots: people (exact position from an IRK phone, else their room), placed and located Bluetooth devices (not hidden), gateways from the map.
- **Card config**: `type: custom:bifrost-floor-card`, `floor`, `style` (aurora | glas | modell | stockwerke | rueckblick), `color` (auto | light | dark), `rotate` (0 | 90), `hide: [layers]`, `protection` (entity; default: the alarm "actual state" entity from Setup), `title`. The gear sheet (Aussehen · Inhalt · Stockwerke, presets) changes the look in this browser and shows the YAML to copy. Lights, motion, presence, windows, doors, covers, media, climate, power and alarm sensors come from HA's own states and registry (area of the entity or its device).
- **Limits**: the card shows no floor plan picture (it stays in the app). Rückblick replays what the card saw since it opened (max. 10 min) plus HA history marks of the last 10 min. Floor align is edited in the app editor; the card tab "Stockwerke" shows it read only. Any logged-in HA user can see the card data (the same as the person entities).
- **Tests**: new map fields (valid, invalid, defaults, open-wall check and drop), `open_pairs`, `min_people` across an open wall, card payload validation and size limits, app payload builder (people, Bluetooth dots, stale), column rule, grid line count for 10 × 8 m, gap finder < 15 cm, magnet, version files; GUI check light/dark/390/1024 px.

### Analysis · Which sensors help the decision, which help patterns (29.11., maintainer) – answer prepared, concrete list needs the real entities
**What the code does today, per category** (checked in `engine.py`, `live.py`, `preprocess.py`, `everyday.py`, `routines.py`):

| Category | Live decision ("empty?") | Patterns (everyday, routines) |
|---|---|---|
| motion / presence | strong: on = someone is here | sequences, phases, routines |
| openings (doors, windows) | entry/exit, last one out | sequences (front door → hall), routines |
| access, lock | who came or left | arrival/departure routines |
| people, trackers, Bluetooth | strong | companions in routines |
| manual (lights, buttons) | only for 5 min after a person's change | very useful: sequences, bedtime |
| media (playing) | on = someone is here | phases (TV in the evening) |
| energy (power) | **not used live** (not in `ACTIVITY_CATEGORIES`) | power_spike events: couplings (cooking → dishwasher), weekly (washing on Saturday); big loads = noise/timer |
| energy counters (kWh) | **not used** | **not used**: no event, no edge (see 0.26.x below) |
| climate: temperature | not used | not used |
| climate: CO₂, humidity | not used live | jump events: sequences (shower) |
| water flow | not used live | flow events: sequences |
| network (UniFi data_rate) | **ignored** (`relevant=False`) | ignored |
| calendar | – | conditions (holidays, school days) |
| operating modes, proofs | modes and proofs as rules | modes set by automations never count |

- The concrete list per entity (which of *your* sensors help) needs the real data. Bifrost already computes it: Setup → each signal has a *value* verdict (valuable / little / nothing / slow, `value.py`), learned from hindsight. Plan: export that list (Setup) or check it together once Bifrost has ≥ 14 days of data.

**"Everyday" and sequences**: yes – the Patterns tab "Everyday" contains sequences (chains in minutes, ≥ 3 devices in ≥ 2 rooms or ≥ 4 steps, seen on ≥ 5 of the last 28 days), phases, weekly blocks, couplings and timers. "Routines" (same tab) are the arrival/departure/bedtime plans. With a few days of data, the list is still empty: sequences need 5 days; the progress bar runs to 14 days. With only summarised Loxone zones (few separate sensors), chains of ≥ 3 devices are rare – single motion sensors per room would help a lot.

### Version 0.26.x · Numbers relative to their own normal (data rate, power, CO₂, humidity, water) (29.11., maintainer) – built in 0.26.0 with the proposals as defaults (phones and servers never count, live switch built but off, sensitivity per kind)
**Checked in the code (0.25.4)** – the starting point is right, with three corrections:
1. Data rate is ignored: `data_rate` falls to the last line of `classifier.py` ("Sensor without a known link to presence", `relevant=False`). ✔
2. Fixed jumps (`live.py`, `THRESHOLDS`), but **different windows per kind**: humidity +8 % in 10 min, CO₂ +150 ppm in 20 min, power +300 W in 60 min, water +0.5 in 5 min; base = minimum in the window; kW is converted to W. ✔ (correction: not 60 min for all)
3. **Numbers never reach the live decision today.** `preprocess.py` drops numeric values (no edges), `engine.py` uses only motion, openings, manual and media for activity. Numeric jumps only become history events (`power_spike` …) for patterns and evidence. So "deutlich über Normal" first helps patterns and hindsight; using it live is a separate, explicit step (below).
4. kWh counters: category `energy`, but `_kind()` does not know them → no event, no edge, not used anywhere – they only cost a slot. ✔
5. A trap for later: `Signal.active` says "active" for **any number > 0**. Harmless today (energy is not an activity category), but a counter or a 2 W standby would always count as "on" if numbers were ever added to the live rules. The new design must not use `active` for numbers.

**What I take over**: a learned normal per sensor, "above normal for a while and not at the usual timer time", per-kind defaults, a learning phase, the timer filter, RX+TX as one signal, a setting with a description, Technik view of normal/threshold/value, the "used" event in the live board, and trust adjustment from "That's wrong".

**What I would do differently, and why**:
- **Buckets**: hour-of-week over 14 days gives only 2 values per bucket – too few. Use 8 buckets (4 day-parts × weekday/weekend) plus one overall fallback. Store a compact histogram per bucket (log bins) in SQLite, not raw values: small, fast, survives restarts.
- **Normal = robust**: median and P90 of 1-minute means; "above normal" = > P90 **and** > median + kind minimum (data: 1 Mbit/s, power: max(30 W, 3 × standby), CO₂: +100 ppm, humidity: +6 %, water: > 0.2 l/min) for ≥ 2 min (water: 30 s).
- **Device roles decide what "in use" means** (not one rule for all):
  - TV, console, receiver, speaker, Toniebox → *media in use* = like `media_player playing`.
  - Laptop, Mac, iPad → *device in use* = medium evidence.
  - Printer → a print job is started by a person = evidence.
  - NAS, server → background only, **never** a person (backups); excluded by default.
  - Phone, watch → traffic mostly background sync; counts only well above normal and not at night; the tracker stays the main signal (no double counting).
- **Events instead of numbers**: a sensor that goes above its normal creates a synthetic edge `in_use` on/off. That reuses everything that already exists: the timer detection (5 of 14 days ±5 min → "scheduled"), "who set it", everyday sequences, couplings and hindsight. No new path in the engine.
- **Live use only behind a switch** ("Number signals in the live decision", default off for the first version): when on, an `in_use` edge of a media/device role counts like media. Fail-safe: it can only keep Bifrost from saying "empty", never cause "empty".
- **Counters (kWh, Wh, m³)**: convert to a rate (Δ per 5 min → W, l/min) when the device has no power sensor of its own; otherwise exclude the counter. Shown as such in Setup.
- **Wallbox, pool, heat pump**: stay *Noise* for the decision, but their `in_use` start becomes a pattern token. A coupling "wallbox starts 0–10 min after the garage door / an arrival" is then learned like any other coupling – nothing hard-coded.
- **Learning phase**: < 3 days of data → the signal creates events for history only (weight 0); Setup shows "Learning normal – x days left".

**Open questions**:
1. Phones and watches: count their traffic at all, or leave them to the trackers?
2. Live use of numbers: build the switch now (default off), or patterns/hindsight only in the first step?
3. How often does UniFi update `data_rate` in your HA (30 s, 60 s)? This sets the minimum duration.
4. Sensitivity setting per kind (low/normal/high) – enough, or also a per-signal override in the first version?

**Tests** (example names only: "TV Living", "Phone A", "Pool pump", "Oven"): TV streams in the evening → `in_use` on/off; phone backup at 03:00 → scheduled, never a person; pool timer → scheduled; oven → above normal for 20 min; RX+TX merged; counter → rate; learning phase; NAS excluded; live switch off → decision unchanged; switch on → media-like, never "empty"; GUI light/dark/390 px.

### Version 0.25.5 · Bigger maps on a tablet, a finer grid, full screen for the live map (29.11., maintainer) – design proposals first (maintainer: "the best map of all, really good on a tablet"; editor grid finer, rooms are not all exact)
**Today (found in the code)**:
- The page is at most 1150 px wide (`main{max-width:1150px}`), a map at most 900 px.
- From 1082 px on, Bifrost puts two floors side by side (`hmCols`: ≥ 534 px per floor). On a tablet each floor is then only about 500 px wide.
- The grid (0.5 m / 1 m) shows only in the plan editor while "snap" is on. The live map has no grid.
- Full screen exists only in the plan editor.

**Change**:
- **Phone (< 700 px)**: as now.
- **Tablet and computer (≥ 700 px)**:
  - the House tab uses the full width (up to 1600 px);
  - one floor per row by default, as wide as the page; a switch "floors side by side" keeps today's layout;
  - the map height may use up to 80 % of the screen; a long floor gets narrower instead of taller than the screen.
- **Grid on the live map**: lines every 1 m and faint lines every 0.5 m, in the neon blue at low opacity; a switch "Grid" (on by default from 700 px on, off on a phone).
- **Full screen for the live map** (button ⛶, as in the editor; Esc or ⛶ to leave):
  - one floor fills the screen; arrows or a swipe switch the floor;
  - the list below the map is hidden in full screen; a tap on a dot shows its details in a small card;
  - the screen stays on while full screen is open (wake lock where the browser allows it).

**Design proposals (29.11.)**: canvas "Bifrost Hauskarte Tablet" – A Leuchtplan (side list, lights glow in their colour inside the room), B Bauplan (walls, dimensions, state badges per room, room bar below), C Ebenen 2.5D (tilted view in full screen, floor stack), the editor with a 10 cm grid, a magnet and "close small gaps", and the dashboard card.
**Editor grid (maintainer wish)**: grid steps 10 cm / 25 cm / 50 cm / free; a magnet snaps an edge to a wall within 15 cm; arrows nudge by 1 cm (10 cm with a key held); Bifrost finds gaps under 15 cm between rooms and offers to close them.

**Tests**: column rule (phone 1, tablet 1, "side by side" 2); grid lines count for a 10 × 8 m floor; full screen on/off; floor switch in full screen; 390 px unchanged; 1024 px without overflow; light/dark.

### Version 0.27 · Floor maps as a Home Assistant dashboard (29.11., maintainer) – decided: option B, built together with 0.26; waiting for "mach es"
**Decided (29.11.)**: option B (card from the bridge); the card shows everything live – who moves where, windows open/closed, motion per room, lights and the like; a tap shows details; built together with 0.26 (one app → bridge channel for entities and map).
**Wish**: each floor map as its own dashboard in HA (e.g. a wall tablet).

**Options**:
- **A – a "dashboard view" in the app + HA's sidebar**: a page per floor with only the map (no tabs), e.g. `#dash/Ground floor`. In HA you open it through the Bifrost sidebar entry. Easy, works today. Limit: HA has no stable address of an app page for a "Webpage" card (the Ingress address changes per session), so it does not fit into a normal dashboard.
- **B – a Lovelace card from the Bifrost Bridge** (recommended): the bridge brings a card `custom:bifrost-floor-card` (one per floor, option `floor:`). The card gets the map and the live dots through HA's own WebSocket (logged-in user, no extra port, no token). It works in every dashboard, on the wall tablet and in the HA app. Needs: the bridge serves the card's script, and the app sends map + live dots to the bridge (with 0.26, which also moves the entities to the bridge).
- **C – an open port of the app**: a page per floor on a port of the add-on. Not proposed: it would bypass HA's login.

**Open questions**:
1. Option B (card in any dashboard) or A (one page per floor through the sidebar)?
2. Read only, or may the card open details (as the list)?
3. Build B together with 0.26 (entities through the bridge), since both need the app → bridge channel?

### Version 0.25.4 · List of the devices on the live map (29.11., maintainer) – built in 0.25.4 (outliers judged from 3 devices in a room on)
**Why**: the live map shows Bluetooth devices and people, but there is no list. A small dot is hard to tap on a phone, and the details are hidden.

**Scope** (House → Live map, below the map, for the floor shown):
- One row per thing the map shows on this floor:
  - **people** (family, teal): name, device symbol, room;
  - **Bluetooth devices** (group colour, symbol from `bleicons.py`): name (short or full, as the map switch), room.
- Grouped by **room**, rooms in map order; then "on this floor, no room"; hidden devices are not listed.
- Each row shows:
  - symbol and name;
  - room and *why this room* (`room_why`, e.g. "in Kitchen for 4 min · 12 fixes");
  - accuracy ±m and method (fingerprint / centre);
  - strongest gateway with its RSSI, and how many gateways hear it;
  - last heard (s/min ago);
  - for a person: the device that locates them (IRK phone).
- Tap a row → the map highlights that dot (pulse). Tap a dot → the row opens.
- A count in the title: "8 devices on this floor"; a filter chip row: All · People · Fixed · Changing.
- Folded by default on a phone? Open by default, as the device list in the editor.

- **Room from HA** (maintainer, 29.11.): a Bluetooth device that HA knows (device registry, `bluetooth`/`mac` connection) often has an HA area. Today Bifrost takes only its name from HA (`blehub.set_ha_names`), not its area.
  - Store the HA area as well and show it in the row: "Room (HA): Kitchen".
  - A fixed device with an HA area is placed in that room: the row and the map use the HA room, not the measured one. The measured room shows as a check.
  - If both differ for longer than 10 min, the row shows "measured in Living, HA says Kitchen" (orange). For a fixed device this means: the locating or a gateway place is off.
  - Check value: per floor, how many fixed HA devices are measured in their HA room (e.g. "7 of 9 right"). Shown above the list.
  - Not used as an exact calibration point: HA knows the room, not the spot.
- **Fixed HA devices as a room reference ("room fingerprint")** (maintainer, 29.11.):
  - A fixed device in a known HA room sends all day. The gateways measure it all day. That gives, per room, what the gateways "see" in this room – a room fingerprint, without walking around.
  - Per room: the median RSSI per gateway over the last 7 days, from all fixed HA devices in that room.
  - **Use 1 – room for moving devices**: the room whose fingerprint is nearest to a phone's values is a second opinion next to the position. If both agree, the room is sure; if not, the row says so. Manual calibration points still win for the exact spot.
  - **Use 2 – drift check**: if a room fingerprint changes a lot within a day (a gateway moved, firmware, a new cupboard), Bifrost shows a hint at that gateway.
  - **Use 3 – gateway offsets, weak**: with the room centre as a rough place (error = room size), the gateway offsets get more data. Weight far below manual points.
  - **Only good references count**: fixed address, heard by ≥ 2 gateways, in its HA room for ≥ 1 day. A device whose values differ strongly from the other devices in the same room is left out automatically (metal fridge, TV behind a wall, wrong HA area). It shows "not used as a reference" with the reason.
  - A switch per device: "use as a reference" (on by default for fixed HA devices with an area).
  - Rooms without a fixed device get no fingerprint – manual calibration points are still needed there.
- **Place fixed devices on the map = living calibration points** (maintainer, 29.11.):
  - Today the plan editor already has a "Bluetooth" tab with fixed devices to place (kind `ble`). Placing one only draws a symbol; locating does not use it. The empty text still says "comes with the next stage".
  - New: a placed fixed device is a **calibration point at its exact spot**. Bifrost stores its gateway values like a manual point, but keeps them fresh: one point per device, the median of the last 6 hours, renewed every 15 min.
  - It counts in the fingerprint and in the gateway offsets like a manual point. Only devices that pass the reference checks above count (fixed address, ≥ 2 gateways, no outlier).
  - Check per device: the measured position next to the placed one, e.g. "measured 1.8 m away". Above the list: "placed devices: median error 1.2 m".
  - A device moved in real life: the error grows suddenly → Bifrost asks "was the device moved?" (move it on the map, or stop using it as a reference).
  - Order of trust: manual points and placed devices (exact spot) > HA room only (room fingerprint) > centre calculation.
  - The editor's Bluetooth tab lists fixed devices with their HA name and HA room first, sorted by room; a device with an HA area suggests that room when placing.
  - A moving device (phone, watch, tag) keeps the measured room; its HA area (often the owner's room) does not count.

**Limits**: only what the map shows (devices with a position on this floor), plus fixed HA devices in their HA room. Devices without a position stay in House → Bluetooth.

**Decided (29.11., maintainer)**:
1. Grouped by room.
2. The placed sensors (doors, windows, motion) of this floor are listed too, with their state, e.g. "open for 3 min".

**Tests**: placed fixed device = living calibration point (median 6 h, renewed); measured-vs-placed error; "moved?" question on a jump; room fingerprint from fixed HA devices (median, 7 days); outlier device left out with a reason; nearest-room second opinion; drift hint; weak weight in the offsets; rows match the dots of the floor; grouping by room; hidden devices left out; tap row ↔ dot; HA area stored and used for fixed devices only; "measured elsewhere" after 10 min; check value; texts DE/EN; 390 px without overflow.

### Version 0.25.3 · Gateways at the same place count as one place (29.11., maintainer) – built in 0.25.3
**Why**: two Shellys in the same box took 2 of the 3 places of the centre calculation. A third direction was lost, the dot moved towards that box, and the shown accuracy was too good.

**Change**:
- Placed gateways on the same floor at most 0.5 m apart form a group.
- Locating: a group counts as one place. Its value is the mean of its members' values (after the gateway offset). If one member hears nothing, the other one counts alone.
- The centre calculation takes the 3 strongest *places*; the accuracy depends on the number of places.
- The fingerprint (calibration points) also counts each place once: both the live values and the stored points are merged the same way.
- UI: the gateway list says "same place as …"; on the map a gateway in a group shows "2×".
- Old calibration points stay valid; positions can move a little.

**Tests**: grouping (≤ 0.5 m, same floor only); mean value; one member silent; centre with 2 + 1 + 1 gateways uses 3 places; fingerprint merges both sides; the list shows the partner.

### Version 0.25.2 · Gateways: one entry per real receiver, with the HA name (29.11., maintainer) – built in 0.25.2 (MAC rank +2, +0, +1; renames rescan)
**Today (found in the code)**:
- `housemap.scanner_candidates` takes every device by Shelly/ESPHome, also sub-devices (`via_device_id`, e.g. the 3 phases of a Pro 3EM) and devices without a MAC.
- `service._placeable` adds every Bluetooth source that no candidate matches as an extra `ble:` entry. A receiver that only the MAC check misses shows twice.
- `mac_match` allows Bluetooth MAC = MAC +0 … +3.
- The gateway list in House → Bluetooth shows the name the receiver reports, not the HA device name.
- "{n} gateways not placed yet" counts by entry ID: a gateway placed as `ble:…` still counts its `dev:…` twin as not placed.

**Change**:
- **Candidates**: only devices with their own `mac` or `bluetooth` connection and without `via_device_id`.
- **Match receiver → HA device**:
  1. a device ID in the scanner details, if HA gives one (the bridge sends it when the scanner object has one);
  2. else the MAC: Bluetooth MAC = Wi-Fi MAC +2 (ESP32 Shellys), also +0 and +1.
  - A matched receiver is never offered again as its own entry.
- **Names**: always the HA device name (`name_by_user`, else `name`) and the HA area. The receiver's own name only when no HA device matches.
- **Not placed yet**: a gateway placed under either ID (`dev:` or `ble:`) counts as placed and is not listed again.
- Old maps keep working: a placed `ble:` gateway that now matches an HA device stays where it is.

**Open question**:
1. Does HA give the device ID of a scanner? If not, only the MAC rule is used (no harm).

**Tests** (example addresses only):
- Pro 3EM with 3 phases (`via_device_id`) → 1 gateway;
- Shelly + its Bluetooth source (MAC +2) → 1 gateway with the HA name and area;
- unknown receiver → its own entry with the reported name;
- a gateway placed as `ble:` → not in "not placed yet";
- MAC +3 → no longer a match.

### Version 0.26.1 · Structural audit with the real house (30.11., local session with the HA and Loxone MCPs, read only) – high points built in 0.26.2; medium and low points built in 0.31.0 except M9, M12 and L7 (see "Version 0.31")
Installed: 0.25.4 (repo 0.26.0). Findings checked against the real data; names here are examples.

**High**
1. **Learning stops every night**: all-day calendar entries are dates without a time zone → `TypeError: can't compare offset-naive and offset-aware datetimes` in `calwords.py` (69–77, 87). Everything after it (routines, timing) is not learned. → All-day dates get the local zone; calendar learning in its own try.
   - Checked again on 30.11. after the update to 0.26.0: the error is still there. It comes at every learning run (about every 6 h), also directly after the start at 15:31.
   - Stack: `service.py` 676 `learn_job` → `brain.py` 498 `learn` → `calwords.py` 134 `learn` → 87 `_state_share`.
   - The error stops all of `brain.learn` after line 498: routines, timing, Setup suggestions (`_suggest`) and the inbox expiry (`inbox.expire`).
   - Test: a household with one all-day entry (`{"date": …}`) and timezone-aware decisions → learning finishes, routines and timing are stored.
2. **Sleep never detected in this house**: floor-wide presence groups ("presence ground floor/upper floor", 10 min run-on) count as indoor motion; at night they were on for 3.2 h and 1.9 h, so 30 min quiet never happens. → A new kind "floor presence group" (not motion for sleep/quiet); detected by name/area pattern and by long on-times; the owner can change it.
3. **Per-person sleep switches** ("child X sleeps") count as the sleep mode of the whole house (Bifrost said asleep 9 s after "children sleep" while adults were awake). → A sleep switch with a person in its name, or assigned to a person, is a hint for that person only; the house sleeps only via a house night mode or all people.
4. **Night mode switch was on 23:00–04:42 but did not give asleep** – probably set to another category in Setup (to check in the UI). → Show it in the Signals list ("Sleep mode – counts for the whole house").
5. **`binary_sensor.bifrost_empty_confirmed` exists as `…_2` in HA**: the old REST state is removed only after the MQTT discovery (`outlet.py` 102–116); with MQTT down, REST writes the id without `_2` (153–155, 168–170). → Remove old states before discovery; no REST fallback for MQTT entities (or use the registry id).
6. **Echo guard misses `sensor.bifrost_alarm_recommendation` and `home_status`** (`outlet.py` 144) – the loop comes as soon as Loxone uses them. → Record them too.
7. **A pattern slug may be `empty_confirmed`/`house_empty`** and overwrite a safety entity (`house.py` 192–206). → Reserve fixed names (also `zone_*`, `person_*`).
8. **Bridge stream can go silent**: after a reload of the integration the timer stops but the WebSocket stays open; the app shows 0 devices and still "connected" (`bifrost_bridge/__init__.py` 54–67, `ha_client.py` 231–249). → Unsubscribe on unload; app reconnects after N s without data.

**Medium**
- Two person sensors per person from two code paths (`svc_publish.py` 179–185, 218–230) → one path.
- Sleep words in three places with three rules (engine, brain, classifier) → one rule (`KW_SLEEP`).
- Sleep window learned from Bifrost's own "asleep" decisions – a feedback loop since 0.26 (`brain.py` 472/485 → 258) → learn it from hindsight/sensors.
- Scorecard counts "wrong empty" without the tolerance hindsight uses (`scorecard.py` vs `hindsight.wrong_empty`) → one rule.
- Bluetooth: raw home/not_home edges of BLE trackers still reach learning, also for foreign trackers (`service.py` ~1380–1416) → filter; `unavailable` distance counts as "seen" (`blefresh.py` 138–147) → ignore; a new far tracker (≥ 20 m) is "unclear" at once, not proof; `Device.irk` is never set, so bridge "last seen" never works for IRK phones → map via the IRK addresses.
- Location flickers between rooms and mixes floors and rooms (586 changes in 21 h) → more damping; floor and room as two values; nameless devices fall back to "Bluetooth" after an update (`bluetooth.py` 323–325).
- Alarm: "shell" ignores the ground-floor-only rule and the release gate; shadow mode only changes a text (`alarm.py`, `svc_publish.py`) → bind "shell" to the gate, filter ground floor, make shadow mode act.
- `suspicious_entry_level` 0/1 is bypassed by Bluetooth (`svc_publish.py` 140).
- `publish_entities=false` does not stop zones, location and window entry.
- House state "unknown" vs "unclear" (HA reads "unknown" as no value; 8 h in 48 h) → publish "unclear".

**Low**
- `expected_return` sends "unknown" to a timestamp sensor (2 790 HA warnings) → None.
- Data rate rx/tx sensors flood "new sensors" every 5 min → network traffic of infrastructure "not relevant", others quietly suggested.
- Same room twice (a template mirroring a Loxone sensor) → duplicate detection hint.
- `people_home` lists one person three times (phone, IRK tracker, person) → per person.
- Tesla: catalogue "Bluetooth" vs classifier "vehicle" → one rule.
- Duplicates (state labels, time parsers, WebSocket login, default sleep window), unused code (store functions, `guard.suspicion_active`, `calwords.active_words`, 4 API routes, old v0.1 UI block, 5 JS functions), missing UI texts (`saved`, `nav_menu`), English state words in "Still … must hold …".
- Option `bluetooth` read but not in `config.yaml`. HACS shows a commit, not a version → GitHub releases with tags.
- Tests on Windows: `time.tzset` missing → skip that fixture on Windows.

**Proposed order**: 1 → 2/3/4 (sleep) → 5/6/7 (before Loxone reads Bifrost) → 8 → medium → low. Every fix with a test; a golden night with floor presence groups.

### Version 0.36 (2.12., maintainer wishes) · Corner sofa, pergola, pool values – "mach es" 2.12., built in 0.36.0 (roof = one cover, tilt when reported; closed side blinds darken a little)
1. **Corner sofa (L shape), like the stairs round a corner:** furniture kind `sofa_corner`. It fills its rectangle as an L: the long side along one wall, the short side along the next. Buttons "turn" (corner in one of 4 corners) and "mirror". Seat depth 0.9 m by default; field "depth" (0.6–1.2 m). Drawn as an L in the app map; in 3D as an L block (seat 0.45 m, back 0.8 m) in the dashboard card.
2. **Pergola** (new furniture kind `pergola`, for outside areas): a frame with 4 posts and a roof of louvres.
   - **Roof:** link a cover entity (louvred roof, e.g. a Somfy or Loxone "Lamellendach"). The card shows the louvres open or closed by its position (and tilt, when the cover has `current_tilt_position`); rain on a closed roof stays outside.
   - **Sides:** a blind per side – top, right, bottom, left – each with its own cover entity (or none). The card draws each side blind down to its position, like the window blinds.
   - Height 2.5 m by default (field 2–4 m). In the app map: the frame dashed, the louvres as lines, the sides that have a blind marked.
   - The popup shows roof and each side with its position; a tap on a side opens its cover.
3. **Pool and jacuzzi with more values** (maintainer): besides the pump (`link`) up to 6 extra entities per pool or jacuzzi – e.g. the cover (open / closed: the card draws the cover over the water and a lock symbol), redox (mV), pH, water temperature, chlorine, the heat pump. The card shows them on the water as a small value line (like under a room name: "28.4° · pH 7.2 · 720 mV"), coloured when outside a range the owner sets (redox below 650 mV orange); the popup lists all. Bifrost guesses the kind from the unit and device class (°C, mV, pH, cover); the owner can rename the label.
4. **Model and checks:** `furniture` gets `depth` (corner sofa), `turn` and `mirror`, and for a pergola `roof` (cover id) and `sides` {top, right, bottom, left: cover id}; validated in the app and the bridge like `link`.
5. **Limits:** drawing only – Bifrost does not use the pergola or pool values for presence. A pergola without covers is just a frame.
6. **Open questions:** Is the roof one cover with tilt, or two (open/close and tilt)? Should a closed side blind darken the area under the pergola in the card, like blinds darken a room?
7. **Tests:** validation (kinds, ids, sides, pool values), card payload, the card draws the L and the pergola in flat and 3D, light and dark, 390 px.

### Idea (2.12., maintainer question) · Light and dark by the sun
Today the app and the dashboard card take light or dark from Home Assistant (card option `color: auto | light | dark`). The sun (`sun.sun`) only darkens the outside at dusk and at night and lets lit windows glow – in both modes.
Proposal: a new choice "by the sun" for the card and the app map – light while the sun is up, dark from sunset; at dusk a soft change. Open question: also the whole app, or only the maps? Waits for "mach es".

### Version 0.35 · Windows like doors, wardrobes, 3D stairs round a corner, colours of the map, one scale for all floors (2.12., maintainer wishes) – "mach es" 2.12., built in 0.35.0
1. **How a window opens** (like doors): sliding, swing (side and direction like a door), tilt only, tilt and turn – with the direction. Also for double doors and wider openings: width per window (exists) plus the opening type.
2. **Windows without a sensor** that are always closed but have a blind: a window mark without an entity, only with its cover – it shows the blind position and never counts as "open". Check in the card why two windows that lie on one line in the plan sit at different heights in 3D (blind drawn lower, or the mark snapped to another wall). **Found (0.35):** the card drew the blind band up to 0.95 and its symbol 1.35 above the floor, so a window with a blind looked higher than one without. Now the blind stays inside the window frame (top 0.92) and the symbol is gone.
3. **Furniture:** wardrobe exists as "Schrank" (kitchen row, wardrobe …); add tall and low cupboards (sideboard, shelf, built-in cupboard) with their real heights.
4. **Stairs in 3D and round a corner:** a stair is a list of straight runs (each with its own length and direction) joined by landings or winders; drawn as steps in 3D in the card and in the editor's 3D preview, and it still connects two floors for locating.
5. **Colours of the map** (Setup → House map): walls, floors, doors, windows, outside areas, furniture, stairs, lamps glow, motion, people – each with a colour picker (neon palette as presets, a reset button), light and dark separately; used by the app map and the dashboard card.
6. **Same scale on every floor:** today each floor is fitted into the card, so a floor with a big garden (EG) looks coarse and a small one (UG) fine. Option "same scale on all floors" (default on) – the zoom then shows every floor at the same metres per pixel.
7. **Lamps:** they can be chosen since 0.28 – place a light from "Not placed yet", select it, then choose ceiling / pendant / floor / spot / bedside in the right pane. Check that this is easy to find in the new right pane (0.34) and show the lamp type also in the dashboard card's popup.
9. **Room values in the card** (maintainer: the value plate "22.2° · 86 %" is not nice): the temperature and the kW use go **under the room name** – flat and in 3D (on the wall with the name), in today's colours (temperature by its value, kW in yellow); no plate in the middle of the room. The light level ("86 %") goes **under its lamp**, small, only while the lamp is on.
10. **Zoom in the plan editor** (maintainer: "I want to zoom"): today − / % / + buttons, Ctrl + mouse wheel and two fingers. Add: the mouse wheel alone zooms (a switch "wheel scrolls the page" for those who want the old way), the zoom goes towards the mouse pointer or the middle of the fingers, up to 8× (today 4×), and a "fit to window" button that also works in full screen.
11. **Lamps missing in "Not placed yet"** (maintainer: none in the cellar, 3 of 4 floor lamps on the ground floor, far too few lamps): the list shows a light only when its HA area belongs to this floor (`peTodo`). Lights without an HA area (often Loxone lights through PyLoxone), lights in an area of another floor and lights placed on another map never appear. Fix: a group "Without an area" on every floor (all lights without an area), a switch "Show lights of every floor", and the reason per hidden light ("placed on <floor>", "hidden", "area on <floor>"); the search finds every light of the house.
12. **Media and other devices on the map** (maintainer: "where are the Alexas – I want to choose where they are"): today "Not placed yet" offers only motion, door/window, access sensors and lights. Add every `media_player.*` (Alexa / Echo, TV, speaker, Sonos …) with its symbol (speaker, TV, Alexa ring) and its state on the live map (playing = glowing note like in the card), plus climate (thermostats), covers without a window and switches / plugs as optional groups. All of them can be placed whether or not Bifrost uses them as a signal, with the same "Without an area" group as for lights (item 11).
13. **No Bluetooth groups in the card** (maintainer: "the grouping looks bad – why?"): today the card merges Bluetooth devices that lie close together into a violet disc with a number and "6 devices" (made against a pile of discs, mostly foreign or unknown devices). New: no group disc. People (teal) and named devices show as their own small symbol; unknown devices are hidden on the map by default (switch "show unknown devices": small white dots without text); a room only gets a small chip "Bluetooth 6" in its value line under the room name (item 9) when it has many devices; tap shows the list.
14. **Only placed devices and moving devices on the maps** (maintainer rule): fixed devices (Alexas, gateways, TVs, sensors …) appear only where the owner placed them by hand. Located Bluetooth devices appear only when they move through the house: phones and watches of people (IRK / person), tags and beacons, and devices Bifrost has seen in more than one room. Everything else that is not placed – fixed addresses, house devices, unknown devices that never move – is not drawn on the app map nor in the card (still listed in House → Bluetooth). Real case: five devices drawn on the only placed gateway of the upper floor – they were fixed devices located "at the nearest gateway".
15. **No blind symbol on every window** (maintainer): the card draws a violet blind disc at each window with a cover – not needed, the blind itself is drawn in the window. New: no symbol for blinds; a window gets a symbol only when something needs attention – open or tilted (as today, the red window disc), or a window left open while away. The blind position stays visible in the window and in the popup.
16. **Every lamp has its own glow, like in real life** (maintainer): in 3D a floor lamp stands (pole and shade at about 1.6 m) and lights the floor around it and the nearby walls; a pendant hangs from the ceiling and lights the table below; a ceiling lamp lights the room from above; a spot gives a small cone; a bedside lamp a small warm pool; LED strips light their wall or floor. The glow takes the lamp's real colour and brightness and is cut at walls (open walls and doors let it through, weaker). Per lamp in the editor's right pane: **glow size** (radius 0.5–8 m, default by lamp type) and **glow strength** (10–200 %, default 100 %) – stored on the placed lamp (`glow_r`, `glow_p`), validated in the app and the bridge, used by the app map and the dashboard card.
17. **Lay the floors on top of each other by hand – stairs need not line up** (maintainer: two different stairs between ground and upper floor): today "Suggest the position" puts stairs on stairs and warns when they do not line up. New: (a) the suggestion lines up the **outer walls** (house outline) by default; stairs only when the owner ticks "these stairs connect to the floor below"; (b) per stair "goes up / goes down / to which floor", so two separate stairs are fine and the warning only shows for a stair marked as connecting; (c) in the see-through view the whole upper floor can be **dragged with the mouse or a finger** over the floor below, with snapping of outer walls and corners, plus turn buttons and fine arrows; (d) a 3D check button shows both floors stacked while aligning. Locating uses the marked stairs for floor changes.
18. **"More" without doubles** (maintainer): the "More" sheet still lists zone, outside, stairs, hull, floor plan, open wall and delete – they are in the tool bar since 0.31. "More" keeps only what the bar does not have: size of the map, floor position, a new suggestion, versions.
19. **Forgotten from the map wishes of 1.12.:** (a) real wall height in 3D – the card uses `height_m` of each floor (0.32) instead of one fixed wall height; (b) a gateway that is not placed yet is shown in the editor's overview with "place it" (the spec of 0.32 asked for an active hint, most of all for a gateway outside); (c) door / window in the right pane: role (entrance or inside, from the learned entrances, changeable) and which side is outside.
8. **AWTRIX (answer, no code):** an AWTRIX clock (e.g. Ulanzi TC001) runs on its own over Wi-Fi with USB-C power and can stand on a table. Bifrost could send it a short status (home / away / asleep, a warning) through Home Assistant – an idea for later.

### Version 0.34 · House map: one symbol size on every screen, the right pane shows what is selected (2.12., maintainer spec) – built in 0.34.0 (plus: windows keep the depth of a 75 cm window; a motion sensor shows its coverage only when selected or with a switch)
**Found in the code (0.33.0):**
- Symbols are scaled with `--u = (W + 16) / px` (`hmSvg`). `px` is a guess, not the real width: `hmPx(cols)` = width of `#main` − 34, capped at 1600 px (one column) or 900 px. In the editor the map sits next to the side pane and is multiplied by the zoom, in full screen it is wider than `#main`. So the guess is too big or too small, and every zoom step makes the symbols bigger as well.
- `.hmgwn` ("3×") and a few labels have **no** `scale(var(--u))` – they grow with the map. On a small floor drawn 1 900 px wide, the 12-unit font becomes about 120 px: the "giant" numbers.
- `--u` is set once per render; `resize` only redraws the incident chains. After a window change or full screen the old value stays.
- Unknown Bluetooth devices at the same spot are drawn one on top of the other.
- The right pane always shows the tree and "Not placed yet" (the device list) above the details – also with the tool "Select".

**Part 1 – one symbol size (about 24 px on the screen)**
- After each render and on `resize`, full screen on/off and every zoom step: `--u = viewBox width / rendered width in px` from `getBoundingClientRect()` of each `.hmsvg` (live, editor, full screen, signal). The guess `px` stays only for the first paint.
- Every symbol, name, number ("3×"), door/window label and handle uses `scale(var(--u))` (or a stroke/size in `calc(… * var(--u))`); missing ones are fixed (`.hmgwn`, the door labels, the measure line, the stair arrows).
- Unknown Bluetooth devices closer than 0.6 m: one disc with a number.
- `tools/gui_check.py` measures `.hmic` on the screen and reports an error above 32 px (also at 1 920 and 2 560 px width).

**Part 2 – the right pane follows the tool and the selection**
- *Place device:* the device list as today.
- *Select, nothing selected:* "Tap something on the map" and an overview of the floor (rooms, doors, windows, devices, not placed yet).
- *Select, something selected:* the properties of this object – room rectangle (area, width, depth, x / y, transition, outside, delete); door / window (name, contact, width, role entrance / inside, side, turn, delete); stairs (size, up / down); device (name, entity, area, x / y; motion sensor: mount, angle, range; gateway: offset, calibration; Bluetooth: hide, "stays here"; "Data", "Remove from the map"); hull, outside area, zone, floor plan picture.
- *Draw room, stairs, door, window, hull, outside, zone, floor plan, delete:* the help and the fields of the tool only.
- Width, depth and x / y are fields: a change moves the object at once; dragging on the map updates the fields; undo / redo for both.
- A tap selects an object in every tool; only "Select" moves it.
- 390 px: the pane is a sheet from the bottom.

**Limits:** gateway offset and calibration only show the values (they are learned); "Data" opens the info strip of 0.29.
**Open questions:** none – the spec is clear.
**Tests:** `--u` from the real width (live, editor, full screen, after resize and zoom); `.hmic` 20–28 px at 390 / 1 280 / 1 920 / 2 560 px; one disc with a number; pane content per tool; a door width field changes the door; drag updates x / y; undo restores both; sheet at 390 px.

### Version 0.33 · Rate incidents and learn from them, "short way out", slow motion sensors, inside/outside from the map (2.12., maintainer spec) – built in 0.33.0 ("mach es" 2.12.; pet sensors count only together with a light switched by hand; "briefly outside" is "home" with a reason; push buttons only on the window alarm; HA action = the event `bifrost_rate_incident`; a phone that goes out and back is not used yet)
**Real case (anonymised):** at night a person walks through the house, switches on the kitchen light, goes out through the terrace window, smokes 10 min and comes back through the same window. 00:42 Bifrost switches home → asleep ("no motion inside for 30 min", the last motion was 4 min ago). At 00:49 the window rule raises an "unexplained" incident (score 70). The incident cannot be rated.

**Part 0 – "asleep" while someone is awake (most important). Found in the code:**
- "asleep" comes from `brain._derive_sleep`: asleep ≥ 70 % from `_sleep_likely` (0.85 when `motion_last` is older than 30 min). The reason text is fixed, it does not say which motion counted.
- `motion_last` changes only on an "on" edge of category `motion` that is not on the side "outside" **and not** a pet sensor (pets set and the sensor not ticked "pets do not reach") **and not** a floor group. Possible causes of the real case, to check on the real data in the laptop session: (1) the living-room sensor counts as "pets reach it" → its motion never wakes the house; (2) it is marked as a floor group; (3) `motion_last` lives only in memory – after an app restart (update) it is empty and counts as "quiet for 30 min" at once; (4) switching entities to "ignored" at 00:24 starts a new scan – `motion_last` is not recomputed, but signals that were removed no longer feed it.
- *Fix:*
  - `motion_last` is restored from the stored events at the start (last inside motion of the last 2 h), never "empty = quiet".
  - "Awake" hints block "asleep": inside motion in the last 30 min (pet sensors count when 2 different sensors fire within 5 min, or when a light was switched by hand), a light or device switched on **by a person** that is still on, a door or window that is open, a person who went out from inside and has not come back.
  - The reason names the last motion: "Night time, last motion inside 00:12 (Hall)".
  - A person who went out from inside = "home – somebody briefly outside" (attribute `outside_since`), never "asleep".
- *Test:* exactly the real order in the demo house → no "asleep", no incident.

**Part 1 – rate incidents (the safety net).**
- Buttons on every incident card (Safety → Incidents): "It was me / one of us" (person optional), "Visitor", "Pet / disturbance", "Don't know", "Really suspicious". Optional name, e.g. "Smoking break". The same choices as push actions and as HA action `bifrost.rate_incident`. API `POST /api/incidents/rate` (header, size limit, allowed values).
- The rating is a learning label like an inbox answer: hindsight (somebody was home), evidence, patterns, person timing. "Me / visitor / pet" = false alarm, "really suspicious" = hit. The guard gets quieter when the false-alarm rate rises, and says so.
- Pattern of a named incident: the opening, the order of steps, the time window, the sensors. The same pattern again shows "looks like 'Smoking break' (3× confirmed)" and lowers the score. After 3 confirmations Bifrost **proposes** a narrow known exception (this opening + a way out from inside before + night time), visible and deletable under "Known exceptions". Never "ignore this sensor".
- Safety: an exception never clears an alarm without a way out from inside before. A burglar cannot "teach" Bifrost.
- List: rated incidents show as "explained" with their label, filterable; the rating can be changed later.

**Part 2 – "short way out".** An entry (window rule, suspicious entry) is "explained" (info, no alarm) when within 30 min (setting) somebody went out through the **same** opening from inside (motion inside → opening → motion outside or outside sensor on → closed) and nobody else arrived in between (no other door, no new phone). Stronger with a known phone that went out and came back. The incident shows "Way out at 00:39 through the same window". At night still a quiet info. Settings: on/off, time window.

**Part 3 – slow motion sensors.** Per motion sensor the typical "on" time is learned (median and 90th percentile). An outside sensor that is already on when a door or window opens counts as approach too (weight by how long it is on). The sensor doctor says "stuck?" only when it stays on far longer than learned (> 3 × p90 and > 30 min).

**Part 4 – old source outages:** built in 0.32.0.

**Part 5 – inside, outside, transition: the map is the truth.**
- Three sides: inside · outside · transition (garage, porch, conservatory, covered seat).
- Order of sources: (1) hull of the sensor's **own** floor on the map (inside the hull = inside; a room with `outside: true` is always outside, also above an inside room of the floor below; a room can be marked "transition"); (2) the HA floor for outside (name Outside/Aussen/Garten or icon `mdi:tree`); (3) HA area label `inside` / `outside` / `transition`; (4) the area name (garden, terrace, driveway, pool → outside; garage → transition) as a proposal; (5) learned behaviour.
- A sensor without a place inherits "inside" when all placed sensors of its area are inside. Learned behaviour never overrides the map; a contradiction makes a question. "unknown" only when nothing says anything.
- All rules use this side; transition counts as approach, never as "somebody is inside".
- UI: the side with its source at every sensor; rooms can be marked "transition" on the map (own colour); Setup overrides the side per area.

**Open questions:** (a) "somebody briefly outside" as an own state, or "home" with an attribute? Proposal: "home" with attribute and reason (no new state for automations). (b) Push action for rating: only for "unexplained" incidents? Proposal: yes. (c) Version: 0.33.0 after 0.32.1.
**Tests:** the acceptance list of the spec (real order, smoking break with a slow outside sensor, burglary without a way out despite an exception, rating → false-alarm rate and exception proposal after 3, stuck vs. slow sensor, hull inside/outside, upper-floor terrace outside, garage transition, learned contradiction → question).

### Old source outages found afterwards (2.12., maintainer report: 105 "doctor_gaps" after 0.31.0; "direkt machen und push") – built in 0.32.0
- *Problem:* outages are stored only since 0.28.1. Loxone and HA restarts from before still counted as gaps of each sensor.
- *Built:* at the start (the first learning run) and in every learning run, Bifrost rebuilds outages from the stored gap events with the live rule (≥ 5 entities of one integration, or half of them, within 10 s; the owner's outage settings apply). An outage ends when its last entity is back (at most 60 min). Rebuilt outages are marked "reconstructed", never stored twice, and kept 60 days (the learning window). The sensor doctor and every other user of `in_outage()` use them.
- *Setup → Outages:* a line "N outages found afterwards (reconstructed, from …)" and "of them reconstructed" per source.
- *Test:* demo house with 34 old restarts of one integration and one shaky sensor: afterwards no gap hint for the restarts, the shaky sensor keeps its hint.

### Version 0.32 · One 3D house, locating as a probability map (inside and garden), gateway minimap, showers (2.12., maintainer spec; "mach es" given with the spec) – built in 0.32.0 in one version (the method "automatic" uses the map unless the calibration points show it is worse; hot water sensors are picked in Setup → Signals; the minimap sits in House → Bluetooth)
**Found in the code (0.31):** `bluetooth.locate()` = fingerprint (`knn`) with calibration points, else a weighted centre of the 3 strongest gateways – always inside the gateway hull, so house corners and the garden are never right. `_filtered()` already has a jump gate, a 10 s median and an asymmetric filter. `gateway_offsets()` fits rssi = A − 10·n·log10(d). `RoomKeeper` calms room changes. Floors have `align` {turn, dx, dy}; the dashboard card turns around the centre of the room box (`trn`). **No floor height yet** – "real wall height" was chosen on 1.12. but not built.

**A · One house frame**
- New per floor: `elevation_m` (floor above the reference, default level × 2.8 m) and `height_m` (clear height, default 2.5 m), validated like `align`.
- `house3d.to_house(floor, x, y)` → (X, Y, Z) and `to_floor(X, Y, Z)` → (floor, x, y); same turn rule as the card (around the centre of the room box).
- `suggest_align`: tries the 4 turns and the shift that brings stairs (and then the hull) of a floor on top of the floor below; shows the deviation in metres. The owner confirms – nothing changes by itself.
- Editor (Size & align sheet): the floor below shines through, height fields, "Suggest" button, a warning when stairs do not line up.
- Motion sensors on the map get a coverage: mount (ceiling = circle, wall = cone with direction and angle), range (defaults: ceiling 4 m radius, wall 10 m, 100°). Cut at walls, open walls and doors let it reach the next room. Drawn half transparent in the editor; a warning for motion sensors that are not placed.
- 3D view: stacked floors in the house tab ("3D" switch, default 2D), turn in 90° steps, tap a floor = its 2D map.

**G + B + C · Locating as a probability map** (`gridloc.py`, stdlib only)
- Cells of 1 m (setting 0.5–2 m) in rooms and outside areas of every floor; outside areas up to 15 m around the house (setting). Distances cell ↔ gateway in 3D are computed once per map change.
- Expected RSSI = A − 10·n·log10(d3D) − ceiling loss × floors between − outer-wall loss (line crosses the hull). Start values by construction (setting "Construction: wood / solid": ceiling 4 / 12 dB, outer wall 6 / 12 dB); A and n from `gateway_offsets`. Robust Student-t likelihood.
- "Not heard" is information: a fresh gateway that does not hear the device lowers cells where it should hear it.
- Transmit offset per device learned by itself: the strongest values per gateway over days (upper percentile) compared with other devices at the same gateway; slow, clamped ±15 dB, "learned from N moments".
- A gateway that wins almost everywhere (USB stick at the server) is found and gets a damping proposal.
- Motion sensors as soft anchors for every device whose own signal fits (no exclusivity, several phones in one room all get it). Several sensors and several moving devices: the most likely assignment (Hungarian method); not clear = spread or dropped, never guessed. A child without a phone: the anchor helps only devices that fit, so no phone is pulled into that room. Only cells in the coverage count; without placement the room with a lower weight. Pet and noise settings apply.
- Time filter: forward filter on the grid (walk ≤ 2 m/s, floor change only on stair cells, inside ↔ outside only near doors).
- Result per device: floor with probability, room with probability, best cell, uncertainty radius, "on the stairs", reasons. Old fields stay; `RoomKeeper` (calmness) works on the result.
- Setting "Locating method: automatic / classic / probability map". Automatic takes the map only when its leave-one-out result over the calibration points is not worse (error_m and floor hits).
- Garden: the side of the house comes from which gateways hear the device; shown as a zone when the radius is large. People in the garden stay "home".

**D · Maps:** a glowing cloud per device on the live map (teal for people), the avatar on the best cell, a circle for the uncertainty; "↑ upper floor 70 %" at the edge; tap → "Why here?" (gateways, not heard by, last anchor, floor and room probabilities).

**E · Minimap (Setup → Bluetooth):** uncertainty per cell (expected error) per floor and the top 3 places for a new gateway (simulated), with the gain ("+35 % floor hits, −1.8 m error"). Candidates in rooms and at the outer wall, not right above or below an existing gateway. A short text what fits (a Shelly or an ESP32 as Bluetooth proxy).

**F · Hot water and showers** (`hotwater.py`): Setup → Signals picks "hot water out" and "return" temperature sensors and the bathroom humidity sensors come from the areas. Draw = fast rise at the outlet, longer than the learned circulation pulses; thermal disinfection (long high plateau, mostly at night, same time every week) is filtered. Draw ≥ 4 min and a humidity jump in a bathroom within ±10 min = "Shower in <bath>"; counts as strong "someone is home" and as a named step; hot water alone = "hot water used" (weaker). Settings: sensors, minimum minutes, time window.

**Limits:** no Bermuda or ESPresense needed; no HA Bayes sensor; Bifrost only reads. A small host: about 2 000 cells × 30 devices – above that the cell size grows by itself.
**Answers to the open questions:** floor height did not exist → built here. Start losses: wood 4 dB ceiling / 6 dB outer wall, solid 12 / 12 dB. Old calibration points keep their floor and x/y; they become 3D through the floor's height. Tests: frame and align, grid inside and garden, assignment of anchors, offset learning, showers.

### Version 0.31 · Everything still open from the map and editor lists, the rest of the audit (1.12., maintainer: "mach es alles jetzt") – built in 0.31.0
- *Editor*: all tools visible in four groups; eight handles per rectangle; guide lines when an edge lines up; context menu (right click, long press): copy, rotate, hide, delete; a draft in this browser for 7 days and a warning before the page closes; bigger room names; a 3D preview; the side pane folds away on a phone; drag the empty map to move it when zoomed.
- *Card*: furniture kinds pool, jacuzzi (link: pump switch) and parking space (link: car tracker or binary sensor); the water moves while the pump runs; the water temperature comes from a temperature sensor with pool / jacuzzi / whirlpool / spa in its id; the outer walls of the entrance floor glow at night while the alarm recommendation is "shell"; a visitor sign at the front door; "window open, heating on" and "light on, nobody there" (30 min); a switch button for lights in the popup.
- *Audit*: M1–M8, M10, M11, L1–L3, L5 built.
- *Answers (2.12.), built in 0.32.1:* M9 – keep filling every entity, also in shadow mode (no Loxone automation yet). M12 – "unclear" instead of "unknown", German and English in HA. L5 – `use_learning` removed. L7 – unused code deleted.
- *Open questions for the maintainer* (answered, see above):
  1. M9 – shadow mode: `sensor.bifrost_alarm_recommendation` still says "shell" in shadow mode. Should it say "off" while shadow mode is on? This changes what Loxone reads.
  2. M12 – `sensor.bifrost_home_status` shows "unknown", which Home Assistant reads as "no value". Should it say "unclear"? Automations that test "unknown" must change.
  3. L5 – the option `use_learning` is declared but never read. Remove it?
  4. L7 – unused functions and API routes (store trust/patterns/calendar stats, guard `suspicion_active`, calwords `active_words`, people `delete_irk`, sensorcheck `since_days`, `/api/correct/candidates`, `/api/layout/reset`, `/api/map/reset`, JS `calName`, `hmName`, `sigKind`, `trName`, `viewDev`). Delete them?

### Version 0.30 · Holiday mode: a visitor looks after the house, then the alarm is on again (1.12., maintainer) – built in 0.30.0 (10 min of quiet; the push names the visitor when an access code knows it)
**Facts (maintainer)**: "Haus im Tiefschlaf" (a Loxone switch) = holiday mode, always switched by hand. Some children have no phone – Bifrost must see "nobody home" from the house sensors (doors, motion, light …), never from phones alone.
**Goal (medium term)**: during holidays a person (neighbour, cleaner) looks after the house. When that person has left, the alarm system should be armed again.

**Proposal**
- *Holiday mode* = the mode switch "away / holiday" switched on by a person (today `mode_away`, already "a strong hint for empty").
- *While holiday mode is on*, every entry is a **visit** (no suspicious entry, no family): an access code (e.g. the cleaner's code) or the door names the visitor, if known.
- *End of the visit*: an exit door is used, then the house stays quiet (no motion, no manual use) for 10 min (setting) → "the visitor has left".
- Then `binary_sensor.bifrost_empty_confirmed` turns on again (with the release gate passed), and `sensor.bifrost_alarm_recommendation` says "armed". Loxone arms the alarm from it – Bifrost never arms or disarms anything itself.
- A push: "The visitor has left at 14:32 – the house is empty again." If the house is not quiet 60 min after the last door: a push "Visitor still in the house?" (no change).
- Safety: motion after the "left" moment (without a door) cancels it and raises a suspicious entry as today.
- Status and House: a visit shows as "Visit since 13:05".

**Open questions**: 10 min of quiet after the exit door – ok? Should the push name the visitor (from the access code) or only "a visitor"?

**Tests**: holiday on, door in, motion, door out, 10 min quiet → empty confirmed on, recommendation armed, one push; motion after "left" → back to visit and suspicious; no door out → no "left"; holiday off → normal rules.

### Version 0.28.1 · Gaps from "unavailable" and restarts of a source (1.12., maintainer spec, complete) – built in 0.28.1
**Context** (real data, anonymised): the Loxone Miniserver restarts on every save in Loxone Config. All its entities (lights, motion, sensors, access) are `unavailable` for 1–60 s at the same time and come back with their old value – about 20× in one evening. The same happens on HA restarts, integration reloads, Zigbee/Hue bridge restarts and WLAN drops of one device.
**Rule**: a sensor that is not available says nothing about presence. It is never activity, never "off", and it never makes Bifrost learn worse.
**Keep**: `preprocess.EdgeFilter` – unavailable/unknown is `KIND_GAP`, never "off"; the value after the gap is no edge.

**Checked in the code (1.12.)**
1. *Access / "last user" – bug confirmed.* `on_state_changed` → `_on_identity` for every state message of an identity entity or a lock. The old text that comes back after a gap ("Person A") counts as a new access; so does a message that only changes an attribute, and an `event` entity whose time stamp is restored. → Remember the value before the gap per entity (text: state; event: event time stamp; lock: unlock transition). Count only a real change.
2. *Sensor doctor – bug confirmed.* `blocks.py` (~l. 338–365, "gaps") counts every gap per sensor; `optimize.py` (l. 126) suggests switching it off.
3. *Numbers – no bug found.* `live.NumericEvents.feed` ignores "unavailable" and compares with the lowest value of its window; `normal.feed` ignores it too; a counter that comes back with the same value gives rate 0. → Tests that keep it so; a counter that restarts at 0 must give no negative rate.
6. *Learning and live view – found too:* gap edges go into `duplicates.feed` and into `live.note` (the live list shows "unavailable" as a line). Evidence ignores gaps (`evidence.py` l. 104).

**Concept**
4. *Source outage* (new module `outages.py`, pure logic):
   - Trigger: ≥ 5 entities of one integration, or ≥ 50 % of them (at least 2), go `unavailable`/`unknown` within 10 s → one outage of that source. Integration = the entity's platform (HA registry), e.g. `loxone`, `hue`, `zha`.
   - HA restart (whole stream lost) counts as an outage of source "Home Assistant".
   - Stored as event kind `source_out` with integration, start, end, duration, number of entities (one row at the end; an open outage is kept in memory).
   - During an outage: the decision is held (last state, certainty −10 points), no jump to "Unknown" because of low data health. After 10 min without return: normal data gap (as today).
   - Guard (Heimdall): an outage never leads to "house empty"; "empty confirmed" stays off while one is open (fail closed).
   - Data health: outages shown apart ("Loxone: 20 restarts today, together 4 min").
5. *Gaps of a single sensor* (only it drops): a hint for the sensor doctor from ≥ 5 gaps per day or ≥ 30 min per day, with the reason in the text ("12 drops today, 41 min in total"). Gaps inside a source outage never count.
6. *Learning*: gaps and the first value after a gap never reach evidence, hindsight, routines, patterns, duplicate detection (`duplicates.feed`) or the origin learner (timer detection). The live view never shows a gap or the return as activity.
7. *UI*: Setup → data health: list "Source outages (24 h / 7 days)" per integration (count, total time, longest, last). Sensor doctor hint: "Belongs to an outage of the source – not a sensor problem". Light, dark, 390 px, DE/EN.
8. *Settings with description* (Setup → advanced): minimum entities (5) and time window (10 s) for a source outage; longest hold of the decision (10 min).

**Limits**: a source with fewer than 2 entities in Bifrost can never be an outage (then the single-sensor rule applies). The time window uses the time stamps HA sends; a slow WebSocket after an HA restart is the "Home Assistant" outage.

**Decided (maintainer, 1.12.)**: certainty −10 points during an outage – yes. A long outage (> 10 min) of the access system sends a push – yes.

**Tests (demo household)**: Miniserver restart (30 entities gone 20 s, same value back) → one outage, no access, no edge, no "gaps", decision held; restart with a real change during the gap → the change counts once; access text back after the restart → no access; a real new user → access; one shaky sensor (6 drops in a day) → hint with reason; CO₂ through a gap → no jump, no "in use"; counter reset → no negative rate; outage > 10 min → data gap as today; "empty confirmed" stays off during an outage; live view shows no gap lines; duplicates and origin learner get no gap edges.

### Version 0.28.2 · Sensor check – does every sensor help, is it in the right category, does it do harm? (1.12., maintainer) – built in 0.28.1
**Wish**: one complete, internal check of all signals – beyond the single suggestions and problems of today: which sensors bring nothing, which are in the wrong category, which do something wrong.

**What exists**: `value.py` (verdict per signal: valuable / little / nothing / slow), `blocks.py` sensor doctor (dead, gaps …), `optimize.py` suggestions, `evidence.py` weights, `hindsight.py` labels (certainly empty / home / unclear), the origin learner (timers), the echo guard.

**Proposal** – new `sensorcheck.py` (pure logic), runs with the learning job (every 6 h), reads only, never changes a setting by itself:
1. *Benefit*: weight and verdict over the last 14 days. "Brings nothing" = no learned weight, never part of a pattern, never a proof → suggestion "switch off" (one tap, with undo).
2. *Wrong category* (behaviour does not fit the category):
   - "motion" on for more than half of the time → a presence group (counts for home, never for quiet nights);
   - "manual" (switch/light) that changes on the same minute every day → a timer, not a person;
   - "openings" with only a few openings a day and long open times → a window, not a door;
   - "motion" outside ("outdoor" in the name or an outside area) → never activity inside;
   - a numeric sensor without a normal (always the same value) → not useful.
3. *Does harm*: active while hindsight says "certainly empty" (≥ 3 times in 14 days) → it can block "empty" (pets, rats, automations, a neighbour's device) → suggestion "mark as noise / pets / automation", with the times it fired; a sensor that follows Bifrost's own entities (echo) → never learned; a source that drops often (0.28.1) → reported once per source, not per sensor.
4. *Result*: Setup → "Sensor check": a short summary ("41 good · 6 little use · 3 wrong category · 2 do harm"), then one row per finding with the reason in numbers ("on 61 % of the time", "fired 4× while the house was empty: Mon 02:13 …") and one button for the suggestion. Sorted: harm first, then wrong category, then little use. Light, dark, 390 px, DE/EN.
5. Findings that the owner dismisses stay dismissed (until the behaviour changes clearly).

**Limits**: needs about 7 days of hindsight; before that it says "too few days" per sensor. It never switches a sensor off by itself.

**Tests**: a motion sensor that fires 3× while certainly empty → "does harm"; a presence group → "wrong category"; a timer light → "wrong category"; a sensor with no weight for 14 days → "brings nothing"; a good motion sensor → no finding; a dismissed finding stays hidden; too few days → no verdict.

### Version 0.29 · Map: more kinds of lights, objects with data, hide anything (1.12., maintainer) – built in 0.29.0 (data block per element: the existing info strip); the editor items followed in 0.31.0
**Wishes**
- Kinds of lights: LED strip at the ceiling and on the floor (exists), ceiling lamp, pendant, *spots – several points for one light circuit*, floor lamp, *bedside lamp*, *mirror cabinet with light* (and with an LED strip), *TV on a piece of furniture* that flickers while it plays.
- While building the map, always see the data of an element (entity, HA area, state, attributes, last change) and drag it in.
- Hide everything you do not use (not only lights), so it is never offered again.
- Everything freely placeable.

**Proposal**
- *Light kinds*: ceiling, pendant, spot group, floor lamp, bedside lamp, LED strip (ceiling / wall / floor). A *spot group* is one light with 1–20 points (like a strip, but drawn as single spots that glow together).
- *Furniture with a device*: mirror cabinet (+ light, optional LED strip along its edge), TV board (+ `media_player`: the screen on top flickers while playing, in the app and the card), bedside table (+ bedside lamp). The link is set in the details of the furniture ("Light: …", "TV: …").
- *Details pane*: for every element the data block – name, entity id, HA area, room on the map, state with unit, the important attributes (brightness, colour, position, media title), last change; for furniture the linked devices. Always visible while the element is selected.
- *Hide anything*: × on every chip in "Not placed yet" (today only lights) – hidden per floor, list "Hidden" with "Show".
- *Free placement*: devices, lamps, furniture move freely; doors and windows keep snapping to walls (magnet switch already exists).

**Open questions**: more furniture kinds (desk lamp, shelf, piano …)? Should a TV that plays count as activity on the map only, or also as a hint for Bifrost (it is already a signal)?

### Ideas · What the map still needs to be great (1.12., maintainer asked) – chosen: 1, 3, 4, 5, 6, 8 (and 9 from 0.29); not: 2 (energy flows), 7 (kiosk) – 1, 4, 9 built in 0.29.0; 3, 5, 6, 8 and 10 built in 0.31.0 (10 = a switch button for lights in the card popup only)
1. *Day and night*: the map follows the sun (sun entity); outside gets dark in the evening, the house glows from inside, lit windows throw a soft light outside.
2. *Energy flows*: PV on the roof, battery, pool, jacuzzi, the car in the garage – glowing lines show where the power goes right now, with kW.
3. *Outside lives*: pool and jacuzzi with water temperature, water moves while the pump runs; the car shows in the garage or the driveway when its tracker is home.
4. *Weather*: rain or snow outside, from the weather entity.
5. *Night*: while Bifrost says "asleep" a small moon on the beds, the house calm and dim, the shell of the ground floor as a protected outline.
6. *Doorbell*: a bell swings at the front door; a visitor symbol in the hall when somebody came in after the ring.
7. *Wall tablet (kiosk)*: floors change by themselves, full screen, dimmed at night, tiny shifts against burn-in.
8. *Warnings in the room*: "window open, heating on", "light on, nobody there for 30 min" – a small sign in the room.
9. *Data on tap* (planned in 0.29).
10. *Optional: switch a light with one tap* on the card – new (Bifrost never acts today); never for safety things.

### Review · Plan editor usability (1.12., maintainer asked) – 5, 6, 7 (furniture), 9 built in 0.29.0; 1, 2, 3, 4, 5 (pan), 7 (rooms, stairs, hull, zones), 8, 10, 11, 12, 13 built in 0.31.0. Lamps and LED strips cannot be copied: each one is a Home Assistant entity
Found while going through the 0.28 editor:
1. *Hidden tools*: size, alignment, plan picture, zones, hull, stairs and erase are behind "More". → All tools visible in four groups: Draw (room, outside, stairs, zone, hull) · Walls (door/window, open wall) · Furnish (devices, lamps, furniture) · Plan (picture, size, align).
2. *One resize handle only* (bottom right). → Handles on all corners and sides; drag an edge to move only that wall.
3. *No sizes while drawing*. → Live size on the rectangle ("4,50 × 3,00 m") and the wall lengths of the selected room.
4. *Snap guides*: lines that show when an edge lines up with another room (like a drawing program).
5. *Zoom with the mouse wheel / trackpad* (today only buttons and two fingers); drag the empty map to move it.
6. *Keyboard*: Delete, Ctrl+Z / Ctrl+Y, arrows to nudge, Ctrl+D duplicate, Esc ends the tool.
7. *Duplicate* furniture, lamps and rooms (Ctrl+D or the context menu).
8. *Context menu* on long press / right click: rotate, duplicate, details, delete.
9. *Search* in "Not placed yet" (many entities) and a filter per kind.
10. *Draft*: unsaved work stays when the page reloads; a warning before leaving with changes.
11. *Room names in the editor* too small → bigger, with the size of the room.
12. *Preview*: a button that shows the floor in the 3D style of the dashboard card while editing.
13. *Phone*: the context pane folds away, bigger handles for fingers.

### Ideas · More for the map (1.12.) – chosen: blinds darken their room (yes), real wall height in 3D (yes), smooth flight between floors (yes); not: roof, room page on tap
- Blinds darken their room by their position; the sun through windows on the floor (with idea 1).
- Real wall height in 3D and an optional roof (on/off).
- Tap a room: a small room page with its sensors and the last 24 h.
- Smooth flight between floors instead of a jump.

### Doorbell = a visitor may be there (1.12., maintainer) – built in 0.28.1 (explains the next entry for 2 min, push while away; map bell comes with the map ideas)
Today a doorbell is classified "Noise – a visitor, not the family" (`classifier.py` l. 381, 393) and Bifrost ignores it. Proposal: the ring is the event "Visitor at the door": no proof of family, but (a) a door opening within 2 min after a ring is "visitor came in" (house not empty, no "suspicious entry"), (b) while everybody is away: push "Somebody rang at the door" (setting, default on), (c) the map shows a bell at the front door for 2 min.

### Review of the real sensors (1.12., maintainer) – for the laptop session (read only)
Check every included signal: category, role, area, direction of doors, whether motion sensors are all included now, doorbell, identity/"last user" sensor, and whether first patterns (sequences) appear. Report findings only; nothing changes in HA.

### Version 0.28 · Plan editor like a configurator, lamps and LED strips, drag and drop (30.11., maintainer) – built in 0.28.0 with layout B, "Place all in their room" kept under "Device", LED strips in every card style, the 11 furniture kinds of the mockup
**Wishes**
1. Place lamps on the map – also LED strips on the ceiling, the wall or the floor. Lamps glow in their real colour and brightness (from HA, live).
2. Editor bug: the sheet of the selection opens at the bottom centre over the map. When a room is selected, its bottom-right corner cannot be resized – the sheet covers it.
3. A layout like Loxone Config: menu at the top (not at the top left), on the right a context pane and the details below it.
4. Bifrost places every device of an area by itself (0.27.2) – the map gets crowded at once. Instead: a list "Not placed yet" in the context pane; drag a device into a room.

**Proposals** (HTML mockup with example data: A three columns, B like Loxone Config – recommended, C focus)
- *Layout B*: menu bar (Map · Edit · View · Versions · Help) and the floor switch on top; tool bar below (Select, Room, Open wall, Lamp, LED strip, Door/window); right pane: context tree (rooms → their devices), "Not placed yet" with a count, details of the selection. Status bar: grid, zoom, selection.
- *Phone*: the right pane moves below the map. Nothing covers the map any more, so the resize handles stay free. The map pans so the selection stays visible.
- *No auto-placement*: devices of an area wait in "Not placed yet". A button "Place all in their room" stays for those who want it. Already placed devices stay where they are.
- *Drag and drop*: from the list into a room (mouse and touch). Dropped outside a room → back in the list. "Take off the map" puts a device back.
- *Lamps*: kinds ceiling lamp, pendant, floor lamp, spot (symbol only). *LED strip*: a line with 2…20 points along walls, height ceiling / wall / floor; drawn as a glowing line in the light's colour, in the app map and in all card styles (3D: at its height on the wall).
- Lights the owner does not want are "Not shown on the map" (fixes the "light on" question of 0.27.5 too).
- *Furniture* (maintainer, 30.11.): a tab "Furniture" next to "Devices" with the most important pieces – kitchen row, kitchen island, dining table, sofa, bed, wardrobe, desk, bathtub, shower, WC, wash basin. Drag into a room, drag to move, corner handle for the size, "Rotate 90°", "Remove". Drawn as soft teal shapes; the name shows only while editing furniture or when selected, so the map stays calm. 3D styles: low blocks (kitchen 0.9 m, island 0.9 m, table 0.75 m, bed 0.5 m, wardrobe 2 m). Never counts for any logic.
- *Open a wall* (maintainer: "hard today"): tool "Open wall", then tap the wall between two rooms – it opens (dashed); tap again to close. Only walls shared by two rooms react; they light up under the pointer. Doors and windows stay.

**Open questions**: which layout (A/B/C)? Should "Place all in their room" stay? LED strips also in the 2D styles (Aurora, Glas, Rückblick) or only in 3D? More furniture kinds?

**Review of the real maps** (maintainer: "no screenshots, look yourself"): this cloud session cannot reach HA. The laptop session (HA access) opens the dashboard and the app locally, compares each floor and style with this list and reports only findings – screenshots stay on the laptop, never in the repo.

**Tests**: no sheet over the map (390 px and desktop); drop in a room → placed with that room; drop outside → stays unplaced; old maps keep their devices; LED strip points saved and validated (server, bridge `card.accept` limits); lamp colour and brightness from HA; light, dark, 390 px.

### Version 0.27.5 · 3D card: room names, lights, room values (30.11., maintainer) – built in 0.28.0 (the room chip is the one value plate; names on the wall where they fit best, an inner wall when it is almost as good)
**Report**: in the 3D styles the room names sit on the outer walls; colours and sizes differ from room to room. A living/dining room shows "light on" although no lamp is on. Temperatures and the other room values do not sit well on the 3D model. "Go through my cards – much is still in the wrong place."

**Causes found in the code** (`custom_components/bifrost_bridge/frontend/bifrost-floor-card.js`, `roomNames`)
1. *Outer walls*: `wall()` takes the longest free wall piece whose outside faces the viewer – that is the front wall, often an outer wall. The far walls, whose inside you see, are never used.
2. *Colours*: wall names use the room colour (`c[r.col]`), floor names use the text colour for inside rooms and the room colour for outside rooms.
3. *Sizes*: every room gets its own size (`min(20 px, wall height × 0.62, wall length / text)`), so short names are big and long names small.
4. *"Light on"*: the card counts every `light.*` of the HA area (without entity category) as a lamp. One that is on is enough. Likely a light that is no lamp: a light controller (e.g. a Loxone mood "light controller" is `on` while any mood is active), a light group, or a status LED without category. To check on the real house (laptop session, read only).

**Proposal**
- Names on the *inside of the far walls* (the walls you look at). Prefer a wall shared with another room (inner wall) over an outer wall; doors and windows stay cut out. No far wall free → on the floor.
- *One colour* for all names (the text colour, faint glow in dark mode; neon only for the selected room).
- *One size per card*: the largest size at which most names fit. A name that does not fit gets two lines, then 85 % of the size; still too long → shown on tap only.
- *Lights*: count only lamps. Ignore light groups (attribute `entity_id`) and light controllers; the room info lists which light is on. In the app (Setup → map) the owner can exclude a light from the map.
- *Room values* (°C, %, kW): one small value plate per room at a fixed spot (inside corner near the far wall, at floor level), same size everywhere, never over a name or icon.

**Needed from the maintainer**: screenshots of each floor in every style (light and dark, phone) – kept local, never in the repo; and the list of lights in the living/dining area with their state (laptop session).

**Tests**: names only on far walls; one colour; same size for every name that fits; groups and controllers do not switch a room to "light on"; value plates do not overlap names or icons; light, dark, 390 px.

### Version 0.27.4 · The app loses the Bifrost Bridge and does not find it again (30.11., maintainer report) – built in 0.27.4 (maintainer: MQTT gone once the bridge carries the entities)
**Report**: after an HA restart the cards stay empty and Bluetooth is missing (data quality 97 → 53); the bridge itself is healthy (`bifrost_bridge/info` ok, 11 gateways). After a restart of the app only, the log shows only "MQTT broker found".

**Causes found in the code**
1. *Three separate bridge checks, each with its own slow wait* – Bluetooth (`svc_ble._ble_loop`), card (`svc_card._card_loop`) and entities (`service._entities_bridge_tick`). After one failed check the Bluetooth and the card loop wait a fixed 5 min (`bridge.CHECK_S`, `svc_card.CHECK_S`). During an HA start the bridge answers "unknown_command"/"not_loaded" for a while, which counts as "missing" → often 2 × 5 min dark, sometimes more.
2. *Silence in the log*: a successful connection writes no line, a failed check writes no line, card errors are only `LOG.debug`. So "the bridge is never tried" is what the log shows, not what happens – and a card error that repeats forever (e.g. `invalid_format`) is invisible.
3. *Silent stream after a reload of the integration*: `async_unload_entry` stops the timer of every subscription, but the WebSocket stays open (`custom_components/bifrost_bridge/__init__.py`). The app keeps "connected", gets pongs and no data – forever. (Audit 0.26.1 item 8.)
4. *Entities flip to MQTT*: when one write to the bridge fails, `Outlet._publish_bridge` sets `bridge_ready=False` and the same write goes out by MQTT Discovery at once. The bridge entities still exist in HA → MQTT creates `…_2` entities; back on the bridge they are removed again.

**Plan**
- *One bridge link* (new `svc_bridge.py`): checks `bifrost_bridge/info` at the start of the app and then runs one reconnect loop for Bluetooth, card and entities. Backoff 5, 10, 20, 40, 60 s – never more, never gives up. "unknown_command" or "not_loaded" in the first 10 min after an HA start = "HA is starting", not "missing".
- *After each connect*: subscribe again, publish map and live at once, send all entities again (full sync).
- *Idle guard*: no bridge message for 120 s while gateways exist → close and reconnect (covers item 3 also with an old bridge).
- *Bridge (integration)*: on unload, end every open subscription with an error (`unloaded`) so the app reconnects at once. Bridge version = app version.
- *Entities*: once the bridge carried them, they stay on the bridge. A failed write is kept and sent again after the reconnect; no MQTT for them any more. MQTT only when the bridge was never there (fresh install without bridge). entity_ids unchanged.
- *Visibility*: log lines "Bifrost Bridge connected (version, gateways)", "Bifrost Bridge lost: reason – reconnect in x s", "Card channel: error" (warning, once per new error). Status tab banner "Bridge not connected – maps and Bluetooth missing" (EN/DE).
- *Diagnostic entity* `binary_sensor.bifrost_bridge_connected`, owned by the bridge itself (on while the app holds its subscription) – it stays correct even when the app is gone. Proposal: no setting (diagnostic, always there).

**Tests**: start with bridge → connected, map published; start without bridge → MQTT fallback, banner; HA restart with "upgrade refused"/"not_loaded" for a few minutes → reconnects by itself within 60 s after HA is back; stream ends or stays silent → reconnect and new card_publish; bridge unload ends the subscription; bridge ↔ fallback → entity_ids unchanged, no MQTT writes after the switch.

**Open question**: drop MQTT completely when the bridge is installed (also no fallback during a long bridge outage)? Proposal: yes – the safety entities expire by themselves (`expire`), which is the safe side.

### Version 0.27.1 · Decisions on the open points (30.11., maintainer) – built in 0.27.1: 1–9; 10 (GitHub releases) needs a GitHub login for the release API – tags are pushed, the release text is the changelog entry
**Not built in 0.27.1**: "arriving" shown earlier from timing (only the information `arriving_soon` is built); removal of the MQTT code itself (next release, after the migration ran); the shell hold uses the learned sleep-window end as "morning".
**Decided**
1. **Windows (Q9): safety only.** Windows never count for home / away. A window that opens while the house is empty creates an incident (high). Bifrost switches nothing. Doors stay as they are.
2. **Shell at night (Q11): hold it.** A short motion at night (bathroom) does not change the recommendation. Only longer activity or the morning ends "shell". The recommendation is a safety entity (fail-safe, expiry – built in 0.26.2).
3. **Shell in the evening: no.** "Shell" only while Bifrost says "asleep".
4. **Mode "away" (Q10): a strong hint.** Switched by a person, it is a strong sign for "empty" (learned scale and rules). Motion after it makes Bifrost careful again. Never a proof.
5. **Door roles (Q5): the answer is a strong hint.** The owner's answer counts strongly, but much new data may change it again.
6. **Pattern entities (Q13):**
   - Every pattern entity gets a fixed id (`unique_id` from the pattern id, not from the name). Renaming in Bifrost or in HA keeps the same entity.
   - Switched off in Bifrost: the entity is removed from HA.
   - Renamed in HA: Bifrost reads the name from the HA registry and shows it.
7. **Timing (Q14): use it for "arriving soon".** Bifrost shows "probably home in 10 min" and may show "arriving" earlier. Never used for "empty".
8. **Option `use_learning` (Q12): remove it.** Bifrost always learns.
9. **Entities only through the Bifrost Bridge.** MQTT goes away (after one migration release). Entity ids stay the same. Without the bridge Bifrost shows a red suggestion "Bridge missing" and publishes nothing – fail closed.
10. **GitHub releases with every version**, so HACS and HA show the version number and the changes.

**Order (proposal)**: 1 + 2 (safety) → 6 + 9 (entities, one migration) → 4 + 5 → 7 → 8 → 10 with the next release.
**Numbers (open question 3 of 0.26.x, answered 30.11. from HA)**: UniFi updates `data_rate` very often – a laptop about every 3–4 s (515 values in 30 min), a speaker about every 8 s. The 2-min minimum for "in use" stays. The other 0.26.x points stay as built: phones and watches never count by data, the live switch stays off (the learned scale uses "in use" anyway since 0.26.2), sensitivity per kind.
**Tests**: window opens while empty → incident, no state change; bathroom at night keeps "shell"; mode "away" by a person → stronger "empty", motion after it → careful; door answer outweighed only by many new observations; pattern entity off → removed; renamed in HA → name in Bifrost; no bridge → red suggestion, no entities; ids unchanged after the migration.

### Version 0.26.2 · Full review: does Bifrost do what we decided? (30.11., code and live data) – built in 0.26.2 (core); still open: see "Not built yet" at the end of this section
**Built in 0.26.2**: B1–B3 · C1, C3 (pets in hindsight), C2 only partly (bedtimes from facts) · D1–D4, D6 (person-switched modes), D7 (back-off, bad event) · E1, E3, E5 · F1, F2, F3 (door roles not yet), F4 (people without a device as a guard change; person source never home, timer mode, floor group, stuck motion, pets everywhere, no entrance, no pet-free signal, data health), F5 (red / improve) · G1–G4 (bedtimes), G2 with "almost" candidates · H1, H2, H3, H5, H6, H8 (echo record) · I1, I2, I4, I5 · 0.26.1 #1, #2 (floor group: no night wake-up), #3, #6, low "expected_return", low "tzset" · Q1, Q3, Q16 decisions · pets proposal 1–5 (per floor in the API and the red suggestion; per-sensor UI stays).
Scope: the whole app (decision, learning, patterns, everyday, suggestions, publishing), checked against the decisions in this file and against 4 days of live data (26.–30.11.).
Items already in 0.26.1 are not repeated. Names here are examples. "Checked" means the code path was read end to end; other items come from the code review and need a check before the fix.

**A · What the live data shows (26.–30.11.)**
1. **Bifrost never said "away".** "House empty" and "empty confirmed" were never on in 4 days.
   - On one day the owner was away for about 26 h. The owner corrected "home → away" 13 times.
   - Hindsight found 0 departures (the release gate needs 20).
2. **3 of 5 household members have no source** (reason `no_source`). They stay "unclear" all the time.
   - The guard check "people" fails for good, so "away" is impossible. Capability shows `people_with_source` 2/5.
   - These members have `may_be_alone: true`. Bifrost does not know that children do not stay home alone.
3. **One adult has only one weak source:** a home-automation presence flag. It was on for 35 min in 4 days. So that adult is "away" 99 % of the time.
4. **The night mode switch is a timer.** It switches on at 22:59:57 every night, also when nobody is home. Today it has category `mode_learn` and does nothing (known 0.26.1 #4).
5. **Asleep is rare and wrong.** One night: asleep only 20:53–21:05, set by a child's sleep switch (known #3), then "home" all night. Another night: asleep/unknown flips every 10–20 min.
6. **Flicker:** one evening the state flipped home → unknown for 30 s about every 10 min for 4 h. The 0.26 hold should stop this; check it with a week of data.
7. **Motion while the owner was away:** a floor presence group and two hall lights fired about 20 times between 23:29 and 05:21. Hindsight then labels the whole absence "home" (see C1). Open question Q2.
8. **Owner corrections blame energy numbers:** battery, PV, grid and heat pump power were blamed for "home". These follow the sun and the heating, not people.
9. **Learning output is empty:** 0 routines, 0 calendar words, 0 questions, 0 everyday patterns (everyday waits for 14 days), 2 "person comes home" items with 0 steps.
10. **Suggestions (31 items) say too little, and some are wrong:**
    - Many have the same name ("Window" ×12, "RX", "TX", "EG"). There is no area, no numbers, and the detail is empty or English ("no activity in 3 days").
    - 13 window contacts get "switch off" because they were closed for 3 days. In winter this is normal. It would also switch off the window-while-asleep watch.
    - Floor presence groups get "switch off". They should get their own kind (known #2).
    - Child sleep switches get "mode: someone home" for the whole house. This contradicts known #3.
    - The night-mode timer gets "mode: someone home".
11. **Language mix:** `sensor.bifrost_home_status` reasons are German, `sensor.bifrost_reason.all_reasons` is English.
12. **Big API answers:** `/api/recognition`, `/api/everyday` and `/api/questions` each send the same ~200 KB name list. This is slow on a phone.

**B · Learning stops (fix first, otherwise nothing below can be judged)** – checked
1. Second crash point for all-day calendar dates: `routines.py` 245 compares the same spans as `calwords.py`. Fix `_dt` in `calwords.py`, not only `_state_share`.
2. `brain.learn` has one try for everything. Give each step its own try and a status per step in the learn status.
3. Learning runs in the decision loop. If it takes more than 90 s, the watchdog writes the safety entities off. "Learn now" (`/api/learn`) runs a second learn job at the same time without a lock. → One learning thread with a lock; the API only starts it and shows the status.

**C · Truth from hindsight (the base of all learning)**
1. **Motion without a door ends every absence as "home"** – checked (`hindsight.py` 89–91, 169–171). Two motions within 30 min count as "strong". No entry → the whole absence is labelled "stayed inside" (home).
   - Effects: 0 departures, too few empty samples, the release gate never passes, the scorecard counts a correct "away" as wrong.
   - The owner's "That's wrong" cannot repair "activity" segments (`hindsight.py` 201, 212).
   - Fix: motion with no door, phone, manual or media signal nearby is weak in hindsight. A phone "away" for everyone plus a phone "home" later gives "empty" even with motion in between (unless Q2 says otherwise).
2. The owner's "That's wrong → asleep" maps to home and teaches nothing about sleep (`brain.py` 594).
3. `pets` / `pet_free` are never passed to `hindsight.label` (`brain.py` 443).

**D · Live decision home / away / asleep**
1. **People without a source block "away" for good** (A2). Fix depends on Q1.
2. The certainty step (`brain.py` 321–330) turns hard rules (sleep switch, guest mode, proof) into "unclear" when the evidence `p_home` is low. Skip it for hard rules.
3. "Activity right now" gives home at 70 × data health. At 98 % health it is 69 → "unclear". Rule decisions must not drop below the certainty line because of health alone.
4. "Empty confirmed" needs confidence ≥ 90. The engine counts trackers, not people: one person with phone + person + BLE gets the 3-person bonus. With one activity sensor the cap is 80, so it never confirms. → Count per person; derive the 90 % rule and the gate health line from one definition.
5. Windows count as activity in the engine, evidence and hindsight. This is against the decision of 27.11. ("windows ignored for presence"). A tilted window in the wind resets the quiet timer. → Use `contact_kind` (window vs door). See Q9.
6. Operating modes ignore "set by a person" (decision 0.24). `mode_away` is collected but used nowhere. See Q3, Q10.
7. The live-stream back-off never resets (`service.py` 1426–1436). After a few HA restarts every reconnect waits 120 s; door and lock events are lost. The polling fallback writes events but never feeds `brain.on_edge` or the window watch.
8. Entry explanations use "night" 00–06; the learned sleep window is used nowhere there (`brain.py` 185).
9. Access events get evidence weights but never vote live (`predict` reads only "on" edges).

**E · Sensors: right use and wrong configuration**
1. The area name is part of the keyword text (`classifier.py` 36–40). Any switch in an area with a sleep word becomes a sleep Blocker – checked. → Match sleep words on name and id only; add the room guard.
2. Bed and seat sensors with device class occupancy/presence become motion. Each turn in bed restarts the 30-min quiet rule. → Sleep words in the name win before the motion rule.
3. Phone names can match stationary words without word borders ("nas", "nest"). The phone is then ignored. → Word borders; check phone words first.
4. `KW_FRONT` contains "balcony" and "garage" and also searches the area. An upper-floor balcony door can become an entrance.
5. Energy production, storage and grid power (PV, battery, grid, heat pump) are not people. → Never use them as home evidence (A8).
6. `normal.py`: "switch" in `R_SERVER` makes smart plugs ("…_switch_0_power") silent; "mW" is scaled as megawatt.

**F · Suggestions ("Optimisations" and inbox)**
Goal: every suggestion says what it is about, what Bifrost saw and what changes.
1. **Content of every card:** entity name **and** area, device class, current state and last change, current and new setting, the observed numbers (changes per day, hold time, on-count vs median, days observed), and one sentence "If you accept: …". Translate the value codes ("long_hold", "hardly_changes") with the existing `vr_*` texts.
2. **Wrong suggestions to remove:**
   - Robots → "switch off" removes the robot mask (contradicts 0.24). Suggest `noise` or nothing (Q4).
   - Windows and rare outer doors → "switch off" because they change rarely. Decision 27.11.: windows stay. Never suggest off for `openings`/`access` because of low change rate alone.
   - Outdoor motion → "indoor motion, strongest signal". Skip when the outdoor hint is set.
   - Per-person sleep switches → `mode_home`. Never suggest `mode_home` for a person hint.
   - Suggestions for entities the owner set by hand (`user_set`) (Q6).
3. **Checks that exist but do not work:**
   - A door-role answer is stored (`door_role`) and never read – checked. Make it an override that `_apply_roles` uses (Q5).
   - Answered items still use the 3 places per type (`brain.py` 524, 533), so newer items are never asked. Filter answered items first.
   - The sensor doctor calls a sensor stuck "on" "never fires". Use the current state and the last change.
   - Hidden items are capped alphabetically (`service.py` 982), so old hidden items come back. Keep the order of hiding.
   - The same problem shows twice (optimisation and inbox) with two hide states. One source per finding.
   - Duplicates: Bifrost may switch off the real sensor and keep the mirror. Keep the one with the better history; say "switch off B, keep A". The detector forgets everything on restart.
4. **New checks for wrong configuration** (data exists already):
   - **Person without a source** (A2): "3 people have no device. 'Away' is impossible until you choose: assign a device, or 'does not stay home alone'."
   - **Person source that is almost never home** (A3): "Source X was home 35 min in 4 days. Is it the right source for this person?"
   - **Timer switch** (A4): a mode that changes at the same minute every day. "This looks like a timer. It does not prove that people sleep."
   - **Floor or zone presence group:** hold ≥ 10 min, or on ≥ 2 h at night → suggest the floor-group kind, not off.
   - **Stuck on/off**, and **tracker always home** for 14 days.
   - **Sleep switch of one person:** sleep word plus a person name or person hint → "hint for this person only".
   - **Tracker without an owner** ("Who carries this?") and **tracker with the wrong person** (timeline disagrees > 30 % with the person's other sources).
   - **Entrance by name vs learned role**; **outside/inside mismatch**; **motion sensor whose learned neighbours are all on another floor** (wrong area).
   - **Network tracker of a TV, car or appliance used as presence evidence** (it is "away" when the device sleeps).

5. **Two kinds of suggestions (maintainer, 30.11.):** "If something is set wrong in Bifrost and stops it from working, it must show under Suggestions. Two kinds: suggestions to improve, and red suggestions that block Bifrost from working correctly."
   - **Red – "Blocks Bifrost"**: a setting or a sensor that makes a goal impossible (home / away / asleep, patterns, alarm). Shown first, in red, with the goal it blocks ("Blocks: away", "Blocks: asleep", "Blocks: learning").
   - **Normal – "Improve"**: makes Bifrost faster, surer or quieter. Shown below.
   - A red item stays until it is fixed or the owner marks it "on purpose". It also shows as a count on the Status tab and as `sensor.bifrost_open_questions` attribute `blockers`.
   - Each card says what it is about, what Bifrost saw (numbers, time span) and what changes if the owner accepts (see 1).
   - Red, with today's data as examples:
     - Learning stopped (an error in a learning step; shows the step and since when).
     - Pets set, but every motion sensor counts as "pets reach it" → blocks away and asleep.
     - A household member's only source is almost never home (e.g. 35 min in 4 days) → blocks a correct state for this person.
     - A per-person sleep switch counts for the whole house → wrong asleep.
     - A timer switch counts as a mode → asleep or home in an empty house.
     - A sleep or guest Blocker that has been on for more than 24 h → blocks away.
     - No entrance learned and no door with a direction after 7 days → blocks departures.
     - No activity sensor that pets cannot reach → blocks home and away with pets.
     - Data health below 90 % for 24 h → blocks the alarm release.
     - A sensor stuck on (motion on > 12 h) in an activity category → blocks away.
   - Improve, examples: duplicates, rarely used sensors, floor presence groups, a tracker without an owner, a disabled entity, outdoor motion, a missing area.

**G · Patterns toward home / away / asleep (routines)**
1. "Off" edges never become steps (`routines.py` 58, `everyday.py` 30) – checked. "Lights off upstairs, then bedroom door closed → asleep" cannot be learned (Q7).
2. The precision replay counts every completion of the core in 56 days, not only before a real departure. A bin run or dog walk lowers precision below 0.85, so plans are dropped. Count only when hindsight shows the right state before. Keep "almost" candidates (decided, not built).
3. Bedtimes come from Bifrost's own live decisions ("asleep"), so no asleep means no sleep plans, and a sleep switch only re-learns itself. Take bedtimes from hindsight; leave out the tokens that define the outcome.
4. `_expected_missing` uses live decisions too (home → unknown → away is lost), which gives false "expected missing" pushes.
5. `timing.expected` and `soon` are never called. Drop timing or use it for "arriving soon" (Q14).

**H · Everyday patterns → entities**
1. An episode ends only after a 10-min gap and keeps its first 12 steps. A busy day is one episode from 07:00, so a pattern gets the wrong time. → Sliding window (e.g. 30 min); each sequence keeps its own start time.
2. Pattern ids change after re-learning (hash of steps, hours in the phase id, top 20 only). The entity becomes "unavailable"; renames and hides are lost. Decision 0.9 says: keep the slug at ≥ 80 % overlap. → Match old and new; carry over `pattern_entity` and `everyday_user`.
3. Everyday learning has no echo and no robot filter. A loop is possible: pattern entity → home-automation light → learned as a person → new pattern.
4. Pattern entity semantics differ from 0.9/0.23: "on" is a clock window, not "the steps are running"; no attributes for steps, last and next time; no hint when a pattern disappears; all chosen entities are written every tick (not "on change plus every 15 min"); unconfirmed suggestions can be published.
5. Every block event is one token (`bifrost.block:block`); entry and exit look the same.
6. A default slug can contain a dot (`service.py` 1211) → invalid entity id.
7. Switching off or renaming a pattern entity leaves the old one in HA with its last value; a vanished pattern publishes the text "unavailable", which HA ignores (Q13).
8. The echo record also stores Bluetooth zones and pattern entities. With ~670 zone changes a day it covers only ~3 days, not 56. Record only the entities other systems act on; keep them by time.

**I · Safety and publishing (before Loxone reads Bifrost)**
1. After an MQTT reconnect or HA restart, the cache replays `empty_confirmed = on` although fail-safe wrote it off – checked (`outlet.py` 102–115, 143, 151). Write "off" into the cache in `fail_safe`; skip safety entities on reconnect while `failed_safe` is set.
2. `sensor.bifrost_alarm_recommendation` has no fail-safe and no `expire_after`. It can stay "armed" while `empty_confirmed` is off (Q11).
3. A short night motion (bathroom) sets home at once; the recommendation drops shell → off for ~50 min (Q11).
4. Two Bluetooth zones with the same name on two floors share one entity id and flap.
5. When the bridge drops, zone and location entities freeze with their last value.
6. Options: `use_learning: false` hardly switches anything off (Q12); `person_entities: false` does not stop the `person.*` path; `publish_entities: false` still writes the safety entities via fail-safe; `event_stream: false` also stops lock events and re-scans (document it).
7. The echo guard works per entity, not per change (decision 0.26). Exempt the configured alarm entities; judge each change by "switched by".
8. Smaller: thread races in `normal` and the window watch; a half-open stream stays "connected"; API errors close the connection without an answer; a bad `options.json` stops the start; data kinds without pruning (`pred`, `dev_push`, deviation objects, `everyday_user`, `pattern_entity`); the newest-first event limit cuts learning windows without a log line.

**Tests (review run on Windows):** 230 plain tests passed. 16 modules need pytest (not installed here). `test_docs` fails on Windows without `PYTHONUTF8=1` → read the changelog with `encoding="utf-8"`.

**Open questions (answers decide the fixes)**
- **Q1 · People without a device:** how should Bifrost treat them? (a) "Does not stay home alone" – they are away when all adults are away; (b) they block "away" (today); (c) the owner assigns a device. Per person?
- **Q2 · Motion while away (A7):** what caused it – a pet, a presence simulation, or somebody at home? If a simulation: which entities does it switch?
- **Q3 · Night mode by timer:** should a mode count only when a person set it, as decided in 0.24? Or never for asleep?
- **Q4 · Robots:** suggest category `noise`, or never suggest anything?
- **Q5 · Door roles:** does the owner's answer override the learned role for good?
- **Q6 · Entities set by hand:** hide optimisations completely, or show a soft hint?
- **Q7 · "Off" steps:** use them for routines, for everyday, or both? (0.11 excluded "the off edge of the same device" from everyday.)
- **Q8 · Pets:** may motion at pet-reachable sensors ever make a hindsight "home"?
- **Q9 · Windows:** are windows ignored for presence (decision 27.11.)? Should a window that opens while the house is empty create an incident?
- **Q10 · Mode "away":** what should it do – a strong hint for empty, a proof, or nothing?
- **Q11 · Alarm recommendation:** is it a safety entity (fail-safe, expiry)? Should "shell" hold during a short night motion, so Bifrost never drops the alarm level because of a bathroom trip?
- **Q12 · Option `use_learning`:** what should it switch off – or rename it?
- **Q13 · Pattern entities:** should switching one off remove it from HA?
- **Q14 · Timing:** drop it, or use it for "arriving soon"?
- **Q15 · Energy numbers:** never use PV, battery, grid and heat pump power as presence signals?

**Answers of the maintainer (30.11.)**
- **Q1 · People without a device:** "Children without a device are simply children without a device. We have enough sensors that should speak."
  - Decision: a person without a source **never blocks "away" on their own**. The house sensors decide (doors, manual use, media, motion where pets cannot get).
  - The guard check "people" counts only people with a source. People without a source show "no device – the house sensors decide" in the people list, not "unclear".
- **Principle (maintainer, 30.11.):** "My goal was that Bifrost learns by itself from behaviour, patterns and tons of sensors. A sure source like my phone or Bluetooth is great. A child without a phone: Bifrost must learn when we are home. A child at home triggers many sensors."
  - Devices are strong signals when they exist. They are never required.
  - Bifrost learns home / away / asleep for the **house** from all signals. It does not need to know every person.

**What this principle means for the code (proposal, checked in `evidence.py`, `engine.py`, `brain.py`)**
Today the learned scale (`evidence.py`) is only a side voice. The rules decide, and the guard needs a source per person.
1. **The learned scale becomes the main voice** for home / away once it is ready. The rules stay as the start-up mode (scale not ready) and as hard safety rules (door open, suspicious entry, proof, sleep switch set by a person).
2. **More signals go into the scale.** Today it uses only "on" edges of motion, openings, manual, media, `mode_home` and access, for 10 min. Add:
   - "off" edges (lights off, door closed, TV off);
   - "in use" jumps of numbers (TV or kettle power, water flow, humidity in the bathroom) – the jump, never the base level;
   - lights and blinds only when a person switched them (not within 2 s of a motion sensor, not by a timer);
   - activity per floor and per area, so a child upstairs counts even with pets downstairs.
   - Energy production, storage and grid (PV, battery, grid, heat pump) stay out (Q15).
3. **Truth without phones (hindsight):** an absence is "empty" when the people with devices left **and** no signal of a person came after it (pet sensors do not count). The owner's corrections and a person-set away mode overrule "activity" segments.
4. **Absence of activity is learned too:** "no person signal for N minutes at this hour" gets its own weight per hour of the week (`baseline.py` has the rarity already).
5. **The alarm stays strict.** "Empty confirmed" comes only from the release gate (30 shadow days, 20 departures, 0 wrong empty). The learned scale may say "away" earlier; the alarm signal waits for proof.
- **Q16 · answered (30.11.): first "probably away".** "Away" from the learned scale alone (no device left, no door) shows as **"probably away"** until the scale has passed the release gate. After that it shows as "away".
  - "Probably away" is its own state in `sensor.bifrost_home_status` (`probably_away`), with the learned share in percent as an attribute.
  - `binary_sensor.bifrost_house_empty` stays off during "probably away". `empty_confirmed` stays off as well.
  - Open: should "probably away" count as "away" for the alarm recommendation ("shell" vs "off")? Proposal: no, it stays "off" until the gate is passed.
  - Tests: scale says away, gate not passed → `probably_away`, `house_empty` off; gate passed → `away`; a device or door confirms the exit → `away` at once.
- **Q2 · Motion while away:** pets on the ground floor can trigger motion. "We built something for that, but it seems not to work." → analysis below.
- **Motion sensors:** the maintainer will list the motion sensors from the home-automation system (which room, which floor, pets reach it or not). Wait for this list before fixing the pet rules.
- **Q3 · Modes – answered (30.11.):** a mode counts only when a person switched it (button, app, voice). A switch by a schedule or an automation (e.g. every evening at the same minute) is detected and does not count. This confirms the 0.24 decision.
- **Go (30.11.): "mach es" for 0.26.1 + 0.26.2, including the map upgrade.** Core fixes and maps run in parallel in two sessions on two branches. Maps: 0.25.5 (tablet, grid, full screen, editor grid) and 0.27 (dashboard card via the bridge) with **all five kept styles at once**: Aurora, Glas, Modell, Stockwerke, Rückblick. This lifts the feature freeze for maps.

**Why the pet function does not work (checked live and in code)**
1. Live setting: pets = "other", `pet_free` = empty. So **every** motion sensor counts as "pets reach it", also upstairs and in the basement.
2. `engine.py` 165–168: when all active motion is at pet sensors, the result is "unclear", never "away" and never "home". With `pet_free` empty, every motion in the house gives "unclear".
3. Hindsight ignores pets (C1, C3). A pet motion during an absence labels the whole absence "home". So Bifrost never learns that these sensors fire while nobody is home (the "learns by itself" part of 0.22.1 cannot work).
4. The "disturbance?" question needs `_suggest`, which never runs because learning stops (B). So the known-disturbance path never asks.
5. `brain.motion_last` (sleep and quiet) uses pet motion too, so a cat at night stops "asleep".
6. Hall and stair lights switch on together with the floor presence (same second). Bifrost counts these lights as manual use, so they look like a person. A light that switches within 2 s of a motion sensor is automation, not a person.

**Proposal for pets (after the motion sensor list)**
1. Setting "Pets reach" per floor and per sensor; Setup suggests it when pets are set and `pet_free` is empty ("Pets set, but every sensor counts as reachable – on which floors are pets?").
2. Away that started with a confirmed exit stays away during motion at pet sensors only. Pets cannot open doors. "Home" needs a door, window, phone, access, manual use, media or motion where pets cannot get. Motion at pet sensors while away shows as "pet?" on the timeline.
3. Hindsight: motion at pet sensors is weak (never makes "home" alone) – this answers Q8.
4. Sleep and quiet: pet-sensor motion does not reset the night quiet.
5. Lights that follow a motion sensor within 2 s are automation (decision 0.24 "only what a person does").
- Safety: a person entering must open a door or window first – that is a non-motion signal and starts the suspicious-entry check. Motion at pet sensors alone can never confirm "empty" for the alarm either (Q1b).
- Tests: a cat at ground-floor sensors during a 26 h absence → stays away, hindsight "empty", 1 departure; a door then motion → home; motion at a pet-free sensor → home.

**Proposed order:** B (learning runs) → I1–I3 (safety) → D1 + E/F checks for people and modes (A2–A4) → C (hindsight truth) → F (suggestion content and wrong suggestions) → G → H → rest. Every fix with a test. Golden data: one absence with night motion and no door, one night with a timer night mode, one household with people without a device.

**Not built yet (after 0.26.2)**
- 0.26.1 #5 (`empty_confirmed_2` / REST fallback), #7 (reserved pattern slugs), #8 (bridge stream silent after a reload); medium: two person-sensor paths, sleep words in one rule, scorecard tolerance, Bluetooth medium items, location flicker, alarm "shell" gate and ground-floor rule, BLE bypass of `suspicious_entry_level`, `publish_entities=false`, "unknown" vs "unclear"; low: rx/tx flood, duplicates and dead code, option `bluetooth`.
- C2 (owner's "That's wrong → asleep" teaches sleep), D5 (windows as activity – Q9), D8 (night 00–06 for entry explanations), D9 (access votes live), E2 (bed sensors), E4 (balcony/garage as entrance), E6 (`normal.py` switch / mW), F3 door-role override (Q5), duplicates keep-the-better-one, stuck "on" in the doctor, hidden list order, I3 shell hold (Q11), I6 options (Q12), I7 echo per change, I8 small items, H4 pattern-entity semantics (steps running, attributes), H7 remove switched-off pattern entities (Q13), G5 timing (Q14), evidence "absence per hour of the week" (principle point 4).
- From the list of never-built items (30.11.): window alarm while the house is empty, a Bluetooth move as an automatic "That's wrong", "unusual in the last 24 h" and the house-week heat map.
- Red count on the Status tab and in `sensor.bifrost_open_questions`.

### Bluetooth trackers by "last seen" (30.11., maintainer spec) – built
Problem: an iBeacon car left at 08:16 (last distance 15 m, then silence for 3 h), but its `device_tracker` stayed "home"; a neighbour's car with the same beacon UUID showed up now and then at ~30 m.
- `blefresh.py`: last seen per Bluetooth tracker from the Bifrost Bridge (beacon id or resolved IRK) or the `last_reported`/`last_updated` of its own distance/signal sensors (same HA device) – never from the tracker state.
- Timeout (default 180 s, 30 s–1 h per tracker in Setup) ⇒ away. Distance rose to ≥ 10 m (≥ 5 m above the recent median) and then 60 s silence ⇒ "probably left". Distance falls by ≥ 5 m and the signal stays ⇒ "arrived".
- Foreign devices learned per tracker over 14 days (after 3 days): never longer than 5 min in one go, or never closer than 20 m, or seen on ≤ 2 of ≥ 7 days ⇒ foreign, ignored for presence. Own: ≥ 30 min on ≥ 3 days, or closer than 8 m, or assigned to a person. The owner can mark own/foreign. Only the concrete tracker counts.
- The decision and the people ledger see the corrected state; a change is recorded as a home/away event for hindsight.
- Setup → Signals: card "Bluetooth trackers: last seen" with last seen, distance, gateway, class, timeout and the mark.
- Open: tune the thresholds with real data (scorecard).

### Architecture review (30.11., maintainer: "it gets more complex, we have so much data, and it still does not work") – steps 1–5 built in 0.26.0 (sleep fix, scorecard, golden days, state with a memory, service split); 6 and 7 are rules
**Goal of Bifrost, in one sentence**: say reliably whether the house is empty, asleep or home – and only signal "empty confirmed" when it is certain. Everything else (maps, Bluetooth positions, patterns, dashboards) serves this goal or is an extra.

**Bug found (30.11.)**: Bifrost said "home" the whole night instead of "asleep".
- Cause in the code: the rule engine (`engine.decide`) names `asleep` **only** when a sleep/night switch (`switch`/`input_boolean` with "sleep/night/Schlaf/Nacht") is on. Without such a switch, phones at home always give `home 92 %`.
- The sleep probability (`brain._sleep_likely`: learned sleep window + 30 min without motion) only feeds the percentages, never the state. `_apply_certainty` counts home + asleep together for "home", so the state stays "home".
- Since 0.22 an `input_select` "mode/Modus" is an operating mode that Bifrost learns (`mode_learn`), not a sleep blocker – a night mode chosen there no longer gives "asleep" directly.
- Fix proposal (small, 0.25.5): someone is home **and** the sleep probability is higher than "awake" (learned window + quiet) → state `asleep`, reason "Night window and no motion for 30 min". Motion in a common room → back to `home`. Plus a replay test for one night.

**What I see in the code** (≈ 12 300 lines Python, one UI file, 52 test files):
1. **Two truths side by side.** The rules decide the state; the evidence scale computes percentages; Heimdall and the certainty step then change the state again. The UI shows "Weg 50 % / Daheim 47 %" and a state from another path. Nobody can say in one line why Bifrost says what it says.
2. **No memory in the state.** Every tick decides anew from the current signals. Arriving, leaving and falling asleep are events in time, but the core does not model them as transitions (only Heimdall keeps a little state).
3. **`service.py` does everything** (2 300 lines, 138 functions: scan, live stream, decision, publishing, maps, Bluetooth, notifications, API). A change in one corner can break another one unseen.
4. **Many learners, no common measure.** Hindsight, evidence weights, baseline, routines, everyday, patterns, echo, corrections, value per signal – each learns on its own. There is no daily number that says: "yesterday Bifrost was right for 22 h, unclear for 2 h, wrong 0 h".
5. **Updates can break behaviour silently.** The tests check single functions; no test replays a real day or night through the whole pipeline. The sleep bug shows this.
6. **Features grow faster than the core gets better.** Maps, styles, Bluetooth, dashboards take most of the work; the decision core has changed little since 0.12.

**Proposals (in this order)**:
1. **Fix the sleep bug** (above) – small, at once.
2. **Measure first: a daily scorecard.** Every morning hindsight compares the last 24 h with what Bifrost said: right / unclear / wrong "empty" / wrong "home", per hour. Shown on the Status tab and as an HA sensor. This is the one number every change must improve.
3. **Replay tests ("golden days").** Record a few real days and nights as anonymised event logs (entity ids replaced, example names). CI replays them through the whole pipeline and fails if the scorecard gets worse. No update may break sleep or "empty" again unseen.
4. **One core with a state machine.** States home · asleep · leaving · away · arriving · unclear, and explicit transitions ("last phone left + door + quiet 10 min → away"; "night window + quiet 30 min → asleep"; "motion in a common room → home"). The evidence scale gives the certainty of each transition; Heimdall checks only the transition to "empty". One explanation list: the transition and the facts that caused it.
5. **Cut `service.py` into parts** without changing behaviour: scan, stream, decision, publish, web views, map/Bluetooth. Each with its own tests.
6. **Feature freeze for extras** until the scorecard is good for two weeks: maps (0.25.5/0.27), number signals (0.26.x) and new UI wait. The alarm direction (Bifrost → Loxone) stays, because it is the goal.
7. **Every signal must earn its place.** `value.py` already rates signals; use it to switch off signals that never change the decision, and show "used for the decision / only for patterns / not used" per sensor (the maintainer's wish for a clear sensor list).

**Open**: which of 1–7 now, and in which order? Proposal: 1 → 2 → 3 → 4, then 5; 6 and 7 at once as rules.

### Version 0.26 · Alarm system in both directions: Bifrost recommends, the alarm system reports back (30.11., maintainer) – built in 0.26.0 (Bifrost reads helper/select entities the owner picks; writable selects via the Bridge stay for the Bridge entities step)
**Goal**: Loxone arms its alarm from Bifrost's recommendation, and Bifrost learns from what the alarm system really did. Two separate entities, one per direction, so Bifrost never confirms itself.

**Entities** (names must explain themselves; German names shown, English in the English UI):

| Entity | Written by | Values | German name |
|---|---|---|---|
| `sensor.bifrost_alarm_recommendation` | Bifrost only | `off` · `shell` · `armed` | „Bifrost empfiehlt für die Alarmanlage“ – „Aus (jemand ist wach)“, „Nur Hülle (alle schlafen)“, „Scharf (Haus leer)“ |
| `select.bifrost_alarm_actual_state` | Loxone (or a person) only | `off` · `shell` · `armed` | „Alarmanlage – echter Zustand (schreibt Loxone)“ |
| `select.bifrost_alarm_switched_by` | Loxone only | `person_nfc` · `person_code` · `person_button` · `automation` · `unknown` | „Alarmanlage – geschaltet von (schreibt Loxone)“ |

- `binary_sensor.bifrost_empty_confirmed` stays as it is (existing Loxone logic keeps working).
- The two `select` entities need the Bridge (writable entities, see the next section). Until then: an `input_select` helper in HA that Loxone writes, set up in Bifrost Setup → Beweise.
- Recommendation rules:
  - `armed` = the same rule as `empty_confirmed` (Heimdall gate, release gate).
  - `shell` = state „Schläft“ held for 15 min, no motion in the ground floor, everybody accounted for.
  - `off` otherwise.
- The maintainer arms the shell only on the ground floor, not in the bedrooms (Loxone side).

**How Bifrost uses the reported state**:
- `armed` switched by a person → certain „empty“ in hindsight and a strong live clue. `off` switched by a person (NFC) → certain „someone came home“.
- Switched by `automation` right after Bifrost's own recommendation → echo, never a proof (echo guard).
- `unknown` → treated like `automation` until NFC exists.
- Bifrost never writes the actual state and never disarms anything.

**UI**: the Status tab shows both lines side by side („Bifrost empfiehlt: Scharf“ – „Alarmanlage: Scharf, von Person mit NFC“). On the map: the protection display (violet shell, red armed) follows the **actual** state, never the recommendation.

**Tests** (example data): recommendation off/shell/armed; shell needs 15 min sleep and no ground-floor motion; actual state by a person → proof; by automation after Bifrost → echo, no proof; Bifrost never writes the actual state; old `empty_confirmed` unchanged.

**Open**: 1. Shell recommendation in the evening before sleep („alle daheim, Türen zu“) too, or only while asleep? 2. Does Loxone need a separate on/off entity per value (easier in Loxone Config) in addition to the text sensor?

### Version 0.26 · Entities through the Bifrost Bridge instead of MQTT (29.11., maintainer) – waiting for "mach es"
**Why**:
- Today Bifrost publishes its entities through MQTT Discovery (needs the Mosquitto broker) or, without a broker, through `/api/states`.
- `/api/states` entities have no unique ID, no device, and they disappear after an HA restart. MQTT fixes this, but needs a broker.
- The bridge is now required for Bluetooth anyway. It can create real entities itself, so the broker is no longer needed.

**Bridge**:
- New WebSocket command `bifrost_bridge/publish` (`require_admin`). The app sends `{entities: [{entity_id, domain, name, state, attrs, device_class, icon, unit}]}`. Only changes go out, as today with MQTT.
- The bridge creates the entities on the device **Bifrost**, with a unique ID per entity. Domains: `binary_sensor`, `sensor`, `select` (as used today).
- `bifrost_bridge/remove` removes an entity (today's "Remove" button in Setup).
- **Safety (replaces the MQTT Last Will)**:
  - The app holds one WebSocket connection open. If it closes, every Bifrost entity becomes *unavailable* at once.
  - If no update arrives for 2 × the update interval, the entities become *unavailable* too.
  - `binary_sensor.bifrost_empty_confirmed` is never restored as *on* after an HA restart. It stays *unavailable* until the app sends it.
- Validation: allowed domains only, entity IDs only `bifrost_*`, size limits on names and attributes.

**App**:
- Order: bridge connected → entities through the bridge; else MQTT, if a broker exists; else `/api/states`. MQTT stays as a fallback for one or two versions, then we decide whether to remove it.
- Setup → *Bifrost entities* shows which way is in use.

**Migration** (the hard part):
- Goal: the entity IDs stay the same, so automations and dashboards keep working.
- Steps: the app removes its MQTT Discovery configs (empty retained messages), waits until HA has removed the entities, then the bridge creates them with the same object IDs.
- Risk: if HA keeps an old registry entry, the new entity gets `_2`. The app checks this and offers to fix it in Setup.

**Limits**:
- The bridge becomes required for clean entities, not only for Bluetooth.
- Without the bridge and without a broker, only the old `/api/states` way remains.

**Open questions**:
1. Remove MQTT completely later, or keep it as a fallback?
2. Migrate automatically on the first start with the bridge, or only after a button in Setup?

**Tests**:
- publish/remove validation, change-only sending;
- unavailable on a closed connection and on timeout;
- `empty_confirmed` never restored as *on*;
- migration keeps the entity IDs; the `_2` case is detected;
- fallback order bridge → MQTT → REST.

### Version 0.25 · Bluetooth through a HACS integration "Bifrost Bridge" (29.11., maintainer) – built in 0.25.0 (open: question 1 on the real install, question 3)
**Why**:
- `bluetooth/subscribe_advertisements` forwards an advert only when its content changed, and per device only from the best receiver. Unchanged adverts only update HA's internal history.
- Bifrost also ignores `remove` and the advert `time`. So only the strongest gateway delivers fresh values, the others fade after ~40 s, and triangulation degrades to "nearest gateway".
- The per-receiver values exist only inside HA (per scanner: device, RSSI, time). An app cannot reach them through the API; an integration can, as Bermuda does.

**Decided by the maintainer**:
- The integration `bifrost_bridge` lives in the **same repo**: `hacs.json` at the root plus `custom_components/bifrost_bridge/`; `repository.yaml` and `bifrost/` stay as they are.
- **Required for Bluetooth** – without it the app says so clearly, no half data.
- No write access to the HA config, no install button, no Shelly scripts.
- Target: ~1–2 s to the map in "fast".

**Bridge**:
- `manifest.json`: `dependencies: ["bluetooth"]`, `iot_class: local_push`, `config_flow: true`, version = app version.
  - Single instance, no entities, read only.
- **Data source**:
  - `bluetooth.async_current_scanners(hass)` (public API); per scanner `discovered_devices_and_advertisement_data` and `discovered_device_timestamps`, as Bermuda does. All of it is wrapped in one module, `source.py`.
  - If HA changes something, the bridge reports it via `info` (`error: "ha_api_changed"`) and does not crash.
- **Times**: HA keeps per-scanner timestamps on `time.monotonic()`. The bridge converts them to wall time (UTC) as `wall_now − (mono_now − ts)`, so the app can use the real advert age.
- **Every 0.5 s** (0.25 s as an option) it reads and sends **only changes**:
  - new device per scanner;
  - RSSI or time changed;
  - gone.
  - Name, manufacturer/service data and UUIDs only when they change (smaller messages).
  - A full snapshot on subscribe.
- **WebSocket** (`require_admin`):
  - `bifrost_bridge/info` → version, HA version, scanners, error;
  - `bifrost_bridge/subscribe` → snapshot, then changes `{scanners:[{source,name,last}], add:[{source,address,rssi,time,name?,mfr?,svc?,uuids?}], remove:[{source,address}]}`.
- **Limits**:
  - ≤ 2000 devices per scanner and ≤ 64 KB per message (split otherwise);
  - clean unload (stop the timer, close subscriptions);
  - nothing leaves HA.
- **Pure logic** (the diff, time conversion, limits, serialisation) lives in `diff.py`, testable without HA.
- `hacs.json` (`name`, `homeassistant` minimum, `render_readme`); README section. The workflow runs `hassfest` and the HACS validation (with `ignore: brands` until the brand is registered).

**App**:
- `bifrost_bridge/info` is checked at start and every 5 min, plus by "Check again". Status: not installed / wrong version / error / connected.
- **Without the bridge**:
  - House → Bluetooth shows a clear card "Bluetooth needs the Bifrost Bridge", with one sentence why and the steps: HACS → Custom repositories (repo URL, type Integration) → install *Bifrost Bridge* → restart HA → *Add integration*.
  - A "Check again" button.
  - A short hint in Setup and Overview while Bluetooth is on.
  - Bluetooth locating, calibration and Bluetooth signals for the decision stay **off**. Calibration points and placements already saved stay stored.
- **Wrong version**: "Update the bridge in HACS and restart HA", with both versions.
- **With the bridge**:
  - the stream comes from `bifrost_bridge/subscribe`;
  - RSSI per gateway with the bridge's `time` (not our clock);
  - a device is present until the bridge says "gone" or it was not heard for longer;
  - gateway count from the scanner list, so "present" and "gateways hearing" match HA;
  - "fast" tuned to ~1–2 s, "calm"/"normal" stay smoother.
- All texts via `t()`/`i18n.py`, DE and EN, HA look, light/dark, 390 px.

**Open questions**:
1. Can the add-on's Supervisor token call a `require_admin` command? To be checked on the real install with `bifrost_bridge/info`. If not, the bridge allows the Supervisor user explicitly (still never a normal user).
2. ~~Poll interval~~ – decided (29.11.): 0.5 s by default, 0.25 s as an option.
3. GitHub releases with tags for HACS – from now on with every version? Otherwise HACS shows commit hashes.

**Tests**:
- **Bridge**:
  - diff (new/changed/gone), snapshot;
  - monotonic → wall time;
  - limits and splitting;
  - serialisation;
  - the admin requirement;
  - `source.py` against a fake scanner.
- **App**:
  - statuses not installed / wrong version / error / connected; the card and "Check again";
  - locating uses all gateways;
  - a device stays until "gone";
  - `time` instead of our clock;
  - the gateway count;
  - no Bluetooth without the bridge.
- GUI check light/dark/390 px including the card.
