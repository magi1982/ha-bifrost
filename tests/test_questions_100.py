"""1.0: question counts, HA groups are no duplicates, sensor doctor ignores bells and counters."""

from datetime import UTC, datetime, timedelta

from bifrost_app import blocks
from bifrost_app.questions import Inbox
from bifrost_app.service import _not_groups


class _Store:
    def __init__(self):
        self.o = {}

    def get_obj(self, k, i):
        return self.o.get((k, i))

    def put_obj(self, k, i, v):
        self.o[(k, i)] = v

    def list_objs(self, k):
        return [v for (kk, _), v in self.o.items() if kk == k]


NOW = datetime(2026, 12, 1, 12, tzinfo=UTC)


def test_a_rechecked_state_is_no_new_occurrence():
    ib = Inbox(_Store())
    for i in range(50):
        ib.ask("side_conflict", "binary_sensor.x", {"sensor": "binary_sensor.x"}, NOW + timedelta(hours=i))
    assert ib.all()[0]["count"] == 1
    for i in range(3):
        ib.ask("suspicious_entry", "door|t", {"door": "d"}, NOW + timedelta(hours=i), safety=True)
    assert next(q for q in ib.all() if q["type"] == "suspicious_entry")["count"] == 3


def test_ha_groups_are_no_duplicates():
    states = {"light.all": {"attributes": {"entity_id": ["light.a", "light.b"]}}, "light.a": {"attributes": {}}}
    dups = [{"a": "light.all", "b": "light.a"}, {"a": "binary_sensor.m1", "b": "binary_sensor.m2"}]
    assert _not_groups(dups, states) == [{"a": "binary_sensor.m1", "b": "binary_sensor.m2"}]


def test_doctor_never_calls_a_bell_dead_and_ignores_counter_gaps():
    meta = {
        "binary_sensor.front_bell": {"name": "Front bell", "category": "openings", "device_class": "door"},
        "binary_sensor.front_door": {"name": "Front door", "category": "openings", "device_class": "door"},
        "sensor.router_rx": {"name": "Router RX", "category": "network"},
    }
    t = NOW - timedelta(days=5)
    ev = [{"ts": (t + timedelta(hours=h)).isoformat(), "entity_id": "binary_sensor.front_door", "kind": "on"} for h in range(0, 100, 5)]
    ev += [{"ts": (t + timedelta(minutes=10 * k)).isoformat(), "entity_id": "sensor.router_rx", "kind": "gap"} for k in range(300)]
    probs = {(p["entity_id"], p["problem"]) for p in blocks.sensor_doctor(ev, meta, 5)}
    assert ("binary_sensor.front_bell", "dead") not in probs
    assert not any(e == "sensor.router_rx" for e, _ in probs)
