# Roadmap

## Stage 0 — foundation
- [x] Repository and architecture.
- [x] Task/report protocol.
- [x] Deterministic offline worker and tests.
- [x] Manual GitHub Actions entry point.
- [ ] Verify first Actions run.

## Stage 1 — durable task loop
- [ ] Validated task inbox and report publishing.
- [ ] Idempotency ledger and duplicate-run policy.
- [ ] Evidence records and provenance.
- [ ] Retry/backoff and failure classification.
- [ ] Human-readable run summary.

## Stage 2 — research capabilities
- [ ] Read-only research adapter with source URLs and timestamps.
- [ ] Strict provider interface; no provider enabled by default.
- [ ] Compare free/local/provider options before API integration.
- [ ] Prompt-injection and source-quality tests.

## Stage 3 — ChatGPT browser bridge
- [ ] Evaluate existing browser agents and current platform rules.
- [ ] Build one-way report-delivery MVP.
- [ ] Require explicit user setup for browser authentication.
- [ ] Never store browser session state in repository or Actions artifacts.
- [ ] Add acknowledgements and duplicate suppression.
- [ ] Keep bridge permissions separate from worker permissions.

## Stage 4 — controlled tools
- [ ] Add narrow tools with JSON schemas.
- [ ] Separate read-only and write-capable registries.
- [ ] Add approval records for consequential actions.
- [ ] Add integration tests and recovery procedures.

## Stage 5 — continuity experiments
- [ ] Test restart/recovery from durable records.
- [ ] Measure state completeness and reproducibility.
- [ ] Test ordinary process-state migration where applicable.
- [ ] Document what is preserved and lost across restarts.

## Non-goals
No claims of subjective identity transfer or proof of machine consciousness; no secret copying of model weights or proprietary runtime state; no evasion of security controls; no autonomous spending, account takeover, mass messaging, or unapproved publication; no self-modifying production code.