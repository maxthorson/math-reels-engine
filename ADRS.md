# Architecture decision records

The ten records below preserve their original proposal text. **Adoption update, 2026-11-01:** the user authorized the video engine. ADR-001, 002, 004–007, 009 and the metadata-only scope of 010 are adopted for engine 0.2.0. ADR-003 uses Qwen3-14B 4-bit provisionally after development failures with 8B; comparative selection and soak remain unpassed. ADR-008 uses the actually tested legacy Seatbelt compatibility backend on this exact Mac, with an explicit durability limitation, rather than assuming a signed helper exists. See IMPLEMENTATION_EVIDENCE.md for actual evidence. The original statuses below are historical.

Originally, all ten technical ADRs below were **proposed**. Confirmed product constraints are C01–C10 in SOURCE_OF_TRUTH; they are not evidence that the user has already approved every implementation detail. Adoption of a scoped implementation request can accept the relevant ADRs for that scope, with date and evidence recorded. No production model/voice/encoder had been selected at the original documentation release.

## ADR-001 — Offline generation with a separate provisioning path

**Status:** Proposed. **Constraints:** C07–C09. **Decision:** after explicit setup, generation uses local assets and denied runtime networking, with a $0 generation API budget and no cloud adapter/fallback in v0.1. Provisioning and manual publication are separate modes.

**Alternatives:** hosted authoring/rendering; automatic online fallback; unrestricted runtime downloads. **Rationale:** matches local hardware optimization and recurring-usage goals while making missing assets visible. **Consequences:** installation needs a complete asset inventory and repeatable offline tests; local model quality becomes a real constraint. **Acceptance evidence:** G05/G07 and a denied-network end-to-end run. **Revisit:** only if the user explicitly changes the cost/privacy direction.

## ADR-002 — Small CLI coordinator and replaceable workers

**Status:** Proposed. **Decision:** Python core, strict JSON contracts, SQLite/files, narrow planner/TTS/render/encoder adapters and subprocess workers. Separate locked environments if dependencies conflict.

**Alternatives:** monolithic notebook; distributed job service; full native app first. **Rationale:** the user needs a reliable production engine before a product UI. **Consequences:** local CLI/report workflow initially; adapter compatibility and versioning require tests. **Acceptance evidence:** M0 fixture, doctor and recovery tests. **Revisit:** when actual review/production use justifies a small UI or richer queue.

## ADR-003 — MLX-LM baseline and measured local model selection

**Status:** Proposed. **Decision:** benchmark the verified Qwen3 8B/14B 4-bit MLX candidates; activate only a pinned profile that passes local tests and quality gates. MLX is the initial Apple Silicon route, not an assumption of universal model support.

**Alternatives:** llama.cpp/GGUF, another local runtime/model, hosted models. **Rationale:** documented MLX candidates exist and match target hardware; evidence must select the actual winner. **Consequences:** host/Metal verification and runtime locking; a newer MLX-VLM conversion is not automatically a text-runtime substitute. **Acceptance evidence:** M2 smoke, M3 comparison and chosen-profile report. **Revisit:** documented compatibility or qualified-throughput failure. Local alternatives can be proposed without changing the local-first requirement.

## ADR-004 — Constrained scene data compiled to Manim Community

**Status:** Proposed. **Decision:** AI authors lesson/storyboard data; trusted templates build Manim scenes. Cairo is the initial renderer baseline. No arbitrary generated Python, raw TeX or callbacks.

**Alternatives:** execute model-written Manim code; diffusion video; manually animate every reel. **Rationale:** explicit math/visual semantics support validation, repairs and replay while automating the whole video. **Consequences:** a bounded primitive vocabulary and template engineering; unsupported diagrams must be identified honestly. **Acceptance evidence:** M1 fixture and M2 four-concept chain. **Revisit:** measured template coverage limitation; add reviewed primitives before considering a broader execution surface.

## ADR-005 — Typed mathematics and explicit validation coverage

**Status:** Proposed. **Decision:** construct supported SymPy expressions from a bounded AST, check exact math/domains in killable workers, and return explicit false/unknown/unsupported/error outcomes. Human review checks semantics outside formal coverage.

**Alternatives:** trust LLM self-critique; parse arbitrary expression strings; numerical sampling as sole proof. **Rationale:** mathematical correctness needs more than fluent generation. **Consequences:** narrow initial validator support; extra work for new topics; no claim of formal proof of all prose. **Acceptance evidence:** independent gold/adversarial tests and per-claim reports. **Revisit:** add supported methods with explicit fixtures, not by widening an eval-based parser.

## ADR-006 — Local speech segments determine timing

**Status:** Proposed. **Decision:** test Kokoro-82M via MLX-Audio first, pin voice/lexicon/assets, synthesize semantic segments, and derive timing from measured samples. FFmpeg assembles/normalizes/encodes with a measured encoder profile.

**Alternatives:** paid TTS; estimated speech timing; word-level alignment service; live voice cloning. **Rationale:** local narration and segment timing are adequate for a dependable first pipeline. **Consequences:** pronunciation review, offline dictionary provisioning and sentence-level captions; no claim that a card guarantees good math narration. **Acceptance evidence:** offline sentence suite, listening review, G06/G09. **Revisit:** candidate fails quality/compatibility; compare another explicitly verified local TTS path.

## ADR-007 — Immutable artifacts, persistent budgets and selective rebuilds

**Status:** Proposed. **Decision:** content-addressed stage outputs, atomic writes, SQLite transactions, reconciliation, persisted attempt/call counts and dependency-aware invalidation. Preserve exact generated intermediates for replay.

**Alternatives:** rerun everything; overwrite one output folder; seed-only provenance. **Rationale:** iteration and crash recovery are core product value. **Consequences:** storage and schema-management work; cleanup must protect approved/published bundles. **Acceptance evidence:** crash/fault matrix, hash replay and override invalidation tests. **Revisit:** storage layout complexity based on real use, while preserving provenance guarantees.

## ADR-008 — Native isolation is a measured capability gate

**Status:** Proposed; feasibility unresolved. **Decision:** prototype an OS-enforced native runner and prove both deny behavior and intended toolchain execution. M0 reports isolation unavailable. Untrusted generated-content execution is disabled until the gate passes.

**Alternatives:** subprocess-only “sandbox”; assumed sandbox-exec durability; local VM; unrestricted execution. **Rationale:** the constrained DSL reduces risk but does not isolate TeX/media/native parsers. **Consequences:** M1 feasibility work and possible alternative backend decision; Metal/child-process compatibility cannot be assumed. **Acceptance evidence:** actual host deny/allow report. **Revisit:** failed prototype with concrete evidence; a VM's Metal access and performance need separate verification.

## ADR-009 — Hash-bound review and manual Instagram publishing

**Status:** Proposed implementation of C01/C09. **Decision:** automated gates yield ready_for_review; a human reviews exact outputs; approval binds hashes; creator uploads manually and records actual publication separately.

