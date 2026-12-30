# Curriculum, linked reels, and future app compatibility

Status: broad curriculum, linked concepts, optional placement/skip and future app are confirmed directions; structures and sequencing below are proposals.

## Curriculum layers

Use `domain → course/path → unit → concept → lesson variant → media rendition`. A concept is stable knowledge, a lesson is one explanation of it, and a video is one rendered delivery. Do not make Instagram posts the curriculum database. One concept can have intuitive, worked-example, misconception and practice variants without changing its identity.

Long-term domains include arithmetic, pre-algebra, algebra, functions, geometry, trigonometry, precalculus, single/multivariable calculus, linear algebra, discrete math, probability, statistics and differential equations. This is a roadmap taxonomy, **not validated content coverage**. Regional course/standard alignments are optional mappings added with evidence and revisions, not hardcoded universal grade labels.

## Concept metadata

Each concept needs stable `concept_id`, human title, domain/tags, learning objective, known prerequisites, suggested next concepts, difficulty estimate, expected notation, misconceptions, source provenance, support status and revision. Store prerequisite edges separately from recommended-next and related edges.

Required prerequisites form a directed acyclic graph; validate cycles and dangling references. “Related” links may cycle. Suggested next links may branch. A reel has an optional series/path position for publication; position is not its ID and is not a universal prerequisite relationship.

Support status must distinguish `planned`, `metadata_reviewed`, `generation_supported`, `math_validator_supported`, `content_reviewed`, `published`. Do not collapse these into a single “done” flag. A domain can have reviewed metadata while most lesson generation remains unsupported.

IDs use durable namespaces, e.g. `math.calc.derivative.secant-slope`, with revisions separate. Renaming a title does not change an ID. Merging/splitting concepts requires redirects and migration notes; never recycle deleted IDs.

## Proposed first chain

| Order | Concept ID | Single objective | Prerequisites |
|---|---|---|---|
| 1 | `math.calc.derivative.secant-slope` | Compute average rate of change between two stated points. | Function values, coordinate slope, arithmetic |
| 2 | `math.calc.derivative.tangent-intuition` | Explain a tangent as the limiting direction of nearby secants. | Secant slope; informal limit intuition explicitly introduced |
| 3 | `math.calc.derivative.definition` | Interpret the difference quotient and its limit for a polynomial example. | Secant slope, tangent intuition, local limit basics |
| 4 | `math.calc.derivative.power-rule-example` | Apply the power rule to a stated polynomial and distinguish slope from value. | Derivative meaning, exponent arithmetic |

These are candidate reels, not a complete calculus syllabus. Add external prerequisite stubs with `metadata_reviewed` or `planned` status so graph validation does not depend on nonexistent IDs. The pilot can briefly introduce a prerequisite rather than pretending viewers have watched prior posts. If a definition needs more than one reel, split it explicitly.

## Lesson-level pedagogical data

Store primary objective, prerequisite assumptions, explanation, spoken segments, mathematical claim ledger, typed expressions/domains, diagram semantics, misconceptions addressed, checkpoint prompt/answer/explanation, alternative next steps, estimated and actual duration, source notes, content review and revision status.

Checkpoints should ask for an action: predict a slope change, identify an invalid cancellation, or compute a new small example. Avoid merely “does that make sense?” Keep assessment answer keys separate from public display fields so a future app can withhold them. A public Instagram reel may reveal the answer after a pause or put it in a caption; export records which choice was made.

## Future app contract

| App capability | What the engine preserves now | What is deferred |
|---|---|---|
| Feed/navigation | Stable concepts, prerequisites, next links, duration and language | Feed UI, delivery service, ranking |
| Optional placement | Skill/objective tags, prerequisite map, separate item/answer assets | Placement design, calibration and learner inference |
| Skip/choose starting point | Explicit concept/path identities and entry links | Learner state and navigation controls |
| Revisit/confusion recovery | Misconceptions and alternative lesson variants | Adaptive rules and recommendation experiments |
| Practice/retention | Independent checkpoint variants and answer explanations | Scheduling, mastery estimates and effectiveness study |
| Accessibility | Clean master, captions, descriptive transcript, diagram semantics | App player/preferences and localization UI |
| Offline/local use | Content-addressed self-contained export | Mobile packaging/sync policies |

Do not build an authentication or cloud data layer solely to “prepare for the app.” Versioned exports are sufficient for v0.1. Keep media format and schema independent of a hypothetical framework.

## Learner semantics to preserve

A future state model can distinguish `unseen`, `exposed`, `attempted`, `demonstrated_on_item`, `skipped`, `needs_review`. A watched or skipped reel must not automatically become mastered. Optional placement is skippable, supports “I don't know,” and should give a reversible suggested start. These are design intentions, not an implemented assessment system.

No learner personal data is needed in this engine. Future telemetry/learner models require separate scope, consent and privacy design. Store production observations against content revisions now; do not create speculative student profiles.

## Export and migration

An export manifest contains schema version, concept/lesson IDs and revisions, language, asset-relative paths/hashes, prerequisite references, transcript/captions, claims/checkpoint data, rights/provenance and review status. Keep optional Instagram publication metadata in a destination namespace. A future importer must validate versions and hashes, reject unsupported major schemas, and preserve known optional extension fields.

Use explicit content-schema migrations with fixtures. Re-rendering to another aspect ratio or language creates a rendition/variant linked to the same concept, not a new concept. Corrections create lesson revisions and invalidate affected approvals; publication records keep the original revision for auditability.

## Proposed entry skills, not learner mastery

Under C17, lesson metadata carries the assumed entry skills, concepts to explain and brief reminders. These are inferred from curriculum stage and the stated audience, then labeled `curriculum_stage_proposal_not_student_assessment`. Prerequisite stubs remain portable content links. They do not establish that a real viewer knows the prerequisites, constitute placement results or require implementing the future app. Explicit audience requirements control the explanation depth. See [TEACHING_POLICY.md](TEACHING_POLICY.md).
