"""Evidence-led, privacy-minimizing participant pattern triage."""
from __future__ import annotations
import argparse, json, re
from collections import defaultdict
from pathlib import Path
from typing import Any

TECH = re.compile(r"\b(API|SDK|LLM|RAG|agent|inference|embedding|vector|latency|throughput|architecture|distributed|protocol|benchmark|training|deployment|compiler|kernel|database|model|tokenizer|transformer|gradient|memory|retrieval|evaluation|observability|orchestration)\b", re.I)
EVIDENCE = re.compile(r"https?://|\b(benchmark|experiment|measured|measurement|data|paper|doi|reproduction|reproducible|source|citation|metric|latency|throughput)\b", re.I)
IMPLEMENTATION = re.compile(r"\b(I built|we built|implemented|deployed|maintain|production|in production|our system|my system|we measured|I measured|we tested|I tested|maintainer|contributor)\b", re.I)
REASONING = re.compile(r"\b(however|although|trade-?off|failure mode|counterexample|because|therefore|constraint|limitation|assumption|alternative|in practice)\b", re.I)
CONNECTOR = re.compile(r"\b(organizer|organiser|moderator|maintainer|community lead|program chair|meetup|working group|chapter lead|founder)\b", re.I)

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
        author = (row.get("author") or "").strip()
        if author:
            groups[(str(row.get("provider", "")), author)].append(row)
    result = []
    for (provider, author), items in groups.items():
        texts = [str(x.get("description") or "") for x in items]
        combined = "\n".join(texts)
        f = features(combined)
        topics = {str(x.get("query", "")) for x in items if x.get("query")}
        venues = {str(x.get("venue", "")) for x in items if x.get("venue")}
        replies = [x.get("reply_count") for x in items if isinstance(x.get("reply_count"), int)]
        connector_terms = len(CONNECTOR.findall(combined))
        breadth = min(1.0, len(topics) / 4)
        repeat = min(1.0, len(items) / 5)
        activity = min(1.0, (sum(replies) / max(1, len(replies))) / 20) if replies else 0.0
        connector_score = round(100 * (0.40*breadth + 0.25*repeat + 0.20*activity + 0.15*min(1.0, connector_terms/2)), 1)
        expertise_score = round(100 * (0.30*f["technical_density"] + 0.25*f["evidence_orientation"] + 0.25*f["implementation_language"] + 0.15*f["reasoning_structure"] + 0.05*f["substantive_length"]), 1)
        relevance_score = round(100 * min(1.0, len(topics) / 3), 1)
        evidence_chars = sum(len(t) for t in texts)
        confidence = "low" if evidence_chars < 500 or len(items) < 2 else ("medium" if evidence_chars < 1800 else "higher")
        result.append({
            "provider": provider, "public_author_label": author,
            "posts_or_threads_seen": len(items), "query_breadth": len(topics),
            "venues_seen": sorted(venues), "expertise_style_score": expertise_score,
            "connector_signal_score": connector_score, "topic_relevance_score": relevance_score,
            "style_features": f, "confidence": confidence,
            "evidence_urls": sorted({str(x.get("url")) for x in items if x.get("url")}),
            "interpretation": "Heuristic triage only. Style similarity is not identity, seniority, authority, or proof of connections.",
            "limitations": ["Search-result snippets are incomplete", "author attribution differs by provider", "no cross-platform identity matching", "no private or inferred personal data"]
        })
    return sorted(result, key=lambda x: (x["connector_signal_score"], x["expertise_style_score"]), reverse=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True); p.add_argument("--output", required=True)
    a = p.parse_args()
    rows = [json.loads(line) for line in Path(a.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    Path(a.output).write_text(json.dumps({"schema_version":1,"participants":analyze(rows)}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main()
