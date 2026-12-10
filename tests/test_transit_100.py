"""1.0 transits: noise pulses, openings, direction by sensor order, entrance groups, person and routines."""

from datetime import UTC, datetime, timedelta

from bifrost_app import blocks
from bifrost_app import transit as tr

META = {
    "binary_sensor.out_front": {"name": "Front outside motion", "category": "motion", "area": "Entrance"},
    "binary_sensor.hall": {"name": "Hall motion", "category": "motion", "area": "Hall"},
    "binary_sensor.living": {"name": "Living motion", "category": "motion", "area": "Living"},
    "binary_sensor.garage_motion": {"name": "Garage motion", "category": "motion", "area": "Garage"},
    "binary_sensor.driveway": {"name": "Driveway motion", "category": "motion", "area": "Driveway"},
    "binary_sensor.front_door": {"name": "Front door", "category": "openings", "device_class": "door", "area": "Hall"},
    "binary_sensor.garage_house_door": {"name": "Garage door to house", "category": "openings", "device_class": "door", "area": "Garage"},
    "binary_sensor.gate_closed": {"name": "Garage gate closed", "category": "openings", "device_class": "garage_door", "area": "Garage"},
    "binary_sensor.gate_bell": {"name": "Garage gate bell", "category": "openings", "device_class": "door", "area": "Garage"},
    "binary_sensor.front_access_ok": {"name": "Front access granted", "category": "access", "area": "Hall"},
    "binary_sensor.garage_open_lamp": {"name": "Garage offen", "category": "openings", "device_class": "door", "area": "Garage"},
    "device_tracker.phone_a": {"name": "Phone A", "category": "devices"},
}
SIDES = {
    "binary_sensor.out_front": {"side": "outside"},
    "binary_sensor.driveway": {"side": "outside"},
    "binary_sensor.garage_motion": {"side": "transition"},
    "binary_sensor.hall": {"side": "inside"},
    "binary_sensor.living": {"side": "inside"},
}
MOTIONS = {e for e, m in META.items() if m["category"] == "motion"}
DOORS = {e for e, m in META.items() if blocks.is_door({**m, "entity_id": e})}
START = datetime(2026, 11, 2, tzinfo=UTC).astimezone().replace(hour=0, minute=0, second=0, microsecond=0)  # a Monday


def ev(t, eid, kind="on"):
    return {"ts": t.astimezone(UTC).isoformat(), "entity_id": eid, "kind": kind}


def pulse(t, eid, sec=30):
    return [ev(t, eid), ev(t + timedelta(seconds=sec), eid, "off")]


def leave_by_car(t):
    out = pulse(t, "binary_sensor.living") + pulse(t + timedelta(seconds=40), "binary_sensor.hall")
    out += [ev(t + timedelta(seconds=50), "binary_sensor.garage_house_door"), ev(t + timedelta(seconds=58), "binary_sensor.garage_house_door", "off")]
    out += pulse(t + timedelta(seconds=60), "binary_sensor.garage_motion")
    out += [ev(t + timedelta(seconds=90), "binary_sensor.gate_closed", "off"), ev(t + timedelta(seconds=150), "binary_sensor.gate_closed")]
    out += pulse(t + timedelta(seconds=110), "binary_sensor.driveway")
    out += [ev(t + timedelta(minutes=6), "device_tracker.phone_a", "away")]
    return out


def come_home_front(t):
    out = [ev(t - timedelta(minutes=1), "device_tracker.phone_a", "home")]
    out += pulse(t, "binary_sensor.out_front") + [ev(t + timedelta(seconds=15), "binary_sensor.front_access_ok")]
    out += [ev(t + timedelta(seconds=20), "binary_sensor.front_door"), ev(t + timedelta(seconds=30), "binary_sensor.front_door", "off")]
    out += pulse(t + timedelta(seconds=35), "binary_sensor.hall")
    return out


def air_from_inside(t):
    door = [ev(t + timedelta(seconds=10), "binary_sensor.front_door"), ev(t + timedelta(seconds=200), "binary_sensor.front_door", "off")]
    return pulse(t, "binary_sensor.hall") + door + pulse(t + timedelta(seconds=40), "binary_sensor.hall")


def weeks(n=3):
    out = []
    for d in range(7 * n):
        day = START + timedelta(days=d)
        if day.weekday() < 5:
            out += leave_by_car(day.replace(hour=7, minute=5) + timedelta(minutes=(d * 7) % 13))
            out += come_home_front(day.replace(hour=17, minute=20) + timedelta(minutes=(d * 5) % 11))
        out += air_from_inside(day.replace(hour=10, minute=0))
        # a rat at night: short isolated pulses in the hall
        for k in range(3):
            out += pulse(day.replace(hour=2, minute=10 * k), "binary_sensor.hall", sec=4)
    return out


OWNERS = {"device_tracker.phone_a": ("anna", "Anna")}


def build():
    return tr.build(weeks(), META, SIDES, MOTIONS, DOORS, OWNERS, {d: META[d]["name"] for d in DOORS})