**Alternatives:** automatic publishing from generator output; treating CLI/render success as approval. **Rationale:** protects mathematical/editorial quality and keeps account integration out of the engine's first scope. **Consequences:** review time is measured; edits invalidate approval; public publishing needs explicit authorization. **Acceptance evidence:** stale-approval rejection and an actual pilot record when authorized. **Revisit:** only after reliable production and explicit publishing-integration scope.

## ADR-010 — Platform-independent curriculum and app-ready export

**Status:** Proposed implementation of C02–C05. **Decision:** stable concept/lesson IDs, separate prerequisite graph, versioned claims/checkpoints, clean media and portable exports; Instagram metadata stays namespaced. Optional placement/skip semantics are represented without building a learner app.

**Alternatives:** store everything as captions/post IDs; build full app/backend now. **Rationale:** reuse today's content while protecting the videos-first scope. **Consequences:** metadata/migration discipline; broad coverage remains unproven until topic-specific work passes. **Acceptance evidence:** G01/G14 roundtrip and support matrix. **Revisit:** a separately approved app PRD informed by actual content and learner evidence.

## Future ADR template

Record ID/title, status, date, user authorization/adoption evidence if relevant, problem, decision, alternatives, consequences, validation evidence, rollback and revisit trigger. A benchmark selection ADR must include exact model/runtime/asset hashes and rejected alternatives. Do not backfill “accepted” status from the existence of a document.

## ADR-011 — Constrained local decoding and separate runtime locks

**Status:** Adopted for the authorized engine, 2026-11-01. **Decision:** MLX-LM 0.31.3 / MLX 0.31.2 / llguidance 1.9.1 in the text worker; MLX-Audio 0.6.3 / MLX 0.32.4 in the audio worker. Grammar preserves schema property order, disables thinking, and does not relax strict post-generation validation. A grammar pass proves shape only.

**Evidence:** real local inference; malformed-output and math failures preserved in the job database; separate lock files and worker sources. **Alternatives:** unconstrained JSON prompting repeatedly exhausted attempts; one combined environment had conflicting MLX requirements. **Consequences:** separate processes and model loads; no always-on server; one heavy worker. **Revisit:** measured qualified-throughput or dependency failures.

## ADR-012 — PNG caption track and software H.264 baseline

**Status:** Adopted for engine 0.2.0, 2026-11-01. **Decision:** render measured sentence chunks to transparent images, encode a 30 fps caption track and overlay with FFmpeg. Use libx264 CRF18, fast, H.264/yuv420p with AAC and faststart.

**Evidence:** installed FFmpeg lacks drawtext/subtitles/libass filters; an actual exported video decodes and passes measured loudness/timing checks. **Consequences:** intermediate caption storage and sentence-level rather than word-level timing. VideoToolbox remains an unbenchmarked candidate. This choice is operational, not a fastest-encoder claim.

## ADR-013 — AI mathematical intent compiled to exact claims

**Status:** Adopted for engine 0.2.0, 2026-11-01. **Problem:** the broader first development smoke set produced one ready video, three blocked/failed supported jobs, and two correctly rejected unsupported requests. The secant draft repeatedly used function values as input coordinates; cubic and limit storyboards selected unavailable graph points. Strict validation blocked the errors, but retries did not reliably repair them.

**Decision:** the local model selects a typed polynomial, lesson mode, worked input coordinates, fresh checkpoint inputs, objective and explanation. Trusted Fraction polynomial arithmetic constructs exact derivatives, substitutions, rise/run/quotient computations and their explicit claim references. Independent killable SymPy workers verify those claims before creative generation. AI still authors the lesson's mathematical intent, script, storyboard and social caption; templates instantiate the selected checkpoint and exact calculations. No per-video narration/storyboard is hand-written.

Storyboard decoding uses the actual verified plan's reference IDs. Plot-point choices are restricted to input coordinates having original-function evaluation claims; derivative outputs are not offered as plot functions. Exact relation bindings are inferred from mathematical references rather than trusted because a model supplied a claim ID. An identical expression on both sides is unsupported as evidence for a computed result.

**Alternatives:** larger/new model downloads, more unconstrained retries, or manually repairing individual videos. **Rationale:** reduce reference bookkeeping and use deterministic computation where fluent generation is weakest. **Consequences:** the initial compiler supports polynomial derivative/secant/evaluation/limit/identity modes, one real variable and bounded inputs; new mathematics needs explicit compiler/validator work. Topic fidelity and natural-language semantics still need human review. **Evidence:** independent square gold cases for four modes and the second recorded real smoke run; no frozen held-out/soak claim. **Revisit:** a supported concept cannot be represented, or actual quality/throughput remains inadequate.

## ADR-014 — Connected discovery narration and word-cued trusted actions

**Status:** Adopted for implementation after the user’s 2026-11-01 editorial feedback; human acceptance pending.

**Problem:** A technically valid reel sounded choppy and narrated math over static graphics. Per-caption synthesis and definition-like scripts did not meet the user’s requested teaching flow.

**Decision:** The local writer receives a plain-language factual brief and a fixed discovery sequence, and returns only short spoken clauses/headings/publishing copy. Trusted code supplies visual actions and refs. Join speech as one paragraph, retaining Kokoro’s native predicted word timings; captions no longer create audio cuts. Cue curve tracing, point/secant/tangent motion and checked equation transforms to spoken steps. Independently validate intermediate arithmetic ASTs. Insert a measured quiet two-second checkpoint pause only.

**Alternatives:** Continue static scenes; hand-write each acceptance script; add a hosted TTS; allow generated animation code. Rejected because they fail the user’s flow, whole-video AI, local-cost or execution constraints.

**Evidence:** Actual initial continuous prototype90385801778e4fbfb821f897958848f4 passed exact math and14media checks plus rendered layout with11word-cued events. It still read notation too mechanically and required a revised writer. The new focused41-test suite passes, including connected timeline/answer cue and independently falsified intermediate arithmetic. Fresh editorial sample evidence is recorded in WORK_STATUS and IMPLEMENTATION_EVIDENCE.

**Consequences:** Native predicted timings can drift and are not an independent forced aligner. Internal Kokoro chunking remains possible and must be reported. Short word budgets constrain depth; C16 now requires necessary information in at most 60 seconds, with compression rather than an automatic extension or split. Human listening and watching remain the acceptance gate. No added model, service, app or public action. This supersedes ADR-006’s per-segment synthesis for connected AI stories; legacy fixtures keep their old path.

## ADR-015 — Causal calculation, conventional presentation and measured pacing

**Status:** Implementation adopted after C14/C16; new human acceptance pending.

