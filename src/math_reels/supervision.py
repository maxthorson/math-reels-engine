"""Conservative observed limits for one local job, including worker descendants."""

import os
import shutil
import subprocess
import time
from pathlib import Path

from .errors import ReelError


def group_rss_bytes(pid):
    # RSS is a conservative observable, not exclusive physical/Metal footprint.
    result = subprocess.run(["/bin/ps", "-axo", "pid=,ppid=,rss="], capture_output=True, text=True, timeout=3, check=True)
    rows = [tuple(map(int, line.split())) for line in result.stdout.splitlines() if line.strip()]
    descendants = {pid}
    while True:
        extended = descendants | {child for child, parent, _ in rows if parent in descendants}
        if extended == descendants:
            break
        descendants = extended
    return sum(rss * 1024 for child, _, rss in rows if child in descendants)


class JobGuard:
    def __init__(self, root: Path, config, already_ms):
        self.root, self.config = root, config
        self.deadline = time.monotonic() + max(0, config.reel_wall_s - already_ms / 1000)
        self.next_disk_check = 0
        self.peak_rss_bytes = 0
        self.cancel_path = root / "cancel.requested"

    def check(self, pid=None):
        if self.cancel_path.exists():
            raise ReelError("cancelled", "Cancellation requested; worker group stopped", 5)
        if time.monotonic() >= self.deadline:
            raise ReelError("reel_deadline", "Reel active-time budget exhausted", 5)
        if pid:
            try:
                observed = group_rss_bytes(pid)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                raise ReelError("memory_observation_unavailable", "Cannot observe active worker memory safely", 5) from exc
            self.peak_rss_bytes = max(self.peak_rss_bytes, observed)
            if observed > self.config.worker_hard_gib * 1024**3:
                raise ReelError("worker_memory", "Observed worker RSS exceeded configured budget", 5)
        now = time.monotonic()
        if now >= self.next_disk_check:
            self.next_disk_check = now + 2
            used = 0
            for directory, _, files in os.walk(self.root, followlinks=False):
                for name in files:
                    path = Path(directory) / name
                    if not path.is_symlink():
                        try:
                            used += path.stat().st_size
                        except FileNotFoundError:
                            continue
            if used > self.config.work_quota_bytes:
                raise ReelError("disk_quota", "Job working directory exceeded its quota", 5)
            if shutil.disk_usage(self.root).free < self.config.min_free_bytes:
                raise ReelError("disk_space", "Free space fell below the configured reserve", 5)

