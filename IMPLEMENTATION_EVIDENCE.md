# Engine implementation evidence

Current checkpoint, 2026-11-04: **162 tests and Ruff pass**. Ordinary derivative prompts now use a separate local-meaning focus while preserving the requested operation/function/points. Exact fresh draft:`exports/ordinary-3ad2ca38-v1-draft`,48.6 seconds/four calls/no creator override, independent gold/math/media/layout and13-stage replay passed. Current archives:`math-reels-engine-derivative-focus-2026-11-04.zip` and `math-reels-review-3ad2ca38-2026-11-04.zip`. Evidence/QA are under `evaluation/runs/derivative-focus-2026-11-04-v1`; WORK_STATUS owns exact limits/remaining work. No native worker is live. Older counts/results below remain historical; power-rule depth, pressure/model/soak qualification and human approval remain incomplete.


Updated 2026-11-03. Current general clarity work is summarized below and in WORK_STATUS; historical results remain separately identified. This records observations, not a universal compatibility, correctness or production-reliability guarantee. It supersedes historical “no implementation” status statements in the original planning documents.

## Current general clarity correction

The current source has106tests/Ruff passed. Fact-bound connected cells cover secants, polynomial limits and assumed-support symbolic definitions in addition to the concrete derivative introduction. Generic opening cells pose a question; checkpoint speech uses new positions while its height givens remain visible. Per-one meaning must occur in the division/result passage. The common renderer separates graph/footer/captions, checks settled text and places secant labels away from sampled graph lines and axis numbers. Native geometryv5passed958text-pair checks and inspected ratio/question frames; it is a handwritten integration fixture.

A reproduced large-input handoff stall is fixed, with actual seven isolation and five runtime-control checks requalified. Storage migration3 now measures active time against matching monotonic epochs; unknown epochs consume remaining time conservatively. Actual migration preserved104job/855attempt rows unchanged. The30.8-second automatic secant completed technically, then was quarantined for empty rate interpretation; its bounded rebuild failed and remains preserved. A fresh source-frozen secant retestef023e38 completed46.3seconds/113words/16verified claims/14media checks/958text-pair checks with5requests and no creator override. Actual visual inspection and exact13stage replay passed; human review remains pending. WORK_STATUS owns the exact hashes and limits. The46-second derivative export remains unchanged pending human review. No broad reliability, optimized profile or human acceptance is inferred.

## Scope and actual implementation

The user authorized engine implementation and explicitly prioritized prompt-to-video output over the future app. The engine now performs local brief classification/atomic scope selection, typed math planning, exact claim checking, storyboard authoring, local speech, measured frame/sample timing, trusted Manim preview/final rendering, caption composition, audio normalization, MP4 assembly, full technical QC and a portable review bundle.

AI generates the lesson, script, storyboard, checkpoint and social caption. Trusted code compiles the bounded data. It does not execute model-written Python, raw TeX, shell commands or callback names. No cloud fallback, paid generation API, account integration, public upload, app or app tests are implemented.

The default local profile is provisional Qwen3-14B 4-bit plus Kokoro `af_heart`. It is a development choice after failures with the 8B candidate, not the winner of the frozen M3 comparison.

## Actual configured tuple

| Component | Observed configuration |
|---|---|
| Host | Apple M5 Pro; 48GiB; 18 CPU cores; ARM64; macOS 27.2 build 26B5112a |
| Core | Python3.12.13; Pydantic2.14.2; SymPy1.14.0; Manim Community0.22.1 |
| Text | MLX-LM0.31.3; MLX0.31.2; llguidance1.9.1; separate locked environment |
| Text model | mlx-community/Qwen3-14B-4bit @ a4d9b2df59d2c150bef02fcbe0d91046b7ca33a4 |
| Preserved alternative | mlx-community/Qwen3-8B-4bit @ 545dc4251c05440727734bcd94334791f6ab0192 |
| Audio | MLX-Audio0.6.3; MLX0.32.4; separate locked environment; local English assets |
| Voice/model | mlx-community/Kokoro-82M-bf16 @ a71e4d38b236d968966a2002c4c895dbd12b1c3c; af_heart safetensors |
| Visuals | CPU Cairo, trusted Manim templates, project-local TinyTeX/dvisvgm, installed system fonts |
| Composition | FFmpeg; software libx264 CRF18/fast; PNG/qtrle caption overlay; AAC |
| Native boundary | macos-seatbelt-compat, tested legacy backend on the exact current OS/runtime/profile |

Installed versions are observations, not recommendations to blindly install the newest package. Core/text/audio locks and actual per-export source/tool/asset hashes record the precise working state. The text model and TTS actually ran under denied networking; documentation/model-card support alone is not counted as compatibility evidence.

## Automated verification

