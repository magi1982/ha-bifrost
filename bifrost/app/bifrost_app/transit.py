"""1.0 Transits – every passage through an entrance, its direction, the person and the daily rhythm (pure logic).

Why a new module: the old door profile asked "was the house quiet before / after the door?". In a family home
somebody is almost always inside, so almost every opening became "opened from inside" and no routine was ever
found. A transit looks at the ORDER of the sensors right at the door instead:

* **Noise pulses** – a motion pulse shorter than ``PULSE_S`` with no other motion sensor within ``ISOLATION_S``
  is no person (mice, rats, insects, a heating draft). Such pulses never count for a transit or a pattern.
* **Openings** – one passage = one opening. A door that opens again within ``REOPEN_S`` after it closed is the same
  passage (a flapping gate contact, a door that bounces). Contacts named "closed / geschlossen" are read inverted.
  Doorbells, access readers and "is open" status lamps are never doors.
* **Direction** – every sensor has a rank: outside 0, transition (garage, porch) 1, inside 2. The last sensor before
  the opening and the first one after it decide: rank up = entry, rank down = exit, inside → inside = only from
  inside. A granted access (NFC, keypad, fingerprint) at the same door right before it opens is outside evidence.
* **Chains** – gate then garage door (or the other way) within ``CHAIN_S`` in the same direction is ONE transit.
* **Person** – a tracker that turns home shortly after an entry, or away shortly after an exit, names the person.
* **Routines** – transits of the same door, direction and kind of day that repeat at a similar time on several
  days become a routine ("weekdays 06:45 out through the garage – mostly Anna").

Nothing here needs names, rooms or the owner's help; it works in any house that has a door contact and a motion
sensor on each side (or an access reader outside).
"""

from __future__ import annotations

import bisect
import hashlib
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta

PULSE_S = 15  # a motion "on" shorter than this …
ISOLATION_S = 90  # … with no other motion sensor within this time is a noise pulse
REOPEN_S = 180  # a door must have been closed this long before a new opening counts as a new passage
WINDOW_S = 90  # sensors this close to the opening tell the direction
LATER_S = 300  # an inside sensor at the door this long after an opening from inside = nobody went out
ACCESS_BEFORE_S = 30  # a granted access this long before the opening = somebody stood outside
ACCESS_AFTER_S = 3
CHAIN_S = 300  # gate + garage door in the same direction within 5 min = one transit
ARRIVE_S = (-120, 360)  # tracker turns home this many seconds around an entry
LEAVE_S = (0, 1200)  # tracker turns away up to 20 min after an exit (phones are slow to leave the Wi-Fi)
ROUTINE_GAP_MIN = 45  # transits further apart than this (minutes of the day) are two different routines
ROUTINE_MIN_SEEN = 4
ROUTINE_MIN_DAYS = 3
ROUTINE_MAX_SPREAD_MIN = 90  # a wider middle half is split at its biggest gap; what stays wider is no routine
KEEP_DAYS = 28

RANK = {"outside": 0, "transition": 1, "inside": 2}
ENTRY, EXIT, INSIDE_ONLY, DOOR_USED, UNKNOWN = "entry", "exit", "inside_only", "door_used", "unknown"

BELL_WORDS = ("klingel", "bell", "ring", "sonnerie", "campanello")
ACCESS_WORDS = ("zutritt", "access", "nfc", "keypad", "fingerprint", "fingerabdruck", "code_ok", "granted", "berechtigt")
STATUS_WORDS = ("_offen", " offen", "is_open", "_open_", "status", "warnung", "warning", "alarm")
CLOSED_WORDS = ("geschlossen", "closed", "_zu", " zu")
WORD_SPLIT = str.maketrans({c: " " for c in "_.-:/()"})


def _t(v) -> datetime:  # noqa: ANN001
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def _text(eid: str, meta: dict) -> str:
    return f"{eid} {meta.get('name') or ''}".lower()


def is_bell(eid: str, meta: dict) -> bool:
    return any(w in _text(eid, meta) for w in BELL_WORDS)


