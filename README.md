# Cognitive Continuity Agent

A research prototype for durable task state, auditable agent runs, and human-supervised continuity across temporary compute environments.

**Project outcome:** build the infrastructure needed to research cognitive continuity, prepare a rigorous technical proposal, identify relevant AI developers and researchers, and establish substantive professional dialogue. The agent is a tool for this outcome, not a goal in itself.

This project does not claim to copy or transfer a ChatGPT model, its weights, hidden runtime state, or subjective identity. It preserves explicit project records and can later let another model continue the documented work.

## Current status

Foundation plus first persistent-state implementation. The worker is deterministic and offline, with a tiny allowlist and JSON task/report contracts. It has no paid model API and does not execute generated code, modify itself, or control a browser.

## Layout

- docs/IMPLEMENTATION_PLAN.md — grouped implementation plan and pass estimates
- docs/ARCHITECTURE.md — components, persistence, and data flow
- docs/PROTOCOL.md — task, report, and state contracts
- docs/SECURITY.md — threat model and safeguards
- docs/ROADMAP.md — implementation stages
- agent/ — worker and state store
- state/ — public, versioned project memory and task ledger
- tests/ — offline tests
- .github/workflows/agent.yml — manual Actions run with state persistence
- .github/workflows/tests.yml — automated tests

## Local test

Requires Python 3.11+.

    python -m agent.worker --task tasks/examples/hello.json --out reports --state-dir state
    python -m unittest discover -s tests -v\n\nResearch bundle review (offline; source URLs are not fetched):\n\n    python -m agent.research --input tasks/examples/research_bundle.json --out research/reports\n\nThe same review can be started from GitHub Actions → Research Review → Run workflow. The example bundle contains placeholders, not verified evidence; replace them only after checking real sources.

The worker is infrastructure, not an intelligent model by itself. A provider adapter may be added later only after cost, data handling, and permissions are agreed.

## Public repository warning

The repository is public. Anything committed under state/, tasks/, or elsewhere is publicly readable. Never commit private correspondence, personal data, browser cookies, Playwright storage state, API keys, passwords, recovery codes, or session tokens. The workflow commits only state/; generated reports are uploaded as short-lived Actions artifacts.

## Principle

Continuity of documented state is an engineering objective. Continuity of subjective experience remains an open scientific and philosophical question.
