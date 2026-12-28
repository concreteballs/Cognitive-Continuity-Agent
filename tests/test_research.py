import tempfile
import unittest
from pathlib import Path

from agent.research import ResearchInputError, build_review, validate_bundle


def bundle():
    return {
        "schema_version": 1,
        "research_id": "continuity-001",
        "question": "Which methods preserve runtime state during migration?",
        "sources": [
            {"source_id": "src-a", "title": "Primary technical paper", "url": "https://example.org/paper", "source_type": "primary", "published_at": "2025-01-10"},
            {"source_id": "src-b", "title": "Independent review", "url": "https://example.net/review", "source_type": "secondary"}
        ],
        "claims": [
            {"claim_id": "claim-a", "claim_type": "fact", "statement": "Method A supports checkpoint restore.", "evidence": [
                {"source_id": "src-a", "relation": "supports", "excerpt": "The system serializes runtime state."},
                {"source_id": "src-b", "relation": "qualifies", "excerpt": "Restore requires compatible runtime versions."}
            ]},
            {"claim_id": "claim-b", "claim_type": "hypothesis", "statement": "A live handoff can preserve all relevant process continuity.", "evidence": [
                {"source_id": "src-a", "relation": "supports", "excerpt": "A checkpoint can be restored."},
                {"source_id": "src-b", "relation": "contradicts", "excerpt": "Some device state is not portable."}
            ]},
            {"claim_id": "claim-c", "claim_type": "unknown", "statement": "Subjective continuity is preserved.", "evidence": []}
        ]
    }


class ResearchReviewTests(unittest.TestCase):
    def test_valid_bundle_builds_auditable_review(self):
        report = build_review(bundle())
        self.assertEqual(report["status"], "needs_review")
        self.assertEqual(report["source_count"], 2)
        self.assertEqual(report["claim_count"], 3)
        self.assertEqual(len(report["contradictions"]), 1)
        self.assertEqual(report["evidence_gaps"][0]["claim_id"], "claim-c")
        self.assertEqual(report["claim_reviews"][1]["assessment"], "mixed_evidence")

    def test_unknown_source_reference_is_rejected(self):
        item = bundle()
        item["claims"][0]["evidence"][0]["source_id"] = "missing"
        self.assertTrue(any("unknown source_id" in error for error in validate_bundle(item)))

    def test_duplicate_ids_are_rejected(self):
        item = bundle()
        item["sources"].append(dict(item["sources"][0]))
        self.assertTrue(any("Duplicate source_id" in error for error in validate_bundle(item)))

    def test_unsafe_url_is_rejected(self):
        item = bundle()
        item["sources"][0]["url"] = "javascript:alert(1)"
        self.assertTrue(any("absolute http(s)" in error for error in validate_bundle(item)))

    def test_credential_url_is_rejected(self):
        item = bundle()
        item["sources"][0]["url"] = "https://user:pass@example.org/private"
        self.assertTrue(any("without embedded credentials" in error for error in validate_bundle(item)))

    def test_malformed_root_is_rejected(self):
        self.assertTrue(validate_bundle([]))

    def test_no_evidence_is_not_presented_as_fact(self):
        item = bundle()
        report = build_review(item)
        claim = next(row for row in report["claim_reviews"] if row["claim_id"] == "claim-c")
        self.assertEqual(claim["assessment"], "unsupported")


if __name__ == "__main__":
    unittest.main()
