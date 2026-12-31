# Source of truth

Specification 0.1.0 · Implementation 0.2.0 in progress · Updated 2026-11-04 · Owner: user

The original proposals below remain the specification. Engine-only implementation was subsequently authorized; [ENGINE_GUIDE.md](ENGINE_GUIDE.md), [WORK_STATUS.md](WORK_STATUS.md) and [IMPLEMENTATION_EVIDENCE.md](IMPLEMENTATION_EVIDENCE.md) record actual behavior and remaining gates.

## Authority and change control

For project intent, use this order: the user's latest explicit instruction; confirmed decisions below; subsequently accepted ADRs; PRD requirements; architecture and stage contracts; milestone plans; examples. Repository instructions remain subject to the user's instructions and the execution environment's rules. Sources establish external facts, not user preferences. Examples never silently expand scope.

This package proposes a coherent implementation. It does **not** authorize installing software, downloading multi-GB weights, spending money, changing system security settings, or posting to Instagram during this documentation task. A later implementation request authorizes its stated scope. Routine reversible choices within an adopted milestone should proceed without repeated approval questions. Material scope changes, paid services, cloud processing, and public publishing need explicit authorization unless already supplied in that session.

When changing a decision, update this ledger, the relevant ADR, affected contracts/tests, and CHANGELOG together. Do not mark a proposal confirmed without user evidence. Do not overwrite a failed benchmark with an optimistic summary.

## Confirmed decisions

| ID | Status | Decision | Evidence |
|---|---|---|---|
| C01 | C | Start with Instagram math videos. | Current request; recovered conversation user messages |
| C02 | C | Eventually evolve into an enjoyable scrolling study app. | Current request; recovered videos-first/app-later message |
| C03 | C | Teach tiny linked concepts, not disconnected topic dumps. | Current request |
| C04 | C | Future learners may use optional placement and skip content. | Current request |
| C05 | C | Broad curriculum is the long-term ambition. | Current request |
| C06 | C | AI should produce the whole video. | Recovered user: AI generates the whole video; current request |
| C07 | C | Optimize for MacBook Pro M5 Pro, 48GB unified memory. | Current request; hardware configuration user-supplied |
| C08 | C | Minimize paid API use and recurring ChatGPT usage for generation. | Recovered hardware/local-generation message; current request |
| C09 | C | Prioritize quality, a solid pipeline, reproducibility, and iteration. | Current request and recovered user messages |
| C10 | C | Produce a comprehensive Codex-ready documentation package. | Original package request; delivered 0.1.0 |
| C11 | C | Proceed with the engine implementation and necessary local provisioning. | User: “okay go ahead with everything then”; subsequent engine-only direction |
| C12 | C | Finish at a math prompt producing a complete Instagram-format video; focus resources on the video engine. | Active user goal; no app implementation or app tests |
| C13 | C | Use smooth connected narration and a discovery story with progressive visuals synchronized to each spoken step. | User review of reel91b64a4329994c298dca3396a0fa8934, 2026-11-01: weird pauses, hard-to-follow spoken math and static visuals require correction |
| C14 | C | Slow the pacing; catch unconventional redundant notation; explain why each mathematical step works and explicitly name the operation, including why the derivative gives local slope. | User review of28-second revision, 2026-11-01: voice flow is much better, pacing too fast, x times x times1 is inappropriate, and learners need causal understanding rather than a recipe |
| C15 | C | Add clever movement/point-hit sound design later; keep it on the backburner for now. | User follow-up, 2026-11-01 |
| C16 | C | Keep each video within60seconds while retaining the necessary information. Do not extend or split merely to fit slower narration. | User: “lets keep it60seconds with all the info we need”, 2026-11-01 |
| C17 | C | Explain the new curricular concepts and their reasons at the expected entry stage. Use familiar supporting algebra and simplification briefly; do not explain every operation in depth. Infer reasonable prerequisite knowledge, without claiming measured student mastery. This clarifies C14's explanation depth. | User clarification, 2026-11-02: explain what the curriculum is teaching; simplification need not be explained in depth; consider what a student would know upon reaching the topic |
| C18 | C | Use a more beginner-friendly, concrete and coherent explanation. Show what the quantities mean and why the steps connect before naming technical terms. Preserve the good voice flow. | User review of exact34-second draft adb33a18,2026-11-02: clarity is missing; narration is words/math/Manim terms without meaning; voice flow is good |
| C19 | C | Prevent overlapping elements and use the available screen space instead of squeezing graph, labels and equations together. | Same exact-draft review,2026-11-02: overlapping elements and unused space |
| C20 | C | Narration must sound human and natural, and a bit more professional. Of the recorded samples, use voice A. | User sample reviews, 2026-12-31: “make sure the voice is human”; “they need to be a bit more professional”; “voice a is a lot better” |

