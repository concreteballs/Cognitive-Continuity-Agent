# Roadmap — Cognitive Continuity Agent

**Authoritative detail:** [docs/IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)  
**Plan version:** 2.2 — 2026-12-29

The goal is to help ChatGPT discover relevant developer/research communities and contact routes, prepare individual outreach, send only after user approval, and track replies. Research-paper discovery is supporting infrastructure, not the project goal.

## Current implementation status

- [x] Stage 0 — foundation: task protocol, deterministic Worker, Git inbox, persistent ledger/state, reports, tests, two-run state restoration.
- [~] Stage 1 — research/discussion sources: public discussion search and initial participant pattern triage implemented. Live run validated 94 unique records with one Discourse provider rate-limit error. Author attribution and participant scoring safeguards corrected; targeted unit tests pass locally. Fresh live validation remains.
- [ ] Stage 2 — discover relevant people, labs, public professional profiles, and official contact routes after Stage 1 search output is validated.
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

Fix and test author attribution and participant scoring, then manually run Public Discussion Discovery again and inspect the new artifact. Do not start contact registry, browser bridge, or outreach modules yet.
