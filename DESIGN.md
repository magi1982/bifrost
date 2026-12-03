# Bifrost design rules

Read this before every change to the app UI (`bifrost/app/bifrost_app/static/index.html`) or the dashboard card
(`custom_components/bifrost_bridge/frontend/bifrost-floor-card.js`). A change follows these rules; it does not bring a new look.
If a rule must change, change it here first (and say so in the changelog).

## 1. Principles (from the maintainer)

1. **Calm like a game house ("Sims")** – nothing lies in or behind something else. No text behind or over an icon,
   no label over a wall line, no furniture that a wall cuts wrongly. Moving things (people, devices) never push labels.
2. **One look everywhere** – the same colour, size and symbol mean the same thing in the app map, the editor and the card.
3. **Show state, not decoration** – a soft glow, waves or a filled shape show a state. No coloured room edges for states
   (motion is a soft glow around its sensor; "light on, nobody there" is the only room outline, yellow and dashed).
4. **Furniture looks like furniture** – one shared description (`furnShapes`) for the app editor and the card.
5. **Real metres** – sizes in the editor are real metres. A floor stretched in the house is converted back ("Convert to real metres").
6. **Light and dark always together** – every colour has a light and a dark value; check both, and a 390 px phone.
7. **Texts** – simple language (ASD-STE100, words from `GLOSSARY.md`), German or English, never mixed, every text via `t()` / `tx()`.

## 2. Colours

- Neon palette `--n-*` (cyan, magenta, lime, violet, orange, blue, teal, yellow, red); glow only in dark mode; saturated, not pastel, in light mode.
- Map colour keys (owner can change each, light and dark): walls, floors, doors, windows, outside, furniture, stairs, glow, motion, people, pergola.
- **Map presets (0.40):** Neon (built-in neon palette, glow in dark mode), Light (white solid walls, each room floor tinted in its colour, no glow), Grey (light grey surfaces, no glow). Grey is an exception to the neon rule, wished by the maintainer: surfaces grey, controls, lamps, people and states keep their colours. Light and Grey are "simple": no technical layers (Bluetooth devices, receivers, grid, location cloud, values, blinds, weather, room chips), white pins with a coloured symbol, small room names, low thick walls in 3D, real doors (wood leaf, swing line) and windows (white frame, light-blue glass); in Light everything in a room uses a deeper tone of the room colour. Every preset works in the app map, the app 3D view and every card style (also "Model"). Each preset keeps its own colours and has a "Default" button. One source: `housemap.PRESETS`; the card reads the flags tint / glow / solid.
- **Map: colour = state, shape = device (0.42).** Exactly 6 state colours, one meaning each:
  | State | Variable | Light | Dark |
  |---|---|---|---|
  | People, visitors, car, asleep | `--people` | #00a88a | #1de9b6 |
  | Motion now, media on, robot, pump | `--motion` | #3aa300 | #a6ff3b |
  | Open: door, window, gate, blind, unlocked | `--open` | #f06a00 | #ff9a1f |
  | Light on (RGB lamps in their real colour) | `--lightc` | #ffab00 | #ffc35c |
  | Radio and locating: receivers, Bluetooth, cloud | `--radio` | #3b5bff | #7391ff |
  | Attention: alarm, protection, heating with open window, light with nobody, air, silent receiver | `--alert` | #e0005a | #ff2d78 |
  | Calm: furniture, stairs, closed doors, sensors without an event | `--calm` | #8b91a1 | #5d6478 |
- Orange means only "open". Room colours (area colours in Light) are never a state colour. Bluetooth group colours stay in lists, not on the map.
- One table: `STATE_COLORS` in the app, `STATE` + `STATE_USE` in the card; a test checks both. Design source: `docs/design/kartendesign-final.html`.
- **Symbols (0.42):** one line symbol set – 24 px grid, 1.8 px stroke (2 px in a map disc), round ends, one colour. `LINE_SET` in the app = `GL` in the card; the 100 Bluetooth symbols use the same stroke.
- Window frames: white frame with a dark edge, light-blue glass – the frame stays when the window opens.
- Night (day/night on, every look): rooms without light are dark (walls and furniture too); lit rooms stay warm, lamp light adds up ("screen") and shines out of the windows.
- Shadow (0.40, per preset: Off / Soft / Strong; Neon Off, Light and Grey Soft): a soft inner shadow along the walls, a drop shadow under furniture and under the house. Shadows are dark and neutral (never coloured); dark mode uses black with more opacity. No hard edges.

