<p align="center">
  <img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/banner.de.png" width="100%" alt="Bifrost – ist jemand daheim? Lokal und erklärbar">
</p>

<h1 align="center">Ist jemand daheim? Eine klare Antwort – mit Gründen.</h1>

<p align="center">
  <a href="https://github.com/magi1982/ha-bifrost/releases"><img src="https://img.shields.io/badge/dynamic/yaml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmagi1982%2Fha-bifrost%2Fmain%2Fbifrost%2Fconfig.yaml&amp;query=%24.version&amp;label=version&amp;color=1E63E9&amp;style=for-the-badge" alt="Version"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-app-18A0D8?style=for-the-badge" alt="Home Assistant app"></a>
  <a href="https://github.com/magi1982/ha-bifrost/actions/workflows/ci.yaml"><img src="https://img.shields.io/github/actions/workflow/status/magi1982/ha-bifrost/ci.yaml?branch=main&amp;label=CI&amp;style=for-the-badge" alt="CI"></a>
  <a href="https://github.com/magi1982/ha-bifrost/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-2DA44E?style=for-the-badge" alt="License: MIT"></a>
</p>

**Lokale, erklärbare Anwesenheitserkennung für Home Assistant.**
*Ist jemand daheim?* Bifrost verbindet alle Signale, die dein Haus schon hat – Handys, Bewegung, Türen, Fenster, Modi, Medien, Kalender – zu einer klaren Antwort, mit einer Sicherheit und den Gründen dafür.

> ⚠️ **Experimentell.** Bifrost läuft im *Schattenbetrieb*: Es beobachtet, lernt und erklärt. Das einzige Signal, das es je an deine Alarmanlage geben kann, ist «Haus leer bestätigt» – und erst, wenn du es einschaltest und die Freigabe 30 Tage grün war. Bifrost entschärft nie etwas.

<p align="center">
  <a href="README.md"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/pill-en-off.png" height="32" alt="English"></a>
  <a href="README.de.md"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/pill-de-on.png" height="32" alt="Deutsch"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/stats-de-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/stats-de-light.png" width="100%" alt="Zahlen">
</picture>

---

> Die Bilder zeigen die deutsche Oberfläche mit Beispieldaten.

<!-- magi-glance:start -->
### Auf einen Blick

- **Was es macht:** Bifrost ist eine Home-Assistant-App zur Anwesenheitserkennung. Sie verbindet Handys, Bewegung, Türen, Bluetooth und Kalender zu einer Antwort: Ist jemand zu Hause? Sie nennt eine Sicherheit und die Gründe. Die Integration Bifrost Bridge bringt die Ergebnisse nach Home Assistant.
- **Für wen:** Home-Assistant-Nutzer mit einer Alarmanlage oder Automationen, die ein zuverlässiges Signal «Haus ist leer» brauchen.
- **Was es ersetzt:** Eine lokale, erklärbare Alternative zu einfachen Regeln wie «alle Handys sind weg». Bifrost entschärft nie etwas. Es kann nur «Haus leer bestätigt» melden.
<!-- magi-glance:end -->

### Das Wichtigste

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/tiles-de-dark.png">
  <img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/tiles-de-light.png" width="100%" alt="Das Wichtigste">
</picture>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fmagi1982%2Fha-bifrost"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-install-de.png" height="48" alt="Zu Home Assistant hinzufügen"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-coffee-de.png" height="48" alt="Kaffee spendieren"></a>
  <br>
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-bifrost&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-bridge-de.png" height="40" alt="Bifrost Bridge (HACS)"></a>
</p>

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

