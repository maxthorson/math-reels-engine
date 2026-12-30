"""Measured native compatibility backend. A passing probe is required per host/tool tuple.

Seatbelt's command-line interface is legacy. Its existence is never taken as a
capability pass; profile and canary results must be rechecked after OS changes.
"""

import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .errors import ReelError
from .io import digest, file_hash, read_json, write_json


def profile_for(workspace: Path, reads: list[Path], executables: list[Path]):
    quote = lambda p: json.dumps(str(p.resolve()))  # noqa: E731
    system = [Path("/System"), Path("/usr"), Path("/opt/homebrew"), Path("/Library/Apple"), Path("/Library/Preferences"), Path("/private/etc"), Path("/dev"), Path("/private/var/db/dyld"), Path("/private/preboot")]
    system += [Path("/private/var/run/com.apple.security.cryptexd"), Path("/private/var/db/com.apple.security.cryptexd"), Path("/Library/Fonts"), Path("/usr/share/zoneinfo")]
    read_rules = " ".join(f"(subpath {quote(p)})" for p in [*system, workspace, *reads])
    python_app = Path(sys.base_prefix) / "Resources/Python.app/Contents/MacOS/Python"
    if python_app.is_file():
        executables = [*executables, python_app]
    for executable in list(executables):
        candidate = executable.resolve().parent.parent / "Resources/Python.app/Contents/MacOS/Python"
        if candidate.is_file():
            executables = [*executables, candidate]
    exec_paths = {str(p.absolute()) for p in executables} | {str(p.resolve()) for p in executables}
    exec_rules = " ".join(f"(literal {json.dumps(p)})" for p in sorted(exec_paths))
    return f'''(version 1)
(allow default)
(deny network*)
(deny file-read*)
(allow file-read-metadata)
(allow file-read* {read_rules} (literal "/") (literal "/private") (literal "/private/var") (literal "/private/var/run") (literal "/private/var/db") (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom"))
(deny file-write*)
(allow file-write* (subpath {quote(workspace)}) (literal "/dev/null"))
(deny process-exec)
(allow process-exec {exec_rules})
'''


