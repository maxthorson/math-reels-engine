# Milestones and implementation plan

Status: historical milestone specification. Engine implementation was subsequently authorized. Foundation, native media and local AI paths have actual evidence; the original four-concept chain has development automated results. The user has requested editorial revisions. Human acceptance and M3/M4 remain incomplete; see WORK_STATUS and IMPLEMENTATION_EVIDENCE. Dates and effort estimates are not invented.

The initial prompt implements **M0 only**. A subsequent request can adopt the next milestone. Once a milestone is authorized, proceed through its routine reversible work without repeatedly asking permission. Do not treat this documentation package as permission to build every later product feature.

## M0 — Repository foundation and honest local fixture

**Outcome:** a small local CLI can validate a concept/lesson, persist stage artifacts, expose a job's status, and recover a fixture run without a model or media toolchain.

Deliverables:

- Preserve this documentation; initialize a Python `src` package, core dependency lock and test/lint configuration.
- Implement canonical config, strict Concept/Edge/LessonPlan/math AST models, M0 equality/evaluation checks, schema export, graph checks and safe paths.
- Add read-only `doctor`, fixture execution, job inspection/resume and local artifact manifests.
- Implement transactional attempt/call counters, atomic artifact writes, reconciliation and selective invalidation for implemented stages.
- Create the secant-slope fixture with an independent expected answer and deliberately failing cases.
- Add the isolation interface with a truthful unavailable backend. No automatic generated-content execution, model loading, TTS or rendering.

Exit: M0 tests pass; a fresh fixture run and resumed run preserve hashes and counters; wrong arithmetic is rejected; missing media/isolation appears as an explicit blocked capability. The job cannot become `ready_for_review`, `approved` or `published`. Report exactly what doctor could and could not inspect.

## M1 — Deterministic media path and isolation feasibility

**Entry:** M0 evidence reviewed; permission for the stated provisioning/implementation scope established.

**Outcome:** one trusted reference lesson becomes a complete local review video, and the native isolation approach has a real pass/fail record.

Deliverables: provision locked Manim Community/Cairo/TeX/dvisvgm/FFmpeg/font dependencies; implement the scene subset for the secant fixture; measured audio timing, caption generation, preview/final assembly, media QC, covers and review bundle. Use an original checked-in speech recording only if supplied, or explicitly provision/test the proposed local TTS candidate. A synthetic tone can test timing but does not meet narration acceptance.

Prototype the native isolation backend and run the actual deny/allow suite. Test inherited child restrictions and intended tool execution together. Document the exact OS/tool tuple, scope of filesystem access and any unavailable capabilities.

Exit: fixture video is within editorial/media limits; mathematics, narration, captions and layout are reviewed; reproducible render replay works; isolation tests pass for the media toolchain. If isolation is unresolved, finish unaffected trusted fixture work, preserve evidence, and mark M1 incomplete. Do not silently waive the gate or describe a fixture render as AI production.

## M2 — Whole-video local AI generation

**Entry:** working media/isolation path; explicit provisioning of baseline model and voice assets.

**Outcome:** a concept brief generates a complete draft through real local inference, speech, validation, rendering, captions and assembly with no hand-written per-reel script.

Deliverables: activated pinned MLX model profile; local TTS assets/lexicon; planner prompts and schema repair; trusted validators/templates for the four-reel chain, including polynomial derivatives and the narrowly justified derivative-definition limit; stage/global budgets; partial regeneration and human overrides. Prove runtime network denial for inference/TTS as well as media.

Exit: all four smoke concepts run from topic/concept input with real local AI. Every produced ready output passes hard gates and is reviewable. A failed concept is retained as a failure; repair it within scope rather than substituting an easier one. Show no automatic fallback, no hidden runtime download, accurate backend provenance and at least one deliberate failure with recovery. These smoke results are not an optimization claim.

## M3 — Model selection, M5 optimization and reliability

**Entry:** actual M2 pipeline, frozen initial datasets and gold fixtures.

**Outcome:** select a measured local profile and establish sustainable production behavior on the actual Mac.

Deliverables: the comparisons and held-out trials in BENCHMARKS; actual host/version/asset records; CPU/render/encoder experiments; memory/pressure and thermal observations where available; crash/cancel/offline tests; selected model/voice/encoder ADRs; 20-job soak with full failure denominator.

Exit: all hard M3 gates pass, including ≥18/20 automatic readiness and ≥16/20 human approval, zero wrong/unresolved formal math in ready outputs, no runtime network/API charges, media QC and recovery gates. Advisory speed targets are reported honestly; missing them requires a bottleneck and sustainability assessment. Do not promise broad curriculum quality from this supported-subset sample.

## M4 — Controlled Instagram pilot

**Entry:** M3 production evidence; user has selected/reviewed actual launch content and authorized any publication actions.

**Outcome:** a small linked series is exported and, if authorized, manually published with observations tied to exact lesson revisions.

Proposed pilot: the four linked smoke concepts, regenerated under the frozen chosen production profile and reviewed anew. Confirm current account upload behavior, UI overlays and disclosure requirements in the actual upload flow. No automated posting integration. User chooses cadence; a suggested experiment is two or three posts weekly until the small series is complete, subject to content quality and available time.

Exit: approved publication bundles exist; publication records reflect actual uploads only; corrections/review time/audience questions are recorded; a short report distinguishes engagement from learning evidence. If publication is not authorized, report export readiness and leave the publication gate pending. Never invent post IDs or engagement metrics.

## Later — Expand content, then evaluate the app

Add new validators, templates, concept paths and languages one bounded slice at a time with regression evidence. Evaluate whether the engine is producing enough qualified lessons to support an app. Build the scrolling study experience, optional placement/skip controls and learner-state model only under a separate approved PRD. Metadata compatibility is already required; app infrastructure is not.

## Stop conditions and scope changes

Stop automatic work for failed isolation, exhausted resource/call budgets, unresolved math, missing assets, or a user's stop request. Preserve a clear checkpoint and continue independent authorized work where appropriate. If the initial stack fails, present measured evidence and a small proposed ADR change; do not replace the local-first direction with a hosted service for convenience.

Completion reports must distinguish code implemented, tests actually run, hardware checks unavailable, content approved and publication completed. Update CHANGELOG with facts and link evidence in the implementation repository.

## Deferred sound-design backlog — C15

The user wants clever sliding, point-hit and similar attention cues later, and explicitly put this on the backburner. No sounds, music, assets or mixing are added in the current revision. A later implementation proposal can map subtle cues to the existing timed visual events, choose original/licensed local assets and check voice intelligibility plus post-mix loudness. Those technical choices remain proposals; the current priority is pacing, conventional math notation and causal teaching.
