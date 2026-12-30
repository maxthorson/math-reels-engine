import shutil
import time
from pathlib import Path
from typing import Literal

from .creative import Storyboard
from .errors import ReelError
from .intent import MathIntent
from .io import canonical, digest, file_hash, read_json, safe_path, write_json


def apply_override(store, job_id, path: Path):
    """Record a bounded human edit without resetting attempts, calls or time."""
    from pydantic import Field

    from .contracts import Strict

    class Override(Strict):
        kind: Literal["math_intent", "storyboard", "narration", "publishing_copy"]
        value: dict = Field(max_length=64)

    document = Override.model_validate(read_json(path))
    job = store.job(job_id)
    if job["mode"] != "local_ai" or job["status"] in {"running", "approved", "published", "cancelled"}:
        raise ReelError("override_unavailable", "Only stopped, unapproved local-AI jobs can be repaired; approved ancestors are preserved", 3)
    stage = {"math_intent":"lesson", "storyboard":"storyboard", "narration":"storyboard", "publishing_copy":"review_bundle"}[document.kind]
    used = store.db.execute("SELECT COALESCE(MAX(attempt),0) FROM stage_attempts WHERE job_id=? AND stage=?", (job_id,stage)).fetchone()[0]
    if used >= job["config"]["stage_attempts"] or job["active_ms"] >= job["config"]["reel_wall_s"] * 1000:
        raise ReelError("repair_budget", "This job exhausted its persistent budget; an override cannot reset it. Start an explicit new generation instead.", 5)
    value = document.value
    if document.kind == "math_intent":
        MathIntent.model_validate(value)
    elif document.kind == "storyboard":
        Storyboard.model_validate(value)
    elif document.kind == "narration":
        artifact = store.db.execute("SELECT * FROM artifacts WHERE job_id=? AND stage='storyboard' ORDER BY attempt DESC LIMIT 1",(job_id,)).fetchone()
        if artifact is None or not store.verify(dict(artifact)):
            raise ReelError("override_base_missing", "A hash-verified storyboard is required for a narration edit", 3)
        base = read_json(safe_path(store.root,artifact["path"]))["result"]["storyboard"]
        known = {s["scene_id"] for s in base["scenes"]} | {b["beat_id"] for s in base["scenes"] for b in s.get("beats",[])}
        if not set(value) <= known or not value or any(not isinstance(v,str) or not 1 <= len(v) <= 300 for v in value.values()):
            raise ReelError("override_narration", "Provide known scene IDs mapped to narration text of 1–300 characters", 2)
        for scene in base["scenes"]:
            if scene["scene_id"] in value:
                if scene.get("beats"):
                    raise ReelError("override_narration","Edit connected-story beat IDs such as s3.b2 so the visual actions remain synchronized",2)
                scene["narration"] = value[scene["scene_id"]]
                scene["editorial_item_ids"] = [x for x in scene.get("editorial_item_ids",[]) if not x.startswith("editorial.auto.")]
            for beat in scene.get("beats",[]):
                if beat["beat_id"] in value:
                    beat["text"]=value[beat["beat_id"]]
            if scene.get("beats"):
                scene["narration"]=" ".join(b["text"] for b in scene["beats"])
        Storyboard.model_validate(base)
        value = {"storyboard":base, "changed_scene_ids":list(value)}
    else:
        if set(value) != {"social_caption"} or not isinstance(value["social_caption"],str) or not 1 <= len(value["social_caption"]) <= 1200:
            raise ReelError("override_caption", "Provide only social_caption with 1–1200 characters", 2)
    revision = max([row["revision"] for row in store.overrides(job_id)] or [0]) + 1
    record = {"kind":document.kind,"value":value,"created":time.time(),"source_sha256":file_hash(path),"revision":revision}
    root = store.root/job_id
    output = root/'output'
    if (output/'manifest.json').is_file():
        manifest = read_json(output/'manifest.json')
        names = [*manifest['files'],'manifest.json']
        size = sum(safe_path(output,n).stat().st_size for n in names)
        current = sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and not p.is_symlink())
        if current+size > job['config']['work_quota_bytes']:
            raise ReelError('disk_quota','Preserving the previous output would exceed this job quota',5)
        previous = root/'revisions'/str(revision)/'previous-output'
        previous.mkdir(parents=True,exist_ok=False)
        for name in names:
            shutil.copyfile(safe_path(output,name),safe_path(previous,name))
    write_json(root/'overrides'/f'{revision}.json',record)
    with store.db:
        store.db.execute('INSERT INTO creator_overrides VALUES(?,?,?,?,?)',(job_id,revision,stage,canonical(record).decode(),digest(record)))
        store.event(job_id,'creator_override',{'revision':revision,'stage':stage,'kind':document.kind,'sha256':digest(record)})
    store.invalidate(job_id,stage)
    return {'job_id':job_id,'revision':revision,'invalidated_from':stage,'budgets_reset':False,'previous_output_preserved':(output/'manifest.json').is_file()}
