"""Card "Learning progress" on Pattern recognition: sensor changes today / stored, last and next learning run."""

from datetime import UTC, datetime, timedelta

import pytest

from bifrost_app import service as service_mod


@pytest.fixture(scope="module")
def svc(tmp_path_factory):
    from demo import build

    return build(str(tmp_path_factory.mktemp("lp") / "lp.db"))


def test_recognition_learn_has_progress_fields(svc):
    learn = svc.recognition_view()["learn"]
    for key in ("events_today", "events_total", "kept_days", "last_run", "next_run", "running", "since", "items"):
        assert key in learn
    assert learn["events_total"] > 0
    assert learn["events_total"] >= learn["events_today"] >= 0
    assert learn["kept_days"] == svc.store.retention_days
    assert learn["running"] in (True, False)


def test_today_counts_from_local_midnight(svc, tmp_path):
    from bifrost_app.store import Store

    store = Store(str(tmp_path / "m.db"))
    now = datetime(2026, 5, 3, 12, 0).astimezone()  # fixed local noon
    midnight = now.replace(hour=0)
    store.add_event(midnight - timedelta(minutes=1), "binary_sensor.a", "A", "motion", "Evidence", "on")
    store.add_event(midnight + timedelta(minutes=1), "binary_sensor.a", "A", "motion", "Evidence", "off")
    store.add_event(datetime(2026, 4, 30, 9, 0).astimezone(), "binary_sensor.a", "A", "motion", "Evidence", "on")
    old_store = svc.store
    svc.store = store
    try:
        lp = svc.learn_progress(now.astimezone(UTC))
    finally:
        svc.store = old_store
    assert lp["events_today"] == 1
    assert lp["events_total"] == 3


def test_next_run_is_last_run_plus_interval(svc):
    last = datetime(2026, 5, 3, 8, 0, tzinfo=UTC)
    old = svc._last_learn
    svc._last_learn = last
    try:
        lp = svc.learn_progress()
    finally:
        svc._last_learn = old
    assert service_mod.LEARN_EVERY == timedelta(hours=6)
    assert lp["every_h"] == 6
    assert lp["last_run"] == last.isoformat()
    assert lp["next_run"] == (last + service_mod.LEARN_EVERY).isoformat()


def test_no_run_yet_gives_null(svc):
    old = svc._last_learn
    svc._last_learn = None
    try:
        lp = svc.learn_progress()
    finally:
        svc._last_learn = old
    assert lp["last_run"] is None
    assert lp["next_run"] is None


def test_card_texts_in_both_languages():
    from pathlib import Path

    html = (Path(service_mod.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    for key in ("lp_today", "lp_total", "lp_last", "lp_next", "lp_running", "lp_soon", "lp_empty", "lp_details"):
        assert html.count(key + ":") >= 2, key  # TX.de and TX.en