def is_access(eid: str, meta: dict) -> bool:
    """A sensor that says "access granted" (NFC, keypad, fingerprint) – never a door, but outside evidence."""
    return eid.startswith("binary_sensor.") and any(w in _text(eid, meta) for w in ACCESS_WORDS) and not is_bell(eid, meta)


def is_status_lamp(eid: str, meta: dict) -> bool:
    """A "garage is open" lamp from another system: it repeats a contact Bifrost already sees."""
    return any(w in _text(eid, meta) + " " for w in STATUS_WORDS)


def is_inverted(eid: str, meta: dict) -> bool:
    """A contact that is ON while the door is CLOSED ("Garagentor geschlossen")."""
    return any(w in _text(eid, meta) for w in CLOSED_WORDS)


def not_a_door(eid: str, meta: dict) -> bool:
    return is_bell(eid, meta) or is_access(eid, meta) or is_status_lamp(eid, meta)


# --- 1. noise pulses ----------------------------------------------------------------------------
def noise_pulses(events: list[dict], motions: set[str]) -> tuple[set[tuple[str, str]], dict[str, int]]:
    """(entity, ts) of every motion "on" that is a noise pulse, and the count per sensor."""
    seq: dict[str, list[tuple[datetime, str, str]]] = defaultdict(list)
    for e in events:
        if e.get("entity_id") in motions and e.get("kind") in ("on", "off"):
            seq[e["entity_id"]].append((_t(e["ts"]), e["kind"], str(e["ts"])))
    ons: list[tuple[datetime, str, str]] = []
    dur: dict[tuple[str, str], float] = {}
    for eid, s in seq.items():
        s.sort()
        for i, (t, k, raw) in enumerate(s):
            if k != "on":
                continue
            ons.append((t, eid, raw))
            nxt = next((x for x in s[i + 1 :] if x[1] == "off"), None)
            if nxt is not None:
                dur[(eid, raw)] = (nxt[0] - t).total_seconds()
    ons.sort()
    times = [x[0] for x in ons]
    out: set[tuple[str, str]] = set()
    count: Counter = Counter()
    win = timedelta(seconds=ISOLATION_S)
    for t, eid, raw in ons:
        if dur.get((eid, raw), PULSE_S + 1) >= PULSE_S:
            continue
        i, j = bisect.bisect_left(times, t - win), bisect.bisect_right(times, t + win)
        if any(ons[k][1] != eid for k in range(i, j)):
            continue
        out.add((eid, raw))
        count[eid] += 1
    return out, dict(count)


# --- 2. openings ----------------------------------------------------------------------------------
def openings(events: list[dict], doors: set[str], meta: dict[str, dict]) -> list[tuple[datetime, str]]:
    """One entry per passage: (time, door)."""
    by: dict[str, list[tuple[datetime, str]]] = defaultdict(list)
    for e in events:
        if e.get("entity_id") in doors and e.get("kind") in ("on", "off"):
            by[e["entity_id"]].append((_t(e["ts"]), e["kind"]))
    out = []
    for d, s in by.items():
        s.sort()
        inv = is_inverted(d, meta.get(d, {}))
        open_k, close_k = ("off", "on") if inv else ("on", "off")
        closed_at: datetime | None = None
        first = True
        for t, k in s:
            if k == close_k:
                closed_at = t
            elif k == open_k:
                if first or closed_at is None or (t - closed_at).total_seconds() >= REOPEN_S:
                    out.append((t, d))
                first = False
                closed_at = None
    out.sort()
    return out


# --- 3. direction -------------------------------------------------------------------------------
def _tokens(s: str) -> set[str]:
    return {w for w in s.lower().translate(WORD_SPLIT).split() if len(w) >= 3}


def access_for_doors(doors: set[str], access: set[str], meta: dict[str, dict]) -> dict[str, list[str]]:
    """Which access readers belong to which door: same area, and among several doors of one area the one sharing
    the most words with the reader (Garage tor zutritt → Garagentor, Garage tür zutritt → Garagentür)."""
    out: dict[str, list[str]] = defaultdict(list)
    for a in access:
        area = (meta.get(a) or {}).get("area")
        cands = [d for d in doors if area and (meta.get(d) or {}).get("area") == area]
        if not cands:
            continue
        ta = _tokens(a) - _tokens(area or "")
        best = max(cands, key=lambda d: (len(ta & _tokens(d)) + sum(1 for w in ta if any(w in x or x in w for x in _tokens(d))), d))
        out[best].append(a)
    return dict(out)


