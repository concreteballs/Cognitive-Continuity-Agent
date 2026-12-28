# Research candidate ranking

The research_scoring.py module applies a transparent, deterministic heuristic to metadata produced by research_discovery.py.

## What the score means

The 0–100 score is a queue-ordering aid, not a quality, credibility, correctness, or consciousness score:
- topical relevance (0–70): token overlap with the configured query, weighted toward title matches;
- recency (0–15): based on the publication/update date when parseable;
- cross-provider match (0–10): exact normalized-title matches found under more than one provider.

The output preserves original metadata and adds an explanation, matching provider names, and resource kind (scholarly metadata, preprint metadata, or software repository). Different provider records are not automatically independent corroboration: duplicate metadata, shared underlying sources, and title collisions require human inspection.

## Run

```bash
python -m agent.research_scoring --input discovered-resources.jsonl --output ranked-resources.json
```

The scorer reads only local JSONL; it makes no network requests and invokes no model. It does not open URLs, validate citations, inspect methods, identify researcher expertise, or infer endorsement. Human review remains mandatory before relying on a record or contacting anyone.
