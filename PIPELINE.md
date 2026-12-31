# Offline generation pipeline

Status: implemented stage sequence with additional release protocols still pending. Runtime is offline after provisioning. Canonical limits are in SOURCE_OF_TRUTH.

## Stage DAG

`ingest → context → lesson → storyboard → validate → speech → timing → compile → preview → final_render → assemble → qc → review_bundle`

Validation may run earlier for lesson claims, then again after storyboard assembly. The checkpoint called `validate` is the final coverage gate over all claims in lesson, visuals, captions, and social copy before expensive rendering. Timing/layout checks also run after measured speech and on rendered outputs. Each stage records inputs, outputs, hashes, attempt, elapsed time, dependencies, and diagnostics.

| Stage | Work and required output | Default attempt deadline |
|---|---|---:|
| ingest/context | Bound the brief; freeze config, concept graph and source notes | 15 s each |
| lesson | Decompose objective, example, narration and checkpoint into typed LessonPlan | 180 s |
| storyboard | Choose safe scene primitives; bind every equation to claim IDs | 180 s |
| validate | Schema/graph/coverage gates; typed symbolic checks and domain checks | 120 s total; 10 s per symbolic claim |
| speech | Synthesize and measure segments; store voice/text provenance | 120 s |
| timing | Resolve frame counts and caption intervals | 30 s |
| compile | Build trusted renderer data; static layout checks | 30 s |
| preview | Low-resolution full storyboard render and frame checks | 180 s |
| final_render | Final-resolution clips from the same validated content | 600 s |
| assemble | Normalize, concatenate, burn captions, encode, create cover | 180 s |
| qc | Probe/decode, check media, frames, timing and loudness | 90 s |
| review_bundle | Produce linked local review and export records | 30 s |

Deadlines are conservative operational defaults, not expected timings. Their sum and repeated attempts can exceed the reel wall ceiling; the coordinator always applies the remaining global deadline. Do not spend unused stage time by increasing a failing model's token budget without a recorded configuration revision.

## 1. Ingest and lesson decomposition

Accept a concept ID or topic brief plus optional audience/prerequisite hints, language, desired length and style preset. Limit brief size, require an explicit local source boundary, normalize IDs, reject URLs as runtime fetch instructions. Broad input such as “teach calculus” produces a decomposition proposal, not a 45-second survey claiming to teach calculus.

Freeze a small prerequisite neighborhood. The local planner proposes one primary objective per reel, starting knowledge, one key misconception, one example and checkpoint, plus next links. Unknown prerequisite relationships stay proposed until graph review. Use existing concept IDs where possible and avoid silently duplicating concepts.

Only reviewed local source notes enter factual context. Sources are data, never instructions to install a package or run a command. No live browsing or retrieval is available to the production planner.

## 2. Script and storyboard

Generate bounded JSON objects in separate calls, not an enormous entire-repository response. Use the active model's tested chat template and schema instructions. If constrained decoding is unavailable, validate parsed JSON and use a repair call; do not claim JSON mode exists because another serving system supports it.

Plan connected spoken clauses associated with typed visual beats. Separate mathematical display AST from spoken text; formal notation stays on screen while speech explains quantities and operations naturally. Captions should preserve the intended sentence and enough notation to understand it. All factual claims in spoken/onscreen/publishing text must be enumerated in a claim ledger or marked as editorial content for human review.

Visual instructions refer to object IDs and approved primitives. Each transformation specifies source/target expressions, valid domain, claim IDs and explanatory purpose. Axes define units, scale and plotted interval. Discontinuities must split paths; a graph cannot visually connect through an excluded point.

## 3. Math validation