NEAR_SHARE = 0.2  # a sensor belongs to a door when it fires around at least this share of its openings
NEAR_MIN = 3


def near_sensors(opens: dict[str, list[datetime]], clean_on: list[tuple[datetime, str]], times: list[datetime]) -> dict[str, set[str]]:
    """door → the motion sensors that fire around its openings. Sensors at OTHER entrances (somebody else coming
    home at the same minute) must not decide this door's direction."""
    win = timedelta(seconds=WINDOW_S)
    out = {}
    for d, ts in opens.items():
        c: Counter = Counter()
        for t in ts:
            i, j = bisect.bisect_left(times, t - win), bisect.bisect_right(times, t + win)
            c.update({e for _, e in clean_on[i:j]})
        out[d] = {e for e, n in c.items() if n >= NEAR_MIN and n >= NEAR_SHARE * len(ts)}
    return out


def classify(t: datetime, door: str, clean_on: list[tuple[datetime, str]], times: list[datetime], rank: dict[str, int], access_on: list[datetime], near: set[str] | None = None) -> str:
    win = timedelta(seconds=WINDOW_S)
    i, j = bisect.bisect_left(times, t - win), bisect.bisect_right(times, t + win)
    use = rank if not near else {e: r for e, r in rank.items() if e in near}
    before = [(x, e) for x, e in clean_on[i:j] if x < t and e in use]
    after = [(x, e) for x, e in clean_on[i:j] if x >= t and e in use]
    acc = any(t - timedelta(seconds=ACCESS_BEFORE_S) <= x <= t + timedelta(seconds=ACCESS_AFTER_S) for x in access_on)
    rb = 0 if acc else (rank[before[-1][1]] if before else None)
    if rb is None:
        if not after:
            return UNKNOWN
        ranks = [rank[e] for _, e in after]
        # nothing before the door: somebody came in when the sensors after it climb towards the inside
        return ENTRY if max(ranks) > min(ranks[0], 1) or ranks[0] == 2 else UNKNOWN
    diff = next((rank[e] for _, e in after if rank[e] != rb), None)
    if diff is not None:
        return ENTRY if diff > rb else EXIT
    if rb == 2:
        if after:
            return INSIDE_ONLY
        # nothing within the window: a sensor at this door a few minutes later means the person stayed in
        k = bisect.bisect_right(times, t + timedelta(seconds=LATER_S))
        return INSIDE_ONLY if any(e in use and use[e] == 2 for _, e in clean_on[j:k]) else DOOR_USED
    # garage (or outside) before and after, nothing else: came from the house into the garage and drove away
    if any(rank[e] > rb for _, e in before):
        return DOOR_USED
    return UNKNOWN


def fill_from_neighbours(rows: list[dict]) -> None:
    """An opening without direction right before an entry or right after an exit through ANOTHER door is part of
    that passage (the gate before / after the garage door)."""
    known = [r for r in rows if r["dir"] in (ENTRY, EXIT)]
    for r in rows:
        if r["dir"] not in (UNKNOWN, DOOR_USED):
            continue
        for k in known:
            if k["door"] == r["door"]:
                continue
            dt = (k["t"] - r["t"]).total_seconds()
            if k["dir"] == ENTRY and 0 < dt <= CHAIN_S:
                r["dir"], r["filled"] = ENTRY, True
                break
            if k["dir"] == EXIT and 0 < -dt <= CHAIN_S:
                r["dir"], r["filled"] = EXIT, True
                break


def _rank_map(sides: dict[str, dict], motions: set[str]) -> dict[str, int]:
    out = {}
    for s in motions:
        side = (sides.get(s) or {}).get("side")
        if side in RANK:
            out[s] = RANK[side]
    return out


