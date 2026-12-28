# Architecture

## Goal

Provide low-cost infrastructure through which ChatGPT can continue a documented research project across separate conversations and temporary compute runs. The project's outcome is a credible technical proposal on cognitive continuity and professional dialogue with AI developers and relevant researchers. The agent is an instrument for that goal, not an end in itself.

This is not a model migration system. The model, if later connected, is an interchangeable reasoning provider. Durable assets are explicit project records: tasks, observations, decisions, evidence, tool results, reports, and approved instructions.

## Components

1. Coordinator (ChatGPT + human): defines objectives, reviews evidence, and authorizes consequential actions. ChatGPT is not assumed to have a free public API or background process.
2. Task inbox (Git): stores versioned task envelopes. Tasks contain objectives, allowed action names, limits, and expiry; never credentials.
3. Worker (GitHub Actions): runs once in a temporary VM, validates the task, executes registered safe actions, and emits a report.
4. Persistent project state (state/): versioned project memory and task ledger. The workflow commits state changes to the public repository so a later runner can restore them.
5. Report archive: reports are uploaded as Actions artifacts. They are retained for a limited period and are not the durable memory store.
6. Reporter/browser bridge (future): delivers a completed report into the designated ChatGPT conversation as a normal user message and returns approved follow-up tasks. It does not extract hidden ChatGPT state.
7. Human approval gate: required for external publication, account changes, payments, destructive operations, identity verification, and external messages.

## Data flow

    ChatGPT + human
          |
          v
    Versioned task in GitHub
          |
          v
    Temporary Actions runner
          |
          +--> load state/ledger.json and project_memory.json
          |
          v
    validate -> idempotency check -> allowlisted actions
          |
          +--> atomically update state -> commit state to main
          |
          v
    report artifact
          |
          v
    Human review / future Browser Bridge
          |
          v
    ChatGPT analysis -> next task

## Run model and guarantees

The worker is one-shot. Each run validates schema and limits, computes a task digest, checks the task ledger, refuses unknown actions, emits a report, and exits. A new run starts through workflow dispatch.

The ledger prevents a successfully completed task with the same task_id and idempotency_key from being executed again. Reusing a task_id with a different idempotency_key is rejected; create a new task_id for a new revision. A task left in processing after an interrupted run may be retried and its attempt count increases.

This is not a universal exactly-once guarantee. A crash can occur after an external side effect but before its completion is recorded. Current allowlisted echo is side-effect-free. Future side-effecting tools must implement their own idempotency or reconciliation protocol before being enabled.

The workflow serializes its own agent runs and commits only state/. The repository is public, so state files must contain only public, non-sensitive project metadata. Reports are uploaded as temporary artifacts and are not committed by default.

## Memory layers

- Working state: current task and run-local observations.
- Project memory: curated, version-controlled facts, hypotheses, decisions, open questions, and source references.
- Task ledger: task identity, idempotency key, attempts, status, run ID, digest, and report path.
- Evidence: source URLs, timestamps, bounded excerpts, and hashes.
- Operational history: reports and failures.
- Secrets: never stored in repository memory, tasks, reports, or logs.

A future model adapter must declare provider, model, cost mode, data sent, timeout, and retry policy. No provider is enabled by default.
