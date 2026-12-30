# Testing and verification strategy

Implementation update, 2026-11-01: this file preserves the specification/protocol. Current measured results and unpassed gates are recorded in [IMPLEMENTATION_EVIDENCE.md](IMPLEMENTATION_EVIDENCE.md); the original requirements below define the release gates.
Status: test specification plus implemented focused engine checks. Current actual results are in IMPLEMENTATION_EVIDENCE.md; no future-app tests are implemented.

## Test layers

| Layer | Purpose | Runtime prerequisites |
|---|---|---|
| Core unit | Schema bounds, math constructors, graph checks, cache keys, counters, state transitions | Core Python environment only |
| Core integration | CLI, SQLite/filesystem consistency, crash/restart, fixture orchestration | Temporary directories and core environment |
| Isolation/security | Actual denied operations and allowed toolchain execution | Target OS and real chosen isolation backend |
| Media integration | Narration timing, Manim/TeX/font path, FFmpeg exports, decode/QC | Provisioned media/TTS dependencies |
| Hardware/local AI | Actual Metal load, local generation, offline TTS, resource observations | Actual Mac and pinned local model/voice assets |
| Content evaluation | Independent math checks, human pedagogy/visual/audio review | Frozen outputs, gold items and reviewer |
| Soak | Sustained qualified production and repair behavior | Frozen chosen full-stack profile |

Fixtures and fake workers test orchestration, not MLX or sandbox compatibility. Mark hardware/media/security suites clearly; a missing prerequisite must be reported as `not_tested` or a skipped test, never converted into success. Release gates require the actual corresponding evidence.

## Independent gold cases

Keep small human-checked cases with expected answers and explanations outside generator prompts. M0 examples: f(x)=x² at x=1,3 gives 1,9 and secant slope 4; at x=1,2 slope is 3. Include a deliberately wrong claimed answer. Later add polynomial derivative/limit cases independently derived and reviewed.

Include false identities, domain restrictions, zero denominators, illegal symbol use, degree limits, hidden coercions, wrong sign/units, invalid graph labels, unsupported functions and checkpoint answer mismatches. If a case is outside supported math, expected outcome is `unsupported`, not a heroic guessed answer.

Use deterministic randomized rational values as supplementary property tests for supported constructors and math invariants. Random samples are counterexample searches, not proof of general equivalence. The generator must not create both the submitted solution and the sole answer key.

## Required M0 tests

- Strict parsing: duplicate JSON keys, NaN/Infinity, oversize documents, extra fields, boolean-as-integer, missing fields, invalid IDs and unsupported schema versions fail.
- AST safety: unknown operations, dynamic function/module names, string expressions, excessive nesting/node count/exponents/degree, invalid rationals and undeclared symbols fail before expensive work.
- Math: independent correct equality/evaluation cases verify; wrong ones return false; unsupported inputs do not verify; a slow symbolic check is terminated and becomes unknown.
- Graph: prerequisite edges point from prerequisite to dependent; dangling IDs, self-dependencies and prerequisite cycles fail; related links may cycle.
- Storage: atomic-write boundaries, DB rollback, file-only orphans, missing files and corrupted hashes reconcile honestly.
- Budgets: stage attempts and global model-call counters persist across restart and are reserved before dispatch; no fourth attempt or thirteenth model call under canonical limits.
- Cache: relevant input/model/template changes invalidate dependent outputs; unrelated config changes do not invalidate every stage; corrupt cached data is rejected.
- CLI: doctor is read-only, valid/invalid input exit codes match REPOSITORY, stdout JSON remains parseable, and fixture route blocks before unimplemented capabilities.
- Paths: traversal, symlinks outside allowed roots, absolute model-selected paths and unsafe artifact names are rejected using disposable files.
- State: incomplete fixture cannot become ready/approved/published; interrupted work resumes from verified checkpoints with correct counters.

Avoid tests that simply repeat implementation constants without testing behavior. Use actual CLI invocations, real temporary SQLite databases and failure injection where those boundaries matter.

## Fault injection matrix

