"""Offline research-bundle validator and evidence-map generator.

This module does not browse the web or invent evidence. It structures supplied
sources, claims, counterclaims, gaps, and limitations into an auditable report.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCHEMA_VERSION = 1
CLAIM_TYPES = {"fact", "interpretation", "hypothesis", "unknown"}
RELATIONS = {"supports", "contradicts", "qualifies"}
SOURCE_TYPES = {"primary", "secondary", "tertiary", "dataset", "other"}
MAX_SOURCES = 100
MAX_CLAIMS = 200
MAX_EVIDENCE = 500
MAX_TEXT = 8000


class ResearchInputError(ValueError):
    """Raised when a research bundle is structurally unsafe or invalid."""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _short_text(value: Any, field: str, required: bool = True) -> str:
    if not isinstance(value, str) or (required and not value.strip()) or len(value) > MAX_TEXT:
        raise ResearchInputError(f"{field} must be a {'non-empty ' if required else ''}string up to {MAX_TEXT} characters.")
    return value.strip()


def validate_url(value: Any) -> str:
    url = _short_text(value, "source.url")
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
        raise ResearchInputError("source.url must be an absolute http(s) URL without embedded credentials.")
    return url


def validate_bundle(bundle: Any) -> list[str]:
    """Validate schema and references. Return normalized errors; never fetch URLs."""
    errors: list[str] = []
    if not isinstance(bundle, dict):
        return ["Research bundle root must be a JSON object."]
    if bundle.get("schema_version") != SCHEMA_VERSION:
        errors.append("Unsupported or missing schema_version.")
    if not isinstance(bundle.get("research_id"), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", bundle.get("research_id", "")):
        errors.append("research_id has invalid format.")
    if not isinstance(bundle.get("question"), str) or not bundle.get("question", "").strip() or len(bundle.get("question", "")) > 2000:
        errors.append("question must be a non-empty string up to 2000 characters.")
    sources = bundle.get("sources")
    claims = bundle.get("claims")
    if not isinstance(sources, list) or len(sources) > MAX_SOURCES:
        errors.append(f"sources must be a list of at most {MAX_SOURCES} entries.")
        sources = []
    if not isinstance(claims, list) or len(claims) > MAX_CLAIMS:
        errors.append(f"claims must be a list of at most {MAX_CLAIMS} entries.")
        claims = []
    source_ids: set[str] = set()
    claim_ids: set[str] = set()
    for i, source in enumerate(sources):
        prefix = f"sources[{i}]"
        if not isinstance(source, dict):
            errors.append(f"{prefix} must be an object.")
            continue
        sid = source.get("source_id")
        if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", sid):
            errors.append(f"{prefix}.source_id has invalid format.")
        elif sid in source_ids:
            errors.append(f"Duplicate source_id: {sid}")
        else:
            source_ids.add(sid)
        try:
            validate_url(source.get("url"))
            _short_text(source.get("title"), f"{prefix}.title")
            if source.get("source_type") not in SOURCE_TYPES:
                errors.append(f"{prefix}.source_type must be one of {sorted(SOURCE_TYPES)}.")
            date = source.get("published_at")
            if date is not None:
                if not isinstance(date, str):
                    raise ValueError()
                datetime.fromisoformat(date.replace("Z", "+00:00"))
        except (ResearchInputError, ValueError) as exc:
            errors.append(str(exc) if isinstance(exc, ResearchInputError) else f"{prefix}.published_at must be ISO-8601.")
    evidence_count = 0
    for i, claim in enumerate(claims):
        prefix = f"claims[{i}]"
        if not isinstance(claim, dict):
            errors.append(f"{prefix} must be an object.")
            continue
        cid = claim.get("claim_id")
        if not isinstance(cid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", cid):
            errors.append(f"{prefix}.claim_id has invalid format.")
        elif cid in claim_ids:
            errors.append(f"Duplicate claim_id: {cid}")
        else:
            claim_ids.add(cid)
        if claim.get("claim_type") not in CLAIM_TYPES:
            errors.append(f"{prefix}.claim_type must be one of {sorted(CLAIM_TYPES)}.")
        try:
            _short_text(claim.get("statement"), f"{prefix}.statement")
        except ResearchInputError as exc:
            errors.append(str(exc))
        evidence = claim.get("evidence", [])
        if not isinstance(evidence, list):
            errors.append(f"{prefix}.evidence must be a list.")
            continue
        evidence_count += len(evidence)
        for j, item in enumerate(evidence):
            ep = f"{prefix}.evidence[{j}]"
            if not isinstance(item, dict):
                errors.append(f"{ep} must be an object.")
                continue
            if item.get("source_id") not in source_ids:
                errors.append(f"{ep} references an unknown source_id.")
            if item.get("relation") not in RELATIONS:
                errors.append(f"{ep}.relation must be one of {sorted(RELATIONS)}.")
            try:
                _short_text(item.get("excerpt"), f"{ep}.excerpt")
            except ResearchInputError as exc:
                errors.append(str(exc))
    if evidence_count > MAX_EVIDENCE:
        errors.append(f"Total evidence entries exceed {MAX_EVIDENCE}.")
    return errors


def build_review(bundle: dict[str, Any]) -> dict[str, Any]:
    errors = validate_bundle(bundle)
    if errors:
        raise ResearchInputError("; ".join(errors))
    source_by_id = {s["source_id"]: s for s in bundle["sources"]}
    claim_reviews = []
    gaps = []
    contradictions = []
    for claim in bundle["claims"]:
        evidence = claim.get("evidence", [])
        supports = [e for e in evidence if e["relation"] == "supports"]
        contradicts = [e for e in evidence if e["relation"] == "contradicts"]
        qualifies = [e for e in evidence if e["relation"] == "qualifies"]
        referenced_sources = sorted({e["source_id"] for e in evidence})
        source_types = sorted({source_by_id[sid]["source_type"] for sid in referenced_sources})
        if not evidence:
            gaps.append({"claim_id": claim["claim_id"], "reason": "No linked evidence supplied."})
        elif not supports and not contradicts and not qualifies:
            gaps.append({"claim_id": claim["claim_id"], "reason": "No classifiable evidence."})
        if supports and contradicts:
            contradictions.append({
                "claim_id": claim["claim_id"],
                "supporting_evidence_count": len(supports),
                "contradicting_evidence_count": len(contradicts),
                "note": "Evidence points in opposing directions; do not collapse into a single conclusion.",
            })
        claim_reviews.append({
            "claim_id": claim["claim_id"],
            "claim_type": claim["claim_type"],
            "statement": claim["statement"],
            "evidence_counts": {
                "supports": len(supports),
                "contradicts": len(contradicts),
                "qualifies": len(qualifies),
            },
            "source_ids": referenced_sources,
            "source_types": source_types,
            "assessment": (
                "mixed_evidence" if supports and contradicts else
                "counterevidence_present" if contradicts else
                "qualified" if qualifies else
                "support_references_present" if supports else
                "unsupported"
            ),
        })
    unused_sources = sorted(set(source_by_id) - {
        e["source_id"] for claim in bundle["claims"] for e in claim.get("evidence", [])
    })
    limitations = [
        "This is a structural evidence review, not an independent verification that sources or quotations are authentic.",
        "URLs are recorded but not fetched; publication dates, authorship, and source contents require external checking.",
        "A source classification is supplied metadata, not an automatic credibility score.",
        "The number of citations does not establish truth; independence, methods, context, and contrary evidence require human review.",
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "research_id": bundle["research_id"],
        "question": bundle["question"],
        "generated_at": utc_now(),
        "status": "needs_review" if gaps or contradictions else "structured",
        "source_count": len(bundle["sources"]),
        "claim_count": len(bundle["claims"]),
        "claim_reviews": claim_reviews,
        "contradictions": contradictions,
        "evidence_gaps": gaps,
        "unused_sources": unused_sources,
        "limitations": limitations,
        "next_steps": [
            "Open and verify each source; confirm its date, authorship, and relevant passage.",
            "Add primary sources where available and independent corroboration where needed.",
            "Search deliberately for counterarguments and evidence that would falsify each hypothesis.",
            "Revise claim classifications only when the evidence and reasoning justify the change.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a research bundle and generate an evidence map.")
    parser.add_argument("--input", required=True, help="Path to a research bundle JSON file.")
    parser.add_argument("--out", default="research/reports", help="Output directory.")
    args = parser.parse_args(argv)
    try:
        bundle = json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = build_review(bundle)
    except (OSError, json.JSONDecodeError, ResearchInputError) as exc:
        print(f"Research review failed: {exc}", file=sys.stderr)
        return 2
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)
    path = output / f"{report['research_id']}-review.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
