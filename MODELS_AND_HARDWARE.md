# Model selection and M5 Pro optimization

Original research date: 2026-10-26. The candidate research below predates implementation. The 2026-11-01 update at the end records the actual pinned target-host tuple. Actual generation has run; frozen comparative benchmarking and an optimal-model claim remain unpassed.

## Hardware facts versus host unknowns

The user specifies MacBook Pro M5 Pro with 48GB unified memory. Apple's [14-inch specifications](https://support.apple.com/en-us/126318) confirm M5 Pro configurations with 48GB, 15/18 CPU cores and 16/20 GPU cores, and hardware media engines. Its [16-inch specifications](https://support.apple.com/en-us/126319) describe the other chassis. The user's screen size, chip bin, OS build, disk and power mode have not been verified. Memory capacity alone does not identify CPU/GPU count. Vendor AI marketing numbers are not reel-generation measurements.

M0 `doctor` should collect only relevant local facts: ARM64 process architecture, macOS build, CPU/chip name, available CPU cores, GPU/Metal availability where accessible, memory bytes, free disk, power mode/source, tool availability and dependency versions. Avoid full serial-number-bearing hardware dumps. If access is limited, report `unknown` or `not_tested`, not an invented host capability.

Use native ARM64 environments; Rosetta is not the performance baseline. MLX is an [Apple Silicon array framework](https://github.com/ml-explore/mlx); [MLX-LM](https://github.com/ml-explore/mlx-lm) provides local text-generation tooling. This supports choosing MLX as a candidate architecture, not a promise that every model architecture/quantization works with every MLX release. No Neural Engine acceleration is assumed for these paths.

## Verified candidate ledger

| Candidate / exact repository | Verified evidence | Proposed role / status |
|---|---|---|
| [`mlx-community/Qwen3-8B-4bit`](https://huggingface.co/mlx-community/Qwen3-8B-4bit) | Card identifies Qwen3-8B MLX conversion and MLX-LM usage; Apache-2.0 label | First baseline for lesson/scene JSON; must pass quality and host tests |
| [`mlx-community/Qwen3-14B-4bit`](https://huggingface.co/mlx-community/Qwen3-14B-4bit) | Card identifies Qwen3-14B MLX conversion and MLX-LM usage; Apache-2.0 label | Higher-capacity challenger; select only if qualified output rate benefits |
| [`mlx-community/Qwen2.5-Coder-14B-Instruct-4bit`](https://huggingface.co/mlx-community/Qwen2.5-Coder-14B-Instruct-4bit) | Card identifies MLX conversion and MLX-LM use; Apache-2.0 label | Optional challenger for scene JSON/repair; not a reason to permit code execution |
| [`mlx-community/Kokoro-82M-bf16`](https://huggingface.co/mlx-community/Kokoro-82M-bf16) | MLX TTS conversion; card names MLX-Audio; Apache-2.0 label | First TTS candidate; verify chosen voice and all language assets |
| [`mlx-community/Qwen3.5-9B-4bit`](https://huggingface.co/mlx-community/Qwen3.5-9B-4bit) | Card documents conversion/use through **MLX-VLM**, not simply a text-only MLX-LM recipe | Optional later experiment, excluded from initial two-candidate bake-off; do not assume drop-in compatibility |

Model-card conversion versions are historical provenance, **not verified minimum runtime versions**. Hugging Face's generic “use this model” snippets can suggest unrelated runtimes; follow the explicit MLX conversion card and runtime documentation, then prove the exact pair locally. Pin immutable revisions after download selection; this planning package deliberately does not invent commit hashes.

Kokoro's [upstream card](https://huggingface.co/hexgrad/Kokoro-82M) and [MLX-Audio repository](https://github.com/Blaizzy/mlx-audio) establish a documented local TTS route. The runtime includes [Qwen3](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/models/qwen3.py) and [Kokoro](https://github.com/Blaizzy/mlx-audio/blob/main/mlx_audio/tts/models/kokoro/kokoro.py) implementations, strengthening documented architecture support without proving a working pinned tuple. Voice quality, math pronunciation, complete offline dependencies and commercial release suitability remain gates. A label on weights does not automatically inventory every voice, dictionary, font or library dependency.

## Selection procedure

1. Inventory the actual target Mac and choose a compatible ARM64 Python/runtime tuple.
2. Resolve and download only the authorized baseline and TTS assets in provisioning mode. Retain revision/hash/license manifests; no bulk download of every candidate.
3. Load from local paths, run a short schema request and math-narration sentence with networking denied. Capture actual Metal availability and peak memory. A blocked environment is `not_tested_on_target`, not a model failure or success.
4. Freeze prompts, templates and evaluation briefs; compare 8B versus 14B on BENCHMARKS. Include output-length limits, JSON parse rate, math rejects, editorial scores and repair cost.
5. Choose the smallest model meeting correctness, reliability and editorial gates. A larger model wins only if its better accepted-output rate outweighs added load/time/memory.
6. Promote exactly one production profile and retain an explicitly selected local fallback profile only if it separately passes. No automatic escalation to a cloud model. No automatic cross-model repair in v0.1; benchmark each route separately before adding routing complexity.
7. Re-run targeted regressions when changing weights, tokenizer/template, MLX, prompts or generation settings.

No production model is selected by this package. Qwen3-8B is the **proposed first benchmark baseline**, not a guarantee of sufficient mathematical/pedagogical quality.

## Memory sizing without false precision

The rough 4-bit weight-only arithmetic is parameters × 0.5 bytes: 8B ≈4 decimal GB and 14B ≈7 decimal GB. These are illustrative lower-order estimates, not repository sizes or peak-memory predictions. Quantization metadata, mixed-precision tensors, tokenizer, KV cache, intermediate activations, runtime overhead and shared GPU/CPU allocations add memory. Use actual downloaded sizes and measured process/MLX counters.

Do not select a model because its weights are “under 48GB.” Reserve substantial memory for macOS, tools and the user. Start with the canonical soft/hard worker budgets, serial scheduling and bounded contexts. If the host is busy or pressure increases, defer work. Do not manipulate system wired-memory limits, disable safeguards or change kernel settings to force a larger candidate to fit.

## Proposed production profile to benchmark

```yaml
profile: qwen3-8b-baseline-candidate
runtime: mlx-lm
model_repo: mlx-community/Qwen3-8B-4bit
model_revision: null  # resolve and pin in explicit provisioning; null cannot be activated
model_local_path: null
input_token_limit: 8192
output_token_limit: 2048
seed: 42
thinking_mode: disabled_if_supported_and_verified
sampling: upstream_recommended_settings_then_frozen_after_smoke_test
concurrency: 1
network: deny
status: candidate_not_activated
```

The [upstream Qwen3 card](https://huggingface.co/Qwen/Qwen3-8B) documents a chat-template thinking switch. Test the installed tokenizer's implementation; do not merely append a string and assume it works. For bounded JSON drafts, start with thinking disabled if supported, compare against a measured reasoning profile for lesson planning, and preserve both settings in results. Treat truncation or an unclosed reasoning block as a failed attempt. Do not strip arbitrary prefix text until malformed output looks like valid JSON. Reasoning tokens count toward output and time limits.

Choose sampling parameters through a small smoke test and upstream guidance; then freeze and record temperature/top-p/top-k/repetition settings and seed. A greedy diagnostic is useful but not automatically the best Qwen operating profile. Do not promise seed-based bit identity. Check that the pinned runtime/model context capacity accommodates the actual prompt plus reserved output; the input-token limit is not the total context budget. Enforce token counts before/after inference and reject oversize context instead of silently truncating prerequisite or domain information.

## Optimization sequence

| Priority | Change to test | Guardrail |
|---|---|---|
| 1 | Shorter schema prompts and a small prerequisite slice | Keep domains/assumptions and objective intact |
| 2 | Reuse verified lesson/math/audio stages and scene clips | Hash-based dependency invalidation |
| 3 | Keep one text worker warm through planning, exit before heavy media | Measure aggregate footprint and load cost |
| 4 | Compare short versus larger bounded contexts | Never use advertised max context as default |
| 5 | Quantization/size comparison | Full quality regression, not just tokens/s |
| 6 | Preview before final render; cache TeX/fonts during setup | Repeat offline from clean job caches |
| 7 | Cairo renderer baseline, measured CPU worker/thread counts | No assumption that Metal accelerates Cairo |
| 8 | Compare VideoToolbox and software H.264 encoding | Inspect thin equations, color and text artifacts |
| 9 | Optional chunked/prefix caching supported by pinned runtime | Prove cache correctness and invalidate by model/template |
| 10 | Optional overlapping CPU-only work | Only after serial reliability baseline, measured memory headroom |

Avoid speculative decoding, fine-tuning, multi-model residency, huge contexts and high render parallelism in the first release. They add compatibility dimensions before a baseline exists. CPU/GPU/encoder activity, power and thermals are shared constraints, not independent free accelerators.

## Optimization completion

“Optimized for this MacBook” requires an archived host profile, reproducible baseline, comparison table, quality-preserving chosen profile, 20-job soak and known limitations. It cannot be established by picking a quantized filename or quoting another person's benchmark.

## Implementation update — 2026-11-01

The actual target host reports Apple M5 Pro, 48GiB unified memory and 18 CPU cores. Core Python is 3.12.13; Manim 0.22.1 is installed. Text and audio use separate locked ARM64 environments because their working MLX versions differ. Actual isolated Metal inference and local safetensors TTS have run. This confirms that installed tuple on this host, not every Apple Silicon configuration.

The provisional default is `mlx-community/Qwen3-14B-4bit`, revision `a4d9b2df59d2c150bef02fcbe0d91046b7ca33a4`, MLX-LM 0.31.3, MLX 0.31.2 and llguidance 1.9.1. The preserved 8B profile had repeated development failures; no frozen A/B selection protocol has been completed. The actual model/voice asset hashes and runtime/toolchain details are captured in each completed bundle's provenance.

Default audio (ADR-035) uses `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16`, revision `a6eb4f68e4b056f1215157bb696209bc82a6db48`, and `mlx-community/whisper-large-v3-turbo`, revision `a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb`, with tokenizer files from `openai/whisper-large-v3`, revision `06f233fe06e710322aca913c1bc4249a0d71fce1`. They run in `workers/voice` with MLX-Audio 0.6.13 and MLX 0.33.0, separate from the older Kokoro worker. One isolated run of a 130-word script took 42 s (36 s speaking, 6 s listening) for 45 s of audio, with 14.8 GB peak MLX memory.

The Kokoro profile uses `mlx-community/Kokoro-82M-bf16`, revision `a71e4d38b236d968966a2002c4c895dbd12b1c3c`, preset `af_heart`, MLX-Audio 0.6.3 and MLX 0.32.4. Only safetensors weights are used. English phonemizer and language assets are local. Manim uses CPU Cairo; only the MLX workers are claimed to use Metal. Software H.264 is the working baseline; VideoToolbox quality/speed comparison remains unmeasured.

See IMPLEMENTATION_EVIDENCE.md for complete-run timing, failures and qualification limits. These observations do not satisfy the frozen M3 benchmark or demonstrate an optimal model.

## Optional instruct challenger — focused development experiment

Preserved14Bfailures now identify a concrete concise-authoring/alignment deficiency. One additional candidate, [mlx-community/Qwen3-30B-A3B-Instruct-2507-4bit](https://huggingface.co/mlx-community/Qwen3-30B-A3B-Instruct-2507-4bit), is pinned at e9675aa3ca5f900ccef55267914466d55ab325fa and provisioned separately using scripts/provision_text_candidate.py. The complete selected public files total17,197,085,810bytes, including its separate4040bytechat_template.jinja. An earlier incomplete inventory is preserved with the native failure. The upstream non-thinking instruct variant and installed qwen3_moe runtime support justify testing, not a compatibility/performance promise. Profile local30-instruct.json remains optional and explicitly candidate_not_selected; the default remains14B.

Use the same denied-network worker and budgets. Record actual load/Metal/RSS/script/media results before activation. This is a focused development challenge, not the frozen M3 A/B or approval result.32Bwas researched but not downloaded. Exact provisioning metadata and native evidence are under evaluation/runs/model-candidates and WORK_STATUS.

The corrected instruct tuple generated real constrained text on Metal using the existing MLX-LM0.31.3/MLX0.31.2worker. Early requests observed about86–90generated tokens/second and17.6–17.8decimal GB MLX peak allocation; these are development observations with warm file caches, not a controlled performance comparison or exact exclusive footprint. Full source/renderer/editorial qualification is separate. Native prose repairs still exposed omitted factoring reasons, motivating exact-span editing rather than automatic model selection.