## 3. Sizes – dashboard card (px at zoom 100 %, all scale with the zoom factor `ICS`)

**0.48 (card):** exactly 3 styles – Standard, Clay model, Diorama (`MAP_STYLES` = `housemap.MAP_STYLES`); each opens in 3D,
the 2D / 3D switch (`.vseg`, 38 px) sits in the card head left of full screen and the gear. Old names load as Standard.
Settings = 2 tabs (Look, Content). Look: View · Style (3 cards with a preview in the current view) · Walls (flat, half, ¾,
high; walls toward the viewer stay half) + Stand · Doors and windows (cut = gap, shown = whole wall with the door frame /
window glass on its face) · Symbols (auto + 5 designs) · Shadow · Glow · Colour · Orientation. Content: quick choice, then
groups (h5 + one-line note + rows); the row symbol (32 px tile) has its state colour (`--c-st-*`). No Floors tab, no replay.
Floor maps: higher floors near the top-left corner of the house, lower floors near its bottom-left corner (2D: left of the
house with a gap of 24 px, never over it; only without room there, 3D uses an empty corner of the model), 3D maps in 3D, never
over the zoom bar.
Walls in 3D: one body per floor – lines merged and split at joints, outer 0.2 m / inner 0.12 m; at a joint the higher (then
thicker, then through-going) wall fills the corner, the other ends at its face; one top colour, a line only on the outer
edges of the merged top (`wallSet`). Depth: walls, doors, windows, furniture, stairs and symbol stands are boxes in one depth
order (`depthOrder`: a box after every box it is in front of along one view axis); symbol heads stay on top.
Light in 3D without blur filters: spot = narrow cone (gradient) + bright pool + spot symbol; ceiling lamp = flat round light
at the ceiling + wide soft volume + room tint; pendant = cord + volume; LED strip = core line + soft band (ceiling: down the
wall, wall: up and down, floor: floor band + wall foot + foot of furniture within 0.9 m); RGB = the real colour everywhere.
Drawing: 24 fps only while something moves, else 8; nothing off screen; the DOM is written only on change.
Round 2: a lit room gets one warm wash over its floor (bright near the lamp, still lit at the walls); the inner faces of its
walls catch the light, drawn with their wall in the depth order. Room names in 3D lie on free floor (walls, furniture and
stairs are blocked shapes) and are drawn after walls and furniture; no free floor = a small plate (glass, 11 px). The alarm
line in 3D follows the top of the outer walls in the depth order: 1.6–2.2 px core + 6–8 px soft glow, no blur; alarm tint
and the "light on, nobody there" mark lie on the floor under the walls. People stands are in the depth order.

**0.47 (floor switch, every style, app + card):** the current floor big; its short name top right on the card only (0.47.1: the app shows it in the heading; bold, 15 px card, glass plate,
13–14 px at 390 px). The other floors as previews in a column on the left: higher floors at the top, a spacer, lower floors at the bottom;
the nearest floor next to the middle (one rule: `floorSwitchOrder` in the card = `fswOrder` in the app, outside-only floors = level −0.5).
Preview = room outlines in grey, active rooms in their state colour, a teal people count and an orange "open" count. Width 92 px (card) /
96 px (app); at 390 px 46/52 px with the short name only. The previews never cover the map (the map moves right). Change: 300 ms fade +
shrink to 94 %, then 500 ms grow from the preview (`cubic-bezier(.2,.8,.2,1)`); reduced motion = 150 ms fades. Arrow up/down only with
the focus on the map. No switch with one floor and in the stacked 3D view.

