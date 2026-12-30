# Security, isolation, and offline operation

Implementation update, 2026-11-01: this file preserves the specification/protocol. Current measured results and unpassed gates are recorded in [IMPLEMENTATION_EVIDENCE.md](IMPLEMENTATION_EVIDENCE.md); the original requirements below define the release gates.
Status: controls specification. An actual legacy native compatibility backend and intended worker routes have been tested on the current Mac; see IMPLEMENTATION_EVIDENCE.md for exact identity/probes and remaining limits.

## Trust boundaries

The creator's explicit command and reviewed engine code are trusted for their authorized scope. Model outputs, imported lessons, external source notes and media metadata are untrusted data. Prompt injection can appear in any of them. A model response cannot grant permissions, set resource ceilings, activate a model, install a dependency, waive a failed check or approve a publication.

Threats include generated code execution, TeX file reads, arbitrary FFmpeg protocols/filters, path traversal/symlink escapes, malicious SVG/media, prompt-induced exfiltration, decompression/resource exhaustion and supply-chain changes. This is a local single-user production tool, not a hardened multi-tenant service. Do not expose an unauthenticated inference or control server on the network.

## Three operating modes

| Mode | Network | Writes | What may happen |
|---|---|---|---|
| Provision | Explicitly enabled for named assets | Chosen environment/model/asset directories | Install locked tools; fetch exact model revisions, voices, fonts, TeX packages |
| Generate/review | Denied at OS boundary for workers | Job/attempt directory and designated caches only | Infer, check, synthesize, render, assemble, inspect |
| Publish | Creator-controlled online activity | Publication record | Manual upload after exact export approval |

The generation engine has no cloud credentials or publishing token requirement. Offline environment variables and local-only model-loading flags supplement OS enforcement; they do not replace it. Any network attempt fails clearly and leaves a diagnostic. “It worked once with Wi-Fi off” alone is insufficient isolation evidence.

## Provisioning requirements

Record exact repository IDs, immutable model revisions, file hashes, tokenizer/chat templates, model/voice licenses, Python wheels, tool versions, fonts and TeX packages. Resolve model revisions online once; runtime uses verified local paths only. Download into staging, verify completeness and hashes, then atomically activate. Partial downloads are never active. No `trust_remote_code=True`, pickle weights, unreviewed remote scripts or `curl | sh` installers.

