# Changelog

## Unreleased — voice A narration, 2026-12-31

- The default profile is now `local14-voice-a.json`: Qwen3-TTS with one pinned computer-made reference voice, in its own worker environment. `local14.json` keeps Kokoro. Profiles without `speech_backend` are Kokoro profiles.
- A local Whisper pass checks every spoken word and supplies word times. Missing, extra, repeated or changed words reject the take; up to three fixed seeds are tried and rejected takes are kept.
- Asset checks now cover `.wav` files. The manifest and provenance record the backend, alignment method, word check, take, seed and reference origin. Public schemas are unchanged.

## Unreleased — stop storing compiled Python per worker, 2026-12-31

- Isolated workers no longer write compiled Python files. Previously each one, including every single math check, kept its own copy (about 20 MB per check) inside the job folder. Workers read the installed environment's existing compiled files instead.
- `isolation.py` is part of the render, assembly and QC cache keys and of the isolation identity. Re-run `./run.sh isolation verify` once; resuming an older job redoes those stages. Existing exports are unaffected.

## Unreleased — public repository and example videos, 2026-12-30

- Add three automated-check-passing draft videos under `examples/` with refresh instructions. Final human approval remains pending; engine behavior is unchanged.

## Unreleased — fourth-power writer guidance, 2026-12-12

- Give each power-story cell only the fact it must speak, rebalance two word shares, name what remains in the limit cue, and vary the third/fourth highlight lines. Checks, word cap, budgets and schemas are unchanged.
- The x⁴ prompt that failed on 2026-11-19 now produces a review draft with first-attempt writing. 199 tests/Ruff pass. Worker isolation re-verified on macOS 27.3.

## Unreleased — relocated model profiles, 2026-11-19

- Point the default 14B, optional 8B and optional 30B profiles (and the 14B location record) at this repository's current folder after the move from `~/Documents/ChatGPT/math reels/`. Pinned hashes, revisions and runtime versions are unchanged and the default profile re-verifies. 195 tests/Ruff pass.
- First x⁴ power-rule job failed at writing (no media); see WORK_STATUS.

## Unreleased — explain the power-rule reason,2026-11-04

- Separate named-rule explanations from direct calculations. For a monomial of degree two through four, show why equal factors create the coefficient and lower power, then why extra step terms vanish. Preserve the requested function/examples and propose local-derivative/multiplication prerequisites.
- Add exact typed identities, a polynomial-extension limit, separate contribution evaluations and fail-closed proof/domain binding. Use existing public claim/action types, unchanged schema bounds and connected local speech. Repeat immutable fact cues and word guidance at each power-story clause; validate exact echoes and report meaning/length errors together.
- Add progressive wrapped factor diagrams and co-visible text checks at unchanged fonts/gaps. Preserve native fixture failures; synthetic geometry is not whole-video AI evidence.
- 182tests/Ruff and eight unchanged public schemas pass. Fresh native AI outcome, review/export hashes and remaining gates are recorded in WORK_STATUS. No app, SFX or posting added.


## Unreleased — ordinary derivative teaching focus,2026-11-04

- Separate editorial focus from the mathematical operation so ordinary derivative explanations use the existing concrete discovery without requiring special why/definition wording.
- Preserve typed function, inputs and derivative-value IDs while adding independently checked quotient/limit claims for local meaning. Keep explicit rule/calculation, symbolic definition, straight-line/constant and old-call behavior distinct.
- Add optional internal focus metadata; eight public schemas remain unchanged.162full tests/Ruff and36focused checks pass. Native evidence remains separate; power-rule reasoning and human review are not declared complete.

## Unreleased — cover label preservation,2026-11-04

- Give the cover title a separate region; retain the full readable diagram at its original scale so the title cannot erase upper axis labels.
- Capture a connected diagram after its first trace settles, before its next action. Preserve earlier exact exports and source identities.
- Fresh default14Blimit generation completed39.9seconds with four calls and no creator override before the cover correction. Final current tests, rebuilt output and exact replay are recorded in WORK_STATUS.

## Unreleased — caption punctuation,2026-11-04

- Include untimed punctuation when fitting caption cards, preserving all source words and the connected narration.
- Actual saved-audio replay produces readable14cards instead of12with identical narration bytes, event timing and39.9-second duration.
-142full tests/Ruff and65focused story/timing checks pass. Old exhausted jobs remain preserved; the final source-frozen generation and archive are identified in WORK_STATUS.

## Unreleased — social metadata and continuity meaning, 2026-11-04

