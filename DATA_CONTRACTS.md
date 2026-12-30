# Data contracts and invariants

Status: proposed implementation specification. The examples are data, not runnable code or complete JSON Schemas. M0 must implement the stated subset as strict typed models and export its actual JSON Schemas.

## Versioning and common rules

Content schema version starts at `1.0.0`; the original documentation package was `0.1.0`, engine implementation is `0.2.0`, and the current editorial changes are recorded under `0.2.1` in CHANGELOG. They serve different purposes. Persist `schema_version`, `kind`, stable `id`, positive integer `revision`, and an `extensions` object on content records. Reject unknown major versions; minor-version compatibility requires an explicit tested migration/reader rule. Do not silently ignore fields on an older reader.

Use UTF-8 JSON, finite numbers only, no duplicate JSON keys, and deterministic canonical serialization for hashing: sorted keys, no insignificant whitespace, normalized Unicode, no NaN/Infinity, and normalized rationals. Do not normalize mathematical prose in ways that alter meaning. Store SHA-256 as 64 lowercase hex characters; timestamps are UTC RFC 3339. IDs use `[a-z0-9][a-z0-9._-]{0,127}`; revision is separate from identity.

Model-facing records reject additional properties at every level except an explicit namespaced `extensions` map. The model may not set provenance, verdicts, approval, paths, configuration limits or active model revisions. The coordinator creates these fields in persisted envelopes after validation. Missing required fields fail; booleans are not silently coerced into numbers. Error reports use stable JSON paths and codes.

Operational defaults belong to SOURCE_OF_TRUTH. The fixed schema safety bounds below belong here and cannot be raised by a model response.

| Schema bound | v1 maximum / rule |
|---|---|
| One JSON document | 1 MiB decoded UTF-8; reject before full processing when possible |
| General text field | 4,000 Unicode code points; role-specific smaller bounds below |
| Title / objective | 160 / 500 code points |
| Brief | 4,000 code points; token budget still applies |
| Narration segments / scenes / formal claims | 12 / 8 / 32 per reel |
| Scene objects / actions | 64 / 128 per scene |
| Expression AST | 128 nodes, depth 16, no cycles or references to executable objects |
| Integer literal | Absolute value ≤10^12; no arbitrary-length digit strings |
| Rational literal | Reduced numerator/denominator within integer bound; positive denominator |
| Polynomial exponent / total degree | Integer exponent 0…16; total polynomial degree ≤16, checked before expansion |
| Plot | ≤512 sample points per curve; bounded finite coordinates; ≤8 curves per scene |
| Frame counts | Nonnegative integers; final total within configured allowed duration |

## Core records

| Record | Required fields beyond common envelope | Key invariants |
|---|---|---|
| `Concept` | title, domain, objective, tags, notation, misconceptions, support_status, source_refs | Stable semantic identity; support_status is a set of explicit milestones, not one readiness boolean |
| `ConceptEdge` | from_id, to_id, relation, rationale, review_status | `prerequisite` means from is required before to; graph must be acyclic for this relation |
| `LessonPlan` | concept_ref, language, objective, assumed_prerequisites, explanation_summary, symbols, domains, expression_table, given_expression_refs, claims, narration, checkpoint, next_refs, editorial_review_items | Exactly one objective and checkpoint; every reference resolves to frozen revision |
| `StoryboardDraft` | lesson_ref, theme_ref, scenes | All displayed math references the lesson expression table; no raw TeX or paths |
| `SpeechSegment` | narration_ref, normalized_text, voice_ref, sample_rate_hz, sample_count, audio_artifact_ref | Created by TTS worker/coordinator; duration derives from sample count |
| `ResolvedTimeline` | storyboard_ref, frame_rate, scene_intervals, audio_intervals, captions, total_frames | No overlap/conflict except explicitly allowed layer overlaps; end-to-end audio/video timing gate |
| `ValidationReport` | scope, lesson_ref, storyboard_ref, claim_results, coverage, errors, warnings, implementation_ref | Reports distinguish structural/math from media checks; cannot imply a full pass from partial scope |
| `RunManifest` | job_id, mode, config_ref, curriculum_ref, environment_ref, model_refs, stages, artifact_refs, counters, limitations | Mode is `fixture` or `local_ai`; actual backend identity recorded |
| `ReviewRecord` | reviewer_label, reviewed_at, target_hashes, rubric, math_review, decision, notes | Created by explicit human review; model cannot approve |
| `PublicationRecord` | destination, published_at, post_id_or_url, approved_bundle_hash, observations | Separate from generation; no access token fields |
| `ContentExport` | concept_refs, lesson_refs, asset_manifest, assessment_refs, rights, destination_metadata | Self-contained relative paths/hashes; platform IDs are optional destination metadata |

