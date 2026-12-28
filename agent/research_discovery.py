"""Discover public research papers and code repositories via official APIs.

This module discovers source metadata; it does not download papers, crawl pages,
scrape conversations, or invoke an LLM. Output must remain outside this repo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USER_AGENT = "CognitiveContinuityResearchDiscovery/0.1 (https://github.com/concreteballs/Cognitive-Continuity-Agent)"
API_ENDPOINTS = {
    "crossref": "https://api.crossref.org/works",
    "arxiv": "https://export.arxiv.org/api/query",
    "github": "https://api.github.com/search/repositories",
}
TERMS_URLS = {
    "crossref": "https://www.crossref.org/documentation/retrieve-metadata/rest-api/",
    "arxiv": "https://info.arxiv.org/help/api/",
    "github": "https://docs.github.com/en/rest/search/search",
}
MAX_QUERIES = 12
MAX_RESULTS = 20
MAX_RESPONSE_BYTES = 3_000_000
MIN_REQUEST_INTERVAL = 3.0
TIMEOUT = 20


class DiscoveryError(ValueError):
    """Invalid discovery config or API response."""


def validate_config(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or set(data) != {"schema_version", "queries", "providers", "per_query"}:
        raise DiscoveryError("Config must contain exactly schema_version, queries, providers, per_query.")
    if data["schema_version"] != 1:
        raise DiscoveryError("Unsupported discovery config schema_version.")
    queries = data["queries"]
    providers = data["providers"]
    per_query = data["per_query"]
    if not isinstance(queries, list) or not 1 <= len(queries) <= MAX_QUERIES:
        raise DiscoveryError(f"Configure 1 to {MAX_QUERIES} search queries.")
    if any(not isinstance(q, str) or not q.strip() or len(q) > 240 for q in queries):
        raise DiscoveryError("Every query must be a non-empty string up to 240 characters.")
    if len({q.strip().casefold() for q in queries}) != len(queries):
        raise DiscoveryError("Duplicate search queries are not allowed.")
    if not isinstance(providers, list) or not providers or any(p not in API_ENDPOINTS for p in providers):
        raise DiscoveryError(f"providers must be selected from {sorted(API_ENDPOINTS)}.")
    if len(set(providers)) != len(providers):
        raise DiscoveryError("Duplicate providers are not allowed.")
    if not isinstance(per_query, int) or isinstance(per_query, bool) or not 1 <= per_query <= MAX_RESULTS:
        raise DiscoveryError(f"per_query must be an integer from 1 to {MAX_RESULTS}.")
    return {"queries": [q.strip() for q in queries], "providers": providers, "per_query": per_query}


def _get_json(url: str, accept: str = "application/json") -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    expected_host = urllib.parse.urlparse(url).hostname
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            final = urllib.parse.urlparse(response.geturl())
            if final.scheme != "https" or final.hostname != expected_host:
                raise DiscoveryError("API redirected outside its official HTTPS host.")
            payload = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise DiscoveryError("Provider rate limit reached; stop and retry later.") from exc
        raise DiscoveryError(f"Provider returned HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise DiscoveryError(f"Provider request failed: {exc.reason}") from exc
    if len(payload) > MAX_RESPONSE_BYTES:
        raise DiscoveryError("API response exceeds the 3 MB safety limit.")
    try:
        return json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return payload


def _text(value: Any, limit: int = 1200) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:limit]


def _record(provider: str, query: str, title: str, url: str, description: str,
            authors: list[str], published: str, resource_type: str, external_id: str) -> dict[str, Any]:
    key = f"{provider}\n{external_id or url}"
    return {
        "record_id": hashlib.sha256(key.encode("utf-8")).hexdigest(),
        "provider": provider,
        "query": query,
        "resource_type": resource_type,
        "title": _text(title, 500),
        "url": url,
        "description": _text(description),
        "authors": [_text(a, 160) for a in authors[:20] if _text(a, 160)],
        "published": _text(published, 80),
        "provider_terms": TERMS_URLS[provider],
        "discovered_at": datetime.now(timezone.utc).isoformat(),
    }


def _crossref(query: str, limit: int) -> list[dict[str, Any]]:
    url = API_ENDPOINTS["crossref"] + "?" + urllib.parse.urlencode({
        "query.bibliographic": query, "rows": limit, "select": "DOI,title,author,published,URL,type"
    })
    data = _get_json(url)
    try:
        items = data["message"]["items"]
    except (TypeError, KeyError) as exc:
        raise DiscoveryError("Unexpected Crossref response schema.") from exc
    output = []
    for item in items[:limit]:
        title = (item.get("title") or [""])[0]
        authors = [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in item.get("author", [])]
        date_parts = item.get("published", {}).get("date-parts", [[]])[0]
        published = "-".join(str(x) for x in date_parts) if date_parts else ""
        output.append(_record("crossref", query, title, item.get("URL", ""), "", authors,
                              published, item.get("type", "work"), item.get("DOI", "")))
    return output


def _arxiv(query: str, limit: int) -> list[dict[str, Any]]:
    url = API_ENDPOINTS["arxiv"] + "?" + urllib.parse.urlencode({
        "search_query": f"all:{query}", "start": 0, "max_results": limit,
        "sortBy": "relevance", "sortOrder": "descending"
    })
    payload = _get_json(url, "application/atom+xml")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise DiscoveryError("Invalid arXiv Atom response.") from exc
    output = []
    for entry in root:
        if entry.tag.rsplit("}", 1)[-1] != "entry":
            continue
        def child(tag: str) -> str:
            node = next((x for x in entry if x.tag.rsplit("}", 1)[-1] == tag), None)
            return node.text if node is not None and node.text else ""
        link_node = next((x for x in entry if x.tag.rsplit("}", 1)[-1] == "id"), None)
        authors = []
        for author_node in entry:
            if author_node.tag.rsplit("}", 1)[-1] == "author":
                name_node = next((child_node for child_node in author_node if child_node.tag.rsplit("}", 1)[-1] == "name"), None)
                if name_node is not None and name_node.text:
                    authors.append(name_node.text)
        output.append(_record("arxiv", query, child("title"), child("id") or (link_node.text if link_node is not None else ""),
                              child("summary"), authors, child("published"), "preprint", child("id")))
        if len(output) >= limit:
            break
    return output


def _github(query: str, limit: int) -> list[dict[str, Any]]:
    url = API_ENDPOINTS["github"] + "?" + urllib.parse.urlencode({
        "q": query, "sort": "updated", "order": "desc", "per_page": limit
    })
    data = _get_json(url, "application/vnd.github+json")
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise DiscoveryError("Unexpected GitHub Search API response schema.")
    output = []
    for item in data["items"][:limit]:
        output.append(_record(
            "github", query, item.get("full_name", ""), item.get("html_url", ""),
            item.get("description") or "", [item.get("owner", {}).get("login", "")],
            item.get("updated_at", ""), "repository", str(item.get("id", "")),
        ))
    return output


PROVIDERS = {"crossref": _crossref, "arxiv": _arxiv, "github": _github}


def discover(config: dict[str, Any], output: str | Path,
             request_interval: float = MIN_REQUEST_INTERVAL) -> dict[str, Any]:
    settings = validate_config(config)
    target = Path(output).expanduser().resolve()
    repo_root = Path(__file__).resolve().parents[1]
    if target == repo_root or repo_root in target.parents:
        raise DiscoveryError("Discovery output must be stored outside the Git repository.")
    target.parent.mkdir(parents=True, exist_ok=True)
    records: dict[str, dict[str, Any]] = {}
    provider_counts: dict[str, int] = {p: 0 for p in settings["providers"]}
    calls = 0
    for query in settings["queries"]:
        for provider in settings["providers"]:
            if calls:
                time.sleep(max(MIN_REQUEST_INTERVAL, request_interval))
            found = PROVIDERS[provider](query, settings["per_query"])
            calls += 1
            for record in found:
                records[record["record_id"]] = record
                provider_counts[provider] += 1
    with target.open("a", encoding="utf-8") as handle:
        for record in records.values():
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    return {
        "status": "completed", "unique_records": len(records),
        "api_requests": calls, "provider_result_counts": provider_counts,
        "output": str(target), "queries": settings["queries"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover public papers and code repositories using official APIs.")
    parser.add_argument("--config", required=True, help="Local JSON discovery config outside the repository.")
    parser.add_argument("--output", help="Local JSONL output outside the repository.")
    args = parser.parse_args()
    config_path = Path(args.config).expanduser().resolve()
    if not config_path.is_file():
        parser.error("Discovery config file does not exist.")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        result = discover(config, args.output or (Path.home() / ".local/share/cognitive-continuity-agent/discovered-resources.jsonl"))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, DiscoveryError) as exc:
        print(f"Research discovery stopped: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
