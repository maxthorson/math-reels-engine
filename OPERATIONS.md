# Operator guide and runbook

Status: historical operational specification. Current implemented commands and review/export workflow are in ENGINE_GUIDE; actual runs and unpassed gates are in IMPLEMENTATION_EVIDENCE. This document does not override the latest user feedback in WORK_STATUS.

## Starting the implementation

Extract the package into a new project directory or merge it carefully into the intended repository. Read README and SOURCE_OF_TRUTH, then invoke INITIAL_CODEX_PROMPT in Codex. Preserve existing instructions/files and work only in the authorized repository. That prompt builds M0; it does not install the full media/model stack or publish anything.

After M0, run its core checks and inspect doctor/fixture evidence before adopting M1. No recurring generation should depend on the Codex app or a ChatGPT conversation after the engine is built. Development assistance and production inference are separate.

## Provisioning checklist

In an explicitly authorized provisioning operation:

1. Inventory the actual Mac/OS/process architecture and free storage without collecting serial numbers.
2. Resolve a compatible ARM64 toolchain and lock exact versions. Keep media/text/TTS workers separate if necessary.
3. Preview named asset sizes, directories and provenance. Ensure actual download footprint plus working space and the configured free-space reserve fit. No total disk requirement is assumed from weight arithmetic alone.
4. Download exact model/voice/font/tokenizer/dictionary/TeX assets into staging; verify hashes/completeness and preserve license/source metadata.
5. Run local load, pronunciation, formula, encoder/filter and font checks. Confirm any compiler caches are job-local or explicitly permitted.
6. Activate only a complete tested profile with immutable revision and manifest hashes.
7. Deny runtime network, run the actual end-to-end smoke and isolation suite, and retain reports. A successful online setup run does not prove offline operation.

No system security changes, privileged memory tuning or broad helper installation is routine engine behavior. If required by a proposed isolation design, make that concrete and obtain the appropriate authorization under the active session's rules.

## Generate and review

Choose a supported concept and activated profile. Run the available `reels generate` command, inspect stage status, and retain the job ID. Automatic repairs stay within the configured limits. If blocked, read the reason and fix the actual prerequisite rather than repeatedly restarting a fresh job to reset counters.

At ready_for_review, inspect the actual final MP4 with audio and muted, transcript/claim report, cover, next link and social caption. Apply the review template. Approve the exact bundle only after all checks pass. Export a publication bundle, then perform manual account upload only when authorized. Record actual post details separately.

Do not publish a preview, an unreviewed repair output, an outdated approved hash, or a fixture mislabeled as AI production. Keep the clean master and portable lesson export for future reuse.

## Common problems

| Symptom | Action |
|---|---|
| Model missing / partial download | Keep job blocked; provision named asset separately and verify before activation |
| No Metal access | Report environment and probe evidence; test on actual target host when possible; do not infer success from fixtures |
| Invalid/truncated planner JSON | Inspect bounded repair errors and output-token use; do not eval or silently truncate |
| False/unknown math | Repair/split supported content or add a tested validator; never waive false math |
| Unsupported scene | Choose a supported representation or add a reviewed primitive in development |
| TTS mispronunciation | Change versioned lexicon/segment text, invalidate affected descendants, re-review |
| Overlong narration | Rewrite/split the lesson; do not cut final words or speed through reasoning |
| Caption collision / wide formula | Adjust trusted layout or split visual beat; rerender and re-review |
| Isolation denied intended work | Inspect minimal required access; repeat deny/allow tests after change; no unrestricted retry |
| Network attempt | Stop/quarantine, find hidden dependency/fetch, fix provisioning/local loading |
| Pressure/timeout | Preserve diagnostics; pause queue; reduce tested profile cost within scope |
| Exhausted retries | Stop and diagnose; new job IDs must not be used to hide repeated failures |

## Resume and selective repair

Use job inspection to see the last committed stage. Resume verifies hashes and leases; valid ancestors are reused. An override is a new revision with author/reason/parent and downstream invalidation, not an unrecorded edit to a successful output. Corrections to math invalidate validation and all dependent media; narration affects claim/coverage validation as well as speech/timing/media; theme affects rendering. Any changed reviewed target invalidates its approval.

If a renderer bug affects many jobs, fix the trusted template once and rerun affected regression tests before replaying queued jobs. The model must not patch engine source or install packages during a production retry.

## Retention, backup and cleanup

Keep approved/published bundles and provenance. Failed attempts become cleanup-eligible after the configured window; eligibility is not permission to remove inputs or publication history. Show a dry-run list before cleanup and protect active jobs, shared assets and user-authored source content. Delete regenerable caches first if space is tight.

Back up SQLite with a consistent backup operation plus referenced files, manifests and environment/profile locks. Verify a restore in a separate directory, checking hashes and job state. A folder copy taken mid-write without reconciliation is not assumed consistent. Model files can be re-provisioned from pinned hashes if their licenses/availability allow; preserve their manifests even if bulky weights are stored separately.

## Change promotion and rollback

Update one of model, prompt, template, runtime, voice or encoder at a time when practical. Use candidate profiles and regression/held-out evidence; retain the old active profile until promotion is explicit. Preserve failed experiments. Roll back the active profile rather than deleting newer artifacts or relabeling their provenance.

At each handoff, report: current milestone; files/behavior implemented; actual tests/results; target-host checks; unresolved failures; actual model/voice/tool identities; any unavailable gates; and the next smallest reviewable step. Update WORK_STATUS and CHANGELOG in the implementation repository with actual state.
