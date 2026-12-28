# Cognitive Continuity Agent

A research prototype for durable task state, auditable agent runs, and human-supervised continuity across temporary compute environments.

This project does not claim to copy or transfer a ChatGPT model, its weights, hidden runtime state, or subjective identity. It builds infrastructure around a separate agent: tasks, memory records, checkpoints, reports, and a future browser bridge.

## Current status

Stage 0 foundation. The first worker is deterministic and offline. It has a tiny allowlist, JSON task/report contracts, and no paid model API. It does not execute generated code, modify itself, or control a browser.

## Layout

- docs/ARCHITECTURE.md — components and data flow
- docs/PROTOCOL.md — task and report contracts
- docs/SECURITY.md — threat model and safeguards
- docs/ROADMAP.md — implementation stages
- agent/ — worker
- tests/ — offline tests
- .github/workflows/agent.yml — manual Actions run

## Local test

Requires Python 3.11+.

    python -m agent.worker --task tasks/examples/hello.json --out reports
    python -m unittest discover -s tests -v

The worker is infrastructure, not an intelligent model by itself. A provider adapter may be added later only after cost, data handling, and permissions are agreed.

## Principle

Continuity of documented state is an engineering objective. Continuity of subjective experience remains an open scientific and philosophical question.

Never commit browser cookies, Playwright storage state, API keys, passwords, recovery codes, or session tokens.