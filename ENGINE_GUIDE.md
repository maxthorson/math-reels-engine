# Use the local video engine

Engine 0.2.0 · 2026-11-01 · MacBook Pro M5 Pro, 48GB

The scope is a math prompt to a complete, narrated, captioned vertical video. The learner app is not implemented. The current implementation/evidence boundary is in [IMPLEMENTATION_EVIDENCE.md](IMPLEMENTATION_EVIDENCE.md).

## Generate

Open a terminal in this repository and run:

```sh
./run.sh generate --prompt "Explain derivatives as the slope of x squared, with a numerical example and one new tiny practice question."
```

The default is the pinned local Qwen3-14B 4-bit profile plus voice A (`config/profiles/local14-voice-a.json`). The former Kokoro `af_heart` voice remains available with `--profile config/profiles/local14.json`. Profile selection is provisional; it is not a claim that 14B is the fastest/best model on M5. The old 8B profile remains available with `--profile config/profiles/local.json`. No hosted model, ChatGPT call or paid API is used by generation. Codex is used to develop the engine, not invoked by the engine for each video.

On this configured Mac the required environments, model files, TeX and native media tools are already provisioned. The engine verifies pinned model files and worker versions before starting. Missing or changed assets fail locally. Provisioning is separate and online; generation never installs or downloads missing assets.

Voice A lives in `models/voice-a/1`: the Qwen3-TTS model, the Whisper listening model, and a 25.5-second computer-made reference recording with its transcript. To rebuild it on this Mac, run `uv sync --frozen` in `workers/voice` with Homebrew Python 3.12 (a uv-managed Python cannot start inside the isolation boundary), then `PYTHONPATH=src .venv/bin/python scripts/provision_voice.py --reference <approved reference WAV>`. The reference is not in the public repository, so keep a backup: a different recording fails its pinned hash.

After speaking, a second local model listens to the recording. If any word is missing, extra, repeated or changed, that take is kept under `take-N` with the reason and the next fixed seed is tried, three takes at most. Each take counts as one model call. The check covers words only; tone and pronunciation still need a person to listen.

The command prints a job ID immediately after setup and the current stage as it works. Successful output is under `state/JOB_ID/output/`. Start with `review.html` or `instagram.mp4`.

If Codex's enclosing execution restriction prevents the native worker profile from being applied, use the authorized tool escalation route. A normal local terminal applies the worker's own restrictions directly. Never remove those worker restrictions as a workaround.

## Supported subjects and limits

The initial formal vocabulary covers exact rational arithmetic, polynomial identities/evaluation, polynomial derivatives and limits of polynomials. Graphs cover one-variable polynomials with exact verified points, secants and supported tangents. A brief is narrowed to one stated tiny concept. Narration is English; there is one preset local voice and no music.

Trigonometry, roots, symbolic division/rational functions, integrals, general proofs, geometry constructions and probability/statistics are not implemented. A topic classifier returns an explicit unsupported result; it is itself a fallible local model and human review still checks whether the selected objective matches the brief. Broad curriculum is a future goal, not current coverage. The derivative definition is supported for a specific polynomial at a numeric point, with a nonzero-increment quotient and a separate limit of its polynomial extension. Arbitrary-function/general proofs remain unsupported.

Ordinary derivative explanation prompts now select the concrete local-meaning route without requiring the word “why”. The mathematical intent/function/points remain unchanged; trusted code adds the exact quotient/limit proof behind that discovery. Explicit rule/calculation requests retain their rule path, whose new-rule conceptual depth is still being audited. Teaching metadata records the inferred focus; it does not assess student mastery.

