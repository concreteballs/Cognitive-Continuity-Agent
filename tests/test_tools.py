import tempfile
import unittest
from pathlib import Path

from agent.state import ensure_project_memory, TaskLedger
from agent.tools import execute_tool, tool_catalog


def bundle():
    return {
        "schema_version": 1,
        "research_id": "tool-test",
        "question": "Does the supplied evidence support the claim?",
        "sources": [
            {"source_id": "s1", "title": "Example source", "url": "https://example.org/source", "source_type": "primary"}
        ],
        "claims": [
            {"claim_id": "c1", "claim_type": "hypothesis", "statement": "A test claim.", "evidence": [
                {"source_id": "s1", "relation": "supports", "excerpt": "Example excerpt."}
            ]},
            {"claim_id": "c2", "claim_type": "unknown", "statement": "A claim with no evidence.", "evidence": []}
        ]
    }


class ToolRegistryTests(unittest.TestCase):
    def test_catalog_exposes_only_fixed_read_only_tools(self):
        catalog = tool_catalog()
        self.assertEqual({item["name"] for item in catalog}, {"echo", "research_review", "project_status"})
        self.assertTrue(all(item["permission"] == "read_only" for item in catalog))
        self.assertTrue(all(item["input_schema"]["additionalProperties"] is False for item in catalog))

    def test_echo_validates_exact_arguments(self):
        result = execute_tool({"name": "echo", "args": {"text": "hello"}}, 100)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["output"], "hello")
        invalid = execute_tool({"name": "echo", "args": {"text": "hello", "extra": True}}, 100)
        self.assertEqual(invalid["status"], "rejected")

    def test_unknown_tool_fails_closed(self):
        result = execute_tool({"name": "shell", "args": {"command": "id"}}, 100)
        self.assertEqual(result["status"], "rejected")

    def test_research_review_runs_offline_and_reports_limitations(self):
        result = execute_tool({"name": "research_review", "args": {"bundle": bundle()}}, 10000)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["output"]["status"], "needs_review")
        self.assertTrue(any("URLs are recorded but not fetched" in item for item in result["output"]["limitations"]))

    def test_research_review_rejects_malformed_bundle(self):
        result = execute_tool({"name": "research_review", "args": {"bundle": {"schema_version": 1}}}, 10000)
        self.assertEqual(result["status"], "rejected")

    def test_tool_output_is_bounded(self):
        result = execute_tool({"name": "research_review", "args": {"bundle": bundle()}}, 10)
        self.assertEqual(result["status"], "rejected")
        self.assertIn("exceeds", result["error"])

    def test_project_status_returns_counts_not_raw_memory(self):
        with tempfile.TemporaryDirectory() as temp:
            ensure_project_memory(temp)
            TaskLedger(temp).save()
            result = execute_tool({"name": "project_status", "args": {}}, 1000, temp)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["output"]["memory_counts"]["facts"], 0)
            self.assertEqual(result["output"]["task_counts"]["total"], 0)
            self.assertNotIn("facts", result["output"])


if __name__ == "__main__":
    unittest.main()
