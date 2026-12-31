import html
import json
import shutil
import sys
from pathlib import Path

from pydantic import ValidationError

from .config import Config
from .contracts import Concept, ConceptEdge, Curriculum
from .creative import TOPIC_SYSTEM, MathDraft, Storyboard, TopicDecision
from .engine import implementation_hash
from .errors import ReelError
from .intent import INTENT_SYSTEM, MathIntent, compile_intent
from .io import digest, file_hash, read_json, write_json
from .isolation import NativeIsolation
from .local_models import llm_request, load_profile, speech_request, speech_worker, verify_profile
from .planning import (
    bind_storyboard,
    check_checkpoint,
    check_storyboard,
    make_lesson,
    next_concept_id,
)
from .supervision import JobGuard
from .validation import stage_report, validate_lesson


def curriculum_for(draft, storyboard=None):
    concepts = [
        Concept(
            id=draft.concept_id,
            title=draft.title,
            domain="math",
            objective=draft.objective,
            misconceptions=draft.misconceptions,
            support_status=["planned"],
        )
    ]
    edges = []
    for title in dict.fromkeys(draft.prerequisite_titles):
        prerequisite_id = next_concept_id(title)
        concepts.append(
            Concept(
                id=prerequisite_id,
                title=title,
                domain="math",
                objective=f"Proposed prerequisite: {title}",
                support_status=["planned"],
            )
        )
        edges.append(
            ConceptEdge(
                from_id=prerequisite_id,
                to_id=draft.concept_id,
                relation="prerequisite",
                rationale="Engine-proposed prerequisite for this mathematical mode; curriculum review pending",
                review_status="proposed",
            )
        )
    if storyboard:
        next_id = next_concept_id(storyboard.next_concept)
        if next_id not in {c.id for c in concepts}:
            concepts.append(
                Concept(
                    id=next_id,
                    title=storyboard.next_concept,
                    domain="math",
                    objective=f"Proposed next concept: {storyboard.next_concept}",
                    support_status=["planned"],
                )
            )
        edges.append(
            ConceptEdge(
                from_id=draft.concept_id,
                to_id=next_id,
                relation="next",
                rationale="AI-proposed learning sequence; metadata and prerequisite review pending",
                review_status="proposed",
            )
        )
    return Curriculum(id="curriculum.generated", concepts=concepts, edges=edges)


def _files_in(value, root):
    found = {}

    def visit(item):
        if isinstance(item, dict):
            for v in item.values():
                visit(v)
        elif isinstance(item, list):
            for v in item:
                visit(v)
        elif isinstance(item, str) and item.startswith(str(root)):
            p = Path(item)
            if p.is_file():
                found[str(p)] = file_hash(p)

    visit(value)
    return found


def new_video(store, prompt, profile_path=None):
    if not 1 <= len(prompt) <= 4000:
        raise ReelError("brief_length", "Provide a math prompt of 1–4000 characters")
    profile = load_profile(profile_path)
    if shutil.disk_usage(store.root).free < Config().min_free_bytes:
        raise ReelError("disk_space", "Free space below the configured reserve", 5)
    return store.create(
        "local_ai", Config(), {"prompt": prompt, "profile": profile, "backend": "mlx-lm"}
    )


