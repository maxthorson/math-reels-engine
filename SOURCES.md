# Sources, fact checks, and provenance

Research checked **2026-10-26**. Links establish the stated external facts; they do not establish a working pinned environment, the user's exact hardware bin, good educational output, or measured M5 performance. All project architecture/editorial defaults are proposals unless explicitly identified as confirmed user decisions.

## Conversation evidence

Reference: [Identify Manim Library](chatgpt-conversation://6adef5e5-210c-83ea-ac8f-354b7124b214), conversation ID `6adef5e5-210c-83ea-ac8f-354b7124b214`.

The read returned five recent user turns: AI generates the whole video; Instagram as a destination; videos first and app later; a solid pipeline optimized for local MacBook hardware to reduce ChatGPT generation usage; a full source-of-truth handoff request. Assistant messages were reference placeholders, not readable advice. No older-page cursor was returned. The present user request explicitly supplies tiny linked concepts, optional placement/skip, broad curriculum and M5 Pro 48GB. Do not attribute unrecovered assistant details to this chat.

## Hardware and local inference

| ID | Primary source | Established fact / limit |
|---|---|---|
| S01 | [Apple: 14-inch M5 Pro/M5 Max specifications](https://support.apple.com/en-us/126318) | M5 Pro configurations include 48GB; CPU/GPU options and media engines are documented. Does not identify this user's exact machine. |
| S02 | [Apple: 16-inch M5 Pro/M5 Max specifications](https://support.apple.com/en-us/126319) | Documents the other chassis; screen size is still user-host unknown. |
| S03 | [MLX upstream repository](https://github.com/ml-explore/mlx) | Apple Silicon framework route; not proof of a particular model's working local inference. |
| S04 | [MLX-LM upstream repository](https://github.com/ml-explore/mlx-lm) | Documented local text-generation tooling and model handling. Exact runtime/version compatibility needs local tests. |
| S05 | [MLX-LM Qwen3 implementation](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/models/qwen3.py) | Runtime includes Qwen3 model implementation. Moving main branch is research evidence, not the future production lock. |

## Exact model/voice names

| ID | Primary model card / code | What was verified |
|---|---|---|
| S06 | [mlx-community/Qwen3-8B-4bit](https://huggingface.co/mlx-community/Qwen3-8B-4bit) | Exact repo exists; MLX conversion from Qwen3-8B; explicit MLX-LM use; Apache-2.0 label. |
| S07 | [mlx-community/Qwen3-14B-4bit](https://huggingface.co/mlx-community/Qwen3-14B-4bit) | Exact repo exists; corresponding MLX conversion and runtime route; Apache-2.0 label. |
| S08 | [mlx-community/Qwen2.5-Coder-14B-Instruct-4bit](https://huggingface.co/mlx-community/Qwen2.5-Coder-14B-Instruct-4bit) | Exact repo exists; MLX conversion and MLX-LM use documented; Apache-2.0 label. Generic Hub deployment snippets are not compatibility guarantees. |
| S09 | [Qwen/Qwen3-8B upstream](https://huggingface.co/Qwen/Qwen3-8B) | Chat-template thinking control is documented. Installed conversion/tokenizer behavior still needs verification. |
| S10 | [mlx-community/Qwen3.5-9B-4bit](https://huggingface.co/mlx-community/Qwen3.5-9B-4bit) | Exact repo exists; inspected card documents MLX-VLM conversion/use. Do not assume drop-in text-only MLX-LM compatibility. |
| S11 | [mlx-community/Kokoro-82M-bf16](https://huggingface.co/mlx-community/Kokoro-82M-bf16) | Exact MLX TTS repo and MLX-Audio route; Apache-2.0 label. Voice/dependency completeness is not proven. |
| S12 | [hexgrad/Kokoro-82M upstream](https://huggingface.co/hexgrad/Kokoro-82M) | Upstream TTS model and weight license metadata. Asset-specific rights still need an inventory. |
| S13 | [MLX-Audio repository](https://github.com/Blaizzy/mlx-audio) | Explicit Kokoro loading/generation example. |
| S14 | [MLX-Audio Kokoro implementation](https://github.com/Blaizzy/mlx-audio/blob/main/mlx_audio/tts/models/kokoro/kokoro.py) | Model/generation implementation exists; local model/voice/pipeline loading must be audited under network denial. Source existence does not prove a no-download runtime path. |

No weights were downloaded or executed. Conversion-version notes on model cards are historical metadata, not verified minimum supported versions. Candidate commit hashes were not invented or activated. Exact revisions, files and licenses must be frozen during explicit provisioning, then validated on the actual host.

Attempts to fetch some model `raw/main/config.json` URLs through the web tool failed. Model-card/runtime-source verification is therefore distinguished from full configuration/weight inspection. The model list is a practical verified candidate set, not an exhaustive latest-model ranking.

## Rendering, math, media and Codex

| ID | Primary source | Established fact / limit |
|---|---|---|
| S15 | [Manim Community installation](https://docs.manim.community/en/stable/installation/uv.html) | Documents macOS Cairo/pkg-config prerequisites and optional TeX setup. The engine's formula path needs actual MathTex/TeX/dvisvgm tests. |
| S16 | [SymPy parsing documentation](https://docs.sympy.org/latest/modules/parsing.html) | `parse_expr` warns that it uses eval. Supports the decision to avoid untrusted string parsing; does not prove our future AST checker correct. |
| S17 | [FFmpeg VideoToolbox encoder source](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavcodec/videotoolboxenc.c) | Official hardware-encoder integration exists. Installed binary support and output quality remain local tests. |
| S18 | [FFmpeg loudnorm documentation](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) | Documents measured loudness/true-peak controls and two-pass use. Engine targets are product proposals, not platform mandates. |
| S19 | [FFmpeg license considerations](https://ffmpeg.org/legal.html) | Optional build components affect licensing; retain build/provenance details rather than assuming every binary is identical. |
| S20 | [Apple App Sandbox entry](https://developer.apple.com/documentation/security/app-sandbox) | Starting point for the proposed isolation spike. The fetched entry required JavaScript; full helper design and compatibility were not verified. |
| S21 | [OpenAI: custom instructions with AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | Repository-level durable instructions are a documented Codex workflow. This package uses a concise entry file and ordinary linked documents. |

FFmpeg documentation initially timed out; the loudnorm and license pages were successfully retrieved during completion. This does not change the absence of installed-binary tests. No OpenAI API integration or API key is required by the proposed engine. Codex is used for development, while production authoring uses local models.

## Instagram checks that remain unresolved

The [Instagram reel size/help page](https://www.facebook.com/help/instagram/1038071743007909) redirected to a login/blocked page. The [Meta content-publishing page](https://developers.facebook.com/docs/instagram-platform/content-publishing/) returned rate limiting. Meta's [Postman Reels publishing collection](https://www.postman.com/meta/instagram/folder/f95kq5e/reels-publishing) returned an incomplete interactive page. These are references for future verification, **not sources claimed to establish current complete upload limits**.

Consequently no current maximum duration/file size, API permission set, account eligibility or disclosure control is asserted. The proposed export preset must be checked in the user's actual upload route before publication. No account access occurred.

## Prior-project lessons and non-evidence

Prior local tutoring work informed general safeguards: actual Metal-host verification, independent expected answers, and separation of educational evidence from synthetic success. No prior project's cache state, performance numbers, test count or content quality was reused as evidence for this engine. No prior memory file or unrelated project file is included in the ZIP.

## Refresh policy

At implementation, verify exact runtime/model/OS compatibility before provisioning. At promotion, pin and test the complete tuple. At publication, recheck current account/platform behavior. If a source changes or cannot be retrieved, record uncertainty; do not fill it with a plausible version number, fake benchmark or guessed API rule.

## Implementation verification — 2026-11-01

- Actual installed Manim Community0.22.1 was checked against [official installation documentation](https://docs.manim.community/en/stable/installation.html); successful real MathTex and media renders establish the installed host tuple.
- The pinned [Kokoro model card](https://huggingface.co/mlx-community/Kokoro-82M-bf16/blob/a71e4d38b236d968966a2002c4c895dbd12b1c3c/README.md) identifies Apache2.0 and the MLX route. Installed MLX-Audio0.6.3 implementation and actual safetensors/af_heart synthesis establish this engine's route; an old card command alone was not treated as compatibility evidence.
- Qwen3-14B snapshot `a4d9b2df59d2c150bef02fcbe0d91046b7ca33a4` was provisioned from [the MLX community repository](https://huggingface.co/mlx-community/Qwen3-14B-4bit), pinned/hashed locally and actually loaded by MLX-LM0.31.3. The current web tool could not reopen the pinned README URL during the final verification pass; the local pinned card/config and actual inference remain the evidence. No model identity or speed was inferred merely from RAM size.
- [llguidance's primary repository](https://github.com/guidance-ai/llguidance) and installed1.9.1 bindings informed the local constrained-decoding adapter. Strict post-generation checks remain required.
- Host/tool versions, actual denied-network/TeX/cancellation probes and measured exports are local execution evidence in IMPLEMENTATION_EVIDENCE.md and per-job reports, rather than externally sourced performance claims.

## Additional local-model investigation —2026-11-01

- [MLX conversion: Qwen3-30B-A3B-Instruct-2507-4bit](https://huggingface.co/mlx-community/Qwen3-30B-A3B-Instruct-2507-4bit): identifies the qwen3_moe conversion, Apache-2.0 label and MLX-LM usage; historical conversion runtime0.26.3 is provenance, not a minimum-version guarantee. Public immutable metadata revision e9675aa3ca5f900ccef55267914466d55ab325fa and selected file sizes/hashes are retained locally. This is the single optional challenger being provisioned.
- [Upstream Qwen3-30B-A3B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507): documents a non-thinking-only model with30.5Btotal/3.3Bactivated parameters and claimed instruction/writing improvements. Those vendor evaluations are not this engine's measurements or evidence of pedagogical quality.
- [MLX Qwen3-32B4-bit](https://huggingface.co/mlx-community/Qwen3-32B-4bit): also verified as a real MLX conversion with an18.4GBlisted size; researched alternative only, not downloaded or tested here.

The installed MLX-LM0.31.3 includes qwen3_moe source, but actual target-host loading/Metal/memory/quality are independent gates. Do not infer them from the model-card filename, advertised context window or48GBcapacity. No runtime/model download is part of generate.
