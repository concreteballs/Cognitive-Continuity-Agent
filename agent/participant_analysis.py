"""Evidence-led, privacy-minimizing participant pattern triage."""
from __future__ import annotations
import argparse, json, re
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any

TECH = re.compile(r"\b(API|SDK|LLM|RAG|agent|inference|embedding|vector|latency|throughput|architecture|distributed|protocol|benchmark|training|deployment|compiler|kernel|database|model|tokenizer|transformer|gradient|memory|retrieval|evaluation|observability|orchestration)\b", re.I)
EVIDENCE = re.compile(r"https?://|\b(benchmark|experiment|measured|measurement|data|paper|doi|reproduction|reproducible|source|citation|metric|latency|throughput)\b", re.I)
IMPLEMENTATION = re.compile(r"\b(I built|we built|implemented|deployed|maintain|production|in production|our system|my system|we measured|I measured|we tested|I tested|maintainer|contributor)\b", re.I)
REASONING = re.compile(r"\b(however|although|trade-?off|failure mode|counterexample|because|therefore|constraint|limitation|assumption|alternative|in practice)\b", re.I)
CONNECTOR = re.compile(r"\b(organizer|organiser|moderator|maintainer|community lead|program chair|meetup|working group|chapter lead|founder)\b", re.I)

# These are the semantics of the public author field returned by each provider.
# Discourse search currently exposes last_poster_username, not a verified topic author;
# it is deliberately excluded from participant grouping.
AUTHOR_ATTRIBUTION = {
    "github_discussions": "discussion_or_issue_opener",
    "stackexchange": "question_owner",
    "hackernews": "story_submitter",
}

def features(text: str) -> dict[str, float]:
    s = text or ""
    words = re.findall(r"\b[\w+#.-]+\b", s)
    n = max(1, len(words))
    return {
        "technical_density": round(min(1.0, len(TECH.findall(s)) / max(4, n * .12)), 3),
        "evidence_orientation": round(min(1.0, len(EVIDENCE.findall(s)) / 3), 3),
        "implementation_language": round(min(1.0, len(IMPLEMENTATION.findall(s)) / 2), 3),
        "reasoning_structure": round(min(1.0, len(REASONING.findall(s)) / 3), 3),
        "substantive_length": round(min(1.0, n / 220), 3),
    }

def analyze(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        provider = str(row.get("provider", ""))
        author = (row.get("author") or "").strip()
        if author and provider in AUTHOR_ATTRIBUTION:
            groups[(provider, author)].append(row)

    result = []
    for (provider, author), items in groups.items():
        texts = [str(x.get("description") or "") for x in items]
        combined = "\n".join(texts)
        f = features(combined)
        topics = {str(x.get("query", "")) for x in items if x.get("query")}
        venues = {str(x.get("venue", "")) for x in items if x.get("venue")}
        replies = [x.get("reply_count") for x in items if isinstance(x.get("reply_count"), int)]
        connector_terms = len(CONNECTOR.findall(combined))

        breadth = min(1.0, len(topics) / 3)
        repeat = min(1.0, len(items) / 4)
        role_evidence = min(1.0, connector_terms / 2)
        # Replies belong to a thread, not necessarily to its author. They must
        # never increase the connector score or be treated as network reach.
        connector_score = 0.0 if len(items) < 2 and connector_terms == 0 else round(
            100 * (0.45 * breadth + 0.40 * repeat + 0.15 * role_evidence), 1
        )
        thread_activity = round(100 * min(1.0, median(replies) / 20), 1) if replies else 0.0
        expertise_score = round(100 * (0.30*f["technical_density"] + 0.25*f["evidence_orientation"] + 0.25*f["implementation_language"] + 0.15*f["reasoning_structure"] + 0.05*f["substantive_length"]), 1)
        relevance_score = round(100 * min(1.0, len(topics) / 3), 1)
        evidence_chars = sum(len(t) for t in texts)
        confidence = "low" if evidence_chars < 500 or len(items) < 3 else ("medium" if evidence_chars < 1800 or len(items) < 5 else "higher")
        result.append({
            "provider": provider,
            "public_author_label": author,
            "author_attribution": AUTHOR_ATTRIBUTION[provider],
            "posts_or_threads_seen": len(items),
            "query_breadth": len(topics),
            "venues_seen": sorted(venues),
            "expertise_style_score": expertise_score,
            "connector_signal_score": connector_score,
            "thread_activity_signal": thread_activity,
            "thread_activity_note": "Thread-level replies/comments only; not evidence of this author's activity, reach, or connections.",
            "topic_relevance_score": relevance_score,
            "style_features": f,
            "confidence": confidence,
            "evidence_urls": sorted({str(x.get("url")) for x in items if x.get("url")}),
            "interpretation": "Heuristic triage only. Public writing patterns and role terms are leads for manual review, not proof of identity, expertise, seniority, authority, or connections.",
            "limitations": [
                "Search-result snippets are incomplete",
                "provider author fields have different meanings",
                "thread reply counts are not attributed to the author",
                "Discourse last-poster labels are excluded until topic-author attribution is verified",
                "no cross-platform identity matching",
                "no private or inferred personal data"
            ]
        })
    return sorted(result, key=lambda x: (x["connector_signal_score"], x["expertise_style_score"]), reverse=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True); p.add_argument("--output", required=True)
    a = p.parse_args()
    rows = [json.loads(line) for line in Path(a.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    Path(a.output).write_text(json.dumps({"schema_version":2,"scoring_version":2,"participants":analyze(rows)}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main()