`source_refs` cite local reviewed source records with title, source locator, retrieved/reviewed date, rights note and relevant excerpt/claim scope. A URL is an attribution string, never a runtime fetch instruction. Prerequisite stubs must exist as concepts even if their media is not available.

## Typed math representation

Initial expression union:

- `{"op":"integer","value":4}`
- `{"op":"rational","numerator":1,"denominator":2}`
- `{"op":"symbol","name":"x"}` — name must occur in declared symbols.
- `{"op":"add","args":[...]} ` — 2…16 child expressions.
- `{"op":"mul","args":[...]} ` — 2…16 child expressions.
- `{"op":"pow","base":{...},"exponent":2}` — supported polynomial exponent only.

Subtraction is addition of a negative term. Division by a known nonzero integer is multiplication by a rational. General division, arbitrary function names, complex roots and symbolic denominators are **not** in the initial executable subset. Store advanced requested forms as unsupported requests, never an alternate expression string that gets evaluated anyway. This deliberately makes some adversarial examples rejects rather than solvable cases.

The persisted `expression_table` maps expression IDs to ASTs. Symbols declare `name`, `domain` (`real` initially), optional closed/open rational interval bounds, exclusions and unit tags. Every claim explicitly selects the domain context. Unsupported domain types produce an honest `unsupported` result.

`given_expression_refs` identifies stipulated example definitions, such as f(x)=x²; these are context rather than purported proven conclusions. Displayed math must bind to an explicit given or a verified claim; computed numeric conclusions require verified claims. A given cannot be used to relabel a wrong computed answer as an assumption. Reviewers check that distinction. Evaluation substitutions map declared symbol names to expression-table references with ground rational values.

Initial claim union:

| `claim_type` | Fields | Trusted check |
|---|---|---|
| `equality` | lhs_ref, rhs_ref, domain_ref | Polynomial/exact arithmetic equivalence under stated assumptions |
| `evaluation` | expression_ref, substitutions, expected_ref, domain_ref | Exact substitution, including membership in domain |
| `derivative` | expression_ref, variable, expected_ref, domain_ref | Polynomial differentiation and equivalence |
| `polynomial_limit` | expression_ref, variable, approach, expected_ref, domain_ref | Narrow polynomial continuity case only; do not pretend it proves all derivative limits |

For the derivative-definition lesson, the compiler may construct and validate the polynomial difference quotient from an independently checked polynomial and a nonzero increment using a trusted algorithm, preserving the excluded zero increment until taking the validated polynomial extension's limit. This is a dedicated M2 validator, not generic rational cancellation. M0 needs only equality/evaluation. Record both the nonzero-increment identity and the limit separately.

Claim result: `claim_id`, `verdict` (`verified|false|unknown|unsupported|error`), `method`, `domain_checked`, `evidence_refs`, `counterexample` if any, `elapsed_ms`, `validator_version`. Timeout yields `unknown`. A false result is never converted into a warning. Numerical samples alone cannot return a universal `verified` verdict.

## Narration and checkpoint

A narration segment contains `segment_id`, `scene_id`, `text`, `spoken_math_overrides`, `claim_ids`, `editorial_item_ids`, and optional `pause_after_ms`. The mathematical display uses expression references, while pronunciation normalization is a separate versioned step. Captions derive from narration segments rather than a new model paraphrase that can change facts.

The checkpoint has `item_id`, `objective_ref`, `prompt`, `expression_refs`, `answer`, `explanation`, `claim_ids`, `reveal_policy` (`after_pause|caption|withheld`) and `pause_ms`. The answer is exported separately in app-facing bundles. In Instagram variants with an answer reveal, timeline data records exactly when it becomes visible.

Natural-language claims requiring review are listed as `editorial_review_items` with affected segment/scene/caption references and the proposed justification/source. This ledger assists review but does not prove semantic completeness. The final reviewer must compare the whole transcript and visuals to it.

## Storyboard and scene vocabulary

