# Product requirements document

Version 0.1.0 · Proposed implementation requirements under confirmed product direction

## Problem and intended outcome

Creating a good math micro-video requires coordinated pedagogy, math, animation, narration, timing, captions, and export. Repeating these manually slows experimentation. Relying on hosted AI for every video also consumes recurring usage and weakens local reproducibility. The engine must automate this production loop on the specified MacBook while making failures inspectable.

Primary user: the creator/operator. Initial audience: people exploring or reviewing mathematics on Instagram. Future user: a learner studying through a connected feed. Age range, geographic curriculum alignment, branding, and monetization are unspecified; do not invent them.

## Stories and complete flows

**Create one reel:** choose an existing concept ID or provide a bounded topic brief → inspect its prerequisite context → generate lesson and storyboard → validate math → synthesize speech → time and render → assemble and check → inspect a local review bundle → approve an exact artifact hash → manually upload → record publication ID and observations.

**Repair a reel:** see a clear failure code and preserved stage inputs → edit an override or retry within limits → invalidate only descendants of the changed artifact → regenerate → recheck → obtain fresh approval if published media changes. Preserve previous approved revisions.

**Run a batch:** select up to `limits.batch_attempts` concepts → one active job by default → checkpoint each stage → stop/pause safely → resume without duplicating completed exports. Failed jobs cannot monopolize the queue.

**Add a concept:** create stable metadata and source notes → connect prerequisites → detect cycles/dangling edges → create lesson variants → maintain a published revision history. This is content management, not an autonomous claim to have mapped all mathematics.

## v0.1 requirements

| ID | Requirement | Priority | Evidence / acceptance |
|---|---|---|---|
| R01 | Generate complete video drafts from topic/concept input with real local AI. | Must | M2 full chain; no manual script required for the acceptance run |
| R02 | Decompose broad topics into atomic objectives with prerequisites and next links. | Must | Graph and lesson invariants; split overfull briefs |
| R03 | Produce an original connected discovery script, progressive narrator-matched storyboard, speech text, captions, and publishing copy. | Must | Versioned artifacts; all visible/audible factual claims traceable |
| R04 | Use Manim Community through a trusted scene compiler. | Must, proposed stack | Render fixture and real generated storyboard; no arbitrary model code |
| R05 | Validate supported math claims with explicit domains and independent checks. | Must | False/unknown/unsupported claims block automatic readiness |
| R06 | Synthesize smooth connected narration locally with a pinned voice and pronunciation rules. | Must | Offline TTS suite and listening review |
| R07 | Assemble synchronized vertical media and export sidecars. | Must | ffprobe, decode, subtitle, loudness and timing gates |
| R08 | Operate offline after provisioning; make paid generation calls impossible in v0.1. | Must | Denied-network end-to-end test; no cloud fallback |
| R09 | Bound retries, resource use, execution permissions, and total job time. | Must | Isolation, quota, timeout and malicious-input tests |
| R10 | Resume interrupted jobs and selectively rebuild changed stages. | Must | Crash/restart and invalidation tests |
| R11 | Record prompts, hashes, runtime versions, model provenance, seeds and checks. | Must | Manifest completeness and replay test |
| R12 | Require explicit review tied to artifact hashes before publish-ready approval. | Must | Missing/stale approval prevents approved status |
| R13 | Export portable curriculum/lesson/assets for a future app. | Must | No Instagram IDs in primary keys; export/import roundtrip |
| R14 | Optimize based on actual M5 Pro 48GB results. | Must | BENCHMARKS protocol; no fabricated speed/memory claims |
| R15 | Provide local CLI for doctor, validation, jobs, generation, repair and export. | Must | REPOSITORY command contracts; commands added by milestone |
| R16 | Produce linked Instagram series and a manual publication bundle. | Must | Cover, caption, IDs, next/prerequisite directions, approval record |
| R17 | Batch generation with queue visibility and cancellation. | Should, M3 | Resume without duplicate stages; active-job default enforced |
| R18 | Allow creator overrides without destructive regeneration. | Must | Overrides have provenance; downstream approval invalidated |
| R19 | Support broad curriculum metadata now and add topic validators incrementally. | Must | Explicit support matrix distinguishes planned from validated topics |
| R20 | Support optional placement/skip semantics in export metadata. | Must for metadata; later for app | No learner runtime or placement UI in v0.1 |

## Editorial contract

C13 confirms the discovery-story direction. The implemented trusted plan uses five phases; this scene count is an implementation choice rather than a separate user requirement. Reel anatomy: a concrete question or visual hook; one intuitive idea; one tiny worked example or transformation; one checkpoint with a short thinking pause; a concise takeaway and next concept. These are planning beats, not a rigid demand for six dense screens. The model writes connected clauses within each fixed phase; the trusted compiler binds the progressive actions.

C14 requires slower pacing and causal explanations: say what operation is being performed, why it answers the question, and why each transformation is valid. Conventional mathematical presentation is required; redundant input forms such as x times x times1 should display as the independently verified square function, while unsimplified arithmetic needed to teach a calculation remains visible. For a derivative lesson, connect height change per horizontal step, its limiting value, the tangent and the derivative by name. An unexplained rule jump fails even when its final answer is correct.

