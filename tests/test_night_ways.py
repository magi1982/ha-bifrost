"""1.2: short ways at night (bathroom and back) keep "asleep"; a real wake-up still counts. Example data only."""

from datetime import UTC, datetime, timedelta

import pytest

from bifrost_app import nightways as nw
from bifrost_app.brain import Brain
from bifrost_app.engine import ASLEEP, HOME, Decision
from bifrost_app.store import Store

HALL, BATH, KITCHEN = "binary_sensor.hall", "binary_sensor.bath", "binary_sensor.kitchen"
LAMP, DOOR, WINDOW = "light.bath", "binary_sensor.front_door", "binary_sensor.bath_window"
META = {
    HALL: {"category": "motion", "name": "Hall"},
    BATH: {"category": "motion", "name": "Bath"},
    KITCHEN: {"category": "motion", "name": "Kitchen"},
    LAMP: {"category": "manual", "name": "Bath lamp"},
    DOOR: {"category": "openings", "name": "Front door"},
    WINDOW: {"category": "openings", "name": "Bath window", "window": True},
}
SLEEP = {"from": 22 * 60 + 30, "to": 6 * 60 + 30}
WAYS = {"ways": {HALL: 5, BATH: 5, LAMP: 4}, "limit": 8}


def at(hour, minute=0, day=0):
    return datetime(2026, 3, 10, hour).astimezone().astimezone(UTC) + timedelta(days=day, minutes=minute)


def pulse(eid, t, minutes=1.0):
    return [{"entity_id": eid, "ts": t.isoformat(), "kind": k, "state": k} for k, t in (("on", t), ("off", t + timedelta(minutes=minutes)))]


def learn(events, **kw):
    return nw.learn(sorted(events, key=lambda e: e["ts"]), META, kw.pop("skip", set()), SLEEP, at(12, day=9), **kw)


def bath_way(day, hour=2):
    return [*pulse(HALL, at(hour, 0, day)), *pulse(BATH, at(hour, 1, day), 3), *pulse(HALL, at(hour, 5, day))]


# --- learning ---------------------------------------------------------------------------------------------------
def test_three_nights_teach_a_way():
    assert learn([e for d in range(2) for e in bath_way(d)])["ways"] == {}
    m = learn([e for d in range(3) for e in bath_way(d)])
    assert m["ways"] == {BATH: 3, HALL: 3} and nw.LIMIT_MIN <= m["limit"] <= nw.LIMIT_MAX


def test_two_people_in_a_row_are_a_way_too():
    ev = [e for d in range(3) for e in [*bath_way(d), *pulse(BATH, at(2, 25, d), 2)]]
    assert BATH in learn(ev)["ways"]


@pytest.mark.parametrize(
    "extra",
    [
        lambda d: pulse(DOOR, at(2, 10, d)),  # left through a door
        lambda d: [e for k in range(9) for e in pulse(KITCHEN, at(2, 12 + 8 * k, d))],  # stayed up for more than an hour
        lambda d: pulse(BATH, at(2, 6, d), 40),  # one long stay
    ],
)
def test_a_real_wake_up_teaches_nothing(extra):
    assert learn([e for d in range(5) for e in [*bath_way(d), *extra(d)]])["ways"] == {}


def test_a_place_used_more_often_to_get_up_is_no_way():
    ev = [e for d in range(3) for e in pulse(KITCHEN, at(2, 0, d))]
    ev += [e for d in range(3, 8) for k in range(10) for e in pulse(KITCHEN, at(4, 6 * k, d))]
    assert learn(ev)["ways"] == {}


def test_evening_empty_house_and_skipped_sensors_teach_nothing():
    assert learn([e for d in range(5) for e in pulse(KITCHEN, at(22, 50, d))])["ways"] == {}
    ways = [e for d in range(5) for e in bath_way(d)]
    assert learn(ways, label_at=lambda t: "empty")["ways"] == {}
    assert learn(ways, skip={HALL})["ways"] == {BATH: 5}


def test_a_lamp_that_burns_all_night_does_not_stop_learning():
    ev = [e for d in range(4) for e in [*pulse(LAMP, at(21, 0, d), 600), *bath_way(d)]]
    m = learn(ev)
    assert BATH in m["ways"] and LAMP not in m["ways"]