`StoryboardDraft.scenes[]` contains `scene_id`, `purpose`, `narration_segment_ids`, `objects`, `actions`, `claim_ids`, and `hold_policy`. Layout uses named slots (`heading`, `main`, `annotation`, `caption`) managed by trusted templates; user-visible coordinates are not arbitrary screen positions by default.

Allowed object types are `text`, `math`, `axes`, `function_plot`, `point`, `secant`, `tangent`, `number_line`, and `highlight`. M1 implements only the types needed for the secant fixture; M2 adds those needed by the four-reel chain. Unsupported objects fail explicitly.

| Object / action | Required semantics |
|---|---|
| text | Plain escaped text, style token from fixed theme, slot; math facts have claim bindings |
| math | Expression reference(s), optional trusted relation symbol, claim IDs; no raw TeX |
| axes | Rational finite ranges, step, label/unit tokens, slot |
| function_plot | Polynomial expression ref, axes ID, interval inside domain, claim IDs |
| point | Axes ID, typed x/y or evaluated expression references, label, claims |
| secant | Two distinct point IDs on same axes, slope claim and label |
| tangent | Validated derivative expression/point claim; never approximate visually without declaring it |
| highlight | Existing object IDs; cannot invent new fact-bearing text |
| transform | Existing source/target IDs, allowed animation token, justification claim IDs |
| reveal/hide/hold | Existing object IDs and narration-relative cue or explicit bounded hold |

No function callbacks, imports, filesystem paths, remote URLs, model-selected executable names or native filter strings exist in this schema. All object IDs are unique within the scene; references must resolve. A model cannot reduce the font below the configured floor to squeeze in content.

## Timing and captions

Draft timing consists of beat/cue relationships and proposed holds. Resolved timing uses integer `start_frame`, `end_frame_exclusive` and a rational frame rate. Audio segments retain integer sample counts at their native rate, plus the resampled/padded assembly intervals. Preserve both sources of timing evidence.

Caption records contain narration IDs, start/end frames and plain display text. Enforce chronological intervals, text correspondence, line wrapping and caption-box constraints. Validate the audio/video duration tolerances in PIPELINE on the assembled output. Zero-length captions, missing final words, or out-of-range cues block readiness.

## Artifacts and run records

Artifact record: `artifact_id`, `job_id`, `stage`, `attempt`, `relative_path`, `media_type`, `sha256`, `size_bytes`, `parent_hashes`, `created_at`, `producer_ref`, `schema_version` if structured, and `is_private`. Paths are produced by trusted code and checked against permitted roots; archive extraction also rejects traversal/symlink entries.

A model reference includes repository ID, immutable revision, local asset-manifest hash, tokenizer/chat-template hash, runtime name/version, quantization, sampling settings, seed, thinking setting and activation status. A null revision is allowed in candidate configuration but **not** in an active production manifest.

Stage attempts record monotonic elapsed time, UTC timestamps, budgets at entry, actual token counts, process/worker identity, input/output hashes, result code and cache provenance. A retry increments the same stage's attempt counter; model calls across all stages share the reel-wide counter. Persist counters transactionally before dispatch so a crash cannot reset the budget.

## Validation and migration rules

1. Parse safely and enforce schema bounds before constructing expressions/objects.
2. Validate references, graph direction/cycles, domains, supported claim types and claim coverage.
3. Execute bounded math checks in a killable worker.
4. Persist explicit scope. `structural_and_supported_math` is not `complete_media_qc`.
5. Export schemas from actual implemented models and snapshot them in tests. Do not hand-maintain a contradictory second schema.
6. Migration is an explicit command with backup, input/output hashes and a report. Existing approved content is immutable; a migrated record is a new revision linked to its source.

See [the worked example](templates/LESSON_EXAMPLE.md) for concrete math/storyboard intent and [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md) for traceable gates.

## Implemented connected narrative contract — 2026-11-01

`NarrativeBeat` has an allowlisted action, existing `target_ref`, optional bounded `step_index`, plain spoken `text` (1–180 characters) and compiler-assigned `beat_id`. A scene contains at most eight beats and 500 narration characters. The choreography has five phases for ordinary supported plans or six for the causal difference quotient. Actions, references, order and short semantic phase headings belong to trusted code.