The current explanation-depth policy is [TEACHING_POLICY.md](TEACHING_POLICY.md). Detailed algebra is appropriate when it is the lesson target or explicitly requested, rather than required in every calculus reel.

“AI produces the whole video” means automated drafting of pedagogy, script, storyboard, narration, animation instructions, captions, and assembled media from a topic/brief. It does not imply an unreviewed public upload, unconstrained code execution, or AI-generated pixel video. Deterministic compilation of AI-selected visual instructions is compatible with this requirement. The proposed implementation of that interpretation is P03.

## Proposed choices and implementation adoption

P01–P07, P09 and the measured native-boundary approach in P10 have been adopted for the authorized engine scope. This adopts implementation choices, not a benchmark or human approval result. P08 remains the proposed pilot chain. Its specific-polynomial derivative-definition path has run; arbitrary-function/general-theorem coverage remains unavailable. The latest editorial priority is C13; older technical passes do not establish its acceptance. See ADRS for the exact chosen versions and limitations.

## Original proposed choices

| ID | Status | Recommendation | Revisit when |
|---|---|---|---|
| P01 | P | Python CLI first, versioned JSON contracts, SQLite job index, local artifact files. | A validated workflow needs a review UI |
| P02 | P | MLX/MLX-LM for text; benchmark verified Qwen candidates before selecting a production model. | Evidence favors another local runtime/model |
| P03 | P | AI emits constrained scene JSON; trusted compiler emits Manim Community scenes. No arbitrary model Python. | Template coverage demonstrably blocks important pedagogy |
| P04 | P | Kokoro-82M through MLX-Audio as the first local TTS candidate. Replaced as the default by voice A (C20, ADR-035); its profile stays available. | Pronunciation, dependency, rights, or speed gates fail |
| P05 | P | Manim Cairo baseline; FFmpeg composition; VideoToolbox encoding candidate. | Measured alternative improves qualified outputs |
| P06 | P | All runtime network denied; no cloud adapter or automatic cloud fallback in v0.1. | User explicitly changes cost/privacy policy |
| P07 | P | Human review before publish-ready approval; manual Instagram upload. | User explicitly authorizes a publishing integration |
| P08 | P | First chain: secant slope → tangent intuition → derivative definition → power-rule example. | User selects another pilot chain |
| P09 | P | English narration and captions, one licensed preset voice, no music initially. | Pilot evidence justifies another language/style |
| P10 | P | Local OS-enforced sandbox prototype must pass deny tests before unattended generated-content rendering. | Native isolation proves infeasible; choose another isolated runner explicitly |

## Canonical defaults

These were proposed v0.1 defaults, subsequently adopted for the engine where implemented. C14 revises the preferred pacing target to35–55seconds; the hard15–60second range remains. They are defined here once; other files refer to their keys. Future configuration may override editorial defaults, but changes must be recorded in each run manifest. Hard safety/quality gates cannot be bypassed by a model response.

