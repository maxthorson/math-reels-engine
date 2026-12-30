# Acceptance criteria and requirement traceability

Implementation update, 2026-11-01: this file preserves the specification/protocol. Current measured results and unpassed gates are recorded in [IMPLEMENTATION_EVIDENCE.md](IMPLEMENTATION_EVIDENCE.md); the original requirements below define the release gates.
Status: gate specification. Actual foundation/media/AI evidence exists; gate-by-gate completeness remains limited as recorded in IMPLEMENTATION_EVIDENCE.md. The original four-concept chain has development automated evidence; human approval, comparative selection and soak are not passed.

SOURCE_OF_TRUTH owns configuration defaults, DATA_CONTRACTS owns schema bounds, PIPELINE owns stage behavior, and BENCHMARKS owns trial counts/performance targets. A gate passes only with an actual report referencing exact input/output versions. `not_tested`, `unavailable` and `skipped` are not passes.

## Gate catalog

| Gate | Requirement IDs | Test / acceptance evidence | Milestone |
|---|---|---|---|
| G01 Contracts | R02, R03, R13, R19, R20 | Strict schemas; valid fixture accepted; unknown/unsafe fields, missing IDs, cycles and dangling prerequisites rejected; export/import preserves content | M0 core; M2 full content export |
| G02 Formal math | R05 | Independent gold answers; correct claims verify; false claims reject; domain errors and unsupported inputs never verify; timeout yields unknown | M0 equality/evaluation; M2 supported calculus |
| G03 Persistence | R09, R10, R11, R18 | Atomic artifacts, hashes, transactional budgets, interrupted-stage recovery, selective invalidation, immutable approved ancestors | M0 foundation; M2 full DAG |
| G04 Host inventory | R14, R15 | Read-only doctor with actual/unknown facts; no installs, downloads or sensitive identifiers | M0 |
| G05 Isolation | R08, R09 | Actual deny/allow matrix on target OS/toolchain; network and unrelated canaries blocked; permitted generation works; no unrestricted retry | M1 media; M2 inference/TTS |
| G06 Deterministic media | R04, R07, R11 | Frozen original fixture produces real narrated preview/final MP4 plus required sidecars; render replay within declared tolerance | M1 |
| G07 Local AI authoring | R01, R02, R03, R06, R08 | All four smoke concepts processed from brief with real local planner/TTS, no hand-written per-reel script, no cloud fallback/download; failures recorded | M2 |
| G08 Budget/failure behavior | R09, R10, R17 | Attempt/call/wall/disk/pressure limits stop work; cancellation kills descendants; exhausted jobs do not loop or block the queue | M0 core counters; M2/M3 actual workers |
| G09 Media QC | R04, R06, R07 | Per-output technical, timing, caption, layout and decode checks below | M1 onward |
| G10 Editorial approval | R03, R05, R06, R12, R16 | Human reviews exact final media/transcript/social assets; rubric and math pass; artifact change invalidates approval | M1 fixture; M2 production |
| G11 Benchmark selection | R14 | Frozen development/held-out comparisons, chosen profile ADR, raw failures and host evidence; speed claims labeled measured or unmeasured | M3 |
| G12 Production soak | R09, R10, R14, R17 | BENCHMARKS hard gates, 20 jobs, full denominators and recovery tests | M3 |
| G13 Publication package | R12, R13, R16 | Exact approved media/cover/caption, concept/series/next metadata, rights/source notes, destination metadata separate | M2 export; M4 actual upload |
| G14 Portability | R13, R19, R20 | Clean master/transcript/caption/checkpoint export roundtrip; primary keys independent of Instagram; skip/watch not equated with mastery | M0 schema intentions; M2 actual export |

## Per-reel automated readiness

A production job can become `ready_for_review` only when all of these are true:

- Every required stage succeeded or reused a hash-verified successful result; no incomplete required artifact.
- All supported formal claims are verified with explicit domain/assumption checks. False/unknown/unsupported/error results block readiness. Claim coverage is complete at the structural level; narrative reasoning is clearly flagged for human review.
- The manifest identifies actual local AI and TTS backends, immutable model/voice assets, prompts/templates/settings, environment and config. Fixture mode is clearly separate.
- Isolation is available and the current runtime/toolchain has valid test evidence; no policy violation or hidden network request occurred.
- Global/stage budgets were respected and outputs were produced in permitted paths.
- Required media/QC/sidecars exist, hashes match, and technical checks below pass.

Human editorial and semantic review is still pending at this state. A coverage checker cannot establish that the transcript makes no extra unlisted claim.

## Media checks

