"""Elapsed-budget accounting across wall-clock changes and coordinator restarts."""

import pytest

from math_reels.config import Config
from math_reels.errors import ReelError
from math_reels.storage import Store


def clocks(monkeypatch):
    import math_reels.storage as module

    values = {"wall": 1000.0, "mono": 50.0, "boot": "fixture-boot-a"}
    monkeypatch.setattr(module.time, "time", lambda: values["wall"])
    monkeypatch.setattr(module.time, "monotonic", lambda: values["mono"])
    monkeypatch.setattr(module, "clock_session_id", lambda: values["boot"])
    return values


def test_forward_and_backward_wall_jumps_do_not_consume_or_refund_active_budget(
    tmp_path, monkeypatch
):
    clock = clocks(monkeypatch)
    store = Store(tmp_path)
    job = store.create("fixture", Config(), {})
    attempt = store.begin(job, "ingest", "one")
    clock.update(wall=100000.0, mono=52.0)
    store.finish(job, "ingest", attempt, "succeeded")
    assert store.job(job)["active_ms"] == pytest.approx(2000)
    attempt = store.begin(job, "context", "two")
    clock.update(wall=-100000.0, mono=55.0)
    store.finish(job, "context", attempt, "succeeded")
    assert store.job(job)["active_ms"] == pytest.approx(5000)
    assert [row["stage"] for row in store.inspect(job)["stages"]] == ["ingest", "context"]


def test_same_boot_reconcile_keeps_elapsed_attempt_and_request_history(tmp_path, monkeypatch):
    clock = clocks(monkeypatch)
    store = Store(tmp_path)
    job = store.create("fixture", Config(), {})
    store.reserve_call(job)
    store.begin(job, "lesson", "key")
    store.db.close()
    clock.update(wall=-100000.0, mono=53.0)
    resumed = Store(tmp_path)
    resumed.reconcile(job)
    assert resumed.job(job)["active_ms"] == pytest.approx(3000)
    assert resumed.job(job)["model_calls"] == 1
    assert resumed.inspect(job)["stages"][0]["error"] == "interrupted"
    assert resumed.begin(job, "lesson", "key") == 2


def test_unknown_clock_after_reboot_consumes_remaining_budget_without_reset(tmp_path, monkeypatch):
    clock = clocks(monkeypatch)
    store = Store(tmp_path)
    job = store.create("fixture", Config(), {})
    store.reserve_call(job)
    store.begin(job, "lesson", "key")
    store.db.close()
    clock.update(wall=-100000.0, mono=2.0, boot="fixture-boot-b")
    resumed = Store(tmp_path)
    resumed.reconcile(job)
    assert resumed.job(job)["model_calls"] == 1
    assert resumed.job(job)["active_ms"] == Config().reel_wall_s * 1000
    assert (
        resumed.db.execute(
            "SELECT COUNT(*) FROM events WHERE kind='elapsed_unavailable_charge'"
        ).fetchone()[0]
        == 1
    )
    with pytest.raises(ReelError, match="active-time budget exhausted"):
        resumed.begin(job, "lesson", "key")
