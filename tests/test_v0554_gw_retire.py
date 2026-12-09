"""0.55.4: a gateway that Home Assistant no longer lists leaves Bifrost. Example data only."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "bifrost" / "app"))

from bifrost_app import gwhealth as gwh  # noqa: E402
from bifrost_app.blehub import BleHub  # noqa: E402
from bifrost_app.bluetooth import Tracker  # noqa: E402
from bifrost_app.store import Store  # noqa: E402

T0 = 1_764_000_000.0
A, B, C = "AA:BB:CC:00:00:01", "AA:BB:CC:00:00:02", "AA:BB:CC:00:00:03"
TAG = "11:22:33:44:55:66"


def _scanners(*srcs: str) -> list[dict]:
    return [{"source": s, "name": f"Example gateway {s[-2:]}"} for s in srcs]


def _heard(tr: Tracker, src: str, t: float) -> None:
    tr.ingest([{"address": TAG, "rssi": -60, "time": t, "source": src}], t)


def test_bridge_list_retires_a_gateway_that_is_gone():
    tr = Tracker()
    tr.apply_bridge({"scanners": _scanners(A, B, C), "snapshot": True, "add": []}, T0)
    assert set(tr.sources) == {A, B, C}
    tr.apply_bridge({"scanners": _scanners(A, B)}, T0 + 10)  # Bluetooth switched off on C
    assert tr.gateways == [A, B]
    assert set(tr.sources) == {A, B}  # C never sent anything: gone at once


def test_a_gateway_heard_lately_stays_until_it_is_quiet():
    tr = Tracker()
    tr.apply_bridge({"scanners": _scanners(A, B), "snapshot": True, "add": []}, T0)
    _heard(tr, B, T0)
    tr.apply_bridge({"scanners": _scanners(A)}, T0 + 10)  # list and adverts can come in any order
    assert B in tr.sources
    assert tr.retire_sources({A}, T0 + 300) == []
    assert tr.retire_sources({A}, T0 + 601) == [B]


def test_empty_bridge_list_keeps_the_gateways():
    tr = Tracker()
    tr.apply_bridge({"scanners": _scanners(A, B), "snapshot": True, "add": []}, T0)
    tr.apply_bridge({"scanners": []}, T0 + 10)  # Bluetooth broken in HA: the silent gateways must stay visible
    assert set(tr.sources) == {A, B}


def test_a_gateway_that_comes_back_is_listed_again():
    tr = Tracker()
    tr.apply_bridge({"scanners": _scanners(A, B), "snapshot": True, "add": []}, T0)
    tr.apply_bridge({"scanners": _scanners(A)}, T0 + 10)
    assert set(tr.sources) == {A}
    tr.apply_bridge({"scanners": _scanners(A, B)}, T0 + 20)
    assert set(tr.sources) == {A, B}


def test_health_forgets_the_open_gap_of_a_retired_gateway():
    h = gwh.GatewayHealth()
    t = T0
    while t <= T0 + 2000:  # B silent for more than 30 minutes: one push
        out = h.tick({A: {"last": t}, B: {"last": T0}}, t)
        t += 60
    assert B in h.gap and B in h.pushed
    assert out == [] or out == [B]
    h.tick({A: {"last": t}}, t)  # B is retired
    assert B not in h.gap and B not in h.pushed


def test_retired_gateway_gives_no_push_and_leaves_the_view(tmp_path):
    hub = BleHub(Store(str(tmp_path / "h.db")))
    hub.tracker.apply_bridge({"scanners": _scanners(A, B), "snapshot": True, "add": []}, T0)
    _heard(hub.tracker, A, T0)
    _heard(hub.tracker, B, T0)
    hub.tracker.apply_bridge({"scanners": _scanners(A)}, T0 + 30)  # B: Bluetooth switched off
    pushed = []
    t = T0
    while t <= T0 + 4000:
        _heard(hub.tracker, A, t)
        pushed += hub.health_tick(t)
        t += 60
    assert pushed == []  # retired after 10 quiet minutes, before the 30-minute push
    v = hub.view([], {}, t)
    assert [s["source"] for s in v["scanners"]] == [A]
    assert v["silent"] == []
