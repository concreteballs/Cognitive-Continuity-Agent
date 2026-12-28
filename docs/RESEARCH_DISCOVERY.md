# Automatic research resource discovery

## Purpose

`agent/research_discovery.py` searches official public metadata APIs for scholarly works and software repositories. It discovers *candidate resources*; it does not decide that a result is trustworthy, read full papers, crawl websites, scrape social conversations, or contact authors.

Initial providers:
- Crossref Works API — bibliographic records, DOI links, titles, authors, dates, and work type.
- arXiv export API — preprint metadata and abstracts.
- GitHub Search API — public repository names, descriptions, owners, update dates, and links.

Each record stores the query, provider, result type, title, URL, short description/abstract, author/owner labels, publication/update date, provider documentation/terms link, and discovery timestamp. Results are appended as local JSONL and deduplicated within each run.

## Run locally

Requires Python 3.11+ and no third-party packages. Keep both configuration and results outside this public repository.

Example config:

```json
{
  "schema_version": 1,
  "queries": [
    "\"AI memory\" agent",
    "\"cognitive continuity\"",
    "\"model state\" migration",
    "\"persistent memory\" LLM",
    "\"AI consciousness\" measurement"
  ],
  "providers": ["crossref", "arxiv", "github"],
  "per_query": 5
}
```

Run:

```bash
python -m agent.research_discovery --config /private/path/discovery.json
```

Default output: `~/.local/share/cognitive-continuity-agent/discovered-resources.jsonl`.

## Limits and interpretation

- Up to 12 configured queries and 20 results per provider/query.
- Minimum 3 seconds between API requests; no parallel request fan-out.
- Responses capped at 3 MB; request timeout 20 seconds.
- HTTP 429 stops the run; no proxy rotation, account rotation, or retry evasion.
- Only fixed official API endpoints are called; result URLs are recorded, not fetched.
- Search results are candidates, not proof of quality, relevance, authorship, or endorsement.
- API access does not grant rights to republish full texts or reuse content without checking the provider/publisher terms.
- No AI API key is required; this module does not invoke an LLM.

## Next stages

1. Add discovery of specialist forums, laboratories, and researcher profile pages using their official search interfaces/APIs.
2. Add source scoring based on topical relevance, primary-source status, recency, and independent corroboration.
3. Convert selected records into the existing research-bundle schema for the offline evidence review.
4. Add a human-reviewed contact dossier; do not send messages automatically.
