# Local Math Reels Engine

Engine **0.2.0** · Specification **0.1.0** · Updated **2026-11-02**

A local math prompt becomes a complete narrated, animated, captioned Instagram-format video on the configured MacBook Pro M5 Pro with 48GB memory. The current scope is the video engine; the scrolling study app remains a future product direction.

Start with [ENGINE_GUIDE.md](ENGINE_GUIDE.md) for generation, review, export, resume and cancellation. Read [SETUP.md](SETUP.md) only to recreate the environment. The latest narration/animation correction and exact review sample are recorded in [QUALITY_REVISION.md](QUALITY_REVISION.md). See [IMPLEMENTATION_EVIDENCE.md](IMPLEMENTATION_EVIDENCE.md) and [WORK_STATUS.md](WORK_STATUS.md) for actual verification and remaining limits.

```sh
./run.sh generate --prompt "Explain derivatives as the slope of x squared, with a numerical example and one new tiny practice question."
```

Default: pinned Qwen3-14B 4-bit / MLX-LM, Qwen3-TTS “voice A” / MLX-Audio with a local Whisper word check, trusted Manim Cairo templates and FFmpeg. Generation workers are network-denied, no paid generation API is used, and missing assets fail locally. Setup/downloads and manual publishing remain separate operations.

AI authors the math plan, script, storyboard, narration and social caption. Trusted code validates exact supported mathematics and compiles the visuals. Initial support covers exact rational/polynomial concepts and supported polynomial calculus; broad curriculum is not implemented. Unsupported subjects are reported explicitly.

A successful command produces an MP4, clean master, cover, audio, captions, transcripts, lesson/checkpoint metadata and reports in `state/JOB_ID/output/`. `ready_for_review` means automated checks passed; human mathematics, pronunciation, pedagogy and current Instagram crop review remain required before publication. No account action or public posting is performed.

The project began as a comprehensive planning package. The original versioned 0.1.0 ZIP remains a historical documentation snapshot. User authorization subsequently expanded work to the engine-only prompt-to-video finish line. Historical “proposed” sections describe the specification and future gates; they do not override current measured implementation evidence.

## Example videos

See [examples/](examples/README.md) for a few current draft videos made by the engine.

## Package map

| File | Purpose |
|---|---|
| [SOURCE_OF_TRUTH.md](SOURCE_OF_TRUTH.md) | Decision ledger, precedence, defaults, uncertainty |
| [MISSION_AND_VISION.md](MISSION_AND_VISION.md) | Mission, product principles, later app experience |
| [PRD.md](PRD.md) | Users, workflows, requirements, scope and non-goals |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Components, interfaces, persistence and reproducibility |
| [PIPELINE.md](PIPELINE.md) | Decomposition, storyboard, math, speech, Manim, FFmpeg, retries/checkpoints |
| [SECURITY_AND_OFFLINE.md](SECURITY_AND_OFFLINE.md) | Provisioning/runtime separation, sandbox feasibility and threat model |
| [MODELS_AND_HARDWARE.md](MODELS_AND_HARDWARE.md) | Verified candidates, selection and M5 optimization |
| [BENCHMARKS.md](BENCHMARKS.md) | Quality-first comparisons, hardware measurements and soak gates |
| [CURRICULUM_AND_APP.md](CURRICULUM_AND_APP.md) | Concept graph, broad curriculum metadata and app compatibility |
| [DATA_CONTRACTS.md](DATA_CONTRACTS.md) | Versioned records, bounded math/scene data and invariants |
| [SOCIAL_PUBLISHING.md](SOCIAL_PUBLISHING.md) | Instagram series, export/review/publishing flow and observations |
| [REPOSITORY.md](REPOSITORY.md) | Intended source tree, environments and milestone-specific CLI |
| [ROADMAP.md](ROADMAP.md) | M0–M4 deliverables and exit gates |
| [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md) | Requirement-to-gate mapping and release definitions |
| [TESTING.md](TESTING.md) | Independent fixtures, meaningful tests and failure injection |
| [RISKS.md](RISKS.md) | Risk register, responses and incident handling |
| [ADRS.md](ADRS.md) | Original proposals and adopted implementation ADRs |
| [OPERATIONS.md](OPERATIONS.md) | Setup, generation, repair, retention and handoff |
| [AGENTS.md](AGENTS.md) | Durable instructions for future Codex work |
| [CONTINUE_CODEX_PROMPT.md](CONTINUE_CODEX_PROMPT.md) | Precise current engine-only continuation prompt |
| [INITIAL_CODEX_PROMPT.md](INITIAL_CODEX_PROMPT.md) | Precise bounded first implementation task |
| [SOURCES.md](SOURCES.md) | Primary-source evidence and retrieval/verification limits |
| [CHANGELOG.md](CHANGELOG.md) | Actual package changes |
| [WORK_STATUS.md](WORK_STATUS.md) | Current implementation checkpoint and actual feedback |
| [TEACHING_POLICY.md](TEACHING_POLICY.md) | Curriculum-stage assumptions and explanation depth |
| [DOCUMENTATION_QA.md](DOCUMENTATION_QA.md) | Actual package checks and remaining real-world gates |
| [templates/LESSON_EXAMPLE.md](templates/LESSON_EXAMPLE.md) | Original secant-slope fixture and storyboard example |
| [templates/REVIEW_AND_BENCHMARK.md](templates/REVIEW_AND_BENCHMARK.md) | Reusable review, evaluation and publication records |

## Authority and evidence

[SOURCE_OF_TRUTH.md](SOURCE_OF_TRUTH.md) preserves confirmed product decisions, adopted implementation choices, proposals and unknowns. [AGENTS.md](AGENTS.md) instructs future Codex work. [INITIAL_CODEX_PROMPT.md](INITIAL_CODEX_PROMPT.md) is the historical M0 prompt, not the current implementation limit.

Model/runtime compatibility on this host is supported by actual local execution, rather than model-card inference alone. The 14B default is provisional development selection. The full comparative benchmark, 20-job soak, human approval rates, thermal/energy measurements and learning outcomes remain unmeasured. See the evidence report; do not infer production reliability from smoke tests.