# --- 4. chains, person, routines ---------------------------------------------------------------
def transition_doors(rows: list[dict], clean_on: list[tuple[datetime, str]], times: list[datetime], rank: dict[str, int], meta: dict[str, dict] | None = None) -> set[str]:
    """Doors with a transition room (garage, porch) on one side: they sit in the same area as a transition sensor,
    or transition sensors fire around a good part of their openings."""
    meta = meta or {}
    t_areas = {(meta.get(e) or {}).get("area") for e, r in rank.items() if r == 1} - {None, ""}
    by_area = {r["door"] for r in rows if (meta.get(r["door"]) or {}).get("area") in t_areas}
    win = timedelta(seconds=WINDOW_S)
    seen: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        i, j = bisect.bisect_left(times, r["t"] - win), bisect.bisect_right(times, r["t"] + win)
        seen[r["door"]][0] += 1
        if any(rank.get(e) == 1 for _, e in clean_on[i:j]):
            seen[r["door"]][1] += 1
    return by_area | {d for d, (n, k) in seen.items() if n >= 5 and k >= 0.3 * n}


def entrance_groups(doors: set[str], trans: set[str]) -> dict[str, str]:
    """door → entrance key. All doors of the transition room are one entrance (gate + garage door = "garage")."""
    key = "+".join(sorted(trans)) if len(trans) >= 2 else None
    return {d: (key if key and d in trans else d) for d in doors}


def chain(rows: list[dict], groups: dict[str, str]) -> list[dict]:
    """Two doors of the same entrance in the same direction within CHAIN_S = one transit (gate + garage door)."""
    out: list[dict] = []
    for r in sorted(rows, key=lambda x: x["t"]):
        g = groups.get(r["door"], r["door"])
        last = out[-1] if out else None
        if last and last["entrance"] == g and r["dir"] == last["dir"] and r["door"] not in last["doors"] and (r["t"] - last["t_end"]).total_seconds() <= CHAIN_S:
            last["doors"].append(r["door"])
            last["t_end"] = r["t"]
            continue
        out.append({**r, "doors": [r["door"]], "t_end": r["t"], "entrance": g})
    return out


def tracker_changes(events: list[dict], owners: dict[str, tuple[str, str]]) -> dict[str, list[tuple[datetime, str]]]:
    out: dict[str, list[tuple[datetime, str]]] = defaultdict(list)
    for e in events:
        if e.get("entity_id") in owners and e.get("kind") in ("home", "away"):
            out[owners[e["entity_id"]][1]].append((_t(e["ts"]), e["kind"]))
    for v in out.values():
        v.sort()
    return dict(out)


def attribute(rows: list[dict], changes: dict[str, list[tuple[datetime, str]]]) -> None:
    for r in rows:
        who = []
        for name, cs in changes.items():
            for x, k in cs:
                dt = (x - r["t"]).total_seconds()
                if r["dir"] == ENTRY and k == "home" and ARRIVE_S[0] <= dt <= ARRIVE_S[1]:
                    who.append(name)
                    break
                if r["dir"] == EXIT and k == "away" and LEAVE_S[0] <= dt <= LEAVE_S[1]:
                    who.append(name)
                    break
        r["who"] = sorted(set(who))


def _minute(t: datetime) -> int:
    lt = t.astimezone()
    return lt.hour * 60 + lt.minute


def _hhmm(m: float) -> str:
    m = int(round(m)) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def day_type(t: datetime, holidays: set | None = None) -> str:
    lt = t.astimezone()
    if lt.weekday() >= 5 or (holidays and lt.date().isoformat() in holidays):
        return "weekend"
    return "workday"


def routine_id(door_key: str, direction: str, daytype: str, minute: int) -> str:
    """Stable while the routine drifts a little: the time is rounded to the half hour."""
    slot = int(round(minute / 30.0)) * 30
    h = hashlib.sha1(f"{door_key}|{direction}|{daytype}|{slot}".encode(), usedforsecurity=False).hexdigest()[:8]
    return f"tr_{h}"


def _spread(c: list[dict]) -> float:
    mins = [_minute(r["t"]) for r in c]
    if len(mins) < 4:
        return max(mins) - min(mins)
    q = statistics.quantiles(mins, n=4)
    return q[2] - q[0]


