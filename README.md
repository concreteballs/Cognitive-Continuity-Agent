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

No shell, browser, arbitrary code execution, external messaging, or model-generated tool implementation is enabled.

## Layout

- docs/IMPLEMENTATION_PLAN.md — grouped implementation plan and pass estimates
- docs/ARCHITECTURE.md — components, persistence, and data flow
- docs/PROTOCOL.md — task, report, tool, and state contracts
- docs/SECURITY.md — threat model and safeguards
- docs/ROADMAP.md — implementation stages
- agent/ — worker, state store, fixed tool registry, discovery, and ranking modules
- state/ — public, versioned project memory and task ledger
- tasks/inbox/ — committed JSON tasks that trigger one worker run
- tasks/examples/ — manual examples
- tests/ — offline tests
- .github/workflows/agent.yml — Git inbox trigger and manual Actions run
- .github/workflows/tests.yml — automated tests
- .github/workflows/research.yml — standalone evidence review
- .github/workflows/research-discovery.yml — weekly public research discovery and candidate ranking
- .github/workflows/discussion-discovery.yml — weekly public discussion discovery, connector-first participant triage, and report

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

## Research resource discovery

`agent/research_discovery.py` discovers metadata through Crossref, arXiv, and GitHub official APIs. `agent/research_scoring.py` ranks those candidates by transparent topical-match, recency, and cross-provider-title heuristics. Neither module uses an LLM or fetches result pages. Ranking is only for human triage, not a credibility or truth rating. The scheduled workflow runs weekly and on manual dispatch, then uploads metadata and ranked-candidate artifacts for 14 days. See `docs/RESEARCH_DISCOVERY.md` and `docs/RESEARCH_SCORING.md`.

For known RSS/Atom feeds, the separate `agent/research_sources.py` collector reads metadata; it does not discover new feeds automatically. These research modules are not part of the deterministic Actions worker.

## Telegram research adapter

`agent/telegram_collector.py` is a separate, consent-gated adapter only for narrowly authorized Telegram research. It is not a general group scraper and will not be expanded to bypass participant-consent requirements. See `docs/TELEGRAM_RESEARCH.md`.

## Model API

A model API is not required for ChatGPT to coordinate this worker through GitHub. A model adapter may be added later if autonomous model reasoning becomes useful. No provider is enabled by default and no API key is currently required.

## Public repository warning

The repository is public. Anything committed under state/, tasks/, or elsewhere is publicly readable. Never commit private correspondence, personal data, browser cookies, Playwright storage state, API keys, passwords, recovery codes, or session tokens. The workflow commits only state/; generated reports are uploaded as short-lived Actions artifacts.

## Principle

Continuity of documented state is an engineering objective. Continuity of subjective experience remains an open scientific and philosophical question.

## Public discussion discovery

`agent/discussion_discovery.py` searches public GitHub Discussions, AI Stack Exchange, Hacker News, and explicitly configured Discourse forums. It outputs discussion links, venue names, snippets, public author labels, activity dates, reply counts, and tags. Run it through the separate workflow: [Public Discussion Discovery](https://github.com/concreteballs/Cognitive-Continuity-Agent/actions/workflows/discussion-discovery.yml). The workflow uploads a JSONL dataset and a readable Markdown report for 14 days. The module uses public APIs only; it does not log in, scrape closed groups, or send messages. See [docs/DISCUSSION_DISCOVERY.md](docs/DISCUSSION_DISCOVERY.md) and [docs/PARTICIPANT_TRIAGE.md](docs/PARTICIPANT_TRIAGE.md). Live results and heuristic ranking still require manual validation.