The visuals use fixed trusted graph/equation/checkpoint actions. Connected narrative beats trace curves, move points and secants toward tangents, and transform equations through checked substitutions and arithmetic. The local writer supplies one connected explanation, a required question and its answer. Concrete derivative introductions, secants, polynomial limits and supporting-algebra derivative definitions use connected story cells already bound to the trusted visual sequence. Other routes retain a separate exact source-word anchor mapping call. The compiler owns action order, headings and mathematical references. One connected speech request supplies native Kokoro predicted word timings, used to cue visual changes. Those predictions are not an independently verified forced alignment. Captions wrap separately from synthesis, and only the checkpoint gets an explicit two-second thinking pause. Human listening still decides whether pacing and pronunciation work.

The user reported that the exact55.9-second draft’s pacing and explanations work. C17 clarifies the teaching policy: explain the new concept’s reasons using reasonable curriculum-stage prerequisites; keep familiar supporting simplification brief and visible. Detailed algebra remains available when it is the lesson target. All necessary information must fit within60seconds. See [TEACHING_POLICY.md](TEACHING_POLICY.md). Sliding/point-hit sound effects are deferred. Older static-template results do not satisfy this review.

The AI selects the objective, typed function and worked/checkpoint input coordinates, then writes narration, storyboard and social caption. Trusted exact arithmetic constructs the calculations, reference IDs and selected checkpoint/answer, with independent SymPy validation. It cannot emit executable code or raw TeX, change limits, grant permissions, approve or publish.

## Output and review

A completed review bundle contains:

- `instagram.mp4`: 1080×1920, 30 fps H.264/yuv420p with burned captions and AAC audio.
- `clean-master.mp4`, `narration.wav`, `cover.png`, SRT and VTT captions.
- Spoken transcript, original script, descriptive transcript and suggested social caption.
- Lesson, proposed entry-skills/teaching plan, curriculum metadata, storyboard, timeline, mathematical claim report, layout/QC reports and hashed provenance manifest.

Automated readiness is `ready_for_review`. It is not human approval. Inspect the video with sound and muted; check that every explanation, graph, worked example, checkpoint and answer agree; check pronunciation and captions, and preview the current Instagram crop before publishing.

```sh
./run.sh review JOB_ID --write-template my-review.json
./run.sh export JOB_ID --output exports/JOB_ID-draft
```

The export is explicitly marked `draft_for_human_review`. Fill out the review template yourself after inspecting the exact files, then:

```sh
./run.sh approve JOB_ID --review my-review.json
./run.sh export JOB_ID --output exports/JOB_ID-approved
```

Approval binds the exact bundle hashes. Any changed reviewed file blocks reuse of that approval. These commands do not upload, contact anyone or log in to Instagram. The manifest records the generation state; `export-status.json` separately records any later human approval.

## Edit a draft without losing the previous version

Use a JSON override to edit the spoken text for one known beat. Find the beat IDs in `storyboard.json` (for example, `s3.b2`); connected narration uses beat IDs so an edit keeps its visual action. An edit file has this shape:

```json
{"kind":"narration","value":{"s3.b2":"Now use two in the same rule,"}}
```

Use wording that matches that beat’s existing verified mathematics. Then run:

```sh
./run.sh repair JOB_ID --override edit.json
```

The engine snapshots the previous output, keeps all persisted calls/attempts/time limits, and invalidates the changed story plus downstream validation, voice, timing, animation and review. Upstream topic/math work is reused when its source and inputs are unchanged. It revalidates the new storyboard before synthesis. An edit is recorded as a creator override; it is not represented as a fresh fully automatic acceptance trial. Approved jobs cannot be edited.

For social caption only, use `{"kind":"publishing_copy","value":{"social_caption":"Your revised caption"}}`. That edit rebuilds just the review package and preserves the exact video. Use a new export folder for each draft; an older approval never carries across a changed bundle.

Newly generated bundles also contain `contact-sheet.png` and `contact-sheet.json`. The sheet selects exact frames around scene transitions, after actions and during each scene’s longest caption, with source frame/time labels. It is a quick review aid; watch the full video to judge motion and teaching. The review page links both files, and the manifest binds their hashes.

## Resume, inspect and cancel