- Reject punctuation/numbers-only cover titles and social metadata before speech.
- Distinguish the height approached from neighboring heights; reject the observed false equality in worked narration and checkpoint answers for varying polynomials, while preserving correct constant-function explanations.
- Preserve both quarantined limit outputs, all original attempts/eight calls and reconstructable earlier runtime source identities. Keep exact formal/media passes separate from narrative correctness.
- Final current suite:137tests/Ruff;41targeted route tests. Fresh native outcomes and remaining gates are recorded in WORK_STATUS.

## Unreleased — domain-format and native route recovery, 2026-11-04

- Replace the excessive bounded-substring decoder grammar with a small validated ordinary-language domain choice; preserve AI-authored explanatory cells and all independent mathematical proofs.
- Recognize natural nonzero phrases; remove copied fact objects from generic replies; use compact JSON without removing spaces from speech.
- Preserve limit anchor coordinates while separate points approach; keep point labels clear of curves/tangents and axis numbers; reserve measured space for axis titles and line legends.
- Initial domain-format regression suite:122tests and Ruff passed. Full current schema/tokenizer mask walks pass for14B/30B; the former lexer failure is reproduced and preserved. Native outcomes remain per-job development evidence in WORK_STATUS, not human approval or frozen model selection.

This records actual package changes. It does not describe proposed future engine features as implemented.

## Unreleased — 2026-11-04, other-route correctness and layout

- Preserved a frozen two-case failure baseline: missing spoken nonzero restriction in all derivative-definition attempts; wrapped polynomial-limit heading outside the safe region.
- Made the essential domain reminder part of the bounded text-cell format while retaining independent source/math checks. Added complete constant-polynomial formula/domain fact transport; no native constant qualification claimed.
- Shortened limit headings, separated the axis title from numbers/axis geometry, and applied curve/tangent avoidance to single-point labels. Limit animation keeps its labeled target fixed while separate points approach from both sides. Added actual collision coordinates to diagnostics.
- Native historical-prose/timing probev4passed530text-pair checks and inspected point/approach frames. This remains integration evidence; full current tests and generation follow-through are in WORK_STATUS. Old106-test source/review archives remain unchanged.

## 0.2.5 — 2026-11-03–04, general clarity/layout development correction

- Extended connected-cell authoring to secants, polynomial limits and assumed-support symbolic definitions, with exact fact echoes and pre-speech planning-language rejection. Explicit quotient requests retain symbolic visuals. Numeric occurrence checks now respect decimal/sign/fraction boundaries and required rise/result values.
- Separated the common graph and equation/question footer, replaced text sequentially, added settled co-visible text checks and corrected extra line leading. Supporting secant arithmetic displays checked rise/run directly. Historical-timing native layout probes passed661/755pair checks; no fresh-generation acceptance is inferred from probes.
- Added frozen source/profile/lock checks and graceful current-job cancellation to the development smoke helper. Preserved all baseline/focused failures and the actual stopped run; no benchmark denominator was reset.
- Fixed a reproduced large-request pipe stall with unlinked attempt-local input descriptors. Requalified the actual seven isolation probes and five runtime controls; no restrictions or budgets changed.
- Added storage migration3 after a native wall-clock jump falsely exhausted active time. New matching monotonic epochs preserve same-boot recovery; unknown epochs conservatively exhaust remaining time. Verified all104job/855attempt rows were unchanged by migration. New clock regressions pass; current full-suite results are in WORK_STATUS.
- Preserved the technically complete30.8-second secant draft, then quarantined it because its answer was only a rate label. New checks bind per-one/whole-interval meaning to the division/result passage. After bounded rewrite failures, removed conflicting checkpoint-height recitation cues and structurally required an opening question; no old attempt or call budget was reset.
- Fresh default14Bjobef023e38 completed46.3seconds/113words/16verified claims/14media checks/958text-pair checks after one bounded story retry, with5requests including speech and no creator override. Inspected24contact frames,11settled frames, exact final frame and cover. Exact13stage replay reused all output/counters. Human listening/crop review remains pending.
-106 tests and Ruff pass. Fresh native follow-through is recorded in WORK_STATUS. The exact46-second derivative review and its88-test source archive remain immutable. No human approval, production model winner, broad reliability, app, SFX or publication is inferred.

## 0.2.4 — 2026-11-02, C18/C19 development correction

