import json
import time

import pytest
from pydantic import ValidationError

from math_reels.config import Config
from math_reels.errors import ReelError
from math_reels.fixtures import secant_fixture
from math_reels.io import file_hash, write_json
from math_reels.media import spoken_text
from math_reels.review import approve, export_bundle, review_info, verified_bundle
from math_reels.storage import STAGES, Store
from math_reels.supervision import JobGuard


def test_spoken_notation_matches_caption_input():
    assert spoken_text("f'(2) = 2x + x²") == "f prime of 2 equals 2 times x plus x squared"
    assert spoken_text("f(x) = x^3 - 2") == "f of x equals x cubed minus 2"
    assert spoken_text("-3/2") == "minus 3 over 2"


def test_live_guard_limits_and_cancel(tmp_path):
    guard = JobGuard(tmp_path, Config(min_free_bytes=0, work_quota_bytes=5), 0)
    (tmp_path / "large").write_bytes(b"123456")
    with pytest.raises(ReelError, match="quota"):
        guard.check()
    (tmp_path / "cancel.requested").touch()
    with pytest.raises(ReelError, match="Cancellation"):
        guard.check()
    (tmp_path / "cancel.requested").unlink()
    guard.deadline = time.monotonic() - 1
    with pytest.raises(ReelError, match="active-time"):
        guard.check()


def test_exact_review_and_portable_export(tmp_path):
    store = Store(tmp_path / "state")
    job = store.create("local_ai", Config(), {})
    folder = store.root / job / "output"
    folder.mkdir(parents=True)
    (folder / "instagram.mp4").write_bytes(b"test-only-media")
    write_json(folder / "manifest.json", {"math_passed": True, "media_qc_passed": True, "files": {"instagram.mp4": file_hash(folder / "instagram.mp4")}})
    for stage in STAGES:
        attempt = store.begin(job, stage, "test-only")
        store.finish(job, stage, attempt, "succeeded")
    store.set_status(job, "ready_for_review")
    review_file = tmp_path / "review.json"
    info = review_info(store, job, review_file)
    with pytest.raises(ValidationError):
        approve(store, job, review_file)
    exported = export_bundle(store, job, tmp_path / "draft")
    assert exported["status"] == "draft_for_human_review" and not exported["published"]
    assert exported["manifest_sha256"] == file_hash(tmp_path / "draft" / "manifest.json")
    assert exported["manifest_sha256"] == info["target_hash"]
    record = json.loads(review_file.read_text())
    record.update(reviewer="UNIT TEST ONLY", watched_with_sound=True, watched_muted=True, math_correct=True, pronunciation_correct=True, cover_and_caption_checked=True, current_instagram_preview_checked=True, clarity=4, visuals=4, narration_captions=4, atomic_fit=4)
    write_json(review_file, record)
    assert approve(store, job, review_file)["target_hash"] == info["target_hash"]
    (folder / "instagram.mp4").write_bytes(b"changed")
    with pytest.raises(ReelError, match="changed"):
        verified_bundle(store, job)
    assert store.job(job)["status"] == "blocked"
    assert store.db.execute("SELECT valid FROM reviews").fetchone()[0] == 0
    store.db.close()


def test_checkpoint_must_be_new_and_answer_revealed():
    from math_reels.creative import Storyboard
    from math_reels.planning import check_storyboard
    lesson, _ = secant_fixture()
    # Exact fixture calculations; the regression here is an early result leak.
    claimed = lesson.checkpoint.claim_ids[0]
    story = Storyboard(title="Secant", social_caption="Secant slope", next_concept="Tangent", scenes=[
        {"scene_id": "s1", "heading": "Example", "narration": "An example", "visual": "equation", "claim_ids": [claimed]},
        {"scene_id": "s2", "heading": "Try", "narration": "Try it", "visual": "checkpoint", "pause_after_ms": 2000, "editorial_item_ids": [lesson.editorial_review_items[0].id]},
        {"scene_id": "s3", "heading": "Answer", "narration": "Answer", "visual": "equation", "claim_ids": [claimed]},
    ])
    with pytest.raises(ReelError, match="cannot appear before"):
        check_storyboard(story, lesson)


def test_creator_override_preserves_outputs_counts_and_approved_jobs(tmp_path):
    from math_reels.repair import apply_override
    store=Store(tmp_path/'state')
    job=store.create('local_ai',Config(),{})
    for _ in range(3):
        store.reserve_call(job)
    for stage in STAGES:
        attempt=store.begin(job,stage,'original')
        store.save(job,stage,attempt,{'unit_fixture':True},[])
        store.finish(job,stage,attempt,'succeeded')
    store.set_status(job,'ready_for_review')
    output=store.root/job/'output'
    output.mkdir()
    (output/'instagram.mp4').write_bytes(b'UNIT TEST ONLY original')
    original_hash=file_hash(output/'instagram.mp4')
    write_json(output/'manifest.json',{'files':{'instagram.mp4':original_hash}})
    edit=tmp_path/'caption-edit.json'
    write_json(edit,{'kind':'publishing_copy','value':{'social_caption':'A human editorial change'}})
    before=store.job(job)
    result=apply_override(store,job,edit)
    after=store.job(job)
    assert result['invalidated_from']=='review_bundle' and not result['budgets_reset']
    assert before['model_calls']==after['model_calls']==3 and before['active_ms']==after['active_ms']
    assert file_hash(output/'instagram.mp4')==original_hash
    assert file_hash(store.root/job/'revisions/1/previous-output/instagram.mp4')==original_hash
    assert store.inspect(job)['stages'][0]['status']=='succeeded'
    assert store.inspect(job)['stages'][-1]['status']=='invalidated'
    # Unit setup only: actual approval requires the human-review CLI path.
    with store.db:
        store.db.execute("UPDATE jobs SET status='approved' WHERE id=?",(job,))
    with pytest.raises(ReelError,match='approved ancestors'):
        apply_override(store,job,edit)
    with pytest.raises(ReelError,match='preserved'):
        store.begin(job,'review_bundle','new')
    store.db.close()
