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
- Fixed meanings: people teal · motion lime · lamps yellow/warm · water cyan · blinds and stairs violet · doors orange ·
  open red · tilted orange · gateways (Bluetooth proxies) blue with a dashed radio ring · Bluetooth devices: group colour
  (personal violet, entertainment magenta, tags cyan, sensors lime, household orange, health red, mobility yellow), unknown white.
- Window frames: white frame with a dark edge, light-blue glass – the frame stays when the window opens.

## 3. Sizes – dashboard card (px at zoom 100 %, all scale with the zoom factor `ICS`)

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

## 4. Sizes – app

| Thing | Size |
|---|---|
| Body text | 14 px, line height 1.45 |
| Card title `h2` | 16 px, weight 500 |
| Hints, meta text | 12 px, secondary colour |
| Map icons in the editor | radius 12 × `--u` (keep their screen size at every zoom) |
| Handles | 14 × 14 × `--u` |
| Buttons | `btn(…,'sm')` in panes; primary action `p` |

## 5. Interaction rules

- **Menu (0.38):** 7 areas that each answer one question, plus "Experts" at the end (no global expert switch). At most 2 levels: area → page. Technical numbers (dB, weights, raw entities) live under Experts; a simple page links there with "Details". Words come from GLOSSARY.md only.

- Long choice lists (> 8 entries) open with a search field at the top that filters at once (`comboAll`).
- Choices for a value start with "automatic" and "none" where both make sense.
- The editor keeps the page and list scroll position; "Back to the list" returns to the same place.
- Every object moves with the arrow keys (Shift = bigger steps); drag moves in fine steps.
- A new feature that changes behaviour gets a setting with a short description (on or off, sensible default).
- Every UI change: check light, dark and 390 px in the browser; no text overflow; every button works (`tools/gui_check.py`).
