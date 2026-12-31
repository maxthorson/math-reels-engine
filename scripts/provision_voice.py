"""Explicit ONLINE provisioning for voice A; generation never imports this file.

Every file is checked against the hashes in config/voice-a-assets.json. The
reference recording is a local computer-made file, so it is copied from
--reference rather than downloaded.
"""

import argparse
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path

from math_reels.io import file_hash, read_json, write_json
from math_reels.local_models import DEFAULT_PROFILE, ROOT, runtime_versions, verify_profile

SPEC = ROOT / "config/voice-a-assets.json"


def fetch(row, target, local):
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    source = next((p for p in local if p.is_file() and file_hash(p) == row["sha256"]), None)
    if source:
        # An APFS clone shares storage with the source file.
        if subprocess.run(["/bin/cp", "-cL", source, partial], capture_output=True).returncode:
            shutil.copyfile(source, partial)
        partial.chmod(0o644)
    elif "repo" in row:
        url = f"https://huggingface.co/{row['repo']}/resolve/{row['revision']}/{row['source']}"
        with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as out:
            shutil.copyfileobj(response, out, 4 * 1024 * 1024)
    else:
        raise SystemExit(f"{row['path']} is a local file; pass --reference")
    if file_hash(partial) != row["sha256"]:
        partial.unlink()
        raise SystemExit(f"Hash mismatch for {row['path']}")
    partial.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, help="Approved computer-made reference WAV")
    parser.add_argument("--hub", type=Path, help="Existing Hugging Face hub folder to copy from")
    args = parser.parse_args()
    spec = read_json(SPEC)
    folder = ROOT / "models/voice-a" / spec["bundle"]
    for row in spec["files"]:
        target = folder / row["path"]
        if target.is_file() and file_hash(target) == row["sha256"]:
            continue
        local = []
        if args.hub and "repo" in row:
            name = "models--" + row["repo"].replace("/", "--")
            local = [args.hub / name / "snapshots" / row["revision"] / row["source"]]
        elif row["path"].endswith(".wav") and args.reference:
            local = [args.reference]
        fetch(row, target, local)
        print("ready", row["path"], flush=True)
    text = folder / "reference/reference.txt"
    text.write_text(spec["reference_transcript"] + "\n")
    base = read_json(ROOT / "config/profiles/local14.json")
    model_root = Path(base["model_path"])
    assets = [a for a in base["assets"] if Path(a["path"]).is_relative_to(model_root)]
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix != ".partial" and p.name != ".DS_Store"):
        assets.append({"path": str(path), "sha256": file_hash(path), "bytes": path.stat().st_size})
    python = str(ROOT / "workers/voice/.venv/bin/python")
    profile = {
        **base,
        "name": "local-qwen3-14b-voice-a",
        "speech_backend": "qwen3_tts_reference",
        "audio_repo": spec["tts_repo"],
        "audio_revision": spec["tts_revision"],
        "aligner_repo": spec["aligner_repo"],
        "aligner_revision": spec["aligner_revision"],
        "audio_path": str(folder),
        "audio_python": python,
        "audio_runtime_versions": runtime_versions(python, ["mlx-audio", "mlx", "transformers"]),
        "voice": spec["voice"],
        "speech_speed": 1.0,
        "assets": assets,
    }
    verify_profile(profile)
    write_json(DEFAULT_PROFILE, profile)
    print(json.dumps({"profile": str(DEFAULT_PROFILE), "assets": len(assets)}))


if __name__ == "__main__":
    main()
