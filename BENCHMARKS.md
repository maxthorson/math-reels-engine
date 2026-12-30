# Benchmark and model-selection protocol

Implementation update, 2026-11-01: this file preserves the specification/protocol. Current measured results and unpassed gates are recorded in [IMPLEMENTATION_EVIDENCE.md](IMPLEMENTATION_EVIDENCE.md); the original requirements below define the release gates.
Status: proposed selection/soak protocol and targets. **Development smoke measurements now exist** in IMPLEMENTATION_EVIDENCE.md. The comparison/soak result cells below remain unmeasured; they are not populated from development smoke.

## Questions to answer

Can the specified Mac produce mathematically sound, watchable complete reels offline? Which local model/profile produces qualified reels with the least elapsed time and creator effort? Which stage is the bottleneck? Does a faster encoder or larger model improve the complete workflow?

Use **time and cost per qualified reel**, not tokens/second alone. Keep content quality, pipeline completion, publication approval and educational evidence as separate columns.

## Frozen datasets

| Set | Size | Purpose |
|---|---:|---|
| Smoke | 4 linked calculus concepts | Runtime/setup, schema and end-to-end basic path |
| Development | 24 briefs | Prompt/renderer tuning and initial candidate comparison |
| Held-out | 12 different briefs | Model/prompt selection confirmation, kept out of tuning |
| Soak | 20 jobs | Frozen chosen profile, reliability and sustainable resource use |
| Adversarial | At least 20 focused cases | Wrong math, unsafe input, graph/parse/resource failures; never mixed into quality denominator |

Development distribution: 8 algebra/function briefs, 8 calculus briefs, 4 geometry briefs, 4 probability/statistics briefs. Broader domains test decomposition and honest unsupported-claim handling; v0.1 must **not** silently treat them as supported by the initial calculus validator. Score supported auto-production cases separately from explicit unsupported returns. The initial held-out production comparison uses 12 briefs within the supported algebra/polynomial-calculus subset. Record the support label before running each case.

Soak jobs are newly frozen supported briefs/variants distinct from held-out selection outputs. Publish dataset IDs, versions, answer-key hashes and category counts. Author expected mathematical answers independently from the generator; a generator-created answer key is not an independent benchmark. If only one person can review, report that limitation.

## Comparison budget

Initial text comparison: 24 development briefs × 2 model candidates × 2 fixed seeds = **96 draft trials**. Report each category/support label and both first-attempt and after-repair results. Do not render all invalid drafts.

Select provisional profiles using development results. Confirm both leading candidates on 12 held-out supported briefs × 2 seeds = **24 draft trials per candidate (48 total)**. Review blinded/randomized outputs; then render end-to-end the chosen candidate's 24 held-out trials that pass pre-render gates. Do not hide nonpassing cases or replace them with easier briefs. If prompts change after seeing held-out errors, create a new held-out set for a clean claim.

Only expand to the coder or newer multimodal candidate if the baseline has an identifiable deficiency. Download cost and reviewer time are real budgets. This is a personal production engine, not a leaderboard exercise.

Benchmark suites larger than the canonical batch limit are dispatched as recorded chunks of at most that many jobs, keeping the overall frozen dataset and failure denominator intact. A benchmark command is not permission to bypass per-job budgets or serial heavy-worker scheduling.

## Host conditions and measurement

Record chip/CPU/GPU bin, RAM bytes, chassis if known, macOS build, Python architecture/version, exact worker locks, model revision/quantization and chat-template hash, plugged-in/battery state, power mode, ambient conditions if known, background load and free disk. Avoid serial numbers.

Run plugged in under a consistent power mode. Disable no system protections. Measure idle baseline; complete one warm-up not included in main results. Separate model load, prompt processing, generation, speech, scene render and encode. Test cold start and warm worker separately. Randomize candidate order to reduce heat/order bias.

For a 45-second reference scene, compare preview/final resolutions, Cairo settings, software H.264 and VideoToolbox. Reuse the exact same audio/video master for encoder comparisons. Confirm installed encoders with local capability probes; FFmpeg build features vary. Compare visible math/text artifacts and output size as well as time. Quality settings are not numerically interchangeable across encoders.

Capture process/child footprint and any MLX peak allocation counters, host memory pressure and swap delta over a fixed interval. State sampling interval (proposed 0.5 s) and which allocations counters include. Avoid adding RSS values as if shared Metal pages were unambiguously exclusive. If accounting is incomplete, report it. Supervisor uses conservative aggregate observations and pressure signals, not an unproven exact memory cap.

Use power/thermal tools only when available and appropriately authorized; record `not_available` otherwise. Do not require elevated power telemetry for basic qualification. Record elapsed time and power source even when energy in joules is unavailable. Treat sleep/OS interference as censored runs with an explanation, not simply remove slow samples.

## Metrics and formulas

