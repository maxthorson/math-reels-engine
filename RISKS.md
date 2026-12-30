# Risk register

Status: prospective risks, not observed engine incidents. Likelihood is an initial qualitative estimate. The creator is the accountable owner; Codex implements and records the controls within adopted milestones.

| ID | Risk | Likelihood / impact | Detection and prevention | Response / owner |
|---|---|---|---|---|
| K01 | Fluent explanation contains wrong math or hidden assumptions. | High / critical | Independent gold cases, typed claims/domains, false/unknown blocking, full human semantic review | Stop affected revision, correct source and descendants, re-review; creator + validation maintainer |
| K02 | Automated claim ledger misses an extra spoken/visual claim. | Medium / high | Bind structured expressions; compare transcript, plots and social copy in review | Treat ledger coverage as partial semantic evidence; improve regression case; reviewer |
| K03 | Model repository exists but chosen runtime/quantization fails locally. | Medium / high | Exact local load smoke and model/runtime matrix before activation | Preserve failure, test verified alternative locally; no cloud fallback; runtime maintainer |
| K04 | Memory pressure, swap or thermal slowdown makes generation disruptive. | Medium / high | Serial heavy stages, short contexts, process/pressure observations, soak | Defer/pause, terminate bounded workers, choose smaller passing profile; operator |
| K05 | Native isolation cannot run the intended toolchain with required restrictions. | Medium / high | Early M1 feasibility spike, real canaries and intended render under same restrictions | Keep gate incomplete; propose a tested alternative backend; security maintainer |
| K06 | Generated input escapes through TeX, media protocols, paths or code. | Medium / critical | Constrained DSL, typed math, fixed subprocess builders, no raw TeX, actual OS boundary | Quarantine job, investigate, no unrestricted rerun; security maintainer |
| K07 | Runtime fetches a missing voice, tokenizer, font or dictionary. | Medium / high | Explicit provisioning inventory, clean-job offline tests, local-only loading | Fail with exact missing asset; provision separately if authorized; runtime maintainer |
| K08 | TTS misreads math or speaks too fast for the visuals. | High / medium | Pronunciation suite, measured segments, listening review | Lexicon/segment repair, split dense lesson; editorial owner |
| K09 | Thin math, captions or labels are cropped/unreadable after upload. | Medium / high | Conservative boxes, minimum sizes, final frame checks, actual Instagram preview | Revise layout/rendition, re-review exact asset; media/editorial owner |
| K10 | Deterministic validation or render failure causes endless repair. | Medium / medium | Persistent attempt/call/global ceilings, failure taxonomy, queue visibility | Stop with diagnostics; fix trusted code rather than model-driven installs; engine maintainer |
| K11 | Crash corrupts state or reuses stale approval. | Medium / high | Atomic files, transactions, reconciliation, hash-bound reviews and invalidation tests | Restore/reconcile, invalidate affected descendants and approval; storage maintainer |
| K12 | Model/dependency update changes behavior silently. | High / high | Immutable asset revisions, environment locks, prompt/schema hashes, regressions | Roll back or promote only with new evidence and ADR; runtime maintainer |
| K13 | Broad curriculum is mistaken for broad validated coverage. | High / high | Per-concept/validator support matrix; small supported release slice | Publish only reviewed supported content; expand by bounded validators/templates; curriculum owner |
| K14 | Short format becomes entertaining but educationally empty. | Medium / high | Atomic objective, meaningful visual explanation and independent checkpoint | Rework content; measure clarity/transfer separately from views; editorial owner |
| K15 | Content licensing/voice/font/music provenance is incomplete. | Medium / high | Asset inventory, original examples, source notes, no music/cloning requirement | Replace uncertain asset before publication; creator |
| K16 | Instagram requirements or UI change. | High / medium | Destination preset isolated from lesson data; account-specific upload preflight | Re-export/review destination variant; creator |
| K17 | Social engagement is misreported as learning effectiveness. | Medium / high | Separate production, audience and learner evidence tables | Correct claim/report; design a suitable evaluation later; creator |
| K18 | App architecture/branding work consumes time before engine reliability. | High / medium | Explicit non-goals, milestone scope, metadata-only app compatibility | Return to current gate; require separately adopted expansion; creator |
| K19 | Private prompts or credentials leak through logs/public bundles. | Medium / high | No secrets in runtime env, minimal logs, public/private artifact split | Stop export, remove exposed access if any, fix bundle tests; operator |
| K20 | Small benchmark sample or tuning leakage creates false confidence. | High / medium | Frozen held-out set, independent gold, raw failure denominator, stated reviewer limits | Re-evaluate with fresh held-out cases, restrict claims; evaluator |

## Release blockers versus watch items

Wrong formal math, unresolved claim validation, failed isolation/offline enforcement, missing provenance/required media, and false approval state block the corresponding release gate. Advisory speed misses, uncertain audience interest and an unchosen brand are watch items; record them without relaxing correctness or expanding scope automatically.

## Incident record

Each actual incident should record: date, job/lesson revision, affected artifact hashes, observed behavior, expected behavior, exposure/publication status, root cause if known, immediate containment, corrective change, regression case, reviewer and closure evidence. Do not record a hypothesis as a proven root cause. Preserve prior approved/published revisions for traceability.

## Reassessment