**Decision:** Teach why a derivative is local slope through height change per horizontal step and the limiting tangent direction. A specific-square derivation has typed numerator steps for substitution, identical factors, distribution, cross-term collection, cancellation of starting height, factoring and division by a nonzero step. Every displayed numerator/rate presentation has an independent exact identity proof or an identical-AST reference to a checked expression. Keep the original quotient’s nonzero domain separate from its polynomial-extension limit. Explicitly name the derivative when connecting the limit to local slope.

Normalize given function presentation through a trusted polynomial canonical form and an independent equality check; preserve raw input provenance and arithmetic steps needed for teaching. Thus x*x*1 displays as x squared without erasing2*3 before its calculation is explained. Add a checked illustrative second point that is distinct from the numeric checkpoint.

Slower local Kokoro speed0.82 and longer trusted animation windows are implementation choices responding to the pacing feedback. Record speed in profile, speech response, manifest and provenance. Target35–55seconds; C16 retains the hard60-second maximum. Word targets guide writing, not proof of duration. A bounded local editing pass shortens repeated wording, allowing connected sentence fragments across visual cues, while retaining the mathematical reasons. It remains inside the same three-story-attempt/twelve-total-call budgets and cannot waive the measured duration/math gates.

**Evidence so far:** Independent square/cube quotient presentations validate; normalization and corrupted-step regressions pass.44source tests passed before the final writing refinements. The older cubic integration also proved narration repair preserves exact math/upstream calls and regenerates later media. Fresh causal-generation failures remain preserved; a wordy or unreviewed explanation is not accepted merely because its math is right.

**Consequences:** Compact prose must still preserve why, not just operations. Language checks catch early motion, omitted point facts, unnamed derivative and a missing spoken nonzero restriction; they do not prove natural-language teaching quality. Real listening/viewing remains necessary. Generic unsupported/dense cases must fail or be explicitly redesigned within C16 rather than silently dropping steps, increasing speed or extending the clip. Sound design is deferred under C15.

## ADR-016 — Paragraph first, exact anchors second

**Status:** Adopted for the authorized C13/C14/C16 correction, 2026-11-01; human acceptance pending.

**Problem:** Per-beat writing repeated subjects and explanations. Multiple preserved attempts exceeded the density limit; tighter word grammars produced joined words. A later paragraph draft omitted the checkpoint answer, while a repair appended duplicate explanations instead of shortening it.

**Decision:** Author one flowing paragraph as required explanation/question/answer fields, then map exact source-word anchors to fixed actions. Check the verified answer and spoken nonzero condition before mapping. Compiler checks preserve every word and reject reordered anchors. Compiler-owned short semantic phase headings avoid misleading or overwide model headings. Rewrite prompts integrate missing reasons in place and remove repetition rather than appending a second explanation. Model wording is retained; this is not a per-video hand-written script.

**Alternatives:** More retries, longer reels, accelerated voice, manually edited acceptance scripts or rigid per-beat word grammars. These fail the user's duration, pacing, automatic-authoring or language-quality requirements.

**Evidence:** Source continuity/order tests; causal square/cube identities and corrupted-step rejection. A prior complete 124-word local paragraph measured 55.9 seconds at speed 0.82, but its render blocked an overwide heading. That is timing evidence, not an accepted video. Current run evidence is in WORK_STATUS and QUALITY_REVISION.

**Consequences:** The mapper can still fail despite valid prose; it must consume a bounded persisted call. All model adapter requests now count, including TTS; historical text-only counters remain labeled as historical. Native word timing is predicted, not independently aligned. Human listening and teaching review remain required. Validation reports with false/unknown/incomplete claims cannot become successful checkpoints; timeout-only unknowns may retry within the existing ceiling.

**Revisit:** Sustained paragraph/mapping failures or human evidence that causal detail cannot be understood at the measured pace. Do not silently loosen the 60-second limit or add cloud fallback.

## ADR-017 — Subject-specific compact prose guidance

**Status:** Adopted for the authorized automatic-authoring reliability correction,2026-11-01; native evidence and human acceptance remain separately reported.

**Problem:** The paragraph system prompts repeated square/nonzero/derivative instructions for every mode, including evaluation, secant and polynomial-limit lessons. The causal writer also received duplicated per-action reasons and word quotas, encouraging wordy repetition. Preserved fresh attempts exceeded density or omitted the spoken nonzero condition.

**Decision:** Keep connected paragraph authoring and exact anchors, but give the writer only facts for its actual subject. For a specific-polynomial quotient, use one compact ordered factual outline generated from verified function/point/rate/limit records, with square cross-term guidance only when that presentation exists. Full detailed action cues remain in the mapper. The first native experiment used640characters plus forced nonzero/derivative keywords, but the decoder produced the malformed joined word nonzeroderivative. That rule was rejected. Current writer bounds are760characters for narration,100for question and140for answer, with ordinary word/character validation and explicit post-generation checks for required reasons. Per-action checks reject observable clause/visual mismatches; mapping-only errors retry the anchors without rewriting valid prose. Existing stored NarrationDraft records retain broader bounds and remain readable.

**Rationale:** Remove irrelevant instructions and repetition without hand-writing a per-video script, dropping required mathematical reasons or accelerating speech. Per-beat tiny word grammars remain rejected; a full paragraph has room for natural clauses.

**Evidence:**51source tests pass, including subject isolation, exact square facts, missing cross-term/identical-factor explanations and misplaced algebra/limit cues. The first fresh native result had51.3seconds and technically passed, but transcript inspection exposed omitted reasons and misplaced actions; it was explicitly blocked for editorial alignment changes. Its raw records remain preserved. Native generation is recorded in WORK_STATUS. These tests do not prove prose meaning, listening quality or a reliable success rate.

**Consequences:** Lexical inclusion can still be semantically wrong; independent mathematical checks and human review remain required. The135-word density ceiling, actual60-second timing gate, persistent attempts/call budgets and denied-network workers are unchanged. No reviewed video, voice speed, app scope or deferred SFX policy changes.

## ADR-018 — One optional local instruct-model challenger

**Status:** Focused experiment adopted under C11/C12; production selection remains pending.2026-11-01.

**Problem:** Preserved14Bdevelopment attempts repeatedly exceed density, omit requested reasons, repeat repairs unchanged or misassign action anchors. More prompt tweaks alone have not established reliable causal authoring. This is an identifiable deficiency, not a reason to download a model collection.

**Decision:** Provision one optional pinned MLX challenger, mlx-community/Qwen3-30B-A3B-Instruct-2507-4bit at e9675aa3ca5f900ccef55267914466d55ab325fa. Public metadata lists17,197,081,770bytes for the selected safe weights/tokenizer/config/card files. The upstream model is a non-thinking instruct model; the conversion identifies qwen3_moe and MLX-LM use. The installed pinned text runtime includes that architecture. None of those facts proves host loading, memory fit or better teaching.

