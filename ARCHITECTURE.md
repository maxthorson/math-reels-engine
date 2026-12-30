# Architecture

Status: proposed design (ADRs 001–010). No component exists yet.

## System boundary

One local Python coordinator owns a queue, versioned artifacts, and review status. Short-lived or bounded resident workers perform MLX inference, symbolic checks, speech, rendering, and encoding. The coordinator is the only writer of the job index. Models return data, never tool calls or executable source. An installation path is separate from the offline runtime.

```mermaid
flowchart TD
  A[Concept brief + curriculum snapshot] --> B[Local planner: lesson + storyboard JSON]
  B --> C[Schema and math gates]
  C --> D[Local TTS: measured segments]
  D --> E[Timing resolver + trusted Manim compiler]
  E --> F[Isolated preview and final render]
  F --> G[FFmpeg assembly + captions + media QC]
  G --> H[Local review bundle]
  H --> I[Human approval of artifact hash]
  I --> J[Manual Instagram upload]
  K[(SQLite job index + immutable artifacts)] --- B
  K --- G
  K --- H
```

The later app consumes exported content; it is not inside the v0.1 runtime. Instagram is a destination, not a dependency of lesson generation.

## Components and contracts

| Component | Input | Output | Authority |
|---|---|---|---|
| CLI/coordinator | User command, validated config | Job transitions, reports | Can schedule; cannot fabricate pass results |
| Curriculum store | Versioned concept/edge data | Frozen prerequisite slice | Human-curated or explicitly reviewed graph |
| Planner adapter | Brief, context, schema, bounded prompt | LessonPlan, StoryboardDraft | Proposes content only |
| Validator | Typed math AST, assumptions, claims | Per-claim evidence and verdict | Trusted checks; cannot infer all teaching quality |
| TTS adapter | Spoken segments, voice snapshot | Audio segments, exact sample counts | No automatic online fallback |
| Timeline resolver | Measured audio, holds, caption segments | Integer-frame timeline | Deterministic timing rules |
| Scene compiler | Validated scene DSL + typed math | Trusted scene invocation/data bundle | Only allowlisted templates/primitives |
| Isolation backend | Worker request and permitted asset paths | Restricted worker + attestation | Must prove deny behavior on actual host |
| Media assembler/QC | Clips, timeline, audio, captions | Media and check reports | Fixed command builders; no model shell strings |
| Review/export | Frozen artifact set | Review bundle and portable export | Human approval required for approved state |

Use narrow adapter interfaces: `Planner.generate(request)`, `MathValidator.check(claim)`, `TTS.synthesize(segment)`, `Renderer.render(scene_request)`, `Encoder.encode(media_request)`, `IsolationBackend.run(worker_request)`. Return typed results with status, diagnostics, version and output hashes. Tests can replace adapters with fixtures; production manifests record the actual backend and prohibit mislabeling fixtures as MLX.

## Intended stack

Python 3.12 ARM64 is the first compatibility candidate, not a verified full-stack lock. Use `uv` for project/environment locking; choose the exact patch and dependency set in M0/M1 after compatibility tests. Pydantic v2 for typed models, JSON Schema export, SQLite via stdlib, Typer or argparse for CLI, pytest and Ruff for tests/lint. Do not add a service framework or broker.

Keep a lightweight core environment for schemas/orchestration. If text inference, MLX-Audio and Manim cannot share a tested dependency lock, give workers separate locked ARM64 environments and speak versioned JSON over stdin/stdout. Do not “fix” a conflict by unpinning everything. Record a combined environment matrix in `environment.lock.json` once implemented.

Use Manim **Community Edition**, not an assumed interchangeable installation of 3b1b's ManimGL. The [Community installation guide](https://docs.manim.community/en/stable/installation/uv.html) documents macOS Cairo prerequisites and optional LaTeX installation. Formula templates that use MathTex require a provisioned TeX/dvisvgm path; plain Text scenes do not prove that path works.

## Trusted scene compilation

The model selects bounded primitives: heading/text, math expression, axes, function plot, points, secant/tangent, number line, highlight, transform, hold. Every primitive has a schema, bounded coordinates/size, and defined semantics. No Python callbacks, module names, raw LaTeX, arbitrary paths, or FFmpeg filters are model fields.

