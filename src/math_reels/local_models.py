import json
import os
import subprocess
import time
from pathlib import Path

from .errors import ReelError
from .io import canonical, file_hash, parse_json, read_json, write_json
from .isolation import NativeIsolation

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "config/profiles/local14-voice-a.json"
SPEECH_WORKERS = {"kokoro": "audio", "qwen3_tts_reference": "voice"}
SPEECH_TAKES = 3


def speech_worker(profile):
    """Profiles written before the backend field existed are Kokoro profiles."""
    backend = profile.get("speech_backend", "kokoro")
    if backend not in SPEECH_WORKERS:
        raise ReelError("invalid_profile", "Unknown local speech backend", 6)
    return SPEECH_WORKERS[backend]


def speech_alignment(profile):
    from .word_alignment import METHOD

    return METHOD if speech_worker(profile) == "voice" else "kokoro_predicted_phoneme_durations"


def decoding_schema(schema):
    """Remove non-validation annotations; tagged union branches remain disjoint."""
    if isinstance(schema, list):
        return [decoding_schema(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    result = {}
    for key, value in schema.items():
        if key in {"title", "description", "default", "discriminator"}:
            continue
        if key in {"properties", "$defs", "patternProperties"}:
            result[key] = {name: decoding_schema(child) for name, child in value.items()}
        else:
            result["anyOf" if key == "oneOf" else key] = decoding_schema(value)
    return result


def provision_profile(model_variant="8b"):
    """Inventory already-provisioned assets; deliberately never downloads."""
    cache = Path.home() / ".cache/huggingface/hub/models--mlx-community--Qwen3-8B-4bit/snapshots"
    revision = "545dc4251c05440727734bcd94334791f6ab0192"
    model = cache / revision
    repo = "mlx-community/Qwen3-8B-4bit"
    if model_variant == "14b":
        location = read_json(ROOT / "config/profiles/qwen14-location.json")
        model, revision, repo = Path(location["path"]), location["revision"], location["repo"]
    if not list(model.glob("*.safetensors")):
        raise ReelError("model_missing", "The selected Qwen3-8B local snapshot is incomplete", 3)
    voice_revision = "a71e4d38b236d968966a2002c4c895dbd12b1c3c"
    audio = ROOT / "models/kokoro" / voice_revision
    if not (audio / "voices/af_heart.safetensors").is_file():
        raise ReelError("voice_missing", "Provision the selected local safetensors voice", 3)
    assets = []
    for folder in [model, audio]:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix in {".json", ".safetensors", ".txt", ".jinja"}:
                assets.append({"path": str(path), "sha256": file_hash(path), "bytes": path.stat().st_size})
    profile = {"name": "local-qwen3-kokoro", "status": "candidate", "model_repo": "mlx-community/Qwen3-8B-4bit", "model_revision": revision, "model_path": str(model), "text_python": "/opt/homebrew/opt/mlx-lm/libexec/bin/python", "text_runtime_versions": {"mlx-lm": "0.31.3", "mlx": "0.31.2"}, "audio_repo": "mlx-community/Kokoro-82M-bf16", "audio_revision": voice_revision, "audio_path": str(audio), "audio_python": str(ROOT / "workers/audio/.venv/bin/python"), "audio_runtime_versions": {"mlx-audio": "0.6.3", "mlx": "0.32.4"}, "voice": "af_heart", "speech_speed":0.82, "assets": assets, "seed": 42, "temperature": 0.4, "network": "deny"}
    profile["text_python"] = str(ROOT / "workers/text/.venv/bin/python")
    profile["text_runtime_versions"] = runtime_versions(profile["text_python"], ["mlx-lm", "mlx", "llguidance"])
    profile.update(model_repo=repo, model_revision=revision, model_path=str(model), name=f"local-qwen3-{model_variant}-kokoro")
    write_json(ROOT / "config/profiles" / ("local14.json" if model_variant == "14b" else "local.json"), profile)
    return profile


def load_profile(path=None, verify=True):
    profile = read_json(Path(path) if path else DEFAULT_PROFILE)
    return verify_profile(profile, verify)


def verify_profile(profile, verify=True):
    if profile.get("network") != "deny" or not profile.get("model_revision") or not profile.get("audio_revision"):
        raise ReelError("invalid_profile", "Only pinned offline local profiles are allowed", 6)
    if not 0.75 <= float(profile.get("speech_speed",0.82)) <= 1.1:
        raise ReelError("invalid_profile", "Speech speed outside the supported local range", 2)
    voice = speech_worker(profile) == "voice"
    if voice and float(profile.get("speech_speed", 0)) != 1.0:
        raise ReelError("invalid_profile", "This voice has no speed control; speech_speed must be 1.0", 2)
    if verify:
        verify_asset_inventory(profile)
        audio_names = ["mlx-audio", "mlx", *(["transformers"] if voice else [])]
        for runtime, names in [("text", ["mlx-lm", "mlx", "llguidance"]), ("audio", audio_names)]:
            actual = runtime_versions(profile[f"{runtime}_python"], names)
            if actual != profile[f"{runtime}_runtime_versions"]:
                raise ReelError("runtime_mismatch", f"The pinned {runtime} runtime changed; re-provision and revalidate it", 3)
        for asset in profile["assets"]:
            path = Path(asset["path"])
            if not path.is_file() or file_hash(path) != asset["sha256"]:
                raise ReelError("asset_mismatch", f"Pinned asset missing or changed: {path.name}", 3)
    return profile


def verify_asset_inventory(profile):
    """Runtime data filenames as well as their contents must be pinned."""
    expected = {Path(os.path.abspath(a["path"])) for a in profile["assets"]}
    runtime_suffixes = {".json", ".safetensors", ".txt", ".jinja", ".model", ".tiktoken", ".wav"}
    unsafe_suffixes = {".bin", ".pt", ".pth", ".pkl", ".pickle"}
    for key in ["model_path", "audio_path"]:
        root = Path(os.path.abspath(profile[key]))
        if not root.is_dir():
            raise ReelError("asset_missing", "A pinned local model directory is missing", 3)
        actual = set()
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix in unsafe_suffixes:
                raise ReelError("unsafe_model_asset", f"Unsupported serialized model file: {path.name}", 6)
            if path.suffix in runtime_suffixes:
                actual.add(path)
        unexpected = actual - expected
        if unexpected:
            names = ", ".join(sorted(p.name for p in unexpected)[:5])
            raise ReelError("untracked_model_assets", f"Runtime model files are absent from the pinned manifest: {names}", 3)


def llm_request(profile, messages, work: Path, isolation: NativeIsolation, temperature=None, schema=None):
    work.mkdir(parents=True, exist_ok=True)
    request = {"model_path": profile["model_path"], "messages": messages, "seed": profile["seed"], "temperature": profile["temperature"] if temperature is None else temperature, "max_tokens": 2048}
    if schema:
        # Grammar property order influences generation. Preserve teaching order
        # inside a string so canonical request serialization cannot sort it away.
        request["schema"] = json.dumps(decoding_schema(schema), separators=(",", ":"))
    write_json(work / "request.json", request)
    model = Path(profile["model_path"])
    reads = [ROOT / "workers/text", model, *{f.resolve().parent for f in model.iterdir() if f.is_file()}]
    result = isolation.run([profile["text_python"], str(ROOT / "workers/text/generate.py")], work, reads=reads, timeout=180, stdin=canonical(request))
    write_json(work / "execution.json", result)
    if result["returncode"]:
        raise ReelError("local_inference_failed", result["stderr"][-1600:], 7)
    response = parse_json(result["stdout"])
    write_json(work / "response.json", response)
    if response["stats"]["finish_reason"] == "length":
        raise ReelError("model_truncated", "Local response exhausted its token budget", 4)
    try:
        parsed = parse_json(response["text"])
    except ReelError as exc:
        raise ReelError("invalid_model_json", f"{exc}. Return JSON without comments/unquoted keys. Raw output: {response['text'][:2500]}", 4) from exc
    return parsed, response["stats"]


def runtime_versions(python, names):
    code = "import importlib.metadata as m,json;print(json.dumps({x:m.version(x) for x in " + repr(names) + "}))"
    result = subprocess.run([python, "-c", code], capture_output=True, text=True, timeout=30, check=True)
    return json.loads(result.stdout)


def speech_request(profile, segments, work: Path, isolation: NativeIsolation, reserve=None):
    if speech_worker(profile) == "voice":
        return _reference_voice_request(profile, segments, work, isolation, reserve)
    work.mkdir(parents=True, exist_ok=True)
    request = {"model_path": profile["audio_path"], "segments": segments, "speed": profile.get("speech_speed",0.82)}
    write_json(work / "request.json", request)
    started = time.monotonic()
    result = isolation.run([profile["audio_python"], str(ROOT / "workers/audio/synthesize.py")], work, reads=[ROOT / "workers/audio", Path(profile["audio_path"])], timeout=120, stdin=canonical(request))
    write_json(work / "execution.json", result)
    if result["returncode"]:
        raise ReelError("local_speech_failed", result["stderr"][-2000:], 7)
    output = parse_json(result["stdout"])
    output["total_elapsed_s"] = time.monotonic() - started
    write_json(work / "response.json", output)
    return output


def _reference_voice_request(profile, segments, work, isolation, reserve):
    """Fixed seeds in order; a take is used only if every script word was heard."""
    from .word_alignment import METHOD, active_frames, align

    started = time.monotonic()
    rejected = []
    for take in range(SPEECH_TAKES):
        if take and reserve:
            reserve()
        folder = work / f"take-{take + 1}"
        folder.mkdir(parents=True, exist_ok=True)
        seed = profile["seed"] + take
        spoken = [
            {
                "segment_id": s["segment_id"],
                "text": s["text"],
                "output": str((folder / Path(s["output"]).name).resolve()),
            }
            for s in segments
        ]
        request = {"model_path": profile["audio_path"], "voice": profile["voice"], "segments": spoken, "seed": seed, "max_tokens": 1200}
        write_json(folder / "request.json", request)
        result = isolation.run([profile["audio_python"], str(ROOT / "workers/voice/synthesize.py")], folder, reads=[ROOT / "workers/voice", Path(profile["audio_path"])], timeout=180, stdin=canonical(request))
        write_json(folder / "execution.json", result)
        if result["returncode"]:
            raise ReelError("local_speech_failed", result["stderr"][-2000:], 7)
        output = parse_json(result["stdout"])
        try:
            for item, wanted in zip(output["segments"], spoken, strict=True):
                if item["text"] != wanted["text"] or item["output"] != wanted["output"]:
                    raise ReelError("local_speech_failed", "Speech worker changed its request", 7)
                item["words"] = align(item["text"], item["heard"], item["duration_s"], active_frames(item["output"]))
                item["chunks"] = [{"char_start": 0, "char_end": len(item["text"]), "sample_start": 0, "sample_count": item["sample_count"]}]
                item["alignment"] = METHOD
        except ReelError as exc:
            if exc.code not in {"speech_word_check", "speech_alignment_invalid"}:
                raise
            rejected.append({"take": take + 1, "seed": seed, "code": exc.code, "reason": str(exc)})
            write_json(folder / "rejected.json", rejected[-1])
            continue
        output.update(total_elapsed_s=time.monotonic() - started, take=take + 1, rejected_takes=rejected, word_check="passed", speed=1.0)
        write_json(work / "response.json", output)
        return output
    write_json(work / "rejected.json", rejected)
    raise ReelError("speech_word_check", f"No take spoke the exact script in {SPEECH_TAKES} tries. Last: {rejected[-1]['reason']}", 4)