Production authoring uses two local calls: the writer supplies `title`, `narration`, `question`, `answer`, `social_caption` and `next_concept`; then the mapper chooses exact consecutive source-word anchors for each fixed visual cue. The three spoken fields concatenate into one take. The compiler checks advancing boundaries, fixed sequence and complete source coverage before slicing the unchanged text into beats. Question and answer starts are bound to their fields. An answer-value/nonzero precheck runs before mapping. Failed prose may be rewritten locally within the existing three storyboard attempts and global call budget. Anchor-only retries reuse the valid paragraph. The old per-beat authoring schema remains for fixtures and composition checks; it is not the production writer. Model output cannot change choreography, headings, limits or approvals. These checks do not prove all prose semantics.

`visual_math` retains substitution ASTs, intermediate calculation ASTs, independent equality proof refs and operation before/after ASTs. These expressions join the final SymPy validation gate. There is no raw model TeX. Calculation indices select only these bounded steps.

Connected speech exports native predicted word durations, source character offsets, internal chunk sample ranges and the alignment method. `timeline.events` carries beat/action/ref/step index, cue frame, and speech start/end frames. `intentional_pauses` records the checkpoint gap, frame count and measured boundary RMS. Word records preserve native source seconds and final shifted frame/seconds. `continuous_model_chunks` records the actual native chunk count. These records are evidence of scheduling; predicted timing accuracy and editorial coherence still require watching/listening. Legacy non-beat fixtures remain explicitly separate.

## Contact-sheet review assets

New bundles include `contact-sheet.png` plus `contact-sheet.json` schema1.0.0. Metadata names the exact local social export and its30fps frame indices, seconds, selection reasons and grid cells. Selection includes the first/final frame, scene boundaries/final holds, representative settled actions and each scene’s longest caption. At most64 thumbnails are permitted; out-of-bounds/unordered timing fails rather than silently skipping frames. Native denied-network FFmpeg extracts the selected frames, and a trusted compositor labels the fixed270×480 thumbnails. They are review thumbnails, not final-reel body text. Both files are included in bundle hashes. A contact sheet is not an all-frame, semantic or human-review verdict.

## Causal derivative revision

A bounded specific-polynomial derivative-definition plan uses six phases: question/point; average slope with horizontal/vertical changes; checked numerator transformations and division; the shrinking-step limit and named derivative; fresh checkpoint; its answer/takeaway. `quotient_step` selects only a checked numerator by index, `quotient_divide` uses the checked factored/rate presentation, and `derivative_value` displays the independently checked derivative evaluation. No arbitrary division AST or raw TeX is admitted. The existing quotient claim retains a fixed rational point and nonzero real increment.

`visual_math.normal_function` identifies the canonical function presentation and proof; `quotient_steps` identifies each numerator/rate expression and its proof; `secant` identifies the separately verified illustrative point. Original stipulated expressions are retained. Typed scene narration now allows500characters to support connected explanations; beat text remains at most180characters. The script targets105–120spoken words, with a135-word density ceiling, but actual measured audio/timeline still enforces the user’s60-second maximum. Compression is local AI editing under unchanged persistent budgets. Scene/action language must keep point facts, reserve motion for its action, name the derivative and state the nonzero step during division. These are partial structural/editorial checks, not semantic approval.

## Subject-specific writer input bounds

Production writer decoding uses narrower input bounds than the stored NarrationDraft reader: narration≤760characters, question≤100, answer≤140. Subject-specific facts remove unrelated calculus instructions. A native trial of forced nonzero/derivative keyword decoding produced nonzeroderivative and was rejected; these requirements are now checked after generation. Missing identical-factor, cross-term-addition or common-factor explanations cause a bounded paragraph rewrite. Observable action/word mismatches, including a limit-result beat without its value, cause an anchor-only retry that preserves valid source text. These are partial editorial guards, not a proof of prose semantics or timing accuracy.

The compact causal facts come from the verified point, function, numerator/rate presentations and limiting value; square-specific cross terms appear only for that presentation. Other subjects receive their actual facts without derivative guidance or per-action word quotas. The exact-anchor mapper retains detailed trusted cues. Stored public record bounds,135-word density, measured60-second maximum and persistent budgets remain unchanged.

## Local exact-span prose repairs