The focused core suite passed **41 tests** after adding calculus display and independent exact-compiler gold regressions. Checks include unsafe/strict input rejection, independent wrong/correct rational/polynomial math, domain handling, persistent attempt/call budgets, interrupted/corrupt artifact recovery, locks, bounded paths, checkpoint leakage, human-review hash invalidation and portable draft export. They do not test the future app.

Actual host probes:

- Seven native deny/allow probes passed: unrelated read, outside write, symlink escape, network, unauthorized shell, allowed job IO, trusted imports.
- Five additional live checks passed: deadline kills descendants; cancellation kills descendants; outbound socket access denied; TeX external-canary read denied; FFmpeg network access denied.
- Real isolated Metal inference, Kokoro narration and Manim/MathTex rendering succeeded. Exact worker restrictions were used, with no unrestricted retry.

Raw reports remain under `evaluation/runs/`. Native tests must be repeated after OS/runtime/profile changes. This backend is not a signed App Sandbox helper and has no promise of durability on future macOS.

## First complete outputs and preserved failures

Job `9ea0f788b2164359a0188241e63e1785` produced a 29.9667-second full AI video with technical QC passing. Frame inspection found that the derivative graph was an unsuitable teaching choice for the intended original-curve/tangent explanation. A new validator rejects that choice; the old draft is not the showcase.

Job `e0fbd01013b24960bfac35437da751b6` exhausted storyboard attempts on wrongly categorized editorial references. The repair feedback initially remained too generic. Storyboard decoding was subsequently restricted to the actual plan's expression/claim/editorial IDs, and exact known editorial pointers can be categorized as editorial without promoting them to mathematical proof.

Job `2dafd0c4367b447dbbbeea56b83cf228` reached preview, which rejected an axis label a few pixels outside the safe area. After the renderer correction, a resume reused its saved input, topic, math plan and storyboard, then completed a 38.6333-second export. All 15 technical checks passed. This is development/recovery evidence, not an uninterrupted fresh-run timing claim.

Earlier 8B and 14B development failures remain in the SQLite job history and attempt folders. They include malformed/truncated JSON, wrong/missing math references, checkpoint mismatches and storyboard/display failures. None was deleted or converted into a successful trial. Changed prompts/code are development interventions, not automatic production repairs.

## Current fresh smoke run

The six-case development smoke run is recorded in `evaluation/runs/engine-smoke-1793522076/report.json`. It uses four intended supported videos and two expected unsupported requests; all outcomes are retained. It is not the original four-link calculus smoke chain, a held-out selection set, or a 20-job soak.

First fresh case, `aa1c59306fa54a169ca879e487c32577`, completed all 13 stages on first attempts with three local model calls. Observed end-to-end command time was 123.66 seconds, including setup/hash checks. The generated video is 42.4 seconds, and the observed peak worker-group RSS was 8.32GiB (8,937,619,456 bytes). RSS includes shared pages and is not exact exclusive physical/Metal accounting. Individual MLX allocation counters are retained in worker responses. Frame inspection confirmed the original curve, point (3,9), tangent, a fresh checkpoint at x=4 and the answer 8. Human listening/editorial approval remains pending.

Final smoke results and any remaining failures are appended below after the run ends. Do not infer unreported cases passed.

## Readiness checks and limits

Each completed social export is checked for dimensions, H.264/yuv420p, nominal frame rate, every decoded frame's timestamp/count, AAC/48kHz, allowed duration, audio/video end agreement, intended timeline agreement, sample/frame count consistency, chronological readable caption intervals, post-encode loudness/true peak, full decode and faststart atom ordering. Rendering checks actual critical-object geometry against the safe area. Captions are laid out inside the reserved box at a fixed readable size.

Formal claim reports prove supported typed computations under their checked domains. They do not prove all natural-language narration, pedagogical interpretation or that the generated objective perfectly matches the brief. Unformalized prose stays explicitly pending human review. The topic classifier is also a fallible local model. The current graph renderer cannot represent excluded-domain points and blocks such ranges.

The supervisor checks active reel deadline, observed worker/descendant RSS, job disk quota and free-space reserve while workers run, and stops process groups on limits/cancellation. Text MLX allocations also have a hard configured limit. System-wide critical memory pressure, detailed thermal/energy behavior, swap deltas, long-batch performance and exact aggregate Metal accounting remain unmeasured; no claim that all M3 resource/soak gates passed is made.

## Remaining gates