### Neu in 0.37 – 0.54
- **0.54** – Bifrost Bridge auf Qualitätsstufe Platinum: Reparatur-Meldung, Diagnose ohne Adressen und Namen, übersetzte Namen und Symbole.
- **0.53** – Leuchtende Geräte: TV, Beamer, Monitor, Wandbildschirm, Cheminée und Aquarium leuchten auf der Karte, solange sie an sind.
- **0.52** – Licht auf der Karte: weiche Spot-Kegel, eine Lichtglocke für Deckenlampen, leuchtende LED-Streifen, eine Kugel-Stehleuchte.
- **0.51** – Letzte 24 Stunden mit Namen, sichtbare Zonen, Bodenöffnungen (Treppenlöcher) und «Warum hier?» für eine geortete Person.
- **0.50** – Ruhigere App-Seiten, schnelleres Laden, Arten von Tagen, übliche Heimkehr pro Person, gelernte Dämpfung pro Stockwerk, Gateway-Zustand, Sicherung von Karte und Einstellungen.
- **0.49** – Bifrost liest nur die Sensoren, die es braucht; eine Seite «Datenverkehr» zeigt, was es liest.
- **0.48** – Grosses Aufräumen: «Schläft» geht wieder, Personen statt Geräte, ein Design, ein neuer Karten-Editor und drei Kartenstile.
- **0.47** – Ein grosses Stockwerk mit kleinen Vorschauen der anderen; echte Türen und Fenster auf der Dashboard-Karte.
- **0.46** – 3D-Kartenstile Diorama und Tonmodell.
- **0.45** – Kartenstile Signal und Glas & Aurora; eine Statuszeile pro Raum.
- **0.44** – Symbolstile für Geräte und Personen (Chip, Blase, Tropfen, Ton-Pin, Würfel).
- **0.43** – Der Karten-Editor hat 5 Schritte in der Reihenfolge der Arbeit.
- **0.42** – Sechs Zustandsfarben mit je einer Bedeutung; ein Linien-Symbolsatz überall.
- **0.40** – Kartenlooks Neon, Hell und Grau; Tag und Nacht; Schatten; ein neues Menü.
- **0.39** – Ein ruhiges Design wie Home Assistant; ein Sicherheitsring auf der Startseite.
- **0.38** – Neues Menü und einfache Wörter (siehe GLOSSARY.md).
- **0.37** – Gateway-Status, Besuch auf der Karte, gelernte Dämpfung, Lampen beleuchten ihren Raum; MQTT ersetzt durch die Bifrost Bridge.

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

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fmagi1982%2Fha-bifrost"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-install-de.png" height="48" alt="Zu Home Assistant hinzufügen"></a>
  <a href="https://buymeacoffee.com/magibuilds"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-coffee-de.png" height="48" alt="Kaffee spendieren"></a>
  <br>
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=magi1982&repository=ha-bifrost&category=integration"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/btn-bridge-de.png" height="40" alt="Bifrost Bridge (HACS)"></a>
</p>

  <ol>
    <li>In Home Assistant <b>Einstellungen → Apps → App Store → ⋮ → Repositories</b> öffnen.</li>
    <li><code>https://github.com/magi1982/ha-bifrost</code> hinzufügen.</li>
    <li><b>Bifrost</b> installieren, starten und über die Seitenleiste öffnen.</li>
    <li>Im Tab <b>Setup</b> die Vorschläge prüfen, freigeben oder korrigieren. Fertig.</li>
  </ol>

#### Bifrost Bridge
Bluetooth braucht die Integration **Bifrost Bridge** aus demselben Repository. Home Assistant gibt einer App nur die Werte des stärksten Gateways; die Bridge gibt Bifrost die Werte aller Gateways.
1. Öffne **HACS → ⋮ → Benutzerdefinierte Repositories**, füge `https://github.com/magi1982/ha-bifrost` hinzu, Typ **Integration**.
2. Installiere **Bifrost Bridge** und starte Home Assistant neu.
3. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Bifrost Bridge**.

Die Bridge liest Bluetooth nur, trägt die Entitäten von Bifrost und sendet nichts aus Home Assistant hinaus.

**Option:** *Sendeintervall* – 0,5 s (Standard) oder 0,25 s. Ein kürzeres Intervall bewegt die Punkte schneller und braucht etwas mehr CPU.