Keep the14Bdefault unchanged. Reuse the same isolated local worker, grammar,12call/3attempt/30minute/30GiBhard limits and single-heavy-worker scheduling. Verify downloaded hashes against pinned metadata and record actual Metal loading, memory and script/media outcomes before any model-selection claim. No remote code, hosted inference, paid API or online fallback. Generation stays offline; this is explicitly separate provisioning.

**Alternatives:** More14Bretries/hand-edited scripts; an untested large model collection; hosted authoring. Rejected as insufficient evidence, unnecessary setup or inconsistent with scope.32BMLX was researched but not selected/downloaded; only one challenger is being provisioned.

**Evidence:** Primary model/conversion cards and public immutable metadata are recorded in SOURCES and evaluation/runs/model-candidates. Native results belong in WORK_STATUS; a single focused case is development evidence, not frozen A/B, held-out qualification or a soak.

## ADR-019 — Closed runtime asset inventory, including chat templates

**Status:** Adopted after an actual native setup failure,2026-11-01.

The optional instruct conversion stores its4040bytechat_template.jinja separately. The first inventory omitted that suffix and native tokenization failed. Provisioning now selects and hashes the exact file from the same immutable revision, preserves the incomplete profile/report, and records17,197,085,810selected bytes. The runtime compares relevant model/audio filenames with the pinned manifest before loading, so adding an unlisted template cannot silently change a frozen job. Unsupported pickle-like weight formats are rejected. No invented template, remote code, dependency upgrade or unrestricted retry is used.

Actual checks: the old frozen profile rejects the newly present untracked template; the corrected inventory and existing default14Bprofile pass. The next native run successfully generated structured text on Metal through the existing denied-network worker. Its early text requests reported MLX peak allocations about17.6–17.8decimal GB. This is installed-tuple text evidence, not exact exclusive physical memory or full video/editorial qualification.

The old failed job remains preserved and is not resumed against a silently changed asset set. New jobs use the corrected explicit candidate profile;14Bremains the default.

## ADR-020 — Exact-span AI repairs and invariant square choreography

**Status:** Adopted for the authorized engine reliability work,2026-11-01; native outcome in WORK_STATUS.

Both14Band the instruct challenger produced whole-paragraph repairs that copied faulty reasons unchanged. A repair now chooses1–8exact unique source sentences/pairs and supplies bounded replacements. Trusted code rejects unknown fields, non-source spans, unchanged edits and overlaps; applies edits without changing untouched prose; and reruns all source, density, character, action, math and actual-duration gates. This remains local AI authoring, not a creator override or hand-written acceptance script. Requests and raw patches are preserved, and all calls count within existing budgets. Valid prose with misplaced anchors triggers a mapper-only retry instead.

The challenger also selected x squared plus zero. Polynomial equivalence was verified, but zero coefficient entries prevented the square-specific product/distribution choreography. Presentation selection now removes zero coefficients while retaining a safe zero-polynomial representation. Equivalent square ASTs preserve every detailed algebra step and its independent proof.

Evidence: exact edit/no-op/overlap regressions; equivalent square inputs with independent distribution identities; context-sensitive factoring-reason guard; native failures preserved. Tests are fixtures, not human teaching approval. No duration increase, voice acceleration, sound effects or broader execution surface.

Exact-repair continuation: native jobdfe019d0cfc94443b563894f2cd6cb5e fixed an omitted identical-factor explanation, then exceeded density and submitted unchanged/overlapping spans. Its requests exposed stale repair feedback: the editor was still receiving a reason already fixed in the current draft. Editor and mapper now receive only the latest unresolved error set; all historical failures remain on disk. The editor also receives the current spoken-word count and asks for short in-place causal replacements.59tests pass, including a regression proving stale feedback is not resent. Native outcomes are recorded separately.

Later native repair trials exposed two further mechanisms: an otherwise useful patch included unchanged extra fields, and tight replacement-character caps forced malformed phrases. Trusted code now assigns only the needed disjoint span IDs; model completion contains IDs/replacement prose rather than forced echoed originals. Replacements retain a roomy260character bound, with length/content checked afterward. Still-unresolved source issues survive a rejected patch; successfully fixed issues are not resent. The checkpoint answer must describe the simplified average rate before its limit/derivative so its words can actually match the fixed answer visuals.60source tests cover this current contract; native trial results remain separately recorded.

## ADR-021 — Teach new targets using proposed prerequisite knowledge

**Status:** Adopted implementation of confirmed C17,2026-11-02. New native video verification is recorded in WORK_STATUS; human approval does not transfer from prior drafts.

**Problem:** Treating C14 as a demand to explain every algebra operation inflated introductory calculus narration. The user clarified that the curriculum's new concept needs explanation, while familiar simplification can be brief.

**Decision:** Require the production planner to select supporting algebra or algebra as a learning target. Trusted code constructs bounded, portable entry assumptions/new-target/reminder metadata, explicitly labeled a curriculum-stage proposal rather than student assessment. Supporting-mode quotient stories use one visible checked simplification per example. Detailed mode retains the full algebra choreography. Keep all formal proofs, nonzero-domain protection, exact narration anchors, smooth local TTS and measured60-second limit. Export the teaching plan with the review bundle.

**Alternatives:** Always narrate every operator; silently omit new conceptual reasoning; ask every user to specify a grade. Rejected because curriculum stage and stated audience normally supply reasonable entry assumptions. Explicit audience requirements still take precedence.

**Consequences:** Audience assumptions can be wrong and must be reviewable. This is content planning, not learner assessment or the future app.90–110/supporting and105–120/detailed word targets are provisional engineering choices. Full listening/teaching review remains necessary.

**Validation:** Four focused behavior tests verify proposal labels and focus,11-versus20action choreography with identical proof ledgers, acceptance of brief supporting algebra while retaining the spoken nonzero guard, and condensed arithmetic only in supporting mode. A deliberately corrupted intermediate identity still fails independent checking. Full65test suite and Ruff passed before the new native run. Existing source and exact exports remain preserved. Roll back by restoring the preserved pre-C17 source snapshot in a separate directory; never mutate old job provenance. Revisit when stated audience needs cannot be represented by this narrow role/metadata policy.

## ADR-022 — Preserve explicit request mathematics and repaired connections

**Status:** Adopted for the authorized engine reliability work, 2026-11-02. Native verification remains in WORK_STATUS; no production-model selection or human approval is implied.

**Problem:** A fresh ordinary prompt asking why the derivative of x squared gives slope exposed two new failures. Default14B chose a rule shortcut and exhausted prose repairs. The optional30B challenger changed the function to x squared plus one, then alternated between repairing the nonzero condition and the average-rate connection. Both failed jobs remain preserved.

**Decision:** Add narrow, non-evaluating extraction of explicit polynomial syntax/phrases from the original request. Recognized unambiguous functions become typed constraints checked against the selected intent by exact polynomial equality, before calculating or writing. The explicit why-derivative-gives-slope request also requires the supported difference-quotient/tangent connection. A mismatch is a bounded lesson repair, never an automatic function substitution. Equivalent presentations remain allowed. Unsupported, ambiguous or unrecognized notation is left unclaimed by this extractor; it does not prove general prompt fidelity. The model and human review still own unresolved semantics. Recorded creator math overrides can supersede the original request and remain labeled overrides.

