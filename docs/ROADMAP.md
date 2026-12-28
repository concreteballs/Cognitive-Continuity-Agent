# Roadmap — Cognitive Continuity Agent

**Authoritative detail:** [docs/IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)  
**Plan version:** 2.0 — 2026-12-28

The goal is to help ChatGPT discover relevant developer/research communities and contact routes, prepare individual outreach, send only after user approval, and track replies. Research-paper discovery is supporting infrastructure, not the project goal.

## Current implementation status

- [x] Stage 0 — foundation: task protocol, deterministic Worker, Git inbox, persistent ledger/state, reports, tests, two-run state restoration.
- [~] Stage 1 — research sources: Crossref/arXiv/GitHub metadata discovery, heuristic ranking, RSS/Atom collector exist. First sample found 61 records and ranking tests pass; manual relevance review remains. Discussion venues and contact routes are not yet systematically discovered.
- [ ] Stage 2 — discover discussion venues and relevant people: forums, communities, GitHub Discussions/Issues, labs, public professional profiles, official contact routes.
- [ ] Stage 3 — persistent venue/contact registry and interaction history.
- [ ] Stage 4 — Browser Bridge: deliver agent reports to ChatGPT and return approved tasks.
- [ ] Stage 5 — prepare and send individual outreach through approved channels, with explicit user approval before each send.
- [ ] Stage 6 — receive/track replies and follow-ups.
- [ ] Stage 7 — end-to-end validation and controlled operation.

## Separate prototypes / optional work

- [x] Offline evidence-bundle review module and tests; a real source-verified research dossier is still outstanding.
- [x] Telegram MTProto collector prototype with allowlist/consent controls; no live authorized-source test yet. Optional input, not a prerequisite for the main outreach workflow.
- [x] Research-paper/project metadata discovery and triage ranking; not equivalent to finding discussion spaces or contacts.
- [ ] Model API adapter — optional; do not make it a prerequisite unless a concrete need is established.

## Status rules

- [x] means implemented and verified against its acceptance criteria.
- [~] means some code exists, but the stage is not complete.
- [ ] means not implemented.
- Never mark a stage complete merely because files or a prototype exist. Record tests and real-world validation separately.

## Next action

Continue Stage 1 by identifying and testing public sources that expose relevant discussions and legitimate contact routes. Do not rerun paper discovery as the next project milestone.