| Injection | Expected result |
|---|---|
| Kill between file rename and DB transaction | Orphan recovered/quarantined; stage not falsely succeeded |
| Kill after committed success | Output reused after hash verification |
| Corrupt/delete a referenced file | Stage and descendants invalidated; old approval unusable |
| Worker returns malformed/truncated JSON | Typed failure and bounded repair, no eval |
| Worker hangs or spawns descendants | Deadline terminates process group; recoverable status |
| Disk quota exhausted | Clear failure, preserved prior good artifacts, no success marker |
| Model/tokenizer/voice absent | Blocked capability, no runtime download |
| Memory pressure or observed budget exceeded | Conservative termination/pause and diagnostic, not endless retry |
| Edit narration/theme/math separately | Only appropriate descendants rebuild; approval invalidated |
| Duplicate coordinator launch | Single-owner lock prevents duplicate execution |
| Attempt network or external file access | Blocked by actual isolation; job quarantined |
| Sleep/restart during job | Interrupted lease reconciles; elapsed-time limitation recorded |

## Media tests

Use a frozen original lesson and narration segments. Verify every primitive needed by the current chain with edge labels, long fractions, negative numbers, wide equations and maximum text occupancy. Render preview and final resolution; inspect contact sheets and the actual MP4. Golden-image comparisons need declared tolerances because font/rasterization/encoder changes can alter pixels. Mask only intentional changing fields, never mathematical content.

Check sentence alignment from actual samples, rational frame rounding, explicit checkpoint pauses, resampling/padding, SRT/VTT boundaries, final caption completeness, loudness and full decode. Test missing fonts/glyphs and TeX package availability offline. A render of plain text is not evidence that MathTex works.

Use the final rendered geometry to catch caption collisions and out-of-box text; source layout values alone are insufficient. Keep a human review for meaning, pacing, intelligibility and mathematical depiction.

## Real offline tests

Provision once. Start from a clean job directory and caches under the selected controlled runtime. Deny outbound/local-network connections at the isolation boundary; test attempted connections fail; then run the intended planner, TTS and media path with local assets. Record attempted/blocked connections and source of observation. No cloud credentials should be present.

Missing Metal access in a restricted execution environment is `not_tested_on_target` unless a real supported host check proves a model incompatibility. Do not replace this with a fake hardware test to satisfy a gate.

## Evaluation and regressions

Follow BENCHMARKS exactly for development/held-out/soak sets, counts, metrics and denominators. Keep tuning separate from held-out evaluation. Preserve failures, manual interventions and reviewer limits. When a renderer/template/prompt bug is found, add the smallest independent regression case that reproduces it, then run affected suites. Broaden checks only when changes or unresolved failures justify it.

Core checks can run in ordinary CI without models. Hardware, media, isolation and content reviews need their declared environment; report their evidence separately. Do not upload private scripts, model weights, generated personal artifacts or secrets to a hosted CI service by default.

## Educational evidence

Content ratings, view counts and automated correctness tests are production evidence. If the later product is evaluated for learning, use consent-based unaided tasks with independent answers and delayed transfer/retention checks; choose a suitable study design separately. Do not report learning gains from a generator-authored synthetic rubric or from watch time alone.

## Connected-story regressions

`tests/test_narrative.py` uses clearly marked synthetic fixtures. It checks one source-matched speech request across scenes; exact thinking-pause frames and sample counts; answer-word cues; compiler ownership of action order/refs; idempotent intermediate calculation construction; and independent rejection of a corrupted intermediate answer. Fixtures do not establish actual voice quality. Real review bundles additionally record native audio chunk counts, predicted alignment, timed events and exact math/media/layout reports. Actual user listening and animated step correspondence remain separate gates. Do not restart long benchmarking until the reported choppiness/story problem is addressed.

## Curriculum-stage regression checks — 2026-11-02

`tests/test_teaching.py` checks actual policy differences:11supporting versus20detailed quotient actions with identical formal claim ledgers; corrupted hidden intermediate proof rejection; proposed-entry-assumption labels; supporting prose without mandatory distribution/factoring explanations; the nonzero guard still blocking unsafe omission; and arithmetic condensation only when it supports another target. These are fixtures, not learning or hardware evidence. Full65tests and Ruff passed before the fresh C17 native run. Its actual result is recorded in WORK_STATUS.

