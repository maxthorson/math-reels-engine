# Explain the new idea at the student's curriculum stage

Confirmed policies C17–C19, clarified by the user on 2026-11-02. The field layout, action selection and word targets below are adopted implementation choices, not additional user requirements.

Each reel should make its learning objective understandable through a connected discovery. Give the new concept its reasons. Use skills a student would reasonably have learned before reaching this topic without reteaching each one. A visible, briefly narrated simplification can support a calculus explanation; distribution or factoring needs more explanation when it is itself the learning target or the brief requests it.

Before writing, record three distinctions: assumed entry skills, concepts to teach in depth, and brief reminders needed to avoid a misconception. Infer reasonable entry assumptions from the topic, prerequisite graph and stated audience. Explicit audience instructions take precedence. These are proposals about a lesson's audience, never measured mastery or facts about a real student. This policy adds no assessment, learner profile or app.

For the current introductory derivative example:

| Treatment | Content |
|---|---|
| Assumed support | Reading coordinates, basic arithmetic and polynomial algebra; division as a per-one comparison |
| Briefly visible | Verified across/up measurements and their ratio; supporting algebra stays brief or behind the scenes |
| Explain carefully | What across/up measurements mean; why a whole stretch differs from one spot; why bringing the second spot closer isolates that spot; only then name its exact steepness the derivative |
| Essential reminder | The horizontal step stays nonzero during division; taking a limit is not dividing by zero |

The target is an understandable causal connection, rather than a narration of every operator. Keep conventional notation, connected speech, progressive visuals, a fresh checkpoint and an answer that links back to the method. The user confirmed pacing and explanations worked for the earlier exact 55.9-second draft; that feedback does not approve a different export.

The planner emits `algebra_role`: `assumed_support` or `learning_target`. Trusted code constructs a bounded `TeachingPlan` and attaches it to lesson metadata. The historical concept-first path with assumed algebra uses one `average_rate` action to recall the connecting line, rise, run and their ratio together; the quotient story then has one `quotient_simplify` action in each example, retaining the source ratio, its checked simplified value and the nonzero condition. With algebra as a target, the detailed square sequence remains available. Ordinary arithmetic micro-actions are similarly condensed only in supporting mode.

All formal calculation claims remain independently validated in both modes, including intermediate algebra that is no longer narrated separately. A shorter explanation cannot waive correctness, domain, layout, timing or review requirements. Old drafts without a teaching plan retain their historical detailed path. New production planning requires an explicit role. Review bundles include `teaching-plan.json` as an auditable content assumption, not a learner record.

Concrete beginner stories target 105–120 spoken words to give meaning room to develop; the legacy concept-first supporting path targets 90–110 and detailed algebra targets 105–120. These are revisable engineering guidance, not minimum explanation requirements or duration guarantees. The existing 135-word density ceiling and measured 60-second maximum still apply. Do not speed through the new reasoning to fit familiar algebra. Keep the approved slower voice profile unchanged unless separately justified. Sound design remains deferred under C15.

Review the actual narration and video: does the new concept have a clear reason, do assumed skills match the proposed entry stage, and does the brief algebra cue accompany the transformation? Formal checks and partial language guards cannot establish that a human learned the idea. Runtime evidence and remaining limits belong in [WORK_STATUS.md](WORK_STATUS.md).

## Concrete meaning and spacious visuals — C18/C19

The user rejected the exact 34-second draft for unclear terminology and overlapping elements, while affirming its voice flow. Current production sets `explanation_style=concrete_beginner`. For a supported nonlinear specific-polynomial derivative with assumed algebra, this selects a twelve-action discovery: picture a curved path; locate one spot; compare a second spot using across and up; explain the ratio; bring it closer because the path bends; interpret the settled value; then introduce derivative. A fresh question and method-linked answer follow. This is an adopted implementation, not a fixed spoken script. The local AI writes connected story cells from verified quantities, already aligned with trusted visual steps; all cells join into one continuous speech request. This avoids cutting phrases or trying to fit an incompatible paragraph to fixed anchors. Secants, polynomial limits and supporting-algebra symbolic definitions also use connected cells; remaining routes retain paragraph-first mapping. Never equate a derivative with an exact whole-unit height change on a curved graph.

Optional secant/tangent/quotient terminology is omitted from this introductory path. Division uses a positive gap explained in ordinary words. All original formal mathematical claims, including quotient algebra and domain restrictions, remain independently validated. Four additional exact evaluation claims prove the two finite up/rate samples. Unused expanded coordinate substitutions need not be generated when the original evaluation already proves the plotted point. Detailed algebra remains available for an algebra learning target.

Use dedicated heading, graph, measurement/result and caption regions. No explanatory text is placed on the curve. Replacement text fades out before new text enters the same region. Check co-visible text/math bounding boxes for pairwise collisions and at least 14 pixels separation at 1080-wide canonical resolution, as well as screen bounds. This does not prove graph semantics, voice alignment or human readability; inspect actual rendered frames and listen to the video. Voice, speed, hard duration, resource limits and exact-export human review remain unchanged. Sound design stays deferred.


C18/C19 correction note: the bending-hill template applies to nonlinear polynomials. Straight-line quotient lessons retain the existing supported route; do not claim that a straight line bends. Co-visible question-transition inspection found overlapping footer fades when header and question shared a frame; footer replacement now belongs only to the question action. Native fixture v3passed592text-pair checks, and frames543/552/561/573show old text gone before the question enters. Experimental hard per-cell word-count decoding produced joined words and was removed. Current writing cues are concise guidance, with the existing full-story density/duration checks unchanged. Partial source guards also reject the observed fixed-jump interpretation of a tiny step, extreme joined tokens and a height difference mislabeled as an absolute height. These do not prove all natural-language semantics.

## Ordinary derivative explanations — ADR-033

Teaching focus is separate from the requested operation. A prompt asking to explain derivatives as slope now selects `local_meaning` even without the word “why”. The typed intent remains derivative, while trusted compilation adds the exact nonzero-step quotient/limit proof needed for the existing concrete discovery. Reasonable proposed entry skills are reading coordinates, division as a per-one comparison and familiar algebra; secant/tangent terminology is not presumed mastered.

A direct calculation command keeps `rule_application`. Under ADR-034, a named power-rule/derivative-rule/formula explanation instead selects bounded `rule_explanation`. A requested symbolic quotient keeps `definition`. Old records/callers without a focus retain their prior calculation path. `TeachingPlan.derivative_focus` records this editorial choice; it is not a learner assessment. Narrow wording recognition does not prove complete intent understanding. Power-rule new-concept reasoning uses its own bounded route below; its native and human acceptance remain separately recorded.

## Explaining a new power rule — ADR-034

A named rule explanation uses `rule_explanation`; a calculation uses `rule_application`. For the supported monomial degrees two through four, assume local-derivative meaning and familiar polynomial multiplication as proposed entry skills. Explain why each equal factor supplies one contribution, why the other factors leave one fewer position factor, and why the extra step terms vanish after division and shrinking the step. Show familiar expansion compactly instead of narrating every multiplication. Every factor changes together; choosing a contribution is selecting terms from the expansion, not changing only one physical factor.

The exact typed identities, full derivative and numerical answers remain independently checked. An explicit detailed-algebra target needs another appropriately scoped lesson and is currently blocked by this compact template. Keep connected speech, unchanged voice flow, a fresh checkpoint, readable separate regions and the same duration limits. Partial prose checks are supplements to exact human semantic review.
