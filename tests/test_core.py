import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from math_reels.config import Config
from math_reels.contracts import Curriculum, LessonPlan
from math_reels.engine import new_fixture, run_foundation
from math_reels.errors import ReelError
from math_reels.fixtures import secant_fixture
from math_reels.io import canonical, parse_json, safe_path
from math_reels.storage import Store
from math_reels.validation import check_claim, validate_lesson


@pytest.mark.parametrize("raw", ['{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', '[' * 1100, '"' + 'x' * 1048576 + '"'])
def test_strict_json(raw):
    with pytest.raises(ReelError):
        parse_json(raw)


@pytest.mark.parametrize("expr", [
    {"op": "integer", "value": True}, {"op": "integer", "value": 10**13},
    {"op": "rational", "numerator": 1, "denominator": 0},
    {"op": "rational", "numerator": 2, "denominator": 4},
    {"op": "symbol", "name": "evil"},
    {"op": "call", "name": "__import__"},
    {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 17},
    {"op": "pow", "base": {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 16}, "exponent": 16},
])
def test_ast_rejects_unsafe(expr):
    data = secant_fixture()[0].model_dump(mode="json")
    data["expression_table"]["fx"] = expr
    with pytest.raises(ValidationError):
        LessonPlan.model_validate(data)


def test_fixture_gold_and_false_math():
    lesson, curriculum = secant_fixture()
    report = validate_lesson(lesson, curriculum)
    assert report.passed and len(report.claim_results) == 7
    data = lesson.model_dump(mode="json")
    data["claims"][2]["rhs_ref"] = "nine"
    wrong = LessonPlan.model_validate(data)
    assert check_claim(wrong, wrong.claims[2]).verdict == "false"
    assert check_claim(lesson, lesson.claims[0], timeout_s=0.001).verdict == "unknown"


def test_domain_membership_and_calculus_gate():
    lesson, _ = secant_fixture()
    data = lesson.model_dump(mode="json")
    data["domains"]["real_x"]["excluded"] = [{"op": "integer", "value": 1}]
    outside = LessonPlan.model_validate(data)
    assert check_claim(outside, outside.claims[0]).verdict == "false"
    data["claims"] = [{"claim_id": "d", "claim_type": "derivative", "expression_ref": "fx", "variable": "x", "expected_ref": "four", "domain_ref": "real_x"}]
    data["narration"] = [{"segment_id": "n", "scene_id": "s", "text": "Check derivative", "claim_ids": ["d"]}]
    data["checkpoint"]["claim_ids"] = ["d"]
    calculus = LessonPlan.model_validate(data)
    assert check_claim(calculus, calculus.claims[0]).verdict == "unsupported"


@pytest.mark.parametrize("mutation", ["dangling", "cycle", "duplicate"])
def test_graph_rejection(mutation):
    data = secant_fixture()[1].model_dump(mode="json")
    if mutation == "dangling":
        data["edges"][0]["from_id"] = "missing"
    elif mutation == "cycle":
        e = data["edges"][0].copy()
        e["from_id"], e["to_id"] = e["to_id"], e["from_id"]
        data["edges"].append(e)
    else:
        data["concepts"].append(data["concepts"][0])
    with pytest.raises(ValidationError):
        Curriculum.model_validate(data)


def test_fixture_resume_and_corruption(tmp_path):
    store = Store(tmp_path)
    job_id = new_fixture(store)
    first, code = run_foundation(store, job_id)
    assert code == 3 and first["status"] == "blocked" and first["math_passed"]
    second, code = run_foundation(store, job_id)
    assert len(second["reused_stages"]) == 4
    assert first["artifacts"]["validate"]["sha256"] == second["artifacts"]["validate"]["sha256"]
    artifact = second["artifacts"]["lesson"]
    (tmp_path / artifact["path"]).write_text("corrupted")
    changes = store.reconcile(job_id)
    assert any("invalid" in c for c in changes)
    third, _ = run_foundation(store, job_id)
    assert third["reused_stages"] == ["ingest", "context"]
    assert third["artifacts"]["lesson"]["attempt"] == 2
    store.db.close()


def test_persistent_attempts_calls_interruption_and_orphans(tmp_path):
    store = Store(tmp_path)
    job = new_fixture(store)
    for _ in range(12):
        store.reserve_call(job)
    store.db.close()
    store = Store(tmp_path)
    with pytest.raises(ReelError, match="Model-call"):
        store.reserve_call(job)
    for _ in range(3):
        attempt = store.begin(job, "lesson", "key")
        store.finish(job, "lesson", attempt, "failed")
    with pytest.raises(ReelError, match="Attempt budget"):
        store.begin(job, "lesson", "key")
    attempt = store.begin(job, "ingest", "key")
    orphan = tmp_path / job / "orphan.json"
    orphan.parent.mkdir()
    orphan.write_text("{}")
    changes = store.reconcile(job)
    assert {"interrupted": "ingest"} in changes
    assert {"orphan": f"{job}/orphan.json"} in changes
    assert store.inspect(job)["stages"][-1]["attempt"] == attempt
    store.db.close()


def test_paths_and_lock(tmp_path):
    for path in ["../escape", "/tmp/escape"]:
        with pytest.raises(ReelError):
            safe_path(tmp_path, path)
    (tmp_path / "link").symlink_to(Path("/tmp"))
    with pytest.raises(ReelError):
        safe_path(tmp_path, "link/file")
    a, b = Store(tmp_path), Store(tmp_path)
    with a.lock(), pytest.raises(ReelError, match="Another coordinator"), b.lock():
        pass
    a.db.close()
    b.db.close()


def test_quota_config_and_no_fake_approval(tmp_path):
    with pytest.raises(ValidationError):
        Config(active_jobs=2)
    with pytest.raises(ValidationError):
        Config(generation_api_usd=1)
    store = Store(tmp_path)
    job = new_fixture(store, Config(work_quota_bytes=1))
    attempt = store.begin(job, "ingest", "key")
    with pytest.raises(ReelError, match="quota"):
        store.save(job, "ingest", attempt, {"x": 1}, [])
    with pytest.raises(ReelError):
        store.set_status(job, "approved")
    store.db.close()


def test_cli_actual_json_and_fixture(tmp_path):
    cmd = [sys.executable, "-m", "math_reels.cli"]
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
    doctor = subprocess.run([*cmd, "doctor", "--json"], capture_output=True, check=True, env=env)
    assert json.loads(doctor.stdout)["capabilities"]["metal"] == "not_tested"
    fixture = subprocess.run([*cmd, "fixture", "--name", "secant-slope", "--state-dir", str(tmp_path)], capture_output=True, env=env)
    assert fixture.returncode == 3, fixture.stderr
    job = json.loads(fixture.stdout)
    show = subprocess.run([*cmd, "jobs", "show", job["job_id"], "--state-dir", str(tmp_path), "--json"], capture_output=True, check=True, env=env)
    assert json.loads(show.stdout)["job"]["mode"] == "fixture"


def test_canonical_key_collision_and_unknown_fields():
    with pytest.raises(ReelError):
        canonical({"é": 1, "e\u0301": 2})
    data = secant_fixture()[0].model_dump(mode="json")
    data["approved"] = True
    with pytest.raises(ValidationError):
        LessonPlan.model_validate(data)