The C17test also reproduces the observed omitted average-rate connection and misleading proportionality claim, requiring both to be flagged before synthesis. Exact repair targets remain source-bound. This is partial prose linting, not a complete semantic validator.

## Ordinary-prompt fidelity and repair regressions — 2026-11-02

`tests/test_request_math.py` reproduces changed requested functions, wrong-mode shortcuts, unsupported/ambiguous/deep request notation, dropped already-repaired facts, duplicated unchanged simplification, missing spoken limit values, scalar-rate/tangent-line confusion and misdirected derivative-name repairs.76tests and Ruff passed before the current native smoke. These partial checks do not prove all prose semantics; exact output review remains required. `scripts/smoke_engine.py` preserves raw reports for each selected profile/case, includes all failures and independent key errors, and quarantines produced drafts that disagree with their known brief. The fresh current default14Bsmoke is in WORK_STATUS.

## C18/C19 regression and native evidence

`tests/test_beginner.py` checks exact finite measurements (1 across/7 up/rate 7 and 0.1 across/0.61 up/rate 6.1 for x squared at 3), corrupted-value rejection, idempotence, bounded claims, twelve-action/source bindings, no early checkpoint bindings, plain-meaning source checks, exact decimal rendering and inside-screen collision rejection. Handwritten prose in these tests is a regression fixture, never an AI-generation acceptance result. The full source suite passed 82 tests and Ruff on 2026-11-02 before the fresh clarity-generation attempt.

`evaluation/runs/clarity-layout/geometry-probe-v1` contains an actual restricted native preview with synthetic fixture timing. Its geometry passed and developer inspection covered a twelve-frame grid. It tests rendering/spacing only: no AI authorship, voice, alignment, learning or end-to-end acceptance claim. A separate ordinary-prompt generation and exact media review are still required.

## Preserved 46-second derivative review — 2026-11-02

The revised default14Bdraft is exports/clarity-9f209bc6-v2-draft, job9f209bc62c7a425eacc7ae246e06c5b6. It is46.233seconds/113spoken words/12timed actions/30verified formal claims, with14media checks and628co-visible text-pair checks across14snapshots passed.1387frames decode at30fps; final audio is−16.13LUFS/−1.42dBTP. One continuous speech request yielded two native model chunks at unchanged voice/speed0.82. Developer inspection covered27contact-sheet frames and the exact last frame, including the corrected final caption. Predicted word timing remains an alignment estimate, not independent forced alignment or human listening proof.

The local AI authored the story on its first attempt in this job, with no creator override. A one-frame final-caption drop was caught after initial completion; v1was exported and preserved, then the trusted concat sentinel was corrected. Rebuild reused ingest/context/lesson/storyboard/validation and made one additional speech request, bringing persisted total calls to5. Its script is unchanged; its resynthesized waveform differs bytewise, so human review must use exactv2. All13stages subsequently replayed from verified caches with no new calls or changed bundle bytes. The archived 88-test source/lock hashes match that review provenance, and both preserved exports match their own manifests; current development source is newer.

Exactv2MP4 SHA256:8300469089662921e5c5263f26284a90935fd5f9d5947dde10093864d18f17bb. Review target:c551eca24bdb20c7e18419b6f499fa29f5ce38eb5eb72922f6fcec8224147fa0. Full verification:evaluation/runs/clarity-layout/verification-summary-v2.json. Failed/cancelled development attempts remain in development-attempts.json and local raw history.88source tests and Ruff pass; eight schema snapshots remain current. This is one development success, not broad reliability, model-selection/soak qualification, a learning-gain claim or human approval. The exactv2video was presented for qualitative clarity/pacing/layout review. No app, SFX, posting or paid/cloud generation was added. Full human approval/current Instagram crop and frozen selection/soak/host-pressure/thermal/energy gates remain unpassed.


## General clarity regressions — 2026-11-03

