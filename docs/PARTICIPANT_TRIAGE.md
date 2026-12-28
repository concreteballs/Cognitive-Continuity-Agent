# Participant pattern triage

The discovery stage has a second pass: \`agent/participant_analysis.py\`.

## Purpose and priority

Prioritize potential **connectors**: community organizers, maintainers, moderators, technical evangelists, and consistently active contributors who may open several professional routes. A connector can be more valuable than a single direct decision-maker. Include adjacent specialists in mathematics, philosophy of mind, cognitive science, distributed systems, robotics, and infrastructure.

## What the analyzer does

- Groups results only by the author label exposed by the same platform. It never joins accounts across platforms or attempts to discover a real-world identity.
- Computes transparent writing-pattern features: technical vocabulary density, evidence/measurement orientation, implementation language, structured reasoning, and substantive length.
- Computes a provisional connector signal from repeated participation, breadth across search themes, discussion activity, and explicit public role terms in collected text.
- Emits scores, feature values, confidence, and source URLs. Results are ordered with connector signals first, then technical writing signals.
- Treats stylistic resemblance as a triage signal only. It is not proof of identity, expertise, seniority, authority, or personal connections.

## Important limits

Discussion APIs return snippets and heterogeneous author fields: depending on provider, the visible author may be a thread starter, question owner, story submitter, or last poster. Sparse evidence receives low confidence, not a low ability score. Scores are deterministic heuristics, not a validated credibility test.

No private data, hidden identity resolution, cross-platform account matching, closed-group collection, or automated outreach. The purpose is to select public posts worth reading and prepare a human-reviewed reply to that exact post. A later iteration should expand public post-history retrieval through documented platform APIs and improve attribution before stronger assessments.

Run:

    python -m agent.participant_analysis --input /tmp/discussions.jsonl --output /tmp/participants.json