For average-rate passage repairs, retain the three brief connections together: height change per horizontal step gives average slope, the step is nonzero during division, and familiar algebra simplifies the rate. Give that combined reminder enough advisory words to remain natural; do not impose tiny lexical decoder quotas or reteach distribution/factoring. All existing post-edit, math, duration and resource gates remain.

**Evidence:** Focused tests reproduce the actual changed function, wrong-mode shortcut and dropped already-repaired fact; verify equivalent polynomial forms, offset preservation, ambiguous/unsafe/deep notation rejection and negative/grouped inputs. Actual fresh local results are tracked separately. No broader parsing, arbitrary expression evaluation, runtime download, API fallback, app or sound design was added.

**Rollback/revisit:** Preserve earlier exact source and exports; use a separate checkout/snapshot for historical replay. Revisit the narrow extractor when it rejects a valid explicit request or when broader supported notation needs a reviewed grammar extension. Never treat successful extraction as proof that all natural-language requirements were satisfied.

ADR-022continuation: the first repaired30Bplain-prompt run completed technically but repeated an unchanged simplification sentence; it is explicitly blocked for editorial changes. Repair targets now distinguish simplification already supplied outside the edited span, retaining the other required links without repeating it. The14Bretest exposed an omitted spoken worked-limit value that anchors could not invent; source checks now request that value before mapping. Existing raw failures, attempts and output hashes remain preserved.

ADR-022smoke continuation: default14Bfresh smoke passed3/5supported and2/2expected unsupported cases. Secant exposed unhandled spoken-notation errors leading to generic no-op repairs; exact source spans are now targeted. Polynomial limit exposed two choreography issues: continuity explanation could naturally precede curve approach, and an obligatory post-result highlight required extra words after an answer ending in its value. The trusted sequence now places continuity/formula before motion, and supporting answers finish at the result while its value remains highlighted by the renderer. Detailed algebra retains the separate emphasis. No mathematical step/proof or checkpoint answer is removed. Retest results remain separate in WORK_STATUS.

## ADR-023 — Concrete meaning before names; co-visible geometry checks

**Status:** Adopted for C18/C19 correction, 2026-11-02. Fresh native AI quality review remains separate.

**Problem:** The user found the exact 34-second derivative draft incoherent and terminology-heavy, with overlapping elements, while approving voice flow. Individual bounds checks missed co-visible collisions. Explaining every familiar algebra operation would contradict C17 and consume the 60-second budget.

**Decision:** Preserve connected local speech and its accepted speed. Add explicit, read-compatible explanation style and select concrete beginner style in production. For the supported introductory polynomial quotient, teach across/up measurement and whole-stretch versus one-spot purpose using two independently validated finite samples; interpret settled steepness before naming derivative. The AI still authors all spoken prose. Actual paragraph attempts b3b3e337 and45609e7c failed for overlength/no-op repair, broken shortened phrases and reversed anchors. The concrete route therefore authors connected story cells in the trusted visual order and revises the whole story when needed. Cells join into one continuous speech request, preserving the accepted voice flow; this supersedes paragraph-first mapping only for this new concrete path. Other topics keep the paragraph/exact-anchor route. Fixed trusted actions replace algebra recital only where algebra is assumed support; all source proofs and domain checks remain. Do not manufacture unused display-only coordinate expansions; original evaluation claims prove those points. Keep the existing 32-claim bound.

Use a dedicated trusted diagram with separate text regions, no on-curve explanatory labels, sequential fade replacements and pairwise co-visible text/math gap checks. Record snapshots, exact proof references and limitations. No unrestricted model layout/code/TeX, runtime downloads, cloud fallback, app or SFX.

**Evidence and limits:** 82 core tests and Ruff passed; the native synthetic-timing fixture rendered and passed text geometry with inspected frames. These establish regression and geometry evidence only. Partial prose guards cannot prove coherence or learning, predicted TTS timings are not independently verified alignment, and vector intersections are outside text collision checks. Fresh actual AI output and exact human review are required.

**Revisit:** If a new topic needs another explanatory structure, extend reviewed typed actions and proofs instead of forcing a hill story onto it. Preserve historical style defaults for old records; source fingerprints invalidate affected production stages. Do not transfer approval between exports.


C18/C19 correction note: the bending-hill template applies to nonlinear polynomials. Straight-line quotient lessons retain the existing supported route; do not claim that a straight line bends. Co-visible question-transition inspection found overlapping footer fades when header and question shared a frame; footer replacement now belongs only to the question action. Native fixture v3passed592text-pair checks, and frames543/552/561/573show old text gone before the question enters. Experimental hard per-cell word-count decoding produced joined words and was removed. Current writing cues are concise guidance, with the existing full-story density/duration checks unchanged. Partial source guards also reject the observed fixed-jump interpretation of a tiny step, extreme joined tokens and a height difference mislabeled as an absolute height. These do not prove all natural-language semantics.


## ADR-024 — General story facts, spacious graph/footer layout and bounded evaluation stops

**Status:** Adopted implementation under C13/C17–C19, 2026-11-03. Native development results belong in WORK_STATUS; no new user decision or approval is inferred.

**Problem:** A fresh seven-case development smoke exposed backward narration anchors and graph-covering question cards. A subsequent focused run copied production cues such as “Opening question” and “Answer revealed” into speech. Oversized extra line spacing also pushed a long question into captions.

**Decision:** Extend connected cells to secants, polynomial limits and assumed-support symbolic quotient lessons. Supply typed quantity/purpose facts as immutable echoed JSON objects, verify those constants before stripping them, and block observed planning-language leakage before synthesis. Preserve the successful concrete introduction and detailed-algebra paths. Honor explicit symbolic display requests without forcing detailed algebra narration.

Keep the graph visible above a measured equation/question footer, with captions in their reserved region. Replace old text before introducing new text, collect actual settled co-visible text families and check their bounds and pairwise gaps. Use normal extra line spacing of 0.25 in Manim; retain font/readability floors. Display supporting secant arithmetic directly as verified rise/run, with an exact ratio check and source claim IDs. Zero-length rise draws a point rather than a degenerate line.

The development driver freezes source/profile/lock identities, stops scheduling on drift or a stop request, requests cancellation of the actual current job, and waits for termination. Preserve all failed jobs and counters. This evaluation helper is not a general production batch service.

**Evidence and limits:** Native historical-timing layout probes passed 661 and 755 text-pair checks; they are renderer integration evidence, not fresh generation or teaching approval. The focused real run stopped with its third job cancelled and no running job remaining; unit tests also cover stopping before another queued case. Lexical quantity/production-language guards and settled bounding boxes remain partial checks. Unexpected parent SIGKILL, sustained critical pressure, thermal/energy qualification, model selection and human clarity/crop review remain separate unpassed gates.

