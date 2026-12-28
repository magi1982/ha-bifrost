"""Short ways at night (1.2) – to the bathroom and back is not "awake".

* **Learn** (every learning run, from stored events only): a short session of motion at night with quiet before and
  after it is a *way*: somebody got up and went back to bed. A sensor or a light that was part of such ways in
  ``MIN_NIGHTS`` nights – and at least as often as in nights with a real wake-up – belongs to the known ways.
* **Judge** (live, only while Bifrost says "asleep"): motion on known ways keeps "asleep". An unknown place, a door,
  a window that opened just before, or more time than usual is a real wake-up.

Without learned ways nothing changes: every motion inside wakes the house. Pure logic; sensors and counts only, no
names, all of it stays in the app's own storage. This never explains an entry and never keeps an alarm quiet.
"""

from __future__ import annotations

from datetime import datetime, timedelta

GAP = timedelta(minutes=10)  # motions closer together than this are one walk
QUIET = timedelta(minutes=30)  # quiet before and after a session: the house slept
WALK_MAX = timedelta(minutes=15)  # a longer walk is never learned and never tolerated
SESSION_MAX = timedelta(minutes=60)  # several short walks in a row (two people), then quiet again
DOOR_BEFORE = timedelta(minutes=5)
MIN_NIGHTS = 3
LIMIT_MIN, LIMIT_MAX, LIMIT_MARGIN = 8, 15, 3  # minutes
SETTLE_MIN = 60  # the first hour of the sleep window is still evening


def _ts(v: object) -> datetime:
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def is_light(eid: str, category: str | None) -> bool:
    return eid.startswith("light.") or category == "manual"


def _deep_night(sw: dict, t: datetime) -> bool:
    loc = t.astimezone()
    m, a, b = loc.hour * 60 + loc.minute, (sw["from"] + SETTLE_MIN) % 1440, sw["to"]
    return (a <= m or m < b) if a > b else a <= m < b


def _walks(events: list[dict], meta: dict[str, dict], skip: set[str]) -> list[dict]:
    """Stored events (oldest first) → walks {start, end, ids}. A sensor or light counts until it is off again."""
    walks: list[dict] = []
    on: dict[str, tuple[datetime, dict]] = {}  # entity → (on since, the walk it belongs to)
    for e in events:
        eid, kind = e["entity_id"], e.get("kind")
        cat = (meta.get(eid) or {}).get("category")
        if eid in skip or not (cat == "motion" or is_light(eid, cat)):
            continue
        t = _ts(e["ts"])
        if kind != "on":
            if eid in on:
                since, w = on.pop(eid)
                w["long"] = w["long"] or t - since > WALK_MAX
                w["end"] = max(w["end"], min(t, since + WALK_MAX))  # a lamp that burns all night joins no walks
            continue
        cur = walks[-1] if walks else None
        if cur is None or (t - cur["end"] >= GAP and not any(w is cur and t - since <= WALK_MAX for since, w in on.values())):
            cur = {"start": t, "end": t, "ids": set(), "long": False}
            walks.append(cur)
        cur["ids"].add(eid)
        cur["end"] = max(cur["end"], t)
        on.setdefault(eid, (t, cur))
    for since, w in on.values():
        w["long"] = True  # still on at the end of the data: no way back seen
        w["end"] = max(w["end"], since)
    return walks


def learn(events: list[dict], meta: dict[str, dict], skip: set[str], sleep: dict, now: datetime, label_at=None) -> dict:  # noqa: ANN001
    """{"ways": {entity: nights}, "limit": minutes}. ``skip`` = pets, floor groups, presence zones, outside."""
    doors = [_ts(e["ts"]) for e in events if e.get("kind") == "on" and (m := meta.get(e["entity_id"]) or {}).get("category") == "openings" and not m.get("window")]
    sessions: list[list[dict]] = []
    for w in _walks(events, meta, skip):
        if sessions and w["start"] - sessions[-1][-1]["end"] < QUIET:
            sessions[-1].append(w)
        else:
            sessions.append([w])
    back: dict[str, set] = {}
    up: dict[str, set] = {}
    minutes: list[float] = []
    di = 0
    for s in sessions:
        start, end = s[0]["start"], s[-1]["end"]
        while di < len(doors) and doors[di] < start - DOOR_BEFORE:
            di += 1
        if not (_deep_night(sleep, start) or _deep_night(sleep, end)):
            continue
        way = (
            _deep_night(sleep, start)
            and _deep_night(sleep, end)
            and end - start <= SESSION_MAX
            and all(w["end"] - w["start"] <= WALK_MAX and not w["long"] for w in s)
            and end + QUIET <= now
            and not (di < len(doors) and doors[di] <= end + QUIET)
            and (label_at is None or label_at(end + QUIET / 2) != "empty")
        )
        for w in s:
            night = (w["start"].astimezone() - timedelta(hours=12)).date()
            for eid in w["ids"]:
                (back if way else up).setdefault(eid, set()).add(night)
            if way:
                minutes.append((w["end"] - w["start"]).total_seconds() / 60)
    ways = {eid: len(n) for eid, n in sorted(back.items()) if len(n) >= MIN_NIGHTS and len(n) >= len(up.get(eid, ()))}
    minutes.sort()
    p90 = minutes[min(len(minutes) - 1, int(0.9 * len(minutes)))] if minutes else 0.0
    return {"ways": ways, "limit": round(min(LIMIT_MAX, max(LIMIT_MIN, p90 + LIMIT_MARGIN)))}


class NightWalk:
    """The walk that is going on (or the last one) since Bifrost said "asleep"."""

    def __init__(self) -> None:
        self.start: datetime | None = None
        self.last: datetime | None = None
        self.ids: set[str] = set()
        self.opened: datetime | None = None  # the last door, or a window that opened while nobody was up

    def reset(self) -> None:
        self.start = self.last = self.opened = None
        self.ids = set()

    def running(self, t: datetime) -> bool:
        """Somebody may still be up at ``t``."""
        return self.last is not None and t - self.last <= WALK_MAX

    def motion(self, eid: str, t: datetime) -> None:
        if self.last is None or t - self.last >= GAP:
            self.start, self.ids = t, set()
        self.ids.add(eid)
        self.start = min(t, self.start or t)
        self.last = max(t, self.last or t)

    def opening(self, t: datetime, window: bool) -> None:
        if not window or not self.running(t):  # a window opened by somebody who is up is fresh air
            self.opened = t

    def calm(self, model: dict, still_on: set[str], lights: dict[str, datetime], now: datetime) -> bool:
        """True: everything since "asleep" was a short known way. ``lights`` = switched on by hand and still on."""
        for eid, t in sorted(lights.items(), key=lambda kv: kv[1]):
            if eid not in self.ids:
                self.motion(eid, t)
        if self.start is None or self.last is None:
            return False
        if self.ids & (still_on | set(lights)):
            self.last = max(self.last, now)
        if self.opened is not None and self.opened >= self.start - DOOR_BEFORE:
            return False
        ways = model.get("ways") or {}
        limit = timedelta(minutes=min(LIMIT_MAX, model.get("limit") or LIMIT_MIN))
        return self.ids <= set(ways) and self.last - self.start <= limit
