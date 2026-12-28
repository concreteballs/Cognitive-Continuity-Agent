# Open research source collector

## What it does

`agent/research_sources.py` is a standalone RSS/Atom collector for technical and scientific sources that publish feeds for public distribution. It stores feed metadata (title, link, short summary, publication date, source and collection timestamp) as local JSONL. It does not download full articles, join private groups, scrape social conversations, or send content to an AI service.

The module is intentionally not registered as a worker tool and is not run in GitHub Actions. This keeps network collection separate from the deterministic task worker and prevents research content from entering the public repository's task/state history.

## Guardrails

- HTTPS feeds only.
- Each feed host must be explicitly allowlisted in the local config; redirects outside that host are rejected.
- At most 20 configured feeds, 100 entries per feed, and 2 MB per feed response.
- At least two seconds between feed requests.
- Feed metadata only; no full-page crawling.
- Output and configuration must be outside the Git repository.
- Respect each publisher's terms, copyright notices, robots guidance where applicable, and rate limits. A public URL is not blanket permission for every reuse.
- The collector does not provide Telegram group scraping or any consent bypass.

These are engineering limits, not legal thresholds or a declaration that every feed permits every downstream use.

## Local setup

Python 3.11+; no third-party dependencies.

Create a local JSON config outside the repository:

```json
{
  "schema_version": 1,
  "feeds": [
    {
      "name": "Example research feed",
      "url": "https://example.org/feed.xml",
      "allowed_hosts": ["example.org"]
    }
  ]
}
```

Replace the example with feed URLs whose terms permit your intended collection and research use. Run:

```bash
python -m agent.research_sources --config /private/path/feeds.json
```

The default output is `~/.local/share/cognitive-continuity-agent/research-feed.jsonl`. Override with `--output` to choose another private path.

## Current limitation

This first adapter collects from a known feed list; it does not yet discover new feeds automatically. The next safe extension is a discovery layer using publisher-provided directories and official APIs (for example, scholarly metadata APIs and public code-hosting APIs), recording each source's terms and access method before enabling collection.