**Revisit:** A fresh supported prompt still lacks causal meaning, alignment or readable layout. Preserve original exports and failed attempts; never loosen formal proofs or infer mastery from automatic checks.

## ADR-025 — Complete worker input independently of supervisor polling

**Status:** Adopted bug fix, 2026-11-03. Execution permissions and resource limits are unchanged.

**Problem:** A 45KB native preview request stalled before rendering. The supervisor passed input to a pipe on the first `communicate` call, then retried with `None` after its 0.5-second poll. If a slow-starting child had not drained the input, the remaining bytes could be stranded. A real delayed-reader controller fixture reproduced this timeout with a 512KB payload.

**Decision:** Supply the immutable request through an unlinked temporary file created inside the attempt directory. The child inherits that input descriptor; the parent closes its descriptor after launch. Keep output/error pipes, polling, deadline/cancel checks, process-group termination, environment and deny rules unchanged. No writer thread, inherited interactive input, broader path permission or network fallback is added.

**Evidence:** The delayed-reader test failed before the fix and passes afterward with exact length and SHA256. The actual seven native isolation probes and five runtime-control checks were rerun and passed under the new implementation identity. Full source suite:101tests and Ruff passed. Separate media/AI generation still requires actual native results; a transport test is not a rendered-video acceptance result. The old timed-out probe, cancelled drafts and all counters remain preserved.

## ADR-026 — Persist active time with a matching monotonic clock epoch

**Status:** Adopted correctness fix, 2026-11-03. The30-minute budget, attempts and request limits are unchanged.

**Problem:** Development job9ac0ef21 stopped at storyboard with `reel_deadline` after97.76monotonic seconds, while two stored wall-clock stage intervals totalled over30minutes. Stage accounting used `time.time()` even though the live supervisor uses monotonic elapsed time. Clock changes could consume or refund budget incorrectly.

**Decision:** Migration3 adds nullable monotonic-start and clock-session columns to attempts; old rows, timestamps and counters remain untouched. Use a validated OS boot-session identity to share a monotonic epoch across coordinators. When that identity is unavailable, scope it to the current process. Finish/reconcile charges measured monotonic elapsed time only for a matching epoch. Across reboot, unknown epochs or legacy interrupted attempts, conservatively consume the remaining time budget and record `elapsed_unavailable_charge`; never infer a refund from wall time. Audit timestamps remain wall-clock values; insertion order determines job/attempt listing order. No old budget is reset to make a failed job pass.

**Evidence:** Regressions simulate forward/backward wall jumps, same-boot interruption/reopen and changed-boot conservative charging. The actual local migration preserved exact hashes of all104job rows and855historical attempt rows, with no time/call correction. The native reader returned a boot-scoped identity. Fresh generation remains separately measured; prior inflated wall-clock durations are preserved as historical, unsuitable performance measurements.

## ADR-027 — Enforce essential domain speech and preserve labeled limit targets

**Status:** Adopted engineering correction under C13/C17–C19, 2026-11-04; native follow-through remains separately recorded in WORK_STATUS.

The source-frozen two-case run exposed three omitted spoken nonzero reminders and a limit heading outside its safe region. Generic symbolic quotient writing now constrains its first division/domain clause to include the nonzero restriction, with explicit fact data explaining division by zero. The existing source and formal-math checks remain mandatory. Constant-polynomial first-principles facts cover their nongraph formula/domain actions; native coverage is not inferred from fixture coverage.

Limit headings are compact. The axis title sits beyond both the actual axis and tick-number gutter at its original size. Single-point coordinates use the same sampled-curve/known-tangent and numeric-label avoidance as secant endpoints. A limit keeps its labeled anchor fixed; two independent points approach along the curve from either side and fade into that anchor. This addresses the observed label/curve crossing and moving-dot/fixed-coordinate mismatch without shrinking fonts, loosening bounds or asserting that a diagram is a proof.

Collision errors include actual boxes. A native integration probe using preserved AI prose/timing and current compiler headings passed530text-pair checks across11snapshots; the point and approach frames were inspected. It is not fresh generation, listening approval or evidence of learning. Current full tests and actual regenerated outputs belong in WORK_STATUS; old exports and all failed attempts/counters remain preserved.

## ADR-028 — Return spoken cells without repeating compiler facts

**Status:** Adopted internal transport change, 2026-11-04; actual output quality and runtime remain separately tested.

The corrected symbolic-writing attempt hit the unchanged180-second worker deadline. Its response format required copying every immutable fact object and word quota before each sentence. Removing those copies from one recorded response, with identical prose/metadata, reduces canonical JSON from2705to1089bytes (59.7%); this is a byte calculation, not a measured runtime improvement. A read-only host snapshot after the timeout showed battery power, raw power-mode0 and normal dispatch memory pressure1; it does not characterize the entire run or qualify a benchmark.

Generic routes now receive complete trusted facts and guidance in the input and return only text cells in a fixed schema. Compiler-owned headings, action order, references and proofs are unchanged. Core validation rejects extra per-cell fields even if decoding is bypassed; the model cannot return altered facts, permissions or visual bindings. Required opening/domain constraints and post-authoring meaning/length checks still apply. The established concrete-introduction transport remains unchanged pending its human review. Provenance distinguishes `spoken_text_cells_only` from `fixed_cue_echo`.

The12targeted route tests pass, including complete symbolic story binding and rejection of attempted fact edits. The full current suite and actual regenerated media are recorded in WORK_STATUS. The180-second worker limit,30-minute reel limit, original attempts/counters and failed records remain unchanged. This is neither a model-selection result nor human approval.

## ADR-029 — Bound required domain speech with a small semantic choice

**Status:** Adopted parser/correctness fix, 2026-11-04. Limits, default model and formal proofs are unchanged.

The full bounded-substring JSON grammar failed inside the installed LLGuidance lexer (`LexerTooComplex`), despite a smaller grammar probe passing. A separate actual default14B attempt also said the valid phrase “step must not be zero”, which the old narrow postcheck missed; forcing another keyword bloated the prose. Preserve these failed attempts and their budgets.

Generic mathematical facts and word guidance remain input only. The first division/domain cell returns a `domain_reminder` chosen from three short ordinary-language sentences, followed by its own explanatory `text`. Trusted code validates the exact choice and field set, prepends the selected reminder to that beat and removes the private field before the public storyboard. Subsequent cells remain AI-authored text; no per-reel creator script, model-controlled action or permission is introduced. The concrete introductory route keeps its existing transport. Provenance distinguishes `spoken_text_cells_with_domain_choice`, `spoken_text_cells_only` and `fixed_cue_echo`.

