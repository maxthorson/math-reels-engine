# Recreate the engine environment

The working Mac is already configured. These are explicit online setup operations for a fresh checkout; generation never runs them. The source archive omits models, vendor tools, caches, environments, job databases and generated media.

Use native ARM64 macOS and Python 3.12. Other chips/OS builds remain untested. Check free space first: model assets occupy roughly 9GB plus environments/TeX, and runtime additionally reserves 30GiB free. Download sizes are approximate; check the pinned upstream file listings before setup. Native dependencies on the working host were Cairo, Pango and pkgconf; FFmpeg with libx264/AAC was already installed. Reinstalling globally is a deliberate setup operation, not part of generation.

With `uv` and native prerequisites available:

```sh
uv sync --locked --extra media
uv sync --locked --project workers/text
uv sync --locked --project workers/audio
workers/text/.venv/bin/python scripts/provision_assets.py --text-model
```

This downloads the pinned Kokoro safetensors/voice, TinyTeX v2026.10, and Qwen3-14B 4-bit. It does not use a Hugging Face account token. The TinyTeX package manager may need an explicit update before installing dvisvgm; package-manager self-updates are setup only:

```sh
"$PWD/vendor/tinytex/bin/universal-darwin/tlmgr" update --self
"$PWD/vendor/tinytex/bin/universal-darwin/tlmgr" install dvisvgm standalone preview amsmath amsfonts babel-english xcolor
```

The verified host ran these package setup operations; this is not an assertion that every future CTAN snapshot will remain compatible. The export provenance captures the actual installed TeX package database hash. Do not silently replace a working toolchain during production.

Recreate the profile with **current local paths**, then prove isolation on the new host:

```sh
PYTHONPATH=src .venv/bin/python -c 'from math_reels.local_models import provision_profile; provision_profile("14b")'
./run.sh doctor --json
./run.sh isolation verify --output evaluation/runs/isolation-current.json
PYTHONPATH=src .venv/bin/python scripts/verify_runtime_controls.py
```

`provision_profile` inventories existing files; it never downloads. It records exact asset hashes and worker package versions. Do not copy another machine's absolute-path profile and assume compatibility. The 8B comparison profile additionally needs its separate pinned model cache; it is optional for ordinary generation.

Finally perform an actual complete generation using [ENGINE_GUIDE.md](ENGINE_GUIDE.md), inspect the video, and retain evidence. A recreated lock or passing unit suite alone does not prove Metal/TTS/Manim compatibility. The tested native boundary is a legacy compatibility backend and may fail on another OS; a failed boundary blocks generation.
