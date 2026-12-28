"""Public discussion discovery using official/public APIs; no login, crawling, or messaging."""
from __future__ import annotations
import argparse, hashlib, json, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

UA = "CognitiveContinuityDiscussionDiscovery/0.1 (https://github.com/concreteballs/Cognitive-Continuity-Agent)"
MAX_Q, MAX_N, MAX_BYTES, TIMEOUT, INTERVAL = 12, 15, 2_000_000, 20, 2.0

class DiscoveryError(ValueError):
    pass

def validate_config(d: Any) -> dict[str, Any]:
    keys = {"schema_version", "queries", "providers", "per_query", "discourse_sites"}
    if not isinstance(d, dict) or set(d) != keys or d["schema_version"] != 1:
        raise DiscoveryError("Invalid config schema.")
    q, p, sites, n = d["queries"], d["providers"], d["discourse_sites"], d["per_query"]
    if not isinstance(q, list) or not 1 <= len(q) <= MAX_Q or any(not isinstance(x, str) or not x.strip() or len(x) > 180 for x in q):
        raise DiscoveryError("Configure 1..12 non-empty queries (max 180 chars).")
    if len({x.strip().casefold() for x in q}) != len(q):
        raise DiscoveryError("Duplicate queries.")
    allowed = {"github_discussions", "stackexchange", "hackernews", "discourse"}
    if not isinstance(p, list) or not p or len(set(p)) != len(p) or any(x not in allowed for x in p):
        raise DiscoveryError("Invalid provider list.")
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= MAX_N:
        raise DiscoveryError("per_query must be 1..15.")
    if not isinstance(sites, list) or len(sites) > 8:
        raise DiscoveryError("At most 8 Discourse hostnames are allowed.")
    for host in sites:
        if not isinstance(host, str) or urllib.parse.urlparse("https://" + host).hostname != host or any(x in host for x in "/:@?#") or host.startswith("www."):
            raise DiscoveryError("Discourse sites must be bare hostnames.")
    if len(set(sites)) != len(sites):
        raise DiscoveryError("Duplicate Discourse sites.")
    return {"queries": [x.strip() for x in q], "providers": p, "per_query": n, "discourse_sites": sites}

def get_json(url: str, host: str) -> Any:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != host:
        raise DiscoveryError("Request outside pinned HTTPS host.")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            final = urllib.parse.urlparse(res.geturl())
            if final.scheme != "https" or final.hostname != host:
                raise DiscoveryError("Redirect outside pinned host.")
            body = res.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise DiscoveryError("Rate limit reached; stop and retry later.") from e
        raise DiscoveryError(f"Provider HTTP {e.code}.") from e
    except urllib.error.URLError as e:
        raise DiscoveryError(f"Provider request failed: {e.reason}") from e
    if len(body) > MAX_BYTES:
        raise DiscoveryError("Response exceeds 2 MB.")
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise DiscoveryError("Invalid JSON response.") from e

def clean(v: Any, limit: int = 800) -> str:
    return " ".join(v.replace("<", " ").replace(">", " ").split())[:limit] if isinstance(v, str) else ""

def record(provider, query, kind, title, url, venue, description="", author="", activity="", replies=None, tags=None):
    return {
        "record_id": hashlib.sha256(f"{provider}\n{url}".encode()).hexdigest(),
        "provider": provider, "query": query, "record_type": kind,
        "venue": clean(venue, 200), "title": clean(title, 400), "url": url,
        "description": clean(description), "author": clean(author, 160),
        "last_activity": clean(activity, 80),
        "reply_count": replies if isinstance(replies, int) else None,
        "tags": [clean(x, 80) for x in (tags or [])[:12]],
        "contact_route": url, "discovered_at": datetime.now(timezone.utc).isoformat()
    }

def github_discussions(query, limit):
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode({"q": query + " is:discussion", "sort": "updated", "order": "desc", "per_page": limit})
    data = get_json(url, "api.github.com")
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise DiscoveryError("Unexpected GitHub search response.")
    rows = []
    for x in data["items"][:limit]:
        parts = x.get("repository_url", "").rstrip("/").split("/")[-2:]
        venue = "/".join(parts) if len(parts) == 2 else "GitHub"
        rows.append(record("github_discussions", query, "discussion", x.get("title"), x.get("html_url"), venue,
            x.get("body"), x.get("user", {}).get("login"), x.get("updated_at"), x.get("comments"),
            [z.get("name", "") for z in x.get("labels", []) if isinstance(z, dict)]))
    return rows

