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

> **App and bridge.** Bifrost is a Home Assistant **app**. The app is the main part. This repository also holds the **Bifrost Bridge** integration, an optional extra. HACS installs only the bridge.
> - **The bridge needs the Bifrost app and Home Assistant OS or Supervised.** Apps run only there. Without the app, the bridge has no data: no Bifrost entities, and the dashboard card stays empty.
> - **The app works without the bridge.** Then Bluetooth locating is off. Its entities are simple states without a unique ID. There is no dashboard card.
>
> Install the app first. Then add the bridge. Details: [App and bridge](#app-and-bridge).

> ⚠️ **Experimental.** Bifrost runs in *shadow mode*: it observes, learns and explains. The only signal it can ever give your alarm is “house empty confirmed” – and only after you switch it on and the balance has been green for 30 days. Bifrost never disarms anything. The Bifrost Bridge only reads and controls nothing.

<p align="center">
  <a href="https://github.com/magi1982/ha-bifrost/blob/main/README.md"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/pill-en-on.png" height="32" alt="English"></a>
  <a href="https://github.com/magi1982/ha-bifrost/blob/main/README.de.md"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/pill-de-off.png" height="32" alt="Deutsch"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/stats-en-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/stats-en-light.png" width="100%" alt="Key figures">
</picture>

---


> The screenshots show the German interface with sample data. With Home Assistant set to English, everything appears in English.

<!-- magi-glance:start -->
### At a glance

- **What it does:** Bifrost is a Home Assistant app for presence detection. It combines phones, motion, doors, Bluetooth and calendars into one answer: is anybody home? It gives a confidence and the reasons. The optional Bifrost Bridge integration brings its results into Home Assistant. The bridge needs the app.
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
6. **Finds the daily rhythm (since 1.0).** Bifrost sees every passage through an entrance: the direction comes from the order of the sensors at the door, the person from the phone that comes or goes. Passages that repeat at the same time on several days become a rhythm, for example "workdays 07:05 out through the garage". Patterns → Coming & going shows them in a 24-hour chart. Every rhythm can become `binary_sensor.bifrost_transit_…` (on while the rhythm is expected and has not happened yet today). Short motion without a second sensor nearby (mice, a draft) never counts as a person. Mark adults under People: `binary_sensor.bifrost_kids_alone` turns on when every adult is away and somebody is still home.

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

### App and bridge

| | Bifrost app (main part) | Bifrost Bridge (optional) |
|---|---|---|
| Install from | App store (app repository) | HACS (integration) |
| Does | Pattern recognition, house map, evaluation and the answer *home / asleep / away* with reasons | Reads Bluetooth of all gateways for the app (read only). Creates Bifrost's entities in Home Assistant. Brings the dashboard card `custom:bifrost-floor-card`. |
| Works alone | Yes. No Bluetooth locating, simple entities, no dashboard card. | No. Without the app it has no data. |

```mermaid
flowchart LR
  G[Bluetooth gateways] -->|values of all gateways| B[Bifrost Bridge]
  B -->|Bluetooth| A[Bifrost app]
  A -->|entities, map, dots| B
  B --> E[Entities in Home Assistant]
  B --> C[Dashboard card]
```

#### Dashboard card (needs the bridge)
Add a card with this YAML. Change the look with the gear in the card.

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

#### Changes per version
All changes per version are in the [changelog](https://github.com/magi1982/ha-bifrost/blob/main/CHANGELOG.md).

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

**Step 1 – the app (required):**

  <ol>
    <li>In Home Assistant open <b>Settings → Apps → App store → ⋮ → Repositories</b>.</li>
    <li>Add <code>https://github.com/magi1982/ha-bifrost</code>.</li>
    <li>Install <b>Bifrost</b>, start it and open it from the sidebar.</li>
    <li>Go to <b>Setup</b> and look at the suggestions. Switch on what Bifrost may use, correct wrong guesses. That's it.</li>
  </ol>

#### Bifrost Bridge
**Requires the Bifrost app and Home Assistant OS or Supervised.** Step 2 – optional, recommended. The bridge alone does nothing.

The bridge checks this during setup:
- Without the Supervisor (Container, Core), the setup stops with a message.
- Without the app, or with a stopped app, the setup shows a link to the app. You can continue and install the app later.
- The dashboard card shows "Needs the Bifrost app" until the app is connected.

Bluetooth locating, real entities and the dashboard card need the **Bifrost Bridge** integration from the same repository. Home Assistant gives an app only the values of the strongest gateway; the bridge gives Bifrost the values of all gateways.
1. Open **HACS** and search for **Bifrost Bridge**. If HACS does not find it, open **HACS → ⋮ → Custom repositories**, add `https://github.com/magi1982/ha-bifrost`, type **Integration**.
2. Install **Bifrost Bridge** and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration → Bifrost Bridge**.

The bridge reads Bluetooth only, carries Bifrost's own entities and sends nothing out of Home Assistant.

**Option:** *Send interval* – 0.5 s (default) or 0.25 s. A shorter interval moves the dots faster and uses a little more CPU.

**Option:** *Names on the card for all users* – on (default). Off: only administrators see the names of people, visitors and Bluetooth devices on the dashboard card. Other users see the dots without names.

**How data updates:** the bridge reads the Bluetooth lists of all gateways in Home Assistant at the send interval. It does this only while the Bifrost app is connected. It sends only the changes. The app pushes its entities; nothing is polled.

**Use cases:** Bluetooth locating with every gateway in the house; Bifrost's entities (for example `sensor.bifrost_home_status`) for automations; the dashboard card `custom:bifrost-floor-card`.

**Entities:** the app chooses its entities; they belong to the device *Bifrost*. *Bifrost Bridge connected* (diagnostic) is on while the app uses Bluetooth. An entity without a new value for its time limit is unavailable.

**Known limits:**
- The bridge reads two fields of Home Assistant's Bluetooth scanner objects that the developer docs do not list (Bermuda reads them too). Only they give the time of each signal per gateway. If a Home Assistant update changes them, a repair message appears and Bluetooth in Bifrost is off until a bridge update.
- The quality scale **Platinum** is a self-assessment ([quality_scale.yaml](https://github.com/magi1982/ha-bifrost/blob/main/custom_components/bifrost_bridge/quality_scale.yaml)). Custom integrations get no official badge.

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
Everything stays in your home. No cloud, no telemetry, no dependencies outside the Python standard library. The UI is only reachable through Home Assistant (Ingress) and only for administrators, and the app runs with its own AppArmor profile (security rating 8 of 8). See [SECURITY.md](https://github.com/magi1982/ha-bifrost/blob/main/SECURITY.md).

### Roadmap
Backtests on real data and the release gate on real data, then the signal to the alarm system (1.0). Loxone read-only connector for alarm state and NFC users. See [NEXT.md](https://github.com/magi1982/ha-bifrost/blob/main/NEXT.md).

---


<!-- magi-marketplace:start -->
## Quick start

1. Add the app repository with the **Add to Home Assistant** button above (or *Settings → Apps → App store → ⋮ → Repositories* → `https://github.com/magi1982/ha-bifrost`).
2. Install **Bifrost**, start it and turn on *Show in sidebar*.
3. Optional, recommended: install the **Bifrost Bridge** integration (Marketplace or HACS) and add it under *Settings → Devices & services*. It gives Bluetooth locating, real entities and the dashboard card.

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
- **Bluetooth shows no devices:** Install the **Bifrost Bridge** integration and add it. Without it, Bluetooth in Bifrost is off.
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

No, it is optional. The bridge gives Bluetooth locating with all gateways, real entities with a unique ID and the dashboard card. The app works without it.

### Can I use only the Bifrost Bridge?

No. The bridge needs the Bifrost app and Home Assistant OS or Supervised. Without the app, it has no entities, and the dashboard card stays empty. Install the app first.

Documentation website: [https://magi1982.github.io/ha-bifrost/](https://magi1982.github.io/ha-bifrost/) · Summary for AI assistants: [llms.txt](https://github.com/magi1982/ha-bifrost/blob/main/llms.txt)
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