- Recorded the exact34-second draft's requested clarity/layout changes, preserving positively reviewed voice flow. Blocked that export; stopped the broad smoke and retained all failures/counters/history.
- Added concrete beginner teaching style, verified finite up/across measurements and12trusted visual actions for curved polynomial derivative stories. AI-authored connected cells join into one speech request; straight lines retain the supported existing route. Familiar algebra remains independently proved.
- Added dedicated visual regions, larger labels, co-visible text collision checks, sequential replacement fades and a corrected simultaneous header/question transition. Removed experimental word-count grammar after joined-word failures; concise cues and partial source checks catch observed quantity errors without claiming complete prose proof.
- Default14Bjob9f209bc6completed46.233seconds/113words/30verified claims/14media checks/628text-pair checks, no creator override. Preservedv1then fixed a one-frame final-caption drop; exactv2has5persisted local requests,27inspected contact frames and a visible final caption. All13stages replayed unchanged. Human clarity/listening/crop approval remains pending.
-88tests and Ruff pass; eight schemas exported. Current source/review archives and QA are recorded in PACKAGE_CONTENTS. No model-selection winner, broad reliability, optimized-host claim, app, SFX or publication is inferred.

## 0.2.3 — 2026-11-02, ordinary-prompt reliability work

- Preserved fresh default14B and optional30B failures on the same ordinary derivative prompt. Found a changed requested polynomial and repairs dropping already-fixed connections.
- Added narrow typed request-fidelity checks without evaluating expression strings; wrong functions/mode trigger bounded lesson repair. Preserved creator override semantics and equivalent-polynomial presentations. Unknown/ambiguous notation is left unclaimed.
- Average-rate local edits preserve ratio/nonzero/simplification connections without repeating unchanged downstream simplification. Missing worked-limit values are repaired before mapping; scalar-rate/tangent-line errors and omitted worked derivative names have targeted repairs. Unrelated compression edits no longer follow incidental wording advice.78tests and Ruff pass.
- Initial current-source smoke passed3/5supported plus2/2unsupported requests. The focused secant/limit retest subsequently passed2/2with independent answers and complete media. Preserved both failures and added targeted spoken-notation repair, continuity-before-motion ordering, and supporting checkpoint answers ending on their result instead of requiring extra highlight narration.
- Prepared24development/12held-out inputs with separate independent keys and checksums; no formal selection trial has run.
- Added explicit profile/case/output controls to the existing engineering smoke driver, and quarantine for independently detected brief mismatches. No selection/soak success inferred.
- Added a1.5-second quiet final reading hold after exact-frame review showed the answer appearing near the end. The final caption stays visible, all source audio is preserved, and the same60-second cap applies. Earlier exports unchanged.
- Recorded actual20-core GPU/Metal inventory and limited power/pressure/swap snapshots. Thermal query errors and unmeasured energy remain explicit. No system settings changed.

## 0.2.2 — 2026-11-02, curriculum-stage revision

- Recorded C17: explain the new curricular idea and its reasons; infer reasonable proposed entry skills; keep familiar supporting simplification brief and visible. Added TEACHING_POLICY and ADR-021, portable teaching metadata, explicit production algebra role and supporting-mode choreography. Detailed algebra and full independent proofs remain available.
- Added four behavior tests;65tests and Ruff pass. Schemas exported. Actual new native result is tracked in WORK_STATUS, separately from fixture evidence.
- Recorded the user's exact55.9-second draft feedback: “Pacing and explanations work.” No rubric ratings or full approval inferred.
- A fresh pre-C17 native run67e9ea3e146e40a1a861bf66999786b5 completed56.633seconds/130words/20events/29verified claims,14media checks plus layout,7local adapter requests, no creator overrides. Exact13stage replay passed. Preserved its matching61-test source checkpoint separately. Optional30Binstruct profile used; default14Bunchanged. This is development evidence, not model-selection, broad reliability or human acceptance.
- Preserved the first failed C17anchor run and cancelled the second after developer transcript review caught misleading nonlinear proportionality and a missing average-rate connection. Added partial pre-synthesis guards and focused source-edit targets; no success inferred from technical checks.
- Completed fresh C17automatic draft adb33a1838bd462da22b54bde64e3e79:33.833seconds/73words/11actions/one speech chunk/29verified claims/14media checks plus layout/six local requests/no creator overrides. Developer inspected29exact frames;13stage replay and export hashes pass. Below-preferred duration warning retained; no full human approval inferred.
- Kept the slower voice,60-second maximum, existing budgets, local-only generation and deferred sound design unchanged.

## 0.2.1 — 2026-11-01, editorial revision in progress

- Found and removed unrelated calculus/square instructions from other subject prompts. Added compact subject-specific facts and whole-paragraph writer bounds with relevant lexical requirements.59source tests and lint pass. Exact-span repairs now use only current unresolved feedback, after native attempts exposed stale-error repetition. Equivalent square ASTs retain full algebra choreography, and runtime asset closure now pins separate chat templates. Earlier failures remain preserved. Native checks exposed and rejected forced joined keywords, omitted reasons, misplaced algebra/limit anchors and overlong prose. Added partial source/action guards and a mapper-only retry regression. One optional pinned local instruct challenger is being provisioned; the14Bdefault remains unchanged. Current native state is tracked in WORK_STATUS. The previously reviewed video and exact exports are preserved.

