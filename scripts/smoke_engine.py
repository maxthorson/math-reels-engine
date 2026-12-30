"""Small real local engineering smoke set, not a held-out/soak benchmark."""

import argparse
import json
import re
import signal
import subprocess
import time
from pathlib import Path

from math_reels.engine import implementation_hash
from math_reels.io import file_hash, write_json
from math_reels.storage import Store

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    (
        "slope-square",
        "Explain the derivative as tangent slope for f(x)=x squared. Use x=3 as the worked example, distinguish height 9 from slope 6, and give one new checkpoint at another x. Use a nonnegative x range for the graph.",
        "ready_for_review",
    ),
    (
        "secant-square",
        "Explain the secant slope of f(x)=x squared from x=1 to x=3. Show the rise 8, run 2 and slope 4, then a fresh tiny checkpoint using different endpoints. One atomic lesson, not a whole calculus course.",
        "ready_for_review",
    ),
    (
        "derivative-definition",
        "Explain the derivative definition from first principles for the specific polynomial f(x)=x squared at x=1. Show the nonzero-increment quotient, keep h not equal to zero during cancellation, and then take the polynomial extension limit as h approaches zero. Give a fresh numerical checkpoint at another point.",
        "ready_for_review",
    ),
    (
        "power-cube",
        "Explain the power rule on f(x)=x cubed. Work out the derivative and its value at x=2, then give a fresh numeric checkpoint at a different x. Keep it to one short visual lesson.",
        "ready_for_review",
    ),
    (
        "polynomial-limit",
        "Explain the limit of f(x)=x squared plus one as x approaches 2, using polynomial continuity and the value 5. Include a fresh tiny polynomial limit checkpoint at a different approach value.",
        "ready_for_review",
    ),
    (
        "unsupported-trig",
        "Explain why the derivative of sine is cosine, with a trigonometric unit-circle animation.",
        "blocked",
    ),
    (
        "unsupported-definition",
        "Derive the full symbolic difference quotient definition of the derivative for a general function, showing symbolic division by h and a proof of the limit.",
        "blocked",
    ),
]


def audit_known_brief(name, store, job_id):
    # Independent, explicit square/cube gold values, not a generator answer key.
    from fractions import Fraction

    import sympy as sp

    from math_reels.contracts import Curriculum, LessonPlan
    from math_reels.symbolic import expression

    folder = store.root / job_id / "output"
    lesson = LessonPlan.model_validate(json.loads((folder / "lesson.json").read_text()))
    curriculum = Curriculum.model_validate(json.loads((folder / "curriculum.json").read_text()))
    row = next(
        a
        for a in reversed(store.inspect(job_id)["artifacts"])
        if a["stage"] == "lesson" and a["valid"]
    )
    planned = json.loads((store.root / row["path"]).read_text())["result"]
    intent = planned["intent"]
    x = sp.Symbol("x", real=True)
    expected = {
        "slope-square": ("derivative", x**2, [3], "worked.slope.value", 6),
        "secant-square": ("secant", x**2, [1, 3], "worked.slope", 4),
        "power-cube": ("derivative", x**3, [2], "worked.slope.value", 12),
        "polynomial-limit": ("polynomial_limit", x**2 + 1, [2], "worked.limit", 5),
        "derivative-definition": ("difference_quotient", x**2, [1], "worked.limit", 2),
    }[name]
    cp = intent["checkpoint_inputs"]
    answer = {
        "slope-square": lambda: 2 * cp[0],
        "secant-square": lambda: cp[0] + cp[1],
        "power-cube": lambda: 3 * cp[0] ** 2,
        "polynomial-limit": lambda: cp[0] ** 2 + 1,
        "derivative-definition": lambda: 2 * cp[0],
    }[name]()
    checks = {
        "mode_matches_brief": intent["mode"] == expected[0],
        "function_matches_brief": sp.expand(expression(lesson.expression_table["fx"]) - expected[1])
        == 0,
        "worked_inputs_match_brief": intent["worked_inputs"] == expected[2],
        "worked_answer_matches_gold": expression(lesson.expression_table[expected[3]])
        == expected[4],
        "checkpoint_matches_independent_gold": Fraction(lesson.checkpoint.answer) == answer,
        "checkpoint_is_fresh": set(cp) != set(intent["worked_inputs"]),
        "prerequisites_exported": bool(lesson.assumed_prerequisites)
        and {r.id for r in lesson.assumed_prerequisites} <= {c.id for c in curriculum.concepts},
        "skip_not_mastery": lesson.extensions["future_app"]["watch_or_skip_implies_mastery"]
        is False,
    }
    if name == "derivative-definition":
        checks["quotient_matches_gold"] = (
            sp.expand(
                expression(lesson.expression_table["worked.quotient"])
                - (sp.Symbol("h", real=True) + 2)
            )
            == 0
        )
        checks["zero_stays_excluded"] = (
            len(lesson.domains["nonzero_h"].excluded) == 1
            and expression(lesson.domains["nonzero_h"].excluded[0]) == 0
        )
    return {key: bool(value) for key, value in checks.items()}


