"""Transparent heuristic ranking for discovered research-resource metadata.

Scores topical fit and freshness; it is not a credibility or truth score.
"""
from __future__ import annotations
import argparse, json, re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STOPWORDS = {"about", "after", "agent", "agents", "and", "artificial", "for", "from", "into", "model", "models", "research", "the", "with", "using", "based"}
PROVIDER_KIND = {"crossref": "scholarly_metadata", "arxiv": "preprint_metadata", "github": "software_repository"}

def tokens(value: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", value.casefold()) if len(t) > 2 and t not in STOPWORDS}

def title_key(value: str) -> str:
    return " ".join(sorted(tokens(value)))

def recency_points(value: str, now: datetime) -> int:
    if not value: return 0
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if date.tzinfo is None: date = date.replace(tzinfo=timezone.utc)
        days = max(0, (now - date.astimezone(timezone.utc)).days)
    except ValueError: return 0
    return 15 if days <= 365 else 10 if days <= 3 * 365 else 5 if days <= 5 * 365 else 0

def rank_records(records: list[dict[str, Any]], now: datetime | None = None) -> list[dict[str, Any]]:
    now = now or datetime.now(timezone.utc)
    groups: dict[str, set[str]] = defaultdict(set)
    for row in records:
        key = title_key(str(row.get("title", "")))
        if key: groups[key].add(str(row.get("provider", "")))
    ranked = []
    for row in records:
        query_terms, title_terms = tokens(str(row.get("query", ""))), tokens(str(row.get("title", "")))
        body_terms = tokens(str(row.get("description", "")))
        if query_terms:
            title_match = len(query_terms & title_terms) / len(query_terms)
            body_match = len(query_terms & body_terms) / len(query_terms)
            relevance = round(70 * title_match + 30 * body_match)
        else: relevance = 0
        fresh = recency_points(str(row.get("published", "")), now)
        providers = sorted(p for p in groups.get(title_key(str(row.get("title", ""))), set()) if p)
        corroboration = min(10, max(0, (len(providers) - 1) * 5))
        ranked.append({**row, "ranking": {
            "score": min(100, relevance + fresh + corroboration),
            "topical_relevance": relevance, "recency": fresh,
            "cross_provider_match": corroboration, "matching_providers": providers,
            "provider_kind": PROVIDER_KIND.get(str(row.get("provider", "")), "unknown"),
            "interpretation": "triage_only_not_a_credibility_or_truth_rating",
        }})
    ranked.sort(key=lambda x: (-x["ranking"]["score"], str(x.get("title", "")).casefold(), str(x.get("provider", ""))))
    return ranked

def rank_jsonl(input_path: str | Path, output_path: str | Path) -> dict[str, int]:
    source, target = Path(input_path), Path(output_path)
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    if any(not isinstance(row, dict) for row in rows): raise ValueError("Every JSONL line must contain an object.")
    ranked = rank_records(rows)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"schema_version": 1, "purpose": "candidate_triage_only",
        "warning": "Heuristic ranking does not verify sources, methods, authorship, or truth.",
        "record_count": len(ranked), "records": ranked}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"record_count": len(ranked), "ranked_count": len(ranked)}

def main() -> int:
    parser = argparse.ArgumentParser(description="Rank discovered metadata for human triage.")
    parser.add_argument("--input", required=True, help="Input discovery JSONL.")
    parser.add_argument("--output", required=True, help="Output ranked JSON.")
    args = parser.parse_args()
    print(json.dumps(rank_jsonl(args.input, args.output), ensure_ascii=False))
    return 0

if __name__ == "__main__": raise SystemExit(main())