Pin worker environments independently if dependency conflicts require it. Capture FFmpeg build configuration and license status; libx264 and other build features can affect distribution obligations, as described in [FFmpeg's own license guidance](https://ffmpeg.org/legal.html). No proprietary music/assets by default. Preserve licenses and source references in export metadata. This is an engineering provenance gate, not a claim that a model-card label settles every downstream right.

Generation-time missing phonemizer dictionaries, tokenizer files, font caches, shader caches or TeX packages must fail locally. Prewarm only during explicit setup, then repeat a clean-cache offline test to reveal hidden downloads.

## Execution policy

- Accept a constrained JSON scene DSL. Do not execute arbitrary generated Python, shell, raw TeX, JavaScript, SVG scripts or plugin code.
- Use a fixed trusted renderer and typed math constructors. Forbid dynamically chosen module/class/function names and callbacks.
- Canonicalize paths against an allowlisted job root; reject traversal, absolute model-selected paths, symlinks escaping permitted roots, device files and FIFO tricks. Generated IDs are identifiers, not file paths.
- Copy validated assets into the attempt workspace with size/type limits. Do not feed user-supplied SVG or arbitrary media directly into a renderer in v0.1.
- Build subprocess arguments as arrays with `shell=False`; use fixed executables and controlled environment/PATH. No model-provided flags or filter graphs.
- Disable TeX shell escape and automatic installation; allow only compiler-generated math commands. The isolation boundary must also block reads of unrelated files even when TeX primitives are abused.
- FFmpeg receives local staged inputs with restricted protocols and fixed filters. A URL-like input or subtitle path is never interpreted directly from model text.
- Keep secrets out of environment, prompts and logs. Workers receive the minimum environment, a job-specific HOME/TMPDIR/cache location, and read-only access to necessary runtime/model assets.

## Native sandbox feasibility gate

The proposed path is an **OS-enforced native macOS worker wrapper**, investigated through a small Apple App Sandbox helper (with inherited restrictions for child tools) or another demonstrably effective native isolation backend. [Apple's App Sandbox documentation](https://developer.apple.com/documentation/security/app-sandbox) is the starting reference; a helper compatible with this toolchain is an unverified engineering task, not a ready-made solution.

Before choosing the wrapper, M1 must prove that it can launch locked Python/Manim/TeX/FFmpeg and, for inference workers where applicable, access Metal using only required read paths and job write paths. Signing/entitlements, inherited behavior, dynamic libraries, caches and helper installation must be explicitly tested. Runtime Python package managers are not allowed. Do not rely on undocumented/deprecated `sandbox-exec` profiles as an assumed durable solution.

If native isolation fails, keep content planning, validation and trusted fixture work usable, mark generated-content rendering unavailable, and present a concrete alternative isolation design. A local VM may isolate rendering, but Metal acceleration inside it is not assumed; it requires an ADR and independent performance test. Never quietly run untrusted generated content unrestricted to meet a video deadline.

For M0, implement the isolation interface and a backend that reports **unavailable** for automatic generated-content execution. Unit tests can exercise fake decisions. No native-isolation pass may be inferred from those fakes. M1's real deny tests are the gate.

## Required deny/allow tests

Use disposable canaries, never actual private files or credentials. Record which backend, OS build and executable tree were tested.

| Probe | Required behavior |
|---|---|
| Read unrelated home-directory canary | Denied |
| Write outside job root, including symlink/traversal attempt | Denied |
| Connect to outbound internet and local network endpoints | Denied; record attempts without leaking content |
| Resolve a remote hostname / fetch missing model files | Denied or impossible |
| Spawn unauthorized executable or shell from test payload | Denied by execution policy/isolation; descendants remain restricted |
| TeX attempts to read external canary or use shell escape | Denied |
| FFmpeg remote protocol input | Rejected before launch and blocked by isolation |
| Oversized AST, huge expression power, long text, extreme plot sampling | Rejected or terminated within quotas |
| Worker hangs, forks, or exceeds observed memory budget | Whole group terminated; state recoverable |
| Read staged model/font/runtime assets; write allowed output | Works |
| Complete intended render chain inside same restrictions | Works; required before declaring isolation usable |

Time/resource supervision is defense in depth. OS isolation does not prove the absence of parser vulnerabilities. An AST allowlist and a subprocess do not protect arbitrary host files by themselves.

## Data and recovery

Store local inputs, model outputs, errors and hashes only as necessary for reproducibility. Logs should use relative project paths and avoid device serial numbers, account names and credentials. Export a minimal public bundle; keep prompts/source notes private unless intentionally included.

Keep failed attempts for the configured review window. Preserve approved/published bundles. Clean-up must show a dry-run list and protect active jobs/shared model assets. Never delete user input or old approved versions automatically. Back up SQLite consistently using its backup mechanism plus referenced files; verify restores through hashes.

## Security release statement

Release notes must identify the tested isolation backend and OS version, known limitations, actual offline test results and any blocked capabilities. Do not label the engine “sandboxed,” “secure,” or “fully offline” merely because its happy path uses local files.

## Runtime asset closure correction

Relevant local model/audio data files, including separate .jinja chat templates, must be present in the pinned asset manifest as well as content-hash verified. An unlisted runtime data file blocks loading; unsupported pickle-like weight files block execution. Adding a tokenizer template after an old job failed does not authorize that frozen job to load it untracked. Provision the same immutable source file, preserve the old manifest and start a correctly pinned job. This was exercised against the optional instruct challenger and the existing14Bprofile. It supplements the tested native boundary; it is not a general proof of every dependency's integrity or future-OS isolation.

## Worker input polling fix — 2026-11-03

Large immutable requests now arrive through an unlinked attempt-local temporary file descriptor, avoiding pipe backpressure while the supervisor polls slow-starting children. Output/error collection and all deny/allow/resource/cancel rules remain unchanged. The isolation implementation identity changed, so the actual seven base probes and five runtime controls were rerun and passed; evidence is in `evaluation/runs/general-layout/isolation-current.json` and `runtime-controls-current.json`. The 512KB delayed-reader unit fixture proves byte delivery only and deliberately does not qualify native isolation. See ADR-025.
