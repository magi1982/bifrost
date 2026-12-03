/* Bifrost Floor Card – Lovelace card served by Bifrost Bridge 0.27.
   One plain ES2020 file: no build step, no imports, no network requests.
   Map and live dots come from the bridge (bifrost_bridge/card_subscribe), states come from hass.
   Every string from Home Assistant or the bridge is untrusted: it goes through esc() before it
   reaches innerHTML, SVG text or an attribute; numbers are clamped; lists are capped. */
(() => {
"use strict";

const CARD_TAG = "bifrost-floor-card";
const IDLE_MS = 5000, PROBE_DT = 0.53; /* 0.50: calm map – no frames; check every 5 s */
const CARD_VERSION = "0.53.0";
const STALE_MS = 2 * 60 * 1000;      /* live dots older than this are faded */

/* ================= texts (every UI string lives here) ================= */
const TX = {
 de: {
  waiting: "Warte auf Bifrost …", waitingSub: "Die Bifrost-App hat die Hauskarte noch nicht gesendet. Öffne das Haus in der App, dann erscheint die Karte hier.",
  missing: "Bifrost Bridge 0.27 fehlt", missingSub: "Diese Karte braucht die Integration Bifrost Bridge ab Version 0.27. Bitte aktualisieren und Home Assistant neu starten.",
  failed: "Keine Verbindung zu Bifrost", failedSub: "Neuer Versuch in Kürze …", noFloors: "Die Hauskarte hat noch keine Stockwerke.",
  errConfig: "Ungültige Konfiguration", errType: "Falscher Typ für „{k}“", errStyle: "Unbekannter Stil „{v}“. Erlaubt: standard, clay, diorama", errView: "view muss 3d oder 2d sein", errOpenings: "openings muss cut oder shown sein", errLang: "language muss auto, de oder en sein", errStand: "stand muss true oder false sein", errWalls: "walls muss flat, half, three_quarter oder high sein", errIcon: "icon_style muss auto, chip, bubble, drop, clay oder cube sein", errShadow: "shadow muss off, soft oder strong sein", errGlow: "glow muss true oder false sein",
  errColor: "color muss auto, light, dark oder daytime sein", errRotate: "rotate muss 0 oder 90 sein", errEntity: "protection muss eine Entitäts-ID sein", errZoom: "zoom muss eine Zahl von 1 bis 6 sein", errLights: "lights muss all oder on_only sein",
  zoomIn: "Vergrössern", zoomOut: "Verkleinern", zoomFit: "Ganze Karte zeigen ({v} %)",
  person1: "{n} Person", personN: "{n} Personen", light1: "{n} Licht", lightN: "{n} Lichter", openN: "{n} offen", allClosed: "Alles zu", kw: "{v} kW", stale: "Daten veraltet",
  alarmIn: "Alarm: {a} · {r}", alarmOnly: "Alarm: {a}", prot1: "Hülle geschützt", prot2: "Scharf · weg", trig: "Alarm ausgelöst",
  fire: "Feuer", water: "Wasser", gas: "Gas", burglar: "Einbruch",
  fullscreen: "Vollbild", settings: "Karte einstellen", close: "Schliessen", floorsAria: "Stockwerke", floorGo: "Zu {f} wechseln", mapLabel: "Live-Karte {f}",
  tabLook: "Aussehen", tabLay: "Inhalt", hStyle: "Stil", hColor: "Farbe", hRot: "Ausrichtung", hPresets: "Schnellwahl",
  cAuto: "Auto", cLight: "Hell", cDark: "Dunkel", cDaytime: "Tageszeit", rNormal: "Normal", r90: "Gedreht 90°",
  rotNote: "Gedreht hilft bei schmalen, langen Häusern im breiten Dashboard.",
  alarmNote: "Alarme (Wasser, Rauch, Gas, Einbruch) sind immer sichtbar, auch wenn alles andere aus ist.",
  reset: "Zurücksetzen", done: "Fertig", hYaml: "YAML für das Dashboard", copy: "Kopieren", copied: "Kopiert",
  yamlNote: "Änderungen hier gelten nur in diesem Browser. Für alle Geräte kopierst du das YAML in die Karte. Zurücksetzen holt die YAML-Einstellungen zurück.",
  now: "jetzt", agoS: "vor {n} s", agoM: "vor {n} min", agoH: "vor {n} h",
  open: "Offen", closed: "Zu", tilted: "Gekippt", on: "An", off: "Aus", playing: "Läuft", idle: "Bereit", locked: "Verriegelt", unlocked: "Nicht verriegelt",
  cleaning: "Reinigt", docked: "Angedockt", motion: "Bewegung", noMotion: "Keine Bewegung", presence: "Präsenz", alarmOn: "Alarm",
  pool: "Pool", jacuzzi: "Whirlpool", winHeat: "Fenster offen, Heizung an", lightIdle: "Licht an, niemand da", visitor: "Besuch", switchOn: "Einschalten", switchOff: "Ausschalten",
  air: "Lüften", ring: "Es klingelt", running: "läuft", devicesN: "{n} Geräte", below: "{f} darunter", emptyF: "leer", persShort: "{n} Pers.", openShort: "{n} offen",
  inHouse: "Im Haus", roomUnknown: "Raum unbekannt", seen: "Gesehen {a}", changed: "Geändert {a}", brightness: "Helligkeit {v} %", position: "Position {v} %",
  devPhone: "Handy", devWatch: "Uhr", devTablet: "Tablet", devOther: "Gerät",
  gateway: "Gateway", robot: "Saugroboter", blePlaced: "Bluetooth-Sensor", bleDot: "Bluetooth-Gerät",
  g_personal: "Persönlich", g_entertainment: "Unterhaltung", g_tags: "Tracker", g_health: "Gesundheit", g_household: "Haushalt", g_sensors: "Sensoren", g_mobility: "Mobilität", g_unknown: "Unbekannt",
  window: "Fenster", door: "Tür", gate: "Tor",
  lights: "Licht", temp: "Temperatur", hum: "Feuchte", power: "Strom", people: "Personen", media: "Medien",
  hView: "Ansicht", v2d: "2D", v3d: "3D", viewAria: "Ansicht: 2D oder 3D", blindsN: "Storen {n} %",
  st_standard: "Standard", sub_standard: "Das Modell in den Farben der Karte", st_clay: "Ton-Modell", sub_clay: "Mattweiss, nur Zustände haben Farbe", st_diorama: "Diorama", sub_diorama: "Kräftige Raumfarben, weisse Wände",
  hWalls: "Wände", wFlat: "Flach", wHalf: "Halb", w34: "¾", wHigh: "Hoch", dWalls: "Nur in 3D. Wände zum Betrachter bleiben halb hoch.",
  hOpen: "Türen und Fenster", oCut: "Ausgeschnitten", oShown: "In der Wand", dOpen: "Ausgeschnitten: eine Lücke in der Wand. In der Wand: die Wand bleibt ganz, Tür und Fenster sind darin.",
  hShadow: "Schatten", shPreset: "Vorlage", shOff: "Aus", shSoft: "Weich", shStrong: "Stark", lGlow: "Leuchten", dGlow: "Licht und Schein. Aus = ruhige Karte ohne Weichzeichner.",
  hStand: "Ständer", dStand: "Symbole stehen auf Ständern. Aus = sie schweben mit Schattenpunkt.",
  hIcon: "Symbole", dIcon: "Wie Geräte und Personen aussehen. Automatisch passt zum Stil.", ic_auto: "Automatisch", ic_chip: "Chip", ic_bubble: "Glas-Blase", ic_drop: "Tropfen", ic_clay: "Ton-Pin", ic_cube: "Würfel",
  dPresets: "Setzt alle Schalter unten auf einmal.", layNote: "Wähle, was die Karte zeigt. Die Farbe des Symbols ist die Farbe auf der Karte.",
  grp_people: "Personen und Bewegung", gd_people: "Wer wo ist und wo sich etwas bewegt",
  grp_light: "Licht", gd_light: "Lampen, Helligkeit und Tageslicht",
  grp_openings: "Türen, Fenster und Storen", gd_openings: "Offen ist orange, zu ist grau",
  grp_devices: "Geräte", gd_devices: "TV, Musik, Saugroboter und Strom",
  grp_radio: "Funk und Bluetooth", gd_radio: "Gateways und Bluetooth-Geräte sind blau",
  grp_info: "Werte im Raum", gd_info: "Zahlen und Hinweise unter dem Raumnamen",
  grp_map: "Karte", gd_map: "Zonen, andere Stockwerke, Massstab und Raster",
  l_people: "Personen", d_people: "Handy oder Uhr aus Bifrost, mit Name",
  l_presence: "Präsenz", d_presence: "Ruhiges Leuchten im Raum, solange jemand da ist",
  l_motion: "Bewegung", d_motion: "Grünes Leuchten am Melder und die Zeit seit der Bewegung",
  l_lights: "Lampen", d_lights: "Lampe mit Helligkeit, Licht in der echten Farbe",
  l_lightsOn: "Nur eingeschaltete Lampen", d_lightsOn: "Lampen, die aus sind, zeigt die Karte nicht",
  l_lampPct: "Helligkeit in %", d_lampPct: "Die Zahl unter der Lampe, solange sie an ist",
  l_dayNight: "Tag und Nacht", d_dayNight: "Nach der Sonne: nachts ist es draussen dunkel, helle Fenster leuchten",
  l_openings: "Türen und Fenster", d_openings: "Offen und gekippt orange, zu grau",
  l_doorPass: "Türen ohne Sensor offen zeigen", d_doorPass: "Ohne Türkontakt ein Durchgang ohne Türblatt. Aus: die Tür ist zu",
  l_covers: "Storen", d_covers: "Der Storen im Fenster, die Position im Popup",
  l_media: "TV und Musik", d_media: "Läuft etwas, ist das Symbol grün",
  l_robot: "Saugroboter", d_robot: "Fährt durch seinen Raum, zählt nie als Person",
  l_energy: "Strom", d_energy: "Blitz mit kW, wenn ein Gerät viel Strom braucht",
  l_gateways: "Gateways", d_gateways: "Jedes Gerät, das Bluetooth an Bifrost meldet",
  l_devices: "Bluetooth-Geräte", d_devices: "Bekannte Geräte als kleines blaues Symbol",
  l_unknownBle: "Unbekannte Geräte", d_unknownBle: "Kleine weisse Punkte ohne Text",
  l_chips: "Raum-Infos", d_chips: "Hinweise unter dem Raumnamen: Personen, offene Fenster, TV",
  l_roomValues: "Raumwerte", d_roomValues: "°C, kW, Bluetooth und deine Werte unter dem Raumnamen",
  l_climate: "Klima", d_climate: "Temperatur und Feuchte in der Raum-Info",
  l_waterValues: "Werte am Wasser", d_waterValues: "Temperatur, pH und Redox an Pool und Whirlpool",
  l_outdoor: "Zonen", d_outdoor: "Terrasse, Garten, Einfahrt",
  l_floors: "Andere Stockwerke", d_floors: "Kleine Karten neben dem Haus: oben die höheren, unten die tieferen. Tippen wechselt.",
  l_areaLines: "Bereichsgrenzen", d_areaLines: "Feine Punktlinie, wo eine Wand offen ist",
  l_sameScale: "Gleicher Massstab", d_sameScale: "Ein Meter ist auf jedem Stockwerk gleich lang",
  l_grid: "Raster", d_grid: "Linien alle 1 m und 0,5 m",
  lamp_ceiling: "Deckenleuchte", lamp_pendant: "Pendelleuchte", lamp_floor: "Stehleuchte", lamp_spot: "Spot", lamp_bedside: "Nachttischlampe", lamp_globe: "Kugel-Stehleuchte", fu_monitor: "Bildschirm", fu_wall_display: "Wanddisplay", fu_fireplace: "Kamin", fu_aquarium: "Aquarium", lampKind: "Leuchte: {v}", bleN: "Bluetooth {n}",
  p_home: "Wohnlich", p_safe: "Sicherheit", p_all: "Alles", p_tech: "Technik"
 },
 en: {
  waiting: "Waiting for Bifrost …", waitingSub: "The Bifrost app has not sent the house map yet. Open the house in the app and the map appears here.",
  missing: "Bifrost Bridge 0.27 is missing", missingSub: "This card needs the Bifrost Bridge integration 0.27 or newer. Please update it and restart Home Assistant.",
  failed: "No connection to Bifrost", failedSub: "Trying again shortly …", noFloors: "The house map has no floors yet.",
  errConfig: "Invalid configuration", errType: "Wrong type for \"{k}\"", errStyle: "Unknown style \"{v}\". Allowed: standard, clay, diorama", errView: "view must be 3d or 2d", errOpenings: "openings must be cut or shown", errLang: "language must be auto, de or en", errStand: "stand must be true or false", errWalls: "walls must be flat, half, three_quarter or high", errIcon: "icon_style must be auto, chip, bubble, drop, clay or cube", errShadow: "shadow must be off, soft or strong", errGlow: "glow must be true or false",
  errColor: "color must be auto, light, dark or daytime", errRotate: "rotate must be 0 or 90", errEntity: "protection must be an entity ID", errZoom: "zoom must be a number from 1 to 6", errLights: "lights must be all or on_only",
  zoomIn: "Zoom in", zoomOut: "Zoom out", zoomFit: "Show the whole map ({v} %)",
  person1: "{n} person", personN: "{n} people", light1: "{n} light", lightN: "{n} lights", openN: "{n} open", allClosed: "All closed", kw: "{v} kW", stale: "Data is stale",
  alarmIn: "Alarm: {a} · {r}", alarmOnly: "Alarm: {a}", prot1: "Perimeter armed", prot2: "Armed · away", trig: "Alarm triggered",
  fire: "Fire", water: "Water", gas: "Gas", burglar: "Break-in",
  fullscreen: "Full screen", settings: "Card settings", close: "Close", floorsAria: "Floors", floorGo: "Go to {f}", mapLabel: "Live map {f}",
  tabLook: "Look", tabLay: "Content", hStyle: "Style", hColor: "Colour", hRot: "Orientation", hPresets: "Quick choice",
  cAuto: "Auto", cLight: "Light", cDark: "Dark", cDaytime: "Time of day", rNormal: "Normal", r90: "Turned 90°",
  rotNote: "Turning helps with long, narrow houses on a wide dashboard.",
  alarmNote: "Alarms (water, smoke, gas, break-in) are always visible, even when everything else is off.",
  reset: "Reset", done: "Done", hYaml: "YAML for the dashboard", copy: "Copy", copied: "Copied",
  yamlNote: "Changes here only apply in this browser. For all devices, copy the YAML into the card. Reset brings back the YAML settings.",
  now: "now", agoS: "{n} s ago", agoM: "{n} min ago", agoH: "{n} h ago",
  open: "Open", closed: "Closed", tilted: "Tilted", on: "On", off: "Off", playing: "Playing", idle: "Idle", locked: "Locked", unlocked: "Unlocked",
  cleaning: "Cleaning", docked: "Docked", motion: "Motion", noMotion: "No motion", presence: "Presence", alarmOn: "Alarm",
  pool: "Pool", jacuzzi: "Jacuzzi", winHeat: "Window open, heating on", lightIdle: "Light on, nobody there", visitor: "Visitor", switchOn: "Switch on", switchOff: "Switch off",
  air: "Air the room", ring: "Doorbell", running: "playing", devicesN: "{n} devices", below: "{f} below", emptyF: "empty", persShort: "{n} ppl", openShort: "{n} open",
  inHouse: "In the house", roomUnknown: "Room unknown", seen: "Seen {a}", changed: "Changed {a}", brightness: "Brightness {v} %", position: "Position {v} %",
  devPhone: "Phone", devWatch: "Watch", devTablet: "Tablet", devOther: "Device",
  gateway: "Gateway", robot: "Robot vacuum", blePlaced: "Bluetooth sensor", bleDot: "Bluetooth device",
  g_personal: "Personal", g_entertainment: "Entertainment", g_tags: "Trackers", g_health: "Health", g_household: "Household", g_sensors: "Sensors", g_mobility: "Mobility", g_unknown: "Unknown",
  window: "Window", door: "Door", gate: "Gate",
  lights: "Light", temp: "Temperature", hum: "Humidity", power: "Power", people: "People", media: "Media",
  hView: "View", v2d: "2D", v3d: "3D", viewAria: "View: 2D or 3D", blindsN: "Blinds {n} %",
  st_standard: "Standard", sub_standard: "The model in the colours of the map", st_clay: "Clay model", sub_clay: "Matt white, only states have colour", st_diorama: "Diorama", sub_diorama: "Strong room colours, white walls",
  hWalls: "Walls", wFlat: "Flat", wHalf: "Half", w34: "¾", wHigh: "High", dWalls: "Only in 3D. Walls toward you stay half high.",
  hOpen: "Doors and windows", oCut: "Cut out", oShown: "In the wall", dOpen: "Cut out: a gap in the wall. In the wall: the wall stays whole, the door and the window are in it.",
  hShadow: "Shadow", shPreset: "Preset", shOff: "Off", shSoft: "Soft", shStrong: "Strong", lGlow: "Glow", dGlow: "Light and shine. Off = a calm map without blur.",
  hStand: "Stand", dStand: "Symbols stand on a pole. Off = they float with a shadow dot.",
  hIcon: "Symbols", dIcon: "How devices and people look. Automatic fits the style.", ic_auto: "Automatic", ic_chip: "Chip", ic_bubble: "Glass bubble", ic_drop: "Drop", ic_clay: "Clay pin", ic_cube: "Cube",
  dPresets: "Sets all switches below at once.", layNote: "Choose what the map shows. The colour of the symbol is its colour on the map.",
  grp_people: "People and motion", gd_people: "Who is where and where something moves",
  grp_light: "Light", gd_light: "Lamps, brightness and daylight",
  grp_openings: "Doors, windows and blinds", gd_openings: "Open is orange, closed is grey",
  grp_devices: "Devices", gd_devices: "TV, music, robot vacuum and power",
  grp_radio: "Radio and Bluetooth", gd_radio: "Gateways and Bluetooth devices are blue",
  grp_info: "Values in the room", gd_info: "Numbers and notes under the room name",
  grp_map: "Map", gd_map: "Zones, other floors, scale and grid",
  l_people: "People", d_people: "Phone or watch from Bifrost, with name",
  l_presence: "Presence", d_presence: "Calm glow in the room while someone is there",
  l_motion: "Motion", d_motion: "Green glow at the sensor and the time since the motion",
  l_lights: "Lamps", d_lights: "Lamp with brightness, light in its real colour",
  l_lightsOn: "Only lamps that are on", d_lightsOn: "The map does not show lamps that are off",
  l_lampPct: "Brightness in %", d_lampPct: "The number under the lamp while it is on",
  l_dayNight: "Day and night", d_dayNight: "By the sun: outside is dark at night, lit windows glow",
  l_openings: "Doors and windows", d_openings: "Open and tilted orange, closed grey",
  l_doorPass: "Show doors without a sensor open", d_doorPass: "Without a door contact a passage without a leaf. Off: the door is closed",
  l_covers: "Blinds", d_covers: "The blind in the window, its position in the popup",
  l_media: "TV and music", d_media: "While something plays, the symbol is green",
  l_robot: "Robot vacuum", d_robot: "Moves through its room, never counts as a person",
  l_energy: "Power", d_energy: "Bolt with kW while a device uses much power",
  l_gateways: "Gateways", d_gateways: "Every device that reports Bluetooth to Bifrost",
  l_devices: "Bluetooth devices", d_devices: "Known devices as a small blue symbol",
  l_unknownBle: "Unknown devices", d_unknownBle: "Small white dots without text",
  l_chips: "Room info", d_chips: "Notes under the room name: people, open windows, TV",
  l_roomValues: "Room values", d_roomValues: "°C, kW, Bluetooth and your values under the room name",
  l_climate: "Climate", d_climate: "Temperature and humidity in the room info",
  l_waterValues: "Values at the water", d_waterValues: "Temperature, pH and redox at pool and jacuzzi",
  l_outdoor: "Zones", d_outdoor: "Terrace, garden, driveway",
  l_floors: "Other floors", d_floors: "Small maps next to the house: higher floors at the top, lower ones at the bottom. Tap to change.",
  l_areaLines: "Area borders", d_areaLines: "Fine dotted line where a wall is open",
  l_sameScale: "Same scale", d_sameScale: "A metre is as long on every floor",
  l_grid: "Grid", d_grid: "Lines every 1 m and 0.5 m",
  lamp_ceiling: "Ceiling lamp", lamp_pendant: "Pendant", lamp_floor: "Floor lamp", lamp_spot: "Spot", lamp_bedside: "Bedside lamp", lamp_globe: "Globe floor lamp", fu_monitor: "Monitor", fu_wall_display: "Wall display", fu_fireplace: "Fireplace", fu_aquarium: "Aquarium", lampKind: "Lamp: {v}", bleN: "Bluetooth {n}",
  p_home: "Homely", p_safe: "Security", p_all: "Everything", p_tech: "Technology"
 }
};

/* ================= small helpers ================= */
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const num = (v, a, b, d) => { const n = typeof v === "number" ? v : (typeof v === "string" && v.trim() !== "" ? Number(v) : NaN); return Number.isFinite(n) ? clamp(n, a, b) : d; };
const str = (v, n) => typeof v === "string" ? v.slice(0, n || 80) : (typeof v === "number" && Number.isFinite(v) ? String(v) : "");
const EID_RE = /^[a-z0-9_]+\.[a-z0-9_]+$/;
const validEid = v => typeof v === "string" && v.length <= 255 && EID_RE.test(v) ? v : null;
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const lc = s => String(s || "").trim().toLowerCase();
const hash = s => { let h = 0; for (const ch of String(s)) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return h; };
const HEX_RE = /^#[0-9a-f]{6}$/i;
const toHex = a => "#" + a.map(v => clamp(Math.round(v), 0, 255).toString(16).padStart(2, "0")).join("");
const mixHex = (a, b, t) => { if (!HEX_RE.test(a) || !HEX_RE.test(b)) return t > 0.5 ? b : a; const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); const x = p(a), y = p(b); return toHex(x.map((v, i) => v + (y[i] - v) * clamp(t, 0, 1))); };

/* current card context while a card renders (rendering is synchronous, so this is safe) */
let X = null;
let ICS = 1;
const tx = (k, v) => { const L = X && TX[X.lang] ? TX[X.lang] : TX.en; let s = own(L, k) ? L[k] : (own(TX.en, k) ? TX.en[k] : k); if (v) for (const n in v) s = s.split("{" + n + "}").join(String(v[n])); return s; };
const f1 = v => { const s = (Math.round(v * 10) / 10).toFixed(1); return X && X.lang === "de" ? s.replace(".", ",") : s; };
const agoTxt = s => s < 20 ? tx("now") : s < 90 ? tx("agoS", { n: Math.round(s) }) : s < 5400 ? tx("agoM", { n: Math.round(s / 60) }) : tx("agoH", { n: Math.round(s / 3600) });

/* ================= glyphs (24×24, white, recoloured on demand) ================= */
const GL = { /* 0.42: one line symbol set – 24 grid, 1.8 stroke, round ends; drawn in one colour (#fff = the colour) */
 person: '<circle cx="12" cy="8" r="3.4"/><path d="M5.5 19.5c.9-3.7 3.5-5.7 6.5-5.7s5.6 2 6.5 5.7"/>',
 phone: '<rect x="7.5" y="3" width="9" height="18" rx="2.2"/><path d="M11 17.6h2"/>',
 watch: '<rect x="7" y="7" width="10" height="10" rx="3"/><path d="M9 7V3.5h6V7M9 17v3.5h6V17"/>',
 tablet: '<rect x="4.5" y="4" width="15" height="16" rx="2.2"/><path d="M11 17h2"/>',
 motion: '<circle cx="12" cy="17" r="1.7"/><path d="M8.6 13.6a4.8 4.8 0 0 1 6.8 0M6.1 11.1a8.3 8.3 0 0 1 11.8 0M3.6 8.6a11.8 11.8 0 0 1 16.8 0"/>',
 presence: '<circle cx="12" cy="9" r="2.8"/><path d="M7.5 18.5c.7-2.8 2.4-4.3 4.5-4.3s3.8 1.5 4.5 4.3M5 6.5a9 9 0 0 0 0 8M19 6.5a9 9 0 0 1 0 8"/>',
 bulb: '<path d="M9.3 18h5.4M10.2 21h3.6M12 3.2a5.6 5.6 0 0 1 3.4 10c-.6.5-.9 1.2-.9 1.9V16h-5v-.9c0-.7-.3-1.4-.9-1.9A5.6 5.6 0 0 1 12 3.2z"/>',
 spot: '<path d="M6.5 4.5h11l-2.3 5H8.8z"/><path d="M12 13v7M8.6 13.4l-2.4 5.8M15.4 13.4l2.4 5.8"/>',
 window: '<rect x="5" y="3.5" width="14" height="17" rx="1.6"/><path d="M12 3.5v17M5 12h14"/>',
 door: '<path d="M6.5 20.5V3.5h11v17M4 20.5h16"/><circle cx="14.3" cy="12.4" r=".9" fill="#fff"/>',
 lock: '<rect x="6" y="10.5" width="12" height="9.5" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5M12 14.2v2"/>',
 unlock: '<rect x="6" y="10.5" width="12" height="9.5" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 6.6-1.6M12 14.2v2"/>',
 tv: '<rect x="3" y="4.5" width="18" height="12.5" rx="2"/><path d="M8.5 20.5h7"/>',
 music: '<rect x="6.5" y="3" width="11" height="18" rx="2.6"/><circle cx="12" cy="14" r="3"/><circle cx="12" cy="7.4" r=".9" fill="#fff"/>',
 thermo: '<path d="M10 14.6V5.2a2 2 0 0 1 4 0v9.4a3.6 3.6 0 1 1-4 0z"/><path d="M12 9.5v7.2"/>',
 drop: '<path d="M12 3.5s-6 6.8-6 10.9a6 6 0 0 0 12 0C18 10.3 12 3.5 12 3.5z"/>',
 blind: '<path d="M4 4h16M5.5 7.6h13M5.5 10.8h13M5.5 14h13M12 14v3.6"/><circle cx="12" cy="19.2" r="1.3"/>',
 robot: '<circle cx="12" cy="12" r="8"/><path d="M7.5 9.5h9"/><circle cx="12" cy="14" r="1.6"/>',
 bt: '<path d="M7 7.5l9.5 9-4.5 4.2V3.3l4.5 4.2-9.5 9"/>',
 bolt: '<path d="M13.5 2.5L5.5 13.5h5.6l-1.1 8 8-11h-5.6z"/>',
 alert: '<path d="M12 3.5 21 19.5H3z"/><path d="M12 9.5v4.5"/><circle cx="12" cy="16.9" r=".9" fill="#fff"/>',
 tree: '<path d="M12 3l6 8h-3l4 5H5l4-5H6zM12 16v5"/>',
 grid: '<path d="M4 4h16v16H4zM4 12h16M12 4v16"/>',
 info: '<rect x="4" y="5" width="16" height="14" rx="3"/><path d="M8 10h8M8 14h5"/>',
 play: '<path d="M9 7l8 5-8 5z" fill="#fff"/>',
 fire: '<path d="M12 2.5c.8 3.6 5.5 5.6 5.5 10.6a5.5 5.5 0 0 1-11 0c0-2.7 1.6-4.4 2.7-5.4.3 1.7 1 2.8 2.1 3.2-.3-3.2.2-5.9.7-8.4z"/>',
 gas: '<path d="M7 18.5a4.2 4.2 0 0 1-.7-8.3A5.7 5.7 0 0 1 17.3 9a4.6 4.6 0 0 1 .4 9.5zM9 21h6"/>',
 burglar: '<rect x="4" y="4" width="16" height="16" rx="1.5"/><path d="M4 12l5-2.5 2.2 4 3.3-3 5.5 3.5M11.2 13.5l-1 6.5"/>',
 bell: '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15zM10 21h4"/>',
 moon: '<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/>',
 shieldLock: '<path d="M12 3l7 3v5.6c0 4.4-2.9 7.9-7 9.4-4.1-1.5-7-5-7-9.4V6z"/><path d="M9 12l2.2 2.2L15.2 10"/>',
 car: '<path d="M5 15.5V12l2-4.5h10l2 4.5v3.5M5 15.5h14M5 15.5v2.5M19 15.5v2.5"/><circle cx="8" cy="12.8" r=".9" fill="#fff"/><circle cx="16" cy="12.8" r=".9" fill="#fff"/>',
 gateway: '<path d="M12 12.6V20.5M9 20.5h6"/><circle cx="12" cy="10.6" r="1.7"/><path d="M8.6 7.4a4.8 4.8 0 0 1 6.8 0M6.1 4.9a8.3 8.3 0 0 1 11.8 0"/>',
 garage: '<path d="M3.5 10.5 12 4l8.5 6.5v10h-17z"/><path d="M7 13h10M7 16h10M7 19h10"/>',
 led: '<path d="M3.5 17.5h17M6 17.5v-2M10 17.5v-2M14 17.5v-2M18 17.5v-2M5 11.5c2-2 4-2 6 0s4 2 6 0"/>',
 spot: '<path d="M8 4.5h8l-1.5 5h-5zM12 12.5v1.5M7.5 15.5l-1 1M16.5 15.5l1 1M12 17.5v3"/>',
 plug: '<path d="M9 3v4M15 3v4M6.5 7h11v3.2a5.5 5.5 0 0 1-11 0zM12 15.7V21"/>',
 key: '<circle cx="8" cy="8" r="4"/><path d="M11 11l8.5 8.5M16 16l2-2M18.3 18.3l1.6-1.6"/>',
 tag: '<circle cx="12" cy="12" r="7.5"/><circle cx="12" cy="12" r="2.2"/>',
 unknown: '<circle cx="12" cy="12" r="8.2" stroke-dasharray="2.2 2.6"/><path d="M9.9 9.6a2.2 2.2 0 1 1 3 2c-.6.3-.9.8-.9 1.4v.5"/><circle cx="12" cy="16.4" r=".9" fill="#fff"/>',
 stairs: '<path d="M4 20h4v-4h4v-4h4V8h4"/>',
};
const GLW = c0 => `fill="none" stroke="${c0}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"`;
const glyph = (n, size, col) => own(GL, n) ? `<g transform="scale(${(size / 24).toFixed(3)}) translate(-12,-12)" ${GLW(col || "#fff")}>${col ? GL[n].replace(/#fff/g, col) : GL[n]}</g>` : "";
const icoSVG = (n, col) => own(GL, n) ? `<svg viewBox="0 0 24 24" aria-hidden="true"><g ${GLW(col || "currentColor")} stroke-width="1.8">${GL[n].replace(/#fff/g, col || "currentColor")}</g></svg>` : "";
/* 0.36.4: does a pump, filter or heater run? Also Vistapool: a select or status sensor ("running", "filtering", "heating" …) or a power sensor above 5 W */
function wetOn(x) { if (!x) return false; const st = String(x.state || "").toLowerCase(), v = parseFloat(st); if (Number.isFinite(v)) return v > 5; return ["on", "running", "run", "filtering", "filtration", "heating", "heat", "active", "true"].includes(st); }
/* 0.36.4: daylight 0 … 1 from the sun's elevation and the weather (fog, clouds, rain and snow make it darker) */
function daylight(hass, wc) {
 const st = hass && hass.states ? hass.states : {}, nv = e => { const x = e && st[e], v = x ? parseFloat(x.state) : NaN; return Number.isFinite(v) ? v : null; };
 wc = wc || {}; const lux = nv(wc.lux), rad = nv(wc.radiation), pv = nv(wc.pv);
 if (lux != null) return Math.max(0, Math.min(1, Math.log10(Math.max(0, lux) + 1) / 4)); /* measured first: 100 lx = 0.5 */
 if (rad != null) return Math.max(0, Math.min(1, Math.log10(Math.max(0, rad) + 1) / Math.log10(401)));
 const sun = st["sun.sun"], el = sun && sun.attributes && typeof sun.attributes.elevation === "number" ? sun.attributes.elevation : (sun && sun.state === "below_horizon" ? -10 : 20);
 const base = Math.max(0, Math.min(1, (el + 4) / 12)), wk = wc.weather || Object.keys(st).find(e => e.startsWith("weather.")), ws = wk ? String(st[wk].state || "").toLowerCase() : "";
 const f = /fog|mist|haze/.test(ws) ? 0.6 : /snow|hail/.test(ws) ? 0.8 : /rain|pour|lightning/.test(ws) ? 0.72 : /cloudy|overcast/.test(ws) ? 0.85 : 1;
 const d = base * f; return pv != null && pv > 20 && d < 0.5 ? 0.5 : d; /* the panels produce: it is day */
}
const ICO = {
 fs: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 8V3h5M12 3h5v5M17 12v5h-5M8 17H3v-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
 gear: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h4M12 17h8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="16" cy="7" r="2.4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="10" cy="17" r="2.4" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
 x: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
 ck: '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#041018" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>',
 auto: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18z" fill="currentColor"/><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
 light: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5" fill="currentColor"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
 dark: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" fill="currentColor"/></svg>',
 daytime: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 17h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><path d="M7 17a5 5 0 0 1 10 0z" fill="currentColor"/><path d="M12 5v3M5.6 9.6l1.8 1.4M18.4 9.6l-1.8 1.4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
};

/* ================= colours and styles ================= */
/* 0.42: colour = state, shape = device. Exactly 6 state colours, one meaning each; everything calm is grey.
   Room colours (areas) and materials (water, glass, wood) are not states. */
const STATE = {
 light: { people: "#00a88a", motion: "#3aa300", open: "#f06a00", lightc: "#ffab00", radio: "#3b5bff", alert: "#e0005a", calm: "#8b91a1" },
 dark: { people: "#1de9b6", motion: "#a6ff3b", open: "#ff9a1f", lightc: "#ffc35c", radio: "#7391ff", alert: "#ff2d78", calm: "#5d6478" }
};
/* what each thing on the map shows, and in which state colour (a test checks this table against the drawing code) */
const STATE_USE = {
 person:"people", visitor:"people", doorbell:"people", car:"people", asleep:"people",
 motion:"motion", presence:"motion", media:"motion", robot:"motion", pump:"motion",
 door:"open", window:"open", gate:"open", blind:"open", unlocked:"open",
 lamp:"lightc", led:"lightc",
 receiver:"radio", bluetooth:"radio", cloud:"radio",
 alarm:"alert", protect:"alert", heatOpen:"alert", lightIdle:"alert", air:"alert", unknownAway:"alert", silent:"alert"
};
const NEON = {
 dark: { blue: "#4d8dff", cyan: "#00e5ff", lime: "#39ff6a", mag: "#ff2bd6", orange: "#ff9a1f", red: "#ff4d6d", teal: "#1de9b6", violet: "#b86bff", yellow: "#ffe14d", grey: "#8a90a8", shut: "#8f9bbd" },
 light: { blue: "#2f6bff", cyan: "#009fd1", lime: "#1fae2c", mag: "#e0008f", orange: "#f57200", red: "#e8173a", teal: "#00a38c", violet: "#8a2be2", yellow: "#c99700", grey: "#7c8296", shut: "#76819a" }
};
const ISO_D = { card: "#0a0b14", ground: "#06070c", floor: "#141829", out: "#0e1420", wall: "rgba(130,155,255,.16)", wallHi: "#a9bbff", text: "#eef1ff", sec: "#9097b8", chip: "rgba(255,255,255,.06)", line: "rgba(255,255,255,.09)", glass: "rgba(16,20,36,.66)", glassline: "rgba(255,255,255,.14)", pop: "#121626", grid: "rgba(140,165,255,.07)", tint: .12, shade: "rgba(0,0,0,.5)" };
const ISO_L = { card: "#f3f5fb", ground: "#e6eaf4", floor: "#ffffff", out: "#e9f0e6", wall: "rgba(43,53,85,.1)", wallHi: "#2b3555", text: "#141826", sec: "#5d6478", chip: "rgba(20,24,38,.05)", line: "rgba(20,24,38,.1)", glass: "rgba(255,255,255,.8)", glassline: "rgba(20,24,38,.12)", pop: "#ffffff", grid: "rgba(47,107,255,.06)", tint: .1, shade: "rgba(30,40,80,.2)" };
const STYLES = {
 aurora: { proj: "flat", glow: true, mat: true,
  dark: { card: "#0b0d17", ground: "#06070d", floor: "#141927", out: "#0d121a", wall: "#3a4470", wallHi: "#8ea4ff", text: "#eef1ff", sec: "#9097b8", chip: "rgba(255,255,255,.06)", line: "rgba(255,255,255,.09)", glass: "rgba(16,20,36,.62)", glassline: "rgba(255,255,255,.14)", pop: "#121626", grid: "rgba(140,165,255,.06)", tint: .10, shade: "rgba(0,0,0,.55)" },
  light: { card: "#ffffff", ground: "#e7ebf5", floor: "#fbfcff", out: "#edf3ea", wall: "#2b3352", wallHi: "#2b3352", text: "#141826", sec: "#5d6478", chip: "rgba(20,24,38,.05)", line: "rgba(20,24,38,.1)", glass: "rgba(255,255,255,.78)", glassline: "rgba(20,24,38,.12)", pop: "#ffffff", grid: "rgba(47,107,255,.06)", tint: .09, shade: "rgba(30,40,80,.18)" } },
 iso: { proj: "iso", glow: true, dark: ISO_D, light: ISO_L },
};
/* 0.48: exactly 3 styles, each in 3D (default) and 2D – Standard (the model in the colours of the preset), Clay model and Diorama.
   MAP_STYLES = housemap.MAP_STYLES, STATUS_KEYS = housemap.STATUS_KEYS, WALL_MODES / OPENINGS = housemap (a test checks this).
   Old YAML names (signal, glass, modell, stockwerke, rueckblick, aurora, glas) open as Standard. */
const MAP_STYLES = ["standard", "clay", "diorama"];
const OLD_STYLES = ["signal", "glass", "aurora", "glas", "modell", "stockwerke", "rueckblick"];
const VIEWS = ["3d", "2d"];
const OPENINGS = ["cut", "shown"];
const styleOf = n => MAP_STYLES.includes(n) ? n : OLD_STYLES.includes(n) ? "standard" : null;
/* 0.46: Diorama and Clay model are a look of their own (0.48: in 3D and in 2D); Standard = the colours of the preset.
   WALL_MODES = housemap.WALL_MODES, FURN_H = housemap.FURN_H, PIN_* = housemap.PIN_* (a test checks this) */
const LOOKS = { diorama: { tint: true, glow: false, solid: true, simple: true }, clay: { tint: false, glow: false, solid: true, simple: true } };
const LOOK_ICON = { diorama: "drop", clay: "clay" };
const WALL_MODES = ["flat", "half", "three_quarter", "high"];
/* furniture heights in metres (cupboard = the wall height); pool, pergola, jacuzzi and car are no furniture for a pin */
const FURN_H = { sideboard: 0.8, shelf: 1.9, kitchen: 0.92, island: 0.92, table: 0.75, sofa: 0.8, sofa_corner: 0.8, bed: 0.5, wardrobe: 2, desk: 0.75, bath: 0.55, shower: 0.25, wc: 0.4, sink: 0.85, tv: 0.5, nightstand: 0.5, mirror: 0.6 };
const PIN_HEAD = 1.55, PIN_PERSON = 1.75, PIN_MIN = 0.45;
/* 0.46: wall top in metres – flat 0.2 m, half = the cut height (0.42 × wall), 0.48: three_quarter = 0.75 × wall, high = the full wall;
   walls toward the viewer stay half */
const wallTop = (mode, front, wh) => mode === "flat" ? 0.2 : front ? wh * 0.42 : mode === "high" ? wh : mode === "three_quarter" ? wh * 0.75 : wh * 0.42;
/* 0.46: pin rule – the foot stands on the furniture under the point; every head is at one height, at least 0.45 m above the foot */
function furnTop(F, x, y) {
 let z = 0; (F.furn || []).forEach(u => { const r = u.r, hm = u.kind === "cupboard" ? F.wh / 0.42 : FURN_H[u.kind]; if (!hm) return;
  if (x >= r[0] && x <= r[0] + r[2] && y >= r[1] && y <= r[1] + r[3]) z = Math.max(z, hm); });
 return z;
}
const pinHead = (foot, person) => Math.max(person ? PIN_PERSON : PIN_HEAD, foot + PIN_MIN);
/* a pin is never in a wall: a point closer than 0.25 m to a wall moves away from it, into the room */
const PIN_GAP = 0.25;
function pinNudge(walls, x, y) {
 walls.forEach(g => { const dx = g[2] - g[0], dy = g[3] - g[1], L2 = dx * dx + dy * dy || 1e-9, u = Math.max(0, Math.min(1, ((x - g[0]) * dx + (y - g[1]) * dy) / L2)), cx = g[0] + u * dx, cy = g[1] + u * dy, d = Math.hypot(x - cx, y - cy);
  if (d >= PIN_GAP) return; const nx = d > 1e-6 ? (x - cx) / d : -dy / Math.sqrt(L2), ny = d > 1e-6 ? (y - cy) / d : dx / Math.sqrt(L2); x = cx + nx * PIN_GAP; y = cy + ny * PIN_GAP; });
 return [x, y];
}
const STATUS_KEYS = ["people", "temp", "hum", "light", "motion", "open", "media", "air", "power", "blinds"];
const STATUS_DEFAULT = ["people", "light", "open"];
const tok = (style, mode) => {
 const c = Object.assign({}, NEON[mode], STYLES[style][mode], { mode });
 /* 0.35: the owner's colours; tokens of their own so the neon palette stays for everything else */
 c.door = c.shut; c.win = c.shut; c.furn = c.grey; c.stair = c.grey; c.perg = c.grey; /* 0.42: calm things are grey */ c.glowc = "#ffbf66"; Object.assign(c, STATE[mode]); c.motionc = c.motion; c.peoplec = c.people; /* 0.42 */
 c.out = mode === "dark" ? "#2a3a32" : "#bccdbf"; c.zline = mode === "dark" ? "#86a893" : "#6d8a74"; /* 0.51: zones – a calm green-grey, the same as the app */
 const o = (X && X.colors && X.colors[mode]) || {}, iso = STYLES[style].proj !== "flat";
 if (o.walls) { c.wallHi = o.walls; c.wall = iso && !pf().solid ? o.walls + "33" : o.walls; } /* 0.40: solid walls stay opaque in 3D */
 if (o.floors) c.floor = o.floors;
 if (o.outside) c.out = o.outside;
 if (o.doors) c.door = o.doors;
 if (o.windows) c.win = o.windows;
 if (o.furniture) c.furn = o.furniture;
 if (o.stairs) c.stair = o.stairs;
 if (o.glow) c.glowc = o.glow;
 if (o.motion) c.motionc = o.motion;
 if (o.people) c.peoplec = o.people;
 if (o.pergola) c.perg = o.pergola; /* 0.36.6 */
 if (X && X.look === "clay") Object.assign(c, CLAY[mode]); /* 0.46: Clay model – matt white, only states have colour */
 if (X && X.look === "diorama") Object.assign(c, mode === "dark" ? { wall: "#e8ecf2", wallHi: "#e8ecf2" } : { wall: "#ffffff", wallHi: "#ffffff" }); /* 0.46: Diorama – white walls */
 return c;
};
/* 0.40: map presets (Bifrost app → Map → Colours) – the same three looks as the app, in every style incl. 3D "Model" */
const CLAY = { light: { floor: "#f3f1ec", wall: "#ffffff", wallHi: "#ffffff", furn: "#e4e1da", stair: "#e4e1da", perg: "#e4e1da", door: "#d8d4cc", win: "#cfd6dc", out: "#c9c5ba", grey: "#b9b5ad" },
 dark: { floor: "#3a3d44", wall: "#575b63", wallHi: "#6a6e77", furn: "#4a4e56", stair: "#4a4e56", perg: "#4a4e56", door: "#5d6169", win: "#5f6873", out: "#3f433f", grey: "#767a83" } };
const PRESET_FLAGS = { neon: { tint: false, glow: true, solid: false, simple: false }, white: { tint: true, glow: false, solid: true, simple: true }, grey: { tint: false, glow: false, solid: true, simple: true } };
const pf = () => (X && X.look && LOOKS[X.look]) || PRESET_FLAGS[(X && X.colors && X.colors.preset) || "neon"] || PRESET_FLAGS.neon; /* 0.46: a 3D look wins over the preset */
/* 0.44: icon designs – the same lists as housemap.ICON_STYLES / ICON_AUTO (a test checks this).
   The card YAML icon_style wins; then the app setting (Map → Colours → Icon style); "auto" follows the look. */
const ICON_STYLES = ["auto", "chip", "bubble", "drop", "clay", "cube"];
const ICON_AUTO = { neon: "chip", white: "drop", grey: "clay" };
const icStyle = () => { const y = X && X.iconYaml, m = X && X.colors && X.colors.icon_style;
 if (y && y !== "auto" && ICON_STYLES.includes(y)) return y;
 if (m && m !== "auto" && ICON_STYLES.includes(m)) return m;
 if (X && X.look && LOOK_ICON[X.look]) return LOOK_ICON[X.look]; /* 0.46: Diorama = drop, Clay model = clay pin */
 return ICON_AUTO[(X && X.colors && X.colors.preset) || "neon"] || "chip"; };
/* 0.40: soft shadows like a model house (Bifrost app → Map → Colours): 0 = off, 1 = soft, 1.7 = strong */
const SHADOW_K = { off: 0, soft: 1, strong: 1.7 };
/* 0.45: the card can set its own shadow (map bar / YAML shadow:); else the preset of the app */
const shK = () => SHADOW_K[(X && X.shadowOv) || (X && X.colors && X.colors.shadow) || "off"] || 0;
/* 0.45: "Glow" off = no blur and no shine: elements with the blur filter are left out */
const glowOn = () => pf().glow && !(X && X.glowOff);
const noGlow = h => X && X.glowOff ? h.replace(/<filter id="[A-Za-z0-9]*(?:bl|bl2|blob)"[^>]*>.*?<\/filter>/g, "").replace(/<(?:line|path|polygon|circle|ellipse|rect)\b[^>]*filter="url\(#[A-Za-z0-9]*bl2?\)"[^>]*\/>/g, "") : h;
/* 0.40: "simple" looks (Light, Grey) – calm like a picture book: no technical layers, no weather, no values;
   everything in a room takes the room colour (Light) or one grey (Grey); devices are white pins */
const SIMPLE_OFF = { chips: false, covers: false, devices: false, unknownBle: false, gateways: false, grid: false, areaLines: false, climate: false, roomValues: false, waterValues: false, lampPct: false, energy: false };
const lay = L => pf().simple ? Object.assign({}, L, SIMPLE_OFF) : L;
const floorTint = (c, col) => mixHex(c.mode === "dark" ? "#1e222a" : "#ffffff", col, X && X.look === "diorama" ? (c.mode === "dark" ? .62 : .58) : c.mode === "dark" ? .34 : .26); /* 0.46: Diorama = strong room colours */
/* the colour of things in a room: Light = a deeper tone of the room colour, Grey = one grey */
function roomTone(c, F, x, y) {
 if (!pf().tint) return c.furn;
 const rid = roomAtF(F, x, y), r = rid && F.byId[rid]; if (!r || !c[r.col]) return c.furn;
 return mixHex(floorTint(c, c[r.col]), c[r.col], c.mode === "dark" ? .4 : .3);
}
/* the colour of a room name: Light = a dark tone of the room colour, Grey and Neon = the text colour */
const nameTone = (c, r) => pf().tint && !r.out && c[r.col] ? mixHex(c[r.col], c.mode === "dark" ? "#ffffff" : "#000000", c.mode === "dark" ? .45 : .35) : c.text;
let RC = null; /* room tone of the piece of furniture that is drawn now (simple looks only) */
const ROOM_COLS = ["violet", "orange", "cyan", "blue", "lime", "teal", "mag", "yellow"];
const BLE_COL = { personal: "violet", entertainment: "mag", tags: "cyan", sensors: "lime", household: "orange", health: "red", mobility: "yellow" };
const ALARM_DC = { smoke: "fire", moisture: "water", gas: "gas", carbon_monoxide: "gas", tamper: "burglar" };
const ALG = { water: "alert", fire: "fire", gas: "gas", burglar: "burglar" };

const LAYERS = [
 ["people", [["people", "person", "people", true], ["presence", "presence", "motion", true], ["motion", "motion", "motion", true]]],
 ["light", [["lights", "bulb", "lightc", true], ["lampPct", "bulb", "lightc", true], ["dayNight", "moon", "calm", true]]],
 ["openings", [["openings", "window", "open", true], ["doorPass", "door", "open", true], ["covers", "blind", "open", true]]],
 ["devices", [["media", "tv", "motion", true], ["robot", "robot", "motion", true], ["energy", "bolt", "calm", true]]],
 ["radio", [["gateways", "gateway", "radio", true], ["devices", "bt", "radio", true], ["unknownBle", "bt", "calm", false]]],
 ["info", [["chips", "info", "calm", true], ["roomValues", "info", "calm", true], ["climate", "thermo", "calm", false], ["waterValues", "drop", "calm", true]]],
 ["map", [["outdoor", "tree", "calm", true], ["floors", "stairs", "calm", true], ["areaLines", "grid", "calm", true], ["sameScale", "grid", "calm", true], ["grid", "grid", "calm", false]]]
];
const LAYLIST = LAYERS.flatMap(g => g[1]);
const LAYKEYS = LAYLIST.map(l => l[0]);
const DEF_HIDE = LAYLIST.filter(l => !l[3]).map(l => l[0]);
const PRESETS = [
 ["p_home", ["people", "presence", "motion", "lights", "openings", "media", "chips", "outdoor", "floors", "covers"]],
 ["p_safe", ["people", "presence", "motion", "openings", "outdoor", "chips", "floors"]],
 ["p_all", LAYKEYS.slice()],
 ["p_tech", ["people", "presence", "motion", "devices", "gateways", "robot", "grid", "energy", "openings", "chips", "outdoor", "floors"]]
];

/* ================= data from the bridge: validate, clamp, cap ================= */
const CO = v => num(v, -100, 200, 0);
const SZ = v => num(v, 0.05, 300, 0.05);
function cleanFloor(f) {
 if (!f || typeof f !== "object") return null;
 let budget = 240;
 const rooms = [];
 for (const r of (Array.isArray(f.rooms) ? f.rooms : []).slice(0, 240)) {
  if (!r || typeof r !== "object" || budget <= 0) continue;
  const rects = (Array.isArray(r.rects) ? r.rects : []).filter(q => Array.isArray(q) && q.length >= 4).slice(0, budget).map(q => [CO(q[0]), CO(q[1]), SZ(q[2]), SZ(q[3])]);
  if (!rects.length) continue;
  budget -= rects.length;
  rooms.push({ area: str(r.area, 80), rects, out: r.outside === true, temp: r.temp === "none" ? "none" : validEid(r.temp), hum: r.hum === "none" ? "none" : validEid(r.hum), /* 0.36.6: "none" = show nothing */ vals: (Array.isArray(r.values) ? r.values : []).slice(0, 6).map(validEid).filter(Boolean),
   /* 0.45: up to 3 values of the status line (none = the default line) */
   status: Array.isArray(r.status) ? [...new Set(r.status.filter(k0 => STATUS_KEYS.includes(k0)))].slice(0, 3) : null });
 }
 const al = f.align && typeof f.align === "object" ? f.align : {};
 const turn = ((Math.round(num(al.turn, -3600, 3600, 0) / 90) * 90) % 360 + 360) % 360;
 /* width of a door or window in metres when none is set – the same defaults as the app (housemap.default_len) */
 const defLen = m => m.kind === "window" ? 1.2 : (m.contact === "garage_door" || m.opening === "gate") ? 2.5 : m.opening === "double" ? 1.6 : 0.9;
 const marks = (Array.isArray(f.marks) ? f.marks : []).slice(0, 120).filter(m => m && typeof m === "object").map(m => ({
  kind: m.kind === "window" ? "window" : "door", x: CO(m.x), y: CO(m.y), r: num(m.r, -360, 360, 0),
  len: num(m.len, 0.4, 6, defLen(m)),
  opening: ["swing", "slide", "double", "gate", "tilt", "tilt_turn"].includes(m.opening) ? m.opening : "swing",
  hinge: m.hinge === "right" ? "right" : "left", swing: m.swing === "out" ? "out" : "in", tall: m.tall === true,
  entity_id: validEid(m.entity_id), contact: str(m.contact, 20),
  cover: (c => c && c.startsWith("cover.") ? c : null)(validEid(m.cover))
 }));
 const devices = (Array.isArray(f.devices) ? f.devices : []).slice(0, 240).filter(d => d && typeof d === "object" && ["scanner", "sensor", "ble", "thing"].includes(d.kind)).map(d => ({ id: str(d.id, 255), kind: d.kind, x: CO(d.x), y: CO(d.y), lamp: ["ceiling", "pendant", "floor", "spot", "bedside", "globe"].includes(d.lamp) ? d.lamp : null, gr: num(d.glow_r, 0.5, 8, 0) || null, gp: num(d.glow_p, 10, 200, 100) / 100 }));
 /* 0.28: LED strips (a light as a line at the ceiling, on the wall or on the floor), furniture, lights not on the map */
 const strips = (Array.isArray(f.strips) ? f.strips : []).slice(0, 60).filter(t => t && typeof t === "object" && validEid(t.id) && String(t.id).startsWith("light.") && Array.isArray(t.pts)).map(t => ({
  id: validEid(t.id), level: ["ceiling", "wall", "floor"].includes(t.level) ? t.level : "ceiling", spots: t.style === "spots", lamp: ["ceiling", "pendant", "floor", "spot", "bedside", "globe"].includes(t.lamp) ? t.lamp : "spot", gr: num(t.glow_r, 0.5, 8, 0) || null, gp: num(t.glow_p, 10, 200, 100) / 100,
  pts: t.pts.slice(0, 20).filter(q => Array.isArray(q) && q.length >= 2).map(q => [CO(q[0]), CO(q[1])])
 })).filter(t => t.pts.length >= 2);
 const FK = ["kitchen", "island", "table", "sofa", "bed", "wardrobe", "desk", "bath", "shower", "wc", "sink", "mirror", "tv", "nightstand", "pool", "jacuzzi", "car", "sideboard", "shelf", "cupboard", "sofa_corner", "pergola", "screen", "monitor", "wall_display", "fireplace", "aquarium"];
 const furniture = (Array.isArray(f.furniture) ? f.furniture : []).slice(0, 120).filter(u => u && typeof u === "object" && FK.includes(u.kind) && Array.isArray(u.r) && u.r.length >= 4).map(u => ({ kind: u.kind, r: [CO(u.r[0]), CO(u.r[1]), SZ(u.r[2]), SZ(u.r[3])], link: validEid(u.link),
  /* 0.36: corner sofa, pergola (roof and a blind per side), values of a pool or jacuzzi */
  turn: [1, 2, 3].includes(u.turn) ? u.turn : 0, depth: num(u.depth, 0.5, 1.5, 0.9), roof: (c => c && c.startsWith("cover.") ? c : null)(validEid(u.roof)), height: num(u.height, 2, 4, 2.5),
  sides: ["top", "right", "bottom", "left"].reduce((o, k0) => { const c = u.sides && typeof u.sides === "object" ? validEid(u.sides[k0]) : null; if (c && c.startsWith("cover.")) o[k0] = c; return o; }, {}),
  vals: (Array.isArray(u.values) ? u.values : []).slice(0, 6).map(validEid).filter(Boolean),
  /* 0.36.4: heating and cover of pool or jacuzzi */
  throw: num(u.throw, 1, 10, 3), /* 0.36.4: projector distance */
  back: [0, 1, 2, 3].includes(u.back) ? u.back : null, /* 0.37: the side turned by the owner (before, the card ignored it) */
  hob: typeof u.hob === "boolean" ? u.hob : null, sink: typeof u.sink === "boolean" ? u.sink : null, /* 0.37: kitchen with or without hob and sink */
  heat: (c => c && /^(switch|binary_sensor|climate|water_heater|input_boolean|select|sensor)\./.test(c) ? c : null)(validEid(u.heat)),
  cov: (c => c && /^(cover|binary_sensor|switch|input_boolean)\./.test(c) ? c : null)(validEid(u.cover)) }));
 const hide = (Array.isArray(f.hide) ? f.hide : []).slice(0, 200).map(validEid).filter(Boolean);
 const stairs = (Array.isArray(f.stairs) ? f.stairs : []).slice(0, 40).filter(q => Array.isArray(q) && q.length >= 4).map(q => [CO(q[0]), CO(q[1]), SZ(q[2]), SZ(q[3])]);
 /* 0.35: per stair – up or down, connects to the floor below, walking line (2–6 points) and width */
 const sinfo = (Array.isArray(f.stair_info) ? f.stair_info : []).slice(0, stairs.length).map(i => {
  if (!i || typeof i !== "object") return {};
  const path = (Array.isArray(i.path) ? i.path : []).slice(0, 6).filter(q => Array.isArray(q) && q.length >= 2).map(q => [CO(q[0]), CO(q[1])]);
  return { dir: i.dir === "down" ? "down" : "up", link: i.link === true, path: path.length >= 2 ? path : null, w: num(i.w, 0.5, 4, 1) };
 });
 /* 0.51: floor openings – a stair hole or an open space (no floor there) */
 const fopen = (Array.isArray(f.floor_open) ? f.floor_open : []).slice(0, 20).filter(o => o && typeof o === "object" && ["stair", "open"].includes(o.kind) && Array.isArray(o.rect) && o.rect.length >= 4).map(o => ({ kind: o.kind, rect: [CO(o.rect[0]), CO(o.rect[1]), SZ(o.rect[2]), SZ(o.rect[3])] }));
 const iwalls = (Array.isArray(f.walls) ? f.walls : []).slice(0, 120).filter(g => Array.isArray(g) && g.length >= 4).map(g => [CO(g[0]), CO(g[1]), CO(g[2]), CO(g[3])]); /* 0.36.1 */
 const open = (Array.isArray(f.open) ? f.open : []).slice(0, 200).filter(g => Array.isArray(g) && g.length >= 4).map(g => [CO(g[0]), CO(g[1]), CO(g[2]), CO(g[3])]);
 if (!rooms.length) return null;
 return { name: str(f.name, 60) || "?", level: Number.isInteger(f.level) ? clamp(f.level, -20, 50) : null, rooms, stairs, fopen, marks, devices, open, strips, furniture, hide, align: { turn, dx: num(al.dx, -100, 200, 0), dy: num(al.dy, -100, 200, 0), sx: num(al.scale_x, 0.5, 2, num(al.scale, 0.5, 2, 1)), sy: num(al.scale_y, 0.5, 2, num(al.scale, 0.5, 2, 1)) }, outside_only: f.outside_only === true, iwalls, sinfo, height: num(f.height_m, 1.8, 8, 2.5) };
}
const COLOR_KEYS = ["walls", "floors", "doors", "windows", "outside", "furniture", "stairs", "glow", "motion", "people", "pergola"];
function cleanMap(m) {
 if (!m || typeof m !== "object" || !Array.isArray(m.floors)) return null;
 const floors = m.floors.slice(0, 12).map(cleanFloor).filter(Boolean);
 /* 0.35: the owner's map colours (Bifrost app → House map → Colours), light and dark */
 const cols = { light: {}, dark: {} }, cm = m.colors && typeof m.colors === "object" ? m.colors : {};
 ["light", "dark"].forEach(sc => { const o = cm[sc] && typeof cm[sc] === "object" ? cm[sc] : {}; COLOR_KEYS.forEach(k0 => { if (typeof o[k0] === "string" && HEX_RE.test(o[k0])) cols[sc][k0] = o[k0]; }); });
 cols.preset = PRESET_FLAGS[cm.preset] ? cm.preset : "neon"; /* 0.40 */
 cols.shadow = own(SHADOW_K, cm.shadow) ? cm.shadow : "off";
 cols.icon_style = ICON_STYLES.includes(cm.icon_style) ? cm.icon_style : "auto"; /* 0.44 */
 cols.map_style = styleOf(cm.map_style) || "standard"; /* 0.48 */
 return { protection: validEid(m.protection), floors, ts: Date.parse(str(m.ts, 40)) || 0, colors: cols };
}
function cleanLive(l) {
 if (!l || typeof l !== "object") return null;
 const people = (Array.isArray(l.people) ? l.people : []).slice(0, 30).filter(p => p && typeof p === "object").map(p => {
  const hasXY = typeof p.x === "number" && typeof p.y === "number" && Number.isFinite(p.x) && Number.isFinite(p.y);
  return { name: str(p.name, 40) || "?", floor: str(p.floor, 60), area: str(p.area, 80), x: hasXY ? CO(p.x) : null, y: hasXY ? CO(p.y) : null, dev: str(p.dev, 20), place: str(p.place, 12), err: Number.isFinite(p.err) ? clamp(p.err, 0.3, 8) : null, unsure: p.unsure === true }; /* 0.50: uncertainty ring */
 });
 const ble = (Array.isArray(l.ble) ? l.ble : []).slice(0, 300).filter(b => b && typeof b === "object" && Number.isFinite(b.x) && Number.isFinite(b.y)).map(b => ({
  floor: str(b.floor, 60), x: CO(b.x), y: CO(b.y), icon: str(b.icon, 30), group: own(BLE_COL, b.group) ? b.group : "unknown", name: str(b.name, 60)
 }));
 const visitors = (Array.isArray(l.visitors) ? l.visitors : []).slice(0, 6).filter(v => v && typeof v === "object").map(v => ({ name: str(v.name, 40), door: validEid(v.door) || "" })); /* 0.37 */
 return { ts: Date.parse(str(l.ts, 40)) || 0, people, ble, visitors };
}

/* ================= geometry ================= */
const inR = (x, y, q) => x > q[0] && x < q[0] + q[2] && y > q[1] && y < q[1] + q[3];
const inRe = (x, y, q) => x >= q[0] - 1e-6 && x <= q[0] + q[2] + 1e-6 && y >= q[1] - 1e-6 && y <= q[1] + q[3] + 1e-6;
const segDist = (x, y, g) => { const dx = g[2] - g[0], dy = g[3] - g[1], L2 = dx * dx + dy * dy || 1e-9, u = clamp(((x - g[0]) * dx + (y - g[1]) * dy) / L2, 0, 1); return Math.hypot(g[0] + u * dx - x, g[1] + u * dy - y); };
const onSeg = (x, y, g) => { const dx = g[2] - g[0], dy = g[3] - g[1], L2 = dx * dx + dy * dy || 1e-9, u = ((x - g[0]) * dx + (y - g[1]) * dy) / L2; if (u < -0.01 || u > 1.01) return false; return Math.hypot(g[0] + u * dx - x, g[1] + u * dy - y) < 0.09; };
/* outline of a union of rectangles: edge pieces that do not lie inside another rectangle */
function outline(rects, hid) {
 const segs = [], stp = 0.25;
 rects.forEach(r => {
  const [x, y, w, h] = r;
  [[x, y, x + w, y, 0, -1], [x + w, y, x + w, y + h, 1, 0], [x + w, y + h, x, y + h, 0, 1], [x, y + h, x, y, -1, 0]].forEach(([ax, ay, bx, by, nx, ny]) => {
   const L = Math.hypot(bx - ax, by - ay), n = Math.min(1200, Math.max(1, Math.round(L / stp))); let cur = null;
   for (let i = 0; i < n; i++) {
    const t0 = i / n, t1 = (i + 1) / n, mx = ax + (bx - ax) * (t0 + t1) / 2 + nx * 0.06, my = ay + (by - ay) * (t0 + t1) / 2 + ny * 0.06;
    const inner = rects.some(q => q !== r && inR(mx, my, q)) || (hid && hid.length && hid.some(g => onSeg(mx - nx * 0.06, my - ny * 0.06, g)));
    const p0 = [ax + (bx - ax) * t0, ay + (by - ay) * t0], p1 = [ax + (bx - ax) * t1, ay + (by - ay) * t1];
    if (!inner) { if (cur) { cur[2] = p1[0]; cur[3] = p1[1]; } else cur = [p0[0], p0[1], p1[0], p1[1]]; } else if (cur) { segs.push(cur); cur = null; }
   }
   if (cur) segs.push(cur);
  });
 });
 return segs;
}
const corners = q => [[q[0], q[1]], [q[0] + q[2], q[1]], [q[0] + q[2], q[1] + q[3]], [q[0], q[1] + q[3]]];
/* 0.47.1: walls with real gaps – every wall piece is cut where a door or a window sits in it (within 0.15 m, parallel) */
function cutWalls(segs, marks, ext) {
 const out = [];
 segs.forEach(g => {
  const L0 = Math.hypot(g[2] - g[0], g[3] - g[1]); if (L0 < 1e-6) return;
  const dx = (g[2] - g[0]) / L0, dy = (g[3] - g[1]) / L0, cuts = [];
  marks.forEach(m => {
   if (Math.abs(m.d[0] * dy - m.d[1] * dx) > 0.2 || Math.abs((m.x - g[0]) * dy - (m.y - g[1]) * dx) > 0.15) return;
   const u = (m.x - g[0]) * dx + (m.y - g[1]) * dy, hl = m.len / 2; if (u + hl <= 0 || u - hl >= L0) return;
   cuts.push([Math.max(0, u - hl), Math.min(L0, u + hl)]);
  });
  const push = (a, b) => { if (b - a < 0.02) return; const q = [g[0] + dx * a, g[1] + dy * a, g[0] + dx * b, g[1] + dy * b]; if (ext) q.ext = 1; out.push(q); };
  let at = 0; cuts.sort((a, b) => a[0] - b[0]).forEach(c0 => { push(at, c0[0]); at = Math.max(at, c0[1]); }); push(at, L0);
 });
 return out;
}
function shortName(n) {
 const k = lc(n);
 const known = { erdgeschoss: "EG", obergeschoss: "OG", untergeschoss: "UG", dachgeschoss: "DG", kellergeschoss: "KG", keller: "KG", dach: "Dach", aussen: "Aussen", "ground floor": "GF", "first floor": "1F", "second floor": "2F", basement: "B", attic: "Attic", outside: "Out", outdoor: "Out" };
 if (own(known, k)) return known[k];
 if (n.length <= 7) return n;
 const w = n.split(/[\s\-_]+/).filter(Boolean);
 if (w.length > 1) return w.map(s => s[0]).join("").slice(0, 4).toUpperCase();
 return n.slice(0, 6) + "…";
}
function buildFloor(fd, fi) {
 const rooms = fd.rooms.map((t, ri) => {
  const r = { id: "f" + fi + "r" + ri, name: t.area || "?", area: t.area, col: ROOM_COLS[ri % ROOM_COLS.length], rects: t.rects, out: t.out, pick: { temp: t.temp || null, hum: t.hum || null, vals: t.vals || [] }, status: t.status || null };
  r.big = r.rects.reduce((a, b) => a[2] * a[3] >= b[2] * b[3] ? a : b);
  r.c = [r.big[0] + r.big[2] / 2, r.big[1] + r.big[3] / 2];
  return r;
 });
 const f = { fi, name: fd.name, short: shortName(fd.name), level: fd.level == null ? 0 : fd.level, outOnly: !!fd.outside_only, align: fd.align, rooms, stairs: fd.stairs, fopen: fd.fopen || [], open: fd.open, sinfo: fd.sinfo || [] };
 /* 0.35: the real wall height of this floor (the drawing uses 0.42 units per metre, 2.5 m = 1.05) */
 f.wh = clamp(fd.height || 2.5, 1.8, 8) * 0.42;
 f.iw = fd.iwalls || []; /* 0.36.1: single wall pieces inside rooms */
 f.inside = rooms.filter(r => !r.out);
 f.area = r => r.rects.reduce((a, q) => a + q[2] * q[3], 0);
 f.outSorted = rooms.filter(r => r.out).sort((a, b) => f.area(a) - f.area(b));
 f.byId = Object.create(null); rooms.forEach(r => { f.byId[r.id] = r; });
 f.ext = outline(f.inside.flatMap(r => r.rects));
 f.roomSegs = f.inside.flatMap(r => outline(r.rects, f.open));
 rooms.forEach(r => { r.outl = outline(r.rects); });
 const all = rooms.flatMap(r => r.rects);
 f.bb = [Math.min(...all.map(q => q[0])), Math.min(...all.map(q => q[1])), Math.max(...all.map(q => q[0] + q[2])), Math.max(...all.map(q => q[1] + q[3]))];
 f.gw = fd.devices.filter(d => d.kind === "scanner");
 f.bleFix = fd.devices.filter(d => d.kind === "ble");
 f.place = new Map(); fd.devices.filter(d => (d.kind === "sensor" || d.kind === "thing") && d.id).forEach(d => f.place.set(d.id, [d.x, d.y]));
 f.lamps = fd.devices.filter(d => d.kind === "sensor" && d.id && d.id.startsWith("light.")).map(d => ({ eid: d.id, x: d.x, y: d.y, lamp: d.lamp || "ceiling", gr: d.gr, gp: d.gp }));
 f.strips = fd.strips || []; f.furn = fd.furniture || []; f.hide = new Set(fd.hide || []);
 f.lampRoom = new Map(); f.lamps.forEach(l => f.lampRoom.set(l.eid, roomAtF0(f, l.x, l.y))); f.strips.forEach(t => f.lampRoom.set(t.id, roomAtF0(f, t.pts[0][0], t.pts[0][1])));
 f.marks = fd.marks.map((mk, i) => {
  const m = { id: "f" + fi + "m" + i, i, x: mk.x, y: mk.y, r: mk.r, eid: mk.entity_id, cov: mk.cover, len: mk.len, swing: mk.swing, hinge: mk.hinge === "right" ? "r" : "l" };
  m.k = mk.kind === "window" ? "window" : ({ swing: "door", slide: "slide", double: "double", gate: "gate" }[mk.opening] || "door");
  m.op = mk.opening || "swing"; m.tall = !!mk.tall; /* 0.35.1: a floor-length window starts at the floor */ /* 0.35: how a window opens – swing, tilt and turn, tilt only, sliding, double */
  const a = m.r * Math.PI / 180, d = [Math.cos(a), Math.sin(a)], n1 = [-d[1], d[0]]; m.d = d;
  const ins = p => f.inside.some(r => r.rects.some(q => inRe(p[0], p[1], q)));
  m.n = ins([m.x + n1[0] * 0.35, m.y + n1[1] * 0.35]) ? n1 : [-n1[0], -n1[1]];
  m.a = [m.x - d[0] * m.len / 2, m.y - d[1] * m.len / 2]; m.b = [m.x + d[0] * m.len / 2, m.y + d[1] * m.len / 2];
  m.room = (f.inside.find(r => r.rects.some(q => inRe(m.x + m.n[0] * 0.3, m.y + m.n[1] * 0.3, q))) || {}).id || null;
  m.front = mk.kind === "door" && mk.contact === "door" && f.ext.some(g => segDist(m.x, m.y, g) < 0.2);
  m.onExt = f.ext.some(g => segDist(m.x, m.y, g) < 0.2);
  return m;
 });
 f.cut = { ext: cutWalls(f.ext, f.marks, true), room: cutWalls(f.roomSegs, f.marks), iw: cutWalls(f.iw, f.marks) }; /* 0.47.1: real gaps */
 return f;
}
/* room of a point while the floor is still being built (same rule as roomAtF) */
function roomAtF0(f, x, y) {
 for (const r of f.inside) if (r.rects.some(q => inRe(x, y, q))) return r.id;
 return null;
}
function roomAtF(F, x, y) {
 for (const r of F.inside) if (r.rects.some(q => inRe(x, y, q))) return r.id;
 for (const r of F.outSorted) if (r.rects.some(q => inRe(x, y, q))) return r.id;
 return null;
}
/* floor alignment: every floor sits in one house frame */
const trn = (f, x, y) => { const al = f.align, cx = (f.bb[0] + f.bb[2]) / 2, cy = (f.bb[1] + f.bb[3]) / 2, sx = al.sx || 1, sy = al.sy || 1; let X0 = (x - cx) * sx, Y0 = (y - cy) * sy; /* 0.35.1: the floor's size in the house frame */ for (let i = 0; i < ((al.turn / 90) % 4 + 4) % 4; i++) { const o = X0; X0 = -Y0; Y0 = o; } return [X0 + cx + al.dx, Y0 + cy + al.dy]; };
const untrn = (f, X0, Y0) => { const al = f.align, cx = (f.bb[0] + f.bb[2]) / 2, cy = (f.bb[1] + f.bb[3]) / 2, sx = al.sx || 1, sy = al.sy || 1; let x = X0 - cx - al.dx, y = Y0 - cy - al.dy; for (let i = 0; i < ((al.turn / 90) % 4 + 4) % 4; i++) { const o = x; x = y; y = -o; } return [x / sx + cx, y / sy + cy]; };
const xfer = (fa, fb, x, y) => untrn(fb, ...trn(fa, x, y));

/* ================= state from Home Assistant ================= */
function lightCol(at) {
 const v = a => Array.isArray(a) && a.length >= 3 && a.slice(0, 3).every(x => typeof x === "number" && Number.isFinite(x)) ? a.slice(0, 3).map(x => clamp(x, 0, 255)) : null;
 const ct = typeof at.color_mode === "string" && at.color_mode === "color_temp";
 const rgb = ct ? null : (v(at.rgb_color) || v(at.rgbw_color) || v(at.rgbww_color));
 if (rgb) { const sat = Math.max(...rgb) - Math.min(...rgb); return { hex: toHex(rgb), rgb: sat > 60 }; }
 let k = num(at.color_temp_kelvin, 1000, 12000, NaN);
 if (!Number.isFinite(k)) { const m = num(at.color_temp, 80, 1000, NaN); if (Number.isFinite(m)) k = 1e6 / m; }
 if (Number.isFinite(k)) return { hex: mixHex("#ffb35c", "#dcecff", (k - 2200) / (6500 - 2200)), rgb: false };
 return { hex: "#ffbf66", rgb: false };
}
function markSt(eid, s) {
 if (!eid || !s) return "closed";
 const st = lc(s.state), dom = eid.slice(0, eid.indexOf("."));
 if (st === "unavailable" || st === "unknown") return "closed";
 if (dom === "cover") return st === "closed" ? "closed" : (st === "open" || st === "opening" || st === "closing") ? "open" : "closed";
 if (dom === "sensor" || dom === "select" || dom === "input_select") return /tilt|kipp/.test(st) ? "tilt" : /open|offen|auf/.test(st) ? "open" : "closed";
 if (dom === "lock") return st === "unlocked" || st === "open" ? "open" : "closed";
 return st === "on" || st === "open" ? "open" : "closed";
}
function protOf(s) {
 if (!s) return { p: 0, trig: false };
 const st = lc(s.state);
 if (st === "triggered") return { p: 2, trig: true };
 if (st === "disarmed" || /disarm|unscharf|arming|pending/.test(st)) return { p: 0, trig: false };
 if (/^armed_(night|home|custom_bypass)$/.test(st) || /shell|hülle|huelle|nacht|night/.test(st)) return { p: 1, trig: false };
 if (/^armed(_away|_vacation)?$/.test(st) || /scharf|armed/.test(st)) return { p: 2, trig: false };
 return { p: 0, trig: false };
}
/* blind position from a cover state: 100 = open, 0 = closed; "closed" without a position counts as 0 */
function covPos(s) {
 if (!s || typeof s !== "object") return null;
 const st = lc(s.state), at = s.attributes && typeof s.attributes === "object" ? s.attributes : {};
 if (st === "unavailable" || st === "unknown") return null;
 if (typeof at.current_position === "number" && Number.isFinite(at.current_position)) return clamp(Math.round(at.current_position), 0, 100);
 return st === "closed" ? 0 : (st === "open" || st === "opening" || st === "closing") ? 100 : null;
}
const ROOM0 = Object.freeze({ lights: [], lightOn: false, bri: 0, col: "#ffbf66", rgb: false, motion: null, presence: null, covers: [], media: [], temp: null, hum: null, kw: 0, robot: null, lock: null });
function lampSt(s) {
 if (!s || typeof s !== "object") return null;
 const st = String(s.state), at = s.attributes && typeof s.attributes === "object" ? s.attributes : {};
 if (st === "unavailable" || st === "unknown") return null;
 const on = st === "on", b = on ? (typeof at.brightness === "number" && Number.isFinite(at.brightness) ? clamp(at.brightness / 255, 0.05, 1) : 1) : 0, c = lightCol(at);
 return { on, bri: b, col: c.hex, rgb: c.rgb };
}
function deriveAll(k, getS, now) {
 const D = { rooms: {}, marks: {}, covers: {}, alarms: [], prot: 0, trig: false, now, lamps: {} };
 const hidden = new Set(); k.floors.forEach(f => { f.hide.forEach(e => hidden.add(e)); f.lamps.forEach(l => { D.lamps[l.eid] = lampSt(getS(l.eid)); }); f.strips.forEach(t => { D.lamps[t.id] = lampSt(getS(t.id)); }); });
 for (const f of k.floors) {
  for (const r of f.rooms) {
   const ids = k.roomEnts[r.id]; if (!ids || !ids.length) continue;
   const R = { lights: [], lightOn: false, bri: 0, col: "#ffbf66", rgb: false, motion: null, presence: null, covers: [], media: [], temp: null, hum: null, kw: 0, robot: null, lock: null, heat: null, vals: [] };
   const pk = r.pick || {};
   for (const eid of ids) {
    const s = getS(eid); if (!s || typeof s !== "object") continue;
    const st = String(s.state), at = s.attributes && typeof s.attributes === "object" ? s.attributes : {}, dc = at.device_class, dom = eid.slice(0, eid.indexOf("."));
    if (st === "unavailable" || st === "unknown") continue;
    const since = Date.parse(s.last_changed) || now;
    /* 0.35.1: the owner's sensors of this room win over the first temperature or humidity of its area */
    if ((pk.vals || []).includes(eid)) { const v = parseFloat(st); if (Number.isFinite(v)) R.vals.push({ eid, v, u: String(at.unit_of_measurement || "").slice(0, 8) }); continue; }
    if (eid === pk.temp) { const v = parseFloat(st); if (Number.isFinite(v)) R.temp = { v: clamp(v, -60, 90), eid }; continue; }
    if (eid === pk.hum) { const v = parseFloat(st); if (Number.isFinite(v)) R.hum = { v: clamp(v, 0, 100), eid }; continue; }
    if (dom === "light") {
     if (hidden.has(eid) || (Array.isArray(at.entity_id) && at.entity_id.length)) continue; /* 0.28: hidden lights and light groups are no lamps */
     const on = st === "on", b = on ? (typeof at.brightness === "number" && Number.isFinite(at.brightness) ? clamp(at.brightness / 255, 0.05, 1) : 1) : 0, c = lightCol(at);
     R.lights.push({ eid, on, bri: b, col: c.hex, since });
     if (on) { if (!R.lightOn) { R.col = c.hex; R.rgb = c.rgb; } R.lightOn = true; R.bri = Math.max(R.bri, b); }
    } else if (dom === "binary_sensor") {
     const on = st === "on";
     if (dc === "motion" || dc === "occupancy" || dc === "presence") {
      const key = dc === "motion" ? "motion" : "presence", M = R[key] || (R[key] = { on: false, since: 0, eids: [] });
      M.eids.push(eid); if (on) M.on = true; M.since = Math.max(M.since, since);
     } else if (own(ALARM_DC, dc) && on) D.alarms.push({ type: ALARM_DC[dc], rid: r.id, fi: f.fi, eid, since });
    } else if (dom === "cover") {
     if (typeof at.current_position === "number" && Number.isFinite(at.current_position)) R.covers.push({ eid, pos: clamp(Math.round(at.current_position), 0, 100) });
    } else if (dom === "media_player") {
     if (st === "off" || st === "standby") { R.media.push({ eid, kind: "music", playing: false }); continue; }
     R.media.push({ eid, kind: at.device_class === "tv" || /tv/i.test(String(at.friendly_name || eid)) ? "tv" : "music", playing: st === "playing" });
    } else if (dom === "sensor") {
     const v = parseFloat(st); if (!Number.isFinite(v)) continue;
     if (dc === "temperature" && !R.temp && !pk.temp) R.temp = { v: clamp(v, -60, 90), eid };
     else if (dc === "humidity" && !R.hum && !pk.hum) R.hum = { v: clamp(v, 0, 100), eid };
     else if (dc === "power") { const u = String(at.unit_of_measurement || ""); const kw = u === "kW" ? v : u === "W" ? v / 1000 : NaN; if (Number.isFinite(kw)) R.kw += clamp(kw, -1e4, 1e4); }
    } else if (dom === "vacuum") { if (!R.robot) R.robot = { eid, on: st === "cleaning", state: st }; }
    else if (dom === "lock") { if (!R.lock) R.lock = { eid, locked: st === "locked" }; }
    else if (dom === "climate") { if (lc(at.hvac_action) === "heating" || (at.hvac_action == null && st === "heat")) R.heat = eid; } /* 0.31: window open while heating */
   }
   if (D.alarms.length > 40) D.alarms.length = 40;
   D.rooms[r.id] = R;
  }
  for (const m of f.marks) {
   if (m.cov) { const pos = covPos(getS(m.cov)); if (pos != null) D.covers[m.id] = { eid: m.cov, pos }; }
   if (!m.eid) continue; const s = getS(m.eid); D.marks[m.id] = { st: markSt(m.eid, s), since: s ? Date.parse(s.last_changed) || 0 : 0 };
  }
 }
 if (k.protEid) { const p = protOf(getS(k.protEid)); D.prot = p.p; D.trig = p.trig; }
 /* 0.29: day and night, weather, Bifrost asleep, rooms that need fresh air, a fresh ring, devices linked to furniture */
 const sun = getS("sun.sun"), sa = sun && sun.attributes ? sun.attributes : {};
 D.night = !!sun && (sun.state === "below_horizon" || (typeof sa.elevation === "number" && sa.elevation < -2));
 D.dusk = !!sun && typeof sa.elevation === "number" && sa.elevation < 6 && !D.night;
 const wc0 = k.wcfg || {}, wx = wc0.weather || (k.extraEnts || []).find(e => e.startsWith("weather.")), ws = wx ? lc((getS(wx) || {}).state) : "";
 D.weather = /snow/.test(ws) ? "snow" : /rain|pour|lightning/.test(ws) ? "rain" : /fog|mist|haze/.test(ws) ? "fog" : ""; /* 0.36.4: fog */
 /* 0.36.4: a real rain or hail sensor wins over the forecast – below 0.5 °C outside it snows */
 const wet = e => { const x = e ? getS(e) : null; if (!x) return null; const v = parseFloat(x.state); return Number.isFinite(v) ? v > 0 : lc(x.state) === "on"; };
 const rn = wet(wc0.rain), hl = wet(wc0.hail), tp = wc0.temp ? parseFloat((getS(wc0.temp) || {}).state) : NaN;
 if (rn === true || hl === true) D.weather = Number.isFinite(tp) && tp < 0.5 ? "snow" : "rain"; else if (rn === false && D.weather !== "fog") D.weather = "";
 D.asleep = lc((getS("sensor.bifrost_home_status") || {}).state) === "asleep";
 const fa = getS("sensor.bifrost_fresh_air"), rooms = fa && fa.attributes && Array.isArray(fa.attributes.rooms) ? fa.attributes.rooms : [];
 D.air = new Set(rooms.map(r => lc(r && r.area)).filter(Boolean));
 D.ring = (k.extraEnts || []).filter(e => /klingel|doorbell/.test(e)).some(e => { const x = getS(e); if (!x) return false; const t0 = Date.parse(x.last_changed) || 0; return now - t0 < 120000 && lc(x.state) !== "unavailable"; });
 /* 0.36: pergola roof and sides (position, tilt), values at pool and jacuzzi */
 D.cv = {}; D.fv = {};
 k.floors.forEach(f => f.furn.forEach(u => {
  [u.roof].concat(Object.values(u.sides || {})).filter(Boolean).forEach(e => { const x = getS(e); if (!x) return; const at = x.attributes || {}; D.cv[e] = { pos: covPos(x), tilt: typeof at.current_tilt_position === "number" ? clamp(at.current_tilt_position, 0, 100) : null }; });
  (u.vals || []).forEach(e => { const x = getS(e); if (!x) return; const st = lc(x.state), at = x.attributes || {}, dom = e.slice(0, e.indexOf(".")), v = parseFloat(x.state);
   D.fv[e] = dom === "cover" ? { cover: true, closed: st === "closed" || covPos(x) === 0, pos: covPos(x) } : dom === "binary_sensor" ? { cover: /cover|abdeck|plane/.test(e), closed: st === "off" || st === "closed", on: st === "on" } : Number.isFinite(v) ? { v, u: String(at.unit_of_measurement || "").slice(0, 8), dc: at.device_class || "" } : null; });
 }));
 /* 0.36.4: heater on? cover closed (and how far)? */
 D.wx = {}; k.floors.forEach(f => f.furn.forEach(u => {
  if (u.heat) { const x = getS(u.heat); if (x) { const st = lc(x.state), at = x.attributes || {}, dom = u.heat.slice(0, u.heat.indexOf("."));
   D.wx[u.heat] = { on: dom === "climate" ? (at.hvac_action ? at.hvac_action === "heating" : st === "heat") : dom === "water_heater" ? !["off", "unavailable", "unknown", ""].includes(st) : wetOn(x) }; } }
  if (u.cov) { const x = getS(u.cov); if (x) { const st = lc(x.state), at = x.attributes || {}, dom = u.cov.slice(0, u.cov.indexOf("."));
   if (dom === "cover") { const pos = covPos(x); D.wx[u.cov] = { cover: true, closed: st === "closed" || pos === 0, pos: pos == null ? (st === "closed" ? 0 : 100) : pos }; }
   else { const openKind = ["opening", "door", "window", "garage_door"].includes(at.device_class), on = st === "on"; const closed = openKind ? !on : on; D.wx[u.cov] = { cover: true, closed, pos: closed ? 0 : 100 }; } } }
 }));
 D.links = {}; k.floors.forEach(f => f.furn.forEach(u => { if (!u.link) return; const x = getS(u.link), xs = x ? lc(x.state) : ""; D.links[u.link] = u.link.startsWith("light.") ? lampSt(x) : { playing: xs === "playing", on: xs === "on" || xs === "home" || ((u.kind === "pool" || u.kind === "jacuzzi") && wetOn(x)) || (["monitor", "wall_display", "fireplace", "aquarium"].includes(u.kind) && (xs === "heat" || xs === "heating" || parseFloat(xs) > 5)), known: !!x && xs !== "unavailable" && xs !== "unknown" }; }));
 /* 0.31: water temperature of pool and jacuzzi, a visitor, the shell at night */
 D.water = {}; (k.waterEnts || []).forEach(e => { const x = getS(e), v = x ? parseFloat(x.state) : NaN; if (Number.isFinite(v)) D.water[/jacuzzi|whirl|spa\b|hot.?tub/.test(e) ? "jacuzzi" : "pool"] = clamp(v, -20, 60); });
 const vs = getS("binary_sensor.bifrost_visit"); D.visit = !!vs && lc(vs.state) === "on";
 D.shell = D.night && lc((getS("sensor.bifrost_alarm_recommendation") || {}).state) === "shell";
 return D;
}

/* ================= projection: fits any floor size, optional 90° turn ================= */
function proj(style, L) {
 const F = X.F, key = [style, L.outdoor ? 1 : 0, X.rot, F.fi, X.mapv, L.sameScale ? 1 : 0].join("|");
 if (X.pc[key]) return X.pc[key];
 const st = STYLES[style], iso = st.proj !== "flat", rot = (x, y) => { const p = trn(F, x, y); return X.rot ? [-p[1], p[0]] : p; };
 const vis = F.rooms.filter(r => !r.out || L.outdoor), layers = [{ f: F, rooms: vis.length ? vis : F.rooms }];
 const raw = []; layers.forEach(o => o.rooms.forEach(r => r.rects.forEach(q => corners(q).forEach(cp => { raw.push(o.tr ? xfer(o.f, F, cp[0], cp[1]) : cp); }))));
 if (!raw.length) raw.push([F.bb[0], F.bb[1]], [F.bb[2], F.bb[3]]);
 const nOwn = raw.length; /* 0.48: the points of this floor (the house box) */
 /* 0.35: same scale on every floor – the frame holds all floors in the house frame, so a metre is as long on each floor
    and a floor stays where it is when you switch */
 if (L.sameScale && X.floors.length > 1) X.floors.forEach(g => { if (g === F) return; const vr = g.rooms.filter(r => !r.out || L.outdoor); (vr.length ? vr : g.rooms).forEach(r => r.rects.forEach(q => corners(q).forEach(cp => raw.push(xfer(g, F, cp[0], cp[1]))))); });
 const rr = raw.map(p => rot(p[0], p[1])), W = Math.max(...rr.map(p => p[0])) - Math.min(...rr.map(p => p[0])), Hh = Math.max(...rr.map(p => p[1])) - Math.min(...rr.map(p => p[1]));
 let s, P;
 if (!iso) { s = clamp(1000 / Math.max(W, Hh, 6), 26, 90); P = (x, y) => { const q = rot(x, y); return [q[0] * s, q[1] * s]; }; }
 else { s = clamp(1150 / (Math.max(W + Hh, 4) * 0.866), 12, 60); P = (x, y, z) => { const q = rot(x, y); return [(q[0] - q[1]) * s * 0.866, (q[0] + q[1]) * s * 0.5 - (z || 0) * s]; }; }
 const pp = raw.map(p => P(p[0], p[1], 0)), x0 = Math.min(...pp.map(p => p[0])), x1 = Math.max(...pp.map(p => p[0])), y0 = Math.min(...pp.map(p => p[1])), y1 = Math.max(...pp.map(p => p[1]));
 /* cb = everything that is drawn: rooms, outdoor areas, the floor below, icons above the walls and just outside the walls */
 const pad = iso ? 24 : s * 0.9, top = iso ? 1.5 * s + 16 : pad, bot = pad;
 const cb = [x0 - pad, y0 - top, x1 - x0 + 2 * pad, y1 - y0 + top + bot];
 const hr = []; F.inside.forEach(r => r.rects.forEach(q => corners(q).forEach(cp => hr.push(cp)))); /* 0.48: the house box (no garden) for the floor maps */
 const rp = (hr.length ? hr : raw.slice(0, nOwn)).map(p => P(p[0], p[1], 0)), hb = [Math.min(...rp.map(p => p[0])), Math.min(...rp.map(p => p[1])), Math.max(...rp.map(p => p[0])), Math.max(...rp.map(p => p[1]))];
 const gp = vis.flatMap(r => r.rects.map(q => corners(q).map(cp => P(cp[0], cp[1], 0)))); /* 0.51: the ground of the floor (house and zones) – the floor maps never lie on it */
 return X.pc[key] = { s, iso, P, rot, cb, hb, gp, vb: [Math.round(cb[0] - 10), Math.round(cb[1] - 10), Math.round(cb[2] + 20), Math.round(cb[3] + 20)] };
}

/* 0.51: does a polygon touch a box [x0, y0, x1, y1]? – a corner inside, the box corner inside, or crossing edges */
function polyHitsBox(q, b) {
 if (q.some(p => p[0] >= b[0] && p[0] <= b[2] && p[1] >= b[1] && p[1] <= b[3])) return true;
 const inPoly = (x, y) => { let r = false; for (let i = 0, j = q.length - 1; i < q.length; j = i++) { const a = q[i], c = q[j]; if ((a[1] > y) !== (c[1] > y) && x < (c[0] - a[0]) * (y - a[1]) / (c[1] - a[1]) + a[0]) r = !r; } return r; };
 const bc = [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]]; if (bc.some(p => inPoly(p[0], p[1]))) return true;
 const cross = (p1, p2, p3, p4) => { const d = (a, c, e) => (c[0] - a[0]) * (e[1] - a[1]) - (c[1] - a[1]) * (e[0] - a[0]); return d(p1, p2, p3) * d(p1, p2, p4) < 0 && d(p3, p4, p1) * d(p3, p4, p2) < 0; };
 for (let i = 0; i < q.length; i++) { const a = q[i], c = q[(i + 1) % q.length]; for (let k = 0; k < 4; k++) if (cross(a, c, bc[k], bc[(k + 1) % 4])) return true; }
 return false;
}
/* ================= drawing helpers ================= */
const FONT = "system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif";
const MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace";
const pts = a => a.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
/* occupancy while the dynamic layer draws: every disc and label adds its box, labels only go where nothing is */
const ovl = (a, b) => a[0] < b[0] + b[2] && a[0] + a[2] > b[0] && a[1] < b[1] + b[3] && a[1] + a[3] > b[1];
const occAdd = b => { if (X && X.occ && X.occ.length < 2000) X.occ.push(b); };
const occFree = b => { const v = X && X.vis; if (v && (b[0] < v[0] || b[1] < v[1] || b[0] + b[2] > v[0] + v[2] || b[1] + b[3] > v[1] + v[3])) return false; return !(X && X.occ && X.occ.some(q => ovl(b, q))); };
/* a text label next to an icon at p (icon radius r): tried right/left/below/above, dropped when no side is free */
const lab = (p, r, t, col, o) => { if (t && X && X.labs && X.labs.length < 300) X.labs.push(Object.assign({ p, r, t: String(t), col, s: 11 }, o || {})); };
function placeLabels() {
 let out = "";
 for (const L of X.labs || []) {
  const sz = L.s * ICS, w = L.t.length * sz * 0.62 + 2 * ICS, hh = sz * 1.3, g = (L.r + 4) * ICS, x = L.p[0], y = L.p[1];
  const side = [[x + g, y - hh / 2], [x - g - w, y - hh / 2]], c4 = (L.left ? side.reverse() : side).concat([[x - w / 2, y + g], [x - w / 2, y - g - hh]]);
  const pick = c4.map(q => [q[0], q[1], w, hh]).find(b => occFree(b) && (!L.within || (b[0] >= L.within[0] && b[1] >= L.within[1] && b[0] + b[2] <= L.within[0] + L.within[2] && b[1] + b[3] <= L.within[1] + L.within[3])));
  if (!pick) continue;
  occAdd(pick);
  out += T(pick[0] + 1 * ICS, pick[1] + hh * 0.78, L.t, { s: L.s, w: 700, c: L.col, f: L.f });
 }
 return out;
}
/* 0.44: one icon in the chosen design. Colour = state (0.42); grey = calm. The head is centred on the point, so names,
   badges and taps stay where they were; drop, clay and cube draw a short tip or stand below the head.
   chip: ring, active = coloured ring + halo · bubble: glass ball, active = filled · drop: white drop, active = filled
   clay: white disc on a stand, active = coloured ring + symbol · cube: rounded square on a stand, active = filled */
const IC_OFF = /^#(c9cedb|2a2f45|8b91a1|5d6478)$/i;
const disc = (x, y, r, f, g, extra) => { r = X && X.pxk ? 12 * clamp(r / 12.5, 0.85, 1.12) / X.pxk : r * ICS; /* 0.45: head 20–28 px on screen */ const st = icStyle(), dk = !!(X && X.icDark), calm = dk ? "#5d6478" : "#8b91a1";
 const act = !IC_OFF.test(String(f)), col = act ? f : calm, u = r / 12.5, bg = dk ? "#141829" : "#ffffff", wh = dk ? "#e9edf5" : "#ffffff";
 /* 0.47.1: on a narrow card (< 560 px) a calm thing is a small grey dot – the symbols (20–28 px) are kept for what is active */
 if (!act && X && X.small && X.pxk && !(extra && /data-keep/.test(extra))) { const rd = 4.5 / X.pxk; occAdd([x - rd, y - rd, 2 * rd, 2 * rd]); return `<circle class="calmdot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${rd.toFixed(1)}" fill="${dk ? "#2a2f45" : "#ffffff"}" stroke="${calm}" stroke-width="${(1.4 / X.pxk).toFixed(2)}"/>`; }
 const tail = st === "drop" ? 0.75 : st === "clay" || st === "cube" ? 1.0 : 0;
 occAdd([x - r, y - r, 2 * r, (2 + tail) * r]);
 const ex = st === "chip" || st === "bubble" ? (extra || "") : (extra || "").replace(/opacity="[.0-9]+"/, "");
 const gl = c0 => g ? glyph(g, r * 1.28, c0) : "", foot = (rx, yy) => `<ellipse cy="${yy.toFixed(1)}" rx="${(rx * u).toFixed(1)}" ry="${(rx * u * 0.48).toFixed(1)}" fill="#000" fill-opacity=".2"/>`;
 let h = "";
 if (st === "bubble") {
  if (act) h += `<circle r="${(r * 1.45).toFixed(1)}" fill="${f}" opacity=".35"/>`;
  h += `<circle r="${r.toFixed(1)}" fill="${act ? f : bg}" stroke="${act ? (dk ? "rgba(255,255,255,.2)" : "rgba(20,24,38,.18)") : calm}" stroke-width="${act ? 1 : (1.5 * u).toFixed(1)}"/><ellipse cx="${(-4 * u).toFixed(1)}" cy="${(-6 * u).toFixed(1)}" rx="${(6.5 * u).toFixed(1)}" ry="${(3.6 * u).toFixed(1)}" fill="#fff" opacity=".55"/>${gl(act ? "#fff" : calm)}`;
 } else if (st === "drop") {
  const t0 = r * 1.75;
  h += foot(5, t0) + `<path d="M0 ${t0.toFixed(1)}C${(-3 * u).toFixed(1)} ${(t0 - 5 * u).toFixed(1)} ${(-r).toFixed(1)} ${(r * 0.75).toFixed(1)} ${(-r).toFixed(1)} 0A${r.toFixed(1)} ${r.toFixed(1)} 0 1 1 ${r.toFixed(1)} 0C${r.toFixed(1)} ${(r * 0.75).toFixed(1)} ${(3 * u).toFixed(1)} ${(t0 - 5 * u).toFixed(1)} 0 ${t0.toFixed(1)}z" fill="${act ? f : wh}" stroke="rgba(30,40,70,.18)" stroke-width="1"/>${gl(act ? "#fff" : calm)}`;
 } else if (st === "clay" || st === "cube") {
  const t0 = r * 2;
  h += foot(5.5, t0) + `<line y1="${r.toFixed(1)}" y2="${t0.toFixed(1)}" stroke="${col}" stroke-width="${(1.6 * u).toFixed(1)}" stroke-linecap="round" opacity=".8"/><circle r="${(r + 1.2).toFixed(1)}" cy="${(1.6 * u).toFixed(1)}" fill="#000" fill-opacity=".14"/>`;
  if (st === "clay") h += `<circle r="${r.toFixed(1)}" fill="${wh}" stroke="${col}" stroke-width="${act ? (2.4 * u).toFixed(1) : 1}"/>${gl(col)}`;
  else h += `<rect x="${(-r).toFixed(1)}" y="${(-r).toFixed(1)}" width="${(2 * r).toFixed(1)}" height="${(2 * r).toFixed(1)}" rx="${(r * 0.7).toFixed(1)}" fill="${act ? f : wh}" stroke="rgba(30,40,70,.18)" stroke-width="1"/>${gl(act ? "#fff" : calm)}`;
 } else { /* chip */
  if (act) h += `<circle r="${(r * 1.36).toFixed(1)}" fill="${f}" opacity="${dk ? ".24" : ".16"}"/>`;
  h += `<circle r="${r.toFixed(1)}" fill="${bg}" stroke="${col}" stroke-width="${((act ? 1.8 : 1.2) * u).toFixed(1)}"/>${gl(col)}`;
 }
 return `<g class="ic-${st}" transform="translate(${x.toFixed(1)},${y.toFixed(1)})"${ex}>${h}</g>`; };
const T = (x, y, s, o) => { o = o || {}; return `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-family="${o.f || FONT}" font-size="${((o.s || 12) * ICS).toFixed(1)}" font-weight="${o.w || 600}" fill="${o.c}"${o.a ? ` text-anchor="${o.a}"` : ""}>${esc(s)}</text>`; };
const tempCol = (v, c) => c.text; /* 0.42: a value is not a state – no colour scale on the map */
const quad = (P, q, z) => [P(q[0], q[1], z), P(q[0] + q[2], q[1], z), P(q[0] + q[2], q[1] + q[3], z), P(q[0], q[1] + q[3], z)];
const line = (a, b, st) => `<line x1="${a[0].toFixed(1)}" y1="${a[1].toFixed(1)}" x2="${b[0].toFixed(1)}" y2="${b[1].toFixed(1)}" ${st}/>`;
const RD = (V, rid) => (V.D && V.D.rooms[rid]) || ROOM0;
const posOf = (F, eids, fb) => { for (const e of eids || []) { const p = F.place.get(e); if (p) return p; } return fb; };
const autoPos = {
 pir: b => [b[0] + b[2] - 0.4, b[1] + 0.4], radar: b => [b[0] + b[2] - 0.4, b[1] + b[3] - 0.4], tv: b => [b[0] + b[2] * 0.5, b[1] + b[3] - 0.45],
 spk: b => [b[0] + Math.min(1.3, b[2] * 0.22), b[1] + b[3] - 0.45], app: b => [b[0] + 0.5, b[1] + b[3] - 0.55], thermo: b => [b[0] + 0.45, b[1] + b[3] * 0.5]
};
const motionAge = (M, now) => !M ? 1e9 : M.on ? 0 : (M.since ? Math.max(0, (now - M.since) / 1000) : 1e9);
/* covers: the cover linked to a mark (mark.cover) first, then a mark whose own entity is a cover,
   then the room's other covers on its free windows in order. Linked covers never show up twice. */
function coverMap(F, V) {
 const map = new Map(), loose = [];
 const D = V.D; if (!D) return { map, loose };
 const used = new Set();
 X.floors.forEach(f => f.marks.forEach(m => { if (m.cov) used.add(m.cov); }));
 F.marks.forEach(m => { const c = m.cov && D.covers && D.covers[m.id]; if (c) map.set(m.id, c); });
 F.marks.forEach(m => { if (!map.has(m.id) && !m.cov && m.eid && m.eid.startsWith("cover.") && m.room && !used.has(m.eid)) { const c = RD(V, m.room).covers.find(x => x.eid === m.eid); if (c) { map.set(m.id, c); used.add(c.eid); } } });
 F.rooms.forEach(r => {
  const cs = RD(V, r.id).covers.filter(c => !used.has(c.eid)); if (!cs.length) return;
  const wins = F.marks.filter(m => m.room === r.id && m.k === "window" && !map.has(m.id) && !m.cov);
  cs.forEach((c, i) => { if (wins[i]) map.set(wins[i].id, c); else loose.push({ r, c, i: i - wins.length }); });
 });
 return { map, loose };
}

/* ================= doors, windows, covers ================= */
function doorSVG(m, wa, col, pr, c) {
 const P = pr.P, iso = pr.iso, L0 = m.len, a = m.a, b = m.b, d = m.d; let h = "";
 /* 0.47.1: the wall has a real gap here – no fake gap line */
 const nn = m.swing === "out" ? [-m.n[0], -m.n[1]] : m.n, tipAt = (hg, dir, len, th) => [hg[0] + (Math.cos(th) * dir[0] + Math.sin(th) * nn[0]) * len, hg[1] + (Math.cos(th) * dir[1] + Math.sin(th) * nn[1]) * len];
 const leaf = (hg, dir, len) => {
  const tip = tipAt(hg, dir, len, wa * 1.35);
  if (iso) return `<polygon points="${pts([P(hg[0], hg[1], 0), P(tip[0], tip[1], 0), P(tip[0], tip[1], 0.95), P(hg[0], hg[1], 0.95)])}" fill="${col}" fill-opacity=".7" stroke="${col}" stroke-width="1.5"/>`;
  const arc = []; for (let k = 0; k <= 8; k++) arc.push(P(...tipAt(hg, dir, len, k / 8 * 1.35)));
  const opn = wa > 0.05; /* 0.47.1: open = orange arc, closed = calm */
  return `<polyline points="${pts(arc)}" fill="none" stroke="${opn ? col : c.calm}" stroke-opacity="${opn ? .85 : .45}" stroke-width="${opn ? 1.8 : 1.2}" stroke-dasharray="${opn ? "0" : "3 4"}"/>` + line(P(hg[0], hg[1]), P(tip[0], tip[1]), `stroke="${col}" stroke-width="${opn ? 5 : 4}" stroke-linecap="round"`);
 };
 if (m.k === "slide") {
  const sh = wa * L0 * 0.85, o = [m.n[0] * 0.1, m.n[1] * 0.1], p1 = [a[0] + d[0] * sh + o[0], a[1] + d[1] * sh + o[1]], p2 = [b[0] + d[0] * sh + o[0], b[1] + d[1] * sh + o[1]];
  if (iso) return h + `<polygon points="${pts([P(p1[0], p1[1], 0), P(p2[0], p2[1], 0), P(p2[0], p2[1], 0.95), P(p1[0], p1[1], 0.95)])}" fill="${col}" fill-opacity=".45" stroke="${col}" stroke-width="1.5"/>`;
  return h + line(P(a[0], a[1]), P(b[0], b[1]), `stroke="${c.shut}" stroke-opacity=".4" stroke-width="2"`) + line(P(...p1), P(...p2), `stroke="${col}" stroke-width="5" stroke-linecap="round"`);
 }
 if (m.k === "gate") {
  const k = 1 - wa * 0.92;
  if (iso) return h + `<polygon points="${pts([P(a[0], a[1], 0.95 * (1 - k)), P(b[0], b[1], 0.95 * (1 - k)), P(b[0], b[1], 0.95), P(a[0], a[1], 0.95)])}" fill="${col}" fill-opacity=".6" stroke="${col}"/>`;
  const e = [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
  return h + line(P(a[0], a[1]), P(b[0], b[1]), `stroke="${col}" stroke-width="2" stroke-dasharray="4 4"`) + line(P(a[0], a[1]), P(e[0], e[1]), `stroke="${col}" stroke-width="7" stroke-linecap="round"`);
 }
 if (m.k === "double") return h + leaf(a, d, L0 / 2) + leaf(b, [-d[0], -d[1]], L0 / 2);
 return h + (m.hinge === "r" ? leaf(b, [-d[0], -d[1]], L0) : leaf(a, d, L0));
}
/* 0.40: real doors and windows for the simple looks – the opening is cut into the wall, a frame sits in it;
   a door leaf (wood tone) turns on its hinge with a thin swing line, a window has a white frame and light-blue glass.
   In 3D the walls are low, so the door leaf and the window sash stand on the wall height. Open = the state colour. */
const WOOD = { light: "#c9a27a", dark: "#8a6a4c" };
function doorReal(m, wa, col, pr, c, t) {
 const P = pr.P, iso = pr.iso, a = m.a, b = m.b, d = m.d, L0 = m.len, F = X.F, z = iso ? F.wh * 0.42 : 0, dk = c.mode === "dark";
 const nn = m.swing === "out" ? [-m.n[0], -m.n[1]] : m.n, wood = mixHex(WOOD[dk ? "dark" : "light"], col, Math.min(1, wa) * 0.55), edge = mixHex(wood, "#000000", .3);
 const fr = mixHex(c.wallHi || "#ffffff", "#000000", dk ? .25 : .1), floorC = dk ? "#2a2f38" : "#e9ecef";
 let h = "";
 /* the opening: the wall is cut, a threshold lies in it */
 if (!iso) { h += (X.openCut ? line(P(a[0], a[1]), P(b[0], b[1]), `stroke="${floorC}" stroke-width="10" stroke-linecap="butt"`) : "") + line(P(a[0], a[1]), P(b[0], b[1]), `stroke="${wa > 0.02 ? col : fr}" stroke-width="${wa > 0.02 ? 3 : 2}"`); } /* 0.47.1: open = orange threshold; 0.48: shown = a frame line on the wall */
 const leaf = (hg, dir, len) => {
  const th = wa * 1.45, tip = [hg[0] + (Math.cos(th) * dir[0] + Math.sin(th) * nn[0]) * len, hg[1] + (Math.cos(th) * dir[1] + Math.sin(th) * nn[1]) * len];
  if (iso) {
   const hz = Math.min(2 * 0.42, Math.max(F.wh || z, 0.35)), thk = 0.05, /* 0.51: the real door height (2 m), also over a low wall */ nrm = [-(tip[1] - hg[1]) / len * thk, (tip[0] - hg[0]) / len * thk];
   const A = hg, B = tip, A2 = [A[0] + nrm[0], A[1] + nrm[1]], B2 = [B[0] + nrm[0], B[1] + nrm[1]];
   return `<polygon points="${pts([P(A[0], A[1], 0), P(B[0], B[1], 0), P(B[0], B[1], hz), P(A[0], A[1], hz)])}" fill="${wood}" stroke="${edge}" stroke-width=".8"/>` +
    `<polygon points="${pts([P(A[0], A[1], hz), P(B[0], B[1], hz), P(B2[0], B2[1], hz), P(A2[0], A2[1], hz)])}" fill="${mixHex(wood, "#ffffff", .3)}" stroke="${edge}" stroke-width=".6"/>`;
  }
  let s0 = "";
  if (wa > 0.05) { const arc = []; for (let k = 0; k <= 10; k++) arc.push(P(...tipAt(hg, dir, len, k / 10 * th, nn))); s0 += `<polyline points="${pts(arc)}" fill="none" stroke="${mixHex(col, c.sec, .4)}" stroke-opacity=".55" stroke-width="1.2" stroke-dasharray="3 3"/>`; }
  return s0 + line(P(hg[0], hg[1]), P(tip[0], tip[1]), `stroke="${edge}" stroke-width="5" stroke-linecap="butt"`) + line(P(hg[0], hg[1]), P(tip[0], tip[1]), `stroke="${wood}" stroke-width="3.4" stroke-linecap="butt"`);
 };
 if (m.k === "slide") {
  const sh = wa * L0 * 0.85, o = [m.n[0] * 0.08, m.n[1] * 0.08], p1 = [a[0] + d[0] * sh + o[0], a[1] + d[1] * sh + o[1]], p2 = [b[0] + d[0] * sh + o[0], b[1] + d[1] * sh + o[1]];
  if (iso) return h + `<polygon points="${pts([P(p1[0], p1[1], 0), P(p2[0], p2[1], 0), P(p2[0], p2[1], Math.max(z, .35)), P(p1[0], p1[1], Math.max(z, .35))])}" fill="${c.cyan}" fill-opacity=".35" stroke="${fr}" stroke-width="2.5"/>`;
  return h + line(P(...p1), P(...p2), `stroke="${fr}" stroke-width="4.5"`) + line(P(...p1), P(...p2), `stroke="${mixHex(c.cyan, col, wa * .6)}" stroke-width="1.6"`);
 }
 if (m.k === "double") return h + leaf(a, d, L0 / 2) + leaf(b, [-d[0], -d[1]], L0 / 2);
 return h + (m.hinge === "r" ? leaf(b, [-d[0], -d[1]], L0) : leaf(a, d, L0));
}
function tipAt(hg, dir, len, th, nn) { return [hg[0] + (Math.cos(th) * dir[0] + Math.sin(th) * nn[0]) * len, hg[1] + (Math.cos(th) * dir[1] + Math.sin(th) * nn[1]) * len]; }
function windowReal(m, wa, col, tilt, pr, c) {
 const P = pr.P, iso = pr.iso, a = m.a, b = m.b, F = X.F, dk = c.mode === "dark", fr = dk ? "#d9dee6" : "#ffffff", edge = dk ? "#5b6472" : "#9aa3b0", glass = mixHex(c.win || c.cyan, col, Math.min(1, wa) * .7);
 const lit = X.nite && m.room && X.nite.lit.has(m.room), g2 = lit ? "#ffd38a" : glass;
 if (!iso) {
  /* top view: frame across the wall thickness, two glass lines in it */
  const A = P(a[0], a[1]), B = P(b[0], b[1]);
  let h = line(A, B, `stroke="${edge}" stroke-width="10.5" stroke-linecap="butt"`) + line(A, B, `stroke="${fr}" stroke-width="8.5" stroke-linecap="butt"`) + line(A, B, `stroke="${g2}" stroke-width="2.6"`);
  if (wa > 0.02) {
   const nn = m.swing === "out" ? [-m.n[0], -m.n[1]] : m.n, th = (tilt ? 0.25 : 1.1) * wa, len = m.op === "double" ? m.len / 2 : m.len;
   const sash = (hg, dir) => { const tip = tipAt(hg, dir, len, th, nn); return line(P(hg[0], hg[1]), P(tip[0], tip[1]), `stroke="${edge}" stroke-width="3.6"`) + line(P(hg[0], hg[1]), P(tip[0], tip[1]), `stroke="${col}" stroke-width="2"`); };
   h += m.op === "double" ? sash(a, m.d) + sash(b, [-m.d[0], -m.d[1]]) : m.hinge === "r" ? sash(b, [-m.d[0], -m.d[1]]) : sash(a, m.d);
  }
  return h;
 }
 /* 3D: a window frame on top of the low wall (glass between two white frame bars); open = the sash turns in */
 /* 0.47.1: the window sits in the wall – sill, glass and lintel come with the wall pieces (markWall); here only the open sash */
 const wz = winZ(m, F.wh || (X.mz ? X.mz(m) : 1.05)), z0 = wz[0], z1 = wz[1], q = (p0, p1, za, zb) => pts([P(p0[0], p0[1], za), P(p1[0], p1[1], za), P(p1[0], p1[1], zb), P(p0[0], p0[1], zb)]);
 let h = ""; void g2; void fr; void edge;
 if (wa > 0.02) { const nn = m.swing === "out" ? [-m.n[0], -m.n[1]] : m.n, th = (tilt ? 0.3 : 1.1) * wa, tip = tipAt(a, m.d, m.len, th, nn); h += `<polygon points="${q(a, tip, z0, z1)}" fill="${col}" fill-opacity=".35" stroke="${col}" stroke-width="1.6"/>`; }
 return h;
}
/* 0.47.1: window heights in a wall of height z (units): sill at 0.9 m (at most half the wall; 0 for a floor-length window), glass up to 2.1 m */
function winZ(m, z) { const M = 0.42, sill = m.tall ? 0 : Math.min(0.9 * M, z * 0.5); return [sill, Math.max(sill + 0.05, Math.min(2.1 * M, z))]; }
/* 0.47.1: the wall piece at a door or window in the 3D looks – sill + glass + lintel, or a threshold + lintel; open = orange */
function markWall(m, g, P, F, c, z, wa, show) {
 if (!show) return lowWall(g, P, F, c, z);
 /* 0.51 (maintainer): a low wall ("half", "¾", a front wall) never cuts a door or window – it rises to its real height */
 const FH = Math.max(z, F.wh || z), low = z < FH - 0.01;
 const M = 0.42, th = (g.ext ? 0.2 : 0.12) / 2, n = [m.n[0] * th, m.n[1] * th], a = m.a, b = m.b, col = mixHex(c.calm, c.open, Math.min(1, wa));
 const q = (za, zb) => pts([P(a[0], a[1], za), P(b[0], b[1], za), P(b[0], b[1], zb), P(a[0], a[1], zb)]); let h = "";
 if (m.k === "window") {
  const [s0, s1] = winZ(m, FH), dk = c.mode === "dark", fr = dk ? "#d9dee6" : "#ffffff", lit = X.nite && m.room && X.nite.lit.has(m.room);
  if (s0 > 0.01) h += lowWall(g, P, F, c, Math.min(s0, z));
  const gl = lit ? "#ffd38a" : mixHex(c.cyan, c.open, Math.min(1, wa) * .8);
  h += `<polygon points="${q(s0, s1)}" fill="${gl}" fill-opacity="${(lit ? .85 : .4 + .35 * Math.min(1, wa)).toFixed(2)}" stroke="${wa > 0.02 ? col : fr}" stroke-width="${wa > 0.02 ? 2.4 : 1.8}" stroke-linejoin="round"/>`;
  if (z > s1 + 0.01) h += lowWall(g, P, F, c, z, s1);
  if (low && s1 > z) h += openFrame(a, b, P, Math.max(s0, 0), s1, wa > 0.02 ? col : fr, wa > 0.02 ? 2.4 : 1.8); /* 0.51: the frame above the low wall */
  return h;
 }
 /* door: a threshold across the wall (calm, open = orange) and a lintel above 2 m when the wall is higher */
 const A = [a[0] + n[0], a[1] + n[1]], B = [b[0] + n[0], b[1] + n[1]], C = [b[0] - n[0], b[1] - n[1]], D = [a[0] - n[0], a[1] - n[1]];
 h += `<polygon points="${pts([A, B, C, D].map(p => P(p[0], p[1], 0.01)))}" fill="${col}" fill-opacity="${wa > 0.02 ? .95 : .7}"/>`;
 if (z > 2 * M + 0.01) h += lowWall(g, P, F, c, z, 2 * M);
 else if (low || z < 2 * M - 0.01) h += openFrame(a, b, P, 0, 2 * M, wa > 0.02 ? col : mixHex(c.calm, "#000000", c.mode === "dark" ? 0 : .15), wa > 0.02 ? 2.4 : 1.8); /* 0.51: the door frame at 2 m above a low wall */
 return h;
}
/* 0.51: the frame of a door or window – two posts and the top bar, from z0 to z1 */
function openFrame(a, b, P, z0, z1, col, w) {
 return `<polyline class="ofr" points="${pts([P(a[0], a[1], z0), P(a[0], a[1], z1), P(b[0], b[1], z1), P(b[0], b[1], z0)])}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"/>`;
}
/* 0.48: "shown" – the wall stays whole; a window is glass in a white frame on the wall face, a door is its frame
   (the leaf comes with the openings layer). Open = orange frame, an open door shows a dark gap. */
function markPanel(m, P, c, z, wa, show, fh) {
 if (!show) return "";
 const FH = Math.max(z, fh || z); /* 0.51: real height, also above a low wall */
 const a = m.a, b = m.b, dk = c.mode === "dark", fr = dk ? "#d9dee6" : "#ffffff", opn = wa > 0.02, col = mixHex(c.calm, c.open, Math.min(1, wa));
 const q = (za, zb) => pts([P(a[0], a[1], za), P(b[0], b[1], za), P(b[0], b[1], zb), P(a[0], a[1], zb)]);
 if (m.k === "window") {
  const [s0, s1] = winZ(m, FH), top = Math.min(s1, FH - 0.01); if (top <= s0 + 0.02) return "";
  const lit = X.nite && m.room && X.nite.lit.has(m.room), gl = lit ? "#ffd38a" : mixHex(c.cyan, c.open, Math.min(1, wa) * .8);
  return `<polygon points="${q(s0, top)}" fill="${gl}" fill-opacity="${(lit ? .85 : .45 + .3 * Math.min(1, wa)).toFixed(2)}" stroke="${opn ? col : fr}" stroke-width="${opn ? 2.4 : 2}" stroke-linejoin="round"/>`;
 }
 const top = Math.min(2 * 0.42, FH - 0.01); if (top <= 0.02) return "";
 let h = opn ? `<polygon points="${q(0, top)}" fill="${dk ? "#0c0e14" : "#4a5263"}" fill-opacity="${(0.6 * Math.min(1, wa)).toFixed(2)}"/>` : "";
 return h + `<polyline points="${pts([P(a[0], a[1], 0), P(a[0], a[1], top), P(b[0], b[1], top), P(b[0], b[1], 0)])}" fill="none" stroke="${opn ? col : mixHex(c.calm, "#000000", dk ? 0 : .15)}" stroke-width="${opn ? 2.4 : 1.8}" stroke-linejoin="round"/>`;
}
function paneSVG(m, wa, col, tilt, pr, fc) {
 const P = pr.P, z0 = m.tall ? 0.02 : 0.35, z1 = 0.92; let a = m.a, b = m.b, h = "";
 /* 0.36.4: the frame in the wall stays, open or closed – the sash moves, the frame never */
 if (fc && !m._inner) { const fr = pts([P(a[0], a[1], z0), P(b[0], b[1], z0), P(b[0], b[1], z1), P(a[0], a[1], z1)]); h += `<polygon points="${fr}" fill="${fc.glass}" fill-opacity=".22" stroke="${fc.edge}" stroke-width="6" stroke-linejoin="round"/><polygon points="${fr}" fill="none" stroke="#ffffff" stroke-width="3.2" stroke-linejoin="round"/>`; }
 if (m.swing === "out") m = Object.assign({}, m, { n: [-m.n[0], -m.n[1]] }); /* 0.35.2: "opens outwards" turns the sash to the outside */
 /* 0.35: a window opens by its type – tilt only, sliding, double, or a side hinge (tilt and turn opens like swing) */
 if (m.op === "tilt" && wa > 0.02) tilt = true;
 if (m.op === "slide") { const sh = wa * m.len * 0.8, o = [m.n[0] * 0.08, m.n[1] * 0.08], p1 = [a[0] + m.d[0] * sh + o[0], a[1] + m.d[1] * sh + o[1]], p2 = [b[0] + m.d[0] * sh + o[0], b[1] + m.d[1] * sh + o[1]]; return h + `<polygon points="${pts([P(p1[0], p1[1], z0), P(p2[0], p2[1], z0), P(p2[0], p2[1], z1), P(p1[0], p1[1], z1)])}" fill="${col}" fill-opacity=".4" stroke="${col}" stroke-width="2"/>`; }
 if (m.op === "double" && !tilt) { const hm = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; return h + paneSVG(Object.assign({}, m, { op: "swing", hinge: "l", b: hm, len: m.len / 2, _inner: 1 }), wa, col, false, pr) + paneSVG(Object.assign({}, m, { op: "swing", hinge: "r", a: hm, len: m.len / 2, _inner: 1 }), wa, col, false, pr); }
 if (m.hinge === "r" && !tilt) { const t0 = a; a = b; b = t0; m = Object.assign({}, m, { a, b, d: [-m.d[0], -m.d[1]] }); }
 if (tilt) { const k = 0.25 * wa, ta = [a[0] + m.n[0] * k, a[1] + m.n[1] * k], tb = [b[0] + m.n[0] * k, b[1] + m.n[1] * k]; return h + `<polygon points="${pts([P(a[0], a[1], z0), P(b[0], b[1], z0), P(tb[0], tb[1], z1), P(ta[0], ta[1], z1)])}" fill="${col}" fill-opacity=".45" stroke="${col}" stroke-width="2"/>`; }
 const th = wa * 1.1, tip = [a[0] + (Math.cos(th) * m.d[0] + Math.sin(th) * m.n[0]) * m.len, a[1] + (Math.cos(th) * m.d[1] + Math.sin(th) * m.n[1]) * m.len];
 h += `<polygon points="${pts([P(a[0], a[1], z0), P(tip[0], tip[1], z0), P(tip[0], tip[1], z1), P(a[0], a[1], z1)])}" fill="${col}" fill-opacity="${(0.35 + 0.2 * wa).toFixed(2)}" stroke="${col}" stroke-width="2"/>`;
 return h + line(P(a[0] + (tip[0] - a[0]) * 0.15, a[1] + (tip[1] - a[1]) * 0.15, z1 - 0.08), P(a[0] + (tip[0] - a[0]) * 0.45, a[1] + (tip[1] - a[1]) * 0.45, z0 + 0.1), `stroke="#ffffff" stroke-opacity=".55" stroke-width="1.5"`);
}
function slatsSVG(m, pos, pr, c) {
 /* 0.35: the blind is drawn in its window (top of the window down to its position); no symbol, the % is in the popup */
 const P = pr.P, a = m.a, b = m.b, cover = (100 - pos) / 100, z1 = 0.92, z0 = z1 - (m.tall ? 0.9 : 0.57) * cover;
 let h = cover > 0.01 ? `<polygon points="${pts([P(a[0], a[1], z0), P(b[0], b[1], z0), P(b[0], b[1], z1), P(a[0], a[1], z1)])}" fill="${c.shut}" fill-opacity=".6"/>` : "";
 for (let z = z1 - 0.06; z > z0; z -= 0.07) h += line(P(a[0], a[1], z), P(b[0], b[1], z), `stroke="#ffffff" stroke-opacity=".5" stroke-width="1"`);
 return h;
}
function openingsSVG(c, L, pr, t, id, bg, V, covers, hit) {
 const F = X.F, P = pr.P, at = (x, y, z) => P(x, y, z || 0), up = z => pr.iso ? z : 0, gap = bg === "#ffffff" ? "#ffffff" : "#1a1d2e"; let h = "";
 /* projected box of a room (its biggest rectangle), a little inside the walls: cover labels stay in their room */
 const boxOf = r => { const q = quad(P, r.big, 0), xs = q.map(p => p[0]), ys = q.map(p => p[1]), e = 5 * ICS; return [Math.min(...xs) + e, Math.min(...ys) + e, Math.max(...xs) - Math.min(...xs) - 2 * e, Math.max(...ys) - Math.min(...ys) - 2 * e]; };
 const pctTx = pos => pos < 100 && !X.small ? pos + " %" : "";
 if (!pr.iso) F.marks.forEach(m => { const a = at(m.a[0], m.a[1]), b = at(m.b[0], m.b[1]), e = 6; occAdd([Math.min(a[0], b[0]) - e, Math.min(a[1], b[1]) - e, Math.abs(a[0] - b[0]) + 2 * e, Math.abs(a[1] - b[1]) + 2 * e]); });
 F.marks.forEach(m => {
  const ms = V.D && V.D.marks[m.id], st = ms ? ms.st : "closed", wa = V.wa[m.id] != null ? V.wa[m.id] : (st !== "closed" ? 1 : 0);
  const isDoor = m.k !== "window", tilt = st === "tilt" || (!isDoor && m.op === "tilt" && st !== "closed") || (st === "closed" && V.lastSt[m.id] === "tilt"), col = mixHex(isDoor ? c.door : c.win, c.open, wa); /* 0.42: open = orange, tilted too */
  const A = m.a, B = m.b, cen = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], ic = (dist, z) => at(cen[0] + m.n[0] * dist, cen[1] + m.n[1] * dist, up(z == null ? 1.4 : z));
  if (L.openings) {
   if (isDoor && !m.eid && L.doorPass && m.k !== "gate") {
    /* 0.36.4: a door without a sensor is a passage – only the frame in the wall, no leaf */
    const a = at(A[0], A[1]), b = at(B[0], B[1]), fe = mixHex(c.shut, "#000000", 0.25);
    if (pr.iso) { const zt = 0.84; [A, B].forEach(p0 => { h += line(P(p0[0], p0[1], 0), P(p0[0], p0[1], zt), `stroke="${fe}" stroke-width="3" stroke-linecap="round"`); }); h += line(P(A[0], A[1], zt), P(B[0], B[1], zt), `stroke="${fe}" stroke-width="3" stroke-linecap="round"`); }
    else { const nx = -(b[1] - a[1]), ny = b[0] - a[0], nl = Math.hypot(nx, ny) || 1, j = 5 / nl; [a, b].forEach(p0 => { h += line([p0[0] - nx * j, p0[1] - ny * j], [p0[0] + nx * j, p0[1] + ny * j], `stroke="${fe}" stroke-width="3" stroke-linecap="round"`); }); }
   } else if (isDoor) {
    h += pf().simple && m.k !== "gate" ? doorReal(m, wa, col, pr, c, t) : doorSVG(m, wa, col, pr, c);
    const lk = m.room ? RD(V, m.room).lock : null;
    if (m.front && lk) { const o = ic(-0.75); h += disc(o[0] - 12 * ICS, o[1], 11, col, "door") + disc(o[0] + 12 * ICS, o[1], 10, lk.locked ? c.calm : c.open, lk.locked ? "lock" : "unlock"); hit(o, 22, "mark", m); }
    else if (wa > 0.5 || m.k === "gate") { const o = ic(0.65); h += disc(o[0], o[1], 10, col, m.k === "gate" ? "car" : "door"); hit(o, 14, "mark", m); }
   } else if (pf().simple) { h += windowReal(m, wa, col, tilt, pr, c); if (wa > 0.5) { const o = ic(0.5, pr.iso ? 0.6 : 0); h += disc(o[0], o[1], 10, col, "window"); hit(o, 14, "mark", m); } }
   else if (pr.iso) { if (wa > 0.02) h += paneSVG(m, wa, col, tilt, pr, null); if (wa > 0.5) { const o = ic(0, 1.4); h += disc(o[0], o[1], 11, col, "window"); hit(o, 14, "mark", m); } }
   else {
    /* 0.47.1: the window is a real gap in the wall – two thin calm glass lines and the jambs; open = an orange line */
    const a = at(A[0], A[1]), b = at(B[0], B[1]), nx = -(b[1] - a[1]), ny = b[0] - a[0], nl = Math.hypot(nx, ny) || 1, j = 5 / nl, o2 = 2.2 / nl, opn = wa > 0.02;
    if (!X.openCut) h += line(a, b, `stroke="${mixHex(c.cyan, c.open, Math.min(1, wa))}" stroke-width="3" stroke-opacity=".85"`); /* 0.48: shown – glass in the wall */
    [a, b].forEach(p0 => { h += line([p0[0] - nx * j, p0[1] - ny * j], [p0[0] + nx * j, p0[1] + ny * j], `stroke="${c.calm}" stroke-width="2.4" stroke-linecap="round"`); });
    [-1, 1].forEach(sg => { h += line([a[0] + nx * o2 * sg, a[1] + ny * o2 * sg], [b[0] + nx * o2 * sg, b[1] + ny * o2 * sg], `stroke="${opn ? col : c.calm}" stroke-width="1.4" stroke-opacity="${opn ? .6 : .9}"`); });
    if (opn) {
     if (STYLES[X.style].glow && glowOn() && c.mode === "dark") h += line(a, b, `stroke="${col}" stroke-width="14" opacity="${(wa * (0.25 + 0.15 * Math.sin(t * 3))).toFixed(2)}" filter="url(#${id}bl)"`);
     h += line(a, b, `stroke="${col}" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="${tilt ? "4 4" : "0"}" opacity="${Math.max(.4, wa).toFixed(2)}"`);
     if (wa > 0.5) { const o = ic(0.5, 0); h += disc(o[0], o[1], 11, col, "window"); hit(o, 14, "mark", m); }
    }
   }
  }
  const cv = covers.map.get(m.id);
  if (L.covers && cv) {
   const ref = { eid: cv.eid, rid: m.room };
   if (pr.iso) { h += slatsSVG(m, cv.pos, pr, c); hit(P(cen[0], cen[1], 0.65), 14, "ent", ref); }
   else {
    /* flat: a thin violet band on the inner side of the window; its length shows how far the blind is closed */
    const shut = (100 - cv.pos) / 100, off = 7 / pr.s;
    if (shut > 0.01) { const a0 = [A[0] + m.n[0] * off, A[1] + m.n[1] * off], b0 = [a0[0] + m.d[0] * m.len * shut, a0[1] + m.d[1] * m.len * shut]; h += line(at(a0[0], a0[1]), at(b0[0], b0[1]), `stroke="${c.shut}" stroke-width="4" stroke-linecap="round"`); }
    /* 0.35 (maintainer): no blind symbol at the window – the band shows it, a tap shows the position */
    hit(at(cen[0], cen[1]), 14, "ent", ref);
   }
  }
 });
 if (L.covers) covers.loose.forEach(({ r, c: cv, i }) => {
  const b = r.big, rr = 10 * ICS, spots = [];
  for (let yy = 0.5; yy < b[3] - 0.3 && spots.length < 24; yy += 0.9) for (let xx = 0.6 + i * 1.2; xx < b[2] - 0.3 && spots.length < 24; xx += 1.2) spots.push(at(b[0] + xx, b[1] + yy, up(1)));
  const o = spots.find(q => occFree([q[0] - rr, q[1] - rr, 2 * rr, 2 * rr])); if (!o) return;
  const bc = cv.pos > 0 ? c.open : c.calm; h += disc(o[0], o[1], 10, bc, "blind"); lab(o, 10, pctTx(cv.pos), bc, { within: pr.iso ? null : boxOf(r) }); hit(o, 14, "ent", { eid: cv.eid, rid: r.id }); });
 return h;
}
/* ================= protection and alarms ================= */
function protectSVG(c, pr, t, id, V) {
 const F = X.F, PROT = V.D ? V.D.prot : 0; if (!PROT || !F.inside.length) return "";
 const sm = pf().simple, P = pr.P, z = 0, col = c.alert; let h = ""; /* 0.40: calm shell on the low walls in the simple looks */
 if (PROT === 2) F.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="${c.ground}" fill-opacity=".3"/>`; }));
 const glow = PROT === 2 ? (0.42 + 0.2 * Math.sin(t * 1.1)) : 0.3;
 const hb = F.inside.flatMap(r => r.rects.flatMap(q => quad(P, q, 0))), xs = hb.map(p => p[0]), ys = hb.map(p => p[1]);
 const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2, rx = (Math.max(...xs) - Math.min(...xs)) * 0.95, ry = (Math.max(...ys) - Math.min(...ys)) * 0.95, ga = PROT === 2 ? (0.3 + 0.12 * Math.sin(t * 1.1)) : 0.24;
 h = `<defs><radialGradient id="${id}pg"><stop offset="0" stop-color="${col}" stop-opacity="${(ga * 0.35).toFixed(2)}"/><stop offset=".55" stop-color="${col}" stop-opacity="${(sm && PROT !== 2 ? ga * 0.35 : ga).toFixed(2)}"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></radialGradient></defs><ellipse cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" rx="${rx.toFixed(0)}" ry="${ry.toFixed(0)}" fill="url(#${id}pg)"/>` + h;
 if (pr.iso) { X.floorL += h; h = ""; } /* 0.48: in 3D the tint lies on the floor under the walls; the line follows the wall tops (wall pass) */
 if (!pr.iso && (!sm || PROT === 2)) F.ext.forEach(g => { h += line(P(g[0], g[1], z), P(g[2], g[3], z), `stroke="${col}" stroke-width="${PROT === 2 ? 24 : 14}" stroke-opacity="${glow.toFixed(2)}" filter="url(#${id}bl)" stroke-linecap="round"`); });
 if (!pr.iso) F.ext.forEach(g => { const a = P(g[0], g[1], z), b = P(g[2], g[3], z); h += PROT === 2 ? line(a, b, `stroke="${col}" stroke-width="4.5" stroke-linecap="round"`) : line(a, b, `stroke="${col}" stroke-width="4" stroke-linecap="round" stroke-dasharray="1 10" stroke-dashoffset="${(-(t * 4) % 11).toFixed(1)}"`); });
 if (PROT === 1 && !pr.iso) F.marks.forEach(m => { const p = P(m.x, m.y, 0); h += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(5 * ICS).toFixed(1)}" fill="${col}" stroke="${c.ground}" stroke-width="1.5"/>`; });
 if (PROT === 2) F.rooms.forEach(r => { const M = RD(V, r.id).motion; if (!M) return; const q = posOf(F, M.eids, autoPos.pir(r.big)), p = P(q[0], q[1], pr.iso ? 1.1 : 0); h += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(16 * ICS).toFixed(1)}" fill="none" stroke="${col}" stroke-width="2.5"/>`; });
 const bb = F.inside.flatMap(r => r.rects.flatMap(q => quad(P, q, z))), x = Math.min(...bb.map(p => p[0])), y = Math.min(...bb.map(p => p[1]));
 h += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(17 * ICS + 6 + 3 * Math.sin(t * 0.9)).toFixed(1)}" fill="none" stroke="${col}" stroke-opacity=".5" stroke-width="2"/>` + disc(x, y, 17, col, PROT === 2 ? "shieldLock" : "moon");
 return h;
}
function alarmSVG(c, pr, t, V) {
 const F = X.F, P = pr.P; let h = "";
 if (!V.D) return "";
 V.D.alarms.filter(A => A.fi === F.fi).forEach(A => {
  const r = F.byId[A.rid]; if (!r) return;
  const col = c.alert, a = (t * 1.6) % 1;
  r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="${col}" fill-opacity="${(0.12 + 0.18 * Math.abs(Math.sin(t * 4))).toFixed(2)}" stroke="${col}" stroke-width="4"/>`; });
  let p = P(r.c[0], r.c[1], pr.iso ? 1 : 0);
  if (A.type === "fire") for (let k = 0; k < 6; k++) { const ph = (t * 0.45 + k / 6) % 1; h += `<circle cx="${(p[0] + Math.sin(k * 2.1 + t) * 16).toFixed(1)}" cy="${(p[1] - ph * 80).toFixed(1)}" r="${(8 + ph * 18).toFixed(1)}" fill="${c.grey}" opacity="${(0.5 * (1 - ph)).toFixed(2)}"/>`; }
  if (A.type === "gas") for (let k = 0; k < 3; k++) { const ph = (t * 0.4 + k / 3) % 1; h += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(20 + ph * 80).toFixed(1)}" fill="${col}" opacity="${(0.2 * (1 - ph)).toFixed(2)}"/>`; }
  if (A.type === "water") for (let k = 0; k < 2; k++) { const ph = (t * 0.5 + k / 2) % 1; h += `<ellipse cx="${p[0].toFixed(1)}" cy="${(p[1] + 8).toFixed(1)}" rx="${(14 + ph * 50).toFixed(1)}" ry="${(6 + ph * 20).toFixed(1)}" fill="none" stroke="${c.cyan}" stroke-width="2.5" opacity="${(0.7 * (1 - ph)).toFixed(2)}"/>`; }
  if (A.type === "burglar") {
   const ms = F.marks.filter(m => m.room === r.id), m = ms.find(x => V.D.marks[x.id] && V.D.marks[x.id].st !== "closed") || ms.find(x => x.k === "window") || ms[0];
   if (m) {
    const z = pr.iso ? 0.6 : 0, fl = Math.sin(t * 8) > 0; h += line(P(m.a[0], m.a[1], z), P(m.b[0], m.b[1], z), `stroke="${fl ? c.alert : "#ffffff"}" stroke-width="11" stroke-linecap="round"`);
    const path = []; for (let k = 0; k <= 10; k++) { const f = k / 10; path.push(P(m.x + (r.c[0] - m.x) * f, m.y + (r.c[1] - m.y) * f, 0)); }
    h += `<polyline points="${pts(path)}" fill="none" stroke="${c.alert}" stroke-width="3.5" stroke-dasharray="7 6" stroke-dashoffset="${(-(t * 30) % 13).toFixed(1)}"/>`; p = P(m.x + m.n[0] * 0.6, m.y + m.n[1] * 0.6, z);
   }
  }
  h += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(16 + a * 60).toFixed(1)}" fill="none" stroke="${col}" stroke-width="4" opacity="${(1 - a).toFixed(2)}"/>` + disc(p[0], p[1], 18, col, ALG[A.type]);
 });
 return h;
}

/* ================= static layer ================= */
function renderStatic(style, c, L, id) {
 L = lay(L);
 const F = X.F, st = STYLES[style], pr = proj(style, L), P = pr.P, s = pr.s, vb = pr.vb; let h = "";
 const vis = F.rooms.filter(r => !r.out || L.outdoor), outs = vis.filter(r => r.out).sort((a, b) => F.area(b) - F.area(a)), faint = c.mode === "dark" ? "rgba(255,255,255,.035)" : "rgba(0,0,0,.045)";
 h += `<defs><pattern id="${id}wood" width="${(s * 0.9).toFixed(1)}" height="${(s * 0.18).toFixed(1)}" patternUnits="userSpaceOnUse"><rect width="${(s * 0.9).toFixed(1)}" height="${(s * 0.18).toFixed(1)}" fill="${c.floor}"/><path d="M0 ${(s * 0.18).toFixed(1)}H${(s * 0.9).toFixed(1)}M${(s * 0.45).toFixed(1)} 0V${(s * 0.18).toFixed(1)}" stroke="${faint}"/></pattern><pattern id="${id}zh" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="${c.out}"/><line x1="0" y1="0" x2="0" y2="10" stroke="${c.zline}" stroke-opacity=".4" stroke-width="2.2"/></pattern><pattern id="${id}grass" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="${c.out}"/><circle cx="3" cy="4" r="1" fill="${c.lime}" fill-opacity=".14"/><circle cx="9" cy="9" r="1" fill="${c.lime}" fill-opacity=".14"/></pattern><pattern id="${id}g1" width="${(s / 2).toFixed(2)}" height="${(s / 2).toFixed(2)}" patternUnits="userSpaceOnUse"><path d="M0 0H${(s / 2).toFixed(2)}M0 0V${(s / 2).toFixed(2)}" stroke="${c.grid}" stroke-width=".6"/></pattern><pattern id="${id}g2" width="${s.toFixed(2)}" height="${s.toFixed(2)}" patternUnits="userSpaceOnUse"><path d="M0 0H${s.toFixed(2)}M0 0V${s.toFixed(2)}" stroke="${c.grid}" stroke-width="1.1"/></pattern>`;
 vis.forEach(r => { h += `<clipPath id="${id}c${r.id}">${r.rects.map(q => `<polygon points="${pts(quad(P, q, 0))}"/>`).join("")}</clipPath>`; });
 h += `<radialGradient id="${id}halo"><stop offset="0" stop-color="${c.people}" stop-opacity=".4"/><stop offset="1" stop-color="${c.people}" stop-opacity="0"/></radialGradient><radialGradient id="${id}pres"><stop offset="0" stop-color="${c.motion}" stop-opacity=".28"/><stop offset="1" stop-color="${c.lime}" stop-opacity="0"/></radialGradient><radialGradient id="${id}tvg"><stop offset="0" stop-color="${c.motion}" stop-opacity=".45"/><stop offset="1" stop-color="${c.motion}" stop-opacity="0"/></radialGradient>`;
 h += `<filter id="${id}sh" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="0" dy="4" stdDeviation="7" flood-color="${c.shade}"/></filter><filter id="${id}bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>`; /* 0.37: bl2 = the soft bloom of light */
 const sk = shK(), shc = c.mode === "dark" ? "#000000" : "#26303f";
 if (sk) { /* 0.40: shadows – along the walls inside (ao), the house on the ground (hs), under furniture (fs) */
  h += `<filter id="${id}ao" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="${(s * 0.2).toFixed(1)}"/></filter><filter id="${id}hs" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="${(s * 0.3).toFixed(1)}"/></filter>`;
  h += `<filter id="${id}fs" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="${(s * 0.05).toFixed(1)}" dy="${(s * 0.1).toFixed(1)}" stdDeviation="${(s * 0.08).toFixed(1)}" flood-color="${shc}" flood-opacity="${Math.min(.9, (c.mode === "dark" ? .55 : .32) * sk).toFixed(2)}"/></filter>`;
  h += `<clipPath id="${id}inA">${F.inside.map(r => r.rects.map(q => `<polygon points="${pts(quad(P, q, 0))}"/>`).join("")).join("")}</clipPath>`;
 }
 h += `</defs><rect x="${vb[0] - 4 * vb[2]}" y="${vb[1] - 4 * vb[3]}" width="${9 * vb[2]}" height="${9 * vb[3]}" fill="${c.ground}"/>`;
 outs.forEach(r => {
  r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="url(#${id}zh)"/>`; }); /* 0.51: a zone is hatched with a dashed edge in every look */
  r.outl.forEach(g => { h += line(P(g[0], g[1], 0), P(g[2], g[3], 0), `stroke="${c.zline}" stroke-opacity=".9" stroke-width="2" stroke-dasharray="8 6"`); });
 });
 if (sk) { h += `<g filter="url(#${id}hs)" opacity="${Math.min(.9, (c.mode === "dark" ? .55 : .26) * sk).toFixed(2)}" transform="translate(${(s * 0.15).toFixed(1)} ${(s * 0.3).toFixed(1)})">`; F.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="${shc}"/>`; })); h += "</g>"; }
 F.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="${pf().tint ? floorTint(c, c[r.col]) : c.floor}"${pr.iso ? ` filter="url(#${id}sh)"` : ""}/>`; }));
 if (!pr.iso && st.mat && !pf().simple) F.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="url(#${id}wood)"/>`; }));
 if (!pf().simple) F.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="${c[r.col]}" fill-opacity="${c.tint}"/>`; }));
 F.fopen.forEach(o => { h += floorOpenSVG(F, o, pr, c); }); /* 0.51: the hole lies on the plate – the floor is cut there */
 if (!pr.iso && L.grid) { const bb = F.bb, q = quad(P, [bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]], 0), x0 = Math.min(...q.map(p => p[0])), y0 = Math.min(...q.map(p => p[1])), x1 = Math.max(...q.map(p => p[0])), y1 = Math.max(...q.map(p => p[1])); h += `<rect x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" width="${(x1 - x0).toFixed(1)}" height="${(y1 - y0).toFixed(1)}" fill="url(#${id}g1)"/><rect x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" width="${(x1 - x0).toFixed(1)}" height="${(y1 - y0).toFixed(1)}" fill="url(#${id}g2)"/>`; }
 if (sk) { h += `<g clip-path="url(#${id}inA)"><g filter="url(#${id}ao)" opacity="${Math.min(.9, (c.mode === "dark" ? .55 : .3) * sk).toFixed(2)}">`; F.roomSegs.concat(F.iw, F.ext).forEach(g => { h += line(P(g[0], g[1], 0), P(g[2], g[3], 0), `stroke="${shc}" stroke-width="${(s * 0.5).toFixed(1)}" stroke-linecap="round"`); }); h += "</g></g>"; }
 X.furnIso = X.furnIso || {}; const fiso = X.furnIso[id + "|" + F.fi] = [];
 if (pr.iso) F.fopen.forEach(o => { floorOpenRail(F, o).forEach(g => { fiso.push(railSVG(g, pr, c)); }); }); /* 0.51: the low railing goes into the depth order with the walls */ /* 0.48: one list per drawing (map, each style card); 3D stairs and furniture go into the depth order with the walls */
 F.stairs.forEach((q, qi) => { const sv = stairSVG(q, F.sinfo[qi] || {}, pr, pf().tint ? Object.assign({}, c, { stair: roomTone(c, F, q[0] + q[2] / 2, q[1] + q[3] / 2) }) : c, F); if (pr.iso) fiso.push({ k: 0, svg: sv, r: q }); else h += sv; });
 if (!pr.iso) {
  {
   if (st.glow && glowOn() && c.mode === "dark") F.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="none" stroke="${c[r.col]}" stroke-opacity=".2"/>`; }));
   const sm = pf().simple, wi = sm ? 5.5 : 4, we = sm ? 10 : 7.5;
   const cR = X.openCut ? F.cut.room.concat(F.cut.iw) : F.roomSegs.concat(F.iw), cE = X.openCut ? F.cut.ext : F.ext; /* 0.47.1: real gaps; 0.48: or whole walls ("shown") */
   if (sm) { const shc = c.mode === "dark" ? "#000000" : "#5a6474"; cR.forEach(g => { h += line(P(g[0], g[1] + 0.03), P(g[2], g[3] + 0.03), `stroke="${shc}" stroke-opacity=".22" stroke-width="${wi + 3}" stroke-linecap="square"`); }); cE.forEach(g => { h += line(P(g[0], g[1] + 0.04), P(g[2], g[3] + 0.04), `stroke="${shc}" stroke-opacity=".25" stroke-width="${we + 4}" stroke-linecap="square"`); }); }
   cR.forEach(g => { h += line(P(g[0], g[1]), P(g[2], g[3]), `stroke="${c.wall}" stroke-width="${wi}" stroke-linecap="square"`); });
   cE.forEach(g => { h += line(P(g[0], g[1]), P(g[2], g[3]), `stroke="${c.wall}" stroke-width="${we}" stroke-linecap="square"`); });
  }
 }
 /* 0.28: furniture – real heights in metres, the walls are 2.5 m (1.05 units) */
 if (F.furn.length) {
  const FH = { sideboard: 0.8, shelf: 1.9, cupboard: F.wh / 0.42, kitchen: 0.9, island: 0.9, table: 0.75, sofa: 0.8, bed: 0.5, wardrobe: 2, desk: 0.75, bath: 0.55, shower: 0.25, wc: 0.4, sink: 0.85, pool: 0.02, jacuzzi: 0.35, car: 0.02, monitor: 1.2, wall_display: 0.02, fireplace: 1.05, aquarium: 1.3 };
  const WET = { pool: 1, jacuzzi: 1, car: 1, pergola: 1 };
  const ok = (q, kind) => vis.some(r => (!r.out || WET[kind]) && r.rects.some(rq => q[0] + q[2] / 2 >= rq[0] && q[0] + q[2] / 2 <= rq[0] + rq[2] && q[1] + q[3] / 2 >= rq[1] && q[1] + q[3] / 2 <= rq[1] + rq[3]));
  /* 0.36.6: in 3D every piece is sorted in with the walls by depth (walls in front cover it, walls behind do not) */
  /* 0.48: fiso is made above (with the stairs) */ const h0 = h;
  F.furn.filter(u => ok(u.r, u.kind)).forEach(u => {
   const q = u.r;
   if (WET[u.kind]) return;
   if (pr.iso) { const st = h.length; drawFurn(u, q); const svg = sk ? `<g filter="url(#${id}fs)">${h.slice(st)}</g>` : h.slice(st); h = h.slice(0, st); const cp = P(q[0] + q[2] / 2, q[1] + q[3] / 2, 0); fiso.push({ k: cp[1], svg, r: q }); return; }
   if (sk) h += `<g filter="url(#${id}fs)">`; drawFurn(u, q); if (sk) h += "</g>";
  });
  function drawFurn(u, q) { /* 0.31: pool, jacuzzi and car are drawn live (water moves, the car comes and goes); 0.36: the pergola too */
   RC = pf().simple ? roomTone(c, F, q[0] + q[2] / 2, q[1] + q[3] / 2) : null;
   if (u.kind === "sofa_corner") { /* 0.36: an L – two blocks (or the L outline flat) */
    if (!pr.iso) { h += `<polygon points="${pts(sofaLc(q, u.turn, u.depth).map(p => P(p[0], p[1], 0)))}" fill="${RC || c.furn}" fill-opacity="${RC ? .95 : c.mode === "dark" ? .16 : .13}" stroke="${RC || c.furn}" stroke-opacity=".55" stroke-width="1.3" stroke-linejoin="round"/>`; return; }
    sofaArms(q, u.turn, u.depth).forEach(a => { h += boxSVG(P, a, 0.8 * 0.42, c, RC, RC ? .95 : 0); }); return; }
   h += furnSVG(F, u, pr, c); /* 0.36.1: furniture looks like furniture (flat and 3D) */
   RC = null;
  }
  void h0;
 }
 if (L.areaLines) F.open.forEach(g => { h += line(P(g[0], g[1], 0), P(g[2], g[3], 0), `stroke="${c.sec}" stroke-opacity=".45" stroke-width="1.5" stroke-dasharray="2 6" stroke-linecap="round"`); });
 return h;
}

/* 0.35: stairs as steps along their walking line (straight, round a corner, with a turn); in 3D they rise to the next
   floor (real wall height), landings stay flat; without a line: one straight run along the long side */
function stairPathOf(q, si) {
 if (si.path && si.path.length >= 2) return { pts: si.path, w: si.w || 1 };
 const hz = q[2] >= q[3];
 return { pts: hz ? [[q[0], q[1] + q[3] / 2], [q[0] + q[2], q[1] + q[3] / 2]] : [[q[0] + q[2] / 2, q[1]], [q[0] + q[2] / 2, q[1] + q[3]]], w: hz ? q[3] : q[2] };
}
/* 0.51: a floor opening – stair hole or open space. Flat: calm grey, steps, arrow down. 3D: a pit (the far cut edges of the
   slab go down), steps that go down in a stair hole; a low railing (0.9 m) on the edges that are not a wall (floorOpenRail). */
function floorOpenSVG(F, o, pr, c) {
 const P = pr.P, q = o.rect, col = c.calm, pit = quad(P, q, 0), lng = q[2] >= q[3], len = lng ? q[2] : q[3], n = clamp(Math.round(len / 0.27), 3, 16);
 let h = `<g class="fopen ${o.kind}"><polygon points="${pts(pit)}" fill="${c.ground}"/>`;
 if (pr.iso) {
  const D = F.wh * 0.7, cy = P(q[0] + q[2] / 2, q[1] + q[3] / 2, 0)[1], C4 = [[q[0], q[1]], [q[0] + q[2], q[1]], [q[0] + q[2], q[1] + q[3]], [q[0], q[1] + q[3]]];
  [[0, 1], [1, 2], [2, 3], [3, 0]].forEach(e => { const a = C4[e[0]], b = C4[e[1]]; if (P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)[1] >= cy) return;
   h += `<polygon points="${pts([P(a[0], a[1], 0), P(b[0], b[1], 0), P(b[0], b[1], -D), P(a[0], a[1], -D)])}" fill="${col}" fill-opacity=".22"/>`; });
  if (o.kind === "stair") for (let j = n - 1; j >= 0; j--) { const t0 = j / n, t1 = (j + 1) / n, z = -D * (j + 1) / n, sq = lng ? [q[0] + q[2] * t0, q[1], q[2] / n, q[3]] : [q[0], q[1] + q[3] * t0, q[2], q[3] / n]; void t1;
   h += `<polygon points="${pts(quad(P, sq, z))}" fill="${c.stair || col}" fill-opacity=".55" stroke="${col}" stroke-opacity=".6" stroke-width="1"/>`; }
  return h + `<polygon points="${pts(pit)}" fill="none" stroke="${col}" stroke-opacity=".85" stroke-width="1.4"/></g>`;
 }
 h += `<polygon points="${pts(pit)}" fill="${col}" fill-opacity=".14" stroke="${col}" stroke-opacity=".8" stroke-width="1.5" stroke-dasharray="5 3"/>`;
 if (o.kind === "stair") for (let j = 1; j < n; j++) { const f = j / n; h += lng ? line(P(q[0] + q[2] * f, q[1] + 0.08, 0), P(q[0] + q[2] * f, q[1] + q[3] - 0.08, 0), `stroke="${col}" stroke-opacity=".6" stroke-width="1.1"`) : line(P(q[0] + 0.08, q[1] + q[3] * f, 0), P(q[0] + q[2] - 0.08, q[1] + q[3] * f, 0), `stroke="${col}" stroke-opacity=".6" stroke-width="1.1"`); }
 const m0 = P(q[0] + q[2] / 2, q[1] + q[3] / 2, 0), a = clamp(Math.min(q[2], q[3]) * pr.s * 0.28, 6, 18);
 return h + `<path d="M${m0[0].toFixed(1)} ${(m0[1] - a).toFixed(1)}V${(m0[1] + a).toFixed(1)}M${(m0[0] - a * 0.55).toFixed(1)} ${(m0[1] + a * 0.45).toFixed(1)}L${m0[0].toFixed(1)} ${(m0[1] + a).toFixed(1)}L${(m0[0] + a * 0.55).toFixed(1)} ${(m0[1] + a * 0.45).toFixed(1)}" fill="none" stroke="${col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>`;
}
/* 0.51: the open edges of a floor opening – not on a wall; a stair hole stays open at its short ends (the way up) */
function floorOpenRail(F, o) {
 const q = o.rect, lng = q[2] >= q[3], E4 = [[q[0], q[1], q[0] + q[2], q[1]], [q[0] + q[2], q[1], q[0] + q[2], q[1] + q[3]], [q[0], q[1] + q[3], q[0] + q[2], q[1] + q[3]], [q[0], q[1], q[0], q[1] + q[3]]];
 return E4.filter((g, i) => { if (o.kind === "stair" && (i % 2 === 0) !== lng) return false; const mx = (g[0] + g[2]) / 2, my = (g[1] + g[3]) / 2;
  return !F.inside.some(r => r.rects.some(w => g[0] === g[2] ? (Math.abs(mx - w[0]) < 0.1 || Math.abs(mx - w[0] - w[2]) < 0.1) && my >= w[1] && my <= w[1] + w[3] : (Math.abs(my - w[1]) < 0.1 || Math.abs(my - w[1] - w[3]) < 0.1) && mx >= w[0] && mx <= w[0] + w[2])); });
}
function railSVG(g, pr, c) {
 const P = pr.P, Z = 0.9 * 0.42, col = c.calm, a = P(g[0], g[1], 0), b = P(g[2], g[3], 0), a2 = P(g[0], g[1], Z), b2 = P(g[2], g[3], Z);
 const svg = `<g class="frail"><polygon points="${pts([a, b, b2, a2])}" fill="${col}" fill-opacity=".14"/>${line(a2, b2, `stroke="${col}" stroke-width="2" stroke-linecap="round"`)}${line(a, a2, `stroke="${col}" stroke-width="1.4"`)}${line(b, b2, `stroke="${col}" stroke-width="1.4"`)}</g>`;
 return { k: (a[1] + b[1]) / 2, svg, r: g[1] === g[3] ? [Math.min(g[0], g[2]), g[1] - 0.02, Math.abs(g[2] - g[0]), 0.04] : [g[0] - 0.02, Math.min(g[1], g[3]), 0.04, Math.abs(g[3] - g[1])] };
}
function stairSVG(q, si, pr, c, F) {
 const P = pr.P, col = c.stair, sp = stairPathOf(q, si), Pt = sp.pts, w2 = sp.w / 2; let h = `<polygon points="${pts(quad(P, q, 0))}" fill="${col}" fill-opacity=".08" stroke="${col}" stroke-opacity=".45" stroke-width="1.2" stroke-dasharray="4 4"/>`;
 const runs = []; let tot = 0;
 for (let i = 0; i + 1 < Pt.length; i++) { const a = Pt[i], b = Pt[i + 1], L0 = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L0 < 0.05) continue; const s0 = i > 0 ? w2 : 0, s1 = i + 2 < Pt.length ? L0 - w2 : L0; runs.push({ a, d: [(b[0] - a[0]) / L0, (b[1] - a[1]) / L0], s0, s1 }); tot += Math.max(0, s1 - s0); }
 if (!runs.length || tot <= 0) return h;
 const n = clamp(Math.round(tot / 0.27), 3, 40), stepL = tot / n, up = si.dir !== "down", Z = pr.iso && up ? F.wh : 0, steps = [];
 let k = 0;
 runs.forEach((r, ri) => {
  const m = Math.max(1, Math.round((r.s1 - r.s0) / stepL));
  for (let j = 0; j < m && k < n; j++, k++) {
   const t0 = r.s0 + (r.s1 - r.s0) * j / m, t1 = r.s0 + (r.s1 - r.s0) * (j + 1) / m, nx = [-r.d[1], r.d[0]];
   const pa = [r.a[0] + r.d[0] * t0, r.a[1] + r.d[1] * t0], pb = [r.a[0] + r.d[0] * t1, r.a[1] + r.d[1] * t1];
   steps.push({ c: [pa[0] + nx[0] * w2, pa[1] + nx[1] * w2], d: [pa[0] - nx[0] * w2, pa[1] - nx[1] * w2], e: [pb[0] - nx[0] * w2, pb[1] - nx[1] * w2], f: [pb[0] + nx[0] * w2, pb[1] + nx[1] * w2], z: Z * (k + 1) / n, ri });
  }
  /* the landing at the corner: flat, at the height of the last step */
  if (ri + 1 < runs.length) { const e = [r.a[0] + r.d[0] * (r.s1 + w2), r.a[1] + r.d[1] * (r.s1 + w2)]; steps.push({ land: [e[0] - w2, e[1] - w2, sp.w, sp.w], z: Z * k / n }); }
 });
 const sh = c.mode === "dark" ? 0.34 : 0.26;
 /* every step is a solid block from the floor up to its tread – drawn far to near, like furniture */
 const blocks = steps.map(st => { const cs = st.land ? corners(st.land) : [st.c, st.d, st.e, st.f]; const g = cs.map(p => P(p[0], p[1], 0)); return { cs, z: st.z, land: !!st.land, k: g.reduce((a0, p) => a0 + p[1], 0) / 4 }; }).sort((A, B) => A.k - B.k);
 blocks.forEach(bk => {
  if (pr.iso && bk.z > 0) [0, 1, 2, 3].map(i => { const a = bk.cs[i], b = bk.cs[(i + 1) % 4]; return [P(a[0], a[1], 0), P(b[0], b[1], 0), P(b[0], b[1], bk.z), P(a[0], a[1], bk.z)]; }).sort((A, B) => (A[0][1] + A[1][1]) - (B[0][1] + B[1][1])).forEach(fc => { h += `<polygon points="${pts(fc)}" fill="${mixHex(col, "#ffffff", 0.5)}" stroke="${mixHex(col, "#ffffff", 0.2)}" stroke-opacity=".7" stroke-width=".8" stroke-linejoin="round"/>`; });
  h += `<polygon points="${pts(bk.cs.map(p => P(p[0], p[1], bk.z)))}" fill="${pr.iso ? mixHex(col, "#ffffff", 0.72) : col}" fill-opacity="${pr.iso ? 1 : (bk.land ? sh + 0.1 : sh)}" stroke="${pr.iso ? "#ffffff" : col}" stroke-opacity="${pr.iso ? 0.7 : 0.8}" stroke-width="1" stroke-linejoin="round"/>`;
 });
 /* the arrow shows the way up (or down) */
 const e = Pt[Pt.length - 1], f = Pt[Pt.length - 2], L0 = Math.hypot(e[0] - f[0], e[1] - f[1]) || 1, dv = [(e[0] - f[0]) / L0, (e[1] - f[1]) / L0], tip = P(e[0] - dv[0] * 0.15, e[1] - dv[1] * 0.15, Z), back = P(e[0] - dv[0] * 0.55, e[1] - dv[1] * 0.55, Z * 0.96);
 h += line(back, tip, `stroke="${col}" stroke-width="2.5" stroke-linecap="round"`) + `<circle cx="${tip[0].toFixed(1)}" cy="${tip[1].toFixed(1)}" r="3" fill="${col}"/>`;
 return h;
}

/* 0.36.1: furniture that looks like furniture – one description for the app map and the dashboard card.
   furnShapes(kind, r, back, h) → primitives in metres: {t:"box"|"oval"|"line", x, y, w, h, z0, z1, tone}
   r = [x, y, w, h]; back = the side against the wall (0 top, 1 right, 2 bottom, 3 left); tone: base | soft | light | water | dark | metal */
/* 0.36.4: where the projector of a screen hangs – centred, "throw" metres from the wall side b */
function furnProj(r, b, thr) { var x = r[0], y = r[1], w = r[2], h = r[3]; return b === 0 ? [x + w / 2, y + thr] : b === 2 ? [x + w / 2, y + h - thr] : b === 1 ? [x + w - thr, y + h / 2] : [x + thr, y + h / 2]; }
function furnShapes(kind, r, back, wallH, ex) {
 var x = r[0], y = r[1], w = r[2], h = r[3], out = [], b = back == null ? (w >= h ? 0 : 3) : back;
 if (Array.isArray(back)) {
  /* 0.36.2: back = distances of the four sides to the nearest wall. A sofa, kitchen or cupboard stands with a long side at the wall,
     a bed, WC or bath with a short side – also after a turn by 90°. */
  var longS = w >= h ? [0, 2] : [1, 3], shortS = w >= h ? [1, 3] : [0, 2], sq = Math.abs(w - h) < 0.05;
  var ok = sq ? [0, 1, 2, 3] : (kind === "bed" || kind === "wc" ? shortS : (kind === "table" || kind === "bath" || kind === "shower" || kind === "sink" || kind === "mirror" || kind === "nightstand" ? [0, 1, 2, 3] : longS));
  b = ok.reduce(function (a, s) { return back[s] < back[a] ? s : a; }, ok[0]);
 }
 if (ex && [0, 1, 2, 3].indexOf(ex.back) >= 0) b = ex.back; /* 0.36.8: the side turned by the owner – a full turn in 4 steps */
 var strip = function (side, d, a0, a1) { /* a strip along one side, d deep, from a0 to a1 (0..1) along that side */
  a0 = a0 || 0; a1 = a1 == null ? 1 : a1;
  if (side === 0) return [x + w * a0, y, w * (a1 - a0), d];
  if (side === 2) return [x + w * a0, y + h - d, w * (a1 - a0), d];
  if (side === 1) return [x + w - d, y + h * a0, d, h * (a1 - a0)];
  return [x, y + h * a0, d, h * (a1 - a0)];
 };
 var inset = function (q, e) { return [q[0] + e, q[1] + e, Math.max(0.05, q[2] - 2 * e), Math.max(0.05, q[3] - 2 * e)]; };
 var add = function (t, q, z0, z1, tone) { out.push({ t: t, x: q[0], y: q[1], w: q[2], h: q[3], z0: z0, z1: z1, tone: tone || "base" }); };
 var along = (b === 0 || b === 2) ? w : h, depth = (b === 0 || b === 2) ? h : w, side1 = (b === 0 || b === 2) ? 3 : 0, side2 = (b === 0 || b === 2) ? 1 : 2;
 var front = (b + 2) % 4;
 if (kind === "sofa") {
  add("box", r, 0, 0.42, "base");
  add("box", strip(b, Math.min(0.25, depth * 0.3)), 0.42, 0.8, "base");
  add("box", strip(side1, Math.min(0.2, along * 0.12)), 0.42, 0.62, "base");
  add("box", strip(side2, Math.min(0.2, along * 0.12)), 0.42, 0.62, "base");
  var n = Math.max(2, Math.min(4, Math.round(along / 0.8)));
  for (var i = 0; i < n; i++) { var a0 = 0.14 + 0.72 * i / n, a1 = 0.14 + 0.72 * (i + 1) / n - 0.02; var s = strip(front, Math.max(0.1, depth - 0.3), a0, a1); add("box", inset(s, 0.03), 0.42, 0.48, "soft"); }
 } else if (kind === "bed") {
  /* the head is at the wall side; along the short side */
  add("box", r, 0, 0.42, "base");
  add("box", inset(r, 0.05), 0.42, 0.5, "light");
  add("box", strip(b, 0.08), 0, 0.95, "base");
  var two = along >= 1.3;
  if (two) { add("box", inset(strip(b, 0.45, 0.06, 0.48), 0.05), 0.5, 0.6, "light"); add("box", inset(strip(b, 0.45, 0.52, 0.94), 0.05), 0.5, 0.6, "light"); }
  else add("box", inset(strip(b, 0.45, 0.1, 0.9), 0.05), 0.5, 0.6, "light");
  add("box", strip(front, depth * 0.55, 0, 1), 0.5, 0.53, "soft");
 } else if (kind === "table" || kind === "desk") {
  var top = kind === "desk" ? 0.74 : 0.75;
  add("box", r, top - 0.04, top, "base");
  [[0, 0], [1, 0], [1, 1], [0, 1]].forEach(function (c) { add("box", [x + 0.05 + c[0] * (w - 0.15), y + 0.05 + c[1] * (h - 0.15), 0.05, 0.05], 0, top - 0.04, "dark"); });
  if (kind === "table") {
   /* chairs along the long sides, just outside the table */
   var horiz = w >= h, nn = Math.max(1, Math.min(4, Math.floor((horiz ? w : h) / 0.6)));
   for (var j = 0; j < nn; j++) {
    var t0 = (j + 0.5) / nn;
    if (horiz) { add("box", [x + w * t0 - 0.21, y - 0.48, 0.42, 0.42], 0, 0.46, "soft"); add("box", [x + w * t0 - 0.21, y + h + 0.06, 0.42, 0.42], 0, 0.46, "soft"); }
    else { add("box", [x - 0.48, y + h * t0 - 0.21, 0.42, 0.42], 0, 0.46, "soft"); add("box", [x + w + 0.06, y + h * t0 - 0.21, 0.42, 0.42], 0, 0.46, "soft"); }
   }
  } else {
   add("box", strip(b, 0.08, 0.3, 0.7), top, top + 0.4, "dark"); /* the screen */
   var cs = strip(front, 0.01, 0.35, 0.65); add("oval", [cs[0] + (cs[2] > cs[3] ? 0 : -0.5), cs[1] + (cs[2] > cs[3] ? (front === 0 ? -0.55 : 0.1) : 0), Math.max(cs[2], 0.5), Math.max(cs[3], 0.5)], 0, 0.46, "soft");
  }
 } else if (kind === "kitchen" || kind === "island") {
  add("box", r, 0, 0.88, "base");
  add("box", inset(r, 0.02), 0.88, 0.92, "light");
  /* 0.37 (maintainer): a kitchen row or an island with or without a hob and a sink – so you can build a kitchen */
  var hob = ex && typeof ex.hob === "boolean" ? ex.hob : kind === "kitchen", sinkOn = ex && typeof ex.sink === "boolean" ? ex.sink : kind === "kitchen";
  var dd = kind === "island" ? depth * 0.85 : depth * 0.7, both = hob && sinkOn;
  if (hob) {
   var cook = kind === "island" ? inset(strip(front, depth, both ? 0.58 : 0.33, both ? 0.9 : 0.67), Math.min(0.12, depth * 0.15)) : strip(front, dd, both ? 0.62 : 0.35, both ? 0.92 : 0.65), cw = Math.min(cook[2], cook[3]) * 0.32;
   add("box", cook, 0.92, 0.925, "dark");
   [[0.28, 0.28], [0.72, 0.28], [0.28, 0.72], [0.72, 0.72]].forEach(function (c) { add("oval", [cook[0] + cook[2] * c[0] - cw / 2, cook[1] + cook[3] * c[1] - cw / 2, cw, cw], 0.925, 0.93, "light"); });
  }
  if (sinkOn) { var sk = inset(kind === "island" ? strip(front, depth, both ? 0.1 : 0.35, both ? 0.38 : 0.65) : strip(front, depth * 0.75, both ? 0.12 : 0.38, both ? 0.38 : 0.62), 0.06); add("oval", sk, 0.92, 0.93, "metal"); }
 } else if (kind === "wardrobe" || kind === "cupboard" || kind === "sideboard" || kind === "shelf" || kind === "nightstand") {
  var H = { wardrobe: 2, cupboard: wallH || 2.5, sideboard: 0.8, shelf: 1.9, nightstand: 0.5 }[kind];
  add("box", r, 0, H, "base");
  var doors = kind === "nightstand" ? 1 : Math.max(2, Math.round(along / 0.5));
  for (var d = 1; d < doors; d++) { var ln = strip(front, 0.02, d / doors - 0.003, d / doors + 0.003); add("line", ln, 0.05, H - 0.05, "dark"); }
  if (kind === "shelf") for (var lv = 1; lv < 5; lv++) add("line", strip(front, 0.02), H * lv / 5, H * lv / 5, "dark");
  if (kind === "nightstand") add("oval", inset(r, Math.min(w, h) * 0.3), H, H + 0.25, "light");
 } else if (kind === "bath") {
  add("box", r, 0, 0.55, "light");
  add("oval", inset(r, Math.min(w, h) * 0.14), 0.55, 0.56, "water");
 } else if (kind === "shower") {
  add("box", r, 0, 0.05, "light");
  add("box", inset(r, 0.06), 0.05, 0.06, "water");
  add("oval", [x + w / 2 - 0.05, y + h / 2 - 0.05, 0.1, 0.1], 0.06, 0.07, "dark");
  add("line", strip((b + 1) % 4, 0.02), 0.05, 1.95, "metal");
 } else if (kind === "wc") {
  add("box", strip(b, Math.min(0.18, depth * 0.35)), 0, 0.8, "light");
  add("oval", inset(strip(front, depth * 0.72), 0.03), 0, 0.42, "light");
 } else if (kind === "sink") {
  add("box", r, 0.72, 0.85, "light");
  add("oval", inset(r, Math.min(w, h) * 0.18), 0.85, 0.86, "water");
 } else if (kind === "tv") {
  add("box", r, 0, 0.45, "base");
  add("box", strip(b, 0.05, 0.08, 0.92), 0.5, 1.15, "dark");
 } else if (kind === "screen") {
  /* 0.36.4: the screen hangs at the wall, the projector sits at the ceiling "throw" metres in front of it */
  var WH = wallH || 2.5, thr = (ex && ex.throw) || 3, pp = furnProj(r, b, thr);
  add("box", strip(b, 0.05), 0.8, Math.min(2.3, WH - 0.15), "light");
  add("box", [pp[0] - 0.18, pp[1] - 0.15, 0.36, 0.3], WH - 0.42, WH - 0.22, "dark");
 } else if (kind === "monitor") { /* 0.53: a screen on a desk – foot at desk height, the screen above */
  add("box", inset(strip(b, Math.min(0.12, depth * 0.5), 0.4, 0.6), 0.01), 0.75, 0.8, "metal");
  add("box", strip(b, Math.min(0.04, depth * 0.3), 0.02, 0.98), 0.82, 1.2, "dark");
 } else if (kind === "wall_display") { /* 0.53: a flat display at the wall */
  add("box", strip(b, Math.min(0.04, depth)), 1.2, 1.65, "dark");
 } else if (kind === "fireplace") { /* 0.53: a fireplace with its opening at the front */
  add("box", r, 0, 1.05, "soft");
  add("box", strip(front, 0.02, 0.2, 0.8), 0.15, 0.6, "dark");
 } else if (kind === "aquarium") { /* 0.53: a cabinet with the tank on top */
  add("box", r, 0, 0.75, "base");
  add("box", inset(r, 0.02), 0.75, 1.3, "water");
 } else if (kind === "mirror") {
  add("box", r, 0.9, 1.9, "light");
 } else if (kind === "sofa_corner") {
  return null; /* drawn as its own L */
 } else {
  add("box", r, 0, 0.8, "base");
 }
 out.side = b;
 return out;
}

/* the side of a piece of furniture that stands at a wall (0 top, 1 right, 2 bottom, 3 left) */
/* 0.36.4: pool jets, jacuzzi bubbles, the heater and the cover – drawn on the water surface at height z */
function waterFx(u, q, z, P, run, t, c) {
 let h = ""; const VD0 = waterFx.V || {}, wx = VD0.wx || {}, heat = u.heat && wx[u.heat] && wx[u.heat].on, horiz = q[2] >= q[3];
 const pt = (x, y) => P(clamp(x, q[0], q[0] + q[2]), clamp(y, q[1], q[1] + q[3]), z);
 if (heat) { /* a heater along the short side glows red */
  const ex = q[0] + q[2] - 0.18, ey = q[1] + q[3] - 0.18; /* on the far short side – away from the values in the middle */
  const a = horiz ? pt(ex, q[1] + 0.25) : pt(q[0] + 0.25, ey), b = horiz ? pt(ex, q[1] + q[3] - 0.25) : pt(q[0] + q[2] - 0.25, ey), gl = 0.35 + 0.25 * Math.sin(t * 2.2);
  h += `<line x1="${a[0].toFixed(1)}" y1="${a[1].toFixed(1)}" x2="${b[0].toFixed(1)}" y2="${b[1].toFixed(1)}" stroke="${c.alert}" stroke-opacity="${gl.toFixed(2)}" stroke-width="11" stroke-linecap="round"/>`;
  h += `<line x1="${a[0].toFixed(1)}" y1="${a[1].toFixed(1)}" x2="${b[0].toFixed(1)}" y2="${b[1].toFixed(1)}" stroke="#ff5a3c" stroke-width="3.2" stroke-linecap="round"/>`;
 }
 if (u.kind === "pool") { /* jets in the long wall: always visible, water flows from them while the filter runs */
  [0.25, 0.5, 0.75].forEach((f0, i) => {
   const n = horiz ? [q[0] + q[2] * f0, q[1] + 0.08] : [q[0] + 0.08, q[1] + q[3] * f0], d = horiz ? [0, 1] : [1, 0], s = horiz ? [1, 0] : [0, 1], L0 = Math.min(1.4, (horiz ? q[3] : q[2]) * 0.55), p0 = pt(n[0], n[1]);
   if (run) [-1, 0, 1].forEach(k0 => { const e = pt(n[0] + d[0] * L0 + s[0] * k0 * L0 * 0.28, n[1] + d[1] * L0 + s[1] * k0 * L0 * 0.28);
    h += `<line x1="${p0[0].toFixed(1)}" y1="${p0[1].toFixed(1)}" x2="${e[0].toFixed(1)}" y2="${e[1].toFixed(1)}" stroke="#fff" stroke-opacity="${k0 ? .45 : .8}" stroke-width="${k0 ? 1.2 : 1.8}" stroke-dasharray="3 5" stroke-dashoffset="${(-t * 24 - i * 7).toFixed(1)}" stroke-linecap="round"/>`; });
   h += `<circle cx="${p0[0].toFixed(1)}" cy="${p0[1].toFixed(1)}" r="2.6" fill="${c.mode === "dark" ? "#0b1020" : "#2b3245"}" stroke="#fff" stroke-width="1"/>`;
  });
 }
 if (u.kind === "jacuzzi" && run) { /* a few air bubbles drift with the current under water */
  const cx = q[0] + q[2] / 2, cy = q[1] + q[3] / 2, rx = q[2] * 0.32, ry = q[3] * 0.32;
  for (let i = 0; i < 7; i++) { const a = t * 0.9 + i * 0.9, rr = 0.55 + 0.4 * Math.sin(i * 2.1 + t * 0.6), p = pt(cx + Math.cos(a) * rx * rr, cy + Math.sin(a) * ry * rr), r0 = 1.6 + (i % 3) * 0.8, op = 0.45 + 0.35 * Math.sin(t * 3 + i);
   h += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${r0.toFixed(1)}" fill="#fff" fill-opacity="${op.toFixed(2)}" stroke="#fff" stroke-opacity=".8" stroke-width=".6"/>`; }
 }
 const cv = u.cov && wx[u.cov];
 if (cv && cv.pos < 100) { /* the cover: slats over the part that is closed */
  const part = clamp((100 - cv.pos) / 100, 0, 1), cq = horiz ? [q[0] + q[2] * (1 - part), q[1], q[2] * part, q[3]] : [q[0], q[1] + q[3] * (1 - part), q[2], q[3] * part];
  h += `<polygon points="${pts(quad(P, cq, z + 0.005))}" fill="${c.grey}" fill-opacity=".85" stroke="${c.sec}" stroke-width="1.4" stroke-linejoin="round"/>`;
  const n = Math.max(2, Math.round((horiz ? cq[2] : cq[3]) / 0.35));
  for (let i = 1; i < n; i++) { const a = horiz ? P(cq[0] + cq[2] * i / n, cq[1], z) : P(cq[0], cq[1] + cq[3] * i / n, z), b = horiz ? P(cq[0] + cq[2] * i / n, cq[1] + cq[3], z) : P(cq[0] + cq[2], cq[1] + cq[3] * i / n, z);
   h += `<line x1="${a[0].toFixed(1)}" y1="${a[1].toFixed(1)}" x2="${b[0].toFixed(1)}" y2="${b[1].toFixed(1)}" stroke="${c.sec}" stroke-opacity=".6" stroke-width="1"/>`; }
 }
 return h;
}
function furnBack(F, q) {
 const segs = F.ext.concat(F.roomSegs, F.iw || []), mids = [[q[0] + q[2] / 2, q[1]], [q[0] + q[2], q[1] + q[3] / 2], [q[0] + q[2] / 2, q[1] + q[3]], [q[0], q[1] + q[3] / 2]];
 const dist = mids.map(m => segs.reduce((a, g) => Math.min(a, segDist(m[0], m[1], g)), 1e9));
 return dist; /* 0.36.2: furnShapes picks the side */
}
function furnTone(c, tone) {
 const dk = c.mode === "dark";
 if (RC) { const w = dk ? "#ffffff" : "#ffffff"; return { base: [RC, 1], soft: [mixHex(RC, w, .3), 1], light: [mixHex(RC, w, .62), 1], water: [mixHex(RC, w, .45), 1], dark: [mixHex(RC, "#000000", .3), 1], metal: [mixHex(RC, "#000000", .12), 1] }[tone] || [RC, 1]; } /* 0.40: one tone per room */
 return { base: [c.furn, dk ? .3 : .24], soft: [mixHex(c.furn, "#ffffff", .35), dk ? .45 : .4], light: [dk ? "#dfe6f5" : "#ffffff", dk ? .55 : .9], water: [c.cyan, .5], dark: [dk ? "#0a0e1a" : "#2c3346", dk ? .75 : .6], metal: [c.grey, .7] }[tone] || [c.furn, .3];
}
/* one piece of furniture: flat (top view) or 3D (blocks, the top details on the blocks) */
function furnSVG(F, u, pr, c) {
 const P = pr.P, prims = furnShapes(u.kind, u.r, furnBack(F, u.r), F.wh / 0.42, u); if (!prims) return "";
 const S = 0.42, oval = (q, z) => { const a = []; for (let i = 0; i < 18; i++) { const t0 = i / 18 * 2 * Math.PI; a.push(P(q[0] + q[2] / 2 + Math.cos(t0) * q[2] / 2, q[1] + q[3] / 2 + Math.sin(t0) * q[3] / 2, z)); } return a; };
 let h = "";
 /* 0.37: thin parts that lie on top (hob, sink, cushions) come after the blocks – before, a block could cover them */
 const thin = p0 => (p0.z1 - p0.z0 <= 0.06 && p0.z0 > 0.3) ? 1 : 0;
 const list = prims.map(p0 => ({ ...p0, k: Math.max(...quad(P, [p0.x, p0.y, p0.w, p0.h], 0).map(v => v[1])) })).sort((a, b) => pr.iso ? (a.t === "line") - (b.t === "line") || thin(a) - thin(b) || (thin(a) ? a.z1 - b.z1 : 0) || a.k - b.k || a.z0 - b.z0 : a.z1 - b.z1);
 list.forEach(p0 => {
  const [col, op] = furnTone(c, p0.tone), q = [p0.x, p0.y, p0.w, p0.h], z0 = pr.iso ? p0.z0 * S : 0, z1 = pr.iso ? p0.z1 * S : 0;
  if (p0.t === "line") {
   if (!pr.iso) return;
   const m0 = [q[0] + q[2] / 2, q[1] + q[3] / 2], long = q[2] >= q[3];
   if (z1 - z0 > 0.01) h += line(P(m0[0], m0[1], z0), P(m0[0], m0[1], z1), `stroke="${col}" stroke-opacity="${op}" stroke-width="1"`);
   else h += line(P(long ? q[0] : m0[0], long ? m0[1] : q[1], z1), P(long ? q[0] + q[2] : m0[0], long ? m0[1] : q[1] + q[3], z1), `stroke="${col}" stroke-opacity="${op}" stroke-width="1"`);
   return;
  }
  if (p0.t === "oval") { h += `<polygon points="${pts(oval(q, z1))}" fill="${col}" fill-opacity="${op}" stroke="${col}" stroke-opacity=".8" stroke-width=".8"/>`; return; }
  if (pr.iso && z1 - z0 > 0.004) {
   const base = corners(q);
   [0, 1, 2, 3].map(i => { const a = base[i], b0 = base[(i + 1) % 4]; return [P(a[0], a[1], z0), P(b0[0], b0[1], z0), P(b0[0], b0[1], z1), P(a[0], a[1], z1)]; }).sort((A, B) => (A[0][1] + A[1][1]) - (B[0][1] + B[1][1])).forEach(fc => { h += `<polygon points="${pts(fc)}" fill="${mixHex(col, "#000000", .18)}" fill-opacity="${Math.min(.95, op + .1)}" stroke="${col}" stroke-opacity=".55" stroke-width=".8" stroke-linejoin="round"/>`; });
  }
  h += `<polygon points="${pts(quad(P, q, z1))}" fill="${col}" fill-opacity="${op}" stroke="${col}" stroke-opacity=".7" stroke-width=".9" stroke-linejoin="round"/>`;
 });
 return h;
}
/* 0.36: corner sofa – the L in its rectangle (turn = the corner of the L: 0 top-left, 1 top-right, 2 bottom-right, 3 bottom-left) */
function sofaLc(q, turn, depth) {
 const [x, y, w, h] = q, d = Math.min(depth || 0.9, w / 2, h / 2);
 return [[0, 0], [w, 0], [w, d], [d, d], [d, h], [0, h]].map(([u, v]) => { if (turn === 1) u = w - u; else if (turn === 2) { u = w - u; v = h - v; } else if (turn === 3) v = h - v; return [x + u, y + v]; });
}
function sofaArms(q, turn, depth) {
 const [x, y, w, h] = q, d = Math.min(depth || 0.9, w / 2, h / 2), a = [[0, 0, w, d], [0, d, d, h - d]];
 return a.map(([u, v, aw, ah]) => { if (turn === 1 || turn === 2) u = w - u - aw; if (turn === 2 || turn === 3) v = h - v - ah; return [x + u, y + v, aw, ah]; });
}
function boxSVG(P, q, z, c, col, op) {
 const cl = col || c.furn, base = corners(q); let h = "";
 [0, 1, 2, 3].map(i => { const a = base[i], b = base[(i + 1) % 4]; return [P(a[0], a[1], 0), P(b[0], b[1], 0), P(b[0], b[1], z), P(a[0], a[1], z)]; }).sort((A, B) => (A[0][1] + A[1][1]) - (B[0][1] + B[1][1])).forEach(fc => { h += `<polygon points="${pts(fc)}" fill="${cl}" fill-opacity="${op || (c.mode === "dark" ? .3 : .26)}" stroke="${cl}" stroke-opacity=".5" stroke-width="1"/>`; });
 return h + `<polygon points="${pts(quad(P, q, z))}" fill="${op && col ? mixHex(cl, "#ffffff", .25) : cl}" fill-opacity="${op && col ? 1 : c.mode === "dark" ? .2 : .16}" stroke="${cl}" stroke-opacity=".7" stroke-width="1.2"/>`;
}
/* 0.36: a pergola – posts, a louvred roof (open, tilted or closed by its cover) and a blind per side down to its position */
function pergolaSVG(u, pr, c, D, hit, rid) {
 const P = pr.P, q = u.r, H = pr.iso ? u.height * 0.42 : 0, cv = e => (D && D.cv && e ? D.cv[e] : null), col = c.perg || c.violet; let h = "";
 const roof = cv(u.roof), open = roof ? (roof.tilt != null ? roof.tilt : roof.pos != null ? roof.pos : 100) / 100 : 1;
 const cs = corners(q);
 /* a closed side darkens the area a little */
 const shut = ["top", "right", "bottom", "left"].map(k0 => { const s0 = cv((u.sides || {})[k0]); return s0 && s0.pos != null ? (100 - s0.pos) / 100 : 0; });
 const dim = shut.reduce((a, v) => a + v, 0) / 4 + (1 - open) * 0.3;
 if (dim > 0.05) h += `<polygon points="${pts(quad(P, q, 0))}" fill="#0b1020" fill-opacity="${(0.28 * dim).toFixed(2)}"/>`;
 if (pr.iso) cs.forEach(p0 => { h += line(P(p0[0], p0[1], 0), P(p0[0], p0[1], H), `stroke="${col}" stroke-width="3" stroke-linecap="round"`); });
 /* sides: from the top down to the position of their blind */
 const edges = [["top", cs[0], cs[1]], ["right", cs[1], cs[2]], ["bottom", cs[2], cs[3]], ["left", cs[3], cs[0]]];
 edges.forEach(([k0, a, b], i) => {
  const e = (u.sides || {})[k0]; if (!e) return; const f = shut[i];
  if (pr.iso) { if (f > 0.01) h += `<polygon points="${pts([P(a[0], a[1], H), P(b[0], b[1], H), P(b[0], b[1], H * (1 - f)), P(a[0], a[1], H * (1 - f))])}" fill="${col}" fill-opacity=".45" stroke="${col}" stroke-width="1"/>`; }
  else h += line(P(a[0], a[1]), P(a[0] + (b[0] - a[0]) * Math.max(0.08, f), a[1] + (b[1] - a[1]) * Math.max(0.08, f)), `stroke="${col}" stroke-width="5" stroke-linecap="round"`);
  const m0 = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; hit(P(m0[0], m0[1], H * 0.6), 14, "ent", { eid: e, rid });
 });
 /* roof: frame and louvres – open louvres are thin, closed ones a surface */
 h += `<polygon points="${pts(quad(P, q, H))}" fill="${col}" fill-opacity="${(0.06 + 0.3 * (1 - open)).toFixed(2)}" stroke="${col}" stroke-width="2" stroke-dasharray="${pr.iso ? "0" : "6 4"}"/>`;
 const n = Math.max(4, Math.min(24, Math.round(q[3] / 0.25))), wl = Math.max(1, 6 * (1 - open) + 1);
 for (let i = 1; i < n; i++) { const yy = q[1] + q[3] * i / n; h += line(P(q[0], yy, H), P(q[0] + q[2], yy, H), `stroke="${col}" stroke-opacity="${(0.35 + 0.5 * (1 - open)).toFixed(2)}" stroke-width="${wl.toFixed(1)}"`); }
 if (u.roof) hit(P(q[0] + q[2] / 2, q[1] + q[3] / 2, H), 16, "ent", { eid: u.roof, rid });
 return h;
}

/* ================= room names: large and faint on the floor (flat), on the inside of a far wall (3D), one colour, one size ================= */
/* text width at font size 1; measured once with a canvas (no DOM change), a rough estimate as fallback */
let MCTX = null;
const TWC = new Map();
function tw1(s, w) {
 const key = w + "|" + s; let v = TWC.get(key); if (v != null) return v;
 try { if (MCTX === null) MCTX = document.createElement("canvas").getContext("2d") || false; if (MCTX) { MCTX.font = `${w} 100px ${FONT}`; v = MCTX.measureText(s).width / 100; } } catch (e) { MCTX = false; }
 if (!(v > 0)) v = s.length * 0.6;
 if (TWC.size > 600) TWC.clear();
 TWC.set(key, v); return v;
}
/* boxes for a text block at origin o with text direction u and down direction d (unit vectors), width w, from y0 to y1;
   a slanted block becomes n thin boxes, so the occupancy test stays close to the real shape */
function blockBoxes(o, u, d, w, y0, y1, n) {
 const out = [];
 for (let i = 0; i < n; i++) {
  const xa = -w / 2 + w * i / n, xb = -w / 2 + w * (i + 1) / n;
  const ps = [[xa, y0], [xb, y0], [xb, y1], [xa, y1]].map(([x, y]) => [o[0] + u[0] * x + d[0] * y, o[1] + u[1] * x + d[1] * y]), xs = ps.map(p => p[0]), ys = ps.map(p => p[1]);
  out.push([Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)]);
 }
 return out;
}
/* two lines: split at the space or dash nearest to the middle */
function split2(s) {
 let best = -1;
 for (let i = 1; i < s.length - 1; i++) if (s[i] === " " || s[i] === "-") { if (best < 0 || Math.abs(i - s.length / 2) < Math.abs(best - s.length / 2)) best = i; }
 if (best < 0) return null;
 return [s.slice(0, s[best] === "-" ? best + 1 : best).trim(), s.slice(best + 1).trim()];
}
/* every room name goes on a free place after the icons are drawn; no free place = no name */
/* 0.45: the status line of a room in the Signal style – up to 3 values the owner picks in the app (map builder);
   default people · light · open, where "light" shows motion when no light is on. Calm values are left out. */
function statusItems(r, R0, V, c) {
 const keys = r.status || STATUS_DEFAULT, out = [], D = V.D || {};
 for (const k0 of keys) {
  if (k0 === "people") { const n = (V.ppl || []).filter(w => w.rid === r.id).length; if (n) out.push([tx("persShort", { n }), c.people, k0]); }
  else if (k0 === "temp") { if (R0.temp) out.push([f1(R0.temp.v) + "°", c.text, k0]); }
  else if (k0 === "hum") { if (R0.hum) out.push([Math.round(R0.hum.v) + " %", c.text, k0]); }
  else if (k0 === "light") { if (R0.lightOn) out.push([tx("lights"), c.lightc, k0]); else if (!r.status && (R0.motion || R0.presence)) out.push([tx("motion"), c.motion, "motion"]); }
  else if (k0 === "motion") { if (R0.motion || R0.presence) out.push([tx("motion"), c.motion, k0]); }
  else if (k0 === "open") { const n = (X.F.marks || []).filter(m => m.room === r.id && D.marks && D.marks[m.id] && D.marks[m.id].st && D.marks[m.id].st !== "closed").length; if (n) out.push([tx("openShort", { n }), c.open, k0]); }
  else if (k0 === "media") { if ((R0.media || []).some(m => m.playing)) out.push([tx("running"), c.motion, k0]); }
  else if (k0 === "air") { if (D.air && D.air.has && D.air.has(lc(r.area))) out.push([tx("air"), c.alert, k0]); }
  else if (k0 === "power") { if (R0.kw >= 0.05) out.push([tx("kw", { v: f1(R0.kw) }), c.text, k0]); }
  else if (k0 === "blinds") { const cv = (R0.covers || []).filter(x => typeof x.pos === "number"); if (cv.length) { const n = Math.round(cv.reduce((a, x) => a + (100 - x.pos), 0) / cv.length); if (n > 0) out.push([tx("blindsN", { n }), c.text, k0]); } }
 }
 return out.slice(0, X.small ? 1 : 3); /* 0.47.1: one value on a narrow card */
}
function roomNames(c, pr, vis, V, L) {
 const F = X.F, P = pr.P, px = 1 / X.pxk, dark = c.mode === "dark", res = { g: "", w: "", hits: [] }, W8 = 700;
 /* 0.35 (maintainer): the values of a room go under its name – temperature in its colour, kW in yellow, the number of
    Bluetooth devices (tap: the list); no value plate in the middle of the room */
 const vline = (r, o, u, d, off, fs) => {
  if (dry || !V || !L || ((!L.chips || !L.roomValues) && X.style !== "aurora")) return "";
  const R0 = RD(V, r.id), it = [], sts = X.style === "aurora" ? statusItems(r, R0, V, c) : [], has = k0 => sts.some(x => x[2] === k0);
  sts.forEach(x => it.push(x));
  if (R0.temp && !has("temp")) it.push([f1(R0.temp.v) + "°", tempCol(R0.temp.v, c)]);
  if (R0.hum && !has("hum") && (L.climate || (r.pick && r.pick.hum))) it.push([Math.round(R0.hum.v) + " %", c.text]);
  (R0.vals || []).forEach(x => it.push([f1(x.v) + (x.u ? " " + x.u : ""), c.text]));
  if (L.energy && R0.kw >= 0.3 && !has("power")) it.push([tx("kw", { v: f1(R0.kw) }), c.text]);
  const bl = L.devices ? (V.ble || []).filter(b => b.floor === F.name && (L.unknownBle || b.group !== "unknown") && roomAtF(F, b.x, b.y) === r.id) : [];
  if (bl.length) it.push([tx("bleN", { n: bl.length }), c.radio]);
  if (!it.length) return "";
  const vfs = clamp(fs * 0.62, 10 * px, 15 * px), q = [o[0] + d[0] * (off + vfs * 0.95), o[1] + d[1] * (off + vfs * 0.95)], txt = it.map(x => x[0]).join(" · ");
  const w = tw1(txt, W8) * vfs + 4 * px; occAdd([q[0] - w / 2, q[1] - vfs * 0.7, w, vfs * 1.3]);
  if (bl.length) res.hits.push({ x: q[0], y: q[1], r: Math.max(w / 2, 14 * ICS), kind: "ble", ref: bl.slice(0, 40) });
  const m = [u[0], u[1], d[0], d[1], q[0], q[1]].map(v => v.toFixed(3)).join(",");
  return `<text transform="matrix(${m})" font-family="${FONT}" font-size="${vfs.toFixed(2)}" font-weight="${W8}" text-anchor="middle" y="${(vfs * 0.36).toFixed(2)}" paint-order="stroke" stroke="${dark ? "rgba(6,8,16,.55)" : "rgba(255,255,255,.7)"}" stroke-width="${(vfs * 0.18).toFixed(2)}">${it.map((x, i) => (i ? `<tspan fill="${c.sec}"> · </tspan>` : "") + `<tspan fill="${x[1]}">${esc(x[0])}</tspan>`).join("")}</text>`;
 };
 /* 0.28 (maintainer): one colour for every name, and one size – first a dry run collects the size each room could
    take, then every name uses the median (a name that does not fit gets smaller, never bigger) */
 let dry = false, cap = Infinity; const got = [];
 const put = (o, u, d, lines, lw, fs, n) => {
  const hh = lines.length * fs * 1.12, bs = blockBoxes(o, u, d, lw * fs + 4 * px, -hh / 2, hh / 2, n);
  if (!bs.every(occFree) || bs.some(b => (X.noName || []).some(q => ovl(b, q)))) return false;
  if (pr.iso && X.nmBlock) { const w2 = (lw * fs + 4 * px) / 2, h2 = hh / 2; for (let i = 0; i <= 8; i++) for (let j = 0; j <= 2; j++) { const x = -w2 + 2 * w2 * i / 8, y = -h2 + 2 * h2 * j / 2; if (blockedAt(o[0] + u[0] * x + d[0] * y, o[1] + u[1] * x + d[1] * y)) return false; } } /* 0.48: free floor only */
  bs.forEach(occAdd); return true;
 };
 const svg = (o, u, d, lines, fs, col, op) => {
  const m = [u[0], u[1], d[0], d[1], o[0], o[1]].map(v => v.toFixed(3)).join(","), n = lines.length;
  return `<text transform="matrix(${m})" font-family="${FONT}" font-size="${fs.toFixed(2)}" font-weight="${W8}" fill="${col}" fill-opacity="${op}" text-anchor="middle" aria-hidden="true">${lines.map((l, i) => `<tspan x="0" y="${((i - (n - 1) / 2) * fs * 1.12 + fs * 0.36).toFixed(2)}">${esc(l)}</tspan>`).join("")}</text>`;
 };
 const sizes = (fs, min) => { const a = []; if (!(fs >= min)) return a; for (let f = fs; f > min * 1.0001 && a.length < 8; f *= 0.86) a.push(f); a.push(min); return a; };
 /* flat: centred in the biggest rectangle, one or two lines */
 const flat = r => {
  const q = quad(P, r.big, 0), xs = q.map(p => p[0]), ys = q.map(p => p[1]), e = (r.out ? 6 : 10) * px + (r.out ? 0 : 4);
  let x0 = Math.min(...xs) + e, x1 = Math.max(...xs) - e, y0 = Math.min(...ys) + e, y1 = Math.max(...ys) - e;
  if (X.vis) { const v = X.vis, g = 4 * px; x0 = Math.max(x0, v[0] + g); y0 = Math.max(y0, v[1] + g); x1 = Math.min(x1, v[0] + v[2] - g); y1 = Math.min(y1, v[1] + v[3] - g); }
  const gls = false, W = x1 - x0, H = y1 - y0, minF = 10 * px, maxF = (gls ? 34 : pf().simple ? (r.out ? 13 : 14) : (r.out ? 20 : 28)) * px;
  if (W < minF * 2 || H < minF * 1.2) return;
  const lays = [[r.name]], two = split2(r.name); if (two) lays.push(two);
  const opts = lays.map(lines => { const lw = Math.max(...lines.map(l => tw1(l, W8))); return { lines, lw, fs: Math.min(maxF, W * 0.94 / lw, H / (lines.length * 1.15)) }; });
  if (opts[1] && opts[1].fs < opts[0].fs * 1.25) opts.pop(); else if (opts[1]) opts.reverse();
  if (dry) { got.push(Math.max(...opts.map(o => o.fs))); return; }
  const col = gls ? c.text : nameTone(c, r), op = gls ? ".88" : pf().simple ? ".85" : dark ? ".42" : ".48";
  /* 0.45 Glass & Aurora: the name sits bottom left; a green dot shows an active room */
  const R0 = V ? RD(V, r.id) : ROOM0, act = gls && (R0.motion || R0.presence || (V && (V.ppl || []).some(w => w.rid === r.id)));
  const spots = gls ? [[-0.5, 0.5], [-0.5, -0.5], [0, 0.5], [0, 0], [0.5, 0.5]] : [[0, 0], [0, -0.5], [0, 0.5], [-0.5, 0], [0.5, 0], [-0.5, -0.5], [0.5, -0.5], [-0.5, 0.5], [0.5, 0.5]];
  for (const o of opts) for (const fs of sizes(Math.min(gls ? o.fs : o.fs, gls ? Infinity : cap), minF)) {
   const bw = o.lw * fs + (act ? fs * 0.7 : 0), bh = o.lines.length * fs * 1.12, ax = Math.max(0, W - bw), ay = Math.max(0, H - bh), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
   for (const [fx, fy] of spots) {
    const p = [mx + fx * ax + (act ? fs * 0.35 : 0), my + fy * ay];
    if (put(p, [1, 0], [0, 1], o.lines, o.lw + (act ? 0.7 : 0), fs, 1)) { res.g += (act ? `<circle cx="${(p[0] - o.lw * fs / 2 - fs * 0.42).toFixed(1)}" cy="${(p[1] - (o.lines.length - 1) * fs * 0.56).toFixed(1)}" r="${(fs * 0.2).toFixed(1)}" fill="${c.motion}"/>` : "") + svg(p, [1, 0], [0, 1], o.lines, fs, col, op) + vline(r, p, [1, 0], [0, 1], o.lines.length * fs * 0.56, fs); return; }
   }
  }
 };
 /* 0.48: many places on the floor, the middle first – the name finds the free floor */
 const GSPOTS = [-1, -0.5, 0, 0.5, 1].flatMap(a => [-1, -0.5, 0, 0.5, 1].map(b => [a, b])).sort((p1, p2) => Math.hypot(p1[0], p1[1] * 1.3) - Math.hypot(p2[0], p2[1] * 1.3));
 /* 3D ground: in the plane of the floor, along the longer side, faint */
 const ground = r => {
  const b = r.big, cpt = [b[0] + b[2] / 2, b[1] + b[3] / 2], o = P(cpt[0], cpt[1], 0), e1 = P(cpt[0] + 1, cpt[1], 0), e2 = P(cpt[0], cpt[1] + 1, 0);
  const v1 = [e1[0] - o[0], e1[1] - o[1]], v2 = [e2[0] - o[0], e2[1] - o[1]], l1 = Math.hypot(...v1), l2 = Math.hypot(...v2), long1 = b[2] >= b[3];
  let u = long1 ? [v1[0] / l1, v1[1] / l1] : [v2[0] / l2, v2[1] / l2], d = long1 ? [v2[0] / l2, v2[1] / l2] : [v1[0] / l1, v1[1] / l1];
  if (u[0] < 0) u = [-u[0], -u[1]];
  if (u[0] * d[1] - u[1] * d[0] < 0) d = [-d[0], -d[1]];
  const W = (long1 ? b[2] * l1 : b[3] * l2) * 0.86, H = (long1 ? b[3] * l2 : b[2] * l1) * 0.8, lw = tw1(r.name, W8), minF = 9 * px;
  const fs0 = Math.min((pf().simple ? 12 : 18) * px, W / lw, H / 1.2);
  if (dry) { got.push(fs0); return; }
  for (const fs of sizes(Math.min(fs0, cap), minF)) {
   const ax = Math.max(0, W - lw * fs) / 2, ay = Math.max(0, H - fs * 1.12) / 2;
   for (const [fx, fy] of GSPOTS) {
    const p = [o[0] + u[0] * fx * ax + d[0] * fy * ay, o[1] + u[1] * fx * ax + d[1] * fy * ay];
    if (put(p, u, d, [r.name], lw, fs, 6)) { res.g += svg(p, u, d, [r.name], fs, nameTone(c, r), pf().simple ? ".85" : dark ? ".7" : ".75") + vline(r, p, u, d, fs * 0.56, fs); return; }
   }
  }
  /* 0.48: no free floor – the name on a small plate, upright, in the middle of the room; never cut */
  if (!pr.iso || r.out) return;
  const two = r.name.length > 16 ? split2(r.name) : null, ls = two || [r.name], lw2 = Math.max(...ls.map(l => tw1(l, W8))), fs = Math.max(minF, Math.min(cap, 11 * px)), w = lw2 * fs + 12 * px, hp = ls.length * fs * 1.12 + fs * 0.5;
  const q4 = quad(P, b, 0), cxs = q4.map(v => v[0]), cys = q4.map(v => v[1]), bw = Math.max(...cxs) - Math.min(...cxs), bh = Math.max(...cys) - Math.min(...cys);
  let pick = null;
  for (const [fx, fy] of GSPOTS) { const q = [o[0] + fx * bw * 0.25, o[1] + fy * bh * 0.25], bx = [q[0] - w / 2, q[1] - hp / 2, w, hp]; if (occFree(bx) && !blockedAt(q[0], q[1])) { pick = q; break; } }
  if (!pick) { if (X.small) return; pick = o; } /* on a big card a name is never missing; on a phone it does not cover another one */
  occAdd([pick[0] - w / 2, pick[1] - hp / 2, w, hp]);
  res.g += `<rect x="${(pick[0] - w / 2).toFixed(1)}" y="${(pick[1] - hp / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${hp.toFixed(1)}" rx="${Math.min(hp / 2, 9 * px).toFixed(1)}" fill="${c.glass}" stroke="${c.glassline}"/>` + svg(pick, [1, 0], [0, 1], ls, fs, c.text, ".85");
 };
 /* 3D wall: the longest free piece of a wall that faces the viewer; text follows the wall, between floor and wall top */
 const wall = r => {
  if (!r.ws) r.ws = outline(r.rects, F.open);
  const pieces = [];
  r.ws.forEach(g => {
   const L0 = Math.hypot(g[2] - g[0], g[3] - g[1]); if (L0 < 0.5) return;
   const d = [(g[2] - g[0]) / L0, (g[3] - g[1]) / L0], mid = [(g[0] + g[2]) / 2, (g[1] + g[3]) / 2];
   let nrm = [-d[1], d[0]]; if (r.rects.some(q => inRe(mid[0] + nrm[0] * 0.1, mid[1] + nrm[1] * 0.1, q))) nrm = [-nrm[0], -nrm[1]];
   const pm = P(mid[0], mid[1], 0), po = P(mid[0] + nrm[0] * 0.5, mid[1] + nrm[1] * 0.5, 0);
   if (po[1] >= pm[1] - 1e-6) return; /* 0.28: only far walls – their inside faces the viewer */
   const shared = F.inside.some(o => o !== r && o.rects.some(q => inR(mid[0] + nrm[0] * 0.1, mid[1] + nrm[1] * 0.1, q)));
   /* doors and windows on this wall are cut out */
   let free = [[0.15, L0 - 0.15]];
   F.marks.forEach(m => {
    if (segDist(m.x, m.y, g) > 0.2 || Math.abs(m.d[0] * d[0] + m.d[1] * d[1]) < 0.9) return;
    const ta = (m.a[0] - g[0]) * d[0] + (m.a[1] - g[1]) * d[1], tb = (m.b[0] - g[0]) * d[0] + (m.b[1] - g[1]) * d[1], lo = Math.min(ta, tb) - 0.1, hi = Math.max(ta, tb) + 0.1;
    free = free.flatMap(([a, z]) => hi <= a || lo >= z ? [[a, z]] : [[a, lo], [hi, z]].filter(([s0, s1]) => s1 - s0 > 0.3));
   });
   free.forEach(([a, z]) => pieces.push({ a: [g[0] + d[0] * a, g[1] + d[1] * a], b: [g[0] + d[0] * z, g[1] + d[1] * z], len: z - a, shared }));
  });
  if (!pieces.length) return ground(r);
  /* the wall where the name can be biggest; an inner wall (shared with another room) wins when it is almost as good */
  const H = F.wh * pr.s, lw = tw1(r.name, W8), minF = 8 * px;
  pieces.forEach(pc => { const A = P(pc.a[0], pc.a[1], 0), B = P(pc.b[0], pc.b[1], 0); pc.fs = Math.min(20 * px, H * 0.62, Math.hypot(B[0] - A[0], B[1] - A[1]) * 0.92 / lw); });
  const best = Math.max(...pieces.map(p => p.fs));
  pieces.sort((p, q) => ((q.shared && q.fs >= best * 0.85) - (p.shared && p.fs >= best * 0.85)) || q.fs - p.fs);
  if (dry) { got.push(best); return; }
  for (const pc of pieces.slice(0, 3)) {
   let A = P(pc.a[0], pc.a[1], 0), B = P(pc.b[0], pc.b[1], 0); if (A[0] > B[0]) { const t0 = A; A = B; B = t0; }
   const Ls = Math.hypot(B[0] - A[0], B[1] - A[1]), u = [(B[0] - A[0]) / Ls, (B[1] - A[1]) / Ls], d = [0, 1];
   const fs0 = Math.min(20 * px, H * 0.62, Ls * 0.92 / lw, cap);
   for (const fs of sizes(fs0, minF)) {
    const tw = lw * fs, slack = Math.max(0, Ls - tw) / 2;
    for (const f of [0, -0.6, 0.6]) {
     const o = [(A[0] + B[0]) / 2 + u[0] * f * slack, (A[1] + B[1]) / 2 + u[1] * f * slack - H * 0.58];
     if (put(o, u, d, [r.name], lw, fs, 6)) { res.w += svg(o, u, d, [r.name], fs, c.text, dark ? ".8" : ".75") + vline(r, o, u, d, fs * 0.56, fs); return; }
    }
   }
  }
 };
 const order = vis.slice().sort((a, b) => (a.out - b.out) || (F.area(b) - F.area(a))), run = r => { if (!pr.iso) flat(r); else ground(r); }; /* 0.48: in 3D every name lies on the free floor (or on a plate) */
 dry = true; order.forEach(run); dry = false;
 const fits = got.filter(v => Number.isFinite(v) && v > 0).sort((a, b) => a - b);
 if (fits.length) cap = fits[Math.floor(fits.length / 2)];
 order.forEach(run);
 return res;
}

/* ================= dynamic layer ================= */
/* 0.40: a low, thick wall – two faces and a white top, so the rooms stay in view */
/* 0.47.1: the radio cloud of a located person – three contour lines in the radio colour (outer one dotted), no blur */
function cloudRings(p, c, sq) {
 const k = X.small ? 0.6 : 1; /* 0.47.1: smaller on a narrow card */
 return [44 * k, 32 * k, 20 * k].map((r, j) => `<ellipse class="rcloud" cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" rx="${(r * ICS).toFixed(1)}" ry="${(r * ICS * (sq || 1)).toFixed(1)}" fill="${j === 2 ? c.radio : "none"}" fill-opacity="${j === 2 ? .12 : 0}" stroke="${c.radio}" stroke-opacity="${(.3 + j * .2).toFixed(2)}" stroke-width="1.2"${j === 0 ? ' stroke-dasharray="2 5"' : ""}/>`).join("");
}
function lowWall(g, P, F, c, z, z0) {
 const ext = !!g.ext || F.ext.includes(g), th = ext ? 0.2 : 0.12; z = z == null ? F.wh * 0.42 : z; z0 = z0 || 0; /* 0.47.1: z0 > 0 = a lintel */ const L0 = Math.hypot(g[2] - g[0], g[3] - g[1]) || 1, n = [-(g[3] - g[1]) / L0 * th / 2, (g[2] - g[0]) / L0 * th / 2];
 const A = [g[0] + n[0], g[1] + n[1]], B = [g[2] + n[0], g[3] + n[1]], C = [g[2] - n[0], g[3] - n[1]], D = [g[0] - n[0], g[1] - n[1]];
 const WP = wallPaint(c, X.wid), top = WP.top; /* 0.48: the same paint as the wall body */
 const face = (p0, p1, col) => `<polygon points="${pts([P(p0[0], p0[1], z0), P(p1[0], p1[1], z0), P(p1[0], p1[1], z), P(p0[0], p0[1], z)])}" fill="${col}"/>` + (WP.grad ? `<polygon points="${pts([P(p0[0], p0[1], z0), P(p1[0], p1[1], z0), P(p1[0], p1[1], z), P(p0[0], p0[1], z)])}" fill="${WP.grad}"/>` : "");
 /* only the two faces toward the viewer, back one first */
 const fs = [[A, B], [B, C], [C, D], [D, A]].map(f => { const m0 = [(f[0][0] + f[1][0]) / 2, (f[0][1] + f[1][1]) / 2], cx = (A[0] + C[0]) / 2, cy = (A[1] + C[1]) / 2, pm = P(m0[0], m0[1], 0), pc = P(cx, cy, 0); return { f, k: pm[1], vis: pm[1] > pc[1] + 1e-6, lit: pm[0] < pc[0] }; }).filter(o => o.vis).sort((p, q) => p.k - q.k);
 return fs.map(o => face(o.f[0], o.f[1], o.lit ? WP.s1 : WP.s2)).join("") + `<polygon points="${pts([A, B, C, D].map(p => P(p[0], p[1], z)))}" fill="${top}"${WP.topO < 1 ? ` fill-opacity="${WP.topO}"` : ""} stroke="${WP.edge}" stroke-width="${WP.simple ? .6 : 1}"/>`;
}
/* 0.40: is a light on in this room (a placed lamp or any light of the room)? */
function roomLit(V, F, rid) {
 const R = RD(V, rid); if (R.lightOn) return true;
 const lamps = V.D && V.D.lamps; if (!lamps) return false;
 return F.lamps.some(l => F.lampRoom.get(l.eid) === rid && lamps[l.eid] && lamps[l.eid].on) || F.strips.some(t => F.lampRoom.get(t.id) === rid && lamps[t.id] && lamps[t.id].on);
}
function robotPos(r, t) {
 const b = r.big, ln = []; let dr = true;
 for (let ly = b[1] + 0.35; ly <= b[1] + b[3] - 0.3 && ln.length < 80; ly += 0.45) { ln.push(dr ? [b[0] + 0.3, ly] : [b[0] + b[2] - 0.3, ly]); ln.push(dr ? [b[0] + b[2] - 0.3, ly] : [b[0] + 0.3, ly]); dr = !dr; }
 if (ln.length < 2) return r.c;
 for (let j = ln.length - 2; j > 0; j--) ln.push(ln[j]);
 const seg = []; let tot = 0; for (let i = 0; i < ln.length; i++) { const a = ln[i], c = ln[(i + 1) % ln.length], L0 = Math.hypot(c[0] - a[0], c[1] - a[1]); seg.push(L0); tot += L0; }
 let d = (t * 0.36) % (tot || 1);
 for (let i = 0; i < seg.length; i++) { if (d <= seg[i]) { const a = ln[i], c = ln[(i + 1) % ln.length], f = seg[i] ? d / seg[i] : 0; return [a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f]; } d -= seg[i]; }
 return r.c;
}
/* 0.48: one wall body per floor.
   1. The wall lines of the floor are merged (a wall between two rooms is one wall) and split at every joint.
   2. Each piece gets its thickness (outer 0.2 m, inner 0.12 m). At a joint the higher (then the thicker, then the
      through-going) wall fills the corner; the other one ends at its face. So corners and T-joints are one block.
   3. Walls, doors and windows (cut), furniture and stairs are boxes. A box is drawn after every box it stands in front
      of: two boxes are separated along one axis of the view (a proper depth order, not the middle point).
   4. Top faces have one colour without inner lines; only the outer edges of the merged top get a line. */
const WALL_TH = { ext: 0.2, inner: 0.12 };
function wallPaint(c, id) {
 if (pf().simple) { const top = c.wallHi || "#ffffff", dk = c.mode === "dark"; return { simple: true, top, topO: 1, s1: mixHex(top, "#000000", dk ? .3 : .1), s2: mixHex(top, "#000000", dk ? .44 : .2), edge: mixHex(top, "#000000", dk ? .52 : .26), ew: .8, grad: "" }; }
 return { simple: false, top: c.wallHi, topO: c.mode === "dark" ? .42 : .3, s1: c.wall, s2: c.wall, edge: c.wallHi, ew: 1.2, grad: id ? `url(#${id}wg)` : "" };
}
/* a box in rotated view coordinates: q0 / q1 grow toward the viewer */
function qBox(pr, r) { const cs = corners(r).map(p0 => pr.rot(p0[0], p0[1])), a0 = cs.map(p0 => p0[0]), a1 = cs.map(p0 => p0[1]); return { q0a: Math.min(...a0), q0b: Math.max(...a0), q1a: Math.min(...a1), q1b: Math.max(...a1) }; }
/* 1 = A in front of B, -1 = behind, 0 = they never overlap on the screen */
function boxFront(A, B) {
 const e = 1e-4;
 if (Math.min(A.q0b - A.q1a, B.q0b - B.q1a) - Math.max(A.q0a - A.q1b, B.q0a - B.q1b) <= 1e-3) return 0;
 if (A.q1a >= B.q1b - e || A.q0a >= B.q0b - e) return 1;
 if (B.q1a >= A.q1b - e || B.q0a >= A.q0b - e) return -1;
 const o0 = Math.min(A.q0b, B.q0b) - Math.max(A.q0a, B.q0a), o1 = Math.min(A.q1b, B.q1b) - Math.max(A.q1a, B.q1a);
 return o0 < o1 ? (A.q0a + A.q0b > B.q0a + B.q0b ? 1 : -1) : (A.q1a + A.q1b > B.q1a + B.q1b ? 1 : -1);
}
/* depth order: each box after all boxes behind it (depth-first; a rare loop is broken by the middle point) */
function depthOrder(items) {
 const n = items.length, idx = items.map((it, i) => i).sort((a, b) => (items[a].q0a + items[a].q0b + items[a].q1a + items[a].q1b) - (items[b].q0a + items[b].q0b + items[b].q1a + items[b].q1b));
 const behind = items.map(() => []);
 for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { const f = boxFront(items[i], items[j]); if (f > 0) behind[i].push(j); else if (f < 0) behind[j].push(i); }
 const st = new Uint8Array(n), out = [];
 const visit = i => { if (st[i]) return; st[i] = 1; behind[i].forEach(visit); st[i] = 2; out.push(i); };
 idx.forEach(visit);
 return out;
}
function wallSet(F, pr, wallZ, cut3, fl, outdoor) {
 pr.ws = pr.ws || {};
 const key = [F.fi, X.walls || "half", cut3 ? 1 : 0, fl.length, outdoor ? 1 : 0].join("|");
 if (pr.ws[key]) return pr.ws[key];
 const P = pr.P, E = 0.004, src = cut3 ? [[F.cut.ext, 1], [F.cut.room, 0], [F.cut.iw, 0]] : [[F.ext, 1], [F.roomSegs, 0], [F.iw, 0]];
 /* 1. lines with their intervals */
 const lines = new Map();
 src.forEach(([list, ext0]) => list.forEach(g => {
  const hor = Math.abs(g[1] - g[3]) < 1e-6, ver = Math.abs(g[0] - g[2]) < 1e-6; if (!hor && !ver) return;
  const c0 = hor ? g[1] : g[0], a = hor ? Math.min(g[0], g[2]) : Math.min(g[1], g[3]), b = hor ? Math.max(g[0], g[2]) : Math.max(g[1], g[3]); if (b - a < 0.02) return;
  const ext = !!(ext0 || g.ext || F.ext.includes(g)), k = (hor ? "h" : "v") + c0.toFixed(3), z = wallZ(ext ? Object.assign([g[0], g[1], g[2], g[3]], { ext: 1 }) : g);
  if (!lines.has(k)) lines.set(k, { hor, c: c0, iv: [] });
  lines.get(k).iv.push([a, b, ext ? WALL_TH.ext : WALL_TH.inner, ext, z]);
 }));
 const LS = [...lines.values()];
 const touches = (Lp, at) => Lp.iv.some(v => at >= v[0] - 1e-3 && at <= v[1] + 1e-3);
 /* 2. pieces: split at every joint and at every change of thickness or height */
 const pieces = [];
 LS.forEach(Ln => {
  const bp = new Set(); Ln.iv.forEach(v => { bp.add(+v[0].toFixed(3)); bp.add(+v[1].toFixed(3)); });
  const joints = new Set();
  LS.forEach(Lo => { if (Lo.hor === Ln.hor) return; if (Lo.c < Math.min(...Ln.iv.map(v => v[0])) - 1e-3 || Lo.c > Math.max(...Ln.iv.map(v => v[1])) + 1e-3) return;
   if (touches(Lo, Ln.c)) { bp.add(+Lo.c.toFixed(3)); joints.add(+Lo.c.toFixed(3)); } });
  const xs = [...bp].sort((a, b) => a - b); let cur = null;
  for (let i = 0; i + 1 < xs.length; i++) {
   const u = xs[i], v = xs[i + 1], m = (u + v) / 2, cov = Ln.iv.filter(w => m >= w[0] && m <= w[1]);
   if (!cov.length || v - u < 1e-3) { if (cur) { pieces.push(cur); cur = null; } continue; }
   const th = Math.max(...cov.map(w => w[2])), ext = cov.some(w => w[3]), z = Math.max(...cov.map(w => w[4]));
   if (cur && !joints.has(u) && cur.th === th && Math.abs(cur.z - z) < 1e-6 && cur.b === u) { cur.b = v; continue; }
   if (cur) pieces.push(cur);
   cur = { hor: Ln.hor, c: Ln.c, a: u, b: v, th, ext, z, ea: 0, eb: 0 };
  }
  if (cur) pieces.push(cur);
 });
 /* 3. joints: who fills the corner */
 const pk = (x, y) => x.toFixed(3) + "," + y.toFixed(3), at = new Map();
 pieces.forEach((pc, i) => { [["a", pc.a], ["b", pc.b]].forEach(([end, t]) => { const x = pc.hor ? t : pc.c, y = pc.hor ? pc.c : t, k = pk(x, y); if (!at.has(k)) at.set(k, []); at.get(k).push([i, end]); }); });
 at.forEach(list => {
  const H = list.filter(([i]) => pieces[i].hor), V = list.filter(([i]) => !pieces[i].hor);
  const zH = Math.max(-1, ...H.map(([i]) => pieces[i].z)), zV = Math.max(-1, ...V.map(([i]) => pieces[i].z)), tH = Math.max(0, ...H.map(([i]) => pieces[i].th)), tV = Math.max(0, ...V.map(([i]) => pieces[i].th));
  const set = ([i, end], d) => { pieces[i][end === "a" ? "ea" : "eb"] = d; };
  if (!H.length || !V.length) { list.forEach(o => set(o, list.length > 1 ? E : 0)); return; }
  const wH = zH > zV + 1e-6 ? true : zV > zH + 1e-6 ? false : tH > tV + 1e-6 ? true : tV > tH + 1e-6 ? false : H.length !== V.length ? H.length > V.length : true;
  const [W, Lo, tL, tW] = wH ? [H, V, tV, tH] : [V, H, tH, tV];
  W.forEach(o => set(o, W.length > 1 ? Math.max(E, tL / 2) : tL / 2)); Lo.forEach(o => set(o, -tW / 2));
 });
 pieces.forEach(pc => { pc.r = pc.hor ? [pc.a - pc.ea, pc.c - pc.th / 2, pc.b - pc.a + pc.ea + pc.eb, pc.th] : [pc.c - pc.th / 2, pc.a - pc.ea, pc.th, pc.b - pc.a + pc.ea + pc.eb]; });
 const ok = pieces.filter(pc => pc.r[2] > 1e-3 && pc.r[3] > 1e-3);
 /* 4. faces, top and the outer edges, projected once */
 const inside = (x, y, r, e) => x >= r[0] - e && x <= r[0] + r[2] + e && y >= r[1] - e && y <= r[1] + r[3] + e;
 const rotN = (nx, ny) => { const o = pr.rot(0, 0), q = pr.rot(nx, ny); return [q[0] - o[0], q[1] - o[1]]; };
 ok.forEach((pc, i) => {
  const r = pc.r, cs = corners(r), z = pc.z, tops = cs.map(p0 => P(p0[0], p0[1], z));
  pc.top = pts(tops); pc.faces = [];
  /* edges of the rectangle with their outward normal */
  [[0, 1, 0, -1], [1, 2, 1, 0], [2, 3, 0, 1], [3, 0, -1, 0]].forEach(([u, v, nx, ny]) => {
   const nq = rotN(nx, ny), vis = nq[0] + nq[1] > 1e-6, A0 = cs[u], B0 = cs[v];
   /* outer top edge: the parts no other piece of the same or a greater height covers */
   const L0 = Math.hypot(B0[0] - A0[0], B0[1] - A0[1]), N = Math.max(1, Math.round(L0 / 0.05)); let run = null; const segs = [];
   for (let k = 0; k < N; k++) {
    const t = (k + 0.5) / N, x = A0[0] + (B0[0] - A0[0]) * t + nx * 0.006, y = A0[1] + (B0[1] - A0[1]) * t + ny * 0.006;
    const cov = ok.some((o, j) => j !== i && o.z >= z - 1e-6 && inside(x, y, o.r, 0));
    if (!cov) { if (!run) run = [k / N, (k + 1) / N]; else run[1] = (k + 1) / N; } else if (run) { segs.push(run); run = null; }
   }
   if (run) segs.push(run);
   segs.forEach(([t0, t1]) => { const a = [A0[0] + (B0[0] - A0[0]) * t0, A0[1] + (B0[1] - A0[1]) * t0], b = [A0[0] + (B0[0] - A0[0]) * t1, A0[1] + (B0[1] - A0[1]) * t1]; (pc.edges = pc.edges || []).push([P(a[0], a[1], z), P(b[0], b[1], z)]); });
   if (!vis) return;
   /* an end face that touches another piece is inside the body */
   const mx = (A0[0] + B0[0]) / 2 + nx * 0.006, my = (A0[1] + B0[1]) / 2 + ny * 0.006;
   if (ok.some((o, j) => j !== i && inside(mx, my, o.r, 0) && o.z >= z - 1e-6)) return;
   pc.faces.push({ pts: pts([P(A0[0], A0[1], 0), P(B0[0], B0[1], 0), P(B0[0], B0[1], z), P(A0[0], A0[1], z)]), lit: nq[1] > 0 });
   /* silhouette corner lines where a face ends in the open */
   [A0, B0].forEach(cp => { const ck = cp[0].toFixed(3) + "," + cp[1].toFixed(3); if ((pc.vk = pc.vk || new Set()).has(ck)) return; pc.vk.add(ck); if (!ok.some((o, j) => j !== i && inside(cp[0], cp[1], o.r, 0.004))) (pc.vl = pc.vl || []).push([P(cp[0], cp[1], 0), P(cp[0], cp[1], z)]); });
  });
  Object.assign(pc, qBox(pr, r), { t: "w" });
 });
 /* 5. doors and windows: cut = boxes in their gap; shown = painted on the face of their wall, just after it */
 const marks = F.marks.map(m => {
  const g = [m.a[0], m.a[1], m.b[0], m.b[1]]; if (m.onExt) g.ext = 1;
  const th = m.onExt ? WALL_TH.ext : WALL_TH.inner, hor = Math.abs(g[1] - g[3]) < 1e-6, x0 = Math.min(g[0], g[2]), x1 = Math.max(g[0], g[2]), y0 = Math.min(g[1], g[3]), y1 = Math.max(g[1], g[3]);
  const r = hor ? [x0, y0 - th / 2, x1 - x0, th] : [x0 - th / 2, y0, th, y1 - y0];
  const it = Object.assign({ t: "m", m, g, z: wallZ(g) }, qBox(pr, r));
  if (!cut3) {
   const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, host = ok.find(o => o.hor === hor && inside(cx, cy, o.r, 0.01));
   if (host) {
    /* the face toward the viewer */
    const n = hor ? [0, 1] : [1, 0], nq = rotN(n[0], n[1]), sg = nq[0] + nq[1] > 0 ? 1 : -1, off = host.th / 2 + 0.006;
    it.mf = Object.assign({}, m, { a: [m.a[0] + n[0] * off * sg, m.a[1] + n[1] * off * sg], b: [m.b[0] + n[0] * off * sg, m.b[1] + n[1] * off * sg] }); it.z = host.z;
    (host.panels = host.panels || []).push(it); return null;
   }
   it.mf = m; /* no wall found: painted where it is */
  }
  return it;
 }).filter(Boolean);
 const furn = fl.map((f, i) => Object.assign({ t: "f", i, r: f.r }, qBox(pr, f.r)));
 const items = [...ok, ...marks, ...furn], order = depthOrder(items).map(i => items[i]);
 return pr.ws[key] = { order, n: ok.length };
}
/* a pin stand goes in after the last box behind its foot (a foot on furniture stands on it) */
/* 0.48: point in polygon and a convex hull – room names keep off walls and furniture in 3D */
function inPoly(x, y, ps) { let o = false; for (let i = 0, j = ps.length - 1; i < ps.length; j = i++) { const a = ps[i], b = ps[j]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) o = !o; } return o; }
function hullOf(p0) { const a = p0.slice().sort((p1, p2) => p1[0] - p2[0] || p1[1] - p2[1]), cr = (o, p1, p2) => (p1[0] - o[0]) * (p2[1] - o[1]) - (p1[1] - o[1]) * (p2[0] - o[0]), lo = [], hi = []; a.forEach(q => { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }); a.slice().reverse().forEach(q => { while (hi.length >= 2 && cr(hi[hi.length - 2], hi[hi.length - 1], q) <= 0) hi.pop(); hi.push(q); }); return lo.slice(0, -1).concat(hi.slice(0, -1)); }
const polyBlock = ps => { const xs = ps.map(q => q[0]), ys = ps.map(q => q[1]); return { ps, b: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] }; };
const blockedAt = (x, y) => (X.nmBlock || []).some(o => x >= o.b[0] && x <= o.b[2] && y >= o.b[1] && y <= o.b[3] && inPoly(x, y, o.ps));
function stemSlots(order, stems, pr) {
 const slot = stems.map(sm => {
  const q = pr.rot(sm.x, sm.y), B = { q0a: q[0] - 0.01, q0b: q[0] + 0.01, q1a: q[1] - 0.01, q1b: q[1] + 0.01 }; let at = -1;
  for (let i = 0; i < order.length; i++) { const it = order[i]; if (it.t === "f" && inRe(sm.x, sm.y, it.r)) { at = i; continue; } if (boxFront(B, it) > 0) at = i; }
  return at;
 });
 return slot;
}
function renderDyn(style, c, L, id, V) {
 L = lay(L); X.icDark = c.mode === "dark"; /* 0.44: icon bodies follow light and dark */
 const F = X.F, st = STYLES[style], pr = proj(style, L), P = pr.P, s = pr.s, t = V.t, vb = pr.vb, now = V.now; let h = "";
 const vis = F.rooms.filter(r => !r.out || L.outdoor), visSet = new Set(vis.map(r => r.id)), shown = rid => visSet.has(rid), at = (x, y, z) => P(x, y, z || 0), sq = pr.iso ? 0.58 : 1, up = z => pr.iso ? z : 0;
 const off = c.mode === "dark" ? "#2a2f45" : "#c9cedb", bg = c.mode === "dark" ? "#0b0d17" : "#ffffff", vv = (id === "m" && X.vis) || vb, right = p => p[0] > vv[0] + vv[2] / 2;
 X.occ = id === "m" && X.seed ? X.seed.slice() : []; X.wgN = 0; X.nite = null; X.labs = []; X.wallGlow = []; X.bx = new Set(); X.noName = []; X.mgDef = 0; X.floorL = ""; X.nmBlock = null; let topL = "", pinL = "", markF = -1;
 /* 0.46: pin rule in 3D – foot on the furniture, head at one height, a stand (or a floating head) and a shadow dot.
    The pins are drawn after the walls, so a wall never cuts a head. */
 const pinWalls = pr.iso ? [...F.ext, ...F.roomSegs, ...F.iw] : [], stems = []; let wallsDone = !pr.iso;
 const pin3 = (x, y, z2d, person) => {
  if (!pr.iso) return [at(x, y, 0), ""];
  const q = pinNudge(pinWalls, x, y), ft = furnTop(F, q[0], q[1]), hz = pinHead(ft, person), fo = at(q[0], q[1], ft * 0.42), hd = at(q[0], q[1], hz * 0.42);
  let sv = `<ellipse cx="${fo[0].toFixed(1)}" cy="${fo[1].toFixed(1)}" rx="${(4.5 * ICS).toFixed(1)}" ry="${(2.2 * ICS).toFixed(1)}" fill="#000" fill-opacity="${c.mode === "dark" ? .4 : .22}"/>`;
  if (X.stand !== false) sv += line(fo, hd, `stroke="${person ? c.peoplec : c.sec}" stroke-width="${person ? 2.4 : 1.6}" stroke-opacity=".8" stroke-linecap="round"`);
  void z2d; if (!wallsDone) { stems.push({ x: q[0], y: q[1], sv }); return [hd, ""]; } /* 0.48: the stand goes into the depth order */
  return [hd, sv];
 };
 const put = sv => { if (pr.iso) pinL += sv; else h += sv; };
 const nSeed = X.occ.length;
 const hit = (p, r, kind, ref) => { if (id === "m" && X.hits.length < 600) X.hits.push({ x: p[0], y: p[1], r: Math.max(r, 12) * ICS, kind, ref }); };
 const inView = (x, y) => { const r = roomAtF(F, x, y); return r && shown(r); };
 /* 0.29: blinds darken their room in daylight */
 const VD = pf().simple ? Object.assign({}, V.D || {}, { weather: null }) : (V.D || {}); waterFx.V = VD; /* 0.36.4; 0.40: no weather in the simple looks */
 if (!VD.night) { const cm = coverMap(F, V); vis.forEach(r => { const ps = []; F.marks.forEach(m => { if (m.room === r.id && cm.map.has(m.id)) ps.push(cm.map.get(m.id).pos); }); if (!ps.length) return; const closed = 1 - ps.reduce((a, v) => a + v, 0) / ps.length / 100; if (closed < 0.15) return; r.rects.forEach(q => { h += `<polygon points="${pts(quad(P, q, 0))}" fill="#0b1020" fill-opacity="${(0.32 * closed).toFixed(2)}"/>`; }); }); }
 /* 0.29: night (or dusk) – everything outside the house gets dark, lit windows throw a soft light outside */
 if ((VD.night || VD.dusk) && L.dayNight) { /* 0.36.1: day and night can be switched off */
  const dark = VD.night ? 0.42 : 0.18, big = [vb[0] - vb[2], vb[1] - vb[3], vb[2] * 3, vb[3] * 3];
  h += `<defs><mask id="${id}nm"><rect x="${big[0]}" y="${big[1]}" width="${big[2]}" height="${big[3]}" fill="#fff"/>${F.inside.map(r => r.rects.map(q => `<polygon points="${pts(quad(P, q, 0))}" fill="#000"/>`).join("")).join("")}</mask></defs><rect x="${big[0]}" y="${big[1]}" width="${big[2]}" height="${big[3]}" fill="#020412" fill-opacity="${dark}" mask="url(#${id}nm)"/>`;
  /* 0.40 (maintainer): at night a room without light is dark; a room with light stays bright and warm */
  const nk = VD.night ? 1 : 0.45; X.nite = { k: nk, lit: new Set() };
  vis.forEach(r => { if (!r.out && roomLit(V, F, r.id)) X.nite.lit.add(r.id); });
  h += `<defs><filter id="${id}nd" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="${(1 - 0.68 * nk).toFixed(2)} 0 0 0 0 0 ${(1 - 0.66 * nk).toFixed(2)} 0 0 0 0 0 ${(1 - 0.55 * nk).toFixed(2)} 0 0 0 0 0 1 0"/></filter><filter id="${id}nw" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="1 0 0 0 0 0 ${(1 - 0.06 * nk).toFixed(2)} 0 0 0 0 0 ${(1 - 0.18 * nk).toFixed(2)} 0 0 0 0 0 1 0"/></filter></defs>`;
  F.inside.forEach(r => { if (!shown(r.id)) return; const lit = X.nite.lit.has(r.id);
   h += r.rects.map(q => `<polygon points="${pts(quad(P, q, 0))}" fill="${lit ? "#ffb85c" : "#060a1c"}" fill-opacity="${(lit ? 0.07 * nk : 0.7 * nk).toFixed(2)}" pointer-events="none"/>`).join(""); });
  F.marks.forEach(m => { if (m.k !== "window" || !m.room || !shown(m.room)) return; const R0 = RD(V, m.room); if (!R0.lightOn && !X.nite.lit.has(m.room)) return; const o = at(m.x - m.n[0] * 0.9, m.y - m.n[1] * 0.9), col = HEX_RE.test(R0.col) ? R0.col : "#ffbf66", rad = Math.max(1.2, m.len) * s * (pf().simple ? 0.5 : 0.75), so = pf().simple ? 0.55 : 1; h += `<ellipse cx="${o[0].toFixed(1)}" cy="${o[1].toFixed(1)}" rx="${rad.toFixed(0)}" ry="${(rad * sq * 0.8).toFixed(0)}" fill="${col}" fill-opacity="${((0.28 * (R0.bri || 0.8) + 0.12) * so).toFixed(2)}" filter="url(#${id}bl)"/>`; });
 }
 /* 0.29: rain or snow outside */
 if (VD.weather === "fog") { /* 0.36.4: a soft haze over the outside, gently moving */
  const big = [vb[0], vb[1], vb[2], vb[3]], fo = (0.16 + 0.04 * Math.sin(t * 0.4)).toFixed(2);
  h += `<rect x="${big[0]}" y="${big[1]}" width="${big[2]}" height="${big[3]}" fill="${c.mode === "dark" ? "#8a93a8" : "#ffffff"}" fill-opacity="${fo}" pointer-events="none"/>`;
 } else if (VD.weather) {
  const big = [vb[0], vb[1], vb[2], vb[3]], snow = VD.weather === "snow"; let g0 = "";
  for (let i = 0; i < 70; i++) { const x = big[0] + ((i * 977) % 1000) / 1000 * big[2], sp = snow ? 26 : 160, y = big[1] + (((t * sp + i * 131) % big[3]) + big[3]) % big[3]; g0 += snow ? `<circle cx="${(x + Math.sin(t + i) * 6).toFixed(1)}" cy="${y.toFixed(1)}" r="${(1.6 * ICS).toFixed(1)}" fill="#fff" fill-opacity=".8"/>` : `<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${(x - 3).toFixed(1)}" y2="${(y + 11).toFixed(1)}" stroke="${c.cyan}" stroke-opacity=".45" stroke-width="1.3"/>`; }
  h += (VD.night || VD.dusk) ? `<g mask="url(#${id}nm)">${g0}</g>` : `<defs><mask id="${id}wm"><rect x="${big[0]}" y="${big[1]}" width="${big[2]}" height="${big[3]}" fill="#fff"/>${F.inside.map(r => r.rects.map(q => `<polygon points="${pts(quad(P, q, 0))}" fill="#000"/>`).join("")).join("")}</mask></defs><g mask="url(#${id}wm)">${g0}</g>`;
 }
 /* room names are placed after all icons (they must not cover them) but drawn below them: mark0 = floor, mark1 = walls */
 const mark0 = h.length; let mark1 = mark0;
 /* lights */
 /* 0.28: lamps placed on the map glow at their place, in their colour */
 const placedIn = rid => F.lamps.filter(l => F.lampRoom.get(l.eid) === rid), stripIn = rid => F.strips.some(t => F.lampRoom.get(t.id) === rid);
 /* 0.48: light in 3D without blur filters – gradients only.
    spot: a narrow cone from the ceiling down to a bright pool on the floor; ceiling and pendant: a wide soft volume. */
 const lgDefs = (gid, col, a0, a1, vert) => `<linearGradient id="${gid}" x1="0" y1="0" x2="${vert ? 0 : 1}" y2="${vert ? 1 : 0}"><stop offset="0" stop-color="${col}" stop-opacity="${a0.toFixed(3)}"/><stop offset="1" stop-color="${col}" stop-opacity="${a1.toFixed(3)}"/></linearGradient>`;
 const coneSVG = (x, y, ztop, rTop, rFloor, col, a0, a1, gid) => {
  const ap = at(x, y, ztop), gp = at(x, y, 0), rx = rFloor * s * 1.2247, ry = rx * sq, wt = rTop * s * 1.2247;
  return `<defs>${lgDefs(gid, col, a0, a1, true)}</defs><path d="M${(ap[0] - wt).toFixed(1)} ${ap[1].toFixed(1)}L${(ap[0] + wt).toFixed(1)} ${ap[1].toFixed(1)}L${(gp[0] + rx).toFixed(1)} ${gp[1].toFixed(1)}A${rx.toFixed(1)} ${ry.toFixed(1)} 0 0 1 ${(gp[0] - rx).toFixed(1)} ${gp[1].toFixed(1)}Z" fill="url(#${gid})"/>`;
 };
 const poolSVG = (x, y, rad, col, a, gid, clip) => { const gp = at(x, y, 0), rx = rad * s * (pr.iso ? 1.2247 : 1), ry = rx * sq;
  return `<defs><radialGradient id="${gid}"><stop offset="0" stop-color="#ffffff" stop-opacity="${Math.min(.95, a * 1.1).toFixed(2)}"/><stop offset=".22" stop-color="${col}" stop-opacity="${Math.min(.95, a).toFixed(2)}"/><stop offset=".6" stop-color="${col}" stop-opacity="${(a * .35).toFixed(2)}"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></radialGradient></defs><g${clip ? ` clip-path="url(#${id}c${clip})"` : ""}><ellipse cx="${gp[0].toFixed(1)}" cy="${gp[1].toFixed(1)}" rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" fill="url(#${gid})"/></g>`; };
 /* 0.52 (design round 5): draw on the floor in metres – the floor plane is an affine map of (x, y) */
 const fM = (() => { const o0 = at(0, 0, 0), ox = at(1, 0, 0), oy = at(0, 1, 0); return `matrix(${[ox[0] - o0[0], ox[1] - o0[1], oy[0] - o0[0], oy[1] - o0[1], o0[0], o0[1]].map(v => v.toFixed(4)).join(" ")})`; })();
 const softSVG = (cx, cy, rx, ry, rot, col, stops, gid, rid) => `<defs><radialGradient id="${gid}">${stops.map(q => `<stop offset="${q[0]}" stop-color="${col}" stop-opacity="${clamp(q[1], 0, .95).toFixed(3)}"/>`).join("")}</radialGradient></defs><g${rid ? ` clip-path="url(#${id}c${rid})"` : ""}><ellipse transform="${fM} rotate(${rot.toFixed(1)} ${cx.toFixed(2)} ${cy.toFixed(2)})" cx="${cx.toFixed(2)}" cy="${cy.toFixed(2)}" rx="${rx.toFixed(2)}" ry="${ry.toFixed(2)}" fill="url(#${gid})"/></g>`;
 /* 0.52: the light bell of a lamp stays in its room box (floor, ceiling and the walls up to the ceiling) */
 const boxClip = rid => { const r = F.byId[rid]; if (!r || !pr.iso) return ["", ""]; const ck = `${id}bx${rid}`; if (X.bx.has(ck)) return [ck, ""]; X.bx.add(ck);
  const hl = p0 => { const a = p0.slice().sort((p1, p2) => p1[0] - p2[0] || p1[1] - p2[1]), cr = (o, p1, p2) => (p1[0] - o[0]) * (p2[1] - o[1]) - (p1[1] - o[1]) * (p2[0] - o[0]), lo = [], hi = []; a.forEach(p1 => { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p1) <= 0) lo.pop(); lo.push(p1); }); a.slice().reverse().forEach(p1 => { while (hi.length >= 2 && cr(hi[hi.length - 2], hi[hi.length - 1], p1) <= 0) hi.pop(); hi.push(p1); }); return lo.slice(0, -1).concat(hi.slice(0, -1)); };
  return [ck, `<defs><clipPath id="${ck}">${r.rects.map(q => `<polygon points="${pts(hl(quad(P, q, 0).concat(quad(P, q, F.wh))))}"/>`).join("")}</clipPath></defs>`]; }; /* [id, defs the first time] */
 /* 0.52 (design SK): a spot throws a wide, soft cone; the floor gets a soft pool and a wide spill – no bright dot */
 const spotSVG = (x, y, col, b, gpw, gr, gid, rid) => {
  const a = clamp((c.mode === "dark" ? .85 : .8) * (0.45 + 0.55 * b) * gpw, 0, .95), k = (gr || 1.2) / 1.2, rF = clamp(0.8 * k * (0.85 + 0.2 * b), 0.3, 1.6), sp = clamp(2.8 * k, 0.8, 4.5), bc = rid && pr.iso ? boxClip(rid) : ["", ""];
  const cone = pr.iso ? coneSVG(x, y, F.wh - 0.02, 0.06, rF, col, a * .64, a * .1, gid + "k") : "";
  return softSVG(x, y, sp, sp, 0, col, [[0, a * .36], [.6, a * .12], [1, 0]], gid + "w", rid) + softSVG(x, y, rF * 1.15, rF * 1.15, 0, col, [[0, a * .48], [.5, a * .26], [1, 0]], gid + "p", rid) + (bc[0] ? `${bc[1]}<g clip-path="url(#${bc[0]})">${cone}</g>` : cone);
 };
 const wash = new Map(), markW = h.length;
 if (L.lights) vis.forEach(r => {
  const own = placedIn(r.id); if (!own.length) return;
  own.forEach(l => {
   const S = V.D && V.D.lamps ? V.D.lamps[l.eid] : null; if (!S || (X.lightsOn && !S.on)) return;
   /* 0.35: every lamp has its own glow, like in real life – size and strength per lamp (editor), cut at the room walls */
   const b = S.on ? S.bri : 0, lcol = HEX_RE.test(S.col) && S.col !== "#ffbf66" ? S.col : c.glowc, LZ = { floor: 1.6, globe: 1.6, bedside: 0.6, pendant: Math.max(1.6, F.wh / 0.42 - 0.75), spot: F.wh / 0.42 - 0.05, ceiling: F.wh / 0.42 - 0.05 }, GR = { ceiling: 3, pendant: 2, floor: 3, globe: 3.2, spot: 1.2, bedside: 1 };
   const zz = (LZ[l.lamp] || 2.4) * 0.42, gp = at(l.x, l.y), fx = at(l.x, l.y, up(zz)), R0 = S.on ? 9 : 7, gr = l.gr || GR[l.lamp] || 2.5, gpw = clamp(l.gp || 1, 0.1, 2);
   if (b > 0.02) {
    /* 0.37 (maintainer): light fills the room – a soft tint of the whole room, a wide pool with a bright core under the lamp */
    const rad = gr * (l.lamp === "ceiling" ? 1.25 : 1) * (0.8 + 0.45 * b) * s, op = clamp((c.mode === "dark" ? .6 : .55) * (0.45 + 0.55 * b) * gpw, 0, 0.95), gid = id + "lg" + l.eid.replace(/[^a-z0-9_]/g, "");
    h += `<defs><radialGradient id="${gid}"><stop offset="0" stop-color="#ffffff" stop-opacity="${(op * 0.55).toFixed(2)}"/><stop offset=".12" stop-color="${lcol}" stop-opacity="${op.toFixed(2)}"/><stop offset=".45" stop-color="${lcol}" stop-opacity="${(op * 0.5).toFixed(2)}"/><stop offset=".75" stop-color="${lcol}" stop-opacity="${(op * 0.18).toFixed(2)}"/><stop offset="1" stop-color="${lcol}" stop-opacity="0"/></radialGradient></defs>`;
    const wk = r.id; if (!wash.has(wk) || wash.get(wk).b < b * gpw) wash.set(wk, { r, x: l.x, y: l.y, b: b * gpw, col: lcol, f: 1 }); /* 0.48 r2: one warm wash per room */
    if (l.lamp !== "spot") h += `<g clip-path="url(#${id}c${r.id})"${X.nite ? ` style="mix-blend-mode:screen" opacity="${Math.min(1, 0.75 + 0.5 * X.nite.k).toFixed(2)}"` : ""}><ellipse cx="${gp[0].toFixed(1)}" cy="${gp[1].toFixed(1)}" rx="${rad.toFixed(0)}" ry="${(rad * sq).toFixed(0)}" fill="url(#${gid})"/></g>`;
    /* 0.48: a spot throws a narrow cone onto a bright pool; a ceiling lamp or a pendant fills the room with a wide, soft volume */
    if (l.lamp === "spot") h += spotSVG(l.x, l.y, lcol, b, gpw, gr, gid + "s", r.id);
    /* 0.52 (design CF): the bell of a ceiling lamp is wide at the floor and stays in the room box */
    else if (pr.iso && (l.lamp === "ceiling" || l.lamp === "pendant")) { const rm = Math.max(r.big[2], r.big[3]) / 2, rF = Math.max(0.6, Math.min(gr * (l.lamp === "ceiling" ? 0.73 : 0.6), rm)), bc = boxClip(r.id), cn = coneSVG(l.x, l.y, zz, l.lamp === "pendant" ? 0.12 : 0.22, rF, lcol, op * .62, op * .1, gid + "v"); h += bc[0] ? `${bc[1]}<g clip-path="url(#${bc[0]})">${cn}</g>` : cn; }
    if (pr.iso) X.wallGlow.push({ x: l.x, y: l.y, rid: r.id, rad: Math.max(gr, 1.6) * (l.lamp === "floor" || l.lamp === "globe" ? 1.4 : 1.25), col: lcol, a: op * (l.lamp === "floor" || l.lamp === "globe" ? 1.2 : 1) });
   }
   /* 0.36.1: in 3D the lamp itself is drawn above walls and doors (its glow stays on the floor) */
   let lt = "";
   if (pr.iso && l.lamp === "pendant") lt += line(at(l.x, l.y, F.wh), fx, `stroke="${c.sec}" stroke-opacity=".5" stroke-width="1.2"`);
   /* 0.48: a ceiling lamp is a flat round light at the ceiling; on, its lens shines in the lamp colour */
   if (pr.iso && (l.lamp === "ceiling" || l.lamp === "spot")) { const cr = (l.lamp === "spot" ? 0.09 : 0.28) * s * 1.2247; lt += `<ellipse cx="${fx[0].toFixed(1)}" cy="${fx[1].toFixed(1)}" rx="${cr.toFixed(1)}" ry="${(cr * sq).toFixed(1)}" fill="${S.on ? lcol : off}" fill-opacity="${S.on ? .95 : .6}" stroke="${S.on ? "#ffffff" : c.sec}" stroke-opacity=".7" stroke-width="1"/>`; }
   if (pr.iso && l.lamp === "globe") { /* 0.52 (design FF): a globe on a pole, bright when on */
    const base = at(l.x, l.y, 0), gr0 = 0.2 * s * 1.2247, gc = [fx[0], fx[1] - gr0 * 0.6], gk = id + "gb" + l.eid.replace(/[^a-z0-9_]/g, "");
    lt += line(base, gc, `stroke="${c.sec}" stroke-opacity=".75" stroke-width="2"`) + `<ellipse cx="${base[0].toFixed(1)}" cy="${base[1].toFixed(1)}" rx="${(0.18 * s).toFixed(1)}" ry="${(0.18 * s * sq).toFixed(1)}" fill="${c.sec}" fill-opacity=".45"/>`;
    if (S.on) lt += `<defs><radialGradient id="${gk}"><stop offset="0" stop-color="${lcol}" stop-opacity="${(.55 * Math.min(1, b + .2)).toFixed(2)}"/><stop offset="1" stop-color="${lcol}" stop-opacity="0"/></radialGradient></defs><circle cx="${gc[0].toFixed(1)}" cy="${gc[1].toFixed(1)}" r="${(gr0 * 2.6).toFixed(1)}" fill="url(#${gk})"/>`;
    lt += `<circle cx="${gc[0].toFixed(1)}" cy="${gc[1].toFixed(1)}" r="${gr0.toFixed(1)}" fill="${S.on ? "#ffffff" : off}" fill-opacity="${S.on ? .97 : .7}" stroke="${S.on ? lcol : c.sec}" stroke-width="1.5"/>`;
   }
   if (pr.iso && (l.lamp === "floor" || l.lamp === "bedside")) {
    /* a floor lamp stands: pole and shade at 1.6 m; a bedside lamp is small and low */
    const sh = l.lamp === "floor" ? 0.16 : 0.1, base = at(l.x, l.y, 0), t1 = at(l.x - sh, l.y + sh, zz - 0.05), t2 = at(l.x + sh, l.y - sh, zz - 0.05), t3 = at(l.x + sh * 0.6, l.y - sh * 0.6, zz + 0.08), t4 = at(l.x - sh * 0.6, l.y + sh * 0.6, zz + 0.08);
    lt += line(base, fx, `stroke="${c.sec}" stroke-opacity=".75" stroke-width="2"`) + `<ellipse cx="${base[0].toFixed(1)}" cy="${base[1].toFixed(1)}" rx="${(0.18 * s).toFixed(1)}" ry="${(0.18 * s * sq).toFixed(1)}" fill="${c.sec}" fill-opacity=".45"/>` + `<polygon points="${pts([t1, t2, t3, t4])}" fill="${S.on ? lcol : off}" fill-opacity="${S.on ? 0.9 : 0.7}" stroke="${c.sec}" stroke-opacity=".5"/>`;
   }
   const lsym = l.lamp === "spot" ? "spot" : "bulb", lfx = pr.iso && (l.lamp === "ceiling" || l.lamp === "spot") ? at(l.x, l.y, zz - 0.18) : fx; /* 0.48: a spot has its own symbol */
   lt += disc(lfx[0], lfx[1], l.lamp === "spot" ? R0 - 1 : R0, S.on ? (S.rgb ? lcol : c.lightc) : off, lsym, S.on ? "" : ` opacity=".8"`);
   /* 0.35: the light level under its lamp, only while it is on */
   if (S.on && !X.small && L.lampPct) { const ty = fx[1] + (R0 + 10) * ICS, tw = 26 * ICS; occAdd([fx[0] - tw / 2, ty - 9 * ICS, tw, 11 * ICS]); lt += T(fx[0], ty, Math.round(b * 100) + " %", { a: "middle", s: 9.5, w: 700, c: S.rgb ? lcol : "#e3972b" }); }
   if (pr.iso) topL += lt; else h += lt;
   hit(fx, R0 + 4, "ent", { eid: l.eid, rid: r.id, lamp: l.lamp });
  });
 });
 /* 0.52 (design LI / WD): a lit LED strip gives its room a little of its colour – a ceiling strip more than a low one */
 if (L.lights) F.strips.forEach(tq => {
  const S = V.D && V.D.lamps ? V.D.lamps[tq.id] : null, rid = F.lampRoom.get(tq.id), r = rid && F.byId[rid]; if (!r || !shown(rid) || !S || !S.on || tq.spots) return;
  const f = tq.level === "ceiling" ? .7 : .4, m0 = tq.pts[Math.floor((tq.pts.length - 1) / 2)], m1 = tq.pts[Math.min(tq.pts.length - 1, Math.floor((tq.pts.length - 1) / 2) + 1)], bb = S.bri * clamp(tq.gp || 1, 0.1, 2) * f;
  if (!wash.has(rid)) wash.set(rid, { r, x: (m0[0] + m1[0]) / 2, y: (m0[1] + m1[1]) / 2, b: bb, col: HEX_RE.test(S.col) ? S.col : "#ffbf66", f });
 });
 /* 0.48 r2: a lit room is clearly lit – a warm wash over the whole floor, brighter near the lamp, softer at the walls */
 if (wash.size) {
  let wsv = "";
  wash.forEach(W0 => {
   const r = W0.r, k = clamp(W0.b, 0, 1.4), a = clamp((c.mode === "dark" ? .42 : .34) * (0.4 + 0.6 * k) * (W0.f || 1) * (X.nite ? 1 + 0.5 * X.nite.k : 1), 0, 0.7), gp = at(W0.x, W0.y), cs = r.rects.flatMap(q => quad(P, q, 0)), rad = Math.max(...cs.map(q => Math.hypot(q[0] - gp[0], (q[1] - gp[1]) / sq))) * 1.02, gid = `${id}rw${r.id}`;
   wsv += `<defs><radialGradient id="${gid}" gradientUnits="userSpaceOnUse" cx="${gp[0].toFixed(1)}" cy="${gp[1].toFixed(1)}" r="${rad.toFixed(1)}" gradientTransform="translate(${gp[0].toFixed(1)} ${gp[1].toFixed(1)}) scale(1 ${sq}) translate(${(-gp[0]).toFixed(1)} ${(-gp[1]).toFixed(1)})"><stop offset="0" stop-color="${W0.col}" stop-opacity="${a.toFixed(3)}"/><stop offset=".5" stop-color="${W0.col}" stop-opacity="${(a * .62).toFixed(3)}"/><stop offset="1" stop-color="${W0.col}" stop-opacity="${(a * .3).toFixed(3)}"/></radialGradient></defs><g clip-path="url(#${id}c${r.id})"${X.nite ? ' style="mix-blend-mode:screen"' : ""}>${r.rects.map(q => `<polygon points="${pts(quad(P, q, 0))}" fill="url(#${gid})"/>`).join("")}</g>`;
  });
  h = h.slice(0, markW) + wsv + h.slice(markW);
 }
 if (L.lights) vis.forEach(r => {
  if (placedIn(r.id).length || stripIn(r.id)) return;
  const R = RD(V, r.id); if (!R.lights.length || (X.lightsOn && !R.lightOn)) return;
  const b = V.lb[r.id] != null ? V.lb[r.id] : (R.lightOn ? R.bri : 0), on = R.lightOn && b > 0.05, q = posOf(F, R.lights.map(l => l.eid), r.c), p = at(q[0], q[1]), lcol = HEX_RE.test(R.col) ? R.col : "#ffbf66";
  if (b > 0.02) {
   const rad = Math.max(r.big[2], r.big[3]) * s * (0.5 + 0.45 * b);
   h += `<defs><radialGradient id="${id}l${r.id}"><stop offset="0" stop-color="${lcol}" stop-opacity="${c.mode === "dark" ? .8 : .65}"/><stop offset=".5" stop-color="${lcol}" stop-opacity="${c.mode === "dark" ? .28 : .22}"/><stop offset="1" stop-color="${lcol}" stop-opacity="0"/></radialGradient></defs><g clip-path="url(#${id}c${r.id})" opacity="${clamp(b, 0, 1).toFixed(2)}"><ellipse cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" rx="${rad.toFixed(0)}" ry="${(rad * sq).toFixed(0)}" fill="url(#${id}l${r.id})"/></g>`;
  }
  const fx = at(q[0], q[1], up(0.8)), R0 = on ? 13 : 10;
  if (pr.iso) h += line(at(q[0], q[1], 1.3), fx, `stroke="${c.sec}" stroke-opacity=".6" stroke-width="1.5"`);
  if (on) { const rr = (R0 + 4) * ICS, a = Math.min(0.999, R.bri) * 2 * Math.PI, ex = fx[0] + rr * Math.sin(a), ey = fx[1] - rr * Math.cos(a); h += `<circle cx="${fx[0].toFixed(1)}" cy="${fx[1].toFixed(1)}" r="${rr.toFixed(1)}" fill="none" stroke="${lcol}" stroke-opacity=".25" stroke-width="3"/><path d="M${fx[0].toFixed(1)} ${(fx[1] - rr).toFixed(1)}A${rr.toFixed(1)} ${rr.toFixed(1)} 0 ${R.bri > 0.5 ? 1 : 0} 1 ${ex.toFixed(1)} ${ey.toFixed(1)}" fill="none" stroke="${lcol}" stroke-width="3" stroke-linecap="round"/>`; }
  h += disc(fx[0], fx[1], R0, on ? (R.rgb ? lcol : c.lightc) : off, "bulb", on ? "" : ` opacity=".8"`);
  if (on && !X.small && L.lampPct) { const ty = fx[1] + (R0 + 15) * ICS, tw = 26 * ICS; occAdd([fx[0] - tw / 2, ty - 9 * ICS, tw, 11 * ICS]); h += T(fx[0], ty, Math.round(R.bri * 100) + " %", { a: "middle", s: 9.5, w: 700, c: R.rgb ? lcol : "#e3972b" }); }
  hit(fx, R0 + 4, "ent", { eid: (R.lights.find(l => l.on) || R.lights[0]).eid, rid: r.id });
 });
 const pplIn = rid => V.ppl.filter(p => p.rid === rid);
 /* presence: calm glow + one dot per person */
 if (L.presence) vis.forEach(r => {
  const M = RD(V, r.id).presence; if (!M) return;
  const q = posOf(F, M.eids, autoPos.radar(r.big)), [p, ps] = pin3(q[0], q[1]), ok = M.on;
  if (ok) {
   const br = 0.75 + 0.25 * Math.sin(t * 1.6), rd = Math.max(r.big[2], r.big[3]) * s;
   h += `<g clip-path="url(#${id}c${r.id})" opacity="${br.toFixed(2)}"><ellipse cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" rx="${rd.toFixed(0)}" ry="${(rd * sq).toFixed(0)}" fill="url(#${id}pres)"/></g>`;
   pplIn(r.id).forEach(w => { const qq = at(w.x, w.y); h += `<circle cx="${qq[0].toFixed(1)}" cy="${(qq[1] + (pr.iso ? 0 : 24 * ICS)).toFixed(1)}" r="${(4 * ICS).toFixed(1)}" fill="${c.people}"/>`; });
  }
  put(ps + disc(p[0], p[1], 11, ok ? c.motion : off, "presence")); hit(p, 14, "ent", { eid: M.eids[0], rid: r.id });
 });
 /* motion */
 if (L.motion) vis.forEach(r => {
  const M = RD(V, r.id).motion; if (!M) return;
  const q = posOf(F, M.eids, autoPos.pir(r.big)), [p, ps] = pin3(q[0], q[1]), age = motionAge(M, now), on = M.on;
  /* 0.36.4 (maintainer): no green room edge – a soft glow around the sensor that fades in two minutes, waves while it sees motion */
  if (age < 120) { const a = Math.max(0.12, 1 - age / 120), fl = at(q[0], q[1], 0), R0 = Math.min(90, 26 + Math.min(r.big[2], r.big[3]) * 9);
   if (!X.mgDef) { X.mgDef = 1; h += `<defs><radialGradient id="${id}mg"><stop offset="0" stop-color="${c.motionc}" stop-opacity=".55"/><stop offset=".55" stop-color="${c.motionc}" stop-opacity=".18"/><stop offset="1" stop-color="${c.motionc}" stop-opacity="0"/></radialGradient></defs>`; }
   h += `<ellipse cx="${fl[0].toFixed(1)}" cy="${fl[1].toFixed(1)}" rx="${R0.toFixed(1)}" ry="${(R0 * sq).toFixed(1)}" fill="url(#${id}mg)" opacity="${(a * (on ? 1 : 0.8)).toFixed(2)}" clip-path="url(#${id}c${r.id})"/>`; }
  if (on && !pf().simple) [0, 0.5].forEach(o0 => { const a = (t * 0.8 + o0) % 1; h += `<ellipse cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" rx="${(12 + a * 48).toFixed(1)}" ry="${((12 + a * 48) * sq).toFixed(1)}" fill="none" stroke="${c.motionc}" stroke-width="2.5" opacity="${(0.8 * (1 - a)).toFixed(2)}" clip-path="url(#${id}c${r.id})"/>`; });
  put(ps + disc(p[0], p[1], 11, on ? c.motionc : off, "motion")); hit(p, 14, "ent", { eid: M.eids[0], rid: r.id });
  if (age < 120 && !pf().simple) lab(p, 11, agoTxt(age), c.motionc, { left: right(p) });
 });
 /* 0.46: an outer wall whose middle is in front of the house centre faces the viewer – at "high" it stays half */
 const ex = F.ext.flatMap(g => [[g[0], g[1]], [g[2], g[3]]]), hc = ex.length ? P(ex.reduce((a, q) => a + q[0], 0) / ex.length, ex.reduce((a, q) => a + q[1], 0) / ex.length, 0)[1] : 0;
 const wallZ = g => wallTop(X.walls || "half", (!!g.ext || F.ext.includes(g)) && P((g[0] + g[2]) / 2, (g[1] + g[3]) / 2, 0)[1] > hc + 1, F.wh / 0.42) * 0.42;
 X.mz = m => { const g = [m.a[0], m.a[1], m.b[0], m.b[1]]; if (m.onExt) g.ext = 1; return wallZ(g); }; /* 0.47.1: the wall height at a door or window */
 const covers = coverMap(F, V);
 const ops = openingsSVG(c, L, pr, t, id, bg, V, covers, hit); if (!pr.iso) h += ops;
 /* media */
 if (L.media) vis.forEach(r => {
  const R = RD(V, r.id); if (!R.media.length) return;
  const tvm = R.media.find(m => m.kind === "tv"), mus = R.media.find(m => m.kind === "music");
  if (tvm) {
   const q = posOf(F, [tvm.eid], autoPos.tv(r.big)), [tvp, ps] = pin3(q[0], q[1]); /* 0.35: where the owner placed it; 0.46 pin rule */
   if (tvm.playing) { const fl = 0.45 + 0.55 * Math.abs(Math.sin(t * 6.1) * Math.sin(t * 1.7)), pp = at(q[0], q[1]), rd = Math.max(r.big[2], 3) * s * 0.5; h += `<g clip-path="url(#${id}c${r.id})" opacity="${(fl * 0.5).toFixed(2)}"><ellipse cx="${pp[0].toFixed(1)}" cy="${pp[1].toFixed(1)}" rx="${rd.toFixed(0)}" ry="${(rd * 0.6 * sq).toFixed(0)}" fill="url(#${id}tvg)"/></g>`; }
   put(ps + disc(tvp[0], tvp[1], 13, tvm.playing ? c.motion : off, "tv")); hit(tvp, 15, "ent", { eid: tvm.eid, rid: r.id });
   if (tvm.playing) { h += `<g transform="translate(${(tvp[0] + 12 * ICS).toFixed(1)},${(tvp[1] - 11 * ICS).toFixed(1)})"><circle r="${(7 * ICS).toFixed(1)}" fill="${bg}"/>${glyph("play", 9.5 * ICS, c.motion)}</g>`; occAdd([tvp[0] + 5 * ICS, tvp[1] - 18 * ICS, 14 * ICS, 14 * ICS]); lab(tvp, 19, tx("running"), c.motion, { left: right(tvp) }); }
  }
  if (mus) {
   const q = posOf(F, [mus.eid], autoPos.spk(r.big)), [sp, ps] = pin3(q[0], q[1]);
   put(ps + disc(sp[0], sp[1], 12, mus.playing ? c.motion : off, "music")); hit(sp, 14, "ent", { eid: mus.eid, rid: r.id });
   if (mus.playing) h += `<g transform="translate(${(sp[0] - 30 * ICS).toFixed(1)},${(sp[1] + 7 * ICS).toFixed(1)}) scale(${ICS.toFixed(2)})">${[0, 1, 2, 3].map(k => { const hh = 3 + 9 * Math.abs(Math.sin(t * 6.5 + k * 1.3)); return `<rect x="${k * 4.5}" y="${(-hh).toFixed(1)}" width="3.2" height="${hh.toFixed(1)}" rx="1" fill="${c.motion}"/>`; }).join("")}</g>`;
  }
 });
 /* energy: badge only while something draws at least 300 W */
 if (false) vis.forEach(r => { const kw = RD(V, r.id).kw; if (kw < 0.3) return; const q = autoPos.app(r.big), p = at(q[0], q[1], up(0.7)), rt = right(p); h += disc(p[0], p[1], 11, c.yellow, "bolt"); lab(p, 11, tx("kw", { v: f1(kw) }), c.yellow, { f: MONO, left: rt }); hit(p, 14, "room", r); });
 if (false) vis.forEach(r => { const tv = RD(V, r.id).temp; if (!tv) return; const b = r.big; if (b[2] < 1.6 || b[3] < 1.6) return; const q = posOf(F, [tv.eid], autoPos.thermo(b)), p = at(q[0], q[1], 0), col = tempCol(tv.v, c); h += disc(p[0], p[1], 10, col, "thermo"); lab(p, 10, f1(tv.v) + "°", col, { s: 11.5 }); hit(p, 14, "ent", { eid: tv.eid, rid: r.id }); });
 if (L.gateways) F.gw.forEach(g => { if (!inView(g.x, g.y) && !L.outdoor) return; const [p, ps] = pin3(g.x, g.y); put(ps + `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(13.5 * ICS).toFixed(1)}" fill="none" stroke="${c.radio}" stroke-width="1.4" stroke-dasharray="3 3" opacity=".85"/>` + disc(p[0], p[1], 10, c.radio, "bt")); hit(p, 13, "gw", g); }); /* 0.36.4: a proxy has a radio ring */
 /* Bluetooth devices: close ones form one bubble with a number */
 const fade = V.stale ? ` opacity=".4"` : "";
 if (L.devices) {
  let g0 = "";
  /* 0.36.4: a placed Bluetooth device shows its own symbol (from the live list); never the Bluetooth logo of a proxy */
  F.bleFix.forEach(d => { if (V.ble.some(b => b.floor === F.name && Math.hypot(b.x - d.x, b.y - d.y) < 0.4)) return; const p = at(d.x, d.y, up(0.9)); g0 += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(4.5 * ICS).toFixed(1)}" fill="#ffffff" stroke="${c.radio}" stroke-width="1.6"/>`; hit(p, 10, "blefix", d); });
  /* 0.35 (maintainer): no group discs – people and named devices each get a small symbol of their own, unknown
     devices only with the switch "unknown devices" (small white dots, no text); the room shows the number under its name */
  const dots = V.ble.filter(b => b.floor === F.name && inView(b.x, b.y) && (L.unknownBle || b.group !== "unknown")).slice(0, 200);
  dots.forEach(d => {
   const [p, ps] = d.group === "unknown" ? [at(d.x, d.y, up(0.8)), ""] : pin3(d.x, d.y);
   if (d.group === "unknown" || !own(GL, d.icon)) { g0 += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(3.6 * ICS).toFixed(1)}" fill="#ffffff" stroke="${c.grey}" stroke-width="1"/>`; hit(p, 8, "ble", [d]); return; }
   g0 += ps + disc(p[0], p[1], 7.5, c.radio, d.icon); /* 0.42: the symbol shows the group, the colour says "radio" */ hit(p, 10, "ble", [d]);
  });
  if (g0) put(`<g${fade}>${g0}</g>`);
 }
 if (L.robot) vis.forEach(r => { const R = RD(V, r.id).robot; if (!R || !R.on) return; const q = robotPos(r, t), p = at(q[0], q[1]); h += disc(p[0], p[1], 12, c.motion, "robot"); hit(p, 14, "ent", { eid: R.eid, rid: r.id }); });
 /* iso walls, back to front */
 const pplPin = new Map();
 if (pr.iso) {
  markF = h.length; /* 0.48: the floor layer (alarm tint, idle-light rooms) goes in here, under the walls */
  /* 0.48: the stands of the people go into the depth order like every other stand */
  if (L.people) V.ppl.forEach(w => { if (!inView(w.x, w.y) && !(w.rid && shown(w.rid))) return; pplPin.set(w, pin3(w.x, w.y, 0, true)); });
  const cut3 = X.openCut, fl = (X.furnIso || {})[id + "|" + F.fi] || [], WP = wallPaint(c, id); X.wid = id;
  const WS = wallSet(F, pr, wallZ, cut3, fl, L.outdoor);
  /* 0.48: walls, furniture and stairs as screen shapes – room names lie on the free floor */
  if (id === "m") {
   const nb = WS.order.filter(it => it.t === "w").map(it => polyBlock(hullOf(corners(it.r).flatMap(q => [P(q[0], q[1], 0), P(q[0], q[1], it.z)]))));
   F.furn.forEach(u => { const fh = FURN_H[u.kind]; if (!fh || fh < 0.3) return; nb.push(polyBlock(hullOf(corners(u.r).flatMap(q => [P(q[0], q[1], 0), P(q[0], q[1], fh * 0.42)])))); });
   F.stairs.forEach(q0 => { nb.push(polyBlock(hullOf(corners(q0).flatMap(q => [P(q[0], q[1], 0), P(q[0], q[1], F.wh * 0.5)])))); });
   F.fopen.forEach(o => { nb.push(polyBlock(hullOf(corners(o.rect).flatMap(q => [P(q[0], q[1], 0), P(q[0], q[1], 0.9 * 0.42)])))); }); /* 0.51: no room name in a floor opening */
   X.nmBlock = nb;
  }
  /* 0.48: the alarm shell follows the top of the outer walls, in the depth order – a thin line with a soft glow */
  const PR0 = V.D ? V.D.prot : 0, SH = PR0 ? { w: PR0 === 2 ? 2.2 : 1.8, gw: PR0 === 2 ? 8 : 6, ga: PR0 === 2 ? 0.24 + 0.08 * Math.sin(t * 1.1) : 0.16, dash: PR0 === 1 } : VD.shell && F.marks.some(m => m.front) ? { w: 1.6, gw: 6, ga: 0.13 + 0.05 * Math.sin(t * 0.8), dash: false } : null;
  const shellLine = (A, B, z) => { const a = P(A[0], A[1], z + 0.004), b = P(B[0], B[1], z + 0.004); return line(a, b, `stroke="${c.alert}" stroke-width="${SH.gw}" stroke-opacity="${SH.ga.toFixed(2)}" stroke-linecap="round"`) + line(a, b, `stroke="${c.alert}" stroke-width="${SH.w}" stroke-opacity=".9" stroke-linecap="round"${SH.dash ? ` stroke-dasharray="1 7" stroke-dashoffset="${(-(t * 4) % 8).toFixed(1)}"` : ""}`); };
  if (!WP.simple) h += `<defs><linearGradient id="${id}wg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c.wallHi}" stop-opacity="${c.mode === "dark" ? .22 : .16}"/><stop offset="1" stop-color="${c.wallHi}" stop-opacity="0"/></linearGradient></defs>`;
  const nf = f => { if (!X.nite) return `<g class="fu">${f.svg}</g>`; const rid = roomAtF(F, f.r[0] + f.r[2] / 2, f.r[1] + f.r[3] / 2); return `<g class="fu" filter="url(#${id}${X.nite.lit.has(rid) ? "nw" : "nd"})">${f.svg}</g>`; };
  const slots = stemSlots(WS.order, stems, pr), bySlot = new Map(); slots.forEach((sl, i) => { if (!bySlot.has(sl)) bySlot.set(sl, []); bySlot.get(sl).push(stems[i].sv); });
  const markSVG = it => { const ms = V.D && V.D.marks[it.m.id], wa = V.wa[it.m.id] != null ? V.wa[it.m.id] : (ms && ms.st !== "closed" ? 1 : 0); return it.mf ? markPanel(it.mf, P, c, it.z, wa, L.openings, F.wh) : markWall(it.m, it.g, P, F, c, it.z, wa, L.openings); };
  const fe = WP.simple ? "" : ` stroke-linejoin="round"`;
  /* 0.48: a lit lamp lights the inner face of the walls of its room – drawn with that wall, so nearer walls cover it */
  const wallLight = it => {
   if (!X.wallGlow.length) return ""; let o = "";
   const dv = it.hor ? [1, 0] : [0, 1], A0 = it.hor ? [it.a, it.c] : [it.c, it.a], L0 = it.b - it.a;
   X.wallGlow.slice(0, 40).forEach(gl => {
    const r = F.byId[gl.rid]; if (!r) return;
    const dd = segDist(gl.x, gl.y, [A0[0], A0[1], A0[0] + dv[0] * L0, A0[1] + dv[1] * L0]); if (dd > gl.rad || L0 < 0.3) return;
    const side = it.hor ? Math.sign(gl.y - it.c) : Math.sign(gl.x - it.c); if (!side) return;
    const nrm = it.hor ? [0, side] : [side, 0], nq = pr.rot(nrm[0], nrm[1]), n0 = pr.rot(0, 0); if (nq[0] - n0[0] + nq[1] - n0[1] <= 1e-6) return; /* the lit face must face the viewer */
    const off = it.th / 2 + 0.006, mid = [A0[0] + dv[0] * L0 / 2 + nrm[0] * (off + 0.1), A0[1] + dv[1] * L0 / 2 + nrm[1] * (off + 0.1)];
    if (!r.rects.some(q => inRe(mid[0], mid[1], q))) return;
    const tpar = clamp((gl.x - A0[0]) * dv[0] + (gl.y - A0[1]) * dv[1], 0, L0), half = Math.sqrt(Math.max(0, gl.rad * gl.rad - dd * dd)), a0 = Math.max(0, tpar - half), a1 = Math.min(L0, tpar + half); if (a1 - a0 < 0.2) return;
    const A = [A0[0] + dv[0] * a0 + nrm[0] * off, A0[1] + dv[1] * a0 + nrm[1] * off], B = [A0[0] + dv[0] * a1 + nrm[0] * off, A0[1] + dv[1] * a1 + nrm[1] * off], k0 = 1 - dd / gl.rad;
    const wgid = `${id}wl${X.wgN = (X.wgN || 0) + 1}`; /* a soft spot of light on the wall – a gradient, no blur */
    o += `<defs><radialGradient id="${wgid}" cx=".5" cy=".75" r=".7"><stop offset="0" stop-color="${gl.col}" stop-opacity="${Math.min(.85, gl.a * 1.15 * k0).toFixed(2)}"/><stop offset=".55" stop-color="${gl.col}" stop-opacity="${Math.min(.5, gl.a * 0.5 * k0).toFixed(2)}"/><stop offset="1" stop-color="${gl.col}" stop-opacity="0"/></radialGradient></defs><polygon points="${pts([P(A[0], A[1], 0), P(B[0], B[1], 0), P(B[0], B[1], it.z), P(A[0], A[1], it.z)])}" fill="url(#${wgid})"/>`;
   });
   return o;
  };
  let wOpen = false; const grp = on => { if (!X.nite) return; if (on && !wOpen) { h += `<g filter="url(#${id}nd)">`; wOpen = true; } else if (!on && wOpen) { h += "</g>"; wOpen = false; } };
  (bySlot.get(-1) || []).forEach(sv => { h += sv; });
  WS.order.forEach((it, oi) => {
   if (it.t === "f") { grp(false); const f = fl[it.i]; if (f) h += nf(f); }
   else if (it.t === "m") { grp(true); h += markSVG(it); if (SH && it.m.onExt) h += shellLine(it.m.a, it.m.b, it.z); }
   else {
    grp(true);
    it.faces.forEach(fc => { h += `<polygon points="${fc.pts}" fill="${fc.lit ? WP.s1 : WP.s2}"/>`; if (WP.grad) h += `<polygon points="${fc.pts}" fill="${WP.grad}"/>`; });
    h += `<polygon points="${it.top}" fill="${WP.top}"${WP.topO < 1 ? ` fill-opacity="${WP.topO}"` : ""}/>`;
    (it.vl || []).forEach(([a, b]) => { h += line(a, b, `stroke="${WP.edge}" stroke-width="${WP.simple ? .6 : 1}" stroke-opacity="${WP.simple ? .7 : .8}" stroke-linecap="round"`); });
    (it.edges || []).forEach(([a, b]) => { h += line(a, b, `stroke="${WP.edge}" stroke-width="${WP.ew}" stroke-linecap="round"${fe}`); });
    (it.panels || []).forEach(pn => { h += markSVG(pn); });
    h += wallLight(it);
    if (SH && it.ext) h += shellLine(it.hor ? [it.a, it.c] : [it.c, it.a], it.hor ? [it.b, it.c] : [it.c, it.b], it.z);
   }
   const sl = bySlot.get(oi); if (sl) { grp(false); sl.forEach(sv => { h += sv; }); }
  });
  grp(false); wallsDone = true;
  h += ops; mark1 = h.length; h += topL; topL = ""; h += pinL; pinL = ""; /* 0.46 */
 }
 /* 0.53 (design "glowing devices" TB, MB, HB): a screen, a fire or a tank that is on lights its face, the floor in front and the wall behind */
 const devGlow = (u, col, rid) => {
  const prims = furnShapes(u.kind, u.r, furnBack(F, u.r), F.wh / 0.42, u); if (!prims) return "";
  const b = prims.side, f = (b + 2) % 4, scr = prims.find(p => p.tone === "dark" || p.tone === "water"); if (!scr) return "";
  const N = [[0, -1], [1, 0], [0, 1], [-1, 0]][f], ph = u.kind === "fireplace" ? 0.82 + 0.18 * Math.sin(t * 5.3) * Math.sin(t * 2.1) : u.kind === "tv" ? 0.92 + 0.08 * Math.sin(t * 1.3) : 1;
  const a = clamp((c.mode === "dark" ? .72 : .66) * ph, 0, .95), gk = `${id}dg${X.dgN = (X.dgN || 0) + 1}`, cx = u.r[0] + u.r[2] / 2, cy = u.r[1] + u.r[3] / 2;
  const wid = f % 2 === 0 ? u.r[2] : u.r[3], dep = f % 2 === 0 ? u.r[3] : u.r[2], reach = { tv: 1.5, monitor: 0.9, wall_display: 0.8, fireplace: 1.6, aquarium: 1.1 }[u.kind] || 1;
  const nq = pr.rot(N[0], N[1]), n0 = pr.rot(0, 0), vis = pr.iso && nq[0] - n0[0] + nq[1] - n0[1] > 1e-6;
  let o = softSVG(cx + N[0] * (dep / 2 + reach * 0.4), cy + N[1] * (dep / 2 + reach * 0.4), wid / 2 + reach * 0.55, reach * 0.85, f % 2 === 0 ? 0 : 90, col, [[0, a * .6], [.45, a * .26], [1, 0]], gk + "f", rid);
  if (u.kind === "aquarium") o += softSVG(cx, cy, u.r[2] / 2 + 0.7, u.r[3] / 2 + 0.7, 0, col, [[0, a * .4], [.6, a * .16], [1, 0]], gk + "a", rid);
  const E = [[scr.x, scr.y, scr.x + scr.w, scr.y], [scr.x + scr.w, scr.y, scr.x + scr.w, scr.y + scr.h], [scr.x, scr.y + scr.h, scr.x + scr.w, scr.y + scr.h], [scr.x, scr.y, scr.x, scr.y + scr.h]][f];
  const hot = u.kind === "fireplace" ? (c.mode === "dark" ? "#ffe14d" : "#ffc21a") : "#ffffff";
  o += `<defs><linearGradient id="${gk}s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${hot}" stop-opacity="${(u.kind === "fireplace" ? .5 : .9).toFixed(2)}"/><stop offset=".4" stop-color="${col}" stop-opacity=".95"/><stop offset="1" stop-color="${u.kind === "fireplace" ? hot : col}" stop-opacity=".85"/></linearGradient></defs>`;
  if (vis) {
   const z0 = scr.z0 * 0.42, z1 = scr.z1 * 0.42;
   if (u.kind !== "aquarium" && u.kind !== "fireplace") { /* the wall behind glows above and around the screen */
    const bk = [[u.r[0], u.r[1], u.r[0] + u.r[2], u.r[1]], [u.r[0] + u.r[2], u.r[1], u.r[0] + u.r[2], u.r[1] + u.r[3]], [u.r[0], u.r[1] + u.r[3], u.r[0] + u.r[2], u.r[1] + u.r[3]], [u.r[0], u.r[1], u.r[0], u.r[1] + u.r[3]]][b], dl = f % 2 === 0 ? [1, 0] : [0, 1], ex = 0.35;
    const A0 = [bk[0] - dl[0] * ex, bk[1] - dl[1] * ex], B0 = [bk[2] + dl[0] * ex, bk[3] + dl[1] * ex], zt = Math.min(F.wh, z1 + 0.8 * 0.42), zb = Math.max(0, z0 - 0.3 * 0.42);
    o += `<defs><radialGradient id="${gk}w" cx=".5" cy=".55" r=".6"><stop offset="0" stop-color="${col}" stop-opacity="${(a * .55).toFixed(3)}"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></radialGradient></defs><polygon points="${pts([P(A0[0], A0[1], zb), P(B0[0], B0[1], zb), P(B0[0], B0[1], zt), P(A0[0], A0[1], zt)])}" fill="url(#${gk}w)"/>`;
   }
   o += `<polygon points="${pts([P(E[0], E[1], z0), P(E[2], E[3], z0), P(E[2], E[3], z1), P(E[0], E[1], z1)])}" fill="url(#${gk}s)" fill-opacity="${(u.kind === "aquarium" ? .7 : 1).toFixed(2)}" stroke="#ffffff" stroke-opacity=".7" stroke-width="1"/>`;
  } else o += `<polygon points="${pts(quad(P, [scr.x, scr.y, scr.w, scr.h], up(scr.z1 * 0.42)))}" fill="${col}" fill-opacity=".85" stroke="#ffffff" stroke-opacity=".7" stroke-width="1"/>`;
  return o;
 };
 const GLO = { tv: c.cyan, monitor: c.blue, wall_display: c.blue, fireplace: c.orange, aquarium: c.teal };
 /* 0.29: devices on furniture, moons on the beds, rooms that need fresh air, a ring at the front door */
 F.furn.forEach(u => {
  const rid = roomAtF(F, u.r[0] + u.r[2] / 2, u.r[1] + u.r[3] / 2); if (rid && !shown(rid)) return;
  const cx = u.r[0] + u.r[2] / 2, cy = u.r[1] + u.r[3] / 2, L0 = u.link && VD.links ? VD.links[u.link] : null, top = pr.iso ? 0.45 : 0;
  if (GLO[u.kind] && L0 && (L0.on || L0.playing)) h += devGlow(u, GLO[u.kind], rid);
  if (u.kind === "jacuzzi" && L0 && L0.on) h += softSVG(cx, cy, u.r[2] / 2 + 0.9, u.r[3] / 2 + 0.9, 0, c.cyan, [[0, (c.mode === "dark" ? .5 : .42)], [.55, .2], [1, 0]], `${id}jg${X.dgN = (X.dgN || 0) + 1}`, null); /* 0.53 (HB): a cool glow around the water */
  if (u.kind === "tv" && L0 && L0.playing) { const p = at(cx, cy, up(top + 0.35)); h += disc(p[0], p[1], 11, c.motion, "tv"); hit(p, 14, "ent", { eid: u.link, rid }); }
  if ((u.kind === "mirror" || u.kind === "nightstand") && L0 && L0.on) { const p = at(cx, cy, up(u.kind === "mirror" ? 0.6 : 0.3)), col = HEX_RE.test(L0.col) ? L0.col : "#ffbf66"; h += `<ellipse cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" rx="${(1.1 * s).toFixed(0)}" ry="${(1.1 * s * sq).toFixed(0)}" fill="${col}" fill-opacity="${(0.25 + 0.3 * L0.bri).toFixed(2)}" filter="url(#${id}bl)"/>`; h += disc(p[0], p[1], 9, col, "bulb"); hit(p, 12, "ent", { eid: u.link, rid }); }
  if (u.kind === "bed" && VD.asleep) { const p = at(cx, cy, up(0.3)); h += disc(p[0], p[1], 10, c.people, "moon"); }
 });
 /* 0.31: at night, while the house sleeps with the shell armed, the outer walls of the entrance floor glow softly */
 if (!pr.iso && VD.shell && !VD.prot && F.marks.some(m => m.front)) { const gz = pr.iso ? F.wh : 0, ga = 0.35 + 0.15 * Math.sin(t * 0.8); F.ext.forEach(g => { const a = at(g[0], g[1], gz), b = at(g[2], g[3], gz); h += line(a, b, `stroke="${c.alert}" stroke-width="12" stroke-opacity="${ga.toFixed(2)}" filter="url(#${id}bl)" stroke-linecap="round"`) + line(a, b, `stroke="${c.alert}" stroke-width="2.5" stroke-opacity=".9" stroke-linecap="round"`); }); }
 /* 0.31: water temperature, the car, a visitor, room warnings */
 F.furn.forEach(u => {
  if (["pool", "jacuzzi", "pergola"].includes(u.kind)) { const qq = quad(P, u.r, pr.iso ? (u.kind === "pergola" ? u.height * 0.42 : 0.4) : 0).concat(quad(P, u.r, 0)), xs = qq.map(p => p[0]), ys = qq.map(p => p[1]); X.noName.push([Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)]); } /* 0.36.1: room names keep off the water */
  if (u.kind === "pergola") { const rid0 = roomAtF(F, u.r[0] + u.r[2] / 2, u.r[1] + u.r[3] / 2); if (rid0 && !shown(rid0)) return; h += pergolaSVG(u, pr, c, VD, hit, rid0); return; }
  if (u.kind === "screen") { /* 0.36.4: while the projector is on, a cone of light goes from the ceiling to the screen, the screen glows */
   const L1 = u.link && VD.links ? VD.links[u.link] : null, on = !!(L1 && (L1.on || L1.playing)); if (!on) return;
   const bk = furnBack(F, u.r), WH = F.wh / 0.42, scs = furnShapes("screen", u.r, bk, WH, u), sc = scs[0], pp = furnProj(u.r, scs.side, u.throw || 3), zt = pr.iso ? Math.min(2.3, WH - 0.15) * 0.42 : 0, zb = pr.iso ? 0.8 * 0.42 : 0;
   const horiz = sc.w >= sc.h, e1 = horiz ? [sc.x, sc.y + sc.h / 2] : [sc.x + sc.w / 2, sc.y], e2 = horiz ? [sc.x + sc.w, sc.y + sc.h / 2] : [sc.x + sc.w / 2, sc.y + sc.h], o = P(pp[0], pp[1], pr.iso ? (WH - 0.32) * 0.42 : 0), fl = (0.22 + 0.06 * Math.sin(t * 2.6)).toFixed(2);
   /* 0.37: the beam is cyan with thin edges – visible on light and dark floors; it ends at the projector */
   const cn = [P(e1[0], e1[1], zt), P(e2[0], e2[1], zt), P(e2[0], e2[1], zb), P(e1[0], e1[1], zb)];
   /* 0.53 (design BD): the screen shows a picture in colours; the beam and the floor in front take these colours */
   const pk = `${id}pj${X.dgN = (X.dgN || 0) + 1}`, g0 = P(e1[0], e1[1], zt), g1 = P(e2[0], e2[1], zt), sh = (Math.sin(t * 0.35) + 1) / 2, PIC = [c.mag, c.violet, c.cyan, c.orange];
   h += `<defs><linearGradient id="${pk}" gradientUnits="userSpaceOnUse" x1="${g0[0].toFixed(1)}" y1="${g0[1].toFixed(1)}" x2="${g1[0].toFixed(1)}" y2="${g1[1].toFixed(1)}">${PIC.map((q, i) => `<stop offset="${clamp(i / 3 + (sh - 0.5) * 0.2, 0, 1).toFixed(3)}" stop-color="${q}"/>`).join("")}</linearGradient></defs>`;
   const fw = [P(e1[0], e1[1], 0), P(e2[0], e2[1], 0)], ppg = [pp[0], pp[1]], mid = [(e1[0] + e2[0]) / 2, (e1[1] + e2[1]) / 2], dv = [ppg[0] - mid[0], ppg[1] - mid[1]], dl = Math.hypot(dv[0], dv[1]) || 1; void fw;
   h += softSVG(mid[0] + dv[0] / dl * 1.1, mid[1] + dv[1] / dl * 1.1, Math.hypot(e2[0] - e1[0], e2[1] - e1[1]) / 2 + 0.6, 1.2, Math.atan2(e2[1] - e1[1], e2[0] - e1[0]) * 180 / Math.PI, c.violet, [[0, (c.mode === "dark" ? .45 : .38)], [.5, .18], [1, 0]], pk + "f", roomAtF(F, mid[0] + dv[0] / dl * 0.5, mid[1] + dv[1] / dl * 0.5));
   h += `<polygon points="${pts([o, ...cn])}" fill="url(#${pk})" fill-opacity="${(fl * 1.5).toFixed(2)}" stroke="none"/>`;
   cn.forEach(q => { h += line(o, q, `stroke="#ffffff" stroke-width="1" stroke-opacity=".55"`); });
   h += `<polygon points="${pts([P(e1[0], e1[1], zb), P(e2[0], e2[1], zb), P(e2[0], e2[1], zt), P(e1[0], e1[1], zt)])}" fill="url(#${pk})" fill-opacity=".9" stroke="#ffffff" stroke-width="1.5"/>`;
   h += `<rect x="${(o[0] - 7 * ICS).toFixed(1)}" y="${(o[1] - 4 * ICS).toFixed(1)}" width="${(14 * ICS).toFixed(1)}" height="${(8 * ICS).toFixed(1)}" rx="${(2 * ICS).toFixed(1)}" fill="#1b2030" stroke="${c.cyan}" stroke-width="1.2"/><circle cx="${o[0].toFixed(1)}" cy="${o[1].toFixed(1)}" r="${(2.4 * ICS).toFixed(1)}" fill="#ffffff"/>`;
   if (u.link) hit(o, 14, "ent", { eid: u.link, rid: roomAtF(F, pp[0], pp[1]) });
   return;
  }
  if (u.kind !== "pool" && u.kind !== "jacuzzi" && u.kind !== "car") return; const rid = roomAtF(F, u.r[0] + u.r[2] / 2, u.r[1] + u.r[3] / 2); if (rid && !shown(rid)) return;
  const q = u.r;
  if (u.kind === "pool" || u.kind === "jacuzzi") { /* 0.31: water – it moves while the pump runs */
   const L0 = u.link && VD.links ? VD.links[u.link] : null, run = !!(L0 && L0.on), z = pr.iso ? (u.kind === "jacuzzi" ? 0.4 : 0.01) : 0, ph = run ? t * 1.6 : 0;
   /* 0.32: a jacuzzi is a big box that stands on the ground (about 0.95 m high), the pool lies in the ground */
   if (u.kind === "jacuzzi" && pr.iso) { const base = corners(q); [0, 1, 2, 3].map(i => { const a = base[i], b = base[(i + 1) % 4]; return [P(a[0], a[1], 0), P(b[0], b[1], 0), P(b[0], b[1], z), P(a[0], a[1], z)]; }).sort((A, B) => (A[0][1] + A[1][1]) - (B[0][1] + B[1][1])).forEach(fc => { h += `<polygon points="${pts(fc)}" fill="${c.teal}" fill-opacity="${c.mode === "dark" ? .45 : .5}" stroke="${c.teal}" stroke-width="1.2" stroke-linejoin="round"/>`; }); }
   h += `<polygon points="${pts(quad(P, q, z))}" fill="${c.cyan}" fill-opacity="${c.mode === "dark" ? .34 : .42}" stroke="${c.cyan}" stroke-width="2" stroke-linejoin="round"/>`;
   for (let i = 1; i <= 3; i++) { const yy = q[1] + q[3] * i / 4, a = []; for (let j = 0; j <= 12; j++) { const xx = q[0] + q[2] * j / 12; a.push(P(xx, clamp(yy + Math.sin(j * 1.3 + ph + i) * Math.min(0.12, q[3] / 14), q[1], q[1] + q[3]), z)); } h += `<polyline points="${pts(a)}" fill="none" stroke="#fff" stroke-opacity="${run ? .75 : .35}" stroke-width="1.4" stroke-linecap="round"/>`; }
   h += waterFx(u, q, z, P, run, t, c);
  }
  if (u.kind === "car") { /* 0.31: a parking space – the car shows when it is home */
   const L0 = u.link && VD.links ? VD.links[u.link] : null, home = !u.link || !!(L0 && L0.on);
   h += `<polygon points="${pts(quad(P, q, 0))}" fill="none" stroke="${c.sec}" stroke-opacity=".55" stroke-width="1.5" stroke-dasharray="5 4"/>`;
   if (home) { const ins = [q[0] + q[2] * 0.12, q[1] + q[3] * 0.08, q[2] * 0.76, q[3] * 0.84]; h += `<polygon points="${pts(quad(P, ins, pr.iso ? 0.25 : 0))}" fill="${c.people}" fill-opacity="${c.mode === "dark" ? .55 : .6}" stroke="${c.people}" stroke-width="1.5" stroke-linejoin="round"/>`; }
  }
  const L0 = u.link && VD.links ? VD.links[u.link] : null, p = at(u.r[0] + u.r[2] / 2, u.r[1] + u.r[3] / 2, up(0.4));
  if (u.kind === "car") { if (u.link && !(L0 && L0.on)) return; h += disc(p[0], p[1], 12, c.people, "car"); if (u.link) hit(p, 14, "ent", { eid: u.link, rid }); return; }
  /* 0.36: the owner's values at the water – a closed cover lies over the water; temperature, pH, redox … as one line */
  const fv = (u.vals || []).map(e => [e, VD.fv ? VD.fv[e] : null]).filter(x => x[1]);
  const cov = fv.find(x => x[1].cover);
  if (cov && cov[1].closed) h += `<polygon points="${pts(quad(P, [q[0] + 0.05, q[1] + 0.05, q[2] - 0.1, q[3] - 0.1], pr.iso ? (u.kind === "jacuzzi" ? 0.41 : 0.02) : 0))}" fill="${c.grey}" fill-opacity=".75" stroke="${c.sec}" stroke-width="1.5"/>`;
  const nums = fv.filter(x => !x[1].cover && x[1].v != null).map(([e, x]) => { const u0 = x.u, txt = (Math.abs(x.v) >= 100 ? String(Math.round(x.v)) : f1(x.v)) + (u0 === "°C" || x.dc === "temperature" ? "°" : u0 ? " " + u0 : ""); const warn = (u0 === "mV" && x.v < 650) || (/ph/i.test(u0 + e) && (x.v < 6.8 || x.v > 7.8)); return { txt, warn, eid: e }; });
  const w = VD.water ? VD.water[u.kind] : null; h += disc(p[0], p[1], 11, L0 && L0.on ? c.motion : c.calm, cov && cov[1].closed ? "lock" : "drop");
  const line0 = nums.length ? nums.map(x => x.txt).join(" · ") : w != null ? f1(w) + "°" : tx(u.kind);
  if (L.waterValues) lab(p, 11, line0, nums.some(x => x.warn) ? c.alert : c.text, { left: right(p), s: 9 }); /* 0.36.6: smaller – a value, not a title */ if (u.link) hit(p, 14, "ent", { eid: u.link, rid }); else if (nums[0]) hit(p, 14, "ent", { eid: nums[0].eid, rid });
  if (cov) hit(at(q[0] + q[2] * 0.8, q[1] + q[3] * 0.5, up(0.2)), 14, "ent", { eid: cov[0], rid });
 });
 vis.forEach(r => {
  if (r.out) return; const R = RD(V, r.id), b = r.big;
  const openWin = F.marks.some(m => m.room === r.id && m.k === "window" && VD.marks && VD.marks[m.id] && VD.marks[m.id].st !== "closed");
  if (R.heat && openWin) { const p = at(b[0] + 0.6, b[1] + 0.5, up(0.9)); h += disc(p[0], p[1], 11, c.alert, "thermo"); lab(p, 11, tx("winHeat"), c.alert, { left: right(p) }); hit(p, 14, "ent", { eid: R.heat, rid: r.id }); }
  const M = R.motion || R.presence, nobody = !V.ppl.some(w => w.rid === r.id);
  if (R.lightOn && M && !M.on && nobody && motionAge(M, V.now) > 1800) {
   /* 0.36.1: the room itself shows it – a yellow outline, the hint inside the room */
   const ga = 0.55 + 0.25 * Math.sin(t * 1.4);
   if (pr.iso) { /* 0.48: on the floor, just inside the walls, under them */
    const ol = r.outl.map(g => { const L0 = Math.hypot(g[2] - g[0], g[3] - g[1]) || 1, n0 = [-(g[3] - g[1]) / L0, (g[2] - g[0]) / L0], mx = (g[0] + g[2]) / 2, my = (g[1] + g[3]) / 2, sg = r.rects.some(q => inRe(mx + n0[0] * 0.2, my + n0[1] * 0.2, q)) ? 0.16 : -0.16; return line(at(g[0] + n0[0] * sg, g[1] + n0[1] * sg), at(g[2] + n0[0] * sg, g[3] + n0[1] * sg), `stroke="${c.alert}" stroke-width="2.2" stroke-opacity="${ga.toFixed(2)}" stroke-dasharray="7 5" stroke-linecap="round"`); }).join("");
    X.floorL += `<g clip-path="url(#${id}c${r.id})">${r.rects.map(q => `<polygon points="${pts(quad(P, q, 0))}" fill="${c.alert}" fill-opacity="${(ga * 0.16).toFixed(3)}"/>`).join("")}${ol}</g>`;
   }
   else r.outl.forEach(g => { h += line(at(g[0], g[1]), at(g[2], g[3]), `stroke="${c.alert}" stroke-width="3" stroke-opacity="${ga.toFixed(2)}" stroke-dasharray="7 5" stroke-linecap="round"`); });
   const p = at(b[0] + b[2] / 2, b[1] + b[3] * 0.72, up(0.9)), q4 = quad(P, b, 0), xs = q4.map(v => v[0]), ys = q4.map(v => v[1]);
   h += disc(p[0], p[1], 11, c.alert, "bulb"); lab(p, 11, tx("lightIdle"), c.alert, { left: right(p), within: [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)] });
   const le = R.lights.find(x => x.on); if (le) hit(p, 14, "ent", { eid: le.eid, rid: r.id });
  }
 });
 /* 0.37 (maintainer): visitors – a named visitor at home or unknown people – stand at the entrance they used (else the front door) */
 const vlist = (V.live && V.live.visitors) || [];
 vlist.forEach((v, i) => { const dm = F.marks.find(m => v.door && m.eid === v.door) || F.marks.find(m => m.front); if (!dm) return; const n = dm.n || [0, 1], off = 1.8 + i * 0.9, p = at(dm.x - n[0] * off, dm.y - n[1] * off, up(0.5)); h += disc(p[0], p[1], 13, c.people, "person"); lab(p, 13, v.name || tx("visitor"), c.people, { left: right(p) }); });
 if (!vlist.length && (VD.visit || (VD.ring && F.marks.some(m => m.front && VD.marks && VD.marks[m.id] && VD.marks[m.id].st !== "closed")))) { const fm = F.marks.find(m => m.front); if (fm) { const p = at(fm.x - fm.n[0] * 1.8, fm.y - fm.n[1] * 1.8, up(0.5)); h += disc(p[0], p[1], 13, c.people, "person"); lab(p, 13, tx("visitor"), c.people, { left: right(p) }); } }
 if (VD.air && VD.air.size) vis.forEach(r => { if (!VD.air.has(lc(r.area))) return; const b = r.big, p = at(b[0] + b[2] - 0.5, b[1] + 0.5, up(0.9)); h += disc(p[0], p[1], 11, c.alert, "alert"); lab(p, 11, tx("air"), c.alert, { left: right(p) }); hit(p, 14, "room", r); });
 if (VD.ring) F.marks.forEach(m => { if (!m.front) return; const sw = Math.sin(t * 9) * 18, p = at(m.x - m.n[0] * 0.8, m.y - m.n[1] * 0.8, up(1)); h += `<g transform="translate(${p[0].toFixed(1)},${p[1].toFixed(1)}) rotate(${sw.toFixed(1)})">${disc(0, 0, 13, c.people, "bell")}</g>`; lab(p, 13, tx("ring"), c.people, { left: right(p) }); });
 /* 0.28: LED strips; 0.37 (maintainer): a strip at the floor or on the wall goes behind the furniture – the furniture
    outlines (block from the floor to its top) cut it out */
 const FHD = { sideboard: 0.8, shelf: 1.9, cupboard: F.wh / 0.42, kitchen: 0.92, island: 0.92, table: 0.75, sofa: 0.8, sofa_corner: 0.8, bed: 0.5, wardrobe: 2, desk: 0.75, bath: 0.55, shower: 0.25, wc: 0.4, sink: 0.85, tv: 0.5, nightstand: 0.5, fireplace: 1.05, aquarium: 1.3 };
 const hull2 = pts0 => { const a = pts0.slice().sort((p1, p2) => p1[0] - p2[0] || p1[1] - p2[1]), cr = (o, p1, p2) => (p1[0] - o[0]) * (p2[1] - o[1]) - (p1[1] - o[1]) * (p2[0] - o[0]), lo = [], up2 = []; a.forEach(p1 => { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p1) <= 0) lo.pop(); lo.push(p1); }); a.slice().reverse().forEach(p1 => { while (up2.length >= 2 && cr(up2[up2.length - 2], up2[up2.length - 1], p1) <= 0) up2.pop(); up2.push(p1); }); return lo.slice(0, -1).concat(up2.slice(0, -1)); };
 const lowStrips = L.lights && F.strips.some(tq => tq.level === "floor" || tq.level === "wall");
 if (lowStrips) {
  const cut = F.furn.filter(u => FHD[u.kind]).map(u => `<polygon points="${pts(hull2(quad(P, u.r, 0).concat(pr.iso ? quad(P, u.r, FHD[u.kind] * 0.42) : [])))}" fill="#000"/>`).join("");
  const vb2 = vb;
  h += `<defs><mask id="${id}fm" maskUnits="userSpaceOnUse" x="${vb2[0] - 2000}" y="${vb2[1] - 2000}" width="${vb2[2] + 4000}" height="${vb2[3] + 4000}"><rect x="${vb2[0] - 2000}" y="${vb2[1] - 2000}" width="${vb2[2] + 4000}" height="${vb2[3] + 4000}" fill="#fff"/>${cut}</mask></defs>`;
 }
 /* 0.48: an LED strip lights a band along its line. Ceiling: the light falls down the wall. Wall: up and down.
    Floor: the floor in front of it, the foot of the wall behind it and the foot of the furniture near it. */
 const stripLight = (tq, col, b, gp2, rid, clip) => {
  const a = clamp((c.mode === "dark" ? .7 : .62) * (0.35 + 0.65 * b) * gp2, 0, .95), P2 = tq.pts, rr = rid && F.byId[rid] ? F.byId[rid].big : null, ctr = rr ? [rr[0] + rr[2] / 2, rr[1] + rr[3] / 2] : null; let o = "";
  for (let i = 0; i + 1 < P2.length; i++) {
   const A = P2[i], B = P2[i + 1], L0 = Math.hypot(B[0] - A[0], B[1] - A[1]); if (L0 < 0.05) continue;
   let n = [-(B[1] - A[1]) / L0, (B[0] - A[0]) / L0]; const mx = (A[0] + B[0]) / 2, my = (A[1] + B[1]) / 2;
   if (ctr && (ctr[0] - mx) * n[0] + (ctr[1] - my) * n[1] < 0) n = [-n[0], -n[1]];
   const gid = `${id}sl${tq.id.replace(/[^a-z0-9_]/g, "")}${i}`;
   if (pr.iso && tq.level !== "floor") {
    /* a curtain of light on the wall: from the strip down (ceiling) or both ways (wall) */
    const zs = (tq.level === "wall" ? 0.5 : Math.min(1.0, F.wh)), z0 = Math.max(0, zs - (tq.level === "wall" ? 0.28 : 0.5)), z1 = tq.level === "wall" ? zs + 0.28 : zs;
    o += `<defs>${tq.level === "wall" ? `<linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${col}" stop-opacity="0"/><stop offset=".5" stop-color="${col}" stop-opacity="${(a * .7).toFixed(3)}"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></linearGradient>` : lgDefs(gid, col, a * .75, 0, true)}</defs>`;
    o += `<polygon points="${pts([at(A[0], A[1], z1), at(B[0], B[1], z1), at(B[0], B[1], z0), at(A[0], A[1], z0)])}" fill="url(#${gid})"/>`;
    /* and a soft glow on the floor below (0.52: no straight band) */
    const ang = Math.atan2(B[1] - A[1], B[0] - A[0]) * 180 / Math.PI, sw = clamp(1.3 * gp2, 0.7, 2.2);
    o += softSVG(mx + n[0] * 0.2, my + n[1] * 0.2, L0 / 2 + sw * 0.6, sw, ang, col, [[0, a * (tq.level === "ceiling" ? .4 : .5)], [.45, a * .18], [1, 0]], gid + "f", rid);
    continue;
   }
   /* 0.52 (design LI): floor (and 2D) – no straight band: a soft glow along the strip that fades into the room */
   const ang = Math.atan2(B[1] - A[1], B[0] - A[0]) * 180 / Math.PI, sw = clamp(1.6 * gp2, 0.8, 2.6);
   o += softSVG(mx + n[0] * 0.25, my + n[1] * 0.25, L0 / 2 + sw * 0.75, sw, ang, col, [[0, a * .85], [.4, a * .45], [1, 0]], gid, rid);
   if (pr.iso && tq.level === "floor") {
    /* the foot of the wall behind the strip */
    const zt = 0.22; o += `<defs>${lgDefs(gid + "w", col, 0, a * .85, true)}</defs><polygon points="${pts([at(A[0] - n[0] * 0.06, A[1] - n[1] * 0.06, zt), at(B[0] - n[0] * 0.06, B[1] - n[1] * 0.06, zt), at(B[0] - n[0] * 0.06, B[1] - n[1] * 0.06, 0), at(A[0] - n[0] * 0.06, A[1] - n[1] * 0.06, 0)])}" fill="url(#${gid}w)"/>`;
   }
  }
  /* the foot of furniture near a floor strip: its faces toward the viewer get a glow at the bottom (drawn after the furniture mask) */
  X.sfx = ""; let o2 = "";
  if (pr.iso && tq.level === "floor") F.furn.forEach((u, ui) => {
   const fh = FHD[u.kind]; if (!fh) return; const q = u.r, cx = q[0] + q[2] / 2, cy = q[1] + q[3] / 2;
   const dmin = Math.min(...P2.slice(1).map((B, i) => segDist(cx, cy, [P2[i][0], P2[i][1], B[0], B[1]]))) - Math.min(q[2], q[3]) / 2; if (!(dmin < 1.2)) return;
   const k = clamp(1 - dmin / 1.2, 0.25, 1), zt = Math.min(fh * 0.42, 0.26), cs = corners(q), gid = `${id}sf${tq.id.replace(/[^a-z0-9_]/g, "")}${ui}`;
   o2 += `<defs>${lgDefs(gid, col, 0, a * .9 * k, true)}</defs>`;
   [[0, 1], [1, 2], [2, 3], [3, 0]].forEach(([u0, v0]) => { const A = cs[u0], B = cs[v0], m0 = at((A[0] + B[0]) / 2, (A[1] + B[1]) / 2, 0), cc = at(cx, cy, 0); if (m0[1] <= cc[1] + 1e-6) return;
    o2 += `<polygon points="${pts([at(A[0], A[1], zt), at(B[0], B[1], zt), at(B[0], B[1], 0), at(A[0], A[1], 0)])}" fill="url(#${gid})"/>`; });
  });
  X.sfx = o2; return o;
 };
 if (L.lights) F.strips.forEach(tq => {
  const low = lowStrips && (tq.level === "floor" || tq.level === "wall"), h00 = h.length;
  const S = V.D && V.D.lamps ? V.D.lamps[tq.id] : null, rid = F.lampRoom.get(tq.id); if (rid && !shown(rid)) return; if (X.lightsOn && !(S && S.on)) return;
  const zz = tq.level === "floor" ? 0.03 : tq.level === "wall" ? 0.5 : 1.0, ps = tq.pts.map(q => at(q[0], q[1], up(zz))), d = ps.map((q, i) => (i ? "L" : "M") + q[0].toFixed(1) + " " + q[1].toFixed(1)).join("");
  const on = !!(S && S.on), col = S && HEX_RE.test(S.col) ? S.col : "#ffbf66", b = S ? S.bri : 0;
  if (tq.spots) { const gid0 = id + "ts" + tq.id.replace(/[^a-z0-9_]/g, ""); tq.pts.forEach((q0, qi) => { const q = ps[qi]; if (on) h += spotSVG(q0[0], q0[1], col, b, clamp(tq.gp || 1, 0.1, 2), tq.gr || 1.2, gid0 + qi, rid); h += disc(q[0], q[1], 7, on ? (S && S.rgb ? col : "#f0a63a") : off, "spot", on ? "" : ` opacity=".8"`); }); /* 0.48: a row of spots – each a cone and a pool, the spot symbol */ hit(ps[0], 12, "ent", { eid: tq.id, rid }); return; }
  if (on) {
   /* 0.37 (maintainer): an LED strip like the real thing – light falls on the floor (or the wall) of the room, a soft bloom,
      a coloured glow and a bright core; it breathes a little */
   const gp2 = clamp(tq.gp || 1, 0.1, 2), br = 0.94 + 0.06 * Math.sin(t * 1.3 + tq.pts.length), wash = tq.pts.map(q => at(q[0], q[1], up(0.01))), dw = wash.map((q, i) => (i ? "L" : "M") + q[0].toFixed(1) + " " + q[1].toFixed(1)).join("");
   const clip = rid ? ` clip-path="url(#${id}c${rid})"` : "";
   void dw; h += stripLight(tq, col, b * br, gp2, rid, clip); /* 0.48: a band of light, gradients only */
   h += `<path d="${d}" fill="none" stroke="${col}" stroke-width="${(16 * ICS).toFixed(1)}" stroke-opacity="${((0.08 + 0.1 * b) * br).toFixed(2)}" stroke-linecap="round" stroke-linejoin="round"/>`;
   h += `<path d="${d}" fill="none" stroke="${col}" stroke-width="${(8 * ICS).toFixed(1)}" stroke-opacity="${((0.2 + 0.25 * b) * br).toFixed(2)}" stroke-linecap="round" stroke-linejoin="round"/>`;
  }
  h += `<path d="${d}" fill="none" stroke="${on ? col : off}" stroke-width="${((on ? 3.2 : 2.2) * ICS).toFixed(1)}" stroke-linecap="round" stroke-linejoin="round"${on ? "" : ` stroke-dasharray="${(5 * ICS).toFixed(1)} ${(4 * ICS).toFixed(1)}"`}/>`;
  if (on) h += `<path d="${d}" fill="none" stroke="#ffffff" stroke-opacity="${(0.45 + 0.4 * b).toFixed(2)}" stroke-width="${(1.2 * ICS).toFixed(1)}" stroke-linecap="round" stroke-linejoin="round"/>`;
  if (low) h = h.slice(0, h00) + `<g mask="url(#${id}fm)">` + h.slice(h00) + "</g>";
  if (X.sfx) { h += X.sfx; X.sfx = ""; } /* 0.48: the lit foot of the furniture is not cut by the mask */
  const mid = ps[Math.floor((ps.length - 1) / 2)]; hit(mid, 12, "ent", { eid: tq.id, rid });
 });
 h += protectSVG(c, pr, t, id, V);
 /* people */
 if (L.people) {
  let g0 = "";
  /* 0.36.4 (maintainer): people walk through the house – they never push room names or other labels away */
  const occN = X.occ ? X.occ.length : 0;
  V.ppl.forEach(w => {
   if (!inView(w.x, w.y) && !(w.rid && shown(w.rid))) return;
   const [hd, ps] = pplPin.get(w) || pin3(w.x, w.y, 0, true); /* 0.46: pin rule; 0.48: the stand is in the depth order */
   g0 += uRing(w, at, c) + ps; /* 0.50: the ring grows with the uncertainty (on the floor, under the pin) */
   const tr = w.trail || []; for (let i = 1; i < tr.length; i++) g0 += line(at(tr[i - 1][0], tr[i - 1][1]), at(tr[i][0], tr[i][1]), `stroke="${c.peoplec}" stroke-width="${(1 + i / 6).toFixed(1)}" stroke-linecap="round" opacity="${(i / tr.length * 0.4).toFixed(2)}"`);
   if (X.style === "aurora") g0 += cloudRings(hd, c, sq); /* 0.47.1: Signal – the radio cloud as contour lines */
   else if (st.glow && glowOn()) g0 += `<circle cx="${hd[0].toFixed(1)}" cy="${hd[1].toFixed(1)}" r="${(38 * ICS).toFixed(1)}" fill="url(#${id}halo)"/>`;
   const dg = w.dev === "watch" ? "watch" : w.dev === "tablet" ? "tablet" : "phone", lw = clamp(w.name.length * 6.8 + 16, 36, 140);
   g0 += disc(hd[0], hd[1], 17, c.peoplec, "person") + `<g transform="translate(${(hd[0] + 14 * ICS).toFixed(1)},${(hd[1] - 13 * ICS).toFixed(1)}) scale(${ICS.toFixed(2)})"><circle r="9" fill="${bg}" stroke="${c.peoplec}" stroke-width="1.5"/>${glyph(dg, 12, c.peoplec)}</g>`;
   g0 += `<g transform="translate(${hd[0].toFixed(1)},${(hd[1] + 31 * ICS).toFixed(1)}) scale(${ICS.toFixed(2)})"><rect x="${(-lw / 2).toFixed(1)}" y="-10" width="${lw.toFixed(1)}" height="19" rx="9.5" fill="${c.glass}" stroke="${c.glassline}"/><text x="0" y="3.5" font-family="${FONT}" font-size="11.5" font-weight="700" fill="${c.text}" text-anchor="middle">${esc(w.name)}</text></g>`;
   if (w.unsure) g0 += `<g class="uq" transform="translate(${(hd[0] - 14 * ICS).toFixed(1)},${(hd[1] - 13 * ICS).toFixed(1)}) scale(${ICS.toFixed(2)})"><circle r="8.5" fill="${bg}" stroke="${c.peoplec}" stroke-width="1.5"/><text y="4" font-family="${FONT}" font-size="11.5" font-weight="800" fill="${c.peoplec}" text-anchor="middle">?</text></g>`; /* 0.50: two rooms almost equal */
   hit(hd, 20, "person", w);
  });
  if (X.occ) X.occ.length = Math.min(X.occ.length, occN);
  if (g0) h += `<g${fade}>${g0}</g>`;
 }
 h += alarmSVG(c, pr, t, V);
 if (X.floorL && markF >= 0) { h = h.slice(0, markF) + X.floorL + h.slice(markF); if (mark1 >= markF) mark1 += X.floorL.length; } X.floorL = "";
 if (id === "m") {
  X.icoB = X.occ.slice(nSeed);
  /* names: placed again on every info refresh (twice a second), in between drawn from the cache, so they do not jump */
  if (X.pxk) {
   const key = [style, F.fi, X.rot, X.mapv, X.vis.map(v => v.toFixed(1)).join(","), c.mode, L.outdoor ? 1 : 0, X.walls, X.openCut ? 1 : 0, X.look || ""].join("|");
   let nm = X.nmC;
   if (X.nmDue || !nm || nm.key !== key) { const n0 = X.occ.length; nm = roomNames(c, pr, vis, V, L); nm.key = key; nm.boxes = X.occ.slice(n0); X.nmC = nm; }
   else nm.boxes.forEach(occAdd);
   nm.hits.forEach(h0 => { if (X.hits.length < 600) X.hits.push(h0); });
   h = pr.iso ? h.slice(0, mark1) + nm.g + nm.w + h.slice(mark1) : h.slice(0, mark0) + nm.g + h.slice(mark0, mark1) + nm.w + h.slice(mark1); /* 0.48: in 3D after walls and furniture – never cut */
  }
 }
 h += placeLabels();
 X.occ = null; X.labs = null;
 return h;
}

/* ================= room info: a small chip without the name, only when the room has something to show ================= */
/* vw = the current view (map units → pixels: (p - [vx, vy]) * k), keep = boxes in pixels that chips must leave free,
   X.icoB = icon boxes (map units) of the last drawn frame: chips do not cover icons.
   Returns the HTML and the chip boxes in pixels. Chips that leave the visible area are not shown. */
function chipsHTML(style, c, L, cw, ch, V, keep, vw) {
 L = lay(L); const F = X.F, pr = proj(style, L); if (!L.chips || !cw || !ch) return { html: "", boxes: [] };
 const k = vw.k, toPx = p => [(p[0] - vw.vx) * k, (p[1] - vw.vy) * k];
 const icons = (X.icoB || []).map(b => [(b[0] - vw.vx) * k, (b[1] - vw.vy) * k, b[2] * k, b[3] * k]);
 const vis = F.rooms.filter(r => !r.out || L.outdoor), placed = keep.map(b => b.slice()), nKeep = placed.length, out = [];
 const near = (b, q, g) => b[0] < q[0] + q[2] + g && b[0] + b[2] + g > q[0] && b[1] < q[1] + q[3] + g && b[1] + b[3] + g > q[1];
 const hitB = b => placed.some(q => near(b, q, 3)) || icons.some(q => near(b, q, 1));
 const small = cw < 560, alarms = V.D ? V.D.alarms.filter(a => a.fi === F.fi) : [];
 vis.slice().sort((a, b) => (a.out - b.out) || (F.area(a) - F.area(b))).forEach(r => {
  const q4 = quad(pr.P, r.big, 0).map(toPx), x0 = Math.min(...q4.map(p => p[0])), x1 = Math.max(...q4.map(p => p[0])), y0 = Math.min(...q4.map(p => p[1])), y1 = Math.max(...q4.map(p => p[1])), rw = x1 - x0, rh = y1 - y0;
  const R = RD(V, r.id), ppl = V.ppl.filter(w => w.rid === r.id), al = alarms.find(a => a.rid === r.id);
  const win = F.marks.filter(m => m.room === r.id && !m.front && m.k === "window" && V.D && V.D.marks[m.id] && V.D.marks[m.id].st !== "closed");
  const pm = R.media.find(m => m.playing);
  /* items: [html, text length] – the text length gives a width estimate before the browser measures */
  let it = [];
  if (al) it.push([`<span class="al">${icoSVG(ALG[al.type], "#fff")}${esc(tx(al.type))}</span>`, tx(al.type).length + 2]);
  if (L.people && ppl.length) it.push([`<span style="color:${c.people}">${icoSVG("person")}${ppl.length}</span>`, String(ppl.length).length]);
  /* 0.28: the chip is the one value plate of the room – temperature, humidity and power together */
  /* 0.35: temperature and kW stand under the room name, the light level under its lamp */
  if (L.climate && R.hum) it.push([`<span style="color:${c.sec}">${icoSVG("drop")}${Math.round(R.hum.v)} %</span>`, 4]);
  if (L.openings && win.length) it.push([`<span style="color:${c.open}">${icoSVG("window")}${win.length}</span>`, 1]);
  if (L.media && pm) it.push([`<span style="color:${c.motion}">${icoSVG(pm.kind === "tv" ? "tv" : "music")}${icoSVG("play")}</span>`, 1]);
  if (!it.length) return;
  if (small) it = it.slice(0, al ? 2 : 3);
  const w = 12 + it.reduce((a, x) => a + 17 + x[1] * 6.6, 0) + (it.length - 1) * 6, hh = 22;
  const top = q4.reduce((a, p) => p[1] < a[1] ? p : a), fy = top[1] + Math.min(rh * 0.25, 28); /* a little below the far corner, inside the room */
  const cand = pr.iso ? [[top[0] - w / 2, fy], [top[0] - w / 2, fy + hh + 4]]
   : [[x0 + 6, y0 + 6], [x1 - w - 6, y0 + 6], [x0 + 6, y1 - hh - 6], [x1 - w - 6, y1 - hh - 6]];
  const pick = cand.find(p => (pr.iso || (w <= rw - 8 && hh <= rh - 8)) && !hitB([p[0], p[1], w, hh]) && p[0] >= 4 && p[1] >= 4 && p[0] + w <= cw - 4 && p[1] + hh <= ch - 4);
  if (!pick) return;
  placed.push([pick[0], pick[1], w, hh]);
  out.push(`<div class="rchip${r.out ? " out" : ""}${al ? " alert" : ""}" style="left:${pick[0].toFixed(0)}px;top:${pick[1].toFixed(0)}px">${it.map(x => x[0]).join("")}</div>`);
 });
 return { html: out.join(""), boxes: placed.slice(nKeep) };
}

/* ================= floor rail and floor previews ================= */
/* 0.47: floor switch – the other floors as small previews on the left: higher floors at the top, lower floors at the
   bottom, the nearest floor next to the middle. Floors with only outside areas count as level -0.5. (same rule as the app) */
function floorLevel(f) { return f.outOnly ? -0.5 : (typeof f.level === "number" ? f.level : 0); }
function floorSwitchOrder(floors, cur) {
 const lc0 = floorLevel(cur), rest = floors.filter(f => f !== cur).sort((a, b) => floorLevel(b) - floorLevel(a) || a.fi - b.fi);
 return { up: rest.filter(f => floorLevel(f) > lc0), down: rest.filter(f => floorLevel(f) <= lc0) };
}
/* arrow up / down: the next floor above or below the current one (null at the top or bottom) */
function floorStep(floors, cur, dir) { const o = floorSwitchOrder(floors, cur); return dir > 0 ? (o.up.length ? o.up[o.up.length - 1] : null) : (o.down.length ? o.down[0] : null); }
/* 0.48: a floor map point – plan (2D) or the same angle as the 3D model */
const miniPt = (f, x, y, iso) => { const p = trn(f, x, y), q = X.rot ? [-p[1], p[0]] : p; return iso ? [(q[0] - q[1]) * 0.866, (q[0] + q[1]) * 0.5] : q; };
function frameOf(fs, pad, iso) {
 const pp = []; fs.forEach(f => f.rooms.forEach(r => r.rects.forEach(q => corners(q).forEach(cp => pp.push(miniPt(f, cp[0], cp[1], iso))))));
 if (!pp.length) return [0, 0, 10, 10];
 const x0 = Math.min(...pp.map(p => p[0])), y0 = Math.min(...pp.map(p => p[1])), x1 = Math.max(...pp.map(p => p[0])), y1 = Math.max(...pp.map(p => p[1]));
 return [x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad + (iso ? 0.6 : 0)];
}
/* 0.50: uncertainty of a person as a dashed ring on the floor (radius = error in metres, people colour) */
function uRing(w, at, c) {
 if (!(w.err > 0)) return "";
 let pts = "";
 for (let i = 0; i < 28; i++) { const a = (i / 28) * Math.PI * 2, q = at(w.x + Math.cos(a) * w.err, w.y + Math.sin(a) * w.err, 0); pts += `${q[0].toFixed(1)},${q[1].toFixed(1)} `; }
 return `<polygon class="uring" points="${pts.trim()}" fill="${c.peoplec}" fill-opacity="${c.mode === "dark" ? .1 : .08}" stroke="${c.peoplec}" stroke-width="1.4" stroke-dasharray="4 3" stroke-opacity=".75"${c.mode === "dark" ? ` style="filter:drop-shadow(0 0 3px ${c.peoplec})"` : ""}/>`;
}

function miniFloor(f, fr, cur, c, ghostF, ppl, iso) {
 const sw = fr[2] / 110, D = X.D, th = iso ? 0.45 : 0; let h = "";
 const poly = (g, q, dy) => pts(corners(q).map(cp => { const p = miniPt(g, cp[0], cp[1], iso); return [p[0], p[1] + (dy || 0)]; }));
 if (ghostF) ghostF.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${poly(ghostF, q)}" fill="none" stroke="${c.sec}" stroke-width="${sw.toFixed(3)}" stroke-dasharray="${(sw * 3).toFixed(3)} ${(sw * 3).toFixed(3)}"/>`; }));
 f.rooms.filter(r => r.out).forEach(r => r.rects.forEach(q => { h += `<polygon points="${poly(f, q)}" fill="${c.calm}" fill-opacity=".12" stroke="${c.calm}" stroke-opacity=".5" stroke-width="${sw.toFixed(3)}" stroke-dasharray="${(sw * 3).toFixed(3)} ${(sw * 2).toFixed(3)}"/>`; }));
 /* 3D: a slab under the floor gives the model its thickness */
 if (th) f.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${poly(f, q, th)}" fill="${mixHex(c.calm, "#000000", .35)}" fill-opacity=".55"/>`; }));
 f.inside.forEach(r => r.rects.forEach(q => { h += `<polygon points="${poly(f, q)}" fill="${cur ? c.radio : c.calm}" fill-opacity="${cur ? .3 : .22}" stroke="${cur ? c.radio : c.calm}" stroke-width="${(sw * 1.3).toFixed(3)}"/>`; }));
 f.marks.forEach(m => { const ms = D && D.marks[m.id]; if (!ms || ms.st === "closed") return; const q = miniPt(f, m.x, m.y, iso); h += `<circle cx="${q[0].toFixed(2)}" cy="${q[1].toFixed(2)}" r="${(fr[2] / 26).toFixed(2)}" fill="${c.open}"/>`; });
 (ppl || []).forEach(w => { const q = miniPt(f, w.x, w.y, iso); h += `<circle cx="${q[0].toFixed(2)}" cy="${q[1].toFixed(2)}" r="${(fr[2] / 30).toFixed(2)}" fill="${c.people}"/>`; });
 return h;
}

/* ================= CSS ================= */
const CSS = `
:host{display:block;--display:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--body:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
:host(:fullscreen){background:#000;overflow:auto}
:host(:fullscreen) .fcard{min-height:100vh;border-radius:0;border:0}
:host(:fullscreen) .mapbox{height:calc(100vh - 96px)!important}
button{font:600 14px/1 var(--body);min-height:44px;padding:0 16px;border-radius:22px;border:1px solid var(--c-line);background:var(--c-chip);color:var(--c-text);cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px;-webkit-tap-highlight-color:transparent}
button:focus-visible,input:focus-visible{outline:3px solid var(--c-cyan);outline-offset:2px}
.fcard{position:relative;width:100%;border-radius:var(--ha-card-border-radius,22px);overflow:hidden;background:var(--c-card,#0b0d17);color:var(--c-text,#eef1ff);border:1px solid var(--c-line,rgba(255,255,255,.09));font:400 14px/1.4 var(--body);max-width:100%}
.fhead{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:14px 14px 6px 18px;min-width:0}
.fhead h3{font:600 19px/1.1 var(--display);margin:0 6px 0 0;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%}
.chip{display:inline-flex;align-items:center;gap:6px;height:30px;padding:0 11px;border-radius:15px;font:600 12.5px/1 var(--body);background:var(--c-chip);border:1px solid var(--c-line);color:var(--c-text);white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.chip svg{width:15px;height:15px;flex:0 0 auto}
.chip[hidden]{display:none}
.chip.alarmc{background:var(--c-red);color:#fff;border-color:var(--c-red);animation:glowp 1s ease-in-out infinite}
.chip.prot1{color:var(--c-violet);border-color:var(--c-violet)}
.chip.prot2{background:var(--c-red);color:#fff;border-color:var(--c-red)}
.chip.stale{color:var(--c-orange);border-color:var(--c-orange)}
.fhead .sp{flex:1 1 auto}
.ibtn{width:44px;height:44px;min-height:44px;padding:0;border-radius:14px;background:var(--c-chip);border:1px solid var(--c-line);color:var(--c-text);flex:0 0 auto}
.ibtn svg{width:20px;height:20px}
.ftabs{display:flex;gap:4px;padding:3px;border-radius:13px;background:var(--c-chip);border:1px solid var(--c-line);flex-wrap:wrap}
.ftabs[hidden]{display:none}
.ftabs button{min-height:32px;height:32px;padding:0 11px;border:0;border-radius:10px;background:transparent;color:var(--c-sec);font-size:13px}
.ftabs button[aria-pressed="true"]{background:var(--c-card);color:var(--c-text);box-shadow:0 2px 6px rgba(0,0,0,.15)}
.msg{margin:6px 14px 16px;padding:22px 18px;border-radius:16px;background:var(--c-chip);border:1px solid var(--c-line);display:flex;flex-direction:column;gap:6px}
.msg[hidden]{display:none}
.msg b{font:600 16px/1.3 var(--display)}.msg span{color:var(--c-sec);font-size:13.5px}
.mapbox{position:relative;margin:4px 10px 12px;border-radius:16px;overflow:hidden;background:var(--c-ground);height:320px}
.mapbox[hidden]{display:none}
.mapbox svg.map{display:block;width:100%;height:100%;touch-action:pan-x pan-y;-webkit-user-select:none;user-select:none}
.mapbox svg.map line,.mapbox svg.map polyline,.mapbox svg.map polygon,.mapbox svg.map path,.mapbox svg.map ellipse,.mapbox svg.map rect{vector-effect:non-scaling-stroke}
.mapbox svg.map.zoomed{touch-action:none;cursor:grab}
.mapbox svg.map.zoomed.drag{cursor:grabbing}
.zbar{position:absolute;left:8px;bottom:8px;z-index:4;display:flex;gap:4px;padding:3px;border-radius:15px;background:var(--c-glass);border:1px solid var(--c-glassline);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
.zbar button{width:44px;min-width:44px;height:44px;min-height:44px;padding:0;border-radius:12px;border:0;background:transparent;color:var(--c-text);font:700 20px/1 var(--body)}
.zbar button.zfit{width:auto;min-width:64px;padding:0 8px;font:700 12.5px/1 var(--mono);font-variant-numeric:tabular-nums}
.zbar button:disabled{opacity:.35;cursor:default}
.zbar button:focus-visible{outline-offset:-3px}
.over{position:absolute;inset:0;pointer-events:none;overflow:hidden}
.rchip{position:absolute;display:flex;align-items:center;gap:6px;height:22px;padding:0 7px;border-radius:11px;background:var(--c-glass);border:1px solid var(--c-glassline);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);color:var(--c-sec);font:700 11px/1 var(--body);font-variant-numeric:tabular-nums;white-space:nowrap}
.rchip span{display:inline-flex;align-items:center;gap:2px}
.rchip svg{width:13px;height:13px;flex:0 0 auto}
.rchip .al{color:#fff;background:var(--c-red);border-radius:8px;padding:1px 5px 1px 3px;margin-left:-4px}
.rchip.out{border-style:dashed}
.rchip.alert{border-color:var(--c-red);box-shadow:0 0 0 2px var(--c-red),0 0 18px var(--c-red)}
.fcard[data-size="s"] .fhead .chip.opt{display:none}
.fcard[data-size="xs"] .fhead .chip.opt{display:none}
.fcard[data-size="xs"] .fhead h3{font-size:16px}
.fcard[data-size="xs"] .fhead{padding:10px 10px 4px 14px;gap:6px}
.fcard[data-size="xs"] .mapbox{margin:4px 6px 8px}
.rail{position:absolute;top:8px;left:8px;display:flex;flex-direction:column;gap:6px;z-index:3}.fbadge{position:absolute;top:8px;right:8px;z-index:3;min-width:34px;padding:4px 10px;border-radius:12px;font-weight:700;font-size:15px;text-align:center;background:var(--c-glass);border:1px solid var(--c-glassline);color:var(--c-text);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);pointer-events:none}.fbadge[hidden]{display:none}
.rail[hidden]{display:none}
.rail button{min-height:0;height:auto;width:138px;padding:4px 4px 5px;border-radius:12px;flex-direction:column;gap:3px;background:var(--c-glass);border:1px solid var(--c-glassline);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);color:var(--c-text);font:700 11px/1.1 var(--body)}
.rail button[aria-pressed="true"]{border:2px solid var(--c-cyan);box-shadow:0 0 14px var(--c-cyan)}
.rail svg{width:100%;height:auto;display:block;max-height:105px}
.rail .rb{display:flex;gap:4px;justify-content:center;align-items:center;flex-wrap:wrap;max-width:100%;overflow:hidden}
.rail .rb em{font-style:normal;padding:1px 5px;border-radius:6px;font-size:10px}
.fcard[data-size="xs"] .rail button{width:46px;padding:4px 2px}.fcard[data-size="xs"] .rail svg{display:none}.fcard[data-size="xs"] .fbadge{font-size:13px;padding:3px 8px}
.fcard[data-size="xs"] .rail .rb em{display:none}
.pop{position:absolute;z-index:5;min-width:160px;max-width:min(260px,calc(100% - 16px));padding:10px 12px 11px;border-radius:14px;background:var(--c-pop);color:var(--c-text);border:1px solid var(--c-line);box-shadow:0 14px 40px rgba(0,0,0,.35);display:flex;flex-direction:column;gap:3px;font:500 13px/1.35 var(--body)}
.pop[hidden]{display:none}
.pop b{font:600 14.5px/1.25 var(--display);padding-right:30px;overflow-wrap:anywhere}
.pop small{color:var(--c-sec);font-size:12px;overflow-wrap:anywhere}
.pop .px{position:absolute;top:4px;right:4px;width:32px;height:32px;min-height:32px;border-radius:10px;padding:0;background:transparent;border:0;color:var(--c-sec)}
.pop .px svg{width:16px;height:16px}
.pop .tg{display:inline-flex;align-items:center;gap:6px;margin-top:6px;min-height:36px;padding:0 12px;border-radius:10px;border:1px solid var(--c-yellow,#ffd23f);background:transparent;color:inherit;font:600 13px/1 var(--display);cursor:pointer}
.pop .tg svg{width:16px;height:16px}
.pop .tg[aria-pressed="true"]{background:color-mix(in srgb,#ffd23f 22%,transparent)}
.sheet{position:absolute;top:10px;right:10px;bottom:10px;width:min(400px,calc(100% - 20px));z-index:6;background:var(--c-pop);color:var(--c-text);border:1px solid var(--c-line);border-radius:20px;display:flex;flex-direction:column;box-shadow:0 24px 60px rgba(0,0,0,.4);overflow:hidden}
.sheet[hidden]{display:none}
.fcard[data-size="s"] .sheet,.fcard[data-size="xs"] .sheet{top:auto;left:0;right:0;bottom:0;width:100%;max-height:100%;border-radius:20px 20px 0 0}
.fcard.sheetopen{min-height:620px}
.shead{display:flex;align-items:center;gap:10px;padding:14px 12px 8px 18px}
.shead h4{margin:0;flex:1 1 auto;font:600 17px/1.2 var(--display)}
.stabs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px;margin:0 14px;padding:4px;border-radius:14px;background:var(--c-chip)}
.stabs button{min-height:40px;border:0;border-radius:11px;background:transparent;color:var(--c-sec);font-size:14px;padding:0 6px}
.stabs button[aria-selected="true"]{background:var(--c-card);color:var(--c-text);box-shadow:0 2px 8px rgba(0,0,0,.15)}
.sbody{flex:1 1 auto;min-height:0;overflow-y:auto;overflow-x:hidden;padding:14px;display:flex;flex-direction:column;gap:14px;overscroll-behavior:contain}
.sbody>*{flex:0 0 auto}
.sbody[hidden]{display:none}
.sbody h5{margin:4px 2px 0;font:700 11px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--c-sec)}
.scards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.sgrp{display:flex;flex-direction:column;gap:8px}.sgrp[hidden]{display:none}
.note.lead{color:var(--c-text)}
.scard{min-height:0;height:auto;padding:0;border-radius:14px;flex-direction:column;align-items:stretch;overflow:hidden;background:var(--c-card);border:1.5px solid var(--c-line);color:var(--c-text);text-align:left;position:relative}
.scard svg.prev{display:block;width:100%;aspect-ratio:16/10;height:auto}
.scard span{padding:8px 10px 9px;display:flex;flex-direction:column;gap:2px;font:600 13.5px/1.2 var(--display)}
.scard small{font:400 11.5px/1.3 var(--body);color:var(--c-sec)}
.scard[aria-pressed="true"]{border:2px solid var(--c-cyan)}
.scard .ck{position:absolute;top:8px;right:8px;width:24px;height:24px;border-radius:50%;background:var(--c-cyan);display:none;align-items:center;justify-content:center}
.scard[aria-pressed="true"] .ck{display:flex}
.mseg{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;padding:4px;border-radius:14px;background:var(--c-chip)}
.mseg.two{grid-template-columns:repeat(2,minmax(0,1fr))}
.mseg.three{grid-template-columns:repeat(3,minmax(0,1fr))}
.vseg{display:flex;gap:2px;padding:3px;border-radius:14px;background:var(--c-chip);border:1px solid var(--c-line);flex:0 0 auto}
.vseg button{min-height:38px;height:38px;min-width:44px;padding:0 10px;border:0;border-radius:11px;background:transparent;color:var(--c-sec);font-size:13px}
.vseg button[aria-pressed="true"]{background:var(--c-card);color:var(--c-text);box-shadow:0 2px 6px rgba(0,0,0,.15)}
.mseg button{min-height:40px;border:0;border-radius:11px;background:transparent;color:var(--c-sec);font-size:13.5px;padding:0 6px}
.mseg button svg{width:16px;height:16px}
.mseg button[aria-pressed="true"]{background:var(--c-card);color:var(--c-text);box-shadow:0 2px 8px rgba(0,0,0,.15)}
.lgroup{display:flex;flex-direction:column;flex:0 0 auto;border-radius:14px;background:var(--c-chip);border:1px solid var(--c-line)}
.lrow{display:flex;flex:0 0 auto;align-items:center;gap:12px;min-height:54px;padding:8px 12px;border-top:1px solid var(--c-line);cursor:pointer;border-radius:0}
.lrow:first-child{border-top:0;border-radius:13px 13px 0 0}
.lrow:last-child{border-radius:0 0 13px 13px}
.lrow:only-child{border-radius:13px}
.lrow:has(:focus-visible){outline:3px solid var(--c-cyan);outline-offset:-3px}
.lrow .sw:focus-visible{outline:0}
.lrow .ic{width:32px;height:32px;border-radius:10px;display:flex;align-items:center;justify-content:center;flex:0 0 auto;background:var(--c-card);border:1px solid var(--c-line)}
.lrow .ic svg{width:18px;height:18px}
.lrow .tx{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:1px}
.lrow .tx b{font:600 14px/1.2 var(--body)}
.lrow .tx small{font:400 12px/1.3 var(--body);color:var(--c-sec)}
.lrow.sub{padding-left:30px;min-height:48px}
.lrow.sub .ic{width:24px;height:24px;border-radius:7px}
.lrow.sub .ic svg{width:15px;height:15px}
.lrow.sub.off{opacity:.45;cursor:default}
.sw{appearance:none;-webkit-appearance:none;width:46px;height:28px;border-radius:14px;background:var(--c-line);position:relative;flex:0 0 auto;cursor:pointer;transition:background .2s;margin:0}
.sw::after{content:"";position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.35);transition:left .2s}
.sw:checked{background:var(--c-cyan)}
.sw:checked::after{left:21px}
.sfoot{display:flex;gap:8px;padding:10px 14px 14px;border-top:1px solid var(--c-line)}
.sfoot button{flex:1 1 auto}
.sfoot button.primary{background:var(--c-cyan);color:#041018;border-color:var(--c-cyan)}
.note{font:500 12px/1.4 var(--body);color:var(--c-sec);padding:0 2px;margin:0}
.yaml{margin:0;padding:12px 14px;border-radius:12px;background:var(--c-chip);border:1px solid var(--c-line);font:500 12.5px/1.55 var(--mono);overflow-x:auto;white-space:pre;color:var(--c-text);user-select:text;-webkit-user-select:text}
.ybar{display:flex;align-items:center;justify-content:space-between;gap:8px}
.ybar button{min-height:36px;padding:0 14px;font-size:13px}
@keyframes glowp{0%,100%{opacity:.55}50%{opacity:1}}
@media (prefers-reduced-motion:reduce){.chip.alarmc{animation:none}.sw,.sw::after{transition:none}}
`;

/* ================= the card ================= */
class BifrostFloorCard extends HTMLElement {
 constructor() {
  super();
  this.attachShadow({ mode: "open" });
  this._yaml = { style: "aurora" };
  this._ov = null;
  this._k = { lang: "en", floors: [], F: null, mapv: 0, pc: {}, rot: 0, style: "aurora", color: "auto", layers: {}, C: null, D: null, wa: {}, lb: {}, lastSt: {}, pp: new Map(), live: null, roomEnts: {}, eidInfo: {}, protEid: null, hits: [], small: true, occ: null, labs: null, seed: null, vis: null };
  this._status = "wait";
  this._built = false;
  this._sheetTab = "look";
  this._zs = null; this._vw = null; this._moved = 0;
  this._lastChip = 0; this._lastRail = ""; this._lastTicks = 0; this._lastPrev = 0;
  this._reduced = !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  this._onVis = () => { if (!document.hidden) this._startLoop(); };
  this._onKey = e => { if (e.key === "Escape") { if (this.$ && !this.$("#sheet").hidden) this._openSheet(false); else this._closePop(); } };
 }
 static getStubConfig() { return { style: "standard", view: "3d" }; }
 getCardSize() { return 8; }
 getGridOptions() { return { columns: 12, min_columns: 6, min_rows: 4 }; }
 getLayoutOptions() { return { grid_columns: 4, grid_min_columns: 2, grid_min_rows: 4 }; }

 /* ---------- config ---------- */
 setConfig(config) {
  const p = X; X = this._k;
  try {
   const fail = (k, v) => { throw new Error(tx(k, v)); };
   if (!config || typeof config !== "object" || Array.isArray(config)) fail("errConfig");
   const c = {};
   if (config.floor != null) { if (typeof config.floor !== "string") fail("errType", { k: "floor" }); c.floor = config.floor.slice(0, 60); }
   if (config.style != null) { if (typeof config.style !== "string" || !styleOf(config.style)) fail("errStyle", { v: String(config.style).slice(0, 30) }); c.style = styleOf(config.style); } /* 0.48: none = the map style of the app; old names = Standard */
   if (config.view != null) { if (!VIEWS.includes(config.view)) fail("errView"); c.view = config.view; } /* 0.48: 3d (default) or 2d */
   if (config.openings != null) { if (!OPENINGS.includes(config.openings)) fail("errOpenings"); c.openings = config.openings; } /* 0.48: doors and windows cut or shown */
   if (config.language != null) { if (!["auto", "de", "en"].includes(config.language)) fail("errLang"); c.language = config.language; } /* 0.48 */
   if (config.shadow != null) { if (!own(SHADOW_K, config.shadow)) fail("errShadow"); c.shadow = config.shadow; } /* 0.45 */
   if (config.glow != null) { if (typeof config.glow !== "boolean") fail("errGlow"); c.glow = config.glow; }
   if (config.stand != null) { if (typeof config.stand !== "boolean") fail("errStand"); c.stand = config.stand; } /* 0.46 */
   if (config.walls != null) { if (!WALL_MODES.includes(config.walls)) fail("errWalls"); c.walls = config.walls; } /* 0.46 */
   if (config.color != null) { if (!["auto", "light", "dark", "daytime"].includes(config.color)) fail("errColor"); c.color = config.color; } else c.color = "auto";
   if (config.icon_style != null) { if (!ICON_STYLES.includes(config.icon_style)) fail("errIcon"); c.icon_style = config.icon_style; } /* 0.44 */
   if (config.rotate != null) { if (config.rotate !== 0 && config.rotate !== 90) fail("errRotate"); c.rotate = config.rotate; } else c.rotate = 0;
   if (config.lights != null) { if (!["all", "on_only"].includes(config.lights)) fail("errLights"); c.lights = config.lights; } else c.lights = "all";
   if (config.hide != null) { if (!Array.isArray(config.hide) || config.hide.some(h => typeof h !== "string")) fail("errType", { k: "hide" }); c.hide = config.hide.filter(h => LAYKEYS.includes(h)); } else c.hide = DEF_HIDE.slice();
   if (config.protection != null) { if (!validEid(config.protection)) fail("errEntity"); c.protection = config.protection; }
   if (config.title != null) { if (typeof config.title !== "string") fail("errType", { k: "title" }); c.title = config.title.slice(0, 80); }
   if (config.zoom != null) { if (typeof config.zoom !== "number" || !Number.isFinite(config.zoom) || config.zoom < 1 || config.zoom > 6) fail("errZoom"); c.zoom = config.zoom; }
   if (config.id != null) { if (typeof config.id !== "string" && !(typeof config.id === "number" && Number.isFinite(config.id))) fail("errType", { k: "id" }); c.id = String(config.id).slice(0, 60); }
   this._yaml = c;
  } finally { X = p; }
  this._loadOv();
  this._applyCfg();
  this._zs = null;
  if (this._built) this._render();
 }
 /* 0.36.6: one view for every floor (style, colours, turn, layers) – before, each floor kept its own and one could stay flat */
 _storeKey() { return "bifrost.card.view"; }
 _oldKey() { const f = this._yaml.floor || this._defFloorName || ""; return f ? "bifrost.card." + f : null; }
 _loadOv() {
  this._ov = null; const key = this._storeKey(); if (!key) return;
  try {
   let raw = localStorage.getItem(key); const old = this._oldKey();
   if (!raw && old) { raw = localStorage.getItem(old); if (raw) localStorage.setItem(key, raw); } /* take over the old per-floor view once */
   if (old) localStorage.removeItem(old);
   const o = JSON.parse(raw || "null"); if (!o || typeof o !== "object") return;
   const ov = {};
   if (styleOf(o.style)) ov.style = styleOf(o.style); /* 0.48: an old saved style opens as Standard */
   if (VIEWS.includes(o.view)) ov.view = o.view;
   if (OPENINGS.includes(o.openings)) ov.openings = o.openings;
   if (own(SHADOW_K, o.shadow)) ov.shadow = o.shadow; /* 0.45 */
   if (typeof o.glow === "boolean") ov.glow = o.glow;
   if (typeof o.stand === "boolean") ov.stand = o.stand; /* 0.46 */
   if (WALL_MODES.includes(o.walls)) ov.walls = o.walls;
   if (ICON_STYLES.includes(o.icon_style)) ov.icon_style = o.icon_style; /* 0.48 */
   if (["auto", "light", "dark", "daytime"].includes(o.color)) ov.color = o.color;
   if (o.rotate === 0 || o.rotate === 90) ov.rotate = o.rotate;
   if (o.lights === "all" || o.lights === "on_only") ov.lights = o.lights;
   if (Array.isArray(o.hide)) ov.hide = o.hide.filter(h => typeof h === "string" && LAYKEYS.includes(h));
   this._ov = ov;
  } catch (e) { this._ov = null; }
 }
 _saveOv() { const key = this._storeKey(); if (!key) return; try { if (this._ov) localStorage.setItem(key, JSON.stringify(this._ov)); else localStorage.removeItem(key); } catch (e) { /* storage blocked */ } }
 _eff() { return Object.assign({}, this._yaml, this._ov || {}); }
 _applyCfg() {
  const e = this._eff(), k = this._k, oldRot = k.rot;
  const sn = e.style || styleOf(this._map && this._map.colors && this._map.colors.map_style) || "standard", st0 = k.style;
  k.sname = sn; k.view = e.view === "2d" ? "2d" : "3d"; /* 0.48: 3D unless the owner picks 2D */
  k.style = k.view === "2d" ? "aurora" : "iso"; if (st0 !== k.style) k.pc = {};
  k.look = LOOKS[sn] ? sn : null; k.stand = e.stand !== false; k.walls = WALL_MODES.includes(e.walls) ? e.walls : "half"; /* 0.46 */
  k.openCut = e.openings !== "shown"; /* 0.48: doors and windows are cut into the wall (default) or shown in it */
  k.shadowOv = own(SHADOW_K, e.shadow) ? e.shadow : null; k.glowOff = e.glow === false; k.color = e.color || "auto"; k.rot = e.rotate === 90 ? 90 : 0; k.lightsOn = e.lights === "on_only"; k.iconYaml = ICON_STYLES.includes(e.icon_style) ? e.icon_style : "auto"; /* 0.44 */
  k.layers = {}; LAYKEYS.forEach(l => { k.layers[l] = !(e.hide || []).includes(l); });
  if (oldRot !== k.rot) k.pc = {};
  const pe = this._yaml.protection || (this._map && this._map.protection) || null;
  if (pe !== k.protEid) { k.protEid = pe; this._tracked = null; }
 }
 _setOv(patch) {
  const e = this._eff(), ov = Object.assign({}, this._ov || {}, patch);
  /* only keep what differs from the YAML */
  for (const n of ["style", "view", "openings", "icon_style", "color", "rotate", "lights", "shadow", "glow", "stand", "walls"]) if (ov[n] === this._yaml[n]) delete ov[n];
  if (ov.shadow === null) delete ov.shadow;
  if (ov.hide && JSON.stringify(ov.hide.slice().sort()) === JSON.stringify((this._yaml.hide || []).slice().sort())) delete ov.hide;
  this._ov = Object.keys(ov).length ? ov : null; void e;
  this._saveOv(); this._applyCfg(); this._full(); this._syncSheet();
 }

 /* ---------- hass ---------- */
 set hass(hass) {
  const old = this._hass; this._hass = hass;
  if (!hass) return;
  const lang = this._lang();
  if (lang !== this._k.lang || !this._built) { this._k.lang = lang; this._build(); }
  if (!old || old.connection !== hass.connection) { if (this.isConnected) this._subscribe(); }
  const dark = !!(hass.themes && hass.themes.darkMode);
  let regChanged = !old || old.entities !== hass.entities || old.devices !== hass.devices || old.areas !== hass.areas;
  if (regChanged && this._map) { this._indexRooms(); }
  const changed = this._statesChanged();
  if (changed) this._derive();
  if (this._lastDark !== dark) { this._lastDark = dark; if (this._k.color === "auto") this._full(); }
  else if (this._k.color === "daytime" && this._lastMode !== this._mode()) { this._lastMode = this._mode(); this._full(); }
  else if (changed && (this._reduced || !this._raf)) this._frame(true);
 }
 get hass() { return this._hass; }
 /* 0.48: one language for the whole card – YAML language, else the language of the Bifrost app, else Home Assistant */
 _lang() {
  const y = this._yaml.language, m = this._map && this._map.lang, h = this._hass;
  if (y === "de" || y === "en") return y;
  if (m === "de" || m === "en") return m;
  return h && typeof h.language === "string" && lc(h.language).startsWith("de") ? "de" : "en";
 }

 connectedCallback() {
  if (!this._built && this._hass) this._build();
  if (this._hass) this._subscribe();
  document.addEventListener("visibilitychange", this._onVis);
  document.addEventListener("keydown", this._onKey);
  if (this._ro && this.$) this._ro.observe(this.$("#card"));
  if (this._io && this.$) this._io.observe(this.$("#card"));
  this._idx = this._cardIndex(); this._zs = null;
  this._startLoop();
 }
 disconnectedCallback() {
  this._stopLoop();
  this._unsubscribe();
  document.removeEventListener("visibilitychange", this._onVis);
  document.removeEventListener("keydown", this._onKey);
  if (this._retryT) { clearTimeout(this._retryT); this._retryT = null; }
  if (this._ro) this._ro.disconnect();
  if (this._io) { this._io.disconnect(); this._io = null; this._inView = undefined; }
  this._flushZoom();
 }

 /* ---------- bridge subscription ---------- */
 _subscribe() {
  const conn = this._hass && this._hass.connection;
  if (!conn || typeof conn.subscribeMessage !== "function") return;
  if (this._conn === conn && this._unsubP) return;
  this._unsubscribe();
  this._conn = conn;
  let p;
  try { p = conn.subscribeMessage(msg => { try { this._onMsg(msg); } catch (e) { console.error("bifrost-floor-card", e); } }, { type: "bifrost_bridge/card_subscribe" }); }
  catch (e) { this._subFail(e); return; }
  this._unsubP = p;
  Promise.resolve(p).catch(err => { if (this._unsubP !== p) return; this._unsubP = null; this._subFail(err); });
  if (!this._readyL && typeof conn.addEventListener === "function") { this._readyL = () => { if (!this._unsubP && this.isConnected) { this._conn = null; this._subscribe(); } }; try { conn.addEventListener("ready", this._readyL); } catch (e) { this._readyL = null; } }
 }
 _subFail(err) {
  if (err && err.code === "unknown_command") this._status = "missing";
  else { this._status = this._map ? "ok" : "failed"; if (!this._retryT) this._retryT = setTimeout(() => { this._retryT = null; this._conn = null; if (this.isConnected) this._subscribe(); }, 30000); }
  this._render();
 }
 _unsubscribe() {
  const p = this._unsubP; this._unsubP = null;
  if (p) Promise.resolve(p).then(u => { try { if (typeof u === "function") u(); } catch (e) { /* gone */ } }).catch(() => { });
  if (this._conn && this._readyL) { try { this._conn.removeEventListener("ready", this._readyL); } catch (e) { /* ignore */ } }
  this._readyL = null; this._conn = null;
 }
 _onMsg(msg) {
  if (!msg || typeof msg !== "object") return;
  const before = this._status; let mapChanged = false;
  if (own(msg, "map")) { const m = cleanMap(msg.map); if (m || !this._map) { this._setMap(m); mapChanged = true; } }
  if (own(msg, "live")) { this._setLive(cleanLive(msg.live)); this._dirty = true; this._wake(); if (this._reduced) this._step(10); }
  this._status = this._map ? "ok" : "wait";
  if (mapChanged || before !== this._status) this._render();
  else if (this._reduced || !this._raf) this._frame(true);
 }
 _setMap(m) {
  this._map = m; const k = this._k;
  if (!m) { k.floors = []; k.F = null; return; }
  const p = X; X = k;
  try {
   const curName = k.F ? k.F.name : null;
   k.floors = m.floors.map(buildFloor); k.mapv++; k.pc = {}; k.colors = m.colors || null;
   if (m.lang && m.lang !== k.lang && this._hass && !this._yaml.language) { k.lang = m.lang; this._relang = true; } /* 0.48: the app language */
   /* 0.36.4: the owner's weather and outdoor light entities (Bifrost → House → Weather) */
   k.wcfg = {}; if (m.weather && typeof m.weather === "object") ["weather", "lux", "radiation", "pv", "rain", "hail", "wind", "temp"].forEach(n => { const e = validEid(m.weather[n]); if (e) k.wcfg[n] = e; });
   const def = k.floors.find(f => f.level === 0 && !f.outOnly && m.floors[f.fi].level === 0) || k.floors[0] || null;
   const hadDef = !!this._defFloorName; this._defFloorName = def ? def.name : null;
   const want = curName || this._yaml.floor;
   k.F = (want && k.floors.find(f => f.name === want)) || def;
   if (!hadDef && !this._yaml.floor) { this._loadOv(); }
   this._applyCfg();
  } finally { X = p; }
  this._indexRooms();
  this._derive();
  if (k.live) this._setLive(k.live);
  if (this._relang) { this._relang = false; if (this._built) this._build(); }
 }
 _setLive(live) {
  const k = this._k; k.live = live; if (!live) return;
  const seen = new Set(), per = {};
  live.people.forEach((p, i) => {
   let key = p.name; if (seen.has(key)) key += "#" + i; seen.add(key);
   let fl = k.floors.find(f => f.name === p.floor) || null, x = null, y = null, rid = null;
   if (fl && p.x != null && p.y != null) { x = p.x; y = p.y; rid = roomAtF(fl, x, y); }
   else if (p.area) {
    for (const f of (fl ? [fl] : k.floors)) {
     const r = f.rooms.find(r2 => lc(r2.area) === lc(p.area));
     if (r) { fl = f; rid = r.id; const n = (per[r.id] = (per[r.id] || 0) + 1) - 1, b = r.big; x = clamp(r.c[0] + ((n % 3) - 1) * 0.9, b[0] + 0.4, b[0] + b[2] - 0.4); y = clamp(r.c[1] + Math.floor(n / 3) * 0.9, b[1] + 0.4, b[1] + b[3] - 0.4); break; }
    }
    if (x == null) fl = null;
   } else if (p.x == null) fl = null;
   const o = k.pp.get(key) || { name: p.name, trail: [], x: null, y: null, tt: 0 };
   const fi = fl ? fl.fi : -1;
   o.dev = p.dev; o.place = p.place; o.tx = x; o.ty = y; o.err = p.err; o.unsure = p.unsure;
   if (o.x == null || o.fi !== fi || x == null) { o.x = x; o.y = y; o.trail = []; }
   o.fi = fi;
   o.rid = rid;
   k.pp.set(key, o);
  });
  for (const key of [...k.pp.keys()]) if (!seen.has(key)) k.pp.delete(key);
 }
 _indexRooms() {
  const h = this._hass, k = this._k; k.roomEnts = {}; k.eidInfo = {}; this._tracked = null;
  if (!h || !k.floors.length) return;
  const ents = h.entities || {}, devs = h.devices || {}, areas = h.areas || {}, byArea = new Map();
  for (const eid in ents) {
   const e = ents[eid]; if (!e || typeof e !== "object" || e.hidden || e.entity_category) continue;
   if (!/^(light|binary_sensor|cover|media_player|sensor|vacuum|lock)\./.test(eid)) continue;
   let a = e.area_id; if (!a && e.device_id && devs[e.device_id]) a = devs[e.device_id].area_id;
   if (!a) continue;
   let l = byArea.get(a); if (!l) { l = []; byArea.set(a, l); } if (l.length < 150) l.push(eid);
  }
  const areaId = name => { if (!name) return null; if (own(areas, name)) return name; const n = lc(name); for (const id in areas) { const a = areas[id]; if (a && lc(a.name) === n) return id; } return null; };
  k.floors.forEach(f => f.rooms.forEach(r => { const id = areaId(r.area), pk = r.pick || {}; const l = [pk.temp, pk.hum].concat(pk.vals || []).filter(Boolean).concat(id ? byArea.get(id) || [] : []).filter((e, i, a) => a.indexOf(e) === i); k.roomEnts[r.id] = l; /* 0.35.1: the owner's sensors first */ l.forEach(eid => { if (!k.eidInfo[eid]) k.eidInfo[eid] = { rid: r.id, fi: f.fi }; }); }));
  k.floors.forEach(f => f.marks.forEach(m => { if (m.eid) { const r = m.room && f.byId[m.room]; k.eidInfo[m.eid] = Object.assign({}, k.eidInfo[m.eid] || { fi: f.fi, rid: m.room }, { mark: m }); void r; } }));
 }
 _trackedList() {
  if (this._tracked) return this._tracked;
  const k = this._k, s = new Set();
  for (const rid in k.roomEnts) k.roomEnts[rid].forEach(e => s.add(e));
  k.floors.forEach(f => f.marks.forEach(m => { if (m.eid) s.add(m.eid); if (m.cov) s.add(m.cov); }));
  k.floors.forEach(f => { f.lamps.forEach(l => s.add(l.eid)); f.strips.forEach(t => s.add(t.id)); f.furn.forEach(u => { if (u.link) s.add(u.link); if (u.roof) s.add(u.roof); Object.values(u.sides || {}).forEach(e => s.add(e)); (u.vals || []).forEach(e => s.add(e)); if (u.heat) s.add(u.heat); if (u.cov) s.add(u.cov); }); });
  /* 0.29: the world around the house – sun, weather, doorbells and Bifrost's own status */
  const st0 = (this._hass && this._hass.states) || {};
  k.extraEnts = Object.keys(st0).filter(e => e.startsWith("weather.")).slice(0, 1).concat(Object.keys(st0).filter(e => /^(event|binary_sensor)\..*(klingel|doorbell)/.test(e)).slice(0, 6));
  k.waterEnts = Object.keys(st0).filter(e => /^sensor\..*(pool|jacuzzi|whirl|spa_|hot.?tub)/.test(e) && st0[e] && st0[e].attributes && st0[e].attributes.device_class === "temperature").slice(0, 4);
  ["sun.sun", "sensor.bifrost_home_status", "sensor.bifrost_fresh_air", "binary_sensor.bifrost_visit", "sensor.bifrost_alarm_recommendation", ...k.extraEnts, ...k.waterEnts, ...Object.values(k.wcfg || {})].forEach(e => s.add(e)); /* 0.36.4: weather entities */
  if (k.protEid) s.add(k.protEid);
  this._tracked = [...s]; this._trackRefs = null;
  return this._tracked;
 }
 _statesChanged() {
  const h = this._hass; if (!h || !this._map) return false;
  const list = this._trackedList(), st = h.states || {};
  let ch = !this._trackRefs || this._trackRefs.length !== list.length;
  if (!ch) for (let i = 0; i < list.length; i++) if (st[list[i]] !== this._trackRefs[i]) { ch = true; break; }
  if (ch) this._trackRefs = list.map(e => st[e]);
  return ch;
 }
 _derive() {
  const h = this._hass, k = this._k; if (!h || !k.floors.length) return;
  const st = h.states || {};
  k.D = deriveAll(k, eid => st[eid], Date.now()); this._dirty = true; this._wake();
  if (this._reduced) this._step(10);
 }
 /* ---------- views ---------- */
 _peopleOf(fi) {
  const k = this._k, F = k.floors[fi], out = [];
  for (const o of k.pp.values()) { if (o.fi !== fi || o.x == null) continue; out.push({ name: o.name, dev: o.dev, x: o.x, y: o.y, rid: (F && roomAtF(F, o.x, o.y)) || o.rid, trail: o.trail, moving: o.moving, fi, err: o.err, unsure: o.unsure }); }
  return out;
 }
 _stale() { const l = this._k.live; return !!(l && l.ts && Date.now() - l.ts > STALE_MS); }
 _liveView() {
  const k = this._k, t = this._reduced ? 0 : performance.now() / 1000;
  return { D: k.D, ppl: this._peopleOf(k.F.fi), ble: k.live ? k.live.ble : [], wa: k.wa, lb: k.lb, lastSt: k.lastSt, now: Date.now(), t, stale: this._stale() };
 }
 /* ---------- animation ---------- */
 _startLoop() {
  if (this._raf || this._reduced || !this.isConnected || document.hidden || !this._k.F || this._inView === false) return;
  if (this._idleT) { clearTimeout(this._idleT); this._idleT = null; }
  this._lastT = performance.now(); this._lastFrameT = 0;
  const tick = now => {
   this._raf = 0;
   if (!this.isConnected || document.hidden || this._reduced) return;
   /* 0.48: 24 frames per second while something moves (people, doors, light fades), else 8 for the calm effects */
   const gap = this._moving || this._dirty ? 1000 / 24 - 2 : 125;
   if (now - this._lastFrameT >= gap) {
    const dt = Math.min(0.2, (now - (this._lastFrameT || now)) / 1000); this._lastFrameT = now;
    this._moving = this._step(dt); this._dirty = false; this._probe = !this._moving; this._frame(false);
    /* 0.50: nothing moves and no effect depends on the time – stop drawing until a state changes */
    if (!this._moving && this._static) { this._idle(); return; }
   }
   this._raf = requestAnimationFrame(tick);
  };
  this._raf = requestAnimationFrame(tick);
 }
 _stopLoop() { if (this._raf) cancelAnimationFrame(this._raf); this._raf = 0; if (this._idleT) { clearTimeout(this._idleT); this._idleT = null; } }
 /* 0.50: a calm map draws no frames. A slow check every 5 s keeps texts like "5 min ago" and timed fades right. */
 _idle() {
  if (this._idleT) clearTimeout(this._idleT);
  this._idleT = setTimeout(() => {
   this._idleT = null;
   if (!this.isConnected || this._raf) return;
   this._probe = true; this._frame(false);
   if (this._static) this._idle(); else this._startLoop();
  }, IDLE_MS);
 }
 _wake() { this._static = false; if (!this._raf) this._startLoop(); }
 _step(dt) {
  const k = this._k, inst = this._reduced || dt >= 5, fa = inst ? 1 : Math.min(1, dt * 2.2), fl = inst ? 1 : Math.min(1, dt * 2.4), D = k.D;
  if (!D) return false;
  let mv = false; /* 0.48: true while anything still moves */
  k.floors.forEach(f => f.marks.forEach(m => { const ms = D.marks[m.id], st = ms ? ms.st : "closed"; if (st !== "closed") k.lastSt[m.id] = st; const tg = st === "closed" ? 0 : 1, c = k.wa[m.id] == null ? tg : k.wa[m.id]; if (Math.abs(tg - c) > 0.002) mv = true; k.wa[m.id] = Math.abs(tg - c) < 0.002 ? tg : c + (tg - c) * fa; }));
  for (const rid in D.rooms) { const R = D.rooms[rid], tg = R.lightOn ? R.bri : 0, c = k.lb[rid] == null ? tg : k.lb[rid]; if (Math.abs(tg - c) > 0.002) mv = true; k.lb[rid] = Math.abs(tg - c) < 0.002 ? tg : c + (tg - c) * fl; }
  for (const o of k.pp.values()) {
   if (o.tx == null || o.x == null) continue;
   const dx = o.tx - o.x, dy = o.ty - o.y, dd = Math.hypot(dx, dy);
   if (inst || dd < 0.01) { o.x = o.tx; o.y = o.ty; o.moving = false; }
   else { const stp = Math.min(dd, Math.max(dd * Math.min(1, dt * 2), dt * 0.8)); o.x += dx / dd * stp; o.y += dy / dd * stp; o.moving = true; }
   o.tt = (o.tt || 0) + (inst ? 1 : dt);
   if (o.tt > 0.16) { o.tt = 0; if (o.moving && !inst) { o.trail.push([o.x, o.y]); if (o.trail.length > 24) o.trail.shift(); } else if (o.trail.length) o.trail.shift(); }
   if (o.moving || o.trail.length) mv = true;
  }
  return mv;
 }

 /* ---------- DOM ---------- */
 $(s) { return this.shadowRoot.querySelector(s); }
 _with(fn) { const p = X; X = this._k; try { return fn(); } finally { X = p; } }
 _build() {
  const k = this._k;
  this._with(() => {
   const row = (id, ic, col, key, extra) => `<label class="lrow${extra || ""}" for="${id}"><span class="ic" style="color:var(--c-st-${col})">${icoSVG(ic, "currentColor")}</span><span class="tx"><b>${esc(tx("l_" + key))}</b><small>${esc(tx("d_" + key))}</small></span><input type="checkbox" role="switch" class="sw" id="${id}"${id.startsWith("lay-") && key !== "lightsOn" ? ` data-l="${key}"` : ""}></label>`;
   const seg = (id, cls, items, attr) => `<div class="mseg${cls}" id="${id}">${items.map(([v, n, ic]) => `<button type="button" ${attr}="${v}" aria-pressed="false">${ic || ""}${esc(tx(n))}</button>`).join("")}</div>`;
   this.shadowRoot.innerHTML = `<style>${CSS}</style>
<div class="fcard" id="card" data-size="l">
 <div class="fhead"><h3 id="ftitle"></h3><div class="ftabs" id="ftabs" role="group" aria-label="${esc(tx("floorsAria"))}" hidden></div>
  <span class="chip" id="cProt" hidden></span><span class="chip" id="cPeople"></span><span class="chip opt" id="cLights"></span><span class="chip opt" id="cOpen"></span><span class="chip opt" id="cPower"></span><span class="chip stale" id="cStale" hidden></span>
  <span class="sp"></span>
  <div class="vseg" id="vseg" role="group" aria-label="${esc(tx("viewAria"))}"><button type="button" data-v="3d" aria-pressed="false">${esc(tx("v3d"))}</button><button type="button" data-v="2d" aria-pressed="false">${esc(tx("v2d"))}</button></div>
  <button type="button" class="ibtn" id="fs" aria-label="${esc(tx("fullscreen"))}" title="${esc(tx("fullscreen"))}">${ICO.fs}</button>
  <button type="button" class="ibtn" id="gear" aria-label="${esc(tx("settings"))}" title="${esc(tx("settings"))}" aria-expanded="false" aria-controls="sheet">${ICO.gear}</button></div>
 <div class="msg" id="msg" hidden><b id="msgT"></b><span id="msgS"></span></div>
 <div class="mapbox" id="mapbox" tabindex="0" aria-keyshortcuts="ArrowUp ArrowDown"><svg class="map" id="map" role="img" xmlns="http://www.w3.org/2000/svg"><g id="gS"></g><g id="gD"></g></svg><div class="over" id="over"></div><div class="zbar" id="zbar"><button type="button" id="zout" aria-label="${esc(tx("zoomOut"))}" title="${esc(tx("zoomOut"))}">−</button><button type="button" class="zfit" id="zfit" aria-label="${esc(tx("zoomFit", { v: 100 }))}" title="${esc(tx("zoomFit", { v: 100 }))}">100 %</button><button type="button" id="zin" aria-label="${esc(tx("zoomIn"))}" title="${esc(tx("zoomIn"))}">+</button></div><div class="rail" id="railUp" role="group" aria-label="${esc(tx("floorsAria"))}" hidden></div><div class="rail" id="railDn" role="group" aria-label="${esc(tx("floorsAria"))}" hidden></div><div class="fbadge" id="fbadge" aria-hidden="true" hidden></div><div class="pop" id="pop" role="dialog" hidden></div></div>
 <div class="sheet" id="sheet" hidden role="dialog" aria-label="${esc(tx("settings"))}">
  <div class="shead"><h4>${esc(tx("settings"))}</h4><button type="button" class="ibtn" id="sclose" aria-label="${esc(tx("close"))}">${ICO.x}</button></div>
  <div class="stabs" role="tablist"><button type="button" role="tab" id="tab-look" aria-selected="true">${esc(tx("tabLook"))}</button><button type="button" role="tab" id="tab-lay" aria-selected="false">${esc(tx("tabLay"))}</button></div>
  <div class="sbody" id="pane-look" role="tabpanel">
   <h5>${esc(tx("hView"))}</h5>${seg("dseg", " two", [["3d", "v3d"], ["2d", "v2d"]], "data-d")}
   <h5>${esc(tx("hStyle"))}</h5><div class="scards" id="scards">${MAP_STYLES.map(s0 => `<button type="button" class="scard" data-s="${s0}" aria-pressed="false"><svg class="prev" viewBox="0 0 10 10" aria-hidden="true"></svg><span>${esc(tx("st_" + s0))}<small>${esc(tx("sub_" + s0))}</small></span><i class="ck" aria-hidden="true">${ICO.ck}</i></button>`).join("")}</div>
   <div id="d3opts" class="sgrp"><h5>${esc(tx("hWalls"))}</h5>${seg("wseg", "", [["flat", "wFlat"], ["half", "wHalf"], ["three_quarter", "w34"], ["high", "wHigh"]], "data-w")}<p class="note">${esc(tx("dWalls"))}</p>
    <div class="lgroup"><label class="lrow" for="standsw"><span class="tx"><b>${esc(tx("hStand"))}</b><small>${esc(tx("dStand"))}</small></span><input type="checkbox" role="switch" class="sw" id="standsw"></label></div></div>
   <h5>${esc(tx("hOpen"))}</h5>${seg("oseg", " two", [["cut", "oCut"], ["shown", "oShown"]], "data-o")}<p class="note">${esc(tx("dOpen"))}</p>
   <h5>${esc(tx("hIcon"))}</h5>${seg("iseg", " three", ICON_STYLES.map(v => [v, "ic_" + v]), "data-i")}<p class="note">${esc(tx("dIcon"))}</p>
   <h5>${esc(tx("hShadow"))}</h5>${seg("shseg", "", [["", "shPreset"], ["off", "shOff"], ["soft", "shSoft"], ["strong", "shStrong"]], "data-sh")}
   <div class="lgroup"><label class="lrow" for="glowsw"><span class="tx"><b>${esc(tx("lGlow"))}</b><small>${esc(tx("dGlow"))}</small></span><input type="checkbox" role="switch" class="sw" id="glowsw"></label></div>
   <h5>${esc(tx("hColor"))}</h5>${seg("mseg", "", [["auto", "cAuto", ICO.auto], ["light", "cLight", ICO.light], ["dark", "cDark", ICO.dark], ["daytime", "cDaytime", ICO.daytime]], "data-m")}
   <h5>${esc(tx("hRot"))}</h5>${seg("rseg", " two", [["0", "rNormal"], ["90", "r90"]], "data-r")}
   <p class="note">${esc(tx("rotNote"))}</p>
   ${this._yamlBlock()}
  </div>
  <div class="sbody" id="pane-lay" role="tabpanel" hidden>
   <h5>${esc(tx("hPresets"))}</h5>${seg("presets", "", PRESETS.map(([n], i) => [String(i), n]), "data-p")}<p class="note">${esc(tx("dPresets"))}</p>
   <p class="note lead">${esc(tx("layNote"))}</p>
   ${LAYERS.map(([g, items]) => `<div class="sgrp"><h5>${esc(tx("grp_" + g))}</h5><p class="note">${esc(tx("gd_" + g))}</p><div class="lgroup">${items.map(([key, ic, col]) => row("lay-" + key, ic, col, key) + (key === "lights" ? row("lay-lightsOn", "bulb", "lightc", "lightsOn", " sub") : "")).join("")}</div></div>`).join("")}
   <p class="note">${esc(tx("alarmNote"))}</p>
   ${this._yamlBlock()}
  </div>
  <div class="sfoot"><button type="button" id="sreset">${esc(tx("reset"))}</button><button type="button" class="primary" id="sdone">${esc(tx("done"))}</button></div>
 </div>
</div>`;
  });
  this._built = true; this._lastRail = ""; this._lastHead = "";
  const $ = s0 => this.$(s0), all = s0 => this.shadowRoot.querySelectorAll(s0);
  $("#fs").onclick = () => { try { if (document.fullscreenElement) document.exitFullscreen().catch(() => { }); else if (this.requestFullscreen) Promise.resolve(this.requestFullscreen()).catch(() => { }); } catch (e) { /* not allowed */ } };
  $("#gear").onclick = () => this._openSheet($("#sheet").hidden);
  $("#sclose").onclick = () => this._openSheet(false);
  $("#sdone").onclick = () => this._openSheet(false);
  $("#sreset").onclick = () => { this._ov = null; this._saveOv(); this._applyCfg(); this._full(); this._syncSheet(); };
  ["look", "lay"].forEach(t => { $("#tab-" + t).onclick = () => this._setTab(t); });
  all(".scard").forEach(b => { b.onclick = () => this._setOv({ style: b.dataset.s }); });
  all("#mseg button").forEach(b => { b.onclick = () => this._setOv({ color: b.dataset.m }); });
  all("#rseg button").forEach(b => { b.onclick = () => this._setOv({ rotate: +b.dataset.r }); });
  /* 0.48: 2D / 3D in the header and in the sheet – the style stays */
  all("#dseg button, #vseg button").forEach(b => { b.onclick = () => { const v = b.dataset.d || b.dataset.v; if (v !== this._k.view) this._setOv({ view: v }); }; });
  all("#oseg button").forEach(b => { b.onclick = () => this._setOv({ openings: b.dataset.o }); });
  all("#iseg button").forEach(b => { b.onclick = () => this._setOv({ icon_style: b.dataset.i }); });
  all("#shseg button").forEach(b => { b.onclick = () => this._setOv({ shadow: b.dataset.sh || null }); });
  $("#glowsw").onchange = e => this._setOv({ glow: e.target.checked });
  $("#standsw").onchange = e => this._setOv({ stand: e.target.checked }); /* 0.46 */
  all("#wseg button").forEach(b => { b.onclick = () => this._setOv({ walls: b.dataset.w }); });
  all("#presets button").forEach(b => { b.onclick = () => { const on = PRESETS[+b.dataset.p][1]; this._setOv({ hide: LAYKEYS.filter(l => !on.includes(l)) }); }; });
  $("#lay-lightsOn").onchange = e => this._setOv({ lights: e.target.checked ? "on_only" : "all" });
  all(".sw[data-l]").forEach(sw => { sw.onchange = () => { const hide = LAYKEYS.filter(l => l === sw.dataset.l ? !sw.checked : !this._k.layers[l]); this._setOv({ hide }); }; });
  all(".ycopy").forEach(b => { b.onclick = () => this._copyYaml(b); });
  ["#railUp", "#railDn"].forEach(sel => { $(sel).onclick = e => { const b = e.target.closest("button[data-f]"); if (b) this._setFloor(+b.dataset.f, b); }; });
  $("#mapbox").addEventListener("keydown", e => this._floorKey(e));
  $("#ftabs").onclick = e => { const b = e.target.closest("button[data-f]"); if (b) this._setFloor(+b.dataset.f); };
  $("#map").addEventListener("click", e => this._tap(e));
  this._zoomEvents();
  $("#pop").addEventListener("click", e => {
   if (e.target.closest(".px")) { this._closePop(); return; }
   const b = e.target.closest("[data-tg]"); if (!b || !this._hass) return; const eid = b.getAttribute("data-tg");
   if (!/^light\.[a-z0-9_]+$/.test(eid)) return; b.disabled = true;
   Promise.resolve(this._hass.callService("light", "toggle", { entity_id: eid })).catch(() => {}).then(() => { this._closePop(); });
  });
  if (window.ResizeObserver) {
   if (this._ro) this._ro.disconnect();
   this._ro = new ResizeObserver(() => { const c = this.$("#card"); if (!c) return; const w = c.clientWidth; const sz = w < 440 ? "xs" : w < 760 ? "s" : "l"; if (c.dataset.size !== sz) c.dataset.size = sz; this._lastRail = ""; this._frame(true); });
   this._ro.observe($("#card"));
  }
  /* 0.48: no drawing while the card is out of view */
  if (window.IntersectionObserver) {
   if (this._io) this._io.disconnect();
   this._io = new IntersectionObserver(es => { const v = es.some(x => x.isIntersecting); if (v === this._inView) return; this._inView = v; if (v) { this._frame(true); this._startLoop(); } else this._stopLoop(); });
   this._io.observe($("#card"));
  }
  this._render();
 }
 _yamlBlock() { return `<div class="ybar"><h5>${esc(tx("hYaml"))}</h5><button type="button" class="ycopy">${esc(tx("copy"))}</button></div><pre class="yaml"></pre><p class="note">${esc(tx("yamlNote"))}</p>`; }
 _yamlText() {
  const e = this._eff(), hide = LAYKEYS.filter(l => !this._k.layers[l]), q = s => JSON.stringify(String(s));
  let y = `type: custom:${CARD_TAG}\n`;
  const fl = this._yaml.floor || this._defFloorName; if (fl) y += `floor: ${q(fl)}\n`;
  y += `style: ${this._k.sname || "standard"}\nview: ${this._k.view}\ncolor: ${e.color || "auto"}\n`;
  if (this._k.view === "3d") y += `stand: ${this._k.stand}\nwalls: ${this._k.walls}\n`; /* 0.46 */
  y += `openings: ${this._k.openCut ? "cut" : "shown"}\n`; /* 0.48 */
  if (ICON_STYLES.includes(e.icon_style) && e.icon_style !== "auto") y += `icon_style: ${e.icon_style}\n`;
  if (this._yaml.language) y += `language: ${this._yaml.language}\n`;
  if (own(SHADOW_K, e.shadow)) y += `shadow: ${e.shadow}\n`;
  if (e.glow === false) y += `glow: false\n`;
  if (e.rotate === 90) y += `rotate: 90\n`;
  y += `lights: ${e.lights === "on_only" ? "on_only" : "all"}\n`;
  y += hide.length ? `hide:\n${hide.map(l => "  - " + l).join("\n")}\n` : `hide: []\n`;
  if (this._yaml.protection) y += `protection: ${this._yaml.protection}\n`;
  if (this._yaml.title) y += `title: ${q(this._yaml.title)}\n`;
  const z = this._zs ? this._zs.z : (this._yaml.zoom || 1);
  if (z > 1.001 || this._yaml.zoom) y += `zoom: ${Math.round(z * 10) / 10}\n`;
  if (this._yaml.id) y += `id: ${q(this._yaml.id)}\n`;
  return y;
 }
 _copyYaml(btn) {
  const txt = this._yamlText(), lab = btn.textContent, k = this._k;
  const done = () => { btn.textContent = TX[k.lang].copied; setTimeout(() => { btn.textContent = lab; }, 1500); };
  const sel = () => { try { const pre = btn.parentElement.nextElementSibling, r = document.createRange(); r.selectNodeContents(pre); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); } catch (e) { /* ignore */ } };
  try { if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done).catch(sel); else sel(); } catch (e) { sel(); }
 }
 _ok() { return this._built && this._status === "ok" && this._k.F; }
 _render() {
  if (!this._built) return;
  const msg = this.$("#msg"), mb = this.$("#mapbox"), k = this._k;
  if (!this._ok()) {
   this._with(() => {
    const [t, s] = this._status === "missing" ? ["missing", "missingSub"] : this._status === "failed" ? ["failed", "failedSub"] : (this._map && !this._map.floors.length) ? ["noFloors", "waitingSub"] : ["waiting", "waitingSub"];
    this.$("#msgT").textContent = tx(t); this.$("#msgS").textContent = tx(s);
    this.$("#ftitle").textContent = this._yaml.title || "Bifrost";
    const c = tok(k.style, this._mode()), card = this.$("#card");
    ["card", "text", "sec", "chip", "line", "glass", "glassline", "pop", "ground", "cyan", "red", "orange", "violet"].forEach(n => card.style.setProperty("--c-" + n, c[n]));
   });
   msg.hidden = false; mb.hidden = true;
   ["#cProt", "#cPeople", "#cLights", "#cOpen", "#cPower", "#cStale"].forEach(s => { this.$(s).hidden = true; });
   this._stopLoop();
   return;
  }
  msg.hidden = true; mb.hidden = false;
  ["#cPeople", "#cLights", "#cOpen", "#cPower"].forEach(s => { this.$(s).hidden = false; });
  this._full();
  this._startLoop();
 }
 _mode() { const k = this._k; if (k.color === "light" || k.color === "dark") return k.color;
  if (k.color === "daytime") return daylight(this._hass, k.wcfg) < 0.45 ? "dark" : "light"; /* 0.36.4: by the sun and the weather */ const h = this._hass; if (h && h.themes && typeof h.themes.darkMode === "boolean") return h.themes.darkMode ? "dark" : "light"; return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"; }
 _setFloor(fi, from) {
  const k = this._k; if (!k.floors[fi] || (k.F && k.F.fi === fi) || this._fsBusy) return;
  const mb = this.shadowRoot && this.shadowRoot.querySelector("#mapbox"), svg = this.$("#map"), red = !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  const go = () => { this._flushZoom(); k.F = k.floors[fi]; this._closePop(); this._lastRail = ""; this._full(); };
  if (!svg || !svg.animate) { go(); return; }
  /* 0.47: the map fades and shrinks a little (300 ms); the new floor grows out of its preview (500 ms, ease-out) */
  let ox = "50%", oy = "50%";
  if (from && mb) { const a = from.getBoundingClientRect(), m = mb.getBoundingClientRect(); ox = Math.round(a.left + a.width / 2 - m.left) + "px"; oy = Math.round(a.top + a.height / 2 - m.top) + "px"; }
  this._fsBusy = true;
  const out = red ? [{ opacity: 1 }, { opacity: 0 }] : [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "scale(.94)" }];
  const a1 = svg.animate(out, { duration: red ? 150 : 300, easing: "ease-in", fill: "forwards" });
  a1.onfinish = () => {
   go(); svg.style.transformOrigin = ox + " " + oy;
   const inn = red ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: "scale(.18)" }, { opacity: 1, transform: "none" }];
   const a2 = svg.animate(inn, { duration: red ? 150 : 500, easing: "cubic-bezier(.2,.8,.2,1)" });
   a1.cancel(); this._fsBusy = false;
   a2.onfinish = () => { svg.style.transformOrigin = ""; };
  };
 }
 /* 0.47: arrow up / down change the floor while the map has the focus (never inside a text field) */
 _floorKey(e) {
  if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
  const t0 = e.composedPath ? e.composedPath()[0] : e.target; if (t0 && /^(INPUT|SELECT|TEXTAREA)$/.test(t0.tagName || "")) return;
  const k = this._k; if (!k.F || k.floors.length < 2) return;
  const f = floorStep(k.floors, k.F, e.key === "ArrowUp" ? 1 : -1); if (!f) return;
  e.preventDefault(); this._setFloor(f.fi);
 }
 _full() {
  this._lastMode = this._mode(); /* 0.36.4: "time of day" switches light/dark when the daylight changes */
  if (!this._ok()) return;
  const k = this._k;
  this._with(() => {
   const c = k.C = tok(k.style, this._mode()), card = this.$("#card");
   for (const n of ["card", "text", "sec", "chip", "line", "glass", "glassline", "pop", "teal", "orange", "cyan", "mag", "red", "blue", "yellow", "lime", "violet", "ground"]) card.style.setProperty("--c-" + n, c[n]);
   for (const n of ["people", "motion", "open", "lightc", "radio", "alert", "calm"]) card.style.setProperty("--c-st-" + n, STATE[c.mode][n]); /* 0.48: the state colours for the content rows */
   this.shadowRoot.querySelectorAll("#vseg button").forEach(b => b.setAttribute("aria-pressed", b.dataset.v === k.view ? "true" : "false"));
   const pr = proj(k.style, k.layers), svg = this.$("#map"), vb = pr.vb;
   svg.setAttribute("preserveAspectRatio", "xMidYMid meet"); void vb;
   svg.setAttribute("aria-label", tx("mapLabel", { f: k.F.name }));
   this.$("#gS").innerHTML = noGlow(renderStatic(k.style, c, k.layers, "m"));
   this.$("#ftitle").textContent = this._yaml.title || k.F.name;
   const railOn = k.layers.floors && k.floors.length > 1, ft = this.$("#ftabs");
   ft.hidden = railOn || k.floors.length < 2;
   ft.innerHTML = ft.hidden ? "" : k.floors.map(f => `<button type="button" data-f="${f.fi}" aria-pressed="${f === k.F}" title="${esc(f.name)}">${esc(f.short)}</button>`).join("");
  });
  this._lastRail = ""; this._lastDyn = "";
  this._frame(true);
  if (!this.$("#sheet").hidden) this._syncSheet();
 }
 _frame(force) {
  if (!this._ok()) return;
  const k = this._k;
  this._with(() => {
   const L = k.layers, V = Object.assign(this._liveView(), { live: this._k.live }) /* 0.37: visitors */, pr = proj(k.style, L), mb = this.$("#mapbox");
   const now = performance.now(), due = force || now - this._lastChip > 500;
   if (due) this._renderRail();
   const vw = this._layout(pr);
   if (due) this._placeRail(pr, vw); /* 0.48: the other floors sit next to the house */
   const toMap = bs => bs.map(b => [vw.vx + b[0] / vw.k, vw.vy + b[1] / vw.k, b[2] / vw.k, b[3] / vw.k]);
   ICS = clamp(1 / vw.k, 0.3, 4); k.hits = []; /* 0.45: 1 icon unit = 1 px on screen, at every width and zoom */
   X.vis = [vw.vx, vw.vy, vw.cw / vw.k, vw.ch / vw.k]; X.small = vw.cw < 560; X.pxk = vw.k; X.nmDue = due;
   try {
    if (due) {
     this._lastChip = now;
     /* floor maps, zoom buttons and the floor name stay free of chips and labels */
     const m = mb.getBoundingClientRect(), keep = [];
     ["#railUp", "#railDn", "#zbar", "#fbadge"].forEach(sel => { const el = this.$(sel); if (el.hidden) return; const r = el.getBoundingClientRect(); keep.push([r.left - m.left, r.top - m.top, r.width, r.height]); });
     /* the room info avoids the icons of the last frame; after a change of style, floor or turn, draw once to learn them */
     const ik = [k.style, k.F.fi, k.rot, k.mapv, L.outdoor ? 1 : 0, L.chips ? 1 : 0].join("|");
     if (k.icoKey !== ik && L.chips) { k.icoKey = ik; X.seed = toMap(keep); renderDyn(k.style, k.C, L, "m", V); k.hits = []; }
     const res = chipsHTML(k.style, k.C, L, vw.cw, vw.ch, V, keep, vw);
     if (res.html !== this._lastOver) { this.$("#over").innerHTML = res.html; this._lastOver = res.html; }
     /* the real chip boxes (fonts differ a little from the estimate) */
     this._keepPx = keep.concat([...this.$("#over").querySelectorAll(".rchip")].map(el => { const r = el.getBoundingClientRect(); return [r.left - m.left - 2, r.top - m.top - 2, r.width + 4, r.height + 4]; }));
    }
    X.seed = toMap(this._keepPx || []);
    const dyn = noGlow(renderDyn(k.style, k.C, L, "m", V));
    if (dyn !== this._lastDyn) { this.$("#gD").innerHTML = dyn; this._lastDyn = dyn; } /* 0.48: no DOM work when nothing changed */
    if (this._probe) { /* 0.50: draw once more a little later in time – the same picture means no effect is animated */
     this._probe = false; const hs = k.hits; k.hits = [];
     this._static = noGlow(renderDyn(k.style, k.C, L, "m", Object.assign({}, V, { t: V.t + PROBE_DT }))) === dyn; k.hits = hs;
    }
   } finally { ICS = 1; X.seed = null; X.vis = null; X.small = true; X.occ = null; X.labs = null; X.pxk = null; X.nmDue = false; }
   if (force && !this._raf && !this._reduced) this._wake(); /* 0.50: zoom, pan, resize: check the time effects again */
   if (due) {
    this._headChips(V);
    if (!this.$("#sheet").hidden && this._sheetTab === "look" && now - this._lastPrev > 1000) { this._lastPrev = now; this._renderPreviews(); }
   }
  });
 }
 _headChips(V) {
  const k = this._k, c = k.C, F = k.F, D = V.D;
  let people = V.ppl.filter(w => { const r = w.rid && F.byId[w.rid]; return !r || !r.out; }).length;
  for (const o of k.pp.values()) if (o.fi < 0) people++;
  let lights = 0, kw = 0, open = 0;
  if (D) {
   F.rooms.forEach(r => { const R = D.rooms[r.id]; if (!R) return; lights += R.lights.filter(l => l.on).length; if (R.kw >= 0.3) kw += R.kw; });
   F.marks.forEach(m => { const ms = D.marks[m.id]; if (ms && ms.st !== "closed") open++; });
  }
  const parts = [];
  parts.push(["#cPeople", "", icoSVG("person", c.people) + esc(tx(people === 1 ? "person1" : "personN", { n: people }))]);
  parts.push(["#cLights", "chip opt", icoSVG("bulb", "#e3972b") + esc(tx(lights === 1 ? "light1" : "lightN", { n: lights }))]);
  parts.push(["#cOpen", "chip opt", icoSVG("window", open ? c.open : c.shut) + esc(open ? tx("openN", { n: open }) : tx("allClosed"))]);
  parts.push(["#cPower", "chip opt", icoSVG("bolt", c.sec) + esc(tx("kw", { v: f1(kw) }))]);
  let prot = null;
  if (D && D.alarms.length) { const a = D.alarms.find(x => x.fi === F.fi) || D.alarms[0], f = k.floors[a.fi], r = f && f.byId[a.rid]; prot = ["chip alarmc", icoSVG(ALG[a.type], "#fff") + esc(r ? tx("alarmIn", { a: tx(a.type), r: r.name + (a.fi !== F.fi ? " (" + f.name + ")" : "") }) : tx("alarmOnly", { a: tx(a.type) }))]; }
  else if (D && D.trig) prot = ["chip alarmc", icoSVG("bell", "#fff") + esc(tx("trig"))];
  else if (D && D.prot) prot = ["chip prot" + D.prot, icoSVG(D.prot === 2 ? "shieldLock" : "moon", D.prot === 2 ? "#fff" : c.alert) + esc(tx(D.prot === 2 ? "prot2" : "prot1"))];
  const sig = JSON.stringify([parts.map(p => p[2]), prot, V.stale, c.mode]);
  if (sig === this._lastHead) return; this._lastHead = sig;
  parts.forEach(([s, , html]) => { this.$(s).innerHTML = html; });
  const cp = this.$("#cProt");
  if (prot) { cp.hidden = false; cp.className = prot[0]; cp.innerHTML = prot[1]; } else cp.hidden = true;
  const cs = this.$("#cStale"); cs.hidden = !V.stale; if (V.stale) cs.textContent = tx("stale");
 }
 _renderRail() {
  const k = this._k, up = this.$("#railUp"), dn = this.$("#railDn"), c = k.C;
  const on = k.layers.floors && k.floors.length > 1, bd = this.$("#fbadge");
  if (bd) { bd.hidden = !(k.floors.length > 1); bd.textContent = bd.hidden ? "" : k.F.short; }
  if (!on) { up.hidden = dn.hidden = true; if (this._lastRail !== "off") { up.innerHTML = dn.innerHTML = ""; this._lastRail = "off"; } return; }
  /* 0.48: a small map per other floor – 3D in 3D, 2D in 2D; higher floors above, lower floors below */
  const iso = k.view === "3d", fr = frameOf(k.floors.filter(f => !f.outOnly), 0.6, iso), ord = floorSwitchOrder(k.floors, k.F);
  const btn = f => {
   const ppl = this._peopleOf(f.fi), n = ppl.filter(w => { const r = w.rid && f.byId[w.rid]; return !r || !r.out; }).length, o = f.marks.filter(m => k.D && k.D.marks[m.id] && k.D.marks[m.id].st !== "closed").length;
   const ffr = f.outOnly ? frameOf([f], 0.6, iso) : fr, lb = tx("floorGo", { f: f.name });
   return `<button type="button" data-f="${f.fi}" aria-label="${esc(lb)}" title="${esc(lb)}"><svg viewBox="${ffr.map(v => v.toFixed(2)).join(" ")}" aria-hidden="true">${miniFloor(f, ffr, false, c, null, ppl, iso)}</svg><span class="rb">${esc(f.short)}${n ? `<em style="background:${c.people};color:#041018">${n}</em>` : ""}${o ? `<em style="background:${c.open};color:#fff">${esc(tx("openShort", { n: o }))}</em>` : ""}</span></button>`;
  };
  const hu = ord.up.map(btn).join(""), hd = ord.down.map(btn).join(""), sig = hu + "|" + hd;
  up.hidden = !hu; dn.hidden = !hd;
  if (sig !== this._lastRail) { up.innerHTML = hu; dn.innerHTML = hd; this._lastRail = sig; }
 }
 /* 0.48: place the floor maps next to the house (2D: left of it; 3D: in the free corners of the model), never over the zoom buttons */
 _placeRail(pr, vw) {
  const up = this.$("#railUp"), dn = this.$("#railDn"), mb = this.$("#mapbox"); if (up.hidden && dn.hidden) return;
  const H = mb.clientHeight, W = mb.clientWidth, hb = pr.hb, sx = x => (x - vw.vx) * vw.k, sy = y => (y - vw.vy) * vw.k;
  const x0 = sx(hb[0]), x1 = sx(hb[2]), y0 = sy(hb[1]), y1 = sy(hb[3]), iso = this._k.view === "3d";
  const wU = up.offsetWidth || 0, wD = dn.offsetWidth || 0, hU = up.hidden ? 0 : up.offsetHeight, hD = dn.hidden ? 0 : dn.offsetHeight;
  const bot = H - 64;
  /* 0.51 (maintainer): the floor maps go to a free corner of the card – never on the house or a zone (garden, pool) */
  const gp = (pr.gp || []).map(q => q.map(p => [sx(p[0]), sy(p[1])])), boxes = [];
  const free = (l, t, w, h) => { if (w <= 0 || h <= 0 || l < 4 || t < 4 || l + w > W - 4 || t + h > H - 4) return false; const b = [l - 6, t - 6, l + w + 6, t + h + 6];
   if (boxes.some(o => !(b[2] <= o[0] || o[2] <= b[0] || b[3] <= o[1] || o[3] <= b[1]))) return false; return !gp.some(q => polyHitsBox(q, b)); };
  const spots = (w, h) => ({ tl: [12, 12], tr: [W - w - 12, 52], bl: [12, bot - h - 4], br: [W - w - 12, H - h - 12] });
  const pick = (w, h, order) => { if (!w || !h) return null; const sp = spots(w, h); for (const k of order) { const q = sp[k]; if (free(q[0], q[1], w, h)) { boxes.push([q[0], q[1], q[0] + w, q[1] + h]); return q; } } return null; };
  const pU = up.hidden ? null : pick(wU, hU, ["tl", "tr", "bl", "br"]), pD = dn.hidden ? null : pick(wD, hD, ["bl", "br", "tl", "tr"]);
  /* no free corner: next to the left edge of the house with a gap of 24 px (0.48 r2), or in an empty corner of the model */
  const room = x0 - Math.max(wU, wD) - 24 >= 8, ins = !room && iso && x1 - x0 > 3.2 * Math.max(wU, wD) && y1 - y0 > 2.2 * (hU + hD);
  const left = w => clamp(room ? x0 - w - 24 : ins ? x0 + 4 : x0 - w - 12, 8, Math.max(8, W - w - 8));
  let tU = clamp(ins ? y0 + 4 : y0, 8, Math.max(8, bot - hU)), tD = clamp((ins ? y1 - 4 : y1) - hD, 8, Math.max(8, bot - hD));
  if (!up.hidden && !dn.hidden && !pU && !pD && tD < tU + hU + 8) tD = Math.min(Math.max(8, bot - hD), tU + hU + 8);
  const set = (el, l, t) => { const L = Math.round(l) + "px", T = Math.round(t) + "px"; if (el.style.left !== L) el.style.left = L; if (el.style.top !== T) el.style.top = T; };
  if (!up.hidden) set(up, pU ? pU[0] : left(wU), pU ? pU[1] : tU);
  if (!dn.hidden) set(dn, pD ? pD[0] : left(wD), pD ? pD[1] : tD);
 }
 /* ---------- zoom and pan ---------- */
 /* index of this card among the Bifrost cards in the same dashboard part (best effort) */
 _cardIndex() { try { const root = this.getRootNode(); if (!root || typeof root.querySelectorAll !== "function") return null; const all = [...root.querySelectorAll(CARD_TAG)], i = all.indexOf(this); return i >= 0 ? i : null; } catch (e) { return null; } }
 _zkey() {
  const k = this._k, f = (k.F && k.F.name) || this._yaml.floor || ""; if (!f) return null;
  return "bifrost.zoom." + f + (this._yaml.id ? "|id:" + this._yaml.id : this._idx != null ? "|" + k.style + "|" + this._idx : "");
 }
 /* zoom state of the current floor and style: z (1–6) and the map point in the middle of the view */
 _zoom(pr) {
  const key = this._zkey(), cb = pr.cb, mid = [cb[0] + cb[2] / 2, cb[1] + cb[3] / 2];
  if (!this._zs || this._zs.key !== key) {
   this._flushZoom();
   let o = null;
   try { o = key ? JSON.parse(localStorage.getItem(key) || "null") : null; } catch (e) { o = null; }
   const z = o && typeof o === "object" ? num(o.z, 1, 6, NaN) : NaN;
   if (Number.isFinite(z)) this._zs = { key, z, cx: num(o.cx, -1e6, 1e6, mid[0]), cy: num(o.cy, -1e6, 1e6, mid[1]) };
   else this._zs = { key, z: this._yaml.zoom || 1, cx: mid[0], cy: mid[1] };
  }
  const Z = this._zs;
  if (Z.z <= 1.001) { Z.z = 1; Z.cx = mid[0]; Z.cy = mid[1]; }
  else { Z.cx = clamp(Z.cx, cb[0], cb[0] + cb[2]); Z.cy = clamp(Z.cy, cb[1], cb[1] + cb[3]); }
  return Z;
 }
 _saveZoom() { if (this._zsT) clearTimeout(this._zsT); this._zsT = setTimeout(() => this._flushZoom(), 400); }
 _flushZoom() {
  if (!this._zsT) return; clearTimeout(this._zsT); this._zsT = null;
  const Z = this._zs; if (!Z || !Z.key) return;
  try { if (Z.z > 1.001) localStorage.setItem(Z.key, JSON.stringify({ z: Math.round(Z.z * 100) / 100, cx: Math.round(Z.cx * 10) / 10, cy: Math.round(Z.cy * 10) / 10 })); else localStorage.removeItem(Z.key); } catch (e) { /* storage blocked */ }
 }
 /* fit: the whole drawing into the map box, minus the floor rail and the zoom buttons; sets the SVG viewBox */
 _layout(pr) {
  const mb = this.$("#mapbox"), svg = this.$("#map"), card = this.$("#card"), cw = Math.max(200, mb.clientWidth || 600);
  const railOn = !(this.$("#railUp").hidden && this.$("#railDn").hidden) && this._k.view === "2d", rr = railOn ? (card.dataset.size === "xs" ? 46 : 92) + 16 : 0, bb = 56, pad = 10;
  const cb = pr.cb, cbw = Math.max(1, cb[2]), cbh = Math.max(1, cb[3]);
  if (document.fullscreenElement !== this) {
   const want = (cw - rr - 2 * pad) * cbh / cbw + bb + 2 * pad, maxH = Math.min(cw / 0.75, Math.max(320, (window.innerHeight || 800) * 0.85));
   const hh = Math.round(clamp(want, Math.min(maxH, Math.max(220, cw / 2.6)), maxH));
   if (Math.abs(mb.offsetHeight - hh) > 1) mb.style.height = hh + "px";
  }
  const ch = Math.max(160, mb.clientHeight || 320), aw = cw - rr, ah = ch - bb;
  const k0 = Math.max(1e-4, Math.min(Math.max(20, aw - 2 * pad) / cbw, Math.max(20, ah - 2 * pad) / cbh));
  const Z = this._zoom(pr), kk = k0 * Z.z, A = [rr + aw / 2, ah / 2]; /* 0.47: the floor maps are on the left (2D) */
  const vx = Z.cx - A[0] / kk, vy = Z.cy - A[1] / kk, vbs = [vx, vy, cw / kk, ch / kk].map(v => v.toFixed(2)).join(" ");
  if (svg.getAttribute("viewBox") !== vbs) svg.setAttribute("viewBox", vbs);
  svg.classList.toggle("zoomed", Z.z > 1.001);
  const pc = Math.round(Z.z * 100), fit = this.$("#zfit");
  if (fit.dataset.pc !== String(pc)) {
   fit.dataset.pc = String(pc); fit.textContent = pc + " %";
   const lb = tx("zoomFit", { v: pc }); fit.setAttribute("aria-label", lb); fit.title = lb;
   this.$("#zout").disabled = Z.z <= 1.001; this.$("#zin").disabled = Z.z >= 5.999;
  }
  return this._vw = { vx, vy, k: kk, k0, z: Z.z, cw, ch, A };
 }
 /* zoom by factor f around the pixel point (sx, sy) of the map box */
 _zoomAt(f, sx, sy) {
  const vw = this._vw, Z = this._zs; if (!vw || !Z || !Number.isFinite(f)) return;
  const z2 = clamp(Z.z * f, 1, 6); if (Math.abs(z2 - Z.z) < 1e-4) return;
  const q = [vw.vx + sx / vw.k, vw.vy + sy / vw.k], k2 = vw.k0 * z2;
  Z.z = z2; Z.cx = q[0] - (sx - vw.A[0]) / k2; Z.cy = q[1] - (sy - vw.A[1]) / k2;
  this._zoomChanged();
 }
 _panBy(dx, dy) { const vw = this._vw, Z = this._zs; if (!vw || !Z || Z.z <= 1.001) return; Z.cx -= dx / vw.k; Z.cy -= dy / vw.k; this._zoomChanged(); }
 _zoomChanged() {
  /* keep the view in step at once, so quick inputs before the next frame build on each other */
  const vw = this._vw, Z = this._zs;
  if (vw && Z) { vw.z = Z.z; vw.k = vw.k0 * Z.z; vw.vx = Z.cx - vw.A[0] / vw.k; vw.vy = Z.cy - vw.A[1] / vw.k; }
  this._saveZoom(); this._closePop();
  if (!this._zraf) this._zraf = requestAnimationFrame(() => { this._zraf = 0; this._frame(true); if (!this.$("#sheet").hidden) { const y = this._yamlText(); this.shadowRoot.querySelectorAll("pre.yaml").forEach(p => { p.textContent = y; }); } });
 }
 _zoomFit() {
  const Z = this._zs; if (Z) { Z.z = 1; }
  if (this._zsT) { clearTimeout(this._zsT); this._zsT = null; }
  try { const key = this._zkey(); if (key) localStorage.removeItem(key); } catch (e) { /* storage blocked */ }
  this._zoomChanged(); if (this._zsT) { clearTimeout(this._zsT); this._zsT = null; }
 }
 _zoomEvents() {
  const svg = this.$("#map"), mb = this.$("#mapbox"), ptr = new Map();
  const rel = e => { const r = mb.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const mid = () => { const a = [...ptr.values()]; return [(a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2, Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1])]; };
  const centre = () => this._vw ? this._vw.A : [mb.clientWidth / 2, mb.clientHeight / 2];
  /* 0.36.1: the buttons zoom in steps of 10 % */
  const step = d => { const Z = this._zs; if (!Z) return 1; const z = Z.z, n = clamp(Math.round((z + d) * 10) / 10, 1, 6); return n / z; };
  this.$("#zin").onclick = () => { const c = centre(); this._zoomAt(step(0.1), c[0], c[1]); };
  this.$("#zout").onclick = () => { const c = centre(); this._zoomAt(step(-0.1), c[0], c[1]); };
  this.$("#zfit").onclick = () => this._zoomFit();
  svg.addEventListener("wheel", e => { if (!e.ctrlKey || !this._ok()) return; e.preventDefault(); const p = rel(e); this._zoomAt(Math.exp(-clamp(e.deltaY, -120, 120) * 0.004), p[0], p[1]); }, { passive: false });
  svg.addEventListener("pointerdown", e => {
   if (e.pointerType === "mouse" && e.button !== 0) return;
   ptr.set(e.pointerId, rel(e)); if (ptr.size === 1) this._moved = 0;
   if (ptr.size >= 2 || (this._zs && this._zs.z > 1.001)) { try { svg.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ } svg.classList.add("drag"); }
  });
  svg.addEventListener("pointermove", e => {
   if (!ptr.has(e.pointerId)) return;
   const p = rel(e), old = ptr.get(e.pointerId);
   if (ptr.size >= 2) {
    const a = mid(); ptr.set(e.pointerId, p); const b = mid();
    if (a[2] > 10 && b[2] > 10) { this._zoomAt(b[2] / a[2], b[0], b[1]); this._panBy(b[0] - a[0], b[1] - a[1]); this._moved += 10; }
    e.preventDefault(); return;
   }
   ptr.set(e.pointerId, p);
   if (this._zs && this._zs.z > 1.001) { const dx = p[0] - old[0], dy = p[1] - old[1]; this._moved += Math.abs(dx) + Math.abs(dy); this._panBy(dx, dy); e.preventDefault(); }
  });
  const up = e => { ptr.delete(e.pointerId); if (!ptr.size) svg.classList.remove("drag"); };
  svg.addEventListener("pointerup", up); svg.addEventListener("pointercancel", up); svg.addEventListener("lostpointercapture", up);
 }

 /* ---------- tap: small detail popup ---------- */
 _tap(e) {
  if (!this._ok()) return;
  if (this._moved > 6) { this._moved = 0; return; }
  const svg = this.$("#map"), k = this._k; let p;
  try { const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; p = pt.matrixTransform(svg.getScreenCTM().inverse()); } catch (err) { return; }
  let best = null, bd = 1e9;
  for (const h of k.hits) { const d = Math.hypot(h.x - p.x, h.y - p.y); if (d <= h.r && d < bd) { bd = d; best = h; } }
  if (!best) {
   this._with(() => {
    const pr = proj(k.style, k.layers), vis = k.F.rooms.filter(r => !r.out || k.layers.outdoor);
    const inPoly = (pp, x, y) => { let ins = false; for (let i = 0, j = pp.length - 1; i < pp.length; j = i++) { if ((pp[i][1] > y) !== (pp[j][1] > y) && x < (pp[j][0] - pp[i][0]) * (y - pp[i][1]) / (pp[j][1] - pp[i][1]) + pp[i][0]) ins = !ins; } return ins; };
    const order = vis.filter(r => !r.out).concat(vis.filter(r => r.out).sort((a, b) => k.F.area(a) - k.F.area(b)));
    const r = order.find(rr => rr.rects.some(q => inPoly(quad(pr.P, q, 0), p.x, p.y)));
    if (r) best = { kind: "room", ref: r };
   });
  }
  if (!best) { this._closePop(); return; }
  const html = this._with(() => this._popHTML(best));
  if (!html) { this._closePop(); return; }
  const pop = this.$("#pop"), mb = this.$("#mapbox").getBoundingClientRect();
  pop.innerHTML = html + `<button type="button" class="px" aria-label="${esc(TX[k.lang].close)}">${ICO.x}</button>`;
  pop.hidden = false;
  const pw = pop.offsetWidth, ph = pop.offsetHeight;
  let x = e.clientX - mb.left + 12, y = e.clientY - mb.top + 12;
  if (x + pw > mb.width - 8) x = Math.max(8, e.clientX - mb.left - pw - 12);
  if (y + ph > mb.height - 8) y = Math.max(8, mb.height - ph - 8);
  pop.style.left = x.toFixed(0) + "px"; pop.style.top = y.toFixed(0) + "px";
 }
 _closePop() { const p = this.$ && this.shadowRoot && this.$("#pop"); if (p) p.hidden = true; }
 _popHTML(hit) {
  const k = this._k, F = k.F, st = (this._hass && this._hass.states) || {}, now = Date.now(), V = Object.assign(this._liveView(), { live: this._k.live }) /* 0.37: visitors */, D = V.D;
  const roomName = rid => { const r = rid && F.byId[rid]; return r ? r.name : tx("roomUnknown"); };
  const rows = a => a.filter(Boolean).map(s => `<small>${esc(s)}</small>`).join("");
  if (hit.kind === "person") {
   const w = hit.ref, dev = w.dev === "watch" ? tx("devWatch") : w.dev === "tablet" ? tx("devTablet") : w.dev === "phone" ? tx("devPhone") : tx("devOther");
   const l = k.live; return `<b>${esc(w.name)}</b>` + rows([roomName(w.rid), dev, l && l.ts ? tx("seen", { a: agoTxt((now - l.ts) / 1000) }) : ""]);
  }
  if (hit.kind === "ble") {
   const g = hit.ref, first = g[0], rid = roomAtF(F, first.x, first.y);
   const names = g.slice(0, 8).map(d => (d.name || tx("bleDot")) + " · " + tx("g_" + d.group));
   return `<b>${esc(g.length > 1 ? tx("bleN", { n: g.length }) : (first.name || tx("bleDot")))}</b>` + rows(g.length > 1 ? [roomName(rid)].concat(names, g.length > 8 ? ["…"] : []) : [tx("g_" + first.group), roomName(rid)]);
  }
  if (hit.kind === "gw" || hit.kind === "blefix") { const d = hit.ref; return `<b>${esc(hit.kind === "gw" ? tx("gateway") : tx("blePlaced"))}</b>` + rows([d.id, roomName(roomAtF(F, d.x, d.y))]); }
  if (hit.kind === "mark") {
   const m = hit.ref, ms = D && D.marks[m.id], s = m.eid ? st[m.eid] : null, name = s && s.attributes && s.attributes.friendly_name ? String(s.attributes.friendly_name) : tx(m.k === "window" ? "window" : m.k === "gate" ? "gate" : "door");
   return `<b>${esc(name)}</b>` + rows([roomName(m.room), ms ? tx(ms.st === "open" ? "open" : ms.st === "tilt" ? "tilted" : "closed") : "", ms && ms.since ? tx("changed", { a: agoTxt((now - ms.since) / 1000) }) : ""]);
  }
  if (hit.kind === "ent") {
   const eid = hit.ref.eid, s = st[eid]; if (!s) return "";
   const at = s.attributes || {}, dom = eid.slice(0, eid.indexOf(".")), name = String(at.friendly_name || eid).slice(0, 80);
   let state = String(s.state).slice(0, 40);
   if (dom === "light") state = s.state === "on" ? tx("on") + (typeof at.brightness === "number" ? " · " + tx("brightness", { v: Math.round(clamp(at.brightness / 255, 0, 1) * 100) }) : "") : tx("off");
   else if (dom === "binary_sensor") state = at.device_class === "motion" ? tx(s.state === "on" ? "motion" : "noMotion") : s.state === "on" ? (own(ALARM_DC, at.device_class) ? tx("alarmOn") : tx("on")) : tx("off");
   else if (dom === "cover") state = typeof at.current_position === "number" ? tx("position", { v: clamp(Math.round(at.current_position), 0, 100) }) : tx(s.state === "closed" ? "closed" : "open");
   else if (dom === "media_player") state = s.state === "playing" ? tx("playing") : s.state === "off" ? tx("off") : tx("idle");
   else if (dom === "vacuum") state = s.state === "cleaning" ? tx("cleaning") : s.state === "docked" ? tx("docked") : state;
   else if (dom === "sensor") { const v = parseFloat(s.state); state = Number.isFinite(v) ? f1(v) + " " + String(at.unit_of_measurement || "").slice(0, 10) : state; }
   const since = Date.parse(s.last_changed);
   const tg = dom === "light" && (s.state === "on" || s.state === "off") ? `<button type="button" class="tg" data-tg="${esc(eid)}" aria-pressed="${s.state === "on"}">${glyph("bulb", 16, "currentColor") ? `<svg viewBox="0 0 16 16" aria-hidden="true">${glyph("bulb", 16)}</svg>` : ""}${esc(tx(s.state === "on" ? "switchOff" : "switchOn"))}</button>` : ""; /* 0.31: one tap switches the light */
   const lampRow = hit.ref.lamp ? tx("lampKind", { v: tx("lamp_" + hit.ref.lamp) }) : ""; /* 0.35: the lamp type in the popup */
   return `<b>${esc(name)}</b>` + rows([roomName(hit.ref.rid), lampRow, state, Number.isFinite(since) ? tx("changed", { a: agoTxt((now - since) / 1000) }) : ""]) + tg;
  }
  if (hit.kind === "room") {
   const r = hit.ref, R = RD(V, r.id), ppl = V.ppl.filter(w => w.rid === r.id).map(w => w.name);
   const open = F.marks.filter(m => m.room === r.id && D && D.marks[m.id] && D.marks[m.id].st !== "closed").length;
   const out = [];
   if (ppl.length) out.push(tx("people") + ": " + ppl.slice(0, 6).join(", "));
   if (R.lights.length) out.push(tx("lights") + ": " + (R.lightOn ? tx("on") + " · " + Math.round(R.bri * 100) + " %" : tx("off")));
   if (R.temp) out.push(tx("temp") + ": " + f1(R.temp.v) + "°" + (R.hum ? " · " + Math.round(R.hum.v) + " %" : ""));
   if (R.motion) { const a = motionAge(R.motion, V.now); out.push(R.motion.on ? tx("motion") : a < 1e8 ? tx("motion") + " " + agoTxt(a) : tx("noMotion")); }
   if (open) out.push(tx("openN", { n: open }));
   if (R.kw >= 0.3) out.push(tx("power") + ": " + tx("kw", { v: f1(R.kw) }));
   const al = D ? D.alarms.find(a => a.rid === r.id) : null; if (al) out.unshift(tx("alarmOnly", { a: tx(al.type) }));
   return `<b>${esc(r.name)}</b>` + rows(out.length ? out : [F.name]);
  }
  return "";
 }

 /* ---------- settings sheet ---------- */
 _openSheet(o) {
  const sh = this.$("#sheet"), card = this.$("#card"), gear = this.$("#gear");
  sh.hidden = !o; card.classList.toggle("sheetopen", o); gear.setAttribute("aria-expanded", o ? "true" : "false");
  if (o) { this._closePop(); this._syncSheet(); this._setTab(this._sheetTab); this.$("#tab-" + this._sheetTab).focus(); } else gear.focus();
  this._frame(true);
 }
 _setTab(t) {
  this._sheetTab = t === "lay" ? "lay" : "look";
  ["look", "lay"].forEach(n => { this.$("#tab-" + n).setAttribute("aria-selected", n === this._sheetTab ? "true" : "false"); this.$("#pane-" + n).hidden = n !== this._sheetTab; });
  if (this._sheetTab === "look") this._with(() => this._renderPreviews());
 }
 _syncSheet() {
  if (!this._built) return;
  const k = this._k, e = this._eff(), all = s0 => this.shadowRoot.querySelectorAll(s0), pr = (b, on) => b.setAttribute("aria-pressed", on ? "true" : "false");
  all(".scard").forEach(b => pr(b, b.dataset.s === k.sname));
  all("#mseg button").forEach(b => pr(b, b.dataset.m === k.color));
  all("#rseg button").forEach(b => pr(b, +b.dataset.r === k.rot));
  all("#dseg button").forEach(b => pr(b, b.dataset.d === k.view));
  all("#vseg button").forEach(b => pr(b, b.dataset.v === k.view));
  all("#oseg button").forEach(b => pr(b, (b.dataset.o === "cut") === k.openCut));
  all("#iseg button").forEach(b => pr(b, b.dataset.i === k.iconYaml));
  all("#shseg button").forEach(b => pr(b, (b.dataset.sh || null) === (k.shadowOv || null)));
  this.$("#glowsw").checked = !k.glowOff;
  this.$("#standsw").checked = k.stand; this.$("#d3opts").hidden = k.view !== "3d"; /* 0.46: only in 3D */
  all("#wseg button").forEach(b => pr(b, b.dataset.w === k.walls));
  all(".sw[data-l]").forEach(sw => { sw.checked = !!k.layers[sw.dataset.l]; });
  const onL = LAYKEYS.filter(l => k.layers[l]).sort().join(",");
  all("#presets button").forEach(b => pr(b, PRESETS[+b.dataset.p][1].slice().sort().join(",") === onL));
  const lo = this.$("#lay-lightsOn"); lo.checked = !!k.lightsOn; lo.disabled = !k.layers.lights; lo.closest(".lrow").classList.toggle("off", !k.layers.lights);
  const y = this._yamlText(); all("pre.yaml").forEach(p0 => { p0.textContent = y; });
  void e;
  if (!this.$("#sheet").hidden && this._sheetTab === "look") this._with(() => this._renderPreviews());
 }
 /* the style cards show the house in the current view (2D or 3D) */
 _renderPreviews() {
  if (!this._ok()) return;
  const k = this._k, mode = this._mode(), V = this._liveView(), lk0 = k.look, s = k.style;
  this.shadowRoot.querySelectorAll(".scard").forEach(b => {
   k.look = LOOKS[b.dataset.s] ? b.dataset.s : null; const c = tok(s, mode), L = Object.assign({}, k.layers, { chips: false }), sv = b.querySelector("svg"), vb = proj(s, L).vb;
   sv.setAttribute("viewBox", vb.join(" ")); sv.setAttribute("preserveAspectRatio", "xMidYMid meet"); sv.style.background = c.ground;
   sv.innerHTML = noGlow(renderStatic(s, c, L, "p" + b.dataset.s) + renderDyn(s, c, L, "p" + b.dataset.s, V));
  });
  k.look = lk0;
 }
}
/* tx with an explicit card context (for code paths outside a render) */
function tx2(k, key, v) { const p = X; X = k; try { return tx(key, v); } finally { X = p; } }

if (!customElements.get(CARD_TAG)) customElements.define(CARD_TAG, BifrostFloorCard);
window.customCards = window.customCards || [];
if (!window.customCards.some(c => c && c.type === CARD_TAG)) window.customCards.push({ type: CARD_TAG, name: "Bifrost Floor Card", preview: true, description: "Live floor plan from Bifrost: people, lights, doors, windows, alarms and protection. Five styles, settings in the card." });
console.info("%c BIFROST-FLOOR-CARD %c " + CARD_VERSION + " ", "background:#00e5ff;color:#03121a;font-weight:700", "background:#11141e;color:#eceef6");
})();
