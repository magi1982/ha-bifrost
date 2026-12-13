# Spec: Learning progress card (Lernfortschritt)

Size: M · UI: yes · Security-relevant: no (read only, no new input)

**Goal:** At the top of "Pattern recognition" one card shows since when Bifrost learns, how many sensor changes it collected today and in total, and when the last and the next learning run is.

**Not in scope:** no button "Learn now", no new HA entity (`sensor.bifrost_learning`), no "almost there" list, no "newly detected" list, no version bump, no CHANGELOG, no release.

**Reuse:** `learnCard(d)` in `static/index.html` (texts `lp_*`), data from `api/recognition` → `service.recognition_view()` → `brain.learn_status()`; `store.get_value("first_edge")`, `store.count_events_since()`, `service._last_learn`, `service.learning_running()`.

## Acceptance criteria
- K1 `api/recognition` → `learn` also has `events_today`, `events_total`, `kept_days`, `last_run`, `next_run`, `running`.
- K2 `events_today` counts from local midnight (time zone of the app, like the rest of Bifrost: `astimezone()`); `events_total` counts all stored sensor changes. Test with fixed time stamps just before and after midnight.
- K3 `next_run` = `last_run` + one constant `LEARN_EVERY` (6 h). The three old places use the same constant. Without a run, `next_run` is `null`.
- K4 The card "Learning progress" is the first card on "Pattern recognition", before Rhythm and Everyday life. Title, one hint line, rows with the value on the right (DESIGN.md §6).
- K5 A missing value shows "Unclear"/„Unklar“. While a run is going, "next learning run" shows "running now"/„läuft gerade“. Numbers are formatted for the language.
- K6 All new texts in TX.de and TX.en; words from GLOSSARY.md; `gui_check.py` finds no English in the German UI.
- K7 Light, dark, 390 px: no overflow, no horizontal scroll; at most 7 visible rows on the card (the 7 progress bars stay, folded in a `<details>`).
- K8 NEXT.md section "Idea · Learning progress" has the line "built on branch, waits for OK". `pytest`, `ruff`, `bandit` green.

## Decisions (standards chosen by Claude)
1. Word: GLOSSARY.md uses "event"/„Ereignis“ for something unusual Bifrost reports. The collected data are "sensor changes"/„Sensor-Änderungen“ (new glossary row).
2. The 7 progress bars and the "new" badge stay in the card, folded under "What Bifrost can already do" / „Was Bifrost schon kann“; a reached goal shows a check and the word "reached", the number is capped at the goal.
3. "Total" counts what is stored. Bifrost keeps sensor changes for `retention_days` (90); the row says "last 90 days".
4. "Today" = from local midnight.
5. `last_run` = `_last_learn` (memory only); after a restart the card shows "Unclear" until the first run (UX: simpler and honest).

## Taken from the UX check (plan)
- Dates, times and numbers use `LANG==="de"?"de-CH":"en-GB"`, never the browser default. A missing value shows the word "Unclear".
- Rows use the existing `.lgroup` → `.lrow` blocks (DESIGN.md §6); no own CSS, no inline pixel margins.
- Main number first: "Collected today". Then collected (last N days, from `kept_days`), learning since, last run, next run.
- "Next run": running now (icon + word) / soon (time already past) / time. Only "Unclear" without a run.
- Empty state (no sensor changes yet): one hint line, no button.