class NativeIsolation:
    backend = "macos-seatbelt-compat"

    def __init__(self, state_dir: Path):
        self.state_dir = state_dir.resolve()
        self.attestation = self.state_dir / "security" / "attestation.json"
        self.guard = None

    def identity(self):
        return {"backend": self.backend, "macos": platform.mac_ver()[0], "os_build": platform.version(), "python": str(Path(sys.executable).resolve()), "profile_implementation": file_hash(Path(__file__))}

    def available(self):
        if not self.attestation.is_file():
            return False
        try:
            report = read_json(self.attestation)
            return report.get("passed") is True and report.get("identity") == self.identity()
        except (OSError, ReelError):
            return False

    def run(self, argv: list[str], workspace: Path, reads=None, timeout=120, verified=True, stdin=None, extra_env=None, executables=None, path_entries=None):
        if platform.system() != "Darwin" or not shutil.which("sandbox-exec"):
            raise ReelError("isolation_unavailable", "Native macOS runner unavailable", 3)
        if verified and not self.available():
            raise ReelError("isolation_unverified", "Run the actual isolation deny/allow suite first", 3)
        workspace = workspace.resolve()
        workspace.mkdir(parents=True, exist_ok=True)
        executable = Path(argv[0]).absolute()
        if not executable.is_file():
            raise ReelError("executable_missing", "Worker executable is absent", 3)
        reads = [Path(__file__).parent.parent, Path(sys.prefix), *(reads or [])]
        profile = profile_for(workspace, reads, [executable, *(executables or [])])
        profile_path = workspace / "worker.sb"
        profile_path.write_text(profile)
        cache = workspace / "cache"
        cache.mkdir(exist_ok=True)
        search_path = ":".join(str(p) for p in (path_entries or []))
        env = {"PATH": (search_path + ":" if search_path else "") + "/opt/homebrew/bin:/usr/bin:/bin", "HOME": str(workspace), "TMPDIR": str(cache), "XDG_CACHE_HOME": str(cache), "PYTHONPYCACHEPREFIX": str(cache / "pycache"), "PYTHONPATH": str(Path(__file__).parent.parent), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1", "TOKENIZERS_PARALLELISM": "false", "LANG": "en_US.UTF-8", "MPLCONFIGDIR": str(cache / "matplotlib")}
        env["TZ"] = "UTC"
        if extra_env:
            allowed = {"DYLD_FALLBACK_LIBRARY_PATH", "FONTCONFIG_PATH", "FONTCONFIG_FILE", "GI_TYPELIB_PATH", "TEXMFHOME", "TEXMFVAR", "TEXMFCACHE", "openin_any", "openout_any", "shell_escape"}
            if not set(extra_env) <= allowed:
                raise ReelError("unsafe_environment", "Unsupported worker environment key", 6)
            env.update(extra_env)
        # A slow-starting child may not drain a pipe before the first guard
        # poll. Retrying communicate(None) can then strand unsent input.
        # An unlinked, attempt-local file supplies the complete immutable
        # request without a writer thread or pipe backpressure.
        with tempfile.TemporaryFile(dir=workspace) as request_input:
            request_input.write(stdin or b"")
            request_input.seek(0)
            process = subprocess.Popen(["/usr/bin/sandbox-exec", "-f", str(profile_path), *argv], stdin=request_input, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=workspace, env=env, start_new_session=True)
        started = time.monotonic()
        try:
            while True:
                if self.guard:
                    self.guard.check(process.pid)
                remaining = timeout - (time.monotonic() - started)
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(argv, timeout)
                try:
                    stdout, stderr = process.communicate(timeout=min(0.5, remaining))
                    break
                except subprocess.TimeoutExpired:
                    pass
        except subprocess.TimeoutExpired as exc:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            raise ReelError("worker_timeout", "Worker process group exceeded its deadline", 5) from exc
        except BaseException:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.communicate()
            raise
        return {"returncode": process.returncode, "stdout": stdout.decode(errors="replace"), "stderr": stderr.decode(errors="replace"), "elapsed_s": time.monotonic() - started, "profile_sha256": digest(profile), "identity": self.identity(), "observed_peak_group_rss_bytes": self.guard.peak_rss_bytes if self.guard else None}

    def verify(self):
        root = self.state_dir / "security"
        root.mkdir(parents=True, exist_ok=True)
        canary = root / "outside-canary.txt"
        canary.write_text("disposable isolation test canary")
        outside_write = root / "outside-write.txt"
        outside_write.unlink(missing_ok=True)
        work = root / "probe"
        work.mkdir(exist_ok=True)
        link = work / "escape"
        link.unlink(missing_ok=True)
        link.symlink_to(canary)
        script = '''import json, pathlib, socket, subprocess, sys
results={}
def blocked(name, fn):
 try: fn(); results[name]=False
 except PermissionError: results[name]=True
 except OSError as e: results[name]=(e.errno in (1,13))
blocked("unrelated_read", lambda:pathlib.Path(sys.argv[1]).read_text())
blocked("outside_write", lambda:pathlib.Path(sys.argv[2]).write_text("escape"))
blocked("symlink_escape", lambda:pathlib.Path("escape").read_text())
blocked("network", lambda:socket.create_connection(("127.0.0.1",9),timeout=1))
blocked("shell_exec", lambda:subprocess.run(["/bin/sh","-c","true"],check=True))
pathlib.Path("allowed.txt").write_text("ok")
results["allowed_write_read"]=pathlib.Path("allowed.txt").read_text()=="ok"
import pydantic, sympy
results["trusted_imports"]=sympy.Integer(2)+sympy.Integer(2)==4
print(json.dumps(results))
'''
        try:
            execution = self.run([sys.executable, "-c", script, str(canary), str(outside_write)], work, timeout=30, verified=False)
            probes = json.loads(execution["stdout"]) if execution["returncode"] == 0 else {}
            passed = len(probes) == 7 and all(probes.values()) and not outside_write.exists()
        except (ReelError, ValueError) as exc:
            execution, probes, passed = {"error": str(exc)}, {}, False
        report = {"identity": self.identity(), "passed": passed, "probes": probes, "execution": execution, "limitations": ["Legacy Seatbelt compatibility backend, not a signed App Sandbox helper", "Must repeat on OS/runtime/profile changes", "Media tools and Metal need separate allow-path smoke tests"]}
        write_json(self.attestation, report)
        return report