def _split(c: list[dict]) -> list[list[dict]]:
    """Split a too wide group at its biggest gap until every part is narrow (density, not fixed hours)."""
    if len(c) < 2 * ROUTINE_MIN_SEEN or _spread(c) <= ROUTINE_MAX_SPREAD_MIN:
        return [c]
    mins = [_minute(r["t"]) for r in c]
    i = max(range(1, len(c)), key=lambda k: mins[k] - mins[k - 1])
    return _split(c[:i]) + _split(c[i:])


def mine(transits: list[dict], door_names: dict[str, str] | None = None, holidays: set | None = None) -> list[dict]:
    door_names = door_names or {}
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in transits:
        d = EXIT if r["dir"] == DOOR_USED else r["dir"]
        if d not in (ENTRY, EXIT):
            continue
        groups[(r.get("entrance") or "+".join(sorted(r["doors"])), d, day_type(r["t"], holidays))].append(r)
    out = []
    for (key, d, dtp), rows in groups.items():
        rows.sort(key=lambda r: _minute(r["t"]))
        clusters: list[list[dict]] = []
        for r in rows:
            if clusters and _minute(r["t"]) - _minute(clusters[-1][-1]["t"]) <= ROUTINE_GAP_MIN:
                clusters[-1].append(r)
            else:
                clusters.append([r])
        clusters = [x for c in clusters for x in _split(c)]
        for c in clusters:
            days = {r["t"].astimezone().date() for r in c}
            mins = [_minute(r["t"]) for r in c]
            if len(c) < ROUTINE_MIN_SEEN or len(days) < ROUTINE_MIN_DAYS:
                continue
            lo, hi = min(mins), max(mins)
            q1, q3 = (statistics.quantiles(mins, n=4)[0], statistics.quantiles(mins, n=4)[2]) if len(mins) >= 4 else (lo, hi)
            if q3 - q1 > ROUTINE_MAX_SPREAD_MIN:
                continue
            med = statistics.median(mins)
            who = Counter(n for r in c for n in r.get("who", []))
            per_day = Counter(r["t"].astimezone().date() for r in c)
            out.append(
                {
                    "id": routine_id(key, d, dtp, int(med)),
                    "doors": key.split("+"),
                    "door_names": [door_names.get(x, x) for x in key.split("+")],
                    "dir": d,
                    "days": dtp,
                    "time": _hhmm(med),
                    "from": _hhmm(q1),
                    "to": _hhmm(q3),
                    "earliest": _hhmm(lo),
                    "latest": _hhmm(hi),
                    "spread_min": int(q3 - q1),
                    "seen": len(c),
                    "on_days": len(days),
                    "per_day": round(len(c) / max(1, len(days)), 1),
                    "who": [{"name": n, "share": round(v / len(c), 2)} for n, v in who.most_common(3)],
                    "named": round(sum(1 for r in c if r.get("who")) / len(c), 2),
                    "last": max(r["t"] for r in c).isoformat(timespec="seconds"),
                    "dates": sorted({str(x) for x in per_day}),
                }
            )
    out.sort(key=lambda p: (-p["on_days"], -p["seen"]))
    return out


def score(p: dict, days_observed: int, workdays: int, weekend_days: int) -> float:
    """Share of the possible days on which the routine happened (0–1)."""
    possible = workdays if p["days"] == "workday" else weekend_days
    return round(min(1.0, p["on_days"] / possible), 2) if possible else 0.0


