import json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from agent.research_scoring import rank_records, rank_jsonl, title_key

class ResearchScoringTests(unittest.TestCase):
    def test_title_key_normalizes_word_order(self):
        self.assertEqual(title_key("Persistent Agent Memory"), title_key("Memory, persistent agent"))

    def test_relevance_freshness_and_cross_provider_match_are_explained(self):
        now = datetime(2026, 12, 28, tzinfo=timezone.utc)
        rows = [
            {"provider":"arxiv","query":"cognitive continuity memory","title":"Cognitive continuity and memory","description":"A study","published":"2026-10-01T00:00:00Z"},
            {"provider":"crossref","query":"cognitive continuity memory","title":"Cognitive continuity and memory","description":"","published":"2026-10-01"},
            {"provider":"github","query":"cognitive continuity memory","title":"Unrelated project","description":"","published":""},
        ]
        ranked = rank_records(rows, now)
        self.assertEqual(ranked[0]["ranking"]["matching_providers"], ["arxiv", "crossref"])
        self.assertEqual(ranked[0]["ranking"]["cross_provider_match"], 5)
        self.assertEqual(ranked[-1]["ranking"]["topical_relevance"], 0)
        self.assertEqual(ranked[0]["ranking"]["interpretation"], "triage_only_not_a_credibility_or_truth_rating")

    def test_jsonl_pipeline_writes_ranked_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, target = Path(tmp)/"in.jsonl", Path(tmp)/"ranked.json"
            source.write_text(json.dumps({"provider":"arxiv","query":"agent memory","title":"Agent memory systems","description":"","published":"2026-01-01"})+"\n", encoding="utf-8")
            result = rank_jsonl(source, target)
            data = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(result["record_count"], 1)
        self.assertEqual(data["purpose"], "candidate_triage_only")
        self.assertEqual(len(data["records"]), 1)

if __name__ == "__main__": unittest.main()