class VideoRunner:
    def __init__(self, store, job_id):
        self.store, self.job_id = store, job_id
        self.job = store.job(job_id)
        self.root = store.root / job_id
        self.root.mkdir(exist_ok=True)
        self.profile = self.job["payload"]["profile"]
        self.config = Config.model_validate(self.job["config"])
        self.isolation = NativeIsolation(store.root)
        self.guard = JobGuard(self.root, self.config, self.job["active_ms"])
        self.isolation.guard = self.guard
        self.outputs = {}
        self.parents = []
        self.reused = []
        self.code_hash = implementation_hash()
        self.override_rows = self.store.overrides(self.job_id)

    def stage(self, name, fn):
        self.guard.check()
        print(f"[{self.job_id[:8]}] {name}", file=sys.stderr, flush=True)
        sources = {
            "ingest": ["config.py"],
            "context": ["config.py", "creative.py", "local_models.py"],
            "lesson": [
                "creative.py",
                "contracts.py",
                "planning.py",
                "local_models.py",
                "intent.py",
                "math_worker.py",
                "validation.py",
                "teaching.py",
                "request_math.py",
                "power_rule.py",
            ],
            "storyboard": [
                "creative.py",
                "contracts.py",
                "planning.py",
                "narrative.py",
                "paragraph_story.py",
                "beginner_story.py",
                "beginner_author.py",
                "story_facts.py",
                "narrative_timing.py",
                "prose_edits.py",
                "teaching.py",
                "narrative_language.py",
                "visual_math.py",
                "quotient_steps.py",
                "power_rule.py",
            ],
            "validate": [
                "contracts.py",
                "validation.py",
                "math_worker.py",
                "visual_math.py",
                "quotient_steps.py",
                "power_rule.py",
            ],
            "speech": ["media.py", "local_models.py", "narrative_timing.py", "word_alignment.py"],
            "timing": ["media.py", "narrative_timing.py"],
            "compile": ["planning.py", "symbolic.py", "visual_math.py", "quotient_steps.py", "narrative.py", "narrative_language.py", "power_rule.py"],
            "preview": [
                "render_worker.py",
                "symbolic.py",
                "media.py",
                "isolation.py",
                "flow_render.py",
                "beginner_render.py",
                "beginner_story.py",
                "layout_checks.py",
                "power_rule.py",
                "power_render.py",
            ],
            "final_render": [
                "render_worker.py",
                "symbolic.py",
                "media.py",
                "isolation.py",
                "flow_render.py",
                "beginner_render.py",
                "beginner_story.py",
                "layout_checks.py",
                "power_rule.py",
                "power_render.py",
            ],
            "assemble": ["media.py", "isolation.py"],
            "qc": ["media.py", "isolation.py"],
            "review_bundle": ["video_pipeline.py", "media.py", "provenance.py", "review_assets.py"],
        }[name]
        worker_files = {
            "lesson": "text/generate.py",
            "context": "text/generate.py",
            "storyboard": "text/generate.py",
            "speech": f"{speech_worker(self.profile)}/synthesize.py",
        }
        from .local_models import ROOT

        relevant = {p: file_hash(Path(__file__).parent / p) for p in sources}
        if name in worker_files:
            relevant[worker_files[name]] = file_hash(ROOT / "workers" / worker_files[name])
        relevant["video_pipeline.py"] = file_hash(Path(__file__))
        stage_hash = digest(relevant)
        override = self.store.latest_override(self.job_id, name)
        key = digest(
            {
                "stage": name,
                "parents": self.parents,
                "job_input": digest(self.job["payload"]),
                "implementation": stage_hash,
                "config": self.job["config"],
                "override": override["sha256"] if override else None,
            }
        )
        cached = self.store.cached(self.job_id, name, key)
        if cached:
            envelope = read_json(self.store.root / cached["path"])
            value = envelope["result"]
            if all(
                Path(p).is_file() and file_hash(Path(p)) == sha
                for p, sha in envelope.get("file_hashes", {}).items()
            ):
                self.parents = [cached["sha256"]]
                self.outputs[name] = value
                self.reused.append(name)
                return value
            self.store.invalidate(self.job_id, name)
        feedback = []
        previous = None
        while True:
            attempt = self.store.begin(self.job_id, name, key)
            work = self.root / name / str(attempt)
            work.mkdir(parents=True, exist_ok=True)
            try:
                value = fn(work, feedback, previous)
                self.guard.check()
                previous = value
                envelope = {"result": value, "file_hashes": _files_in(value, self.root)}
                artifact = self.store.save(self.job_id, name, attempt, envelope, self.parents)
                self.store.finish(self.job_id, name, attempt, "succeeded")
                self.parents = [artifact["sha256"]]
                self.outputs[name] = value
                return value
            except (ReelError, ValidationError, ValueError) as exc:
                self.store.finish(self.job_id, name, attempt, "failed", str(exc)[-3000:])
                write_json(
                    work / "failure.json",
                    {"error": str(exc), "code": getattr(exc, "code", "validation")},
                )
                feedback.append(str(exc)[-3000:])
                # Only bounded AI content stages can repair their own outputs.
                if (
                    not (
                        name in {"lesson", "storyboard"}
                        or (
                            name == "validate"
                            and getattr(exc, "code", None) == "math_validation_unknown"
                        )
                    )
                    or attempt >= self.config.stage_attempts
                    or getattr(exc, "exit_code", 4) not in {2, 4}
                ):
                    self.store.set_status(
                        self.job_id,
                        "cancelled" if getattr(exc, "code", None) == "cancelled" else "failed",
                        getattr(exc, "code", "validation_failed"),
                    )
                    raise
            except BaseException as exc:
                self.store.finish(self.job_id, name, attempt, "failed", type(exc).__name__)
                self.store.set_status(
                    self.job_id,
                    "cancelled" if isinstance(exc, KeyboardInterrupt) else "failed",
                    type(exc).__name__,
                )
                raise

    def ask(self, system, user, work, schema):
        self.store.reserve_call(self.job_id)
        return llm_request(
            self.profile,
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            work,
            self.isolation,
            schema=schema,
        )

    def run(self):
        from . import media

        verify_profile(self.profile)
        if not self.isolation.available():
            self.store.set_status(self.job_id, "blocked", "isolation_unverified")
            raise ReelError(
                "isolation_unverified",
                "Run reels isolation verify on this host before generating",
                3,
            )
        self.store.reconcile(self.job_id)
        prompt = self.job["payload"]["prompt"]
        self.stage(
            "ingest",
            lambda *_: {
                "prompt": prompt,
                "mode": "local_ai",
                "profile": {
                    k: self.profile[k]
                    for k in [
                        "model_repo",
                        "model_revision",
                        "audio_repo",
                        "audio_revision",
                        "voice",
                    ]
                },
            },
        )

        def context(work, *_):
            data, stats = self.ask(TOPIC_SYSTEM, prompt, work, TopicDecision.model_json_schema())
            decision = TopicDecision.model_validate(data)
            return {
                **decision.model_dump(),
                "stats": stats,
                "curriculum_status": "new concept metadata requires human review",
            }

        topic = self.stage("context", context)
        if not topic["supported"]:
            self.store.set_status(self.job_id, "blocked", "unsupported_topic")
            raise ReelError("unsupported_topic", topic["reason"], 3)
        last_plan = {}
        from .request_math import check_intent, constraints

        required_math = constraints(prompt)

        def plan(work, feedback, previous):
            user = prompt + "\nAtomic scope proposal (do not treat unrequested algebra details here as user requirements): " + topic["atomic_brief"]
            if required_math:
                user += "\nTrusted constraints extracted from the original request (take precedence over the atomic proposal): " + json.dumps(required_math)
            if feedback:
                user += (
                    "\nRepair the previous JSON. Errors: "
                    + json.dumps(feedback)
                    + "\nPrevious: "
                    + json.dumps(last_plan)
                )
            override = self.store.latest_override(self.job_id, "lesson")
            if override:
                data, stats = (
                    override["record"]["value"],
                    {"backend": "human_override", "revision": override["revision"]},
                )
            else:
                schema = MathIntent.model_json_schema()
                schema["required"].append("algebra_role")
                schema["properties"]["algebra_role"].pop("default", None)
                schema["$defs"]["Symbol"]["properties"]["name"]["const"] = "x"
                data, stats = self.ask(INTENT_SYSTEM, user, work, schema)
            last_plan.clear()
            last_plan.update(data)
            intent = MathIntent.model_validate(data)
            if not override:
                check_intent(intent, required_math)
            from .request_math import requested_derivative_focus, requested_explanation_style

            draft = compile_intent(
                intent,
                explanation_style=requested_explanation_style(prompt),
                derivative_focus=requested_derivative_focus(prompt),
            )
            lesson = make_lesson(draft)
            check_checkpoint(lesson)
            report = validate_lesson(
                lesson,
                curriculum_for(draft),
                calculus=True,
                isolation=self.isolation,
                workspace=work / "math-checks",
            )
            if not report.passed:
                failed = [
                    {"claim_id": r.claim_id, "verdict": r.verdict, "evidence": r.evidence}
                    for r in report.claim_results
                    if r.verdict != "verified"
                ]
                raise ReelError(
                    "math_validation",
                    json.dumps({"errors": report.errors, "failed_claims": failed}),
                    4,
                )
            return {
                "intent": data,
                "draft": draft.model_dump(mode="json"),
                "stats": stats,
                "early_validation": report.model_dump(mode="json"),
            }

        planned = self.stage("lesson", plan)
        draft = MathDraft.model_validate(planned["draft"])
        writing_state = {}

        def story(work, feedback, previous):
            from .paragraph_story import author
            from .visual_math import augment

            override = self.store.latest_override(self.job_id, "storyboard")
            if override:
                value = override["record"]["value"]
                data = value["storyboard"] if override["record"]["kind"] == "narration" else value
                storyboard = Storyboard.model_validate(data)
                stats = {"backend": "human_override", "revision": override["revision"]}
            else:

                def ask(system, user, where, schema):
                    return self.ask(system, json.dumps(user), where, schema)

                storyboard, stats = author(ask, make_lesson(draft), work, feedback, writing_state)
            bind_storyboard(storyboard, augment(make_lesson(draft)))
            lesson = augment(make_lesson(draft, storyboard))
            check_storyboard(storyboard, lesson)
            return {"storyboard": storyboard.model_dump(mode="json"), "stats": stats}

        storyboard = Storyboard.model_validate(self.stage("storyboard", story)["storyboard"])
        lesson = make_lesson(draft, storyboard)
        from .visual_math import augment

        lesson = augment(lesson)
        lesson.revision = 1 + max(
            [r["revision"] for r in self.override_rows if r["stage"] in {"lesson", "storyboard"}]
            or [0]
        )

        def validate_final(work, *_):
            result = validate_lesson(
                lesson,
                curriculum_for(draft, storyboard),
                calculus=True,
                isolation=self.isolation,
                workspace=work / "math-checks",
            )
            return stage_report(result, work, {c.claim_id for c in lesson.claims})

        report = self.stage("validate", validate_final)

        def speech(work, *_):
            self.store.reserve_call(self.job_id)
            segments = media.speech_segments(storyboard, work, lesson)
            return {
                "requested": segments,
                "speech": speech_request(
                    self.profile,
                    segments,
                    work,
                    self.isolation,
                    reserve=lambda: self.store.reserve_call(self.job_id),
                ),
            }

        audio = self.stage("speech", speech)
        timeline = self.stage(
            "timing",
            lambda work, *_: media.resolve_timeline(
                storyboard, audio["requested"], audio["speech"], work
            ),
        )
        self.stage(
            "compile",
            lambda *_: {
                "passed": check_storyboard(storyboard, lesson),
                "compiler": "trusted-manim-templates",
                "lesson": lesson.model_dump(mode="json"),
                "storyboard": storyboard.model_dump(mode="json"),
            },
        )
        self.stage(
            "preview",
            lambda work, *_: media.render(
                lesson, storyboard, timeline, work, self.isolation, preview=True
            ),
        )
        rendered = self.stage(
            "final_render",
            lambda work, *_: media.render(lesson, storyboard, timeline, work, self.isolation),
        )
        assembled = self.stage(
            "assemble",
            lambda work, *_: media.assemble(rendered["video"], timeline, work, self.isolation),
        )
        quality = self.stage(
            "qc", lambda work, *_: media.qc(assembled["instagram"], timeline, work, self.isolation)
        )
        if not quality["passed"]:
            self.store.set_status(self.job_id, "failed", "media_qc_failed")
            raise ReelError("media_qc_failed", json.dumps(quality["checks"]), 4)

        def bundle(work, *_):
            from .provenance import capture, describe_visuals

            folder = self.root / "output"
            folder.mkdir(exist_ok=True)
            override = self.store.latest_override(self.job_id, "review_bundle")
            bundle_story = (
                storyboard.model_copy(update=override["record"]["value"])
                if override
                else storyboard
            )
            for key, name in [
                ("instagram", "instagram.mp4"),
                ("clean_master", "clean-master.mp4"),
                ("cover", "cover.png"),
                ("normalized_audio", "narration.wav"),
            ]:
                shutil.copyfile(assembled[key], folder / name)
            media.title_cover(folder / "cover.png", storyboard.title)
            media.sidecars(timeline, bundle_story, folder)
            from .review_assets import contact_sheet

            contact_sheet(
                assembled["instagram"], timeline, work / "contact-frames", self.isolation, folder
            )
            portable_timeline = {**timeline, "narration": "narration.wav"}
            portable_qc = json.loads(json.dumps(quality))
            portable_qc["probe"]["format"]["filename"] = "instagram.mp4"
            provenance = capture(self.profile)
            provenance["creator_overrides"] = self.override_rows
            provenance["snapshot_phase"] = "before_review_bundle_commit"
            from .local_models import ROOT

            shutil.copyfile(ROOT / "config/curriculum-support.json", folder / "support-matrix.json")
            provenance["stage_attempts"] = [
                {k: row[k] for k in ["stage", "attempt", "status", "cache_key", "elapsed_ms"]}
                for row in self.store.inspect(self.job_id)["stages"]
            ]
            observations = [
                read_json(p).get("observed_peak_group_rss_bytes") or 0
                for p in [
                    *self.root.glob("*/*/execution.json"),
                    *self.root.glob("*/*/paragraph/execution.json"),
                    *self.root.glob("*/*/paragraph-edit/execution.json"),
                    *self.root.glob("*/*/anchors/execution.json"),
                ]
            ]
            observed_peak = max([self.guard.peak_rss_bytes, *observations])
            for name, value in [
                ("lesson", lesson),
                ("teaching-plan", lesson.extensions.get("teaching_plan", {})),
                ("curriculum", curriculum_for(draft, storyboard)),
                ("storyboard", bundle_story),
                ("validation", report),
                ("qc", portable_qc),
                ("timeline", portable_timeline),
                ("provenance", provenance),
                ("layout", rendered["layout"]),
            ]:
                write_json(folder / f"{name}.json", value)
            (folder / "descriptive-transcript.txt").write_text(
                describe_visuals(lesson, storyboard, timeline)
            )
            title = html.escape(storyboard.title)
            page = f"""<!doctype html><html><meta charset="utf-8"><title>{title}</title><style>body{{background:#111822;color:#f5f2e9;font:18px system-ui;max-width:960px;margin:40px auto}}video{{max-height:80vh;max-width:100%}}pre{{white-space:pre-wrap}}a{{color:#74c6e7}}</style><h1>{title}</h1><p>Local AI draft. Automated checks passed. Human mathematics, audio, visual and publication review pending.</p><video controls src="instagram.mp4"></video><h2>Review frames</h2><p>Representative transitions, action results and longest captions. Inspect the full video for motion and meaning.</p><a href="contact-sheet.png"><img src="contact-sheet.png" alt="Selected frames from this exact export" style="width:100%"></a><p><a href="contact-sheet.json">Frame times and selection reasons</a></p><h2>Transcript</h2><pre>{html.escape((folder / "transcript.txt").read_text())}</pre><h2>Checks</h2><pre>{html.escape(json.dumps(quality["checks"], indent=2))}</pre><p><a href="lesson.json">Lesson</a> · <a href="validation.json">Math validation</a> · <a href="captions.srt">Captions</a> · <a href="clean-master.mp4">Clean master</a></p></html>"""
            (folder / "review.html").write_text(page)
            manifest = {
                "schema_version": "1.0.0",
                "job_id": self.job_id,
                "mode": "local_ai",
                "model": {
                    k: self.profile[k]
                    for k in [
                        "model_repo",
                        "model_revision",
                        "audio_repo",
                        "audio_revision",
                        "voice",
                        "seed",
                        "temperature",
                    ]
                },
                "speech_speed": self.profile.get("speech_speed", 0.82),
                "speech": {
                    "backend": audio["speech"]["backend"],
                    "alignment": timeline["alignment"],
                    "word_check": audio["speech"].get("word_check", "not_available"),
                    "take": audio["speech"].get("take", 1),
                    "seed": audio["speech"].get("seed"),
                    "rejected_takes": audio["speech"].get("rejected_takes", []),
                },
                "duration_s": timeline["duration_s"],
                "math_passed": True,
                "media_qc_passed": True,
                "approval": "human_review_pending",
                "published": False,
                "implementation_hash": self.code_hash,
                "brief_sha256": digest(prompt),
                "budgets": self.config.model_dump(),
                "isolation": {
                    "backend": self.isolation.backend,
                    "attestation_sha256": file_hash(self.isolation.attestation),
                    "network": "denied for generation workers",
                },
                "observed_peak_group_rss_bytes": observed_peak,
                "model_calls": self.store.job(self.job_id)["model_calls"],
                "model_call_scope": "text and speech adapter requests, including retries",
                "files": {
                    p.name: file_hash(p)
                    for p in folder.iterdir()
                    if p.is_file() and p.name != "manifest.json"
                },
                "limitations": [
                    "Natural-language semantics and pronunciation need human review",
                    "Current Instagram account upload preview remains a manual preflight",
                    "Native isolation uses a tested legacy compatibility backend",
                    "Group RSS includes shared pages and is not an exact exclusive Metal footprint; pressure/energy telemetry not measured",
                ],
            }
            write_json(folder / "manifest.json", manifest)
            return {
                "output": str(folder),
                "manifest": str(folder / "manifest.json"),
                "instagram": str(folder / "instagram.mp4"),
                "review": str(folder / "review.html"),
                "duration_s": timeline["duration_s"],
                "files": manifest["files"],
                "assets": [str(p) for p in folder.iterdir() if p.is_file()],
            }

        output = self.stage("review_bundle", bundle)
        self.store.set_status(self.job_id, "ready_for_review")
        return {
            "job_id": self.job_id,
            "status": "ready_for_review",
            "output": output,
            "reused_stages": self.reused,
        }


def run_video(store, job_id):
    with store.lock():
        if store.job(job_id)["status"] in {"approved", "published"}:
            raise ReelError(
                "approved_immutable",
                "Approved jobs are preserved; create a new generation for changes",
                3,
            )
        try:
            return VideoRunner(store, job_id).run()
        except ReelError as exc:
            if store.job(job_id)["status"] == "running" or exc.code == "cancelled":
                store.set_status(
                    job_id, "cancelled" if exc.code == "cancelled" else "failed", exc.code
                )
            raise
