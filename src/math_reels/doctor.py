import importlib.metadata
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def _probe(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)
        return p.stdout.strip() if p.returncode == 0 else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def doctor(root: Path):
    packages = {}
    for name in ["pydantic", "sympy", "mlx", "mlx-lm", "manim", "mlx-audio"]:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = "not_installed_in_core_environment"
    probes = {name: _probe(["/usr/sbin/sysctl", "-n", key]) for name, key in {"chip": "machdep.cpu.brand_string", "memory_bytes": "hw.memsize", "cpu_cores": "hw.ncpu"}.items()}
    from .isolation import NativeIsolation
    from .local_models import DEFAULT_PROFILE as profile
    project = Path(__file__).resolve().parents[2]
    return {"architecture": platform.machine(), "python": platform.python_version(), "python_executable": sys.executable, "macos": platform.mac_ver()[0], **probes, "disk_free_bytes": shutil.disk_usage(root).free, "tools": {x: shutil.which(x) or "not_available" for x in ["ffmpeg", "ffprobe", "manim", "latex", "dvisvgm", "swift"]}, "packages": packages, "project_tex_bin": str(project / "vendor/tinytex/bin/universal-darwin"), "capabilities": {"metal": "not_tested", "isolation": "verified_for_current_identity" if NativeIsolation(root / "state").available() else "not_verified", "local_ai": "profile_present_assets_not_hashed_by_doctor" if profile.exists() else "not_provisioned", "media": "implemented_dependencies_present" if packages["manim"] != "not_installed_in_core_environment" else "implemented_dependencies_missing"}, "notes": ["Read-only inventory; Metal inference and profile asset integrity require actual generation evidence", "Worker runtimes are separate from the core package environment", "TeX is project-local and may not appear on the caller PATH"]}


if __name__ == "__main__":
    print(json.dumps(doctor(Path.cwd()), indent=2))
