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
- [x] Verify state persistence across two separate worker runs triggered by the Git inbox.

## Stage 2 — research core
- [x] Research bundle schema and structural validator.
- [x] Claim classification: fact, interpretation, hypothesis, unknown.
- [x] Evidence relations: supports, contradicts, qualifies.
- [x] Evidence map, contradiction and gap reporting.
- [x] Explicit limitations and falsification-oriented next steps.
- [x] Offline unit tests.
- [ ] Run a first real research bundle using checked sources and human-verified excerpts.

## Stage 3 — coordinator-controlled execution
- [x] Fixed tool registry with exact argument contracts and fail-closed behavior.
- [x] Machine-readable input schemas and declared permission levels.
- [x] Read-only research review tool integrated into the worker.
- [x] Read-only project status tool that returns counts, not raw memory.
- [x] Bounded tool outputs and tests for malformed inputs and unknown tools.
- [x] Git task inbox: one JSON task commit under tasks/inbox/ triggers one temporary Actions run.
- [x] Verify two-run handoff: first run persists state; second run reads the persisted state.
- [x] Read and inspect the resulting report artifact from a completed inbox task.

## Stage 4 — optional Telegram research input
- [x] Standalone MTProto collector skeleton with explicit source allowlist and consent manifest.
- [x] Local SQLite storage outside the public repository; no session/content in Actions artifacts.
- [x] Bounded per-source retrieval and sender consent filtering.
- [x] Offline unit tests for consent gates and local storage.
- [ ] Obtain and review a genuinely authorized, consented test source before attempting a live connection.
- [ ] Run a small end-to-end test only after the source permissions and consent scope are verified.

## Stage 5 — optional model adapter
- [ ] Provider-neutral model interface, only if autonomous model reasoning is useful.
- [ ] Structured output validation, timeouts, retries, and strict cost controls.
- [ ] Offline mock provider tests.
- [ ] No paid provider enabled by default; no API key required for coordinator-driven runs.

## Stage 6 — ChatGPT browser bridge
- [ ] Research Playwright options and session handling.
- [ ] Signed report envelope and duplicate suppression.
- [ ] Human approval for consequential browser actions.
- [ ] Manual fallback procedure.

## Stage 7 — specialist discovery and correspondence
- [ ] Verified researcher and organization profiles.
- [ ] Relevance-ranked contact records with public sources.
- [ ] Individual message drafts and follow-up tracking.
- [ ] Human approval before sending.

## Stage 8 — dossier, publication, and integrated cycle
- [ ] Technical research dossier and reproducible experiments.
- [ ] Public technical publication route assessed.
- [ ] End-to-end research → report → ChatGPT → next task cycle.
- [ ] Scheduled/event-driven runs with limits and human controls.