def test_bells_access_readers_and_status_lamps_are_no_doors():
    assert "binary_sensor.gate_bell" not in DOORS
    assert "binary_sensor.front_access_ok" not in DOORS
    assert "binary_sensor.garage_open_lamp" not in DOORS
    assert {"binary_sensor.front_door", "binary_sensor.garage_house_door", "binary_sensor.gate_closed"} <= DOORS


def test_noise_pulses_are_isolated_short_motion_only():
    noise, count = tr.noise_pulses(weeks(1), MOTIONS)
    assert count == {"binary_sensor.hall": 21}  # 3 per night, 7 nights – real walks never count
    assert len(noise) == 21


def test_a_bouncing_and_inverted_gate_contact_is_one_opening_per_passage():
    t = START.replace(hour=8)
    evs = [ev(t, "binary_sensor.gate_closed", "on"), ev(t + timedelta(minutes=10), "binary_sensor.gate_closed", "off")]
    evs += [ev(t + timedelta(minutes=10, seconds=5), "binary_sensor.gate_closed", "on"), ev(t + timedelta(minutes=10, seconds=9), "binary_sensor.gate_closed", "off")]
    ops = tr.openings(evs, {"binary_sensor.gate_closed"}, META)
    assert len(ops) == 1 and ops[0][0] == t + timedelta(minutes=10)


def test_direction_by_order_even_when_somebody_else_is_inside():
    r = build()
    d = r["doors"]
    assert d["binary_sensor.front_door"]["entry"] >= 15 and d["binary_sensor.front_door"]["inside_only"] >= 20
    assert d["binary_sensor.garage_house_door"]["exit"] >= 15
    assert "binary_sensor.front_access_ok" in d["binary_sensor.front_door"]["access"]


def test_gate_and_garage_door_are_one_entrance_and_one_transit():
    r = build()
    out = [t for t in r["transits"] if t["dir"] == "exit"]
    assert out and all(set(t["doors"]) == {"binary_sensor.garage_house_door", "binary_sensor.gate_closed"} for t in out)


def test_routines_with_time_window_and_person():
    r = build()
    by = {(p["dir"], p["days"]): p for p in r["routines"]}
    leave = by[("exit", "workday")]
    assert "07:00" <= leave["time"] <= "07:20" and leave["on_days"] == 15 and leave["regular"] == 1.0
    assert leave["who"][0]["name"] == "Anna" and leave["who"][0]["share"] == 1.0
    home = by[("entry", "workday")]
    assert "17:15" <= home["time"] <= "17:35" and home["doors"] == ["binary_sensor.front_door"]
    assert not any(p["days"] == "weekend" for p in r["routines"])  # airing from inside is no routine
    assert routine_ids_are_stable(r)


def routine_ids_are_stable(r):
    again = build()
    return [p["id"] for p in r["routines"]] == [p["id"] for p in again["routines"]]


def test_state_now_for_the_entity():
    r = build()
    p = next(p for p in r["routines"] if p["dir"] == "exit")
    monday = START + timedelta(days=21)
    inside = monday.replace(hour=7, minute=10)
    st = tr.state_now(p, inside, [])
    assert st["today"] and st["in_window"] and not st["done"]
    done = [{"t": inside.isoformat(), "doors": p["doors"], "dir": "exit"}]
    assert tr.state_now(p, inside + timedelta(minutes=5), done)["done"]
    assert tr.state_now(p, monday.replace(hour=12), [])["late"]
    assert not tr.state_now(p, monday.replace(hour=7, minute=10) + timedelta(days=5), [])["today"]  # Saturday


def test_live_detector_uses_the_order_and_ignores_the_bounce():
    m = blocks.learn(weeks(), META, [])
    m["sides"] = {**m["sides"], **SIDES}
    det = blocks.Detector()
    det.model = m
    t = START + timedelta(days=30, hours=9)
    for e in come_home_front(t):
        if e["entity_id"].startswith("device_tracker"):
            continue
        acc = e["entity_id"] == "binary_sensor.front_access_ok"
        det.feed({**e, "access": True} if acc else e)
    det.feed(ev(t + timedelta(seconds=40), "binary_sensor.front_door"))  # bounced: same passage
    out = det.tick(t + timedelta(minutes=3))
    assert [o["result"] for o in out] == ["entry"]


def test_kids_alone_only_when_every_adult_is_away():
    from bifrost_app.people import Person, kids_alone

    ps = [Person(id="a", name="Adult A"), Person(id="b", name="Adult B"), Person(id="k", name="Kid", adult=False, no_phone=True)]
    led = {"people": [{"id": "a", "state": "away"}, {"id": "b", "state": "away"}, {"id": "k", "state": "no_device"}]}
    assert kids_alone(ps, led, "home")["on"]
    assert not kids_alone(ps, led, "away")["on"]
    led["people"][1]["state"] = "unclear"  # an unclear adult is never "away"
    assert not kids_alone(ps, led, "home")["on"]
    led["people"][1]["state"] = "home"
    assert kids_alone(ps, led, "home")["why"] == "adult_home"
    assert not kids_alone([p for p in ps if p.adult], led, "home")["on"]  # no children set up: never on