**Wie Daten aktualisiert werden:** Die Bridge liest im Sendeintervall die Bluetooth-Listen aller Gateways in Home Assistant. Sie macht das nur, solange die Bifrost-App verbunden ist. Sie sendet nur die Änderungen. Die App schickt ihre Entitäten selbst; nichts wird abgefragt.

**Anwendungsfälle:** Bluetooth-Ortung mit jedem Gateway im Haus; die Entitäten von Bifrost (zum Beispiel `sensor.bifrost_home_status`) für Automationen; die Dashboard-Karte `custom:bifrost-floor-card`.

**Entitäten:** Die App wählt ihre Entitäten; sie gehören zum Gerät *Bifrost*. *Bifrost Bridge verbunden* (Diagnose) ist an, solange die App Bluetooth nutzt. Eine Entität ohne neuen Wert in ihrer Frist ist nicht verfügbar.

**Bekannte Grenzen:**
- Die Bridge liest zwei Felder der Bluetooth-Scanner-Objekte von Home Assistant, die nicht in der Entwickler-Doku stehen (Bermuda liest sie auch). Nur sie geben die Zeit jedes Signals pro Gateway. Ändert ein Home-Assistant-Update sie, erscheint eine Reparatur-Meldung. Bluetooth in Bifrost ist dann aus, bis eine neue Bridge kommt.
- Die Qualitätsstufe **Platinum** ist eine Selbsteinschätzung ([quality_scale.yaml](custom_components/bifrost_bridge/quality_scale.yaml)). Eigene Integrationen bekommen kein offizielles Abzeichen.

**Hilfe bei Problemen:**
- *Bifrost meldet „Bluetooth braucht die Bifrost Bridge“:* Füge die Integration hinzu (Schritt 3) und starte die App neu.
- *Reparatur-Meldung „Bifrost Bridge kann Bluetooth nicht lesen“:* Aktualisiere die Bridge in HACS und starte Home Assistant neu.
- *Etwas anderes:* Lade die Diagnose herunter (**Einstellungen → Geräte & Dienste → Bifrost Bridge → ⋮**). Sie enthält keine Bluetooth-Adressen und keine Namen.

**Entfernen:** **Einstellungen → Geräte & Dienste → Bifrost Bridge → ⋮ → Löschen**, dann in HACS entfernen und Home Assistant neu starten. Ohne Bridge ist Bluetooth in Bifrost aus.