A correction request returns only an edits array of1–8objects: field(narration/question/answer), original(offered exact unique sentence or adjacent pair), replacement(≤260characters of plain speech). No other key or target field is accepted. Unknown/ambiguous spans, unchanged replacements and overlapping edits fail. The compiler preserves all untouched text, then revalidates field bounds,135word density, required reasons/values and action anchors. Repair calls retain raw requests/responses and their stats; they do not reset attempts or calls. Missing prose reasons rewrite spans; misplaced anchors reuse the same valid paragraph. These checks do not formally prove prose semantics.

Square presentation selection depends on normalized nonzero polynomial coefficients, so equivalent x²+0/1*x²/x²+x−x inputs preserve the same detailed steps. The original AST and independent equivalence proofs remain preserved.

Repair prompts receive only the latest unresolved feedback for the current draft, never accumulated errors about an older draft. Raw historical errors remain preserved in attempts. The current spoken-word count is supplied explicitly. A malformed/no-op/overlapping patch fails within the same persistent attempt/call budgets; no failed job is reset.

Targeted repair hardening: trusted code selects disjoint exact source passages for current reason/length failures. The model returns the assigned edit_id and replacement only, with no echoed source text or extra unchanged fields. The parent maps each ID back to its exact source field/span and applies the same overlap/no-op/integrity checks. Untargeted fallback retains the field/original/replacement form. Replacement grammar permits up to260characters to avoid forced truncation; suggested word counts are advisory and all final field/density/reason/duration gates still apply. If a patch is rejected before application, its unresolved source issues remain current. Successfully fixed source issues are removed from the next repair request.

## Curriculum-stage teaching metadata — C17

`MathIntent.algebra_role` is `assumed_support|learning_target`. The production planner requires it explicitly; the model's read-compatible default is `assumed_support`. Trusted code constructs `TeachingPlan`: role; `assumed_skills` (up to6, each1–120characters); `teach_in_depth` (1–4, each1–240); `brief_reminders` (up to3, each1–240); and literal `assumption_basis=curriculum_stage_proposal_not_student_assessment`. No mastery or learner identity fields exist. `MathDraft.teaching_plan` permits null to read old records. The compiler copies a present plan to `LessonPlan.extensions.teaching_plan`, and new review bundles include `teaching-plan.json` under the manifest hashes.

New trusted action `quotient_simplify` binds a polynomial-difference-quotient claim and its independently checked source numerator and simplified rate. It displays their relation with the nonzero condition. Supporting-mode stories replace the detailed numerator micro-actions with this action while retaining all formal claims and validation coverage. Old lessons without a teaching plan retain the detailed path. Voice/action mapping still preserves the full source narration and fixed order. See TEACHING_POLICY and ADR-021.

The supporting-mode `average_rate` action binds the same checked quotient, recalls the two-point line, rise and run together, and shows their ratio under one source-matched clause. It replaces four separately anchored reminders, leaving11supporting actions versus20detailed-square actions. All underlying claims and domain checks remain present.

## Request fidelity constraints

Trusted `request_math` extracts only a narrow unambiguous explicit polynomial request into the existing typed AST. It never evaluates source strings. Candidate requests are bounded; incomplete/unsupported/ambiguous notation produces no claimed function constraint. Exact polynomial equality permits equivalent presentations but rejects a changed constant or function. The explicit why-derivative-gives-slope request can require `difference_quotient`. These constraints are derived from the original creator prompt, take precedence over the model's atomic-scope proposal, and are checked before lesson compilation. A recorded creator math override supersedes them. This partial check supplements independent gold/human request-fidelity review; it does not replace it.

Resolved narrative timelines now record `final_reading_hold` with start/end/frame_count and `audio=silence`. At30fps the canonical1.5-second hold is45frames. The final caption remains visible through it; the actual audio includes corresponding silence, all source samples are retained, and the whole video must still fit60seconds. The hold is separate from the single2-second checkpoint pause. Historical exports with12tail frames are unchanged.

## Beginner explanation and layout records — C18/C19

`TeachingPlan.explanation_style` is `concept_first|concrete_beginner`, defaulting to `concept_first` only for old-record compatibility. Production compilation explicitly selects `concrete_beginner`; it is not a model-controlled permission. With a supported nonlinear polynomial quotient and assumed algebra, the trusted sequence has twelve actions in five phases (2/4/3/1/2). Concrete production uses bounded connected story cells, not the paragraph writer: up to180characters per beat and500per scene, the fixed five-phase/twelve-action shape, compiler-owned headings and model-authored text plus immutable echoed visual_cue/word_target constants. The compiler strips these constants before speech. Paragraph helper readers remain compatible. The target is 105–120 words with the same hard 135-word and measured 60-second ceilings.

