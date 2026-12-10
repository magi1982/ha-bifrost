"""Blocks (0.4) – Bifrost learns how *this* house works, without knowing names or rooms.

Learned from clean edge events (see preprocess.py), no home/away outcome needed:

* **Neighbours and walking times** – motion A then motion B within seconds, again and again →
  A and B are neighbours; this builds the house map.
* **Inside / outside sensors** – a motion sensor that fires *before* doors open, or while the house
  was empty, is outside; one that fires right *after* doors open is inside.
* **Entrances and door direction** – outside → door → inside = entry; inside → door → (outside) = exit;
  inside before and after = opened from inside only (ventilation, garden, letting someone in).
* **Door profiles** – entries / exits / inside-only per door and time of day → role suggestions.
* **Known disturbances** – isolated motion without door and without neighbour while nobody is home.
* **Sensor doctor** – dead sensors, chatty sensors, trackers that are almost never home.

Everything is a suggestion with numbers; nothing here decides alone.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import datetime, timedelta

from . import transit as _tr

NEIGHBOUR_WINDOW = 30  # s: B after A within this time counts as a walk A → B
MIN_NEIGHBOUR = 5
BEFORE_WINDOW = 60  # s before a door opens
AFTER_WINDOW = 45  # s after a door opens
INSIDE_QUIET = 120  # s without inside motion before an entry
EXIT_SILENCE = 600  # s without inside motion after an exit
MIN_SIDE = 5
MIN_DISTURB = 3
QUIET = 600  # s of no motion at all = the house is quiet

OUTSIDE_WORDS = ("aussen", "außen", "outside", "outdoor", "garten", "garden", "terrasse", "terrace", "sitzplatz", "einfahrt", "driveway", "vorplatz", "carport")
DOOR_CLASSES = ("door", "garage_door", "opening")
DOOR_WORDS = ("tür", "tuer", "türe", "door", "tor", "gate")
WINDOW_WORDS = ("fenster", "window")
# windows people walk through: sliding doors and floor-length windows to the garden or terrace
PASSAGE_WORDS = ("schiebe", "hebeschiebe", "hst", "bodentief", "terrass", "terrace", "garten", "garden", "sitzplatz", "balkon", "balcony", "patio", "sliding", "french")

ENTRY, EXIT, INSIDE_ONLY, UNKNOWN = "entry", "exit", "inside_only", "unknown"
DOOR_USED = "door_used"  # inside before, quiet after – but nothing confirms that somebody really went out
EXIT_CONFIRM = 90  # s after the door: an outside sensor confirms an exit
BUCKETS = (("night", 0, 6), ("morning", 6, 12), ("afternoon", 12, 18), ("evening", 18, 24))


def _ts(v) -> datetime:  # noqa: ANN001
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def bucket(ts: datetime) -> str:
    h = ts.astimezone().hour
    for name, a, b in BUCKETS:
        if a <= h < b:
            return name
    return "night"


def is_door(meta: dict) -> bool:
    """Doors and passable windows. The name wins over the device class: many contacts are set up as "window".
    1.0: doorbells, access readers ("Zutritt OK") and "is open" lamps of another system are never doors."""
    if _tr.not_a_door(meta.get("entity_id", ""), meta) or meta.get("entity_id", "").startswith("event."):
        return False
    dc = (meta.get("device_class") or "").lower()
    name = (meta.get("name") or "").lower() + " " + meta.get("entity_id", "").lower()
    opening = dc in DOOR_CLASSES or dc == "window" or meta.get("category") == "openings"
    if not opening:
        return False
    if any(w in name for w in DOOR_WORDS) or any(w in name for w in PASSAGE_WORDS):
        return True
    if dc == "window" or any(w in name for w in WINDOW_WORDS):
        return False
    return dc in DOOR_CLASSES


def is_motion(meta: dict) -> bool:
    return meta.get("category") == "motion" and meta.get("entity_id", "").startswith("binary_sensor.")


def outside_hint(meta: dict) -> bool:
    text = " ".join(str(meta.get(k) or "") for k in ("name", "area", "entity_id")).lower()
    return any(w in text for w in OUTSIDE_WORDS)


def _pct(vals: list[float], q: float) -> float:
    s = sorted(vals)
    return s[min(len(s) - 1, max(0, round(q * (len(s) - 1))))]


def _away_at(decisions: list[tuple[datetime, str]], ts: datetime) -> bool:
    state = None
    for t, st in decisions:
        if t > ts:
            break
        state = st
    return state == "away"


def learn(events: list[dict], meta: dict[str, dict], decisions: list[dict] | None = None) -> dict:
    """Learn the house model from edge events (oldest or newest first, any order)."""
    ev = sorted(({**e, "_t": _ts(e["ts"])} for e in events if e.get("kind") in ("on", "off", "home", "away")), key=lambda e: e["_t"])
    dec = sorted((_ts(d["ts"]), d["state"]) for d in (decisions or []))
    motions = {eid for eid, m in meta.items() if is_motion({**m, "entity_id": eid})}
    doors = {eid for eid, m in meta.items() if is_door({**m, "entity_id": eid})}
    noise, _ = _tr.noise_pulses(events, motions)  # 1.0: mice, insects, drafts – no person, never a step
    mon = [e for e in ev if e["kind"] == "on" and e["entity_id"] in motions and (e["entity_id"], str(e["ts"])) not in noise]
    # 1.0: one passage = one opening (a bouncing gate contact is one opening; "closed" contacts are read inverted)
    dopen = [{"entity_id": d, "ts": t, "_t": t, "kind": "on"} for t, d in _tr.openings(events, doors, meta)]

    # --- neighbours and walking times
    walks: dict[tuple[str, str], list[float]] = defaultdict(list)
    for prev, cur in zip(mon, mon[1:], strict=False):
        dt = (cur["_t"] - prev["_t"]).total_seconds()
        if prev["entity_id"] != cur["entity_id"] and 0 < dt <= NEIGHBOUR_WINDOW:
            a, b = sorted((prev["entity_id"], cur["entity_id"]))
            walks[(a, b)].append(dt)
    neighbours = [
        {"a": a, "b": b, "count": len(v), "walk": {"min": round(_pct(v, 0.1), 1), "typical": round(statistics.median(v), 1), "max": round(_pct(v, 0.9), 1)}}
        for (a, b), v in walks.items()
        if len(v) >= MIN_NEIGHBOUR
    ]

    # --- which sensors fire before / after doors, in entry and exit situations
    # entry situation: the house was quiet before the door opened and becomes active after it
    #   → sensors right before the door are outside, sensors right after it are inside
    # exit situation: the house was active before and becomes quiet after
    #   → sensors right before the door are inside, sensors right after it are outside
    before: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    after: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    vote_in: dict[str, int] = defaultdict(int)
    vote_out: dict[str, int] = defaultdict(int)
    door_in: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    door_out: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for d in dopen:
        t = d["_t"]
        nb = [m for m in mon if -BEFORE_WINDOW <= (m["_t"] - t).total_seconds() < 0]
        na = [m for m in mon if 0 <= (m["_t"] - t).total_seconds() <= AFTER_WINDOW]
        near_b, near_a = {m["entity_id"] for m in nb}, {m["entity_id"] for m in na}
        closest_b = nb[-1]["entity_id"] if nb else None  # the sensor right next to the door
        closest_a = na[0]["entity_id"] if na else None
        for x in near_b:
            before[d["entity_id"]][x] += 1
        for x in near_a:
            after[d["entity_id"]][x] += 1
        quiet_before = not any(-QUIET <= (m["_t"] - t).total_seconds() < -BEFORE_WINDOW for m in mon)
        silent_after = not any(AFTER_WINDOW < (m["_t"] - t).total_seconds() <= QUIET for m in mon)
        if quiet_before and not silent_after:  # entry
            for x in near_b:
                vote_out[x] += 1
            for x in near_a:
                vote_in[x] += 1
            if closest_b:
                door_out[d["entity_id"]][closest_b] += 1
            if closest_a:
                door_in[d["entity_id"]][closest_a] += 1
        elif silent_after and not quiet_before:  # exit
            for x in near_b:
                vote_in[x] += 1
            for x in near_a:
                vote_out[x] += 1
            if closest_b:
                door_in[d["entity_id"]][closest_b] += 1
            if closest_a:
                door_out[d["entity_id"]][closest_a] += 1

    # --- inside / outside per motion sensor
    sides: dict[str, dict] = {}
    for s in sorted(motions):
        b = sum(before[d][s] for d in doors)
        a = sum(after[d][s] for d in doors)
        total = sum(1 for m in mon if m["entity_id"] == s)
        away = sum(1 for m in mon if m["entity_id"] == s and _away_at(dec, m["_t"]))
        away_rate = away / total if total else 0.0
        vi, vo = vote_in[s], vote_out[s]
        hint = outside_hint({**meta.get(s, {}), "entity_id": s})
        if vo >= 3 and vo >= 2 * vi:
            side, why = "outside", "fires before arrivals / after departures"
        elif vi >= 3 and vi >= 2 * vo:
            side, why = "inside", "fires after arrivals / before departures"
        elif total >= MIN_SIDE and away_rate >= 0.5:
            side, why = "outside", "fires while nobody is home"
        elif hint:
            side, why = "outside", "name/area"
        elif total >= MIN_SIDE:
            side, why = "inside", "default"
        else:
            side, why = "unknown", "not enough data"
        sides[s] = {"side": side, "why": why, "votes_inside": vi, "votes_outside": vo, "before_doors": b, "after_doors": a, "edges": total, "away_rate": round(away_rate, 2)}

    # --- entrances
    entrances = []
    for d in sorted(doors):
        ins = sorted(((n, x) for x, n in door_in[d].items() if sides.get(x, {}).get("side") == "inside"), reverse=True)
        outs = sorted(((n, x) for x, n in door_out[d].items() if sides.get(x, {}).get("side") == "outside"), reverse=True)
        n = sum(1 for e in dopen if e["entity_id"] == d)
        entrances.append(
            {
                "door": d,
                "openings": n,
                "inside": ins[0][1] if ins and ins[0][0] >= 3 else None,
                "outside": outs[0][1] if outs and outs[0][0] >= 3 else None,
            }
        )
    for en in entrances:
        en["direction"] = bool(en["inside"])  # direction needs at least an inside sensor

    model = {
        "neighbours": neighbours,
        "sides": sides,
        "entrances": entrances,
        "doors": sorted(doors),
        "motions": sorted(motions),
        "inverted": sorted(d for d in doors if _tr.is_inverted(d, meta.get(d, {}))),
    }
    on_all = sorted((m["_t"], m["entity_id"]) for m in mon)
    by_door: dict[str, list[datetime]] = defaultdict(list)
    for d in dopen:
        by_door[d["entity_id"]].append(d["_t"])
    model["near"] = {d: sorted(v) for d, v in _tr.near_sensors(by_door, on_all, [x for x, _ in on_all]).items()}
    # --- door profiles (classify every past opening)
    profiles: dict[str, dict[str, dict[str, int]]] = {}
    for d in dopen:
        c = classify_opening(model, d["entity_id"], d["_t"], mon)
        prof = profiles.setdefault(d["entity_id"], {b[0]: {ENTRY: 0, EXIT: 0, INSIDE_ONLY: 0, UNKNOWN: 0, DOOR_USED: 0} for b in BUCKETS})
        prof[bucket(d["_t"])][c] += 1
    model["profiles"] = profiles
    model["roles"] = {d: door_role(p) for d, p in profiles.items()}

    # --- known disturbances: isolated motion while nobody is home
    disturb: dict[str, int] = defaultdict(int)
    for m in mon:
        if not _away_at(dec, m["_t"]):
            continue
        t = m["_t"]
        near_door = any(abs((d["_t"] - t).total_seconds()) <= INSIDE_QUIET for d in dopen)
        near_other = any(o is not m and o["entity_id"] != m["entity_id"] and abs((o["_t"] - t).total_seconds()) <= 60 for o in mon)
        if not near_door and not near_other:
            disturb[m["entity_id"]] += 1
    model["disturbances"] = [{"sensor": s, "count": n} for s, n in sorted(disturb.items(), key=lambda x: -x[1]) if n >= MIN_DISTURB]
    model["map"] = house_map(model)
    return model


def classify_opening(model: dict, door: str, t: datetime, motion_on: list[dict], access_on: list[datetime] | None = None) -> str:
    """entry / exit / inside_only / door_used / unknown for one door opening at time t.

    1.0: the ORDER of the sensors right at the door decides (see transit.py) – the last one before the opening and
    the first one after it, ranked outside < transition < inside. The old rule ("was the house quiet before?") said
    "only from inside" for nearly every opening in a family home where somebody is always in."""
    rank = {s: _tr.RANK[v["side"]] for s, v in model.get("sides", {}).items() if v.get("side") in _tr.RANK}
    on = sorted((m["_t"], m["entity_id"]) for m in motion_on if m["entity_id"] in rank)
    near = set((model.get("near") or {}).get(door) or [])
    return _tr.classify(t, door, on, [x for x, _ in on], rank, access_on or [], near or None)


def door_role(profile: dict[str, dict[str, int]]) -> dict:
    tot = {k: sum(b.get(k, 0) for b in profile.values()) for k in (ENTRY, EXIT, INSIDE_ONLY, UNKNOWN, DOOR_USED)}
    tot[EXIT] += tot.pop(DOOR_USED)  # for the role of a door an unconfirmed exit still counts as use
    n = sum(tot.values())
    if n < 5:
        return {"role": "unknown", "why": "not enough openings", **tot}
    if tot[ENTRY] + tot[EXIT] >= 0.3 * n:
        return {"role": "entrance", "why": f"{tot[ENTRY]} entries, {tot[EXIT]} exits", **tot}
    if tot[INSIDE_ONLY] >= 0.6 * n:
        return {"role": "inside_only", "why": f"{tot[INSIDE_ONLY]} of {n} only opened from inside", **tot}
    return {"role": "unknown", "why": "mixed use", **tot}


def with_owner_roles(roles: dict[str, dict], owner: list[dict]) -> dict[str, dict]:
    """1.0: the owner's answer to a door question stands. 0.27.1 let 20 new openings outweigh it – with the old
    direction rule that meant wrong data overruled a right answer. What Bifrost learned stays visible next to it."""
    out = dict(roles)
    for o in owner or []:
        door, role = o.get("door"), o.get("role")
        if not door or role not in ("entrance", "inside_only"):
            continue
        cur = out.get(door) or {"role": "unknown"}
        out[door] = {**cur, "role": role, "why": "your answer", "owner_role": role, "learned_role": cur.get("role")}
    return out


def house_map(model: dict) -> dict:
    """Nodes and links for the House tab (learned graph, no floor plan needed)."""
    nodes = []
    for s, v in model.get("sides", {}).items():
        nodes.append({"id": s, "type": "motion", "side": v["side"]})
    for d in model.get("doors", []):
        nodes.append({"id": d, "type": "door", "side": "between", "role": model.get("roles", {}).get(d, {}).get("role", "unknown")})
    links = [{"a": n["a"], "b": n["b"], "kind": "walk", "count": n["count"], "typical": n["walk"]["typical"]} for n in model.get("neighbours", [])]
    for en in model.get("entrances", []):
        if en.get("inside"):
            links.append({"a": en["door"], "b": en["inside"], "kind": "door_inside"})
        if en.get("outside"):
            links.append({"a": en["outside"], "b": en["door"], "kind": "door_outside"})
    return {"nodes": nodes, "links": links}


def min_people(model: dict, motion_on: list[dict], now: datetime, window: int = 120, area_of: dict[str, str] | None = None, open_pairs: set | None = None) -> int:
    """Lower bound of people inside: two inside sensors firing faster than anyone can walk between them.

    0.27: sensors in two areas joined by an open wall (``open_pairs``, areas from ``area_of``) are one real room:
    both may fire for one person at the same time, so they never count as two people."""
    walk = {tuple(sorted((n["a"], n["b"]))): n["walk"]["min"] for n in model.get("neighbours", [])}
    area_of, open_pairs = area_of or {}, open_pairs or set()
    inside = {s for s, v in model.get("sides", {}).items() if v["side"] == "inside"}
    recent = [m for m in motion_on if m["entity_id"] in inside and 0 <= (now - m["_t"]).total_seconds() <= window]
    best = 1 if recent else 0
    for i, a in enumerate(recent):
        for b in recent[i + 1 :]:
            if a["entity_id"] == b["entity_id"]:
                continue
            aa, ab = area_of.get(a["entity_id"]), area_of.get(b["entity_id"])
            if aa and ab and aa != ab and tuple(sorted((aa, ab))) in open_pairs:
                continue
            dt = abs((a["_t"] - b["_t"]).total_seconds())
            need = walk.get(tuple(sorted((a["entity_id"], b["entity_id"]))), 8.0)  # non-neighbours: at least 8 s
            if dt + 0.5 < need * 0.6:
                best = max(best, 2)
    return best


GAPS_PER_DAY = 5  # 0.28.1: a sensor's own drops count from 5 per day …
GAP_MIN_PER_DAY = 30  # … or 30 minutes per day


CHATTY_ALWAYS = 500  # 0.48: more than this per day is a problem for every sensor
FLAP_MIN = 0.25  # 0.48: a motion sensor whose usual on time is under 15 s and that fires a lot flaps
STUCK_MIN = 30  # 0.33: a motion sensor is "stuck?" only when it is on longer than this …
STUCK_FACTOR = 3  # … and longer than 3 × its own 90th percentile


def motion_hold(minutes: list[float]) -> dict:
    """0.33: typical on time of a motion sensor (median and 90th percentile, minutes) – slow radio sensors stay on 7–18 min."""
    v = sorted(x for x in minutes if 0 <= x <= 24 * 60)
    if not v:
        return {"n": 0, "p50": 0.0, "p90": 0.0}
    return {"n": len(v), "p50": round(v[len(v) // 2], 1), "p90": round(v[min(len(v) - 1, int(0.9 * len(v)))], 1)}


def presence_zones(events: list[dict], meta: dict[str, dict], hold_min: float = 10.0, min_n: int = 5) -> list[str]:
    """0.48: motion sensors that usually stay on for many minutes (median ≥ ``hold_min``) – presence zones such as a
    Loxone presence block or a whole floor. They show "somebody is home", but a person who sleeps keeps them on, so
    they never keep the night awake."""
    on_since: dict[str, datetime] = {}
    durs: dict[str, list[float]] = defaultdict(list)
    for e in sorted(events, key=lambda x: str(x["ts"])):
        eid, k = e["entity_id"], e.get("kind")
        if (meta.get(eid) or {}).get("category") != "motion":
            continue
        t = _ts(e["ts"])
        if k == "on":
            on_since.setdefault(eid, t)
        elif k in ("off", "gap") and eid in on_since:
            durs[eid].append((t - on_since.pop(eid)).total_seconds() / 60)
    out = []
    for eid, v in durs.items():
        h = motion_hold(v)
        if h["n"] >= min_n and h["p50"] >= hold_min:
            out.append(eid)
    return sorted(out)


def sensor_doctor(events: list[dict], meta: dict[str, dict], days: float, current: dict[str, str | None] | None = None, outages: list[dict] | None = None) -> list[dict]:
    """Dead, chatty and almost-never-home signals; sensors that drop out on their own (0.28.1: not with their source)."""
    from .outages import in_outage  # noqa: PLC0415 – small module, no cycle at import time

    current = current or {}
    if days < 3:
        return []
    ons: dict[str, int] = defaultdict(int)
    gaps: dict[str, int] = defaultdict(int)
    gap_min: dict[str, float] = defaultdict(float)
    homes: dict[str, int] = defaultdict(int)
    open_gap: dict[str, datetime] = {}
    on_since: dict[str, datetime] = {}  # 0.33: how long a motion sensor stays on
    durs: dict[str, list[float]] = defaultdict(list)
    end = None
    for e in sorted(events, key=lambda x: str(x["ts"])):
        eid, k = e["entity_id"], e.get("kind")
        t = _ts(e["ts"])
        end = t
        if (meta.get(eid) or {}).get("category") == "motion":
            if k == "on":
                on_since.setdefault(eid, t)
            elif k in ("off", "gap") and eid in on_since:
                durs[eid].append((t - on_since.pop(eid)).total_seconds() / 60)
        if eid in open_gap and k != "gap":
            gap_min[eid] += min(1440.0, (t - open_gap.pop(eid)).total_seconds() / 60)
        if k == "on":
            ons[eid] += 1
        elif k == "gap":
            if in_outage(t, (meta.get(eid) or {}).get("integration"), outages or []):
                continue  # part of an outage of the whole source – not this sensor's problem
            gaps[eid] += 1
            open_gap.setdefault(eid, t)
        elif k == "home":
            homes[eid] += 1
    out = []
    by_cat: dict[str, list[float]] = defaultdict(list)

    def group(m: dict) -> str:  # 0.48: windows are compared with windows, doors with doors
        return "window" if m.get("category") == "openings" and m.get("window") else m.get("category") or ""

    def silent_by_nature(eid: str, m: dict) -> bool:  # 1.0: a bell, an access reader or an event rings now and then
        return eid.startswith("event.") or _tr.not_a_door(eid, m)

    for eid, m in meta.items():
        if m.get("category") in ("motion", "openings") and not silent_by_nature(eid, m):
            by_cat[group(m)].append(ons.get(eid, 0) / days)
    for eid, m in meta.items():
        cat = m.get("category")
        if cat in ("motion", "openings"):
            g = group(m)
            per_day = ons.get(eid, 0) / days
            med = statistics.median(by_cat[g]) if by_cat[g] else 0
            hold = motion_hold(durs.get(eid, []))
            if g == "window" or silent_by_nature(eid, m):
                pass  # 0.48: a window that stays shut (room air system) is no sensor problem while some window opens now and then
            elif ons.get(eid, 0) == 0 and any(v > 0 for v in by_cat[g]):
                out.append({"entity_id": eid, "problem": "dead", "detail": f"no activity in {days:.0f} days", "days": round(days)})
            elif per_day > CHATTY_ALWAYS or (per_day > 50 and per_day > 5 * max(med, 1) and cat == "motion" and hold["n"] and hold["p50"] < FLAP_MIN):
                # 0.48: busier than the other sensors is no problem (a hallway, 69× instead of 12×) – only a sensor that
                # flaps (on for seconds only) or fires all the time is one
                out.append({"entity_id": eid, "problem": "chatty", "detail": f"{per_day:.0f}× per day (typical {med:.0f})", "per_day": round(per_day), "typical": round(med)})
        if eid.startswith("device_tracker.") and m.get("category") == "devices":
            if homes.get(eid, 0) == 0 and (current.get(eid) or "") != "home":
                out.append({"entity_id": eid, "problem": "never_home", "detail": f"not home once in {days:.0f} days", "days": round(days)})
        if cat == "motion" and eid in on_since and end is not None and (current.get(eid) in (None, "on")):
            usual = motion_hold(durs.get(eid, []))
            on_for = (end - on_since[eid]).total_seconds() / 60
            if on_for > max(STUCK_MIN, STUCK_FACTOR * usual["p90"]):  # 0.33: far beyond its own (slow) hold time
                out.append({"entity_id": eid, "problem": "stuck", "detail": f"on for {on_for:.0f} min (usually up to {usual['p90']:.0f} min)", "minutes": round(on_for), "usual": round(usual["p90"])})
        n, mins = gaps.get(eid, 0), gap_min.get(eid, 0.0)
        if cat in ("network", "energy", "climate"):
            continue  # 1.0: counters and meters that drop out now and then are no presence sensor problem
        if n >= GAPS_PER_DAY * days or mins >= GAP_MIN_PER_DAY * days:
            out.append({"entity_id": eid, "problem": "gaps", "detail": f"{n}× unavailable in {days:.0f} days, {mins:.0f} min in total", "count": n, "minutes": round(mins), "days": round(days)})
    return out


def capability(model: dict, people_total: int, people_with_source: int) -> dict:
    ens = model.get("entrances", [])
    sides = model.get("sides", {})
    return {
        "doors": len(model.get("doors", [])),
        "doors_with_direction": sum(1 for e in ens if e.get("direction")),
        "inside_sensors": sum(1 for v in sides.values() if v["side"] == "inside"),
        "outside_sensors": sum(1 for v in sides.values() if v["side"] == "outside"),
        "neighbours": len(model.get("neighbours", [])),
        "people": people_total,
        "people_with_source": people_with_source,
        "missing": [
            m
            for m, cond in (
                ("door_contacts", not model.get("doors")),
                ("inside_motion_near_doors", ens and not any(e.get("inside") for e in ens)),
                ("outside_motion", not any(v["side"] == "outside" for v in sides.values())),
                ("people", people_total == 0),
                ("people_sources", people_total > people_with_source),
            )
            if cond
        ],
    }


class Detector:
    """Live: classify door openings once enough time has passed, count people, find isolated motion."""

    def __init__(self) -> None:
        self.model: dict = {}
        self.recent: list[dict] = []
        self.pending: list[dict] = []  # door openings waiting for their "after" window
        self.area_of: dict[str, str] = {}  # 0.27: entity → area, for open walls
        self.open_pairs: set = set()
        self.closed_at: dict[str, datetime] = {}
        self.access_on: list[datetime] = []

    def feed(self, edge: dict) -> None:
        e = {**edge, "_t": _ts(edge["ts"])}
        eid = e.get("entity_id")
        if eid in set(self.model.get("doors", [])):
            inv = eid in set(self.model.get("inverted", []))
            if e.get("kind") == ("on" if inv else "off"):
                self.closed_at[eid] = e["_t"]
                return
            if e.get("kind") != ("off" if inv else "on"):
                return
            closed = self.closed_at.pop(eid, None)
            if closed is not None and (e["_t"] - closed).total_seconds() < _tr.REOPEN_S:
                return  # 1.0: the same passage (bouncing contact)
            self.pending.append({**e, "kind": "on"})
            return
        if e.get("kind") != "on":
            return
        if e.get("access"):
            self.access_on.append(e["_t"])
            self.access_on = self.access_on[-20:]
            return
        self.recent.append(e)

    def tick(self, now: datetime) -> list[dict]:
        """Return newly classified openings: {door, ts, result}."""
        cutoff = now - timedelta(seconds=EXIT_SILENCE + INSIDE_QUIET)
        self.recent = [r for r in self.recent if r["_t"] >= cutoff]
        out, keep = [], []
        motions = set(self.model.get("motions", []))
        mon = [r for r in self.recent if r["entity_id"] in motions]
        for p in self.pending:
            age = (now - p["_t"]).total_seconds()
            if age < _tr.WINDOW_S:
                keep.append(p)
                continue
            res = classify_opening(self.model, p["entity_id"], p["_t"], mon, self.access_on)
            if res in (EXIT, DOOR_USED) and age < EXIT_SILENCE:  # an exit is reported after the silence (safety: unchanged)
                keep.append(p)  # an exit is only sure after the silence
                continue
            out.append({"door": p["entity_id"], "ts": p["_t"].isoformat(), "result": res})
        self.pending = keep
        return out

    def people_inside_min(self, now: datetime) -> int:
        motions = set(self.model.get("motions", []))
        return min_people(self.model, [r for r in self.recent if r["entity_id"] in motions], now, area_of=self.area_of, open_pairs=self.open_pairs)
