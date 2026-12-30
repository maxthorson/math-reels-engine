from pathlib import Path

from .config import Config
from .contracts import Curriculum, LessonPlan
from .errors import ReelError
from .fixtures import secant_fixture
from .io import digest, file_hash, read_json
from .storage import Store
from .validation import validate_lesson


def implementation_hash():
    return digest({p.name: file_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))})


def new_fixture(store: Store, config=None):
    lesson, curriculum = secant_fixture()
    return store.create("fixture", config or Config(), {"lesson": lesson.model_dump(mode="json"), "curriculum": curriculum.model_dump(mode="json"), "backend": "checked_in_fixture"})


def run_foundation(store: Store, job_id):
    with store.lock():
        store.reconcile(job_id)
        job = store.job(job_id)
        config = Config.model_validate(job["config"])
        lesson = LessonPlan.model_validate(job["payload"]["lesson"])
        curriculum = Curriculum.model_validate(job["payload"]["curriculum"])
        parents = []
        reused = []
        report = None
        outputs = {}
        for stage in ["ingest", "context", "lesson", "validate"]:
            inputs = {"lesson": digest(lesson), "curriculum": digest(curriculum), "parents": parents, "stage": stage, "implementation": implementation_hash(), "schema_version": "1.0.0"}
            if stage == "validate":
                inputs["symbolic_check_s"] = config.symbolic_check_s
            key = digest(inputs)
            cached = store.cached(job_id, stage, key)
            if cached:
                artifact = cached
                value = read_json(store.root / artifact["path"])
                reused.append(stage)
            else:
                attempt = store.begin(job_id, stage, key)
                try:
                    if stage == "ingest":
                        value = {"mode": "fixture", "concept": lesson.concept_ref.model_dump(), "input_hash": digest(lesson)}
                    elif stage == "context":
                        value = curriculum.model_dump(mode="json")
                    elif stage == "lesson":
                        value = lesson.model_dump(mode="json")
                    else:
                        value = validate_lesson(lesson, curriculum, config.symbolic_check_s).model_dump(mode="json")
                    artifact = store.save(job_id, stage, attempt, value, parents)
                    store.finish(job_id, stage, attempt, "succeeded")
                except Exception as exc:
                    store.finish(job_id, stage, attempt, "failed", str(exc)[:1000])
                    store.set_status(job_id, "failed", getattr(exc, "code", "runtime_failure"))
                    raise
            outputs[stage] = artifact
            parents = [artifact["sha256"]]
            if stage == "validate":
                report = value
        if not report["passed"]:
            store.set_status(job_id, "failed", "math_validation_failed")
            code = 4
        else:
            store.set_status(job_id, "blocked", "media_not_implemented")
            code = 3
        return {"job_id": job_id, "status": store.job(job_id)["status"], "reason": store.job(job_id)["reason"], "mode": "fixture", "reused_stages": reused, "artifacts": outputs, "validation_scope": "structural_and_supported_math", "math_passed": report["passed"], "limitations": ["No speech, render, actual local AI, or isolation performed"]}, code


def require_capability(name):
    raise ReelError("capability_not_implemented", f"{name} is not implemented", 3)