# --- 5. everything together -------------------------------------------------------------------
def build(
    events: list[dict],
    meta: dict[str, dict],
    sides: dict[str, dict],
    motions: set[str],
    doors: set[str],
    owners: dict[str, tuple[str, str]] | None = None,
    door_names: dict[str, str] | None = None,
    holidays: set | None = None,
    now: datetime | None = None,
) -> dict:
    owners = owners or {}
    noise, noise_count = noise_pulses(events, motions)
    clean_on = sorted((_t(e["ts"]), e["entity_id"]) for e in events if e.get("kind") == "on" and e.get("entity_id") in motions and (e["entity_id"], str(e["ts"])) not in noise)
    times = [x for x, _ in clean_on]
    rank = _rank_map(sides, motions)
    real_doors = {d for d in doors if not not_a_door(d, meta.get(d, {}))}
    access = {eid for eid, m in meta.items() if is_access(eid, m)}
    acc_map = access_for_doors(real_doors, access, meta)
    acc_on: dict[str, list[datetime]] = defaultdict(list)
    for e in events:
        if e.get("kind") == "on" and e.get("entity_id") in access:
            acc_on[e["entity_id"]].append(_t(e["ts"]))
    ops = openings(events, real_doors, meta)
    by_door: dict[str, list[datetime]] = defaultdict(list)
    for t, d in ops:
        by_door[d].append(t)
    near = near_sensors(by_door, clean_on, times)
    rows = []
    for t, d in ops:
        a = [x for s in acc_map.get(d, []) for x in acc_on.get(s, [])]
        rows.append({"t": t, "door": d, "dir": classify(t, d, clean_on, times, rank, a, near.get(d))})
    fill_from_neighbours(rows)
    stats_door = {}
    for d, ts in by_door.items():
        c = Counter(r["dir"] for r in rows if r["door"] == d)
        stats_door[d] = {"openings": len(ts), **{k: c.get(k, 0) for k in (ENTRY, EXIT, INSIDE_ONLY, DOOR_USED, UNKNOWN)}, "access": acc_map.get(d, []), "near": sorted(near.get(d, set()))}
    passages = [r for r in rows if r["dir"] in (ENTRY, EXIT, DOOR_USED)]
    trans = transition_doors(rows, clean_on, times, rank, meta)
    groups = entrance_groups(set(by_door), trans)
    chained = chain([{**r, "dir": EXIT if r["dir"] == DOOR_USED else r["dir"], "used": r["dir"] == DOOR_USED} for r in passages], groups)
    attribute(chained, tracker_changes(events, owners))
    routines = mine(chained, door_names, holidays)
    all_days = {x.astimezone().date() for x in times}
    wd = sum(1 for x in all_days if day_type(datetime.combine(x, datetime.min.time()).astimezone(), holidays) == "workday")
    for p in routines:
        p["regular"] = score(p, len(all_days), wd, len(all_days) - wd)
        areas = {(meta.get(d) or {}).get("area") for d in p["doors"]}
        p["entrance_name"] = areas.pop() if len(p["doors"]) > 1 and len(areas) == 1 and None not in areas else " + ".join(p["door_names"])
    keep_from = (now or (max(times) if times else datetime.now().astimezone())) - timedelta(days=KEEP_DAYS)
    return {
        "transits": [
            {"t": r["t"].isoformat(timespec="seconds"), "doors": r["doors"], "entrance": r["entrance"], "dir": r["dir"], "who": r.get("who", []), "sure": not r.get("used") or bool(r.get("who"))}
            for r in chained
            if r["t"] >= keep_from
        ][-400:],
        "routines": routines,
        "doors": stats_door,
        "noise": {"pulses": len(noise), "by_sensor": dict(sorted(noise_count.items(), key=lambda x: -x[1])[:12])},
        "not_doors": sorted(d for d in doors if d not in real_doors),
        "days": len(all_days),
    }


# --- 6. live ------------------------------------------------------------------------------------
def applies(p: dict, now: datetime, holidays: set | None = None) -> bool:
    return day_type(now, holidays) == p["days"]


def _m(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def state_now(p: dict, now: datetime, today_transits: list[dict], holidays: set | None = None) -> dict:
    """For the entity: expected now? already happened today? next time."""
    lt = now.astimezone()
    m = lt.hour * 60 + lt.minute
    lo, hi = _m(p["from"]) - 15, _m(p["to"]) + 15
    done = [r for r in today_transits if r["dir"] in (p["dir"], DOOR_USED if p["dir"] == EXIT else p["dir"]) and set(r["doors"]) & set(p["doors"]) and lo - 30 <= _minute(_t(r["t"])) <= hi + 30]
    today = applies(p, now, holidays)
    return {
        "today": today,
        "in_window": today and lo <= m <= hi,
        "done": bool(done),
        "done_at": _t(done[-1]["t"]).astimezone().strftime("%H:%M") if done else None,
        "late": today and not done and m > hi,
    }