```sh
./run.sh jobs list --json
./run.sh jobs show JOB_ID --json
./run.sh jobs resume JOB_ID
./run.sh jobs cancel JOB_ID
```

A resume verifies successful artifacts and referenced media before reuse. Attempts and model calls are never reset by restarting. Failed AI stages get at most three total attempts, within 12 model adapter requests (text plus TTS) and 30 minutes of active reel time. Exhausted jobs preserve diagnostics; start a new job after an engine/prompt change. Cancellation stops active worker groups at the next supervisor check; cancelled jobs are not intended to resume.

Only one job coordinator can own a state directory. Heavy workers are serial. Workers are network-denied and can write only inside their attempt directory. The supervisor checks elapsed time, observed process-group RSS, job disk quota and free-space reserve while workers run. RSS includes shared pages and is not exact exclusive Metal memory accounting. MLX text allocations also have a limit. Thermal, system pressure and energy qualification remain unmeasured.

## Local checks and maintenance

```sh
./run.sh doctor --json
./run.sh isolation verify --output evaluation/runs/isolation-current.json
.venv/bin/pytest -q
.venv/bin/ruff check src tests scripts
```

Repeat actual isolation tests after OS/runtime/profile changes. The current backend is tested legacy macOS Seatbelt compatibility, not a signed App Sandbox helper or a durability guarantee for future macOS versions.

Core dependencies are locked in `uv.lock`; media extras must be preserved (`uv sync --locked --extra media`). Text/audio workers have separate `pyproject.toml` and `uv.lock` files. Do not run a dependency sync that silently removes media extras. Use `run.sh` to make imports reliable in this desktop environment. Do not lint/edit dependency caches, model snapshots or vendor trees.

Retain failed attempts for diagnosis; no cleanup or deletion runs automatically. Approved/publication artifacts must be preserved. The original 0.1.0 documentation ZIP is historical and contains no engine implementation.

## Current clarity correction

C18/C19 supersede the earlier 34-second draft: use concrete quantities and connected reasons before names, preserve good voice flow, and separate visual regions. Current production selects a beginner diagram for the introductory supported polynomial derivative when algebra is assumed support. The AI writes connected story cells in the verified visual order, joined into one continuous narration request; trusted code verifies finite measurements and compiles progressive visuals. Secants, polynomial limits and supporting-algebra symbolic definitions now share connected-cell authoring; remaining routes retain paragraph-first mapping. Co-visible text collision checks supplement bounds checks. Old exact exports remain historical and cannot inherit approval. See WORK_STATUS for the actual current native result and remaining review gates.


C18/C19 correction note: the bending-hill template applies to nonlinear polynomials. Straight-line quotient lessons retain the existing supported route; do not claim that a straight line bends. Co-visible question-transition inspection found overlapping footer fades when header and question shared a frame; footer replacement now belongs only to the question action. Native fixture v3passed592text-pair checks, and frames543/552/561/573show old text gone before the question enters. Experimental hard per-cell word-count decoding produced joined words and was removed. Current writing cues are concise guidance, with the existing full-story density/duration checks unchanged. Partial source guards also reject the observed fixed-jump interpretation of a tiny step, extreme joined tokens and a height difference mislabeled as an absolute height. These do not prove all natural-language semantics.

## New-rule explanations

For example: `./run.sh generate --prompt "Explain the power rule on f(x)=x cubed. Work out its derivative and value at x=2, then give a fresh numeric checkpoint."`

The bounded reason route currently supports a nonzero rational multiple of x squared, cubed or to the fourth power, assuming familiar polynomial multiplication and local-derivative meaning. It shows how equal factors create equal contributions, why the exponent drops and why extra step terms vanish. Direct derivative calculations remain separate. Unsupported functions/degrees or detailed algebra targets stop explicitly. Current native outcomes and exact review exports are in WORK_STATUS; this command example is not a human approval or broad-coverage claim.
