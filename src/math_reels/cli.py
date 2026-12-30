import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .config import Config
from .contracts import ClaimResult, Curriculum, LessonPlan, ValidationReport
from .doctor import doctor
from .engine import new_fixture, run_foundation
from .errors import ReelError
from .io import read_json, write_json
from .storage import Store
from .validation import validate_lesson


def parser():
    root = argparse.ArgumentParser(description="Local math reel engine")
    sub = root.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor").add_argument("--json", action="store_true")
    schemas = sub.add_parser("schemas").add_subparsers(dest="schema_command", required=True)
    schemas.add_parser("export").add_argument("--output", type=Path, required=True)
    validate = sub.add_parser("validate")
    validate.add_argument("--lesson", type=Path, required=True)
    validate.add_argument("--curriculum", type=Path, required=True)
    fixture = sub.add_parser("fixture")
    fixture.add_argument("--name", choices=["secant-slope"], required=True)
    fixture.add_argument("--state-dir", type=Path, default=Path("state"))
    generate = sub.add_parser("generate")
    source = generate.add_mutually_exclusive_group(required=True)
    source.add_argument("--prompt")
    source.add_argument("--brief", type=Path)
    source.add_argument("--concept")
    generate.add_argument("--state-dir", type=Path, default=Path("state"))
    generate.add_argument("--profile", type=Path)
    isolation = sub.add_parser("isolation").add_subparsers(dest="isolation_command", required=True)
    verify = isolation.add_parser("verify")
    verify.add_argument("--state-dir", type=Path, default=Path("state"))
    verify.add_argument("--output", type=Path)
    jobs = sub.add_parser("jobs").add_subparsers(dest="jobs_command", required=True)
    repair = sub.add_parser("repair")
    repair.add_argument("job_id")
    repair.add_argument("--override", type=Path, required=True)
    repair.add_argument("--state-dir", type=Path, default=Path("state"))
    repair.add_argument("--no-run", action="store_true")
    for name in ["list", "show", "resume", "cancel"]:
        command = jobs.add_parser(name)
        command.add_argument("--state-dir", type=Path, default=Path("state"))
        if name != "list":
            command.add_argument("job_id")
        command.add_argument("--json", action="store_true")
    for name in ["review", "approve", "export"]:
        command = sub.add_parser(name)
        command.add_argument("job_id")
        command.add_argument("--state-dir", type=Path, default=Path("state"))
        if name == "review":
            command.add_argument("--write-template", type=Path)
        elif name == "approve":
            command.add_argument("--review", type=Path, required=True)
        else:
            command.add_argument("--output", type=Path, required=True)
    return root


def dispatch(args):
    if args.command == "isolation":
        from .isolation import NativeIsolation
        result = NativeIsolation(args.state_dir).verify()
        if args.output:
            write_json(args.output, result)
        return result, 0 if result["passed"] else 6
    if args.command == "doctor":
        return doctor(Path.cwd()), 0
    if args.command == "schemas":
        args.output.mkdir(parents=True, exist_ok=True)
        models = [Config, LessonPlan, Curriculum, ClaimResult, ValidationReport]
        from .creative import Storyboard
        from .intent import MathIntent
        from .review import HumanReview
        models += [MathIntent, Storyboard, HumanReview]
        for model in models:
            write_json(args.output / f"{model.__name__}.schema.json", model.model_json_schema())
        return {"schemas": [m.__name__ for m in models], "output": str(args.output)}, 0
    if args.command == "validate":
        lesson = LessonPlan.model_validate(read_json(args.lesson))
        curriculum = Curriculum.model_validate(read_json(args.curriculum))
        report = validate_lesson(lesson, curriculum)
        return report.model_dump(mode="json"), 0 if report.passed else 4
    store = Store(args.state_dir)
    try:
        if args.command == "repair":
            from .repair import apply_override
            from .video_pipeline import run_video
            with store.lock():
                result = apply_override(store, args.job_id, args.override)
            return result if args.no_run else {"repair":result,"generation":run_video(store,args.job_id)}, 0
        if args.command in {"review", "approve", "export"}:
            from .review import approve, export_bundle, review_info
            with store.lock():
                if args.command == "review":
                    return review_info(store, args.job_id, args.write_template), 0
                if args.command == "approve":
                    return approve(store, args.job_id, args.review), 0
                return export_bundle(store, args.job_id, args.output), 0
        if args.command == "generate":
            from .video_pipeline import new_video, run_video
            prompt = args.prompt or (args.brief.read_text() if args.brief else f"Explain the math concept {args.concept}")
            with store.lock():
                job_id = new_video(store, prompt, args.profile)
            print(f"Created video job {job_id}", file=sys.stderr, flush=True)
            return run_video(store, job_id), 0
        if args.command == "fixture":
            with store.lock():
                job_id = new_fixture(store)
            return run_foundation(store, job_id)
        if args.jobs_command == "list":
            return {"jobs": store.list_jobs()}, 0
        if args.jobs_command == "show":
            return store.inspect(args.job_id), 0
        if args.jobs_command == "cancel":
            job = store.job(args.job_id)
            if job["status"] not in {"queued", "running"}:
                raise ReelError("not_active", "This job is not active", 2)
            work = store.root / args.job_id
            work.mkdir(exist_ok=True)
            (work / "cancel.requested").touch()
            if job["status"] == "queued":
                store.set_status(args.job_id, "cancelled", "cancelled_before_start")
            return {"job_id": args.job_id, "cancellation_requested": True, "note": "Running worker groups stop at the next supervisor check"}, 0
        if args.jobs_command == "resume":
            if store.job(args.job_id)["mode"] == "local_ai":
                from .video_pipeline import run_video
                return run_video(store, args.job_id), 0
            return run_foundation(store, args.job_id)
    finally:
        store.db.close()
    raise ReelError("unknown_command", "Unknown command")


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        value, code = dispatch(args)
    except ReelError as exc:
        value, code = {"error": exc.as_dict()}, exc.exit_code
    except ValidationError as exc:
        value, code = {"error": {"code": "schema_validation", "message": str(exc)}}, 2
    except (OSError, ValueError) as exc:
        value, code = {"error": {"code": "input_or_runtime", "message": str(exc)}}, 2
    except KeyboardInterrupt:
        value, code = {"error": {"code": "cancelled", "message": "Generation interrupted; completed checkpoints are preserved"}}, 130
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
