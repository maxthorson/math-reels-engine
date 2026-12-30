"""Explicit online provisioning, never imported by generation workers."""

import argparse
import hashlib
import json
import shutil
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def metadata(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def download(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".partial")
    h = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=120) as response, temporary.open("wb") as output:
        while chunk := response.read(4 * 1024 * 1024):
            h.update(chunk)
            output.write(chunk)
    temporary.replace(path)
    return {"source": url, "path": str(path), "bytes": path.stat().st_size, "sha256": h.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description="Explicit ONLINE pinned asset provisioning; never used by generate")
    parser.add_argument("--text-model", action="store_true", help="Also provision the pinned approximately 8.3GB Qwen3-14B snapshot; run with the text worker environment")
    args = parser.parse_args()
    records = []
    repo = "mlx-community/Kokoro-82M-bf16"
    revision = "a71e4d38b236d968966a2002c4c895dbd12b1c3c"
    folder = ROOT / "models" / "kokoro" / revision
    for name in ["config.json", "kokoro-v1_0.safetensors", "voices/af_heart.safetensors", "README.md", "VOICES.md"]:
        target = folder / name
        if not target.exists():
            records.append(download(f"https://huggingface.co/{repo}/resolve/{revision}/{name}", target))
        else:
            records.append({"path": str(target), "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "bytes": target.stat().st_size})
    manifest = {"repo": repo, "revision": revision, "voice": "af_heart", "license_card_label": "apache-2.0", "files": records}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "asset-manifest.json").write_text(json.dumps(manifest, indent=2))
    print("Kokoro safetensors and selected voice provisioned", revision, flush=True)

    release = metadata("https://api.github.com/repos/rstudio/tinytex-releases/releases/tags/v2026.10")
    asset = next(a for a in release["assets"] if a["name"] == "TinyTeX-v2026.10.tgz")
    archive = ROOT / ".cache" / "downloads" / asset["name"]
    tex = ROOT / "vendor" / "tinytex"
    if not tex.exists():
        record = download(asset["browser_download_url"], archive)
        expected = asset.get("digest")
        if expected and expected != "sha256:" + record["sha256"]:
            raise ValueError("TinyTeX release digest mismatch")
        extract = ROOT / "vendor" / "tex-staging"
        extract.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive) as tf:
            tf.extractall(extract, filter="data")
        entries = list(extract.iterdir())
        if len(entries) != 1 or not entries[0].is_dir():
            raise ValueError("Unexpected TeX archive layout")
        shutil.move(str(entries[0]), tex)
        extract.rmdir()
        (tex / "provision-manifest.json").write_text(json.dumps({"release": "v2026.10", **record}, indent=2))
    print("Project-local TinyTeX provisioned", tex, flush=True)
    if args.text_model:
        from huggingface_hub import snapshot_download
        repo = "mlx-community/Qwen3-14B-4bit"
        revision = "a4d9b2df59d2c150bef02fcbe0d91046b7ca33a4"
        path = snapshot_download(repo_id=repo, revision=revision, cache_dir=ROOT / "models/hub", allow_patterns=["*.safetensors", "*.json", "*.txt", "README.md"], token=False)
        (ROOT / "config/profiles").mkdir(parents=True, exist_ok=True)
        (ROOT / "config/profiles/qwen14-location.json").write_text(json.dumps({"repo":repo,"revision":revision,"path":path},indent=2))
        print("Pinned text model provisioned", revision, flush=True)


if __name__ == "__main__":
    main()
