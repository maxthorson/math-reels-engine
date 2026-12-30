# Initial implementation prompt

Historical handoff: this prompt scoped the original M0 task. The user subsequently authorized the video engine through prompt-to-video output. Current instructions are in AGENTS.md, WORK_STATUS.md and ENGINE_GUIDE.md. Do not restart from M0 or build the app when continuing the existing implementation.

Use this only when ready to begin implementation in the intended repository. It adopts the proposed foundation choices for **M0**, not every later milestone. Model downloads, media provisioning and app development remain out of scope. Copy the prompt below into Codex with this package available at the repository root.

```text
Implement M0 of this local-first math micro-reel engine now. Do the implementation and verification; do not stop after proposing another plan. Work only in this repository and preserve existing user files/instructions.

Read AGENTS.md, SOURCE_OF_TRUTH.md, ROADMAP.md, REPOSITORY.md,
DATA_CONTRACTS.md, ARCHITECTURE.md, PIPELINE.md, SECURITY_AND_OFFLINE.md,
ACCEPTANCE_CRITERIA.md, TESTING.md and templates/LESSON_EXAMPLE.md.
Use the current user request as authority. For this task I adopt the proposed
Python CLI/strict-contracts/SQLite-artifacts foundation only to the extent needed
for M0. Preserve all confirmed product decisions. Do not implement M1–M4.

Goal: a working, small foundation that can ingest the checked secant-slope
fixture, validate its graph/structure/supported mathematics, persist immutable
stage artifacts and budgets, expose honest status, and recover from interruption.
It must explicitly stop before unimplemented inference, speech and media stages.

Implement:

1. A native ARM64-compatible Python src/math_reels project, pyproject.toml,
   core dependency lock, CLI entry point named reels, pytest and Ruff config.
   Python 3.12 is the initial candidate; record the actual supported patch.
   Use Pydantic v2, SymPy and standard-library SQLite. Prefer argparse unless
   another lightweight CLI dependency has a concrete benefit. Core startup
   must not import or require MLX, Manim, a TTS runtime or model weights.

2. Canonical runtime config from SOURCE_OF_TRUTH with strict validation and
   snapshots. Implement the M0 subset of DATA_CONTRACTS: Concept/ConceptEdge,
   LessonPlan with declared givens, bounded math AST, equality/evaluation claims,
   validation results, job/stage/artifact records and run manifest. Export schemas
   from the actual implemented models. Support only the subset implemented;
   later claim/scene types must return explicit unsupported/not-implemented errors.

3. Safe AST-to-SymPy constructors with no eval/exec/sympify(string)/parse_expr
   or model-selected function dispatch. Check rational/size/depth/degree bounds,
   symbols and domains before bounded work. Run symbolic checks in a killable
   process. Correct independent fixture claims verify; wrong claims return false;
   timeouts are unknown. Preserve method and evidence in reports. Do not pretend
   this validates all natural-language pedagogy or a video's quality.

4. Curriculum graph checks with prerequisite direction from prerequisite to
   dependent, no dangling nodes/cycles for prerequisite edges, explicit reviewed
   prerequisite stubs and stable IDs. Create the secant fixture from the example:
   f(x)=x^2, x=1 and 3, values 1 and 9, secant slope 4; independent checkpoint
   from x=1 to 2 has slope 3. Include a wrong-answer fixture and unsafe-input cases.

5. A small stage runner for ingest/context/fixture lesson/validation, persistent
   attempts/global model-call counters reserved before dispatch, single-coordinator
   ownership, canonical input hashes and valid-checkpoint reuse. Store artifacts
   atomically in attempt-specific job directories and metadata transactionally in
   SQLite. Reconcile interrupted leases, orphan files, missing/corrupt artifacts
   and downstream invalidation. A crash/resume must not reset budgets.

6. Narrow adapter/isolation interfaces sufficient to make missing capabilities
   explicit. The default isolation backend reports unavailable. Do not execute
   model-generated content or fabricate sandbox/hardware evidence. A fixture job
   completes implemented validation and becomes blocked with an explicit reason
   such as media_not_implemented; it cannot become ready_for_review, approved
   or published. Mark actual mode/backend as fixture.

7. The M0 CLI contracts in REPOSITORY:
   reels doctor --json
   reels schemas export --output schemas/
   reels validate --lesson PATH --curriculum PATH
   reels fixture --name secant-slope --state-dir state/
   reels jobs list --state-dir state/
   reels jobs show JOB_ID --state-dir state/ --json
   reels jobs resume JOB_ID --state-dir state/
   Doctor is read-only and collects only relevant host/tool facts without serial
   numbers, global env dumps, installs or downloads. Missing probes are unknown/
   not_tested. JSON stdout must stay parseable; diagnostics go to stderr.
   Respect documented exit codes: a fixture blocked on missing media returns 3
   with its created job ID; successful inspection can return 0 for a blocked job.

8. Meaningful tests for strict parsing, safe math, graph errors, budgets across
   restart, artifact corruption/orphan reconciliation, selective invalidation,
   path traversal/symlink rejection, CLI output/exit codes and honest capability
   states. Use disposable files/canaries, not real private files. Fake workers
   are allowed for orchestration tests and must remain explicitly fake.

You may create a project-local environment and resolve/install lightweight core
dependencies required for M0 if permitted by the execution environment. Do not
install global/system packages, download models/media/voice assets, spend API
money, change system security/memory settings, implement a website/app, publish,
or create background automation. If dependencies or host access are unavailable,
complete the unaffected source work and report the actual unrun checks honestly.

Verify using uv run pytest -q and uv run ruff check ., then exercise a fresh
fixture and a resumed fixture through the actual CLI. Preserve the independent
expected answers and report all failures. Do not add broad speculative scaffolding.
Update README, WORK_STATUS and CHANGELOG with actual implementation state and
record the relevant ADR adoption for M0 without selecting a production model.

Finish with a concise report of behavior implemented, commands/tests actually
run, artifact/report locations, observed doctor facts, unavailable gates and
the next M1 step. Do not claim video generation, local AI compatibility, a secure
sandbox, M5 performance or educational effectiveness from this foundation alone.
```

## First-task acceptance

The result should be runnable M0 code with reproducible fixture evidence, not a large empty scaffold. It should make later media/model work straightforward while keeping its current limitations explicit. See M0 in [ROADMAP.md](ROADMAP.md) and the M0 evidence list in [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md).