| Metric | Definition |
|---|---|
| First-pass schema rate | Valid JSON/schema on first model attempt ÷ all draft trials |
| Formal-claim pass rate | Verified supported claims ÷ supported claims, plus per-lesson all-pass rate |
| Automatic readiness rate | Jobs reaching ready_for_review within budgets ÷ all intended production jobs |
| Human approval rate | Approved exact exports ÷ all intended production jobs |
| Qualified production throughput | Approved reels ÷ total batch elapsed hours |
| Creator throughput | Approved reels ÷ active creator review/repair hours |
| Repair overhead | Attempts/calls/time beyond first successful route; include exhausted jobs |
| Render factor | Render+assembly seconds ÷ final video seconds |
| TTS real-time factor | TTS elapsed seconds ÷ generated audio seconds; lower is faster |
| Generation rate | Output tokens/s, separately from prompt tokens/s, including settings |
| API spend | Actual generation API charges; must be 0 for v0.1 |
| Energy/output | Measured energy ÷ qualified output, if telemetry exists |

Report sample count, median, p95 and range for elapsed/resource metrics, plus all failures. Use a stated percentile method (proposed nearest rank); p95 on 20 samples is descriptive and coarse, not a service guarantee. Summaries link to raw per-stage/per-attempt JSONL and quality records.

## Quality rubric

Blind-review each production candidate for mathematical correctness/domain honesty (pass/fail, any error blocks), conceptual clarity (1–5), visual usefulness (1–5), narration/caption quality (1–5), and atomic objective fit (1–5). Proposed approval floor: every scored category ≥4/5, all hard checks pass, no unresolved mathematical issue. Keep rubric anchors: 1 unusable, 3 understandable but substantial repair, 4 publishable with at most minor polish, 5 especially clear. Log disagreements rather than averaging away a correctness objection.

Second-model critique can flag issues but does not replace independent checks or reviewer judgments. A benchmark with only synthetic prompts and one reviewer establishes local production evidence, not real student learning gains.

## Proposed M3 gates

| Gate | Proposed target | Hard / advisory |
|---|---|---|
| Runtime internet requests/API spend | 0 / $0 | Hard |
| Wrong/unresolved formal math in ready outputs | 0 | Hard; false-ready result requires investigation |
| Readiness in 20-job soak | ≥18/20 within configured budgets | Hard reliability gate |
| Human approval in 20-job soak | ≥16/20 | Hard editorial/production gate |
| Export QC | Every ready output passes ACCEPTANCE_CRITERIA | Hard |
| Peak active worker footprint | Does not exceed canonical hard budget without termination; no sustained critical pressure | Hard safety behavior, with accounting limitations disclosed |
| End-to-end p50 for a 20–45 s reel | ≤5 min | Advisory speed target until baseline measured |
| End-to-end p95 for a 20–45 s reel | ≤10 min | Advisory speed target until baseline measured |
| Active creator time per approved reel | Median ≤2 min | Advisory workflow target |
| Crash/cancel recovery | All injected recovery cases pass | Hard |

The operational reel ceiling remains 30 minutes even if speed targets are missed. Missing an advisory target requires a bottleneck report and explicit performance status, not a false claim of optimization; it does not justify relaxing correctness. Record separate launch judgment if speed is unsustainable.

## Soak and regression

Run 20 sequential jobs with selected profile, no silent manual fixes, no artificial cooldown inserted only to improve published metrics. Record thermal/pressure and per-job slowdowns; if cooldown is part of production policy, benchmark and disclose it. Add cold restart and cancellation tests separately so reliability failures are not obscured by the performance batch.

For updates, compare to the prior frozen profile on the same supported regression set. Proposed warning thresholds: >15% median elapsed regression, >10% observed footprint increase, or any lowered quality score/extra false-ready output. Differences require investigation, not automatic rejection when quality substantially improves. Every correctness regression blocks promotion.

## Initial results table

| Profile | Host smoke | Draft quality | E2E median/p95 | Peak footprint | Approved/jobs | Status |
|---|---|---|---|---|---|---|
| Qwen3-8B MLX 4-bit | not_measured | not_measured | not_measured | not_measured | not_measured | candidate |
| Qwen3-14B MLX 4-bit | not_measured | not_measured | not_measured | not_measured | not_measured | candidate |
| Kokoro MLX TTS | not_measured | not_measured | not_measured | not_measured | n/a | candidate |
| Cairo + software H.264 | not_measured | n/a | not_measured | not_measured | not_measured | baseline candidate |
| Cairo + VideoToolbox | not_measured | n/a | not_measured | not_measured | not_measured | challenger |

Use templates/REVIEW_AND_BENCHMARK.md for the actual selection report, including rejected candidates and the reason for choosing a profile.

## Prepared selection inputs — 2026-11-02

`evaluation/suites/selection-v1` now freezes24development briefs (8algebra/functions,8calculus,4geometry,4probability/statistics) and12distinct supported held-out briefs, with separate prompt and gold files, protocol metadata and SHA-256 checksums. Geometry/probability cases expect honest unsupported returns. The local production generator receives only a prompt and case ID, never the answer key or expected-support label.21explicit numerical keys were cross-checked with an independent SymPy calculation; keys are developer AI-assisted, not human-signed or production-Qwen-generated. Identity-form/teaching fidelity still requires the normal independent content review, not just coefficient equality.

No formal selection trial has run on these sets.96development and48held-out draft trials remain planned, with fixed seeds42/4242and randomized-order seed17. Already-provisioned14Band30Binstruct are the planned comparison candidates after documented8Bdevelopment failures; no new weights are downloaded. Engine/source/profile freezing, blinded human review, proper held-out use, rendering and20-job soak remain unpassed. The current seven-case engineering smoke is a separate development check and cannot populate those denominators.
