"""Small controller/process fixtures; never counted as AI or Metal evidence."""

import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from math_reels.config import Config
from math_reels.storage import Store


def driver():
    path = Path(__file__).resolve().parents[1] / "scripts/smoke_engine.py"
    spec = importlib.util.spec_from_file_location("smoke_control_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_stop_request_reaches_the_current_child_before_driver_returns(tmp_path):
    module = driver()
    state, run = tmp_path / "state", tmp_path / "run"
    state.mkdir()
    run.mkdir()
    job = "a" * 32
    (state / job).mkdir()
    cancel = state / job / "cancel.requested"
    child = """import json,os,sys,time
from pathlib import Path
print('Created video job '+sys.argv[1],file=sys.stderr,flush=True)
end=time.monotonic()+3
while time.monotonic()<end:
 if Path(sys.argv[2]).exists():
  print(json.dumps({'cancelled':True,'pid':os.getpid()}),flush=True)
  sys.exit(5)
 time.sleep(.01)
sys.exit(2)
"""
    started = time.monotonic()
    result = module.run_case(
        [sys.executable, "-c", child, job, str(cancel)],
        run,
        "fixture",
        state,
        lambda: time.monotonic() - started > 0.1,
    )
    assert result.returncode == 5 and cancel.exists()
    record = json.loads(result.stdout)
    assert record["cancelled"] and module.created_job(result.stderr) == job
    with __import__("pytest").raises(ProcessLookupError):
        os.kill(record["pid"], 0)


def test_interrupted_batch_records_the_case_and_never_starts_the_next(tmp_path, monkeypatch):
    module = driver()
    calls = []
    run, state = tmp_path / "run", tmp_path / "state"

    def fake_case(command, folder, name, state_dir, stop_requested):
        calls.append(name)
        store = Store(state_dir)
        try:
            job = store.create("local_ai", Config(), {"prompt": "controller fixture"})
            store.set_status(job, "cancelled", "cancelled")
        finally:
            store.db.close()
        (folder / "stop.requested").touch()
        return subprocess.CompletedProcess(command, 5, "{}", "Created video job " + job + "\n")

    monkeypatch.setattr(module, "run_case", fake_case)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "smoke",
            "--case",
            "secant-square",
            "--case",
            "polynomial-limit",
            "--state-dir",
            str(state),
            "--output",
            str(run),
        ],
    )
    before = signal.getsignal(signal.SIGTERM)
    assert module.main() == 130
    report = json.loads((run / "report.json").read_text())
    assert report["interrupted"] and not report["passed"]
    assert report["planned_cases"] == 2 and report["completed_cases"] == 1
    assert report["cases"][0]["status"] == "cancelled" and report["cases"][0]["model_calls"] == 0
    assert calls == ["secant-square"]
    assert signal.getsignal(signal.SIGTERM) == before


def test_job_identifier_parser_accepts_only_the_controller_uuid_shape():
    module = driver()
    assert module.created_job("Created video job " + "b" * 32) == "b" * 32
    assert module.created_job("Created video job ../../outside") is None
    assert module.created_job("prefix Created video job " + "b" * 32) is None
