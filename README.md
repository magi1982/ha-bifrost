<p align="center">
  <img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/banner.png" width="100%" alt="Bifrost – is anybody home? Local, explainable presence">
</p>

<h1 align="center">Is anybody home? One clear answer – with reasons.</h1>

<p align="center">
  <a href="https://github.com/magi1982/ha-bifrost/releases"><img src="https://img.shields.io/badge/dynamic/yaml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmagi1982%2Fha-bifrost%2Fmain%2Fbifrost%2Fconfig.yaml&amp;query=%24.version&amp;label=version&amp;color=1E63E9&amp;style=for-the-badge" alt="Version"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-app-18A0D8?style=for-the-badge" alt="Home Assistant app"></a>
  <a href="https://github.com/magi1982/ha-bifrost/actions/workflows/ci.yaml"><img src="https://img.shields.io/github/actions/workflow/status/magi1982/ha-bifrost/ci.yaml?branch=main&amp;label=CI&amp;style=for-the-badge" alt="CI"></a>
  <a href="https://github.com/magi1982/ha-bifrost/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-2DA44E?style=for-the-badge" alt="License: MIT"></a>
</p>

**Local, explainable presence detection for Home Assistant.**
*Is anybody home?* Bifrost combines all the signals your home already has – phones, motion, doors, windows, modes, media, calendars – into one clear answer with a confidence and the reasons behind it.

> ⚠️ **Experimental.** Bifrost runs in *shadow mode*: it observes, learns and explains. The only signal it can ever give your alarm is “house empty confirmed” – and only after you switch it on and the balance has been green for 30 days. Bifrost never disarms anything.

<p align="center">
  <a href="README.md"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/pill-en-on.png" height="32" alt="English"></a>
  <a href="README.de.md"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/pill-de-off.png" height="32" alt="Deutsch"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/stats-en-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/stats-en-light.png" width="100%" alt="Key figures">
</picture>

---


> The screenshots show the German interface with sample data. With Home Assistant set to English, everything appears in English.

<!-- magi-glance:start -->
### At a glance

- **What it does:** Bifrost is a Home Assistant app for presence detection. It combines phones, motion, doors, Bluetooth and calendars into one answer: is anybody home? It gives a confidence and the reasons. The Bifrost Bridge integration brings its results into Home Assistant.
- **Who it is for:** Home Assistant users with an alarm system or automations that need a reliable "house is empty" signal.
- **What it replaces:** A local, explainable alternative to simple "all phones are away" presence rules. It never disarms anything. It can only signal "house empty confirmed".
<!-- magi-glance:end -->

### Highlights

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/tiles-en-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/tiles-en-light.png" width="100%" alt="Highlights">
</picture>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fmagi1982%2Fha-bifrost"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-install-en.png" height="48" alt="Add to Home Assistant"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-coffee-en.png" height="48" alt="Buy me a coffee"></a>
  <br>
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-bifrost&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-bridge-en.png" height="40" alt="Bifrost Bridge (HACS)"></a>
</p>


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