Revisit this register at each milestone and after any mathematical correction, isolation violation, model/runtime change or public publishing incident. Update likelihood based on actual evidence; no risk is “resolved” merely because a mitigation is written here.

## Observed engine risks — 2026-11-01

| Observed risk | Action and remaining limit |
|---|---|
| Valid JSON with wrong numeric/reference semantics | Initial raw-plan smoke failures preserved; adopted typed intent plus exact Fraction computation and independent SymPy checks. Natural-language/brief fidelity remains human-reviewed. |
| A model cannot repair a generic reference error | Actual-ID decoding, narrower graph-point vocabulary, exact proof-pointer inference, compact mathematical diagnostics; three-attempt budget retained. |
| Derivative graph is a poor substitute for original-curve tangent intuition | Initial frame review caught this; graph validator now rejects derived-function plots in slope lessons. |
| Labels leave the conservative Instagram safe area | Actual Manim geometry blocks rendering; corrected observed axis-label placement. Current Instagram cropping still requires manual preview. |
| Environment import behavior changes under desktop hidden-file handling | Use explicit source paths via run.sh and trusted workers; avoid relying only on editable-install .pth discovery. |
| Legacy native boundary breaks on future macOS | Exact identity-bound canary gate; real Metal/media allow tests; fail closed on unavailable boundary. No signed-helper claim. |

## Observed editorial risk — connected narration revision

A reel can pass exact arithmetic and media QC while teaching poorly. The user's first review identified real choppiness, static visuals and disconnected spoken notation. These are release-blocking editorial findings. Connected speech and word-cued actions address their mechanism, but native predicted timestamps can drift and a model can still write an incoherent story or invent a spoken detail. Fixed visual cues and independent intermediate-math proofs reduce that risk; watching and listening to the exact export remains necessary.

Over-tight decoder word limits also produced truncated/joined words in development. Do not trade intelligibility for a one-chunk metric or accept a malformed script to meet a speed target. Preserve failed runs; use short-clause guidance and explicit per-step cues, then evaluate the actual script/audio. A single request may contain multiple native model chunks; record the count honestly.

C14/C16 add a measured tradeoff: necessary causal reasoning at a slower pace must still fit60seconds. Several fresh writers exceeded the135-word density ceiling or omitted a spoken nonzero restriction, even after rewriting. Paragraph-first authoring with exact anchors, required short question/answer fields and integrated corrections reduces bookkeeping but has not established reliable causal authoring. Keep those failures in the denominator. A reviewed video using preserved AI prose and a heading override is development evidence, not a fresh automatic pass. Do not solve this by dropping reasons, speeding the voice, silently splitting/extending or relaxing validation. Sound design remains deferred under C15.

Native instruct-model setup exposed a separate chat-template asset absent from a suffix-based inventory. The missing-file failure is preserved; the exact pinned template is now included and old profiles reject untracked runtime data. An AST-normalization mismatch also suppressed square-specific explanation steps for x²+0 despite mathematical equivalence; equivalent-input regressions now preserve full square choreography. Whole-paragraph repairs can copy faulty reasoning unchanged on multiple local models, so bounded exact-span repairs replace only identified source passages and rerun all gates. These mitigations remain partial; final teaching quality is still human-reviewed.

## Observed general clarity and timing risks — 2026-11-03

Fact-bound story cells can still produce empty rate labels, production directions or incomplete questions. Immutable fact objects, partial pre-speech checks and post-authoring question-length repair now reject observed errors; exact math does not prove prose meaning. Native images also showed coordinate text touching graph lines despite passing text-only checks. Endpoint placement now checks candidate boxes against sampled curve/connector segments and actual axis/other labels, followed by rendered-frame inspection. No claim covers every intermediate frame or future curriculum.

A slow-starting renderer exposed a stranded large-input pipe write; a delayed-reader regression reproduced it. Unlinked attempt-local input descriptors fix delivery without broader execution permissions. A subsequent native run exposed wall-clock changes being charged as active time. Matching monotonic epochs now control measured elapsed charges; unknown epochs conservatively consume remaining budget. Preserve both failures and prior measurements rather than rewriting history. Frozen selection/soak and human review remain separate gates.

## Observed semantic coverage gap — 2026-11-04

K01/K02 occurred in the limit route: exact claims and technical media passed while a later draft falsely equated nearby heights with the exact point height. Another had a punctuation-only cover title. Both exports were preserved and quarantined; the final original writer budget is exhausted. Input facts and partial source guards now cover these observed errors before speech. A true formal ledger, parser success or meaningful-word check still cannot certify the whole explanation or social copy. Preserve full human semantic/listening review and evaluate fresh jobs; do not endlessly reset failed jobs or substitute a canned per-reel creator script to inflate automatic success.

## New-rule explanation scope — ADR-034

Selecting one step term per factor can sound as though only one factor changes. Trusted facts explicitly say all factors change together and mixed terms exist; the displayed full expansion and limit are exact. Partial wording checks cannot prove the narrator made this distinction understandable. Review the complete spoken story with its factor highlights. Nonmonomial/higher-degree or detailed-algebra explanation targets currently stop rather than borrowing this proof or changing the requested function. Large coefficients may still exceed visual density; a formal math pass cannot waive the renderer's readable-size gate.