Remove substring-condition regexes from constrained decoding. A shared Python postcheck recognizes ordinary nonzero phrases, including “cannot be zero” and “must not be zero”, while still rejecting mere zero-approach language. Compact JSON syntax affects outer whitespace only; narration keeps normal word spaces. Word targets remain guidance, with independent full-story density and measured duration checks.

**Evidence:** The complete current schema and both pinned14B/30B tokenizers passed a logit-mask walk before every token of a253-token sample. Replaying the exact old failing prefix reproduced the lexer error. See `evaluation/runs/general-routes-2026-11-04-v1/full-domain-format-probe.json`. This is actual parser/tokenizer integration without inference, not model quality or throughput. A separate optional30B native rebuild produced a valid story on its third preserved attempt; its media/replay outcome is recorded in WORK_STATUS. The default remains14B. Cross-model development timings are not a controlled comparison.

**Related layout correction:** A native symbolic preview then caught only12.6pixels between its axis title and line legend, below the unchanged14-pixel gap. The legend now reserves the measured axis-title width. A saved-story native probe passed632pairs/12snapshots at the original fonts and bounds. Current full suite:122tests and Ruff passed. Geometry checks remain settled-text evidence, not all-frame or human comprehension approval.

## ADR-030 — Reject empty social metadata and false nearby-height equality

**Status:** Adopted observed-error corrections under C17/C18, 2026-11-04. No public schema, original budget or model default changes.

The saved default14B limit job922c7ea0completed39.267seconds with ten verified formal claims and passing media/layout, but authored a punctuation-only cover title. Its exactv1export is preserved and quarantined. Require informative words in title, social caption and next-concept metadata before speech; normal required field/type/length validation remains. This lightweight check rejects empty-looking metadata, not every inaccurate title.

The same job's final allowed writing attempt produced a meaningful title and37.4-second media but said “the height near2is the same as at2”. That confuses a limit with equality throughout a nearby region. For the actual function, at199/100the height is49601/10000, which differs from5. Preserve/quarantine exactv2and the exhausted job; never reset its three attempts/eight calls or treat its formal ledger as proof of this extra spoken assertion.

Trusted limit facts now distinguish the limiting height, which equals the height at the exact approached input for this continuous polynomial, from nearby heights, which get closer and may differ. A partial prose guard rejects observed unqualified nearby-height equality in the main explanation and checkpoint answer for nonconstant polynomials. It permits correct limiting-height language and constant-function equality. This is explicitly an observed-error guard, not general proof of English semantics. Full source suite:137tests and Ruff passed;41targeted route tests pass.

Source reconstruction records preserve the earlier122/126-test runtime identities for their immutable native exports. A fresh default-profile job tests the corrected facts and guard; its actual outcome is recorded in WORK_STATUS. Independent formal checks, human semantic review and exact hash-bound approval remain mandatory.

Current follow-through: an actual new137-test draft repeated the proximity error as “equals”, beyond the first guard's wording. It was preserved/quarantined. Recognition now includes direct equality verbs; private title decoding requires a letter first, and the writer receives an explicit limiting-versus-nearby distinction.139full tests/Ruff and43route tests pass; full current-format mask walks still pass both tokenizers (`full-domain-format-probe-v2.json`). Native recovery remains separately recorded; these partial guards do not prove arbitrary English semantics.

## ADR-031 — Measure caption punctuation before grouping

**Status:** Adopted native media correctness fix,2026-11-04; font size, caption box, speech speed and duration limits are unchanged.

A correct139-test-source limit story reached assembly and failed `caption_overflow`. The timeline checked only each timed lexical word's character end, then attached untimed final punctuation when flushing. On the real phrase “The curve is continuous here, so nearby inputs give nearby heights.”, its period moved the last word to a third line. The final media guard correctly blocked assembly.

Group captions using exact source spans through the next lexical start, or the beat end for the last word, so punctuation is measured before accepting each span. Validate each group at the same font/width and retain every source character and timed word. This changes caption cards, not prose, waveform, scene/action times or voice settings. Keep the final reading hold and checkpoint pause unchanged.

Actual saved native audio/word-time replay changes12caption cards to14while preserving every word/punctuation mark, all event/word times,39.9seconds and byte-identical narration. Three regression suffixes cover period/question/exclamation marks; the full142tests/Ruff and65focused story/timing tests pass. See `general-routes-2026-11-04-v4-limit-meaning/caption-timing-replay/verification.json`.

The corrected caption code is a shared writing/speech dependency, so the prior job6094a9dchas no remaining storyboard attempts under the new source and stops at `stage_attempt_budget`, preserving7calls and all artifacts. No attempt is reset. A fresh source-frozen job validates the final complete path; its actual result is recorded in WORK_STATUS. This dependency fan-out is conservative and can require a new job after a late media fix; finer dependency separation remains a possible later improvement.

## ADR-032 — Give cover titles their own region

**Status:** Adopted observed layout correction, 2026-11-04. Video diagrams and narration are unchanged by this design decision.

Fresh142-test-source limit199c696ccompleted39.9seconds/96words/10formal claims/14media checks/530settled text pairs with four local requests, first writer attempt and no creator override. Developer inspection of24contact frames and15additional social frames, including three mid-approach samples and the final frame, found clear video geometry. Its separate cover title mask clipped part of upper axis label15. Preserve exactv1and its source; a technical video pass does not certify the cover.

Create a full-size blank cover with a separate title region. Copy the complete existing readable content rectangle (72,240)-(900,1235) unchanged to (72,500)-(900,1495), preserving every diagram pixel and font size. Fit at most three title lines at the existing readable62/52pixel fonts above it. Reject a nonfinal-size source or an overfull title. No title rectangle is painted over labels. For connected scenes, capture just after the first trace settles, bounded before the next action; legacy nonconnected records retain their historical fallback.

A native-frame cover probe shows the full15label, graph, question heading and equation below the separate title. A regression verifies exact diagram pixel preservation and a visible title region. Current full result and exact rebuilt export are recorded in WORK_STATUS. Rebuild may invalidate speech/media under conservative module dependencies; retain the old export and exact new provenance rather than transferring approval.

## ADR-033 — Separate derivative teaching focus from mathematical intent

**Status:** Adopted C17/C18 routing correction, 2026-11-04. Native follow-through is recorded in WORK_STATUS; power-rule conceptual depth remains separate work.

Actual compiler inspection on the143-test source showed that ordinary `mode=derivative` with concrete beginner style still selected the legacy rule-first story. Only `difference_quotient` entered the concrete discovery route. Thus “Explain derivatives as slope” could bypass the meaning-first correction unless the prompt used a special why/definition wording.

Keep the AI-selected mathematical intent/function/example coordinates unchanged. Trusted code infers an editorial `derivative_focus` from the original brief: ordinary explanations select `local_meaning`; explicit power-rule/derivative-rule/formula requests and direct calculation commands select `rule_application`; explicit symbolic-quotient display selects `definition`. This is a narrow editorial policy, not a universal language parser. No new permissions or assessed learner facts are inferred.

