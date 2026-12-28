# Task, report, and state protocol

Task/report protocol version: 1. State schema version: 1. Messages are UTF-8 JSON. Timestamps use UTC ISO 8601.

## Task envelope

    {
      "protocol_version": "1",
      "task_id": "example-0001",
      "idempotency_key": "example-0001-v1",
      "created_at": "2026-12-28T00:00:00Z",
      "expires_at": "2027-01-04T00:00:00Z",
      "objective": "Review a supplied evidence bundle.",
      "actions": [
        {"name": "research_review", "args": {"bundle": {}}}
      ],
      "limits": {"max_actions": 3, "max_output_chars": 10000},
      "requested_by": "human-coordinator"
    }

Required fields: protocol_version, task_id, idempotency_key, created_at, expires_at, objective, actions, and limits.

Task text is intent, not executable code. Action names are resolved only through the fixed registry in `agent/tools.py`. Each action has an exact argument contract, a declared permission level, bounded inputs/outputs, and a fixed Python implementation. Unknown actions and extra arguments fail closed. No task can supply Python, shell, JavaScript, import paths, or executable code.

## Registered tools

| Tool | Permission | Arguments | Behavior |
|---|---|---|---|
| `echo` | read_only | `{"text": "..." }` | Deterministic connectivity check. |
| `research_review` | read_only | `{"bundle": {...}}` | Runs the offline evidence-bundle validator and review builder. URLs are not fetched and source authenticity is not verified. |
| `project_status` | read_only | `{}` | Returns counts and schema versions for project memory and the task ledger; does not expose raw memory contents. |

The registry also exposes machine-readable input schemas for future coordinators. All current tools are read-only; there are no tools for sending messages, publishing, deleting, purchasing, changing accounts, or executing commands.

## Task inbox and execution

A new JSON file committed under `tasks/inbox/` on `main` triggers one worker run. The push-triggered workflow accepts exactly one added or modified JSON task file in that directory. The manual workflow-dispatch path remains available for existing JSON files under `tasks/`.

The worker runs on a temporary GitHub Actions VM with a five-minute job limit. The queue is a Git commit, not a continuously running server. The workflow serializes runs and commits only `state/`. Never place private information or credentials in task files; the repository is public.

## Persistent state

### state/ledger.json

Top-level fields:
- schema_version: integer, currently 1.
- tasks: object keyed by task_id.

Each task entry stores:
- idempotency_key and task_sha256;
- status (processing, completed, failed, expired, or rejected);
- attempts, first_seen_at, updated_at;
- last_run_id and report_path.

A completed task with the same task_id and idempotency_key is skipped on subsequent submissions. A task_id with a different idempotency_key is rejected. An interrupted processing task can be retried; attempts are counted. The ledger is written atomically using a temporary file and replace.

### state/project_memory.json

Top-level fields:
- schema_version: integer, currently 1;
- updated_at;
- facts, hypotheses, decisions, open_questions, sources (arrays).

The initial arrays are intentionally empty. Only curated, sourced project information should be added in later research stages.

## Report envelope

    {
      "protocol_version": "1",
      "task_id": "example-0001",
      "run_id": "run-unique-id",
      "idempotency_key": "example-0001-v1",
      "status": "completed",
      "started_at": "2026-12-28T00:00:00Z",
      "finished_at": "2026-12-28T00:00:01Z",
      "worker_version": "0.3.0",
      "task_sha256": "hex-digest",
      "results": [],
      "errors": []
    }

Statuses also include duplicate_skipped. For duplicate_skipped, the report identifies the previous run and report path. Other terminal statuses include failed, rejected, and expired.

## GitHub Actions persistence

The manual workflow uses contents: write only to commit `state/` after a run. The queue workflow is triggered by commits under `tasks/inbox/`; the state commit does not match that path filter. Reports remain Actions artifacts with limited retention and are not durable storage.

## Future chat hand-off

[YACHT_AGENT_REPORT]
Protocol-Version: 1
Agent-ID: cognitive-continuity-agent
Task-ID: ...
Run-ID: ...
Status: COMPLETED
Report-SHA256: ...
Report:
...
[/YACHT_AGENT_REPORT]

The marker is only a parsing aid, not authentication. A bridge must verify the report against the repository/run artifact. A self-declared Agent-ID proves nothing.

SHA-256 detects changes only when compared with a trusted digest; it does not authenticate the sender. For untrusted networks, use HMAC or public-key signatures, keys outside the repository, expiry, and replay protection.
