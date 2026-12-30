import fcntl
import json
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from .config import Config
from .errors import ReelError
from .io import canonical, digest, file_hash, safe_path, write_json

STAGES = ("ingest", "context", "lesson", "storyboard", "validate", "speech", "timing", "compile", "preview", "final_render", "assemble", "qc", "review_bundle")
PROCESS_CLOCK_SESSION = "process:" + uuid.uuid4().hex


def clock_session_id():
    """Identify a monotonic clock across processes, or conservatively scope it."""
    try:
        if sys.platform == "darwin":
            result = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.bootsessionuuid"], capture_output=True, text=True, timeout=2, check=True)
            return "boot:" + str(uuid.UUID(result.stdout.strip()))
        return "boot:" + str(uuid.UUID(Path("/proc/sys/kernel/random/boot_id").read_text().strip()))
    except (OSError, ValueError, subprocess.SubprocessError):
        return PROCESS_CLOCK_SESSION


class Store:
    def __init__(self, root: Path):
        self.clock_session = clock_session_id()
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root / "jobs.sqlite3", timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY);
        INSERT OR IGNORE INTO schema_migrations VALUES(1);
        CREATE TABLE IF NOT EXISTS jobs(
          id TEXT PRIMARY KEY, mode TEXT NOT NULL, status TEXT NOT NULL, reason TEXT,
          config TEXT NOT NULL, created REAL NOT NULL, active_ms REAL NOT NULL DEFAULT 0,
          model_calls INTEGER NOT NULL DEFAULT 0, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS stage_attempts(
          job_id TEXT NOT NULL REFERENCES jobs(id), stage TEXT NOT NULL, attempt INTEGER NOT NULL,
          status TEXT NOT NULL, cache_key TEXT NOT NULL, started REAL NOT NULL, elapsed_ms REAL,
          error TEXT, PRIMARY KEY(job_id,stage,attempt));
        CREATE TABLE IF NOT EXISTS artifacts(
          id TEXT PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id), stage TEXT NOT NULL,
          attempt INTEGER NOT NULL, path TEXT NOT NULL UNIQUE, sha256 TEXT NOT NULL,
          size_bytes INTEGER NOT NULL, parents TEXT NOT NULL, valid INTEGER NOT NULL DEFAULT 1,
          FOREIGN KEY(job_id,stage,attempt) REFERENCES stage_attempts(job_id,stage,attempt));
        CREATE TABLE IF NOT EXISTS events(
          id INTEGER PRIMARY KEY, job_id TEXT REFERENCES jobs(id), created REAL, kind TEXT, detail TEXT);
        CREATE TABLE IF NOT EXISTS reviews(
          id TEXT PRIMARY KEY, job_id TEXT REFERENCES jobs(id), target_hash TEXT NOT NULL, record TEXT NOT NULL, valid INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS publications(
          id TEXT PRIMARY KEY, job_id TEXT REFERENCES jobs(id), record TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS creator_overrides(
          job_id TEXT NOT NULL REFERENCES jobs(id), revision INTEGER NOT NULL,
          stage TEXT NOT NULL, record TEXT NOT NULL, sha256 TEXT NOT NULL,
          PRIMARY KEY(job_id,revision));
        INSERT OR IGNORE INTO schema_migrations VALUES(2);
        """)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            columns = {r[1] for r in self.db.execute("PRAGMA table_info(stage_attempts)")}
            for column, kind in [("started_monotonic", "REAL"), ("clock_session", "TEXT")]:
                if column not in columns:
                    self.db.execute(f"ALTER TABLE stage_attempts ADD COLUMN {column} {kind}")
            self.db.execute("INSERT OR IGNORE INTO schema_migrations VALUES(3)")

    @contextmanager
    def lock(self):
        path = safe_path(self.root, ".coordinator.lock")
        with path.open("a") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ReelError("coordinator_busy", "Another coordinator owns this state directory", 3) from exc
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)

    def event(self, job_id, kind, detail):
        self.db.execute("INSERT INTO events(job_id,created,kind,detail) VALUES(?,?,?,?)", (job_id, time.time(), kind, json.dumps(detail)))

    def create(self, mode: str, config: Config, payload: dict):
        job_id = uuid.uuid4().hex
        with self.db:
            self.db.execute("INSERT INTO jobs(id,mode,status,config,created,payload) VALUES(?,?,?,?,?,?)", (job_id, mode, "queued", canonical(config).decode(), time.time(), canonical(payload).decode()))
            self.event(job_id, "created", {"mode": mode})
        return job_id

    def job(self, job_id):
        row = self.db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if row is None:
            raise ReelError("job_missing", "Unknown job ID", 2)
        result = dict(row)
        result["config"] = json.loads(result["config"])
        result["payload"] = json.loads(result["payload"])
        return result

    def set_status(self, job_id, status, reason=None):
        if status not in {"queued", "running", "paused", "blocked", "failed", "cancelled", "ready_for_review", "approved", "published"}:
            raise ValueError("Unknown job status")
        if status in {"approved", "published"}:
            raise ReelError("review_required", "This operation requires exact human approval/publication evidence", 3)
        if status == "ready_for_review":
            completed = {r[0] for r in self.db.execute("SELECT stage FROM stage_attempts WHERE job_id=? AND status='succeeded'", (job_id,))}
            if not set(STAGES) <= completed:
                raise ReelError("incomplete_pipeline", "Required video stages have not all succeeded", 3)
        with self.db:
            self.db.execute("UPDATE jobs SET status=?,reason=? WHERE id=?", (status, reason, job_id))
            self.event(job_id, "status", {"status": status, "reason": reason})

    def list_jobs(self):
        return [dict(r) for r in self.db.execute("SELECT id,mode,status,reason,created,model_calls,active_ms FROM jobs ORDER BY rowid DESC")]

    def overrides(self, job_id):
        return [{**dict(row), "record": json.loads(row["record"])} for row in self.db.execute("SELECT * FROM creator_overrides WHERE job_id=? ORDER BY revision", (job_id,))]

    def latest_override(self, job_id, stage):
        rows = [row for row in self.overrides(job_id) if row["stage"] == stage]
        return rows[-1] if rows else None

    def inspect(self, job_id):
        return {"job": self.job(job_id), "stages": [dict(r) for r in self.db.execute("SELECT * FROM stage_attempts WHERE job_id=? ORDER BY rowid", (job_id,))], "artifacts": [dict(r) for r in self.db.execute("SELECT * FROM artifacts WHERE job_id=?", (job_id,))]}

    def reserve_call(self, job_id):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            job = self.job(job_id)
            if job["model_calls"] >= job["config"]["model_calls_per_reel"]:
                raise ReelError("model_call_budget", "Model-call budget exhausted", 5)
            self.db.execute("UPDATE jobs SET model_calls=model_calls+1 WHERE id=?", (job_id,))

    def begin(self, job_id, stage, key):
        if stage not in STAGES:
            raise ReelError("unknown_stage", "Unknown stage")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            job = self.job(job_id)
            if job["status"] in {"approved", "published", "cancelled"}:
                raise ReelError("immutable_job", "Approved/published/cancelled jobs are preserved; create a new generation", 3)
            if job["active_ms"] >= job["config"]["reel_wall_s"] * 1000:
                raise ReelError("reel_deadline", "Reel active-time budget exhausted", 5)
            last = self.db.execute("SELECT COALESCE(MAX(attempt),0) FROM stage_attempts WHERE job_id=? AND stage=?", (job_id, stage)).fetchone()[0]
            if last >= job["config"]["stage_attempts"]:
                raise ReelError("stage_attempt_budget", f"Attempt budget exhausted at {stage}", 5)
            attempt = last + 1
            self.db.execute("INSERT INTO stage_attempts(job_id,stage,attempt,status,cache_key,started,started_monotonic,clock_session) VALUES(?,?,?,?,?,?,?,?)", (job_id, stage, attempt, "running", key, time.time(), time.monotonic(), self.clock_session))
            self.db.execute("UPDATE jobs SET status='running',reason=NULL WHERE id=?", (job_id,))
        return attempt

    def finish(self, job_id, stage, attempt, status, error=None):
        with self.db:
            row = self.db.execute("SELECT * FROM stage_attempts WHERE job_id=? AND stage=? AND attempt=?", (job_id, stage, attempt)).fetchone()
            if row["status"] != "running":
                raise ReelError("stage_state", "Only a running attempt may finish")
            now = time.monotonic()
            if row["clock_session"] == self.clock_session and row["started_monotonic"] is not None and now >= row["started_monotonic"]:
                elapsed = (now - row["started_monotonic"]) * 1000
            else:
                job = self.job(job_id)
                elapsed = max(0, job["config"]["reel_wall_s"] * 1000 - job["active_ms"])
                self.event(job_id, "elapsed_unavailable_charge", {"stage": stage, "attempt": attempt, "charged_ms": elapsed, "reason": "No matching monotonic clock epoch; conservatively consume remaining budget, never reset history"})
            self.db.execute("UPDATE stage_attempts SET status=?,elapsed_ms=?,error=? WHERE job_id=? AND stage=? AND attempt=?", (status, elapsed, error, job_id, stage, attempt))
            self.db.execute("UPDATE jobs SET active_ms=active_ms+? WHERE id=?", (elapsed, job_id))

    def save(self, job_id, stage, attempt, value, parents):
        data = canonical(value) + b"\n"
        quota = self.job(job_id)["config"]["work_quota_bytes"]
        used = sum(p.stat().st_size for p in (self.root / job_id).rglob("*") if p.is_file()) if (self.root / job_id).exists() else 0
        if used + len(data) > quota:
            raise ReelError("disk_quota", "Reel artifact quota exceeded", 5)
        relative = f"{job_id}/{stage}/{attempt}/{digest(value)}.json"
        path = safe_path(self.root, relative)
        write_json(path, value)
        record = {"id": uuid.uuid4().hex, "job_id": job_id, "stage": stage, "attempt": attempt, "path": relative, "sha256": file_hash(path), "size_bytes": path.stat().st_size, "parents": json.dumps(parents)}
        with self.db:
            self.db.execute("INSERT INTO artifacts(id,job_id,stage,attempt,path,sha256,size_bytes,parents) VALUES(:id,:job_id,:stage,:attempt,:path,:sha256,:size_bytes,:parents)", record)
        return record

    def cached(self, job_id, stage, key):
        row = self.db.execute("SELECT a.* FROM artifacts a JOIN stage_attempts s USING(job_id,stage,attempt) WHERE a.job_id=? AND a.stage=? AND a.valid=1 AND s.status='succeeded' AND s.cache_key=? ORDER BY a.attempt DESC LIMIT 1", (job_id, stage, key)).fetchone()
        if row and self.verify(dict(row)):
            return dict(row)
        return None

    def verify(self, artifact):
        try:
            path = safe_path(self.root, artifact["path"])
            return path.is_file() and file_hash(path) == artifact["sha256"]
        except (OSError, ReelError):
            return False

    def invalidate(self, job_id, stage):
        later = STAGES[STAGES.index(stage):]
        placeholders = ",".join("?" for _ in later)
        with self.db:
            self.db.execute(f"UPDATE artifacts SET valid=0 WHERE job_id=? AND stage IN ({placeholders})", (job_id, *later))
            self.db.execute(f"UPDATE stage_attempts SET status='invalidated' WHERE job_id=? AND stage IN ({placeholders}) AND status='succeeded'", (job_id, *later))
            self.db.execute("UPDATE reviews SET valid=0 WHERE job_id=?", (job_id,))
            self.db.execute("UPDATE jobs SET status='blocked',reason='artifacts_invalidated' WHERE id=?", (job_id,))
            self.event(job_id, "invalidated", {"stage": stage})

    def reconcile(self, job_id):
        changes = []
        running = self.db.execute("SELECT stage,attempt FROM stage_attempts WHERE job_id=? AND status='running'", (job_id,)).fetchall()
        for row in running:
            self.finish(job_id, row["stage"], row["attempt"], "failed", "interrupted")
            changes.append({"interrupted": row["stage"]})
        artifacts = [dict(r) for r in self.db.execute("SELECT * FROM artifacts WHERE job_id=?", (job_id,))]
        for artifact in artifacts:
            if artifact["valid"] and not self.verify(artifact):
                self.invalidate(job_id, artifact["stage"])
                changes.append({"invalid": artifact["path"]})
        known = {a["path"] for a in artifacts}
        for path in (self.root / job_id).rglob("*.json"):
            relative = path.relative_to(self.root).as_posix()
            if relative not in known:
                changes.append({"orphan": relative})
        if changes:
            with self.db:
                self.event(job_id, "reconcile", changes)
        return changes
