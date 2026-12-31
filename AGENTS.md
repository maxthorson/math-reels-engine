# Instructions for Codex

## Purpose and scope

Build a dependable local math micro-reel engine for the user's MacBook Pro M5 Pro with 48GB unified memory. Instagram videos come first; an enjoyable scrolling study app comes later. Preserve tiny linked concepts, broad long-term curriculum, optional future placement/skip, complete AI video authoring, minimal paid usage, quality and reproducibility.

This repository includes an implemented engine following the user’s later authorization. Read WORK_STATUS.md and ENGINE_GUIDE.md before continuing. The active scope is prompt-to-video generation only. Do not build the app or app tests. INITIAL_CODEX_PROMPT.md is the historical M0 handoff, superseded for this implementation by the user’s engine-only finish line. Do not claim compatibility, broad reliability, optimization, human approval or publication beyond actual evidence.

## Read before work

Read SOURCE_OF_TRUTH.md and the current task's files first. For implementation, also read ROADMAP.md, REPOSITORY.md, DATA_CONTRACTS.md, ACCEPTANCE_CRITERIA.md and TESTING.md. For media/runtime work read PIPELINE.md, SECURITY_AND_OFFLINE.md and MODELS_AND_HARDWARE.md. Use BENCHMARKS.md for evaluation. Keep this entry point short; detailed contracts live in the linked documents.

User instructions take precedence within the applicable execution rules. C = confirmed user decision, P = proposal, V = verified external fact, H = hypothesis, U = unknown. Never silently promote a proposal to a confirmed user decision. Record accepted technical ADRs with adoption evidence. Once a scoped implementation is authorized, complete its routine reversible work without repeatedly asking for approval.

## Hard project constraints

- No cloud generation, paid API calls or automatic online fallback in v0.1. Provisioning is separate from denied-network runtime. No runtime package/model/voice/font downloads.
- No arbitrary model-generated Python, shell, raw TeX, dynamic callbacks, remote scripts or trust_remote_code. AI returns bounded structured data; trusted templates compile it.
- Use safe typed math constructors. Never evaluate model expression strings. False/unknown/unsupported formal claims do not pass readiness.
- A subprocess or virtual environment is not a sandbox. Report isolation unavailable until actual target-host deny/allow tests pass; do not bypass a failed boundary.
- Keep one heavy worker active by default and persist stage/reel budgets across restart. Preserve failed attempts and diagnostics.
- Record exact model/runtime/voice/template/config/asset provenance and actual backend identity. Fixture/fake results are not hardware or AI evidence.
- Human review binds exact export hashes. Do not auto-approve, upload, manage accounts or send messages. Publishing needs explicit user authorization in the active task.
- No app/backend/authentication/branding expansion to prepare for a hypothetical future app. Preserve portable metadata instead.
- The user asked (2026-12-30) for a few example videos in the public GitHub repository, updated as output improves. When a clearly better checked export of an example topic exists, refresh `examples/` as described in [examples/README.md](examples/README.md). This covers example files only, not social posting or human approval. The repository is public: keep secrets and private data out of commits.

## Implementation conventions

Prefer the small `src/math_reels` Python layout and narrow adapters in REPOSITORY.md. Do not import MLX/Manim/TTS on core CLI startup. Use project-local locked dependencies; separate worker environments when compatibility requires it. No global installations or system security/memory tuning without explicit scope.

Use strict versioned records, stable IDs, explicit graph edges, atomic artifact writes, SQLite transactions, verified hashes and dependency-aware invalidation. Model responses cannot set permissions, limits, paths, verdicts or approvals. Store generated state/media/weights outside ordinary source control.

SOURCE_OF_TRUTH owns operational/editorial defaults; DATA_CONTRACTS owns schema bounds. Update relevant docs/contracts/tests/ADRs/changelog together when behavior changes. Examples cannot silently override requirements. Preserve user edits and existing repository instructions; inspect before overwriting.

Follow C17–C19 and TEACHING_POLICY.md: infer reasonable proposed entry skills from curriculum stage/audience, explain the new target's reasons, and keep familiar supporting simplification brief and visible. Do not force a full algebra lesson into calculus. Retain complete independent math validation. Audience assumptions are not assessed learner mastery. C18 requires concrete meaning and connected reasons before jargon, with the accepted voice flow retained. C19 requires separate readable visual regions and checks for collisions between simultaneously visible text; a bounds-only layout pass is insufficient.

## Verification and communication

For implemented M0 code, run `.venv/bin/pytest -q` and `.venv/bin/ruff check src tests scripts` after project setup; keep dependency/cache/vendor trees excluded. Later run the targeted actual media/security/hardware suites required by the change. Do not fabricate test results or install heavy assets just to make a docs-only task look complete. For documentation, check relative links, defaults, examples and package integrity.

Use independent mathematical gold cases and actual fault/recovery tests where meaningful. A skipped/unavailable hardware test is not a pass. Do not infer learning gains from content ratings, model self-critique or engagement.

Report outcome, actual validation, material limitations and next milestone. Keep updates concise and nontechnical unless detail helps. Do not spawn subagents unless the user or a separately applicable instruction explicitly requests delegation. On a user stop request, save a clear checkpoint and stop. No background monitoring/automation unless requested.

## Definition of done

The authorized milestone's behavior works and its required evidence exists, or remaining blockers are stated precisely with unaffected work completed. No incomplete fixture may be labeled a complete AI video engine. No proposed benchmark target may be labeled a measured M5 result. Keep WORK_STATUS.md and CHANGELOG.md accurate.
