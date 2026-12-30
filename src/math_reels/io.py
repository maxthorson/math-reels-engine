import hashlib
import json
import os
import tempfile
import unicodedata
from pathlib import Path

from .errors import ReelError

MAX_JSON_BYTES = 1024 * 1024


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ReelError("duplicate_key", f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json(raw: str | bytes):
    if len(raw.encode("utf-8") if isinstance(raw, str) else raw) > MAX_JSON_BYTES:
        raise ReelError("document_too_large", "JSON document exceeds 1 MiB")
    try:
        return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_invalid_constant)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ReelError("invalid_json", str(exc)) from exc


def _invalid_constant(value):
    raise ValueError(f"Nonfinite numeric constant: {value}")


def read_json(path: Path):
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ReelError("document_too_large", "JSON document exceeds 1 MiB")
    return parse_json(path.read_bytes())


def _normalize(value):
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, list):
        return [_normalize(v) for v in value]
    if isinstance(value, dict):
        normalized = {}
        for key, val in value.items():
            nkey = unicodedata.normalize("NFC", key)
            if nkey in normalized:
                raise ReelError("normalized_key_collision", "Unicode-normalized keys collide")
            normalized[nkey] = _normalize(val)
        return normalized
    return value


def canonical(value) -> bytes:
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    return json.dumps(_normalize(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(value) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_path(root: Path, relative: str) -> Path:
    part = Path(relative)
    if part.is_absolute() or ".." in part.parts or not part.parts:
        raise ReelError("unsafe_path", "Only contained relative artifact paths are allowed")
    root = root.resolve()
    current = root
    for component in part.parts:
        current = current / component
        if current.is_symlink():
            raise ReelError("unsafe_path", "Artifact paths cannot traverse symlinks")
    target = current.resolve()
    if not target.is_relative_to(root):
        raise ReelError("unsafe_path", "Artifact path escapes its root")
    return target


def atomic_write(path: Path, content: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def write_json(path: Path, value):
    atomic_write(path, canonical(value) + b"\n")