For a derivative whose focus is local meaning or definition, compile the existing exact nonzero-step quotient and polynomial-extension limit in addition to the derivative/evaluation claims. This chooses a proof method, not a different requested math operation. The existing concrete nonlinear-polynomial sequence can then explain up/across comparisons, smaller positive gaps, settled local steepness and its name. Familiar algebra stays supporting. Straight lines/constants retain the existing nongeneric-bending safeguards; detailed algebra targets retain their detailed treatment.

Explicit rule requests retain the original derivative-rule route. Calls without the new compiler parameter retain their earlier calculation behavior. Required symbolic definitions never lose their quotient. The optional internal `TeachingPlan.derivative_focus` defaults to null for old records and is exported in existing lesson-extension/teaching-plan metadata. Eight public schemas are byte-unchanged.

**Evidence:** Routing audit before/after, independent SymPy derivative gold across constant/linear/cubic/rational-coefficient polynomials, preserved intent/point/value references, full verified square proof ledger and explicit rule/definition/legacy cases.162full tests and Ruff pass;36focused focus/teaching/request checks pass. These are compiler/math evidence, not native video or human learning proof. Actual local model/render output is recorded separately, with original attempts/call/time budgets.

This change does not establish why the general power rule has its coefficient. That new-rule teaching-depth audit remains open; retaining an explicit calculation route is not claiming its conceptual explanation is finished.

## ADR-034 — Explain a power rule through equal-factor contributions

**Status:** Adopted bounded teaching/compiler design, 2026-11-04. Native outcomes and human-review status are recorded separately in WORK_STATUS.

A new-rule explanation needs a reason for its coefficient and lower exponent. Extend the private editorial focus with `rule_explanation`, distinct from `rule_application` and introductory `local_meaning`. Named power/derivative-rule explanation prompts select this focus through the original-brief resolver. Direct calculations retain their calculation route. Preserve the planner's function, worked/checkpoint inputs and mathematical operation.

The first reason template supports one nonzero rational multiple of x squared, cubed or to the fourth power, with familiar polynomial multiplication as a proposed prerequisite. Every factor gains the same nonzero step together. The diagram then selects one step term from each factor in turn while keeping the original-position term from the other factors. Their equal contributions explain the coefficient and lower power. Mixed terms are present; after dividing the full height change by the nonzero step, their remaining step factors vanish as the step tends to zero. This explains the rule under a local-derivative prerequisite; it is not a second introductory slope lesson.

Trusted typed constructors add exact global factorization, contribution, expansion and step-factor identities, an independently checked polynomial-extension limit and separate numerical per-factor evaluations. Existing claim/action enums and bounds remain. A binding check requires every expected expression, identity and zero-exclusion domain before story/render compilation. The polynomial extension at zero is distinct from division by a nonzero step. No general symbolic division or model-provided TeX/code is admitted.

The AI authors connected speech cells tied to these fixed actions; one continuous voice request preserves the existing flow. Ordinary-language facts distinguish selecting expansion terms from falsely claiming only one factor changes. Partial prose checks reject missing reasons and unexplained advanced labels; they do not prove arbitrary English. The trusted diagram uses successive factor highlights, accumulating contributions, compact exact expansion, per-step comparison, vanishing extra terms and a fresh checkpoint. Text replacement and actual co-visible gap checks remain mandatory. Wrap larger factor products rather than reducing them below the font floor.

Unsupported functions/degrees and explicit detailed-algebra targets stop clearly without substituting another objective. The compact story is a supported slice, not broad power-rule coverage or release qualification. Keep the 135-word ceiling, measured 60-second maximum, fonts, 14-pixel text gap, original budgets, default 14B model and voice unchanged. Preserve failed fixture/native attempts. All public schemas remain unchanged subject to the recorded schema comparison; optional metadata uses the existing teaching-plan extension. Human review remains exact-export bound.

**Evidence:** `evaluation/runs/power-reason-2026-11-04-v1` preserves independent square/cube/fourth-power gold, negative/fractional coefficient cases, proof/domain tampering tests, source tests, native synthetic geometry and any fresh AI generation. Synthetic timing and handwritten fixture text are never counted as native AI/TTS or human acceptance. See WORK_STATUS for the exact current outcome.

**ADR-034 follow-through,2026-11-07:** Three real default14B jobs exhausted their original writing attempts before audio/video. Short per-cell character caps caused fragments and were removed. Power-rule writing now echoes each compact compiler-owned fact object and word target immediately before its own spoken clause, rather than letting text-only decoding lose its place in the longer factor sequence. Validate those echoed values exactly; they cannot alter proofs or actions. One required domain reminder remains a bounded choice, and all speech joins into the same continuous request. The actual complete pinned14B token-mask probe passes829sample tokens; corrected prompt counting gives1717tokens.182core tests/Ruff pass, including immutable-fact/guidance tampering and combined length/meaning feedback. This does not certify a successful AI story or video; current native outcome belongs in WORK_STATUS.

**ADR-034 follow-through, 2026-12-12:** A cue may state only the fact its own cell must speak. Cues that also asked for the height comparison or average rate owned by neighbouring cells made real cube and fourth-power drafts run long or omit the extra-term reason. Third and fourth highlights use distinct compiler-owned continuation lines. Proofs, actions, guards and limits are unchanged. Evidence: `evaluation/runs/power-x4-2026-12-12-v2`.

## ADR-035 — Narrate with voice A and check it by listening

**Status:** Adopted, 2026-12-31, after the user chose voice A from recorded samples (C20). Exact-export human approval remains pending.

Kokoro `af_heart` did not sound human enough. Voice A was designed with Qwen3-TTS VoiceDesign from a written description, so no real person was recorded or cloned. Re-running a description gives a different speaker each time, so the engine uses the Qwen3-TTS Base model with one fixed reference: the first 25.5 seconds of the chosen take. A longer reference leaked a stray word into every trial; this one did not.

Fifteen trial takes over new scripts scored 0.879–0.901 speaker similarity to the chosen take, whose own windows score 0.899 against each other. This measures speaker likeness, not naturalness.

The model returns no word timings and can drop or add words. A pinned local Whisper model therefore listens to each take, in the same network-denied worker. The core process compares the words, rejects any real difference and maps the heard times to source characters. Take limits and seeds are fixed by code. The model cannot excuse its own mismatch.

**Consequences:** speech takes about 40 seconds instead of a few, needs 5.7 GB of disk and a second worker environment, and has no speed control. The reference recording stays outside the public repository and is hash-pinned, so it needs its own backup. Whisper can mishear, which costs a retry, and could in principle hear the expected word where the voice slurred it, so listening remains a gate.

**Evidence:** `tests/test_voice_backend.py`, and the native run recorded in WORK_STATUS.