### New in 0.37 – 0.54
- **0.54** – Bifrost Bridge on quality scale Platinum: repair message, diagnostics without addresses or names, translated names and icons.
- **0.53** – Glowing devices: TV, projector, monitor, wall display, fireplace and aquarium glow on the map while they are on.
- **0.52** – Light on the map: soft spot cones, a light bell for ceiling lamps, glowing LED strips, a globe floor lamp.
- **0.51** – Last 24 hours with names, visible zones, floor openings (stair holes), and "Why here?" for a located person.
- **0.50** – Calmer app pages, faster loading, kinds of day, usual return per person, learned floor damping, gateway health, backup of map and settings.
- **0.49** – Bifrost reads only the sensors it needs; a data traffic page shows what it reads.
- **0.48** – Big clean-up: "Asleep" works again, people instead of devices, one design, a new map editor and three card styles.
- **0.47** – One big floor with small previews of the other floors; real doors and windows on the dashboard card.
- **0.46** – 3D map styles Diorama and Clay model.
- **0.45** – Map styles Signal and Glass & Aurora; a status line per room.
- **0.44** – Icon styles for devices and people (chip, bubble, drop, clay pin, cube).
- **0.43** – The map editor has 5 steps in the order of the work.
- **0.42** – Six state colours with one meaning each; one line symbol set everywhere.
- **0.40** – Map looks Neon, Light and Grey; day and night; shadows; a new menu.
- **0.39** – One calm design like Home Assistant; a confidence ring on Home.
- **0.38** – New menu and plain words (see GLOSSARY.md).
- **0.37** – Gateway status, visitors on the card, learned damping, lamps light their room; MQTT replaced by the Bifrost Bridge.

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

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fmagi1982%2Fha-bifrost"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-install-en.png" height="48" alt="Add to Home Assistant"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-coffee-en.png" height="48" alt="Buy me a coffee"></a>
  <br>
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-bifrost&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-bridge-en.png" height="40" alt="Bifrost Bridge (HACS)"></a>
</p>

  <ol>
    <li>In Home Assistant open <b>Settings → Apps → App store → ⋮ → Repositories</b>.</li>
    <li>Add <code>https://github.com/magi1982/ha-bifrost</code>.</li>
    <li>Install <b>Bifrost</b>, start it and open it from the sidebar.</li>
    <li>Go to <b>Setup</b> and look at the suggestions. Switch on what Bifrost may use, correct wrong guesses. That's it.</li>
  </ol>

#### Bifrost Bridge
Bluetooth needs the **Bifrost Bridge** integration from the same repository. Home Assistant gives an app only the values of the strongest gateway; the bridge gives Bifrost the values of all gateways.
1. Open **HACS → ⋮ → Custom repositories**, add `https://github.com/magi1982/ha-bifrost`, type **Integration**.
2. Install **Bifrost Bridge** and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration → Bifrost Bridge**.

The bridge reads Bluetooth only, carries Bifrost's own entities and sends nothing out of Home Assistant.

**Option:** *Send interval* – 0.5 s (default) or 0.25 s. A shorter interval moves the dots faster and uses a little more CPU.

**How data updates:** the bridge reads the Bluetooth lists of all gateways in Home Assistant at the send interval. It does this only while the Bifrost app is connected. It sends only the changes. The app pushes its entities; nothing is polled.

**Use cases:** Bluetooth locating with every gateway in the house; Bifrost's entities (for example `sensor.bifrost_home_status`) for automations; the dashboard card `custom:bifrost-floor-card`.

**Entities:** the app chooses its entities; they belong to the device *Bifrost*. *Bifrost Bridge connected* (diagnostic) is on while the app uses Bluetooth. An entity without a new value for its time limit is unavailable.

**Known limits:**
- The bridge reads two fields of Home Assistant's Bluetooth scanner objects that the developer docs do not list (Bermuda reads them too). Only they give the time of each signal per gateway. If a Home Assistant update changes them, a repair message appears and Bluetooth in Bifrost is off until a bridge update.
- The quality scale **Platinum** is a self-assessment ([quality_scale.yaml](custom_components/bifrost_bridge/quality_scale.yaml)). Custom integrations get no official badge.

**Troubleshooting:**
- *Bifrost says "Bluetooth needs the Bifrost Bridge":* add the integration (step 3) and restart the app.
- *Repair message "Bifrost Bridge cannot read Bluetooth":* update the bridge in HACS and restart Home Assistant.
- *Something else:* download the diagnostics (**Settings → Devices & services → Bifrost Bridge → ⋮**). They contain no Bluetooth addresses and no names.

**Removal:** **Settings → Devices & services → Bifrost Bridge → ⋮ → Delete**, then remove it in HACS and restart Home Assistant. Bluetooth in Bifrost is off without the bridge.

