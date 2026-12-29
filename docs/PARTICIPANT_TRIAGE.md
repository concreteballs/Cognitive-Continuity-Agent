# Participant pattern triage

The discovery stage has a second pass: `agent/participant_analysis.py`.

## Purpose and priority

Prioritize potential **connectors**: community organizers, maintainers, moderators, technical evangelists, and consistently active contributors who may open several professional routes. A connector can be more valuable than a single direct decision-maker. Include adjacent specialists in mathematics, philosophy of mind, cognitive science, distributed systems, robotics, and infrastructure.

## Attribution rules

- GitHub's search-result `user` is treated as the discussion/issue opener.
- AI Stack Exchange's `owner` is treated as the question owner.
- Hacker News' `author` is treated as the story submitter.
- Discourse search currently exposes a last-poster field rather than a verified topic-author field. That field is not used for participant grouping until topic-author attribution is established.
- Labels are only grouped within the same provider. No cross-platform account matching is performed.

## Scoring

- Writing-pattern features: technical vocabulary density, evidence/measurement orientation, implementation language, structured reasoning, and substantive length.
- Connector signal: repeated authored results, breadth across search themes, and explicit public role terms in collected text.
- Thread activity is reported separately for context. Reply/comment counts describe the discussion, not necessarily the named author, and never increase the connector score.
- A single result without explicit role-term evidence receives a zero connector score and low confidence.
- Scores are deterministic heuristics for deciding what to inspect manually. They are not validated measures of credibility, expertise, network reach, or authority.

## Important limits

Search APIs return snippets and heterogeneous author fields. Sparse evidence receives low confidence, not a low ability score. Public role terms can appear in a post without proving the author holds that role. The exact source post and official profile/role evidence must be checked manually before any contact decision.

No private data, hidden identity resolution, cross-platform account matching, closed-group collection, or automated outreach. The purpose is to select public posts worth reading and prepare a human-reviewed reply to that exact post.

Run:

    python -m agent.participant_analysis --input /tmp/discussions.jsonl --output /tmp/participants.json
