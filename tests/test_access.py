"""1.1.2: only active administrators of Home Assistant open the app."""

import http.client
import json
import threading
import urllib.error
import urllib.request

import pytest

from bifrost_app import ha_client, web
from bifrost_app.access import FRESH_S, RETRY_S, STALE_S, AdminGate, admin_ids

USERS = [
    {"id": "owner", "is_owner": True, "is_active": True, "group_ids": []},
    {"id": "admin", "is_owner": False, "is_active": True, "group_ids": ["system-admin"]},
    {"id": "user", "is_owner": False, "is_active": True, "group_ids": ["system-users"]},
    {"id": "read", "is_owner": False, "is_active": True, "group_ids": ["system-read-only"]},
    {"id": "off", "is_owner": False, "is_active": False, "group_ids": ["system-admin"]},
    {"id": "", "is_active": True, "group_ids": ["system-admin"]},
    {"id": "broken", "is_active": True, "group_ids": None},
    "nonsense",
]


class Source:
    def __init__(self):
        self.users, self.fail, self.calls = USERS, False, 0

    def __call__(self):
        self.calls += 1
        if self.fail:
            raise OSError("down")
        return self.users


@pytest.fixture
def gate():
    src, now = Source(), [1000.0]
    g = AdminGate(src, clock=lambda: now[0])
    return g, src, now


def test_admin_ids():
    assert admin_ids(USERS) == {"owner", "admin"}


def test_missing_user_is_refused_without_a_read(gate):
    g, src, _ = gate
    assert g.is_admin(None) is False and g.is_admin("") is False and src.calls == 0


def test_list_is_cached_and_a_lost_role_counts_after_a_minute(gate):
    g, src, now = gate
    assert g.is_admin("admin") is True and g.is_admin("user") is False and g.is_admin("stranger") is False
    assert src.calls == 1
    src.users = [USERS[0]]
    now[0] += FRESH_S - 1
    assert g.is_admin("admin") is True
    now[0] += 1
    assert g.is_admin("admin") is False and src.calls == 2


def test_home_assistant_down(gate):
    g, src, now = gate
    src.fail = True
    assert g.is_admin("admin") is None and g.is_admin("admin") is None and src.calls == 1  # pause between two reads
    src.fail = False
    now[0] += RETRY_S
    assert g.is_admin("admin") is True
    src.fail = True
    now[0] += STALE_S - 1
    assert g.is_admin("admin") is True and g.is_admin("user") is False  # the last list is still valid
    now[0] += 1
    assert g.is_admin("admin") is None


def test_slow_home_assistant_holds_up_only_one_request(gate):
    g, src, now = gate
    assert g.is_admin("admin") is True
    entered, go = threading.Event(), threading.Event()

    def slow():
        entered.set()
        assert go.wait(5)
        return []

    g._list_users = slow
    now[0] += FRESH_S
    reader = threading.Thread(target=g.is_admin, args=("admin",))
    reader.start()
    assert entered.wait(5)
    assert g.is_admin("admin") is True and g.is_admin("user") is False  # answered from the valid list, without waiting
    go.set()
    reader.join(5)
    assert g.is_admin("admin") is False


class Client:
    def __init__(self, src):
        self.list_users = src


class Service:
    language = "de"

    def __init__(self, src):
        self.client, self.scans = Client(src), 0

    def status_view(self):
        return {"private": 1}

    def request_scan(self):
        self.scans += 1


@pytest.fixture
def app(monkeypatch):
    """The real server with serve(); the test client takes the place of the Ingress proxy."""
    monkeypatch.delenv("BIFROST_DEV", raising=False)
    monkeypatch.setattr(web, "INGRESS_IP", "127.0.0.1")
    src = Source()
    svc = Service(src)
    httpd = web.serve(svc, port=0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def call(path, user=None, post=False):
        headers = {"X-Remote-User-Id": user} if user else {}
        if post:
            headers |= {"Content-Type": "application/json", "X-Bifrost-Request": "1"}
        req = urllib.request.Request(f"http://127.0.0.1:{httpd.server_address[1]}{path}", b"{}" if post else None, headers)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:  # noqa: S310
                return r.status, r.read()
        except urllib.error.HTTPError as err:
            return err.code, err.read()

    call.port = httpd.server_address[1]
    yield call, svc, src
    httpd.shutdown()
    httpd.server_close()


def test_admin_opens_everything(app):
    call, svc, _ = app
    assert json.loads(call("/api/status", "admin")[1]) == {"private": 1}
    assert call("/", "owner")[0] == 200
    assert call("/api/scan", "admin", post=True)[0] == 202 and svc.scans == 1


@pytest.mark.parametrize("user", [None, "user", "read", "off", "stranger"])
def test_everybody_else_is_refused_on_every_route(app, user):
    call, svc, _ = app
    for path in ["/api/status", "/api/entities", "/api/calendars", "/api/entity_detail?entity_id=light.a", "/api/why", "/api/floorplan", "/api/house/export", "/nope", *web.VIEWS]:
        code, body = call(path, user)
        assert code == 403 and json.loads(body) == {"error": "administrators only"}, path
    for path in ["/api/scan", "/api/language", "/api/entity", *web.ACTIONS]:
        assert call(path, user, post=True)[0] == 403, path
    assert svc.scans == 0
    code, page = call("/", user)
    assert code == 403 and "Nur für Administratoren" in page.decode() and len(page) < 2000  # the notice, not the app


def test_two_user_headers_are_refused(app):
    call, svc, _ = app
    conn = http.client.HTTPConnection("127.0.0.1", call.port, timeout=5)
    conn.putrequest("GET", "/api/status")
    conn.putheader("X-Remote-User-Id", "admin")
    conn.putheader("x-remote-user-id", "user")
    conn.endheaders()
    assert conn.getresponse().status == 403
    conn.close()


def test_no_answer_from_home_assistant_refuses(app):
    call, svc, src = app
    src.fail = True
    assert call("/api/status", "admin")[0] == 503
    assert call("/api/scan", "admin", post=True)[0] == 503 and svc.scans == 0
    code, page = call("/", "admin")
    assert code == 503 and "gerade nicht prüfen" in page.decode()


def test_handler_without_gate_refuses(monkeypatch):
    monkeypatch.setattr(web, "INGRESS_IP", "127.0.0.1")
    httpd = web.ThreadingHTTPServer(("127.0.0.1", 0), web.make_handler(Service(Source())))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{httpd.server_address[1]}/api/status", headers={"X-Remote-User-Id": "admin"}), timeout=5)  # noqa: S310
        assert err.value.code == 403
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.mark.parametrize("answer", [{"success": False, "error": {"code": "unauthorized"}}, {"success": True, "result": None}])
def test_list_users(monkeypatch, answer):
    class Ws:
        closed = 0
        reply = {"success": True, "result": USERS}

        def send_json(self, msg):
            assert msg["type"] == "config/auth/list"

        def recv_json(self):
            return self.reply

        def close(self):
            self.closed += 1

    ws = Ws()
    client = ha_client.HAClient("http://localhost:1", "example-token")
    monkeypatch.setattr(client, "_ws_open", lambda timeout=None: ws)
    assert client.list_users() == USERS and ws.closed == 1
    ws.reply = answer
    with pytest.raises(ha_client.HAError):
        client.list_users()
    assert ws.closed == 2
