import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.research_discovery import DiscoveryError, discover, validate_config, _crossref, _github


class ResearchDiscoveryTests(unittest.TestCase):
    def config(self):
        return {
            "schema_version": 1,
            "queries": ["AI memory continuity"],
            "providers": ["crossref", "github"],
            "per_query": 3,
        }

    def test_validates_bounded_config(self):
        self.assertEqual(validate_config(self.config())["per_query"], 3)

    def test_rejects_unknown_provider(self):
        cfg = self.config()
        cfg["providers"] = ["telegram"]
        with self.assertRaises(DiscoveryError):
            validate_config(cfg)

    def test_rejects_excessive_queries_and_result_limit(self):
        cfg = self.config()
        cfg["per_query"] = 21
        with self.assertRaises(DiscoveryError):
            validate_config(cfg)
        cfg = self.config()
        cfg["queries"] = [f"q{i}" for i in range(13)]
        with self.assertRaises(DiscoveryError):
            validate_config(cfg)

    @patch("agent.research_discovery._get_json")
    def test_crossref_normalizes_paper_metadata(self, get_json):
        get_json.return_value = {"message": {"items": [{
            "title": ["Cognitive continuity in agents"], "DOI": "10.1234/example",
            "URL": "https://doi.org/10.1234/example", "type": "journal-article",
            "author": [{"given": "Ada", "family": "Lovelace"}],
            "published": {"date-parts": [[2026, 12, 1]]}
        }]}}
        records = _crossref("cognitive continuity", 5)
        self.assertEqual(records[0]["title"], "Cognitive continuity in agents")
        self.assertEqual(records[0]["authors"], ["Ada Lovelace"])
        self.assertEqual(records[0]["published"], "2026-12-1")
        self.assertIn("crossref.org", records[0]["provider_terms"])

    @patch("agent.research_discovery._get_json")
    def test_github_normalizes_repository_metadata(self, get_json):
        get_json.return_value = {"items": [{
            "id": 42, "full_name": "example/agent-memory",
            "html_url": "https://github.com/example/agent-memory",
            "description": "Memory research", "updated_at": "2026-12-28T10:00:00Z",
            "owner": {"login": "example"}
        }]}
        record = _github("agent memory", 5)[0]
        self.assertEqual(record["resource_type"], "repository")
        self.assertEqual(record["authors"], ["example"])

    @patch("agent.research_discovery.PROVIDERS")
    def test_discovery_deduplicates_and_writes_local_jsonl(self, providers):
        providers.__getitem__.side_effect = lambda name: (lambda query, limit: [{
            "record_id": "same", "provider": name, "title": "A", "url": "https://example.org"
        }])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "found.jsonl"
            with patch("agent.research_discovery.time.sleep"):
                result = discover(self.config(), out, request_interval=0)
            rows = [json.loads(line) for line in out.read_text().splitlines()]
        self.assertEqual(result["api_requests"], 2)
        self.assertEqual(result["unique_records"], 1)
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