`visual_math.measurements` holds two exact positive across steps (1 and 1/10), up/rate expression references and independently validated evaluation claim IDs. All formal source claims remain; original point evaluations prove the plotted coordinates without redundant display-only expansions. The 32-claim cap remains enforced. A current whole-story rewrite preserves trusted action order; no model-selected targets/actions/permissions are accepted. Cells join without inserted synthesis pauses. Introductory numbers can be exact terminating decimals generated from typed rationals; nonterminating values retain exact fractions. The model cannot supply display TeX.

Concrete renderer `layout.json` includes `mode=concrete_beginner_diagram`, per-object canonical `bbox_final_px`, slots, claim IDs, `visible_text_snapshots`, `text_collision_pairs_checked`, and transition policy/limitations. Each recorded co-visible text/math pair must clear 14 pixels on at least one axis; text stays within x=72..900 and y=240..1235. Captions occupy their existing separate area. These records describe text geometry, not complete semantic, all-frame or human readability approval.


C18/C19 correction note: the bending-hill template applies to nonlinear polynomials. Straight-line quotient lessons retain the existing supported route; do not claim that a straight line bends. Co-visible question-transition inspection found overlapping footer fades when header and question shared a frame; footer replacement now belongs only to the question action. Native fixture v3passed592text-pair checks, and frames543/552/561/573show old text gone before the question enters. Experimental hard per-cell word-count decoding produced joined words and was removed. Current writing cues are concise guidance, with the existing full-story density/duration checks unchanged. Partial source guards also reject the observed fixed-jump interpretation of a tiny step, extreme joined tokens and a height difference mislabeled as an absolute height. These do not prove all natural-language semantics.


## General connected-cell authoring and layout — 2026-11-03

Secant, polynomial-limit and assumed-support concept-first quotient routes now use the same fixed-cell transport. Their `visual_cue` constant is a compiler-owned JSON object containing typed quantity roles and verified values rather than imperative production prose. `word_target` remains guidance. Both constants must match exactly under canonical JSON before removal; the model still supplies only spoken text and bounded metadata. Action IDs/references/permissions remain compiler-owned. The successful concrete-introduction route retains its existing fixed cue strings. A requested symbolic quotient remains visible even when its algebra is familiar support.

The generic renderer now records settled `visible_text_snapshots` and `text_collision_pairs_checked`, using actual outer Text/MathTex/DecimalNumber families and the same canonical x=72..900, y=240..1235 and 14-pixel text-gap limits. The equation footer is measured beneath axis/measurement labels; the question uses its actual spoken wording and fresh verified givens. Old text disappears before its replacement enters. Bounds checks, font floors and formal ledgers remain enforced. These checks do not certify all intermediate frames, graph semantics, predicted speech alignment or human comprehension.

Storage migration3 preserves old records and adds `started_monotonic`/`clock_session` to attempts. `started` remains an audit timestamp. New elapsed charges use a matching monotonic epoch, persisted across same-boot coordinator restarts; an unreadable boot identity is limited to the current process. Reconciliation with an unknown epoch consumes the remaining budget conservatively and records an explicit event rather than guessing from wall time. Existing totals/calls/attempts are never recalculated or reset. See ADR-026 and active-time-migration.json for actual preservation evidence.

Generic opening cells now end in a question and carry an unknown/setting instead of requiring spoken recitation of the already-visible function rule. The checkpoint's spoken fact object contains only its new across positions, with a seven-word cue; exact height givens remain in the independently checked lesson and on-screen graph. The question's80-character limit is checked after authoring, so a long sentence is rejected for repair rather than forced into an unfinished decoder ending. The per-one/whole-stretch explanation must accompany division/result, not merely appear in the opening question.

## Essential domain clause and limit anchors — 2026-11-04

For generic `average_rate`/`nonzero` cells, the compiler-owned text pattern requires a spoken nonzero condition before cancellation. Facts state the excluded step and division-by-zero reason; the model still authors the sentence, and existing postchecks/formal proof ledgers remain in force. The nongraph specific-polynomial quotient also receives formula/domain facts. This is an internal authoring constraint, not a new public schema or permission.