A reviewed renderer module constructs Manim objects from these records. Mathematical expressions are compiled from a typed AST into SymPy constructors, plotted through allowlisted evaluation, and printed into a constrained TeX representation. Narrative text is escaped and rendered without markup interpretation. The model controls the chosen explanation and visual sequence within this vocabulary. A missing primitive is an explicit unsupported-template error, not permission to execute a generated script.

Templates include minimum readable size, visible domains, aspect-safe layouts, label anchoring, discontinuity handling and caption reservation. Reusable templates are internal implementation assets; the product should support varied explanations and layouts within them.

## Job state and persistence

Job states: `queued → running → ready_for_review → approved → published`. Additional states: `paused`, `blocked`, `failed`, `cancelled`. A stage failure may remain `running` only while a bounded retry is actually scheduled; otherwise the coordinator chooses a terminal/actionable state. `blocked` means a missing prerequisite or human action, not a synonym for “still working.” Resume a paused/blocked job explicitly.

Stage states: `pending`, `running`, `succeeded`, `failed`, `skipped`, `invalidated`. A skip must cite a valid cached stage result or an explicitly optional artifact. Required stages cannot be skipped to reach readiness.

Minimum tables: `jobs`, `stage_attempts`, `artifacts`, `reviews`, `publications`, `events`, `schema_migrations`. SQLite foreign keys on; WAL mode if compatible with the selected disk and backup strategy. Store files outside SQLite, with relative job paths and SHA-256 hashes. Use UTC timestamps in records; display local times in review UI.

Write artifacts to a new temporary file in the destination filesystem, flush/close and atomically rename, then commit its metadata transaction. A crash between file rename and database commit leaves an orphan to reconcile, not a successful stage. On startup reconcile: missing/hash-mismatched file invalidates its stage; orphan files are recoverable or quarantined; expired running leases become interrupted attempts. Never delete evidence just to make an index look clean.

Single coordinator lock prevents two runners owning the same job. Workers write to attempt-specific directories. A job's config snapshot and curriculum snapshot are immutable; edits create a new revision/attempt with recorded parentage.

## Caching and invalidation

Stage cache key = canonical serialized stage inputs + parent artifact hashes + stage implementation hash + schema version + prompt/template hashes + model/voice assets and runtime identity + generation parameters + relevant hardware/encoder profile. Exclude timestamps and unrelated settings. Cache only successful validated outputs. Verify their hashes before reuse.

Examples: changing narration invalidates claim/coverage validation, TTS, timing, renders whose durations changed, captions, assembly, QC and approval. Changing color theme invalidates compiler/renders/assembly/visual QC and approval, not math or speech. Changing a claim or domain invalidates validation and all descendants. Changing model weights invalidates generated content but does not force re-inference when explicitly replaying frozen approved intermediate files.

Approval is bound to lesson revision, validation report and final export hashes. Any change to these invalidates approval. A new caption or cover for publishing also requires review of that changed publication bundle, even if the video hash is unchanged.

## Reproducibility levels

1. **Artifact replay:** reuse exact checked intermediate artifacts. Verify stored hashes; no model call.
2. **Render replay:** compile frozen lesson/storyboard/audio under a locked environment. Compare frame geometry/text and time with declared tolerances; hardware encoders can differ in bytes.
3. **Generative repeat:** repeat identical prompts, weights and settings with a seed. Record output hashes and differences; do not promise bit identity across MLX/Metal versions or machines.

For a publishable result, preserve enough data for levels 1 and 2. Store generated outputs and validation evidence; a seed alone is not provenance. Treat prompt and schema versions as code dependencies.

## Resource scheduling

One heavy stage at a time initially. Keep the text model warm across its bounded planning stages, then unload its worker before TTS/rendering. Measure whether warm residency is worth the memory; explicit process exit is the reliable release boundary. Keep symbolic work separately killable. Parallel test execution is allowed when it does not create multiple heavy inference/render workers.

Supervisor limits in SOURCE_OF_TRUTH govern scheduling, wall time, work-disk usage and cancellation. macOS memory accounting can omit or double-count shared/GPU allocations; record observed sources and stop conservatively on pressure. Never claim a subprocess, virtual environment, or AST allowlist is a complete sandbox.

Implemented teaching-focus refinement (ADR-033): mathematical operation and editorial focus are distinct. Ordinary derivative explanations keep their typed operation/function/inputs but compile the existing quotient-limit proof method to support the concrete meaning-first story. Explicit rule/calculation and symbolic-display requests retain their intended treatment. Optional focus metadata is in the existing teaching-plan extension; this adds no app or learner assessment.
