"""0.56: after a Home Assistant restart the entities must come back by themselves.

Seen on 6.12.2026: the Bluetooth link reconnected, but the first send of the entities used the socket from before the
restart, failed with "WebSocket closed by server", set the outlet to "bridge not ready" – and no reconnect ever came,
because the link itself was fine. All Bifrost entities stayed unavailable for three days."""

from datetime import UTC, datetime, timedelta

from bifrost_app.ha_client import HAError
from bifrost_app.outlet import RETRY_S, Outlet


class Store:
    def __init__(self):
        self.v = {"bridge_migrated": "2026-11-01T00:00:00+00:00"}

    def get_value(self, k):
        return self.v.get(k)

    def set_value(self, k, v):
        self.v[k] = v


class FlakyBridge:
    """The first n sends fail like a socket from before the restart, then the bridge takes everything."""

    def __init__(self, fail=1):
        self.fail, self.sent = fail, []

    def bridge_entities(self, payload):
        if self.fail:
            self.fail -= 1
            raise HAError("WebSocket closed by server")
        self.sent.extend(r["entity_id"] for r in payload.get("entities", []))
        return {}


def _connected(out):
    out.set_bridge(True)
    out._bridge_since = datetime.now(UTC) - timedelta(seconds=30)


def test_entities_come_back_after_a_failed_send_while_the_link_stays_up():
    br = FlakyBridge(fail=1)
    out = Outlet(br, Store(), interval=30)
    _connected(out)
    out.set_state("sensor.bifrost_home_status", "home", {})  # fails: old socket
    assert not out.bridge_ready and out._dirty
    out.tick()  # too early – no storm of retries
    assert br.sent == []
    out._retry_at = datetime.now(UTC) - timedelta(seconds=1)  # RETRY_S later
    out.tick()
    assert "sensor.bifrost_home_status" in br.sent and out.bridge_ready and not out._dirty


def test_a_bridge_that_is_really_gone_is_retried_slowly_and_never_via_rest():
    br = FlakyBridge(fail=100)
    out = Outlet(br, Store(), interval=30)
    _connected(out)
    out.set_state("sensor.bifrost_confidence", "80", {})
    for _ in range(5):
        out._retry_at = datetime.now(UTC) - timedelta(seconds=1)
        out.tick()
    assert br.sent == [] and out._dirty and not out.bridge_ready
    assert out._retry_at > datetime.now(UTC) + timedelta(seconds=RETRY_S - 2)


def test_client_retries_once_on_a_fresh_socket_after_a_restart(monkeypatch):
    from bifrost_app import ha_client

    class Dead:
        def send_json(self, m):
            raise HAError("WebSocket closed by server")

        def close(self):
            pass

    class Fresh:
        def __init__(self):
            self.last = None

        def send_json(self, m):
            self.last = m

        def recv_json(self):
            return {"id": self.last["id"], "type": "result", "success": True, "result": {}}

        def close(self):
            pass

    c = ha_client.HAClient.__new__(ha_client.HAClient)
    c._ent_ws, c._ent_id = Dead(), 3
    monkeypatch.setattr(c, "_ws_open", lambda: Fresh(), raising=False)
    assert c.bridge_entities({"entities": []}) == {}
