import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from .contracts import ClaimResult, Curriculum, LessonPlan, Ref, ValidationReport
from .io import canonical, parse_json


def check_claim(
    lesson: LessonPlan, claim, timeout_s=10.0, calculus=False, isolation=None, workspace=None
):
    started = time.monotonic()
    request = {
        "lesson": lesson.model_dump(mode="json"),
        "claim_id": claim.claim_id,
        "calculus": calculus,
    }
    if isolation is not None:
        from .errors import ReelError

        try:
            execution = isolation.run(
                [sys.executable, "-m", "math_reels.math_worker"],
                workspace / claim.claim_id,
                timeout=timeout_s,
                stdin=canonical(request),
            )
            result = (
                parse_json(execution["stdout"])
                if execution["returncode"] == 0
                else {
                    "verdict": "error",
                    "method": "isolated_worker",
                    "domain_checked": False,
                    "evidence": execution["stderr"][-1000:],
                }
            )
        except ReelError as exc:
            if exc.code != "worker_timeout":
                raise
            result = {
                "verdict": "unknown",
                "method": "timeout",
                "domain_checked": False,
                "evidence": "Isolated symbolic worker deadline exceeded",
            }
        return ClaimResult(
            claim_id=claim.claim_id, elapsed_ms=(time.monotonic() - started) * 1000, **result
        )
    process = subprocess.Popen(
        [sys.executable, "-m", "math_reels.math_worker"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        env={
            **{k: v for k, v in os.environ.items() if k in {"PATH", "VIRTUAL_ENV", "LANG"}},
            "PYTHONPATH": str(Path(__file__).resolve().parent.parent),
        },
    )
    try:
        stdout, stderr = process.communicate(canonical(request), timeout=timeout_s)
        if process.returncode != 0:
            result = {
                "verdict": "error",
                "method": "worker",
                "domain_checked": False,
                "evidence": stderr.decode(errors="replace")[-1000:],
            }
        else:
            result = parse_json(stdout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        result = {
            "verdict": "unknown",
            "method": "timeout",
            "domain_checked": False,
            "evidence": "Symbolic deadline exceeded; worker terminated",
        }
    except BaseException:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
        raise
    return ClaimResult(
        claim_id=claim.claim_id, elapsed_ms=(time.monotonic() - started) * 1000, **result
    )


def validate_lesson(
    lesson: LessonPlan,
    curriculum: Curriculum,
    timeout_s=10.0,
    calculus=False,
    isolation=None,
    workspace=None,
):
    errors = []
    refs = {c.id: c.revision for c in curriculum.concepts}
    for ref in [lesson.concept_ref, *lesson.assumed_prerequisites, *lesson.next_refs]:
        if refs.get(ref.id) != ref.revision:
            errors.append(f"Concept reference missing or stale: {ref.id}@{ref.revision}")
    required = {
        e.from_id
        for e in curriculum.edges
        if e.relation == "prerequisite" and e.to_id == lesson.concept_ref.id
    }
    if not required <= {r.id for r in lesson.assumed_prerequisites}:
        errors.append("Lesson omits a declared prerequisite")
    results = []
    deadline = time.monotonic() + 120
    if not errors:
        for claim in lesson.claims:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                errors.append("Validation stage deadline exhausted")
                break
            results.append(
                check_claim(
                    lesson, claim, min(timeout_s, remaining), calculus, isolation, workspace
                )
            )
    errors += [f"{r.claim_id}: {r.verdict}" for r in results if r.verdict != "verified"]
    return ValidationReport(
        id=f"validation.{lesson.id}",
        lesson_ref=Ref(id=lesson.id, revision=lesson.revision),
        passed=not errors,
        claim_results=results,
        errors=errors,
        warnings=[
            "Natural-language semantics and final visuals require human review; this report is not media QC"
        ],
    )


def stage_report(report, work, expected_ids):
    """Never cache a failed proof as a successful validation checkpoint."""
    from .errors import ReelError
    from .io import write_json

    value = report.model_dump(mode="json")
    write_json(work / "validation-report.json", value)
    ids = [r.claim_id for r in report.claim_results]
    complete = set(ids) == set(expected_ids) and len(ids) == len(expected_ids)
    if (
        report.passed
        and not report.errors
        and complete
        and all(r.verdict == "verified" for r in report.claim_results)
    ):
        return value
    failed = [r for r in report.claim_results if r.verdict != "verified"]
    retryable = (
        complete
        and bool(failed)
        and all(r.verdict == "unknown" and r.method == "timeout" for r in failed)
    )
    code = "math_validation_unknown" if retryable else "math_validation_failed"
    raise ReelError(
        code,
        str(
            {
                "errors": report.errors,
                "complete": complete,
                "failed": [
                    {k: getattr(r, k) for k in ["claim_id", "verdict", "method", "evidence"]}
                    for r in failed
                ],
            }
        ),
        4,
    )