| Check | Proposed acceptance |
|---|---|
| Container/video | Final preset from SOURCE_OF_TRUTH; actual decoded dimensions, H.264/yuv420p, 30 fps CFR MP4, appropriate faststart structure |
| Duration | Inside configured allowed range; outside target range is a visible warning requiring review |
| Audio | Complete narration; AAC at 48kHz and configured target bitrate; actual bitrate/encoder recorded rather than byte-exact assumptions |
| Loudness/peaks | Post-encode measured integrated loudness and true peak within canonical target; no audible clipping |
| Timeline | No omitted segment; padded/resampled audio and video intended ends differ by ≤1 frame; measured container discrepancy ≤100 ms or investigate/block |
| Captions | Match intended spoken segments, no missing final words, valid chronological intervals, ≤2 readable lines, inside reserved box |
| Layout | Critical text/math inside configured rectangle, body/caption size at least configured floor, no equation/caption collisions or clipped glyphs |
| Contrast/accessibility | Proposed text contrast ≥4.5:1 against local background; sufficient visual labels without color-only meaning; no rapid flashing; human checks overall readability |
| Animation | No unintended blank frames/transitions, labels remain attached to the intended mathematical objects, domain exclusions visible where needed |
| Decode | Full export decodes without errors; metadata alone is insufficient |
| Bundle | Clean master, social MP4, cover, WAV, SRT/VTT, descriptive transcript, lesson/storyboard, claim report, QC, review materials and manifest |

Automated blank-frame or collision detection can produce false positives; any explicit waiver is human-reviewed, justified, versioned and limited to a known visual warning. It cannot waive mathematical failure, failed decoding, isolation or missing required content.

## Human approval

Reviewer watches the final burned-caption export with sound and muted; inspects clean master and cover as needed; compares every displayed/spoken mathematical claim with evidence; checks the objective, misconception, checkpoint, domain honesty, pronunciation and next link. Apply the BENCHMARKS rubric: each scored category ≥4/5, correctness pass, no unresolved math issue.

The ReviewRecord binds the lesson revision, validation report, final media, cover and social caption hashes. An edit to any reviewed target requires fresh review for the changed bundle. CLI success, model self-critique or an old approval cannot substitute for this record.

## Milestone release matrix

| Stage | May claim | Must not claim |
|---|---|---|
| Documentation delivery | Complete proposed source-of-truth and verified research references | Engine implemented or hardware benchmarked |
| M0 | Working foundation and checkpointed validated fixture | Complete video engine, AI generation, secure sandbox |
| M1 | Narrated deterministic media path and tested isolation scope | Whole-video local AI authoring if planner not used |
| M2 | Real local whole-video draft generation on smoke chain | Broad curriculum reliability or optimized performance without M3 |
| M3 | Measured selected profile and supported-subset reliability | Universal correctness, broad learning gains, all curricula covered |
| M4 | Approved exports and actually recorded publications | Upload success or engagement that was not observed |

## M0 completion evidence

At minimum retain: test/lint output; dependency lock; implemented schema snapshots; doctor JSON; fresh secant fixture job with correct/incorrect math results; resumed job with unchanged successful-artifact hashes and non-reset counters; injected crash/orphan/missing-file reconciliation results; path traversal rejection; capability report showing rendering/inference/isolation unavailable. No media artifact or readiness status may be fabricated.

See [TESTING.md](TESTING.md) for how to generate meaningful evidence and [templates/REVIEW_AND_BENCHMARK.md](templates/REVIEW_AND_BENCHMARK.md) for review records.

## User editorial correction — 2026-11-01

C13 requires a discovery story: a meaningful starting question, successive visible steps toward its answer, and one focused takeaway. Speech must be connected and naturally paced; captions must not create TTS cuts. Every spoken mathematical action should have a matching progressive visual change, including intermediate arithmetic. Static frames plus notation recitation fail this requirement even if technical QC passes. Inspect actual cue times and motion, then have the user watch with sound/muted. Predicted word timestamps and a chunk count alone cannot pass the listening/teaching gate. The first reviewed static reel was returned for changes; no score or approval may be inferred from the user's qualitative feedback.

## C17 editorial criterion

The reviewable teaching plan identifies proposed entry knowledge, the new concept and necessary reminders. Explain the new concept's reasons at that stage; familiar supporting simplification may be brief and visible. Detailed algebra is required when algebra is the target or the audience brief requests it. Do not equate shorter narration with less mathematical validation: all formal claims must still pass. Audience assumptions, visual correspondence and conceptual clarity require review of the actual video. See TEACHING_POLICY.md. A qualitative pacing/explanation response does not supply missing rubric scores or full exact-export approval.

## C18/C19 editorial and geometry criteria

The exact 34-second draft was rejected for unclear explanations and overlapping elements; good voice flow was affirmed. A replacement must explain quantities and the purpose of each new step in concrete, coherent language before introducing terminology, while using reasonable curriculum prerequisites. No unexplained animation-tool terms or formula recital substitute for meaning. Preserve connected voice flow and the 60-second hard limit.

Pass automated text geometry only when every recorded simultaneously visible text/math box is inside its designated region and each pair has at least 14 pixels separation at canonical 1080 width. Use sequential replacement fades. Inspect actual frames as well: intentional graph-vector intersections are outside this text check, and text geometry alone cannot establish teaching clarity. New human approval must reference the replacement export; earlier pacing approval cannot transfer.
