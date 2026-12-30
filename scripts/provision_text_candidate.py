"""Explicit online provisioning of one pinned, optional text challenger."""

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "mlx-community/Qwen3-30B-A3B-Instruct-2507-4bit"
REVISION = "e9675aa3ca5f900ccef55267914466d55ab325fa"


def sha(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def main():
    from huggingface_hub import HfApi, snapshot_download

    api = HfApi(token=False)
    info = api.model_info(REPO, revision=REVISION, files_metadata=True)
    assert info.sha == REVISION
    selected = [
        f
        for f in info.siblings
        if "/" not in f.rfilename
        and (
            f.rfilename.endswith((".safetensors", ".json", ".txt", ".jinja"))
            or f.rfilename in {"README.md", "LICENSE"}
        )
    ]
    required = sum(f.size or 0 for f in selected)
    if not required or shutil.disk_usage(ROOT).free < required + 30 * 1024**3:
        raise ValueError("Insufficient space for the pinned candidate and reserve")
    print(f"Provisioning pinned optional candidate: {required} bytes", flush=True)
    folder = Path(
        snapshot_download(
            REPO,
            revision=REVISION,
            cache_dir=ROOT / "models/hub",
            allow_patterns=[f.rfilename for f in selected],
            token=False,
            max_workers=2,
        )
    )
    assets = []
    for item in selected:
        path = folder / item.rfilename
        actual = sha(path)
        expected = item.lfs.sha256 if item.lfs else None
        if path.stat().st_size != item.size or (expected and actual != expected):
            raise ValueError(f"Pinned candidate file mismatch: {item.rfilename}")
        assets.append({"path": str(path), "sha256": actual, "bytes": path.stat().st_size})
    config = json.loads((folder / "config.json").read_text())
    if config.get("model_type") != "qwen3_moe":
        raise ValueError("Unexpected model architecture")
    profile = json.loads((ROOT / "config/profiles/local14.json").read_text())
    text_path = profile["model_path"]
    profile["assets"] = [a for a in profile["assets"] if not a["path"].startswith(text_path + "/")]
    profile.update(
        name="local-qwen3-30b-a3b-instruct-2507-challenger",
        status="candidate_not_selected",
        model_repo=REPO,
        model_revision=REVISION,
        model_path=str(folder),
    )
    profile["assets"].extend(a for a in assets if Path(a["path"]).suffix != ".md")
    target = ROOT / "config/profiles/local30-instruct.json"
    history = ROOT / "evaluation/runs/model-candidates"
    history.mkdir(parents=True, exist_ok=True)
    if target.exists():
        previous = json.loads(target.read_text())
        if previous.get("model_repo") != REPO or previous.get("model_revision") != REVISION:
            raise ValueError("Existing candidate profile has a different identity; preserve it")
        backup = history / "qwen30-instruct-profile-before-template.json"
        if not backup.exists():
            shutil.copyfile(target, backup)
    temporary = target.with_suffix(".partial.json")
    temporary.write_text(json.dumps(profile, indent=2) + "\n")
    temporary.replace(target)
    report = ROOT / "evaluation/runs/model-candidates/qwen30-instruct-provisioned.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    if report.exists():
        backup = history / "qwen30-instruct-provisioned-before-template.json"
        if not backup.exists():
            shutil.copyfile(report, backup)
    report.write_text(
        json.dumps(
            {
                "repo": REPO,
                "revision": REVISION,
                "download_bytes": required,
                "files": assets,
                "profile": str(target),
                "host_qualified": False,
                "default_profile_changed": False,
            },
            indent=2,
        )
        + "\n"
    )
    print("Pinned candidate files verified; default unchanged; native test still required.", flush=True)


if __name__ == "__main__":
    main()