- Human viewing with sound/muted, mathematics/semantic review, pronunciation, cover/social caption and current Instagram crop preview; **zero human approvals and zero publications**.
- The original four-concept chain has development evidence, including the specific-polynomial derivative-definition quotient plus extension limit. Arbitrary-function general proofs remain unsupported.
- Broader curriculum, advanced diagrams and claim validators beyond the rational/polynomial subset.
- Frozen comparative model selection, VideoToolbox comparison, held-out evaluation and the 20-job reliability/approval soak in BENCHMARKS.md.
- Thermal/energy/pressure qualification and real learning outcomes.
- Runtime source history and imported metadata remain local; no cleanup/publishing automation runs. Creator edit/override CLI is implemented with preservation tests; publishing-copy repair integration now passes, while narration-edit media integration remains pending. General batch/benchmark CLI is not implemented; the narrow development smoke script is not represented as those features.

These remaining gates do not erase the actual prompt-to-full-video path. They limit what can be claimed about coverage, optimization and publication readiness.

## Second development iteration

The first six-case report ended at 1/4 supported videos ready, 3/4 supported jobs failed and 2/2 unsupported jobs correctly blocked. The denominator is retained. Secant failure was blocked wrong math; cubic and limit failures were blocked graph-point references. No failed case produced an accepted final export.

ADR-013 records the response: a typed AI mathematical intent is compiled with Fraction polynomial arithmetic; independent SymPy workers validate the resulting explicit claims. Original-function plot inputs are constrained to actual evaluated coordinate refs, and tautological equality cannot stand in for a computed-result proof. The same development cases are rerun after this change. They remain development data, not held-out evidence.

Power mode, background load, ambient conditions and file-cache state were not controlled for the development timing observations. GPU core bin and energy/thermal metrics were not measured. Each text request loads its own model process; operating-system caches may be warm.

## Latest static-template denominator and editorial correction

The completed development run `evaluation/runs/engine-smoke-1793565774/report.json` has5/5 supported outputs (the original four-concept chain plus polynomial limit) and2/2 expected unsupported outcomes, with independent square/cube function/input/gold checks. Earlier failed development denominators remain preserved. This is not a frozen held-out comparison or 20-job soak.

The user returned tangent reel91b64a4329994c298dca3396a0fa8934 for changes: odd voice pauses, hard-to-follow spoken math, static visuals and missing story flow. Feedback is preserved with the exact bundle hash; the job is blocked for editorial changes. No ratings or approval were given. Technical readiness cannot satisfy this feedback.

The first continuous animation prototype90385801778e4fbfb821f897958848f4 has34.6s duration,11 word-timed visual events, exact math and 15 technical QC checks passed. It uses one speech request but two internal native Kokoro chunks. Its narration still recited notation too mechanically, so it remains development evidence rather than the accepted replacement.

The revised writer receives plain-language facts, while trusted code injects action order and refs. Intermediate calculation ASTs receive independent equality proofs. Fresh job46003cd733064bc0b77b1ab084084fcd exhausted its storyboard word budget; job674e9187f29c4c0d9baa3cb29acd7f4c exhausted attempts on formal spoken notation. The latter also exposed scope inflation into a quotient derivation and hyphenated word-budget circumvention. Their failures are retained. Per-clause quotas, plain word patterns, explicit teacher-style guidance and the tangent-versus-definition planning distinction were subsequently refined. Current sample results are recorded in WORK_STATUS; no unreported output is counted as a pass.

## Current connected-story candidate and recovery checks

[QUALITY_REVISION.md](QUALITY_REVISION.md) records the actual new 28.3s,72-word tangent reel228136b08d48457ba3089c2061cc036d: one native Kokoro chunk, 11 timed actions,9 verified formal claims,14 media checks plus rendered layout passed. The final focused suite passed41 tests and source lint. Hard word decoder quotas were removed after they caused joined words; compiler-supplied writing cues now appear immediately before each authored clause. No hand-written acceptance script was used.

All13 stages reused on exact replay without a new call/attempt/manifest. A publishing-caption edit reused 12 stages, rebuilt only the review bundle, preserved all 3 calls and the exact MP4, and retained the prior output. Both draft exports verified. This passes actual publishing-copy repair/export checks; fresh cubic narration-edit media integration subsequently passed (see evaluation/runs/story-revision/narration-edit-checks.json). The user returned the28.3s sample for slower causal teaching and conventional notation; no approval or publication. Earlier status statements above are a development history, not additional current gates or claimed successes.

## Historical causal correction — 2026-11-01

C14 requires slower pacing, conventional notation and explicit reasons/derivative naming. C16 fixes the maximum at60seconds with necessary information; C15 defers sound effects. No approval was received for the28.3s draft. At that snapshot, production authoring was paragraph-first plus exact source anchors (ADR-016); headings/actions/refs are compiler-owned. That source suite46passed in17.44s and Ruff passed. Full current native result and review state are maintained in WORK_STATUS and QUALITY_REVISION.

