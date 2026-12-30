"""Local, hash-bound human review and portable export. No publication API."""

import shutil
import time
import uuid
from typing import Annotated

from pydantic import Field, StringConstraints

from .contracts import Strict
from .errors import ReelError
from .io import file_hash, read_json, safe_path, write_json


class HumanReview(Strict):
    reviewer: Annotated[str, StringConstraints(min_length=1, max_length=120)]
    target_hash: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
    watched_with_sound: bool
    watched_muted: bool
    math_correct: bool
    pronunciation_correct: bool
    cover_and_caption_checked: bool
    current_instagram_preview_checked: bool
    clarity: int = Field(ge=1, le=5)
    visuals: int = Field(ge=1, le=5)
    narration_captions: int = Field(ge=1, le=5)
    atomic_fit: int = Field(ge=1, le=5)
    notes: Annotated[str, StringConstraints(max_length=4000)]


def verified_bundle(store, job_id):
    job = store.job(job_id)
    if job["status"] not in {"ready_for_review", "approved"}:
        raise ReelError("review_unavailable", "This job has not completed the required pipeline", 3)
    folder = safe_path(store.root, f"{job_id}/output")
    manifest = read_json(folder / "manifest.json")
    if not manifest.get("math_passed") or not manifest.get("media_qc_passed"):
        raise ReelError("review_unavailable", "Bundle checks did not pass", 4)
    for name, sha in manifest["files"].items():
        path = safe_path(folder, name)
        if not path.is_file() or file_hash(path) != sha:
            store.invalidate(job_id, "review_bundle")
            raise ReelError("bundle_changed", "A reviewed output changed; regenerate and review the exact bundle", 4)
    return folder, manifest, file_hash(folder / "manifest.json")


def review_info(store, job_id, template=None):
    folder, _, target = verified_bundle(store, job_id)
    if template:
        if template.exists():
            raise ReelError("file_exists", "Review template output already exists", 2)
        write_json(template, {"reviewer": "", "target_hash": target, "watched_with_sound": False, "watched_muted": False, "math_correct": False, "pronunciation_correct": False, "cover_and_caption_checked": False, "current_instagram_preview_checked": False, "clarity": 1, "visuals": 1, "narration_captions": 1, "atomic_fit": 1, "notes": "Complete after inspecting this exact video. Do not ask an AI agent to attest a human review."})
    return {"job_id": job_id, "status": store.job(job_id)["status"], "review": str(folder / "review.html"), "video": str(folder / "instagram.mp4"), "target_hash": target, "human_review_pending": store.job(job_id)["status"] != "approved"}


def approve(store, job_id, path):
    _, _, target = verified_bundle(store, job_id)
    review = HumanReview.model_validate(read_json(path))
    flags = [review.watched_with_sound, review.watched_muted, review.math_correct, review.pronunciation_correct, review.cover_and_caption_checked, review.current_instagram_preview_checked]
    if review.target_hash != target or not all(flags) or min(review.clarity, review.visuals, review.narration_captions, review.atomic_fit) < 4:
        raise ReelError("review_incomplete", "Review must match the exact bundle, pass all checks, and score every category at least 4/5", 4)
    with store.db:
        store.db.execute("INSERT INTO reviews(id,job_id,target_hash,record) VALUES(?,?,?,?)", (uuid.uuid4().hex, job_id, target, review.model_dump_json()))
        store.db.execute("UPDATE jobs SET status='approved',reason=NULL WHERE id=?", (job_id,))
        store.event(job_id, "human_approval", {"target_hash": target, "reviewer": review.reviewer})
    return {"job_id": job_id, "status": "approved", "target_hash": target, "published": False}


def export_bundle(store, job_id, destination):
    folder, manifest, target = verified_bundle(store, job_id)
    if destination.exists():
        raise ReelError("export_exists", "Choose a new export directory; existing exports are preserved", 2)
    approved = store.db.execute("SELECT record FROM reviews WHERE job_id=? AND target_hash=? AND valid=1", (job_id, target)).fetchone()
    # Copy an exact immutable source bundle. Export-only status is kept separate.
    destination.mkdir(parents=True)
    for name in [*manifest["files"], "manifest.json"]:
        shutil.copyfile(safe_path(folder, name), destination / name)
    metadata = {"schema_version": "1.0.0", "job_id": job_id, "target_hash": target, "destination": "instagram", "created": time.time(), "status": "approved_for_manual_upload" if approved else "draft_for_human_review", "published": False}
    if approved:
        import json
        metadata["human_review"] = json.loads(approved["record"])
    write_json(destination / "export-status.json", metadata)
    for name, sha in manifest["files"].items():
        if file_hash(destination / name) != sha:
            raise ReelError("export_copy_mismatch", "Export verification failed", 4)
    return {
        **metadata,
        "output": str(destination.resolve()),
        "manifest_sha256": file_hash(destination / "manifest.json"),
    }
