"""Small offline task worker with restart-safe task deduplication."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.state import StateError, TaskLedger, atomic_write_json, ensure_project_memory

VERSION = "0.2.0"
PROTOCOL_VERSION = "1"
TASK_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def validate_task(task: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(task, dict):
        return ["Task root must be a JSON object."]
    required = ("protocol_version", "task_id", "idempotency_key", "created_at", "expires_at", "objective", "actions", "limits")
    for key in required:
        if key not in task:
            errors.append(f"Missing required field: {key}")
    if errors:
        return errors
    if task["protocol_version"] != PROTOCOL_VERSION:
        errors.append("Unsupported protocol_version.")
    if not isinstance(task["task_id"], str) or not TASK_ID_RE.fullmatch(task["task_id"]):
        errors.append("task_id has invalid format.")
    if not isinstance(task["idempotency_key"], str) or not task["idempotency_key"] or len(task["idempotency_key"]) > 160:
        errors.append("idempotency_key must be a non-empty string of at most 160 characters.")
    if not isinstance(task["objective"], str) or not task["objective"].strip() or len(task["objective"]) > 4000:
        errors.append("objective must be a non-empty string of at most 4000 characters.")
    if not isinstance(task["actions"], list) or len(task["actions"]) > 10:
        errors.append("actions must be a list of at most 10 entries.")
    if not isinstance(task["limits"], dict):
        errors.append("limits must be an object.")
    else:
        count = task["limits"].get("max_actions")
        size = task["limits"].get("max_output_chars")
        if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= 10:
            errors.append("limits.max_actions must be an integer from 1 to 10.")
        if not isinstance(size, int) or isinstance(size, bool) or not 1 <= size <= 10000:
            errors.append("limits.max_output_chars must be an integer from 1 to 10000.")
        if isinstance(task["actions"], list) and isinstance(count, int) and len(task["actions"]) > count:
            errors.append("Action count exceeds limits.max_actions.")
    for key in ("created_at", "expires_at"):
        if not isinstance(task[key], str) or len(task[key]) > 40:
            errors.append(f"{key} must be a short ISO-8601 string.")
    return errors


def execute_action(action: Any, max_output_chars: int) -> dict[str, Any]:
    if not isinstance(action, dict) or set(action) != {"name", "args"}:
        return {"action": "unknown", "status": "rejected", "error": "Action must contain exactly name and args."}
    name, args = action["name"], action["args"]
    if name != "echo":
        return {"action": str(name)[:80], "status": "rejected", "error": "Action is not allowlisted."}
    if not isinstance(args, dict) or set(args) != {"text"} or not isinstance(args["text"], str):
        return {"action": "echo", "status": "rejected", "error": "echo requires exactly one string argument: text."}
    return {"action": "echo", "status": "ok", "output": args["text"][:max_output_chars]}


def run_task(task: Any, state_dir: str | Path | None = None) -> dict[str, Any]:
    started = utc_now()
    task_bytes = canonical_json(task)
    errors = validate_task(task)
    task_id = task.get("task_id", "invalid") if isinstance(task, dict) else "invalid"
    idem = task.get("idempotency_key", "invalid") if isinstance(task, dict) else "invalid"
    run_id = "run-" + uuid.uuid4().hex[:16]
    results: list[dict[str, Any]] = []
    status = "rejected"
    ledger: TaskLedger | None = None
    report_path = None
    task_sha = hashlib.sha256(task_bytes).hexdigest()

    if not errors and state_dir is not None:
        try:
            ensure_project_memory(state_dir)
            ledger = TaskLedger(state_dir)
            disposition, previous = ledger.inspect(task_id, idem, task_sha)
            if disposition == "conflict":
                errors.append("task_id is already registered with a different payload or idempotency_key; use a new task_id for a new revision.")
            elif disposition == "completed":
                return {
                    "protocol_version": PROTOCOL_VERSION, "task_id": task_id, "run_id": run_id,
                    "idempotency_key": idem, "status": "duplicate_skipped",
                    "started_at": started, "finished_at": utc_now(), "worker_version": VERSION,
                    "task_sha256": task_sha, "results": [], "errors": [],
                    "duplicate_of_run_id": previous.get("last_run_id"),
                    "previous_report_path": previous.get("report_path"),
                }
            else:
                ledger.begin(task_id, idem, task_sha, run_id)
        except StateError as exc:
            errors.append(str(exc))
            ledger = None

    if not errors:
        try:
            now = datetime.now(timezone.utc)
            created = datetime.fromisoformat(task["created_at"].replace("Z", "+00:00"))
            expires = datetime.fromisoformat(task["expires_at"].replace("Z", "+00:00"))
            if created.tzinfo is None or expires.tzinfo is None or expires <= created:
                raise ValueError("timestamps must include timezone and expiry must follow creation")
            if now > expires:
                status = "expired"
                errors.append("Task has expired.")
            else:
                status = "completed"
                for action in task["actions"]:
                    result = execute_action(action, task["limits"]["max_output_chars"])
                    results.append(result)
                    if result["status"] != "ok":
                        status = "failed"
        except (ValueError, TypeError, OverflowError) as exc:
            errors.append(f"Invalid task timestamp or value: {exc}")
            status = "rejected"

    safe_id = task_id if isinstance(task_id, str) and TASK_ID_RE.fullmatch(task_id) else "invalid-task"
    report_path = f"reports/{safe_id}-{run_id}.json"
    report = {
        "protocol_version": PROTOCOL_VERSION,
        "task_id": str(task_id),
        "run_id": run_id,
        "idempotency_key": str(idem),
        "status": status,
        "started_at": started,
        "finished_at": utc_now(),
        "worker_version": VERSION,
        "task_sha256": task_sha,
        "results": results,
        "errors": errors,
    }
    return report


def finalize_report(report: dict[str, Any], state_dir: str | Path, report_path: str | Path) -> None:
    """Mark a task terminal only after its report has been successfully written."""
    if report["status"] in {"rejected", "duplicate_skipped"}:
        return
    ledger = TaskLedger(state_dir)
    ledger.finish(
        str(report["task_id"]),
        str(report["status"]),
        str(report_path),
        str(report["run_id"]),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one validated agent task.")
    parser.add_argument("--task", required=True, help="Path to task JSON.")
    parser.add_argument("--out", default="reports", help="Report output directory.")
    parser.add_argument("--state-dir", default="state", help="Persistent state directory.")
    args = parser.parse_args(argv)
    try:
        task = json.loads(Path(args.task).read_text(encoding="utf-8"))
        report = run_task(task, state_dir=args.state_dir)
    except (OSError, json.JSONDecodeError, StateError) as exc:
        print(f"Cannot run task: {exc}", file=sys.stderr)
        return 2
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    task_id = str(report["task_id"])
    safe_id = task_id if TASK_ID_RE.fullmatch(task_id) else "invalid-task"
    path = out_dir / f"{safe_id}-{report['run_id']}.json"
    atomic_write_json(path, report)
    if report["status"] not in {"rejected", "duplicate_skipped"}:
        finalize_report(report, args.state_dir, path)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] in {"completed", "duplicate_skipped"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