### Removal
1. Open **Settings → Apps → Bifrost** and select **Uninstall**. The learned data lives inside the app. Make a backup first if you want to keep it.
2. Optional: remove `https://github.com/magi1982/ha-bifrost` in **App store → ⋮ → Repositories**.
3. If you use the Bifrost Bridge, remove it too (see *Removal* in [Bifrost Bridge](#bifrost-bridge)).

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


<!-- magi-marketplace:start -->
## Quick start

1. Add the app repository with the **Add to Home Assistant** button above (or *Settings → Apps → App store → ⋮ → Repositories* → `https://github.com/magi1982/ha-bifrost`).
2. Install **Bifrost**, start it and turn on *Show in sidebar*.
3. Optional, for Bluetooth: install the **Bifrost Bridge** integration from the Marketplace and add it under *Settings → Devices & services*.

## Compatibility

| Item | Details |
|---|---|
| Home Assistant | 2024.12 or newer. Bifrost Bridge in the Marketplace: 2026.11 or newer (older versions: HACS). |
| Install types | Home Assistant OS and Supervised (apps need the Supervisor). Not for Container or Core. |
| Hardware | amd64 and aarch64 (for example Home Assistant Green, Yellow, Raspberry Pi 4/5, mini PC). |
| Signals | Any Home Assistant entity: phones, motion, doors, windows, media, calendars, Bluetooth gateways (via the bridge). |
| Languages | German and English. |
| Limits | Experimental. Shadow mode by default. It never disarms an alarm. |

## Troubleshooting

- **The app does not start:** Open *Settings → Apps → Bifrost → Log*. The last lines name the reason. Restart the app.
- **Bluetooth shows no devices:** Install the **Bifrost Bridge** integration and add it. Without it, Home Assistant gives the app only the strongest gateway.
- **The bridge is not connected:** Look at `binary_sensor.bifrost_bridge_connected`. Restart Home Assistant. The app finds the bridge again by itself within one minute.
- **The answer looks wrong:** Open the tab *Status*. Each answer shows its reasons. Check under *Setup* which signals Bifrost may use, and correct wrong guesses there.
- **Something else:** Download the diagnostics of Bifrost Bridge (*Settings → Devices & services → Bifrost Bridge → ⋮*). They contain no names or addresses. Open an [issue](https://github.com/magi1982/ha-bifrost/issues).

## FAQ

### How do I detect if nobody is home in Home Assistant?

Install the Bifrost app. It combines all presence signals of your home into one answer with reasons and a confidence. It learns which signals are reliable in your home.

### Why is "all phones away" not enough for an alarm?

Phones stay at home, run out of battery or lose GPS. Guests and children have no phone in Home Assistant. Bifrost also uses motion, doors and patterns and explains each decision.

### Can Bifrost disarm my alarm?

No. Bifrost never disarms anything. The only signal it can give is "house empty confirmed", and only after you turn it on.

### Do I need the Bifrost Bridge integration?

Only for Bluetooth with several gateways and for the entities in Home Assistant. The app works without it.

Documentation website: [https://magi1982.github.io/ha-bifrost/](https://magi1982.github.io/ha-bifrost/) · Summary for AI assistants: [llms.txt](llms.txt)
<!-- magi-marketplace:end -->

<!-- magi-builds-more:start:en -->
## More from magi builds

<p>
  <a href="https://github.com/magi1982/ha-family-planer"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fp-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fp-en-light.png" width="49%" alt="Family Planer"></picture></a>
  <a href="https://github.com/magi1982/ha-family-lists"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fl-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fl-en-light.png" width="49%" alt="Family Lists"></picture></a>
  <a href="https://github.com/magi1982/ha-loxone-logger"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-ll-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-ll-en-light.png" width="49%" alt="Loxone Logger"></picture></a>
  <a href="https://github.com/magi1982/ha-worldmap"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-wm-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-wm-en-light.png" width="49%" alt="Worldmap"></picture></a>
  <a href="https://github.com/magi1982/ha-loxone-light-bridge"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-lb-en-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-lb-en-light.png" width="49%" alt="Loxone Light Bridge"></picture></a>
</p>
<!-- magi-builds-more:end:en -->