def stackexchange(query, limit):
    url = "https://api.stackexchange.com/2.3/search/advanced?" + urllib.parse.urlencode({"site":"ai","q":query,"sort":"activity","order":"desc","pagesize":limit,"filter":"withbody"})
    data = get_json(url, "api.stackexchange.com")
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise DiscoveryError("Unexpected Stack Exchange response.")
    rows = []
    for x in data["items"][:limit]:
        stamp = x.get("last_activity_date", 0)
        activity = datetime.fromtimestamp(stamp, timezone.utc).isoformat() if stamp else ""
        rows.append(record("stackexchange", query, "question", x.get("title"), x.get("link"), "AI Stack Exchange",
            x.get("body"), x.get("owner", {}).get("display_name"), activity, x.get("answer_count"), x.get("tags")))
    return rows

def hackernews(query, limit):
    url = "https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode({"query":query,"tags":"story","hitsPerPage":limit})
    data = get_json(url, "hn.algolia.com")
    if not isinstance(data, dict) or not isinstance(data.get("hits"), list):
        raise DiscoveryError("Unexpected Hacker News response.")
    rows = []
    for x in data["hits"][:limit]:
        link = "https://news.ycombinator.com/item?id=" + str(x.get("objectID", ""))
        rows.append(record("hackernews", query, "thread", x.get("title"), link, "Hacker News",
            x.get("story_text"), x.get("author"), x.get("updated_at", x.get("created_at")), x.get("num_comments")))
    return rows

def discourse(query, limit, host):
    url = f"https://{host}/search.json?" + urllib.parse.urlencode({"q": query})
    data = get_json(url, host)
    topics = data.get("topics", []) if isinstance(data, dict) else []
    if not isinstance(topics, list):
        raise DiscoveryError(f"Unexpected Discourse response from {host}.")
    rows = []
    for x in topics[:limit]:
        tid = x.get("id")
        if not isinstance(tid, int):
            continue
        slug = urllib.parse.quote(str(x.get("slug", "")), safe="-")
        link = f"https://{host}/t/{slug}/{tid}"
        rows.append(record("discourse", query, "topic", x.get("title"), link, host,
            x.get("excerpt"), x.get("last_poster_username"), x.get("last_posted_at", x.get("created_at")),
            x.get("posts_count"), x.get("tags")))
    return rows

PROVIDERS = {"github_discussions": github_discussions, "stackexchange": stackexchange, "hackernews": hackernews}

def discover(config, output, request_interval=INTERVAL):
    cfg = validate_config(config)
    target = Path(output).expanduser().resolve()
    root = Path(__file__).resolve().parents[1]
    if target == root or root in target.parents:
        raise DiscoveryError("Output must be outside the repository.")
    target.parent.mkdir(parents=True, exist_ok=True)
    found, counts, calls, errors, disabled = {}, {p: 0 for p in cfg["providers"]}, 0, [], set()
    for query in cfg["queries"]:
        for provider in cfg["providers"]:
            sites = cfg["discourse_sites"] if provider == "discourse" else [None]
            for host in sites:
                source_key = f"{provider}:{host}" if host else provider
                if source_key in disabled:
                    continue
                if calls:
                    # GitHub Search API has a lower unauthenticated search quota.
                    delay = max(6.5, request_interval) if provider == "github_discussions" else max(INTERVAL, request_interval)
                    time.sleep(delay)
                try:
                    rows = discourse(query, cfg["per_query"], host) if provider == "discourse" else PROVIDERS[provider](query, cfg["per_query"])
                except DiscoveryError as exc:
                    errors.append({"source": source_key, "query": query, "error": str(exc)})
                    disabled.add(source_key)
                    continue
                calls += 1
                counts[provider] += len(rows)
                for row in rows:
                    found[row["record_id"]] = row
    with target.open("w", encoding="utf-8") as f:
        for row in found.values():
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    status = "completed" if not errors else ("partial" if found else "failed")
    return {"status":status,"unique_records":len(found),"api_requests":calls,
            "provider_result_counts":counts,"provider_errors":errors,
            "queries":cfg["queries"],"discourse_sites":cfg["discourse_sites"],"output":str(target)}

def main():
    parser = argparse.ArgumentParser(description="Discover public discussion venues and threads.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        print(json.dumps(discover(cfg, args.output), ensure_ascii=False, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, DiscoveryError) as e:
        print(f"Discussion discovery stopped: {e}")
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