`test_story_routes.py` covers explicit symbolic display without algebra reteaching, direct secant/limit cell bindings, height-difference versus endpoint-value checks, exact numeric boundaries, immutable fact echoes, planning-language rejection and complete formal-quotient fact coverage. `test_smoke_control.py` tests actual small controller processes for graceful stop and source drift; these fixtures are not AI/Metal performance evidence. Full current-source results are in `evaluation/runs/general-layout/unit-tests-facts.txt` and `lint-facts.txt`.

Native historical-prose/timing probes passed 661/755 settled text-pair checks for legacy slope and formal quotient layouts. The interrupted focused run retained two failed jobs and one cancelled job; it is not a completed reliability trial. Fresh-generation results and actual visual inspection are recorded in WORK_STATUS, separately from integration probes. Original 46-second review media remain unchanged. No human approval or benchmark pass follows from these regressions.

`test_worker_input.py` reproduces a slow-starting child's large-input handoff across supervisor polls. It failed before the fix and passes with exact byte length and hash afterward. Its wrapper is intentionally replaced for this controller fixture; actual native isolation is separately requalified by the seven base probes and five runtime controls. The full current suite passes101tests. The timed-out native input probe and a fixture transcript-field mismatch remain failures, never layout passes.

`test_active_time.py` verifies elapsed charges under forward/backward wall-clock jumps, same-boot reconcile/reopen with unchanged attempt/request history, and conservative exhaustion when the clock epoch is unknown. The actual migration preserved hashes of104jobs/855attempts (active-time-migration.json). Historical wall-derived stage durations are not valid current performance evidence. A native secant retest stopped on that budget defect before writing; it is retained as a failed run.

`test_layout_geometry.py` covers segment/rectangle crossing, separation, boundary and zero-length cases used for endpoint-label placement. Native fixturev5 passed958settled text-pair checks across11snapshots; inspected frames705/1066 show a long question above captions and coordinates clear of graph lines. This is handwritten-prose/historical-timing geometry evidence, not fresh AI/voice/learning acceptance.

## Other-route correction — 2026-11-04

The frozen `general-routes-2026-11-04-v1` baseline retains both failures: derivative definition omitted its spoken nonzero reminder on all3attempts; the polynomial limit reached preview but failed its wrapped heading. The targeted route suite now verifies the domain constraint in the actual first division cell, accepts a coherent complete symbolic story, and covers constant-polynomial formula/nonzero fact transport with independent expected limiting value0. Native constant coverage is not claimed.

Actual heading/layout probes preserved subsequent tick-title spacing, line-crossing and fixed-label/moving-point findings. Probev4passed530text-pair checks; exact frames163/354show the fixed anchor, clear coordinate label and two approaching points. It reuses prior AI prose/timing, so it is renderer integration only. Current full-suite and new prompt-to-video/recovery evidence is recorded in WORK_STATUS.

## Complete domain format and current route regression — 2026-11-04

The final current suite passed122tests in25.54seconds; Ruff passed. Reports: `evaluation/runs/general-routes-2026-11-04-v1/unit-tests-current.txt` and `lint-current.txt`. The26route tests include input-only facts, extra-field rejection, complete symbolic story binding, valid/invalid domain choices, natural nonzero phrasing and constant-polynomial fact paths. Native constant media is not inferred from those tests.

The actual installed LLGuidance and both pinned tokenizers consumed the complete253-token schema sample with a logit-mask computation before every token. The old exact failing prefix reproduces `LexerTooComplex`. This full integration check replaces the earlier small-schema probe as decoder evidence; it does not load model weights or measure teaching quality. `full-domain-format-probe.json` records both outcomes. The optional30B native job retained earlier failures and produced a valid third story; no production-model winner is claimed.

The saved symbolic-story renderer probe passed632settled text pairs/12snapshots after reserving axis-title space before the line legend. The limit probev4passed530pairs/11snapshots with its labeled target fixed and two approaching samples. These are native renderer integrations using preserved prose/timing; exact regenerated outputs, cache replay and visual inspection are recorded separately in WORK_STATUS. No human approval is inferred.

## Observed cover and continuity errors — 2026-11-04