Limit motion preserves the labeled target point and moves separate unlabeled curve samples from both sides. Single-point label candidates avoid sampled curve/known-tangent segments, axis numbers and other labels at the same readable bounds. The height-axis title clears the actual axis and numeric gutter. Settled text snapshots still do not prove all intermediate-frame or conceptual semantics; inspect the native video. See ADR-027.

Generic secant/limit/supporting-symbolic authoring transport now returns only `text` per fixed beat. Mathematical fact objects and word guidance remain compiler-owned input; extra output fields are rejected independently of constrained decoding. Header constants, action order and references stay fixed. `output_transport=spoken_text_cells_only` records this change in authoring statistics; the existing concrete introduction retains `fixed_cue_echo`. This internal optimization changes no public lesson/storyboard schema and no validation/review requirement. See ADR-028.

### Current internal domain-choice transport — ADR-029

This supersedes the decoder substring-pattern requirement and generic text-only description above. Generic cells return only `text`, except the first division/domain cell, which also returns `domain_reminder` from the exact compiler-owned choices: “Use a step that is not zero.”, “The across step cannot be zero.” or “The step must not be zero.” Both exact field sets and choice membership are independently validated. The selected sentence is prepended to that beat and the private field is compiled out. Input facts, action order, references, headings, proofs and all public schemas remain unchanged. Authoring statistics record `spoken_text_cells_with_domain_choice` when this cell exists, otherwise `spoken_text_cells_only`; concrete introductions retain `fixed_cue_echo`.

No substring-condition regex is supplied to the decoder. Natural nonzero wording is recognized by a shared Python postcheck; full-story checks and independent domain proofs remain required. Outer JSON uses compact syntax while spoken strings retain normal spaces. The measured axis title reserves its width before the adjacent line legend is placed;14-pixel settled gaps/readable font floors are unchanged.

### Spoken continuity and social metadata guard — ADR-030

Connected-cell authoring requires an ordinary word in title, social caption and next concept before speech. This private writer validation rejects punctuation/numbers alone without changing public schema compatibility. It does not certify topical accuracy.

For a polynomial limit, trusted facts explicitly separate `limiting_height` (equal to the exact point height by continuity) from `nearby_heights` (may differ but get closer). A partial language guard covers both worked narration and checkpoint answer and rejects observed nearby-height equality for nonconstant polynomials. Correct limiting-height phrases and constant-function equality remain allowed. The full independent formal ledger and human semantic review are still required; do not label a parsed/verified ledger as proof of every sentence.

### Exact caption source spans — ADR-031

Connected caption grouping measures source text through the next lexical word's start, or the beat's full character end for its last word. This includes untimed punctuation before choosing a two-line card. Source order/characters and timed word ownership remain complete; no caption text is shortened or synthesized separately. The same rendering width/font checks remain, including a blocked result for an unfit span. Public timeline/lesson/story schemas, speech speed, intentional thinking pause and final reading hold remain unchanged.

### Cover composition — ADR-032

A cover uses1080×1920source pixels. Its complete canonical readable diagram rectangle x=72..900/y=240..1235is copied at original scale into x=72..900/y=500..1495. The title occupies its own region above, at62pixels or52if needed, with at most three lines. This preserves diagram labels instead of masking their upper rows. The connected trace screenshot is selected after its settling interval and before the next action. This is a cover-only layout and does not change the video's conservative text/caption regions; actual Instagram crop still needs human preflight.

## Derivative teaching-focus metadata — ADR-033

Internal `TeachingPlan.derivative_focus` is optional `local_meaning|rule_application|definition`, default null for older records. It is stored under the existing `LessonPlan.extensions.teaching_plan` and exported teaching-plan sidecar. Public MathIntent/Storyboard/LessonPlan/etc. schema snapshots remain unchanged; no model response can set compiler proof bindings or permission.

Production compilation receives the focus inferred from the original brief. `MathIntent.mode=derivative` remains derivative when local-meaning focus adds nonzero-step quotient/limit claims internally. Worked/checkpoint function coordinates and existing derivative-value reference IDs are preserved and independently checked. The existing mathematical claim vocabulary, domain exclusion and32-claim limit stay enforced. Explicit rule mode and calls without the parameter retain their old calculation route; a required quotient cannot be discarded by a rule focus.