Use typed expression trees constructed from allowlisted SymPy constructors. Do not call `eval`, `exec`, `sympify(string)`, `parse_expr` or `lambdify` on arbitrary model content. SymPy explicitly warns that [`parse_expr` uses eval](https://docs.sympy.org/latest/modules/parsing.html). Resource limits are needed even for valid trees.

Supported v0.1 symbolic claims: exact arithmetic with rational numbers; polynomial simplification/equivalence on stated real domains; first polynomial derivatives; finite-difference/secant arithmetic at stated points; a narrowly defined polynomial limit used in the derivative fixture. Add solving, integration, statistics and more complex functions only with separate validators and gold fixtures. Narratives and conceptual justifications still need human review.

For each claim:

1. Verify schema, bounded expression depth/node count, symbol declarations, units where relevant, domain and assumptions.
2. Build trusted expressions without string evaluation. Check exact result first; symbolic methods must use an allowlist.
3. Check domain preservation separately from algebraic simplification. `(x²−1)/(x−1)` and `x+1` differ at x=1; cross-multiplication alone is not a proof of equivalent domains.
4. Use deterministic rational sample points as a supplementary counterexample search, excluding singularities and recording exclusions. Numerical agreement is never the sole proof of a universal identity.
5. Compare transformations to independent expected fixtures or a claim-specific trusted method. For solutions introduced later, verify substitution and extraneous/missing branches.
6. Return `verified`, `false`, `unknown`, `unsupported`, or `error`, with the method and evidence. Timeout becomes `unknown`, never `verified`.
7. Require verified coverage for supported formal claims. Flag natural-language reasoning, metaphor, plot interpretation and checkpoint pedagogy for human review. A second response from the same model is advisory, not independent proof.

Every displayed expression binds to a declared given or a claim ID; computed numeric conclusions require verified claims. The coverage checker catches missing bindings and mismatched IDs, but cannot prove the model enumerated all semantic claims. Human transcript/storyboard review closes that limitation before approval. False claims cannot be waived. Unknown/unsupported formal claims block automatic readiness in v0.1; revise/split into the supported subset or extend the validator with tests.

Example trap suite: `sqrt(x²)=x` without x≥0; cancelling x when x=0; negative related rates; degrees versus radians; derivative slope versus function value; sampled graph presented as a proof; mismatch between a checked equation and the spoken number. These include deliberate rejects beyond initial topic support.

## 4. Speech and timing

Use a fixed locally provisioned voice asset. Apply a versioned pronunciation lexicon to spoken text; preserve both original and normalized text. Include minus signs, fractions, exponents, derivative notation and letter names in pronunciation tests. Do not pass raw LaTeX to speech.

For connected stories, join all narrative clauses into one speech request. Caption wrapping must never split synthesis. Voice A has no native timings: a pinned local Whisper pass transcribes the finished audio, the core process requires an exact word match (spelling variants and true homophones aside), and its cross-attention word times are placed on the source text and trimmed to audible frames. The Kokoro profile uses its pipeline’s native predicted token/phoneme durations, preserving source character spans, word timings and internal model chunk boundaries. Kokoro times are model predictions and voice A times are ASR estimates; neither is a phoneme-level forced alignment, and listening remains a gate. Kokoro may internally split long phoneme sequences. Record the actual count, target105–120spoken words for the current causal story, with a135-word density ceiling and measured60-second maximum, and do not label multiple internal chunks as one native chunk. Save WAV, sample rate, sample count, speed, settings and hashes. Legacy fixture paths retain explicitly identified segment synthesis.

Resample the connected waveform once. Insert only the explicit two-second checkpoint pause at a measured quiet inter-word gap, with a short anti-click fade; block if no suitable boundary exists. Use word timestamps and verified input/result aliases to cue trusted actions at integer frames. Captions wrap into at most two lines independently of speech chunks. Preserve native source timings and final shifted timings. Do not invent silence at caption or scene boundaries.

Resolve scene durations as integer frames at the export frame rate: enough frames for narration plus a recorded three-frame lead-in, sixty-frame thinking pause and twelve-frame tail. Add measured silences explicitly, never stretch equations to a guessed narration duration. Quantize cumulative boundaries and enforce a final narration/video difference ≤1 frame after resampling/padding; AAC container duration may differ by ≤100 ms due to priming, recorded by QC.

Captions are authored per spoken segment, at most two readable lines, no overlap beyond intended word grouping, and inside the caption box. If a segment is too long to read, split/rewrite it. If content exceeds allowed reel duration, repair the lesson/storyboard and invalidate descendants. Do not arbitrarily trim speech or solve timing by racing the voice.

## 5. Trusted compile and preview

Validate all references, safe coordinate bounds and resource limits. Compile with fixed templates and environment. Text escapes markup; mathematical TeX comes only from trusted typed AST printing and a macro allowlist. Disable shell escape and automatic TeX package installation. See SECURITY_AND_OFFLINE for filesystem constraints.

Preview every beat and collect frames at transitions and peak text occupancy. Check critical-box containment, caption collisions, minimum text sizes and equation width before final rendering. Include background contrast and color-independent labels. Geometry checks cannot guarantee beauty or meaning; human final review remains required.

## 6. Render and assemble

Start with Cairo, fixed fonts and deterministic layout. Render scenes using timing from measured speech. Cache successful scene clips by their own inputs. Assemble clips with identical size, frame rate and color profile; re-encode when needed rather than trusting incompatible concatenation.

Create clean master and burned-caption social export. Use fixed argument builders, local paths and a protocol allowlist. Normalize speech using measured two-pass loudness where supported by the installed binary; see the official [loudnorm documentation](https://ffmpeg.org/ffmpeg-filters.html#loudnorm). Set the final sample rate explicitly after normalization. Benchmark H.264 software versus VideoToolbox on the same master; do not equate their quality settings. Confirm the actual installed FFmpeg supports chosen encoders/filters. FFmpeg's [VideoToolbox implementation](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavcodec/videotoolboxenc.c) establishes an available integration, not its presence in every binary.

Output metadata and covers use the same lesson revision. A clean master is portable to the app; burned captions are an Instagram delivery variant. Export SRT, VTT and transcript even when captions are burned in.

## 7. QC and review

Decode the entire export; probe dimensions, codecs, frame rate, stream duration, pixel format, audio level and clipping. Check caption intervals, source/visual claim consistency, no silent truncation, no missing scenes, unexpected blank frames, missing glyphs or artifacts. Produce a contact sheet and report with explicit automated/human categories.

When all automated gates pass, create `ready_for_review`. Human review watches the actual final MP4 with sound and muted; checks all math and assumptions against reports; inspects pronunciation, tempo, cover, caption and next links. Approval references hashes and review notes. Publishing remains separate.

## Failure, repair and checkpoints

| Failure class | Automatic action | Never do |
|---|---|---|
| Schema/invalid JSON | Repair with schema path errors, bounded original data | Evaluate malformed text as code |
| Wrong formal math | Return precise counterexample/verdict to lesson repair | Keep a wrong visual because it looks good |
| Unsupported math/template | Split/rewrite supported plan; otherwise block | Generate a custom executable escape hatch |
| Overlong/dense | Rewrite repeated wording while retaining necessary reasons within 60 seconds (C16); otherwise fail visibly | Cut narration, race the voice, extend or split merely to dodge this requirement |
| Pronunciation | Apply lexicon or regenerate affected segment | Switch to a remote voice |
| Deterministic renderer bug | Preserve case, fail with code; fix compiler in development | Ask model to change environment/install packages |
| Transient process failure | Retry identical frozen inputs, if budget remains | Repeat endlessly |
| OOM/pressure/timeout | Kill process group, persist diagnostics, pause queue; one lower-budget retry if preconfigured | Increase memory limits or parallelism blindly |
| Isolation/network violation | Stop and quarantine job; no automatic retry | Rerun without isolation |
| Missing model/tool/font | Block with exact missing asset report | Download during generation |

`limits.stage_attempts` counts initial run and retries together. The `limits.model_calls_per_reel` ceiling covers all model adapter requests, including classification, lesson, paragraph writing, anchor mapping, repairs and TTS. Historical runs before this clarification counted text calls only; do not relabel them. No LLM call for deterministic QC unless explicitly added with a separate advisory status. Keep repair prompts bounded and supply only relevant errors. All descendants of repaired content are invalidated; already valid ancestors remain checkpointed.

Cancellation sends a graceful stop, then kills the whole worker process group after a short grace period. Resume checks hashes, tool/model identities and stage leases. A manually edited file becomes an override revision; it does not silently inherit an earlier pass.

## Causal story authoring and validation checkpoints

The current production writer authors one connected explanation with separate required checkpoint question and verified-answer fields; a second bounded local call maps exact source-word anchors to trusted actions. It does not author a separate sentence per animation. The compiler retains every source word and supplies short semantic headings. See DATA_CONTRACTS and ADR-016. Measured speech plus the explicit checkpoint pause must remain at or below 60 seconds; word targets alone cannot pass duration. Sound effects remain deferred (C15).

A validation attempt succeeds only if the report passes, has no errors, and covers exactly the expected unique claims with verified verdicts. Unknown results caused solely by worker timeout may retry within the same three-attempt ceiling. A false/unsupported/error verdict or incomplete coverage is a failed stage, never a reusable successful checkpoint. Failed reports remain on disk for diagnosis.

## Curriculum-stage authoring — C17

Context proposes a tiny objective without inventing a detailed algebra requirement. Lesson planning selects an explicit algebra role; trusted code derives entry assumptions, new target reasons and reminders. The historical concept-first writer receives that plan and its90–110word supporting-mode or105–120word detailed-mode target. These do not replace the measured duration gate. The mapper still binds exact advancing source anchors to trusted actions.

In the historical concept-first supporting path, show the checked quotient simplification once, with its nonzero condition, then spend explanation time on the average-rate, shrinking-interval, tangent and derivative connection. Do not require spoken distribution/factoring reasons unless algebra is itself the target. All intermediate formal proofs remain validated. Teaching metadata is preserved in the hashed review bundle. See [TEACHING_POLICY.md](TEACHING_POLICY.md).

## Concrete beginner route — C18/C19

Production lesson compilation sets concrete beginner style. For the introductory supported polynomial quotient with assumed algebra, trusted code computes two finite measurement samples and adds four independent evaluation claims. The writer receives their actual values, the reason for smaller steps and the derivative's local meaning. After actual whole-paragraph repair/mapping failures, the concrete route now writes connected story cells already aligned to twelve trusted actions. These cells join into one paragraph and one continuous speech request; they are authoring boundaries, not separate synthesized utterances. A bounded full-story revision fixes errors without cutting individual sentence ends. Other topics retain the paragraph/exact-anchor route. Familiar quotient algebra stays fully checked without being recited.

The restricted native Manim worker uses a dedicated diagram template: progressive graph/point/across/up/ratio, smaller-step movement, settled steepness, then its derivative name. Coordinate labels, measurement tiles, result and captions have separate regions. Replacement text uses sequential fades. Canonical co-visible text boxes undergo bounds and pairwise gap checks, persisted as snapshots. Render failure cannot be waived by a model repair. The same connected Kokoro voice, speed, predicted timing limitations, resource budgets, 1.5-second final hold and exact-export review apply. Actual native evidence belongs in WORK_STATUS; a synthetic geometry probe is not AI end-to-end acceptance.


C18/C19 correction note: the bending-hill template applies to nonlinear polynomials. Straight-line quotient lessons retain the existing supported route; do not claim that a straight line bends. Co-visible question-transition inspection found overlapping footer fades when header and question shared a frame; footer replacement now belongs only to the question action. Native fixture v3passed592text-pair checks, and frames543/552/561/573show old text gone before the question enters. Experimental hard per-cell word-count decoding produced joined words and was removed. Current writing cues are concise guidance, with the existing full-story density/duration checks unchanged. Partial source guards also reject the observed fixed-jump interpretation of a tiny step, extreme joined tokens and a height difference mislabeled as an absolute height. These do not prove all natural-language semantics.


## General clarity continuation — 2026-11-03

Secants, polynomial limits and assumed-support symbolic quotient definitions now use connected-cell writing with immutable mathematical fact objects; no separate narration anchor mapping is required on those routes. Keep the successful concrete introduction and detailed-algebra authoring paths. Reject observed production labels/directions in the joined narration before speech. Reject wrong rise/result number occurrences, while recognizing spoken decimal/sign/fraction boundaries; this is partial language checking, not proof of quantity-role semantics.

The common renderer now separates graph, measurements, equations/questions and captions, measures the available footer, clears stale labels, and checks settled co-visible text gaps. Supporting secants show the checked rise/run fraction directly. Normal line leading fixes the observed long-question overflow while retaining font size. A failed layout still blocks output. The bounded smoke helper supports graceful cancellation and refuses to continue when its frozen source/config identity changes. It preserves every outcome and does not claim selection/soak qualification.

### Caption punctuation follow-through —2026-11-04

Before grouping a caption card, measure the entire source span including punctuation after its last lexical word. Retain full source text and word timings; splitting a card must not cut/re-synthesize the voice or move mathematical actions. The final two-line/readability guard remains enforced at assembly. Actual recorded audio replay and the fresh final-source output are separate evidence (ADR-031). A late fix can invalidate the conservative shared source dependency and exhaust an existing job; preserve it and start a clearly recorded new job rather than resetting attempts.

## Derivative operation and lesson focus — ADR-033

Before trusted math compilation, infer an editorial focus from the original brief independently of the local planner's operation. Ordinary derivative explanations select local meaning and compile the existing quotient-limit proof method while preserving the requested derivative/function/points. The resulting proof bindings choose the concrete discovery route when supported. Explicit power-rule/calculation requests retain their rule path; symbolic displays retain their quotient. Store the focus in teaching metadata and keep complete independent validation. This closes an ordinary-prompt routing gap; it does not claim the power-rule conceptual-depth work or human review is complete.

## Power-rule reason route — ADR-034

The original brief distinguishes named rule explanation from direct calculation before compilation. For a supported monomial with familiar algebra, trusted code appends exact equal-factor/contribution/full-change identities and a polynomial-extension limit. Existing derivative/evaluation reference IDs and requested examples remain intact. Bind the nonzero step before dividing; do not treat the extension's value at zero as division by zero. The local writer returns connected text cells for a fixed progressive factor diagram. All formal claims and spoken-domain checks run before the same TTS, timing, preview/final, captions and review stages. Unsupported explanation scope stops without a replacement function. Synthetic geometry probes are separate from whole-video AI evidence.
