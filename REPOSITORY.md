# Intended repository and command surface

Status: historical target layout and milestone command plan. The current small src/math_reels implementation and actual supported commands are described in ENGINE_GUIDE. General batch/benchmark/publication commands remain proposals. No future-app infrastructure has been built.

## Target tree

```text
math-reels/
  README.md, AGENTS.md, SOURCE_OF_TRUTH.md, PRD.md, ...
  pyproject.toml
  uv.lock
  environment.lock.json          # exact worker/tool compatibility matrix
  src/math_reels/
    cli.py
    config.py
    contracts/                   # typed content, AST, job and manifest records
    curriculum/                  # graph validation, snapshots, export
    orchestration/               # DAG, budgets, state, retries, invalidation
    storage/                     # SQLite, atomic writes, reconciliation
    validation/                  # safe constructors, bounded math, coverage
    adapters/                    # planner/TTS/render/encoder interfaces
    workers/                     # JSON-in/out entry points, process supervision
    isolation/                   # unavailable backend, later tested native runner
    rendering/                   # trusted Manim templates and layout
    media/                       # timing, captions, FFmpeg, QC, cover
    review/                      # local reports, explicit human review records
    publishing/                  # export/record only, no automatic upload
  config/
    defaults.toml
    profiles/                    # candidate/activated local profiles
  content/
    concepts/                    # original/reviewed versioned JSON
    edges.json
    lessons/
    sources/                     # local reviewed notes and rights metadata
  prompts/                       # versioned bounded templates and repair prompts
  assets/
    themes/
    fonts/                       # licensed assets + notices or provision manifest
    pronunciation/
  schemas/                       # exported from implemented typed models
  fixtures/
    secant-slope/
    adversarial/
  tests/
    unit/
    integration/
    security/
    media/
    hardware/                    # opt-in actual host tests, never fake successes
  evaluation/
    datasets/
    gold/
    runs/                        # generated local results, excluded from normal Git
  scripts/                       # narrow developer/provisioning utilities
  state/                         # ignored job DB and local artifact root
  exports/                       # ignored final bundles
  templates/                     # this package's human review/example templates
```

`math-reels` is a working repository label, not approved branding. M0 creates only directories needed for its implemented slice. Do not scaffold empty app services, websites or mobile projects.

## Dependencies and environments

Core M0: Python 3.12 ARM64 candidate, Pydantic v2, SymPy, a CLI implementation, pytest and Ruff. SQLite is in the standard library. Resolve exact compatible versions into the lock; do not invent a working lock in advance. Prefer argparse initially if adding Typer gives no useful benefit.

M1 media: Manim Community, Cairo/pkg-config, chosen fixed TeX toolchain/dvisvgm, FFmpeg/ffprobe, licensed fonts; TTS if needed for the narrated fixture. M2 inference: MLX/MLX-LM, MLX-Audio and exact model/voice assets. These are optional isolated worker dependencies, not mandatory imports for the core CLI. Core tests and doctor must run without loading Metal or multi-GB weights.

If separate worker environments are needed, use `workers/<name>/pyproject.toml` and locks, with explicit executable paths in the environment manifest. Every subprocess uses a versioned request/result schema over stdin/stdout, with diagnostics on stderr. No local HTTP service is necessary.

## CLI contracts by milestone

All names are proposed. M0 must implement its listed commands as working behavior; later commands should be absent or fail with `capability_not_implemented`, never print a fabricated success.

| Milestone | Command | Behavior |
|---|---|---|
| M0 | `reels doctor --json` | Read-only host/tool inventory; unavailable probes reported explicitly; no install/download |
| M0 | `reels schemas export --output schemas/` | Export schemas from implemented typed models |
| M0 | `reels validate --lesson PATH --curriculum PATH` | Strict structural, graph and supported-math report; explicit partial scope |
| M0 | `reels fixture --name secant-slope --state-dir state/` | Execute ingest/context/fixture lesson/validation, persist artifacts; block before unimplemented speech/media |
| M0 | `reels jobs list --state-dir state/` | Show status, stage, reason and attempts |
| M0 | `reels jobs show JOB_ID --state-dir state/ --json` | Inspect job, hashes, counters and limitations |
| M0 | `reels jobs resume JOB_ID --state-dir state/` | Verify/checkpoint reuse and interrupted fixture recovery; remain blocked on missing capabilities |
| M1 | `reels render-fixture --name secant-slope --state-dir state/` | Real deterministic narrated media route under declared restrictions |
| M1 | `reels isolation verify --output REPORT` | Actual canary deny/allow suite on host |
| M1 | `reels review JOB_ID` | Produce/open a local report, without marking approved |
| M2 | `reels generate --concept ID --profile NAME --state-dir state/` | Real local AI complete draft, no runtime downloads |
| M2 | `reels generate --brief PATH --profile NAME --state-dir state/` | Bound topic brief, decompose/split or generate supported atomic lesson |
| M2 | `reels repair JOB_ID --override PATH` | New versioned override, invalidate descendants, regenerate within budgets |
| M2 | `reels jobs cancel JOB_ID` | Stop process group, preserve evidence |
| M2 | `reels approve JOB_ID --review PATH` | Validate explicit human review and exact bundle hashes; never auto-approve |
| M2 | `reels export JOB_ID --destination instagram --output DIR` | Approved publish bundle or clearly marked review-only draft |
| M3 | `reels batch --concepts PATH --profile NAME` | Bounded serial queue; global and per-job limits |
| M3 | `reels benchmark --suite NAME --profile NAME --output DIR` | Frozen benchmark with raw results and failures |
| M4 | `reels publication record JOB_ID --record PATH` | Record actual manual upload metadata; no uploading |

Provisioning utilities may be added in M1/M2 for explicitly named assets. A `provision` command must be a separate online operation with size/destination/license preview and immutable revision selection. `generate` must not call it implicitly.

## Exit codes and errors

Use a documented mapping: 0 = requested operation completed in its declared scope; 2 = invalid input/schema/config; 3 = capability or required asset unavailable; 4 = validation/QC failed; 5 = budget/timeout/resource exhaustion; 6 = isolation/policy violation; 7 = internal/runtime failure. Fixture execution intentionally ending at missing media returns 3 with the created job ID. A read-only `jobs show` can return 0 for successfully showing a blocked job.

Structured errors include code, stage, JSON path if relevant, message, retryability, attempt/budget information, and relative diagnostic paths. Logs must not dump the full environment or secrets. Progress is human-readable on stderr; `--json` emits one well-formed result on stdout.

## Development and source control

Use `uv sync --locked` after a lock exists; initial dependency resolution uses a normal explicit project setup step. Run `uv run pytest -q` and `uv run ruff check .` for the M0 core. Hardware/media/security suites are opt-in with clear markers and real prerequisites. A skipped hardware test is not a passed compatibility test.

Commit source, locks, small original fixtures, schemas and documentation. Exclude weights, caches, generated media, job databases, raw personal logs and credentials. Keep small golden metadata/hashes rather than multi-GB artifacts in ordinary Git. Store selected reviewed media outside the source tree with provenance; any Git LFS/cloud storage choice is a later proposal.

No API key, cloud account, Instagram login, Docker installation or frontend framework is required for M0.
