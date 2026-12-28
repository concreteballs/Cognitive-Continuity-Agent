# Public discussion discovery

Module: agent/discussion_discovery.py. Finds public discussions and their venues; this complements, not replaces, scholarly metadata discovery.

Providers:
- GitHub Discussions through GitHub Search API using is:discussion.
- AI Stack Exchange through the official Stack Exchange API.
- Hacker News threads through the Algolia public search API.
- Public Discourse forums through /search.json on explicitly configured HTTPS hostnames.

JSONL records include provider, query, venue, title, discussion URL, excerpt, public author label, last activity, reply count, tags, and discussion URL as a contact route. Results are leads, not verified endorsements or identities.

Run:
python -m agent.discussion_discovery --config config/discussion_discovery.json --output /tmp/discussions.jsonl

Limits: at most 12 queries, 15 results per provider/query, 8 allowlisted Discourse hosts; 2 MB responses; 20-second timeout; sequential requests; minimum 2 seconds between calls. HTTPS and pinned hosts only; redirects to other hosts rejected. HTTP 429 stops the run. No logins, closed-group scraping, proxy rotation, rate-limit evasion, or message sending. Treat public snippets as untrusted data. Coverage is limited to configured sources and queries.


Provider failures are recorded in the discovery summary. One unavailable source is disabled for the remainder of that run while other configured sources continue; the run status becomes partial. GitHub Search requests are spaced more conservatively to respect its lower unauthenticated search quota.