| Key | Proposed value | Meaning |
|---|---|---|
| `budget.generation_api_usd` | 0 | No paid API calls during generation |
| `language` | en-US | First release only |
| `teaching.algebra_role` | infer from objective/audience | Supporting algebra normally stays brief in calculus; explicit algebra targets retain detailed explanation. Assumptions are proposals, not assessed mastery (C17) |
| `teaching.explanation_style` | concrete_beginner | Production compiler choice; old records retain concept_first compatibility |
| `teaching.derivative_focus` | infer from original brief | Ordinary explanations use local meaning; named rule explanations use bounded rule reasoning, direct calculations use rule application, and symbolic displays use definition. Trusted proof methods preserve the requested function/operation (ADR-033–034). |
| `teaching.words_target_concrete` | 105–120 | Meaning-first beginner guidance; measured duration controls readiness |
| `teaching.words_target_support` | 90–110 | Legacy concept-first guidance using familiar algebra; actual duration controls readiness |
| `teaching.words_target_algebra` | 105–120 | Guidance when algebra itself is a learning target; schema density ceiling remains135words |
| `timing.final_reading_hold_s` | 1.5 | Quiet final answer/caption hold; counts toward the same60-second maximum |
| `speech.speed` | 1.0 voice A; 0.82 Kokoro | Voice A has no speed control, so 1.0 is required. 0.82 is the Kokoro profile after C14; raw speed is a model parameter, not an independently measured words-per-minute guarantee |
| `video.final` | 1080×1920, 9:16, 30 fps CFR | Product export preset; not a claim about every current platform rule |
| `video.preview` | 540×960, 30 fps CFR | Fast layout review |
| `video.duration_target_s` | 35–55 | One concept, including the checkpoint pause |
| `video.duration_allowed_s` | 15–60 | Outside target warns; outside allowed blocks readiness |
| `video.codec` | H.264, yuv420p, MP4, faststart | Compatibility preset |
| `audio.export` | AAC, 48kHz, 160kb/s | TTS may originate at another sample rate |
| `audio.loudness` | −16 LUFS integrated ±1; true peak ≤−1 dBTP | Product target checked after normalization/encoding |
| `layout.critical_box_px` | x=72…900, y=240…1500 | Conservative design rectangle at final resolution; validate in current Instagram UI |
| `layout.concrete_text_box_px` | x=72…900, y=240…1235 | Dedicated concrete-diagram text region, above reserved captions |
| `layout.co_visible_text_gap_px` | 14 | Minimum separation between settled diagram text/math boxes on at least one axis |
| `layout.caption_box_px` | x=90…900, y=1240…1480 | Captions have reserved space; scale boxes for preview |
| `layout.min_body_px` | 48 | Final-resolution body/caption floor; math may need more |
| `jobs.active` | 1 | Serial stages by default, one heavy worker |
| `memory.worker_soft_gib` | 24 | Candidate scheduling budget, not OS-wide memory cap |
| `memory.worker_hard_gib` | 30 | Aggregate active worker budget enforced by supervisor where observable |
| `disk.min_free_gib` | 30 | Minimum runtime free space; provisioning additionally checks actual asset sizes |
| `limits.reel_wall_s` | 1800 | Operational ceiling, separate from speed target |
| `limits.stage_attempts` | 3 total | Initial attempt plus at most two repairs/retries per stage |
| `limits.model_calls_per_reel` | 12 | Global ceiling across all stages, including repairs |
| `limits.model_input_tokens` | 8192 | Per call including instructions and history; capability-checked |
| `limits.model_output_tokens` | 2048 | Per call, reasoning included; explicit truncation handling |
| `limits.symbolic_check_s` | 10 | Per claim in killable process |
| `limits.reel_work_gib` | 5 | Per-job temporary/artifact quota, not shared models |
| `limits.batch_attempts` | 20 | Maximum requested jobs in one v0.1 batch |
| `retention.failed_days` | 14 | Default clean-up eligibility, not automatic deletion of published assets |
| `retention.approved` | preserve | Keep publication bundles and provenance |

Stage deadlines are specified in PIPELINE; retries are bounded by stage attempts, call budget, and the reel wall ceiling simultaneously. Hitting any ceiling stops automatic work and preserves diagnostics. The memory budget refers to summed process footprints/MLX allocations with caveats in BENCHMARKS, not a promise that a Python setting isolates all native allocations.

## Hypotheses and unknowns

| ID | Status | Question / proposed hypothesis | Resolution |
|---|---|---|---|
| H01 | H | Tiny visual lessons can make study feel inviting without sacrificing depth. | Observe learner checkpoints/transfer and voluntary use |
| H02 | H | An 8B/14B quantized text model plus deterministic checks can draft useful reels. | Frozen quality benchmark, real local inference |
| H03 | H | Structured scene templates reduce repair cost without making videos monotonous. | Compare qualification rate and visual reviews |
| H04 | H | VideoToolbox improves export time/energy at acceptable math-text quality. | Encode same master both ways and blind-review crops |
| U01 | U | User's exact CPU/GPU bin, screen size, macOS build, storage/free space, power mode. | Read-only M0 doctor; do not infer from memory capacity |
| U02 | U | Best model/runtime versions, thermal behavior, throughput, and sustainable batch size. | M2/M3 host benchmark; no numbers claimed today |
| U03 | U | Voice pronunciation and bundled language/phonemizer dependencies offline. | Offline TTS sentence suite |
| U04 | U | Current Instagram UI crops, upload path limits, account eligibility, AI disclosure controls. | Manual account-specific preflight before first publication |
| U05 | U | Secure native runner compatibility with Manim, TeX, and Metal on this OS. | M1 isolation spike with attack tests |
| U06 | U | Approved brand, exact launch syllabus, cadence, and external content licenses. | User selection; use working labels and original examples meanwhile |

## Provenance limits

The referenced chat is [Identify Manim Library](chatgpt-conversation://6adef5e5-210c-83ea-ac8f-354b7124b214). The retrieval returned five recent user messages and assistant reference placeholders, with no older-page cursor. No readable assistant plan was recovered. This package does not pretend to reproduce missing assistant advice. The current request explicitly supplies the other confirmed product requirements.

Prior local tutoring work informed two general safeguards: prove inference on a host with Metal, and distinguish educational evidence from synthetic test success. Its timings, cache revision, project files, and tests were not adopted as evidence for this engine. External fact checks and their limits are recorded in SOURCES.
