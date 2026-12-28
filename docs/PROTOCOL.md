# Task and report protocol

Protocol version: 1. Messages are UTF-8 JSON. Timestamps use UTC ISO 8601.

## Task envelope

    {
      "protocol_version": "1",
      "task_id": "example-0001",
      "idempotency_key": "example-0001-v1",
      "created_at": "2026-12-28T00:00:00Z",
      "expires_at": "2027-01-04T00:00:00Z",
      "objective": "Return a short deterministic greeting.",
      "actions": [
        {"name": "echo", "args": {"text": "Hello from the worker"}}
      ],
      "limits": {"max_actions": 3, "max_output_chars": 2000},
      "requested_by": "human-coordinator"
    }

Required fields: protocol_version, task_id, idempotency_key, created_at, expires_at, objective, actions, and limits.

The first worker supports only the echo action. Unknown actions fail closed. Task text is intent, not executable code. Model output must never be treated as Python, shell, or JavaScript.

## Report envelope

    {
      "protocol_version": "1",
      "task_id": "example-0001",
      "run_id": "run-unique-id",
      "idempotency_key": "example-0001-v1",
      "status": "completed",
      "started_at": "2026-12-28T00:00:00Z",
      "finished_at": "2026-12-28T00:00:01Z",
      "worker_version": "0.1.0",
      "task_sha256": "hex-digest",
      "results": [],
      "errors": []
    }

Statuses: completed, failed, rejected, expired.

## Future chat hand-off

[YACHT_AGENT_REPORT]
Protocol-Version: 1
Agent-ID: yacht-agent-01
Task-ID: ...
Run-ID: ...
Status: COMPLETED
Report-SHA256: ...
Report:
...
[/YACHT_AGENT_REPORT]

The marker is only a parsing aid, not authentication. A bridge must verify the report against the repository/run artifact. A self-declared Agent-ID proves nothing.

SHA-256 detects changes only when compared with a trusted digest; it does not authenticate the sender. For untrusted networks, use HMAC or public-key signatures, keys outside the repository, expiry, and replay protection.