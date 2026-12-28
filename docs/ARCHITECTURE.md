# Architecture

## Goal

A low-cost, restartable workflow that can continue project work across temporary GitHub Actions runners while preserving an inspectable history.

This is not a model migration system. The model, if later connected, is an interchangeable reasoning provider. Durable assets are explicit project records: tasks, observations, decisions, tool results, reports, and approved instructions.

## Components

1. Coordinator (ChatGPT + human): defines objectives, reviews evidence, and authorizes consequential actions. ChatGPT is not assumed to have a free public API or background process.
2. Task inbox (Git): stores versioned task envelopes. Tasks contain objectives, allowed action names, limits, and expiry; never credentials.
3. Worker (GitHub Actions): runs once in a temporary VM, validates the task, executes registered safe actions, and emits a report.
4. Durable record: version-controlled tasks/reports and Actions artifacts provide an initial audit trail.
5. Reporter/browser bridge (future): delivers a completed report into the designated ChatGPT conversation as a normal user message. It does not extract hidden ChatGPT state.
6. Human approval gate: required for external publication, account changes, payments, destructive operations, identity verification, and actions outside the approved allowlist.

## Data flow

    Human + ChatGPT
          |
          v
    Task envelope in GitHub
          |
          v
    Actions: validate -> allowlisted actions -> report
          |
          v
    Versioned report / Actions artifact
          |
          v
    Human review or future Browser Bridge
          |
          v
    ChatGPT analysis -> next task

## Run model

The initial worker is one-shot. Each run validates schema and limits, computes a task digest, refuses unknown actions, emits a report, and exits. A new run starts through workflow dispatch.

Exactly-once execution is not guaranteed. Retries can occur. Task IDs and idempotency keys are required; actions should be idempotent or guarded.

## Memory layers

- Working state: current task and run-local observations.
- Project memory: curated, version-controlled facts and decisions.
- Evidence: source URLs, timestamps, bounded excerpts, and hashes.
- Operational history: reports and failures.
- Secrets: never stored in repository memory.

A future model adapter must declare provider, model, cost mode, data sent, timeout, and retry policy. No provider is enabled by default.