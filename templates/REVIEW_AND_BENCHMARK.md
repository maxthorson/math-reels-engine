# Review and benchmark record templates

These are human-editable templates for future evidence. Empty fields are not evidence. Replace placeholders only with observed results; retain unknown/unavailable values honestly.

## Per-reel review

```text
Review ID:
Reviewer label / date:
Job ID / actual mode / actual backend:
Concept ID / lesson revision:
Final media SHA-256:
Validation report SHA-256:
Cover / social caption / bundle hashes:

Automated gates and report paths:
Supported formal claims: verified / total; false/unknown/unsupported/error counts:
Unlisted or narrative claims checked against transcript and visuals:
Domains, assumptions, units and exceptions checked:
Checkpoint answer independently checked:

Watched actual final video with sound: yes/no
Watched muted / captions checked: yes/no
Pronunciation, pacing and checkpoint pause:
Phone-size math/caption readability and overlay/crop check:
Cover, source/rights notes, series/next link:

Correctness/domain honesty: pass/fail
Conceptual clarity: 1–5
Visual usefulness: 1–5
Narration/caption quality: 1–5
Atomic objective fit: 1–5
Active review/repair minutes:
Decision: approve / changes_required / reject
Required changes / explicit visual-warning waivers with rationale:
Approval scope and exact hashes:
```

An approval requires every scored category ≥4 and all hard gates, including correctness, to pass. No field in this template authorizes a model to sign a human review. The implemented ReviewRecord must validate that its target hashes still match.

## Benchmark selection report

```text
Report ID / date / evaluator:
Question and frozen protocol version:
Dataset IDs, hashes and support/category counts:
Gold-answer authorship and independence:
Seeds and randomized candidate order:
Tuning versus held-out boundary:

Host: chip/bin, CPU/GPU counts, RAM bytes, OS build, architecture:
Power source/mode, background load, free disk, known conditions:
Worker locks / tool versions / FFmpeg build:
Model repo, immutable revision, quantization, tokenizer/template hashes:
TTS/voice/lexicon hashes:
Prompt/schema/theme/compiler versions:
Context/output limits, sampling, thinking mode:
Isolation backend/version and offline evidence:

Trials intended / completed / failed / censored:
First-pass schema and all-formal-claim pass rates:
Ready-for-review jobs / all intended production jobs:
Human-approved jobs / all intended production jobs:
Per-stage p50/p95/range with sample sizes and percentile method:
Cold load versus warm inference; prompt versus generation tokens/s:
TTS factor; render factor; encode time/file size/visual review:
Observed memory counters, scope/limitations, pressure/swap delta:
Energy/thermal observations or not_available:
Model calls, retries and exhausted-job reasons:
Elapsed and active creator time per qualified reel:
Actual API spend / observed runtime network requests:

All hard gates and any advisory targets missed:
Rejected profiles and reasons:
Selected profile / rationale / remaining limitations:
Production scope supported by this sample:
Raw-result/report paths and hashes:
Reviewer disagreement or single-reviewer limitation:
ADR/profile promotion and rollback reference:
```

## Publication observation

```text
Publication record ID / destination:
Actual post URL/ID / timestamp:
Approved bundle hash / lesson revision / concept and series position:
Upload/UI/disclosure checks performed:
Any platform-side edits and reviewed variant:
Observation window and exact available metric definitions:
Raw aggregate reach/play/watch/save/share counts, with denominators:
Repeated questions / confusion / correction incidents:
Creator time and production notes:
Next experiment; no learning-gain claim from engagement alone:
```
