"""Fixed-schema, fail-closed registry for built-in worker tools.

No dynamic imports, shell execution, eval, or model-generated code are supported.
All currently registered tools are read-only and have bounded JSON inputs/outputs.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from agent.research import ResearchInputError, build_review
from agent.state import StateError, ensure_project_memory


@dataclass(frozen=True)
class ToolSpec:
    name: str
    permission: str
    description: str
    input_schema: dict[str, Any]


_TOOL_SPECS = {
    "echo": ToolSpec(
        name="echo",
        permission="read_only",
        description="Return a supplied text value; useful for worker connectivity checks.",
        input_schema={
            "type": "object",
            "properties": {"text": {"type": "string", "maxLength": 10000}},
            "required": ["text"],
            "additionalProperties": False,
        },
    ),
    "research_review": ToolSpec(
        name="research_review",
        permission="read_only",
        description="Validate a supplied research bundle and build an auditable evidence review. Does not fetch or verify URLs.",
        input_schema={
            "type": "object",
            "properties": {"bundle": {"type": "object"}},
            "required": ["bundle"],
            "additionalProperties": False,
        },
    ),
    "project_status": ToolSpec(
        name="project_status",
        permission="read_only",
        description="Return counts and schema status for the persisted project memory and task ledger.",
        input_schema={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    ),
}


def tool_catalog() -> list[dict[str, Any]]:
    """Return public tool metadata; schemas are descriptive, not executable code."""
    return [
        {
            "name": spec.name,
            "permission": spec.permission,
            "description": spec.description,
            "input_schema": spec.input_schema,
        }
        for spec in _TOOL_SPECS.values()
    ]


def _project_status(state_dir: str | Path | None) -> dict[str, Any]:
    if state_dir is None:
        raise ValueError("project_status requires a configured state directory.")
    root = Path(state_dir)
    memory_path = root / "project_memory.json"
    ledger_path = root / "ledger.json"
    if not memory_path.exists() or not ledger_path.exists():
        raise ValueError("Project state has not been initialized.")
    memory = json.loads(memory_path.read_text(encoding="utf-8"))
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    if not isinstance(memory, dict) or memory.get("schema_version") != 1:
        raise StateError("Unsupported project memory schema.")
    if not isinstance(ledger, dict) or ledger.get("schema_version") != 1 or not isinstance(ledger.get("tasks"), dict):
        raise StateError("Unsupported task ledger schema.")
    tasks = ledger["tasks"]
    return {
        "memory_schema_version": memory["schema_version"],
        "ledger_schema_version": ledger["schema_version"],
        "memory_counts": {
            key: len(memory.get(key, []))
            for key in ("facts", "hypotheses", "decisions", "open_questions", "sources")
        },
        "task_counts": {
            "total": len(tasks),
            "completed": sum(1 for item in tasks.values() if item.get("status") == "completed"),
            "processing": sum(1 for item in tasks.values() if item.get("status") == "processing"),
            "failed": sum(1 for item in tasks.values() if item.get("status") == "failed"),
        },
    }


def execute_tool(action: Any, max_output_chars: int, state_dir: str | Path | None = None) -> dict[str, Any]:
    """Validate one action against the fixed registry and execute it without dynamic dispatch."""
    if not isinstance(action, dict) or set(action) != {"name", "args"}:
        return {"action": "unknown", "status": "rejected", "error": "Action must contain exactly name and args."}
    name, args = action["name"], action["args"]
    if not isinstance(name, str) or name not in _TOOL_SPECS:
        return {"action": str(name)[:80], "status": "rejected", "error": "Action is not allowlisted."}
    if not isinstance(args, dict):
        return {"action": name, "status": "rejected", "error": "Tool args must be an object."}

    try:
        if name == "echo":
            if set(args) != {"text"} or not isinstance(args["text"], str):
                raise ValueError("echo requires exactly one string argument: text.")
            output: Any = args["text"][:max_output_chars]
        elif name == "research_review":
            if set(args) != {"bundle"} or not isinstance(args["bundle"], dict):
                raise ValueError("research_review requires exactly one object argument: bundle.")
            output = build_review(args["bundle"])
        elif name == "project_status":
            if args:
                raise ValueError("project_status takes no arguments.")
            output = _project_status(state_dir)
        else:  # Defensive: registry and dispatch must remain synchronized.
            return {"action": name, "status": "rejected", "error": "Registered tool has no executor."}
    except (ValueError, ResearchInputError, StateError, OSError, json.JSONDecodeError) as exc:
        return {"action": name, "status": "rejected", "error": str(exc)[:500]}

    if name != "echo":
        encoded = json.dumps(output, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if len(encoded) > max_output_chars:
            return {
                "action": name,
                "status": "rejected",
                "error": "Tool output exceeds limits.max_output_chars.",
            }
    return {
        "action": name,
        "permission": _TOOL_SPECS[name].permission,
        "status": "ok",
        "output": output,
    }
