"""Small offline one-shot task worker. No model API and no arbitrary code execution."""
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

VERSION = "0.1.0"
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


def run_task(task: Any) -> dict[str, Any]:
    started = utc_now()
    task_bytes = canonical_json(task)
    errors = validate_task(task)
    task_id = task.get("task_id", "invalid") if isinstance(task, dict) else "invalid"
    idem = task.get("idempotency_key", "invalid") if isinstance(task, dict) else "invalid"
    results: list[dict[str, Any]] = []
    status = "rejected"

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

    return {
        "protocol_version": PROTOCOL_VERSION,
        "task_id": str(task_id),
        "run_id": "run-" + uuid.uuid4().hex[:16],
        "idempotency_key": str(idem),
        "status": status,
        "started_at": started,
        "finished_at": utc_now(),
        "worker_version": VERSION,
        "task_sha256": hashlib.sha256(task_bytes).hexdigest(),
        "results": results,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one validated agent task.")
    parser.add_argument("--task", required=True, help="Path to task JSON.")
    parser.add_argument("--out", default="reports", help="Report output directory.")
    args = parser.parse_args(argv)
    try:
        task = json.loads(Path(args.task).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read task: {exc}", file=sys.stderr)
        return 2
    report = run_task(task)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    task_id = str(report["task_id"])
    safe_id = task_id if TASK_ID_RE.fullmatch(task_id) else "invalid-task"
    path = out_dir / f"{safe_id}-{report['run_id']}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())