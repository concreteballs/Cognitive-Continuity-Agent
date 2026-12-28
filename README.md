# Cognitive Continuity Agent

A research prototype for durable task state, auditable agent runs, and human-supervised continuity across temporary compute environments.

**Project outcome:** build the infrastructure needed to research cognitive continuity, prepare a rigorous technical proposal, identify relevant AI developers and researchers, and establish substantive professional dialogue. The agent is a tool for this outcome, not a goal in itself.

This project does not claim to copy or transfer a ChatGPT model, its weights, hidden runtime state, or subjective identity. It preserves explicit project records and can later let another model continue the documented work.

## Current status

The worker is deterministic (version 0.3.0) and does not require a model API. ChatGPT can coordinate it by committing a JSON task to the Git inbox. The Git inbox, report artifact, and state restoration have been exercised across two separate successful Actions runs. GitHub Actions starts a temporary VM, validates the task, executes only fixed-schema allowlisted tools, persists the task ledger, and uploads a report artifact.

Current tools are read-only:
- `echo` — deterministic connectivity check;
- `research_review` — offline evidence review of a supplied bundle; it does not fetch URLs or verify quotations;
- `project_status` — returns counts and schema versions, not raw project memory.

No shell, browser, arbitrary code execution, external messaging, or model-generated tool implementation is enabled. An optional standalone Telegram collector is documented separately; it is not part of the Actions worker and requires explicit source-level access and consent checks.

## Layout

- docs/IMPLEMENTATION_PLAN.md — grouped implementation plan and pass estimates
- docs/ARCHITECTURE.md — components, persistence, and data flow
- docs/PROTOCOL.md — task, report, tool, and state contracts
- docs/SECURITY.md — threat model and safeguards
- docs/ROADMAP.md — implementation stages
- agent/ — worker, state store, and fixed tool registry
- state/ — public, versioned project memory and task ledger
- tasks/inbox/ — committed JSON tasks that trigger one worker run
- tasks/examples/ — manual examples
- tests/ — offline tests
- .github/workflows/agent.yml — Git inbox trigger and manual Actions run
- .github/workflows/tests.yml — automated tests
- .github/workflows/research.yml — standalone evidence review

## Submit a task

Commit exactly one JSON task file to `tasks/inbox/` on `main`. That commit starts one GitHub Actions run. The repository is public: task files must contain no private information, credentials, or session data.

The manual workflow remains available at GitHub Actions → Cognitive Continuity Agent → Run workflow.

## Local test

Requires Python 3.11+.

    python -m agent.worker --task tasks/examples/hello.json --out reports --state-dir state
    python -m unittest discover -s tests -v

Research bundle review (offline; source URLs are not fetched):

    python -m agent.research --input tasks/examples/research_bundle.json --out research/reports

The example research bundle contains placeholders, not verified evidence; replace them only after checking real sources.

## Telegram research adapter

An optional local-only MTProto collector is available in `agent/telegram_collector.py`. It is not enabled in GitHub Actions and is not registered as a worker tool. It accepts only explicitly named sources, requires an operator consent manifest, filters stored messages to listed consenting senders, and writes to a local SQLite database outside the repository. It has no global search, arbitrary group discovery, proxy rotation, rate-limit bypass, or cloud upload. See `docs/TELEGRAM_RESEARCH.md` for setup and the important Telegram terms/consent limitations. The manifest is an operational gate, not proof of legal consent. Never commit Telegram session files, consent records, databases, or message content.

## Model API

A model API is not required for ChatGPT to coordinate this worker through GitHub. A model adapter may be added later if autonomous model reasoning becomes useful. No provider is enabled by default and no API key is currently required.

## Public repository warning

The repository is public. Anything committed under state/, tasks/, or elsewhere is publicly readable. Never commit private correspondence, personal data, browser cookies, Playwright storage state, API keys, passwords, recovery codes, or session tokens. The workflow commits only state/; generated reports are uploaded as short-lived Actions artifacts.

## Principle

Continuity of documented state is an engineering objective. Continuity of subjective experience remains an open scientific and philosophical question.