**0.46 (3D):** Diorama = room colour floors (mix 58 % light / 62 % dark), white walls, furniture in the room tone, drop pins.
Clay model = matt white model (light #f3f1ec floor, white walls; dark matt greys), colour only for states (motion, light, open), clay pins.
Pin rule: foot on the furniture under the point (heights in `FURN_H`; pool, pergola, jacuzzi and car do not count), head at 1.55 m
(people 1.75 m), at least 0.45 m above the foot, 0.25 m away from every wall; stand line + shadow dot, stand off = shadow dot only.
Walls: flat 0.2 m · half 0.42 × wall (default) · high = wall, but walls toward the viewer stay half. No glow on the 3D looks.

**0.47.1:** walls are cut at doors and windows (`cutWalls`): Signal = gap, closed grey, open orange arc / line; Diorama and Clay =
threshold (grey, open orange) and lintel above 2 m, windows = sill (0.9 m, at most half the wall) + glass (to 2.1 m) + lintel.
Signal radio cloud = 3 contour lines in `--radio` (outer one dotted), no blur. Glass = frosted tiles, 0.1 m inside the walls,
corner radius 22 px (`GLASS_R`). "High" walls only on the current floor (app `h3WallMode`; the card draws only the current floor).
App 3D room names: 12–20 px on the screen, at most 0.85 of the room width, drawn after the walls of their floor; too long = "…".
Card under 560 px: calm things are grey dots (9 px), active things keep their 20–28 px symbols; one status value per room.

**0.45:** icon heads are 20–28 px on the screen at every card width and zoom (`ICS = 1 / px per unit`; disc radius
12 px × 0.85…1.12 by kind). Map styles: Signal (default) and Glass & Aurora; glow off = no blur filter in the SVG.

| Thing | Size |
|---|---|
| Person disc | radius 17, name plate below (11 px, bold) |
| Device / lamp / sensor disc | radius 11 |
| Gateway (proxy) | radius 10 + dashed ring 13.5 |
| Spot / small lamp | radius 7–9 |
| Bluetooth device | radius 7.5; unknown: white dot 3.6 |
| Label next to an icon (`lab`) | 11 px (default) |
| Small values (water values, lamp %) | 9 px |
| Room name on a wall / floor | 10–15 px, weight 700, values below in 0.62 × |
| Values font | `MONO` (ui-monospace …) for numbers |
| Lines | `vector-effect: non-scaling-stroke` – the same width on every floor; walls flat 4 / 7.5 px |

Heights in 3D: z units = metres × 0.42 (`F.wh` = wall height × 0.42). Walls are drawn back to front; furniture goes in
just before the first wall in front of it.

## 4. Sizes – app (0.39 design "HA clear")

**Tokens** (CSS variables in `index.html`, one place): `--r` card radius 12 px · `--r-s` control radius 10 px ·
`--line` thin card line · `--sh` light shadow · `--pri` HA blue #03a9f4 (main buttons, selected items only) ·
`--fs-xl/l/m/s/xs` the 5 font sizes. Neon `--n-*` is for **data only** (states, people, lamps, charts, map).

**Exactly 5 font sizes outside the map:** 28 (hero, big number) · 20 (KPI number, page title) · 16 (card title) ·
14 (body, buttons) · 12 (hints, pills, chips, axis). Numbers use tabular digits. Map labels (`.hm*`, editor marks)
keep their own small sizes (≤ 10.5 px) because they scale with the zoom.

| Thing | Size |
|---|---|
| Body text | 14 px, line height 1.45 |
| Card | radius 12, 1 px line, light shadow, padding 16 |
| Card title `h2` | 16 px, weight 500; optional round icon 32 px in front (`cardHead`) |
| Hints, meta text | 12 px, secondary colour |
| KPI tile | number 20 px tabular, word 12 px |
| Hero | ring 96 px, state word 28 px |
| Buttons `.b` | height 36, radius 10, 14 px; small `sm` height 30, 12 px |
| Switch | 44 × 26, knob 20 |
| Map icons in the editor | radius 12 × `--u` (keep their screen size at every zoom) |
| Map icon designs (0.44) | chip, bubble, drop, clay, cube; head radius 13 × `--u` (card: × `ICS`); symbol 16 px; name 25 px below the point (chip, bubble) or 14 px (drop, clay, cube) |
| Handles | 14 × 14 × `--u` |

**Components** (use these, do not invent new ones): buttons `btn(label, attrs, cls)` – `p` main (one per card), normal,
`ghost` text, `no` danger (red), `sm` small; switch `.switch`; slider `input[type=range]`; segmented choice `.seg`;
chips `.ch`; status pill `pill()` = dot + word; input `.inp`; KPI tile `.kpi`; bar `.sbar` (strength 0–100 %).

**Charts:** inline SVG, `role="img"` + `aria-label`, a hover tooltip (`.tip`) on every mark, recessive grid.
Validated series colours – light #2f8f00 home · #7429d1 sleep · #0094b3 away · #d86400 leaving;
dark #2fb00a · #b44dff · #00a0bb · #f07510 (`--c-home/sleep/away/leave`). The bright neon stays for glow, not chart fills.
The map keeps its neon glow in dark mode.

## 5. Interaction rules

- **Menu (0.38)** (layout 0.40): 7 areas that each answer one question, plus "Experts" at the end (no global expert switch). At most 2 levels: area → page. ≥ 700 px: side rail with icons, Settings and Experts below a line. < 700 px: bottom bar Home · Map · People · Safety · More (sheet). Pages are tabs with a blue line; every page shows its title and question. Technical numbers (dB, weights, raw entities) live under Experts; a simple page links there with "Details". Words come from GLOSSARY.md only.

- Long choice lists (> 8 entries) open with a search field at the top that filters at once (`comboAll`).
- Choices for a value start with "automatic" and "none" where both make sense.
- The editor keeps the page and list scroll position; "Back to the list" returns to the same place.
- Icon design (0.44): one setting "Icon style" (auto, chip, bubble, drop, clay, cube) for the app map and the card. Auto: Neon → chip, Light → drop, Grey → clay. Calm = grey symbol on a light body; active = the state colour (chip, clay: ring + symbol; bubble, drop, cube: filled body + white symbol). Lists keep the round disc with the group colour. No new colours.
- Map editor (0.43): 5 steps as tabs with a blue line in the order of the work (floors & size, rooms, doors/windows/stairs, devices, furnish); each step shows only its tools; "View" sits right of the tabs; on a phone the other steps show only their number.
- Every object moves with the arrow keys (Shift = bigger steps); drag moves in fine steps.
- A new feature that changes behaviour gets a setting with a short description (on or off, sensible default).
- Every UI change: check light, dark and 390 px in the browser; no text overflow; every button works (`tools/gui_check.py`).

## 6. Design principles (0.48 – the look of the card settings)

The maintainer likes the "Look" tab of the card settings. Every app page uses the same building blocks.
Check every change against this section before a push (see the checklist at the end).

**Page frame**
- The banner spans the full width: logo, "Bifrost", version, info and design. The menu starts below it (side rail ≥ 700 px, bottom bar below).
- Page title, page tabs and content share one left edge and one width (1150 px, map pages 1600 px). Nothing is centred alone.
- A page shows its most useful card first. Technical details (entity ids, dB, raw numbers) live only under Experts or behind "Details".

**Groups**
- A group is a card: a title (16 px) with a round icon, one line of description (12 px, at most 25 words), then the content.
- Inside a card, a section label is small caps: 11 px, mono, bold, letter spacing 0.1 em, secondary colour (`.sect`).
- Rows of settings or things are a list group (`.lgroup` → `.lrow`): a 30 px icon square, a title (14 px, bold) with a short
  description (12 px) below, and the control on the right. Rows are at least 54 px high; a thin line separates them.
- A status in a row is an icon with a word (✓ green = good, ✗ grey = no, ! magenta = needs action) – never colour alone.

**Controls – one kind of control per kind of choice**
| Choice | Control |
|---|---|
| on / off | switch on the right of the row |
| 2–4 values | segmented control (`.mseg`), full width, grey track, white selected pill |
| 5 or more values with a picture | tiles (`.tiles`) with picture, title and one line; the selected tile has a blue frame and a check |
| more than 8 values | a select with search (`comboAll`) |
| filter a list | chips (`.ch`) in one row above the list, with a count |
| an action | button; one main button (`p`) per card |

**Lists**
- A long list (> 12 rows) has a search field and groups with a header (name + count). Groups start closed when there are more than 3.
- A row shows the name, one line of meta and at most 2 pills. More goes into "Details" (opens in the row).
- An empty list says what is missing and what to do ("No gateways yet. Place a Shelly with Bluetooth …").

**Charts**
- Every chart has a title, axis words with the unit, and one "How to read" line below (what is good, what needs action).
- Bars and points have a tooltip. Colours follow §2 and §4; never a colour without a label or legend.

**Spacing and size**
- Spacing scale 4 · 8 · 12 · 16 · 24 px. Cards 16 px padding, 12 px gap between cards, 14 px radius for groups inside cards.
- Text never overflows; long names end with "…" and show in full in the tooltip. At 390 px everything fits in one column.

**Words**
- German or English, never mixed (also entity names and chart labels). Words from GLOSSARY.md: "Gateway" (not receiver / Empfänger).

**Checklist before every push** (tick each in the PR checklist under "Best practices")
1. Every new or changed group is a card with title + one description line; settings are rows with the control on the right.
2. One control kind per kind of choice (table above); no new look, no new colours.
3. Charts: title, axis words with unit, "How to read" line, tooltips.
4. No raw entity id or dB value outside Experts/Details; no mixed languages.
5. Checked in the browser: light, dark, 390 px; no overflow; every button works (`tools/gui_check.py`).