- Replaced per-beat production writing with paragraph-first authoring and exact source anchors; required a short checkpoint answer and trusted semantic headings. Fixed validation checkpoint failure handling and included TTS in the model-request budget. Current46tests and source lint pass; actual generation verification remains separately recorded.
- Recorded C14: voice flow improved, but pacing, conventional notation and causal teaching still need correction. C16 keeps the hard60-second limit and necessary information. C15 defers sound design. No new approval.
- Added independently verified canonical function display, checked quotient numerator presentations, explicit horizontal/vertical changes and derivative naming, slower0.82voice profile and bounded local concise-editing retries. Completed a55.9second/124word causal review with20events,28claims and38contact frames, using unchanged prior local AI narration plus a documented trusted-heading override.14media checks plus layout pass; the user later confirmed its pacing and explanations work, without full approval. This is not a fresh unedited automatic trial.

- Added automatic contact-sheet review assets from exact social-export frames, with frame/time/reason metadata and review-page links. Actual generation/creator-narration-edit verification is tracked in WORK_STATUS. The previously shown tangent draft is preserved.

- Responded to the user's review: connected speech, discovery storytelling and narrator-cued progressive math animation take priority over broad benchmarking. No human approval occurred.
- Replaced per-caption synthesis for narrative reels with one connected Kokoro request and native predicted word timings. Captions wrap independently; a measured quiet gap receives the checkpoint pause.
- Added bounded trusted curve/point/secant/tangent and equation actions; local AI writes plain-language clauses while code owns choreography and references. Added independently checked intermediate arithmetic displays.
- Added regression fixtures for source continuity, answer-word cues, trusted-action ownership and false intermediate calculations. At that checkpoint41tests and lint passed. The28.3s/72word sample had one native chunk and11events with math/media/layout passes; the user later requested slower causal teaching and conventional notation. No approval.

- Corrected export CLI manifest hash reporting to match actual copied bytes and the review target, with a regression assertion. Recorded one legacy TTS request in the existing candidate counter8→9 without new inference or reset; review-bundle refresh preserved video and old draft.
- Verified exact13-stage replay and 12-stage reuse on a publishing-copy repair, with 3 model calls unchanged, old output preserved and exact video unchanged. Draft exports verified.

## 0.2.0 — 2026-11-01, engine development

- Implemented the authorized engine-only prompt-to-video path with local pinned MLX text and Kokoro workers, Manim/FFmpeg, exact Fraction compilation and independent SymPy checking, persistent budgets/checkpoints, creator overrides and hash-bound review/export.
- Verified actual native worker boundary and runtime controls on this M5 Pro48GB. Denied networking, no paid generation APIs and no automatic posting.
- Preserved failed development jobs. Latest static-template smoke run:5/5 supported cases and2/2 expected unsupported cases passed automated/gold checks. These development results do not establish human acceptance, optimal model selection or 20-job reliability.
- Implemented the nonzero-increment derivative quotient and separate extension limit for specific polynomials. General unknown-function proofs remain unsupported.
- Kept the original documentation ZIP historical. No learner app or account integration was built.

## 0.1.0 — 2026-10-26

- Completed the source-of-truth documentation package following the user's resume request.
- Preserved confirmed product decisions and separated technical proposals, hypotheses and unknowns.
- Added versioned data contracts, social strategy, repository/CLI plan, M0–M4 milestones, traceable acceptance gates, tests, risks, ten proposed ADRs, operations, Codex instructions and the initial M0 prompt.
- Added an original secant-slope worked example and review/benchmark/publication templates.
- Consolidated primary-source model/hardware/runtime checks and documented retrieval/compatibility limits.
- Specified offline generation, constrained storyboard compilation, explicit math coverage, local TTS, bounded retries/checkpoints, human review and app-portable content.
- Reviewed numeric/default ownership, links, example arithmetic and archive integrity; see DOCUMENTATION_QA.md for actual checks and limitations.

No engine code, model download, hardware benchmark, public post or app was produced.

## 0.1.0-draft checkpoint — 2026-10-26

- Drafted the first nine substantive documents plus README.
- Paused when the user requested a stopping point.
- Saved a partial ZIP and WORK_STATUS checkpoint with remaining sections and research limitations.

The draft ZIP is a historical partial snapshot. Use the final versioned package for the complete handoff.