The final source suite passed137tests in25.73seconds and Ruff passed; `unit-tests-final-meaning.txt` and `lint-final-meaning.txt` under general-routes-2026-11-04-v1are authoritative for this source.41targeted route tests pass. Regressions reject the actual punctuation-only title and related empty social metadata, and reject unqualified nearby-height equality in either narration or answer for varying polynomials. They preserve correct limiting-height wording, unequal-but-converging nearby heights and identical heights of a constant function.

Both actual default14B limit outputs922c7ea0passed formal/media/layout checks but were quarantined:39.267-secondv1for its cover title;37.4-secondv2for incorrect nearby-height wording. Their exact exports remain immutable. All three original writing attempts/eight calls are consumed. The formal claims were true while extra English assertions were not fully covered; this is a demonstrated semantic coverage gap. Source reconstruction JSON preserves their runtime identities. A fresh corrected default-profile test and its denominator are recorded separately; no old attempt or timing is reset.

Current follow-through: an actual new137-test draft repeated the proximity error as “equals”, beyond the first guard's wording. It was preserved/quarantined. Recognition now includes direct equality verbs; private title decoding requires a letter first, and the writer receives an explicit limiting-versus-nearby distinction.139full tests/Ruff and43route tests pass; full current-format mask walks still pass both tokenizers (`full-domain-format-probe-v2.json`). Native recovery remains separately recorded; these partial guards do not prove arbitrary English semantics.

## Final punctuation media regression —2026-11-04

The final current full suite passes142tests in25.41seconds; Ruff passes. Reports:`unit-tests-caption-final.txt`/`lint-caption-final.txt` under general-routes-2026-11-04-v1.65focused story/timing tests pass;43route tests are included. Punctuation regressions use the actual failed native caption with period/question/exclamation endings and verify readable cards, exact source reconstruction and complete word ownership.

Replaying actual saved Kokoro words/audio through corrected timing yields14cards instead of12, with unchanged narration bytes, scene/action/word times and39.9-second duration. Every caption fits two lines; every word and punctuation mark remains. This is real recorded-input processing, not a fresh inference or listening review. The prior job is exhausted under the changed shared dependency; its7calls/counters remain unchanged. Fresh source-frozen native validation is recorded separately.

## Cover label preservation —2026-11-04

The fresh142-test-source limit199c696cfirst passed all automated stages and independent gold in100.08seconds with four local requests. Inspection found that its cover title mask cut an upper axis tick despite the video being clear. Exactv1was preserved; the separate title/unchanged diagram layout fixes that mechanism. The cover regression compares every pixel of the complete readable diagram before/after composition and verifies a visible title. A native settled-frame probe was inspected. The final current143-test source, rebuilt exact export and replay are recorded in WORK_STATUS; the100.08-second observation is a single development run, not a controlled performance benchmark.

## Ordinary derivative teaching focus — 2026-11-04

Current full suite:162tests in30.59seconds; Ruff passes. Reports:`evaluation/runs/derivative-focus-2026-11-04-v1/unit-tests.txt` and `lint-final.txt`.36focused focus/teaching/request tests pass. Tests cover ordinary explanations without a why keyword; explicit rule/calculation requests; exact intent preservation; worked/checkpoint references and independent polynomial derivative gold; nonzero domain; complete square proof validation; straight-line/constant safeguards; symbolic definition preservation; legacy and unrelated-topic compatibility; and rejection of an unknown focus.

The actual compiler audit before the change is `routing-audit-before.json`. The ordinary derivative formerly remained on the legacy route despite concrete style. Native output and source-frozen development results are separate evidence in that directory and WORK_STATUS. These tests do not certify a general power-rule explanation, arbitrary language understanding, pronunciation, human clarity or Instagram crop.

## Power-rule reason regression scope — ADR-034

Independent SymPy gold expands degrees two through four, including negative/fractional coefficients, and validates full derivatives, every global identity and polynomial-extension limits. Tampering with extra terms, expected proof references, numerical contribution claims and zero exclusion must fail. Verify old calculation, ordinary-meaning and explicit-definition routing separately. Roundtrip story serialization enforces existing scene/equation/claim bounds. Actual synthetic native geometry tests font/spacing behavior but supplies no AI/TTS or human evidence; fresh model-written media remains a separate required test. Exact native results live in WORK_STATUS.