# --- live -------------------------------------------------------------------------------------------------------
class House:
    def __init__(self, tmp_path, ways=WAYS, options=None, start=None):
        self.b = Brain(Store(str(tmp_path / "b.db")), options or {})
        self.b.set_meta(META)
        self.b.night_ways = ways
        self.now = start or at(2)
        self.b.started_at = self.now - timedelta(hours=3)
        self.states = {}
        assert self.tick() == ASLEEP

    def tick(self, minutes=0):
        for _ in range(minutes * 2):
            self.now += timedelta(seconds=30)
            self.d, _ = self.b.tick(self._home(), self.states, self.now)
        if not minutes:
            self.d, _ = self.b.tick(self._home(), self.states, self.now)
        return self.d.state

    def _home(self):
        return Decision(HOME, 92, ["Phone A is home"], 100, ["Phone A"], self.now)

    def edge(self, eid, kind="on"):
        self.states[eid] = {"state": kind, "last_changed": self.now.isoformat()}
        self.b.on_edge({"entity_id": eid, "ts": self.now, "kind": kind, "state": kind})

    def pulse(self, eid):
        self.edge(eid)
        self.edge(eid, "off")


def test_a_known_way_keeps_asleep_and_says_why(tmp_path):
    h = House(tmp_path)
    for eid in (HALL, BATH, HALL):
        h.pulse(eid)
        assert h.tick(2) == ASLEEP
    assert h.d.reasons[0].startswith("Short way at night")
    assert all(h.tick(1) == ASLEEP for _ in range(60))


def test_nothing_learned_or_switched_off_wakes_as_before(tmp_path):
    (tmp_path / "x").mkdir()
    for h in (House(tmp_path, ways={}), House(tmp_path / "x", options={"night_ways": False})):
        h.pulse(BATH)
        assert h.tick() == HOME


def test_an_unknown_place_wakes_at_once(tmp_path):
    h = House(tmp_path)
    h.pulse(HALL)
    assert h.tick(1) == ASLEEP
    h.pulse(KITCHEN)
    assert h.tick() == HOME


def test_getting_up_early_on_known_places_wakes_after_the_limit(tmp_path):
    h = House(tmp_path, start=at(4))
    seen = []
    for _ in range(6):
        h.pulse(BATH)
        seen.append(h.tick(2))
    assert seen[0] == ASLEEP and seen[-1] == HOME


def test_a_sensor_that_stays_on_wakes_after_the_limit(tmp_path):
    h = House(tmp_path)
    h.edge(BATH)
    assert h.tick(6) == ASLEEP and h.tick(4) == HOME


def test_a_door_wakes_even_when_it_is_closed_again(tmp_path):
    h = House(tmp_path)
    h.pulse(DOOR)
    h.pulse(HALL)
    assert h.tick() == HOME


def test_a_window_that_opens_before_the_motion_is_no_way(tmp_path):
    h = House(tmp_path)
    h.pulse(WINDOW)
    h.pulse(BATH)
    assert h.tick() == HOME


def test_fresh_air_on_the_way_is_fine(tmp_path):
    h = House(tmp_path)
    h.pulse(BATH)
    h.tick(1)
    h.edge(WINDOW)
    assert h.tick(1) == ASLEEP and h.b.walk.running(h.now)


def test_an_unexplained_entry_ends_the_calm(tmp_path):
    h = House(tmp_path)
    h.b.gs.suspicion = {"door": DOOR, "ts": h.now.isoformat(), "until": (h.now + timedelta(minutes=30)).isoformat(), "level": 2}
    h.pulse(HALL)
    assert h.tick() == HOME


def test_a_lamp_switched_by_hand(tmp_path):
    h = House(tmp_path)
    h.b.manual_on = {LAMP: h.now}
    h.pulse(BATH)
    assert h.tick(3) == ASLEEP
    assert h.tick(7) == HOME  # still on after the limit: somebody is up
    (tmp_path / "x").mkdir()
    h = House(tmp_path / "x")
    h.b.manual_on = {"light.living": h.now}
    h.pulse(BATH)
    assert h.tick() == HOME


def test_two_ways_in_one_night(tmp_path):
    h = House(tmp_path)
    for _ in range(3):
        h.pulse(BATH)
        assert h.tick(40) == ASLEEP


def test_learning_stores_the_ways(tmp_path):
    b = Brain(Store(str(tmp_path / "b.db")), {})
    b.set_meta(META)
    for d in range(4):
        for e in bath_way(d):
            b.store.add_event(datetime.fromisoformat(e["ts"]), e["entity_id"], "x", "motion", "Evidence", e["state"], kind=e["kind"])
    assert b.learn(at(12, day=5), {}, [], {})["night_ways"] == 2  # the log line: a count, no places
    assert b.learn_steps["night_ways"]["ok"]
    assert set(b.night_ways["ways"]) == {HALL, BATH}
    assert Brain(b.store, {}).night_ways == b.night_ways