### Entfernen
1. **Einstellungen → Apps → Bifrost** öffnen und **Deinstallieren** wählen. Das Gelernte liegt in der App. Mach vorher ein Backup, wenn du es behalten willst.
2. Optional: `https://github.com/magi1982/ha-bifrost` unter **App Store → ⋮ → Repositories** entfernen.
3. Nutzt du die Bifrost Bridge, entferne sie auch (siehe *Entfernen* bei [Bifrost Bridge](#bifrost-bridge-1)).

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

<!-- magi-marketplace:start -->
## Schnellstart

1. Füge das App-Repository mit dem Knopf **Zu Home Assistant hinzufügen** oben hinzu (oder *Einstellungen → Apps → App Store → ⋮ → Repositories* → `https://github.com/magi1982/ha-bifrost`).
2. Installiere **Bifrost**, starte die App und schalte *In Seitenleiste anzeigen* ein.
3. Optional, für Bluetooth: Installiere die Integration **Bifrost Bridge** im Marketplace und füge sie unter *Einstellungen → Geräte & Dienste* hinzu.

## Kompatibilität

| Punkt | Details |
|---|---|
| Home Assistant | 2024.12 oder neuer. Bifrost Bridge im Marketplace: ab 2026.11 (ältere Versionen: HACS). |
| Installationsarten | Home Assistant OS und Supervised (Apps brauchen den Supervisor). Nicht für Container oder Core. |
| Hardware | amd64 und aarch64 (zum Beispiel Home Assistant Green, Yellow, Raspberry Pi 4/5, Mini-PC). |
| Signale | Jede Home-Assistant-Entität: Handys, Bewegung, Türen, Fenster, Medien, Kalender, Bluetooth-Gateways (über die Bridge). |
| Sprachen | Deutsch und Englisch. |
| Grenzen | Experimentell. Standardmässig im Schattenmodus. Bifrost entschärft nie eine Alarmanlage. |

## Hilfe bei Problemen

- **Die App startet nicht:** Öffne *Einstellungen → Apps → Bifrost → Protokoll*. Die letzten Zeilen nennen den Grund. Starte die App neu.
- **Bluetooth zeigt keine Geräte:** Installiere die Integration **Bifrost Bridge** und füge sie hinzu. Ohne sie gibt Home Assistant der App nur das stärkste Gateway.
- **Die Bridge ist nicht verbunden:** Schau dir `binary_sensor.bifrost_bridge_connected` an. Starte Home Assistant neu. Die App findet die Bridge innerhalb einer Minute selbst wieder.
- **Die Antwort scheint falsch:** Öffne den Tab *Status*. Jede Antwort zeigt ihre Gründe. Prüfe unter *Setup*, welche Signale Bifrost nutzen darf, und korrigiere dort falsche Vermutungen.
- **Etwas anderes:** Lade die Diagnose von Bifrost Bridge herunter (*Einstellungen → Geräte & Dienste → Bifrost Bridge → ⋮*). Sie enthält keine Namen oder Adressen. Öffne ein [Issue](https://github.com/magi1982/ha-bifrost/issues).

## Häufige Fragen

### Wie erkenne ich in Home Assistant, dass niemand zu Hause ist?

Installiere die App Bifrost. Sie verbindet alle Anwesenheits-Signale deines Hauses zu einer Antwort mit Gründen und einer Sicherheit. Sie lernt, welche Signale in deinem Haus zuverlässig sind.

### Warum reicht «alle Handys weg» nicht für eine Alarmanlage?

Handys bleiben zu Hause, der Akku ist leer oder GPS fehlt. Gäste und Kinder haben kein Handy in Home Assistant. Bifrost nutzt auch Bewegung, Türen und Muster und erklärt jede Entscheidung.

### Kann Bifrost meine Alarmanlage entschärfen?

Nein. Bifrost entschärft nie etwas. Das einzige Signal ist «Haus leer bestätigt», und nur wenn du es einschaltest.

### Brauche ich die Integration Bifrost Bridge?

Nur für Bluetooth mit mehreren Gateways und für die Entitäten in Home Assistant. Die App funktioniert auch ohne.

Dokumentation als Webseite: [https://magi1982.github.io/ha-bifrost/](https://magi1982.github.io/ha-bifrost/) · Zusammenfassung für KI-Assistenten: [llms.txt](llms.txt)
<!-- magi-marketplace:end -->

<!-- magi-builds-more:start:de -->
## Mehr von magi builds

<p>
  <a href="https://github.com/magi1982/ha-family-planer"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fp-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fp-de-light.png" width="49%" alt="Family Planer"></picture></a>
  <a href="https://github.com/magi1982/ha-family-lists"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fl-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-fl-de-light.png" width="49%" alt="Family Lists"></picture></a>
  <a href="https://github.com/magi1982/ha-loxone-logger"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-ll-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-ll-de-light.png" width="49%" alt="Loxone Logger"></picture></a>
  <a href="https://github.com/magi1982/ha-worldmap"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-wm-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-wm-de-light.png" width="49%" alt="Worldmap"></picture></a>
  <a href="https://github.com/magi1982/ha-loxone-light-bridge"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-lb-de-dark.png"><img src="https://raw.githubusercontent.com/magi1982/ha-bifrost/main/docs/images/readme/more-lb-de-light.png" width="49%" alt="Loxone Light Bridge"></picture></a>
</p>
<!-- magi-builds-more:end:de -->