def created_job(stderr):
    for line in stderr.splitlines():
        match = re.fullmatch(r"Created video job ([a-f0-9]{32})", line)
        if match:
            return match[1]
    return None


def run_case(command, run, name, state, stop_requested):
    """Stop scheduling first, then ask the current engine job to cancel.

    Live log files expose the controller's job ID while its worker is running.
    A signal does not kill only the driver and leave its native child behind.
    """
    stdout, stderr = run / (name + ".stdout.json"), run / (name + ".stderr.txt")
    with stdout.open("w") as output, stderr.open("w") as error:
        process = subprocess.Popen(
            command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=output, stderr=error
        )
        while process.poll() is None:
            if stop_requested():
                with stderr.open() as log:
                    job_id = created_job(log.read(4096))
                if job_id:
                    job_root = state / job_id
                    job_root.mkdir(exist_ok=True)
                    (job_root / "cancel.requested").touch()
            try:
                process.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                pass
    return subprocess.CompletedProcess(
        command, process.returncode, stdout.read_text(), stderr.read_text()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--case", action="append", choices=[c[0] for c in CASES])
    parser.add_argument("--state-dir", type=Path, default=ROOT / "state")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    state = args.state_dir.resolve()
    cases = [c for c in CASES if not args.case or c[0] in args.case]
    run = (
        args.output or ROOT / "evaluation/runs" / ("engine-smoke-" + str(time.time_ns()))
    ).resolve()
    run.mkdir(parents=True, exist_ok=False)
    stop = {"signal": None}

    def request_stop(signum, _frame):
        stop["signal"] = signum

    prior = {sig: signal.signal(sig, request_stop) for sig in [signal.SIGINT, signal.SIGTERM]}

    def stop_requested():
        return stop["signal"] is not None or (run / "stop.requested").exists()

    def identity():
        files = [
            Path(__file__),
            ROOT / "workers/text/generate.py",
            ROOT / "workers/audio/synthesize.py",
            ROOT / "uv.lock",
            ROOT / "workers/text/uv.lock",
            ROOT / "workers/audio/uv.lock",
            ROOT / "config/curriculum-support.json",
        ]
        if args.profile:
            files.append(args.profile.resolve())
        else:
            files.extend(sorted((ROOT / "config/profiles").glob("*.json")))
        return {
            "core": implementation_hash(),
            "files": {
                str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p): file_hash(p)
                for p in files
            },
        }

    initial = identity()
    report = {
        "kind": "development_smoke_not_selection_or_soak",
        "implementation_hash": implementation_hash(),
        "run_identity": initial,
        "planned_cases": len(cases),
        "cases": [],
        "human_approvals": 0,
        "published": 0,
        "profile_argument": str(args.profile.resolve()) if args.profile else None,
        "state_directory": str(state),
        "source_hash": implementation_hash(),
        "interrupted": False,
    }
    try:
        for name, prompt, expected in cases:
            if stop_requested():
                report["interrupted"] = True
                break
            print("START " + name, flush=True)
            start = time.monotonic()
            command = [
                str(ROOT / "run.sh"),
                "generate",
                "--prompt",
                prompt,
                "--state-dir",
                str(state),
            ]
            if args.profile:
                command += ["--profile", str(args.profile.resolve())]
            result = run_case(command, run, name, state, stop_requested)
            job_id = created_job(result.stderr)
            store = Store(state)
            try:
                job = store.job(job_id) if job_id else None
                entry = {
                    "case": name,
                    "prompt": prompt,
                    "expected": expected,
                    "job_id": job_id,
                    "returncode": result.returncode,
                    "elapsed_s": time.monotonic() - start,
                    "status": job["status"] if job else "setup_failed",
                    "reason": job["reason"] if job else result.stdout[-1500:],
                }
                if job:
                    entry["model_calls"] = job["model_calls"]
                    entry["attempts"] = [
                        {k: s[k] for k in ["stage", "attempt", "status", "elapsed_ms", "error"]}
                        for s in store.inspect(job_id)["stages"]
                    ]
                    if job["status"] == "ready_for_review":
                        manifest = json.loads(
                            (store.root / job_id / "output/manifest.json").read_text()
                        )
                        entry.update(
                            duration_s=manifest["duration_s"],
                            observed_peak_group_rss_bytes=manifest["observed_peak_group_rss_bytes"],
                        )
                        try:
                            entry["independent_gold_checks"] = audit_known_brief(
                                name, store, job_id
                            )
                        except (KeyError, ValueError, StopIteration) as exc:
                            entry["independent_gold_checks"] = {"audit_completed": False}
                            entry["independent_audit_error"] = (
                                type(exc).__name__ + ": " + str(exc)[:500]
                            )
                        if not all(entry["independent_gold_checks"].values()):
                            store.set_status(job_id, "blocked", "independent_brief_mismatch")
                        entry["status_after_independent_audit"] = store.job(job_id)["status"]
            finally:
                store.db.close()
            entry["source_hash"] = implementation_hash()
            entry["run_identity_unchanged"] = identity() == initial
            entry["interrupted"] = stop_requested()
            entry["expected_behavior_passed"] = (
                entry["status"] == expected
                and result.returncode == (3 if expected == "blocked" else 0)
                and (expected != "blocked" or entry["reason"] == "unsupported_topic")
                and all(entry.get("independent_gold_checks", {}).values())
                and entry["run_identity_unchanged"]
                and not entry["interrupted"]
            )
            report["cases"].append(entry)
            write_json(run / "report.json", report)
            print(
                json.dumps(
                    {
                        k: entry[k]
                        for k in [
                            "case",
                            "job_id",
                            "status",
                            "elapsed_s",
                            "expected_behavior_passed",
                        ]
                    }
                ),
                flush=True,
            )
            if stop_requested() or not entry["run_identity_unchanged"]:
                report["interrupted"] = True
                break
        report["source_unchanged"] = identity() == initial
        report["stop_signal"] = stop["signal"]
        report["completed_cases"] = len(report["cases"])
        report["passed"] = (
            not report["interrupted"]
            and report["completed_cases"] == len(cases)
            and report["source_unchanged"]
            and all(x["expected_behavior_passed"] for x in report["cases"])
        )
        write_json(run / "report.json", report)
        print("REPORT " + str(run / "report.json"), flush=True)
        return (
            (128 + (stop["signal"] or signal.SIGINT))
            if report["interrupted"]
            else 0
            if report["passed"]
            else 1
        )
    finally:
        for sig, handler in prior.items():
            signal.signal(sig, handler)


if __name__ == "__main__":
    raise SystemExit(main())
