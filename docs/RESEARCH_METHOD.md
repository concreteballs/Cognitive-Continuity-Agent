# Research method and quality controls

## Purpose

The research core serves the project's actual objective: produce a technically credible proposal on cognitive continuity, then use it to approach relevant AI developers and researchers. It is not a general autonomous web crawler and does not treat generating text as evidence.

## Research cycle

1. **Question** — write one answerable question and explain why it matters to the proposal.
2. **Plan** — break it into subquestions, identify required primary sources, and define what would count against the working hypothesis.
3. **Collect** — record sources with stable URLs, titles, dates, source types, and short checked excerpts.
4. **Classify** — distinguish factual claims, interpretations, hypotheses, and unknowns.
5. **Map evidence** — link each excerpt to a claim as supporting, contradicting, or qualifying evidence.
6. **Critique** — identify unsupported claims, mixed evidence, unused sources, assumptions, and alternative explanations.
7. **Synthesize** — produce a report that states what is known, what is plausible, what is disputed, and what remains unknown.
8. **Continue** — preserve open questions and define the next falsifiable research task.

## Evidence rules

- A URL is a locator, not proof that its contents were read.
- Excerpts must be checked against the source; never fabricate quotations.
- Prefer primary technical papers, official documentation, standards, and original datasets for claims about implementation.
- Use independent secondary sources to test interpretation and identify limitations.
- Mark source type as metadata, not a credibility score.
- Do not infer consensus from citation count.
- Search for disconfirming evidence deliberately.
- Keep claims narrow enough that evidence can actually support or contradict them.
- Keep philosophical claims about subjective experience separate from engineering claims about state, memory, and runtime migration.

## Bundle format

A research bundle is JSON with:
- `schema_version`, `research_id`, `question`;
- `sources[]`: source_id, title, URL, source_type, optional publication date;
- `claims[]`: claim_id, claim_type, statement, and evidence references;
- each evidence reference contains source_id, relation (supports / contradicts / qualifies), and a checked excerpt.

The validator rejects unsafe URL schemes, credential-bearing URLs, duplicate IDs, and broken references. It never fetches a URL or treats source metadata as verified fact.

## Output

The generated evidence map includes per-claim evidence counts, source types, mixed evidence, unsupported claims, unused sources, limitations, and next steps. A report marked `needs_review` is a prompt for investigation, not a verdict that the hypothesis is false.

## Current limitations

This stage is offline and deterministic. It does not discover sources, authenticate publishers, assess paper quality, verify quotations, or make scientific judgments automatically. Web retrieval and model-assisted critique belong to later controlled stages; human review remains required.
