"""Bounded collector for explicitly allowlisted public RSS/Atom research feeds.

Standalone only: it is not registered as a worker tool and never runs in Actions.
It stores feed metadata (not full articles) in a local JSONL file.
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

USER_AGENT = "CognitiveContinuityResearchCollector/0.1 (+https://github.com/concreteballs/Cognitive-Continuity-Agent)"
MAX_FEEDS = 20
MAX_RESPONSE_BYTES = 2_000_000
MAX_ITEMS_PER_FEED = 100
MAX_TEXT_CHARS = 4_000
DEFAULT_TIMEOUT = 15
MIN_REQUEST_INTERVAL = 2.0


class FeedError(ValueError):
    """Invalid feed configuration or unsupported response."""


def _clean(value: str | None, limit: int = MAX_TEXT_CHARS) -> str:
    return " ".join((value or "").split())[:limit]


def validate_config(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, dict) or set(data) != {"schema_version", "feeds"}:
        raise FeedError("Config must contain exactly schema_version and feeds.")
    if data["schema_version"] != 1:
        raise FeedError("Unsupported feed config schema_version.")
    feeds = data["feeds"]
    if not isinstance(feeds, list) or not 1 <= len(feeds) <= MAX_FEEDS:
        raise FeedError(f"Configure 1 to {MAX_FEEDS} feeds.")
    checked = []
    seen = set()
    for i, feed in enumerate(feeds):
        if not isinstance(feed, dict) or set(feed) != {"name", "url", "allowed_hosts"}:
            raise FeedError(f"Feed {i} must contain exactly name, url, and allowed_hosts.")
        name, url, hosts = feed["name"], feed["url"], feed["allowed_hosts"]
        if not isinstance(name, str) or not name.strip() or len(name) > 160:
            raise FeedError(f"Feed {i}: invalid name.")
        if not isinstance(url, str) or len(url) > 2048:
            raise FeedError(f"Feed {i}: invalid URL.")
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise FeedError(f"Feed {name}: only credential-free HTTPS URLs are accepted.")
        if not isinstance(hosts, list) or not hosts or any(
            not isinstance(h, str) or not h or "/" in h or ":" in h for h in hosts
        ):
            raise FeedError(f"Feed {name}: allowed_hosts must be a non-empty hostname list.")
        normalized_hosts = {h.lower().rstrip(".") for h in hosts}
        host = parsed.hostname.lower().rstrip(".")
        if host not in normalized_hosts:
            raise FeedError(f"Feed {name}: URL host is not in allowed_hosts.")
        if url in seen:
            raise FeedError(f"Duplicate feed URL: {url}")
        seen.add(url)
        checked.append({"name": name, "url": url, "allowed_hosts": sorted(normalized_hosts)})
    return checked


def _request(url: str, allowed_hosts: set[str], timeout: int = DEFAULT_TIMEOUT) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            final = urllib.parse.urlparse(response.geturl())
            if final.scheme != "https" or (final.hostname or "").lower().rstrip(".") not in allowed_hosts:
                raise FeedError("Feed redirected outside its HTTPS host allowlist.")
            body = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.URLError as exc:
        raise FeedError(f"Feed request failed: {exc.reason}") from exc
    if len(body) > MAX_RESPONSE_BYTES:
        raise FeedError("Feed response exceeds the 2 MB safety limit.")
    return body


def parse_feed(xml_bytes: bytes, source_name: str, source_url: str, limit: int = MAX_ITEMS_PER_FEED) -> list[dict[str, Any]]:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise FeedError(f"Invalid RSS/Atom XML: {exc}") from exc
    items = []
    # RSS 2.0
    rss_items = root.findall("./channel/item")
    if rss_items:
        for node in rss_items[:limit]:
            title = _clean(node.findtext("title"))
            link = _clean(node.findtext("link"), 2048)
            summary = _clean(node.findtext("description"))
            published = _clean(node.findtext("pubDate"), 120)
            guid = _clean(node.findtext("guid"), 2048) or link or title
            items.append(_item(source_name, source_url, title, link, summary, published, guid))
        return items
    # Atom (namespace-independent)
    for node in list(root):
        if node.tag.rsplit("}", 1)[-1] != "entry":
            continue
        def child_text(tag: str) -> str:
            child = next((c for c in node if c.tag.rsplit("}", 1)[-1] == tag), None)
            return child.text if child is not None and child.text else ""
        link_node = next((c for c in node if c.tag.rsplit("}", 1)[-1] == "link" and c.attrib.get("rel", "alternate") == "alternate"), None)
        link = link_node.attrib.get("href", "") if link_node is not None else ""
        title = _clean(child_text("title"))
        summary = _clean(child_text("summary") or child_text("content"))
        published = _clean(child_text("published") or child_text("updated"), 120)
        guid = _clean(child_text("id"), 2048) or link or title
        items.append(_item(source_name, source_url, title, link, summary, published, guid))
        if len(items) >= limit:
            break
    if not items:
        raise FeedError("No RSS or Atom entries found.")
    return items


def _item(source_name: str, source_url: str, title: str, link: str, summary: str, published: str, guid: str) -> dict[str, Any]:
    if link:
        parsed = urllib.parse.urlparse(link)
        if parsed.scheme not in {"https", "http"} or not parsed.hostname:
            link = ""
    digest = hashlib.sha256((source_url + "\n" + guid).encode("utf-8")).hexdigest()
    return {
        "record_id": digest,
        "source_name": source_name,
        "feed_url": source_url,
        "title": title,
        "url": link,
        "summary": summary,
        "published": published,
        "collected_at": datetime.now(timezone.utc).isoformat(),
    }


def collect(config: dict[str, Any], output: str | Path, request_interval: float = MIN_REQUEST_INTERVAL) -> dict[str, Any]:
    feeds = validate_config(config)
    target = Path(output).expanduser().resolve()
    repo_root = Path(__file__).resolve().parents[1]
    if target == repo_root or repo_root in target.parents:
        raise ValueError("Collected research data must be stored outside the Git repository.")
    target.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    per_feed = []
    with target.open("a", encoding="utf-8") as handle:
        for index, feed in enumerate(feeds):
            if index:
                time.sleep(max(MIN_REQUEST_INTERVAL, request_interval))
            body = _request(feed["url"], set(feed["allowed_hosts"]))
            records = parse_feed(body, feed["name"], feed["url"])
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            total += len(records)
            per_feed.append({"source": feed["name"], "records": len(records)})
    return {"status": "completed", "records_added": total, "output": str(target), "feeds": per_feed}


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect metadata from explicitly allowlisted public RSS/Atom feeds.")
    parser.add_argument("--config", required=True, help="Local JSON feed allowlist.")
    parser.add_argument("--output", help="Local JSONL output outside the repository.")
    args = parser.parse_args()
    config_path = Path(args.config).expanduser().resolve()
    repo_root = Path(__file__).resolve().parents[1]
    if config_path == repo_root or repo_root in config_path.parents:
        parser.error("Feed config must be outside the Git repository.")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        result = collect(config, args.output or (Path.home() / ".local/share/cognitive-continuity-agent/research-feed.jsonl"))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, FeedError, ValueError) as exc:
        print(f"Research feed collector stopped: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