Use `video.duration_target_s`; enforce `video.duration_allowed_s`. Narration word budget is estimated from measured voice speed, with an initial planning range of roughly 45–95 spoken words for the target length. Formal notation belongs on screen and speech should explain its meaning. C18 concrete beginner stories target105–120 words; the legacy C17 concept-first supporting path targets90–110, and detailed algebra targets105–120. Both retain a135-word total density ceiling plus per-beat/scene bounds; word count alone cannot establish editorial acceptance. Under C16, rewrite repeated wording while retaining necessary information within 60 seconds; do not extend, split merely to fit, or speed through essential reasoning. A case that cannot meet this requirement must fail visibly.

Every reel needs one observable objective, one misconception to avoid, clear notation, and enough context to stand on its own. A prerequisite link supplements context; it cannot excuse a misleading explanation. Avoid unsupported “always,” hidden domain changes, fake proofs from a plotted sample, and mathematically wrong hooks.

## Deliverables per qualified reel

- Clean master without burned captions; Instagram MP4 with burned captions; cover PNG.
- WAV narration retained at native rate, final audio export, SRT and VTT captions.
- Accessible transcript with verbal math, lesson JSON, concept references, timed storyboard JSON.
- Mathematical validation report with claim coverage; media QC report; frame contact sheet.
- Creator review HTML/Markdown, proposed social caption, series position, source/license notes.
- Run manifest with dependency/model/asset provenance, checkpoints and hashes.
- Review record bound to exact final media and lesson revisions; later, separate publication record.

## Nonfunctional requirements

**Reliability:** a terminal state is explicit; partial files never masquerade as completed outputs; crashes cannot lose committed stages. Automatic completion after the allowed attempts must reach the M3 sample gate before pilot use.

**Reproducibility:** exact hashes for reused frozen intermediates, semantic/visual tolerances for regenerated media, explicit acknowledgement that seeded local inference and hardware encoding may not be bit-identical. See ARCHITECTURE.

**Privacy:** local topics/scripts/logs by default; scrub unnecessary machine identifiers; no analytics beacon or runtime remote fetch. Publication necessarily leaves the machine when the user uploads.

**Performance:** qualified output rate and human review time outrank token speed. Proposed performance targets live in BENCHMARKS and do not weaken correctness gates.

**Accessibility:** readable captions and math, reserved UI margins, adequate contrast, no meaning conveyed only by color, transcript with spoken equations, no rapid flashing.

**Maintainability:** dependency locks, modular runtime adapters, schema versions/migrations, small trusted template library, regression fixtures and failure taxonomy.

## Explicit non-goals for v0.1

- A deployed scrolling app, native iOS client, accounts, subscriptions, recommender, or mastery algorithm.
- Production placement testing, student profiles, or collecting learner personal data.
- Unattended Instagram posting, engagement bots, scraping, or credential management.
- Hosted inference, paid TTS, cloud rendering, diffusion video, fine-tuning or training a foundation model.
- Arbitrary Python/TeX execution from model text, arbitrary plugins, or automatic package installation.
- All curriculum fully authored or validated; formal proof of every natural-language explanation.
- Guaranteed virality, guaranteed learning gains, or “fully autonomous” public publication.
- Multiple concurrent heavy workers, 4K/60fps/3D as requirements, or generalized cross-platform optimization.

## Release definitions

**Fixture demo:** deterministic seeded content proves orchestration. **AI draft:** real local AI authored the whole lesson/video plan. **Ready for review:** automated gates pass. **Approved:** a human reviewed the exact export. **Published:** a separate record confirms manual upload. These states are not interchangeable. A fixture demo cannot satisfy R01; a visually attractive reel cannot bypass R05.

## Open product choices

The brand, voice identity, final visual theme, launch topics, publishing cadence, and acceptable ongoing creator time remain proposals. Use inexpensive reversible defaults inside adopted milestones, present concrete preview results for design review, and avoid broad UI/branding work until the engine is reliable.

## Curriculum-stage explanation depth — C17

Use [TEACHING_POLICY.md](TEACHING_POLICY.md). Record proposed entry skills, new concepts to teach and brief reminders before authoring. Give the new idea its reasons; use familiar supporting algebra briefly with synchronized visible simplification. A calculus lesson need not reteach distribution/factoring. Preserve detailed algebra when it is the target or explicitly requested. Do not infer real student mastery. Complete formal validation and the measured60-second limit apply in both modes.

## Meaning-first clarity and layout — C18/C19

A beginner should understand what each quantity describes and why the next step helps answer the opening question. Use a concrete analogy and connected discovery before introducing a new mathematical name. Keep the locally synthesized voice flow already reviewed positively. Avoid unexplained labels or animation-tool language. Curriculum assumptions guide which familiar steps stay brief; complete formal validation remains required.

The initial concrete derivative path demonstrates verified up/across measurements, brings the second point closer to isolate one spot, interprets the resulting number, and only then names the derivative. It targets 105–120 words within 60 measured seconds. No fixed per-reel handwritten script replaces AI authoring. Graph, measurements, result and captions must be readable in separate areas; overlapping co-visible text fails layout even when all individual elements fit inside screen bounds. Human clarity and visual review still bind the exact export.


General renderer follow-through (2026-11-03): these clarity/spacing requirements also govern secants, polynomial limits and explicitly requested symbolic definitions. Never read production notes as speech. Keep graph evidence visible while explaining the equation or asking the fresh question, use normal line leading, and reject co-visible text collisions. The implementation uses fixed fact-bound cells for these routes; detailed algebra remains available when it is the target. See ADR-024 and WORK_STATUS for evidence rather than assuming broad reliability.
