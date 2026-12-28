"""Versioned, atomic local state for restartable worker runs."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATE_VERSION = 1


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def atomic_write_json(path: Path, value: Any) -> None:
    """Write JSON atomically so an interrupted write cannot truncate the state file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


class StateError(ValueError):
    """Raised when persisted state is malformed or incompatible."""


class TaskLedger:
    """Tracks task identity, attempts and terminal reports across worker restarts."""

    def __init__(self, state_dir: str | Path):
        self.root = Path(state_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "ledger.json"
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"schema_version": STATE_VERSION, "tasks": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise StateError(f"Cannot read state ledger: {exc}") from exc
        if not isinstance(data, dict) or data.get("schema_version") != STATE_VERSION:
            raise StateError("Unsupported or malformed state ledger schema.")
        if not isinstance(data.get("tasks"), dict):
            raise StateError("State ledger tasks must be an object.")
        for task_id, entry in data["tasks"].items():
            if not isinstance(task_id, str) or not isinstance(entry, dict):
                raise StateError("State ledger contains an invalid task entry.")
            if not isinstance(entry.get("idempotency_key"), str):
                raise StateError("State ledger entry has no valid idempotency_key.")
            if not isinstance(entry.get("task_sha256"), str) or len(entry["task_sha256"]) != 64:
                raise StateError("State ledger entry has no valid task digest.")
            if not isinstance(entry.get("attempts"), int) or entry["attempts"] < 0:
                raise StateError("State ledger entry has invalid attempts.")
        return data

    def inspect(self, task_id: str, idempotency_key: str, task_sha256: str) -> tuple[str, dict[str, Any] | None]:
        entry = self.data["tasks"].get(task_id)
        if entry is None:
            return "new", None
        if entry["idempotency_key"] != idempotency_key or entry["task_sha256"] != task_sha256:
            return "conflict", entry
        if entry.get("status") == "completed":
            return "completed", entry
        return "retry", entry

    def begin(self, task_id: str, idempotency_key: str, task_sha256: str, run_id: str) -> int:
        now = utc_now()
        entry = self.data["tasks"].get(task_id)
        attempts = (entry["attempts"] if entry else 0) + 1
        self.data["tasks"][task_id] = {
            "idempotency_key": idempotency_key,
            "task_sha256": task_sha256,
            "status": "processing",
            "attempts": attempts,
            "first_seen_at": entry.get("first_seen_at", now) if entry else now,
            "updated_at": now,
            "last_run_id": run_id,
            "report_path": None,
        }
        self.save()
        return attempts

    def finish(self, task_id: str, status: str, report_path: str, run_id: str) -> None:
        entry = self.data["tasks"][task_id]
        entry.update({
            "status": status,
            "updated_at": utc_now(),
            "last_run_id": run_id,
            "report_path": report_path,
        })
        self.save()

    def save(self) -> None:
        atomic_write_json(self.path, self.data)


def ensure_project_memory(state_dir: str | Path) -> Path:
    """Create the versioned project-memory skeleton without inventing user facts."""
    path = Path(state_dir) / "project_memory.json"
    if not path.exists():
        atomic_write_json(path, {
            "schema_version": STATE_VERSION,
            "updated_at": utc_now(),
            "facts": [],
            "hypotheses": [],
            "decisions": [],
            "open_questions": [],
            "sources": [],
        })
    else:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise StateError(f"Cannot read project memory: {exc}") from exc
        if not isinstance(value, dict) or value.get("schema_version") != STATE_VERSION:
            raise StateError("Unsupported or malformed project memory schema.")
    return path