The cubic creator-edit integration passed with unchanged exact math and historical text-call count, upstream reuse, old-output preservation, changed voice/video and hashed contact sheets. A complete124-word causal prototype measured55.9seconds at speed0.82 but failed preview on a heading; it is not a completed video. Subsequent overlong failures remain preserved. No development sequence is a frozen benchmark denominator. Current counting includes TTS adapter requests; old3call reports were text-only.

The causal development review546f1d6773c34652bab2477e8b394ea6 now completed55.9seconds/124words/20events/28claims/two native chunks/38review frames.14media checks plus layout pass; exact frames were inspected and the MP4 shown for listening. The unchanged prior AI speech was reused with a recorded heading override, so this is not a fresh automatic-generation acceptance trial. Exact13-stage replay and12-stage reuse on accounting-only bundle refresh passed. A historical speech request was added explicitly8→9, within the12request limit. Both exact draft exports are preserved. On2026-11-02 the user responded “Pacing and explanations work” for this exact draft. This supplies no rubric scores, pronunciation/crop attestation or full approval; it does not approve other exports.

## Historical C17 automatic output — 2026-11-02

Fresh job `adb33a1838bd462da22b54bde64e3e79` completed33.833seconds/73words/11timed actions/one native chunk, with29verified formal claims,14media checks plus layout,1015decoded frames and no creator overrides. Six local adapter requests include TTS. Exact13stage replay kept files/counters unchanged; all copied draft-export hashes pass. Developer inspected29exact review frames. Source65tests and Ruff pass. This is actual local development evidence for the curriculum-stage policy, separate from the historical static/detailed-algebra and creator-edit examples above.

The supporting-mode average-rate reminder keeps graph geometry and its ratio visible together; familiar simplification is brief while full proof coverage remains. The default14Bprofile is unchanged; this run used the explicit optional30Binstruct profile. The shorter-than-preferred duration warns; hard60seconds passes. No human quality approval, frozen model-selection result, broad curriculum or reliability/thermal/energy qualification is inferred. WORK_STATUS owns exact hashes and the next review step.


## Active C18/C19 clarity correction

The exact34-second C17draft was returned for changes: concrete coherent beginner explanations and non-overlapping visuals are required; its good voice flow is preserved. No full human approval was supplied. Current source adds a concrete story route, four independently verified finite up/rate evaluations, dedicated diagram regions, sequential replacement fades and co-visible text checks. Whole-paragraph revision failures remain recorded; the concrete route now writes connected story cells joined into one speech request.85tests and Ruff passed; eight schemas were exported. The actual synthetic native geometry v2passed592text-pair checks and developer frame inspection; this is a fixture, not AI end-to-end or human learning evidence. Fresh generation status belongs in WORK_STATUS. Historical archive/test/output evidence above does not approve or qualify the new revision.

## Preserved 46-second derivative review — 2026-11-02

The revised default14Bdraft is exports/clarity-9f209bc6-v2-draft, job9f209bc62c7a425eacc7ae246e06c5b6. It is46.233seconds/113spoken words/12timed actions/30verified formal claims, with14media checks and628co-visible text-pair checks across14snapshots passed.1387frames decode at30fps; final audio is−16.13LUFS/−1.42dBTP. One continuous speech request yielded two native model chunks at unchanged voice/speed0.82. Developer inspection covered27contact-sheet frames and the exact last frame, including the corrected final caption. Predicted word timing remains an alignment estimate, not independent forced alignment or human listening proof.

The local AI authored the story on its first attempt in this job, with no creator override. A one-frame final-caption drop was caught after initial completion; v1was exported and preserved, then the trusted concat sentinel was corrected. Rebuild reused ingest/context/lesson/storyboard/validation and made one additional speech request, bringing persisted total calls to5. Its script is unchanged; its resynthesized waveform differs bytewise, so human review must use exactv2. All13stages subsequently replayed from verified caches with no new calls or changed bundle bytes. The archived 88-test source/lock hashes match that review provenance, and both preserved exports match their own manifests; current development source is newer.

Exactv2MP4 SHA256:8300469089662921e5c5263f26284a90935fd5f9d5947dde10093864d18f17bb. Review target:c551eca24bdb20c7e18419b6f499fa29f5ce38eb5eb72922f6fcec8224147fa0. Full verification:evaluation/runs/clarity-layout/verification-summary-v2.json. Failed/cancelled development attempts remain in development-attempts.json and local raw history.88source tests and Ruff pass; eight schema snapshots remain current. This is one development success, not broad reliability, model-selection/soak qualification, a learning-gain claim or human approval. The exactv2video was presented for qualitative clarity/pacing/layout review. No app, SFX, posting or paid/cloud generation was added. Full human approval/current Instagram crop and frozen selection/soak/host-pressure/thermal/energy gates remain unpassed.
