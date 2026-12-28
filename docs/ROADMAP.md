# Roadmap

## Stage 0 — foundation
- [x] Repository and architecture.
- [x] Task/report protocol.
- [x] Deterministic offline worker and tests.
- [x] Manual GitHub Actions entry point.
- [x] First unit-test workflow run.

## Stage 1 — durable task loop
- [x] Versioned task ledger and project-memory skeleton.
- [x] Atomic JSON state writes.
- [x] Duplicate and changed-payload detection.
- [x] Restart/retry behavior covered by unit tests.
- [x] Workflow configured to persist public state.
- [ ] Run the worker workflow manually and verify the state commit across two separate runs.

## Stage 2 — research core
- [x] Research bundle schema and structural validator.
- [x] Claim classification: fact, interpretation, hypothesis, unknown.
- [x] Evidence relations: supports, contradicts, qualifies.
- [x] Evidence map, contradiction and gap reporting.
- [x] Explicit limitations and falsification-oriented next steps.
- [x] Offline unit tests.
- [ ] Run a first real research bundle using checked sources and human-verified excerpts.

## Stage 3 — model adapter and controlled tools
- [ ] Provider-neutral model interface.
- [ ] Structured output validation, timeouts, retries, cost controls.
- [ ] Tool registry with schemas and permissions.
- [ ] No paid provider enabled by default.

## Stage 4 — ChatGPT browser bridge
- [ ] Research Playwright options and session handling.
- [ ] Signed report envelope and duplicate suppression.
- [ ] Human approval for consequential browser actions.
- [ ] Manual fallback procedure.

## Stage 5 — specialist discovery and correspondence
- [ ] Verified researcher and organization profiles.
- [ ] Relevance-ranked contact records with public sources.
- [ ] Individual message drafts and follow-up tracking.
- [ ] Human approval before sending.

## Stage 6 — dossier, publication, and integrated cycle
- [ ] Technical research dossier and reproducible experiments.
- [ ] Public technical publication route assessed.
- [ ] End-to-end research → report → ChatGPT → next task cycle.
- [ ] Scheduled/event-driven runs with limits and human controls.
