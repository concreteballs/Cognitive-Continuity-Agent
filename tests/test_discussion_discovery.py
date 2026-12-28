import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from agent.discussion_discovery import DiscoveryError, discover, validate_config, github_discussions, stackexchange, hackernews, discourse

class DiscussionDiscoveryTests(unittest.TestCase):
    def config(self):
        return {"schema_version":1,"queries":["AI agent memory"],"providers":["github_discussions","stackexchange","hackernews","discourse"],"per_query":2,"discourse_sites":["discuss.huggingface.co"]}

    def test_config_limits_and_host_validation(self):
        self.assertEqual(validate_config(self.config())["per_query"], 2)
        c=self.config(); c["discourse_sites"]=["https://bad.example/path"]
        with self.assertRaises(DiscoveryError): validate_config(c)
        c=self.config(); c["per_query"]=99
        with self.assertRaises(DiscoveryError): validate_config(c)

    @patch("agent.discussion_discovery.get_json")
    def test_github_discussion(self, get):
        get.return_value={"items":[{"title":"Agent memory","html_url":"https://github.com/o/r/discussions/1","repository_url":"https://api.github.com/repos/o/r","body":"thread","user":{"login":"ada"},"updated_at":"2026-12-28","comments":3,"labels":[]}]}
        r=github_discussions("agent memory",3)[0]
        self.assertEqual(r["venue"],"o/r"); self.assertEqual(r["reply_count"],3)

    @patch("agent.discussion_discovery.get_json")
    def test_stackexchange(self, get):
        get.return_value={"items":[{"title":"Agent memory","link":"https://ai.stackexchange.com/q/1","owner":{"display_name":"Ada"},"last_activity_date":1798452000,"answer_count":2,"tags":["agents"],"body":"Question"}]}
        self.assertEqual(stackexchange("agent memory",2)[0]["venue"],"AI Stack Exchange")

    @patch("agent.discussion_discovery.get_json")
    def test_hackernews(self, get):
        get.return_value={"hits":[{"objectID":"123","title":"AI memory","author":"user","num_comments":8}]}
        self.assertEqual(hackernews("AI memory",2)[0]["url"],"https://news.ycombinator.com/item?id=123")

    @patch("agent.discussion_discovery.get_json")
    def test_discourse(self, get):
        get.return_value={"topics":[{"id":7,"slug":"agent-memory","title":"Agent memory","excerpt":"public","posts_count":5,"tags":["agents"]}]}
        self.assertEqual(discourse("agent memory",2,"discuss.huggingface.co")[0]["url"],"https://discuss.huggingface.co/t/agent-memory/7")

    @patch("agent.discussion_discovery.PROVIDERS")
    @patch("agent.discussion_discovery.discourse")
    def test_one_provider_failure_does_not_discard_other_results(self, disc, providers):
        providers.__getitem__.side_effect = lambda name: (
            (lambda q, n: (_ for _ in ()).throw(DiscoveryError("temporary API error")))
            if name == "github_discussions"
            else (lambda q, n: [{"record_id": "ok", "provider": name, "url": "https://example.org"}])
        )
        disc.return_value = []
        cfg = self.config()
        cfg["queries"] = ["first", "second"]
        with tempfile.TemporaryDirectory() as d:
            with patch("agent.discussion_discovery.time.sleep"):
                result = discover(cfg, Path(d) / "out.jsonl", 0)
            rows = (Path(d) / "out.jsonl").read_text().splitlines()
        self.assertEqual(result["status"], "partial")
        self.assertEqual(len(result["provider_errors"]), 1)
        self.assertEqual(len(rows), 1)

    @patch("agent.discussion_discovery.PROVIDERS")
    @patch("agent.discussion_discovery.discourse")
    def test_pipeline_deduplicates(self, disc, providers):
        providers.__getitem__.side_effect=lambda name: lambda q,n:[{"record_id":"same","provider":name,"url":"https://example.org"}]
        disc.return_value=[{"record_id":"same","provider":"discourse","url":"https://example.org"}]
        with tempfile.TemporaryDirectory() as d:
            with patch("agent.discussion_discovery.time.sleep"):
                result=discover(self.config(),Path(d)/"out.jsonl",0)
            rows=(Path(d)/"out.jsonl").read_text().splitlines()
        self.assertEqual(result["unique_records"],1); self.assertEqual(len(rows),1)

if __name__ == "__main__": unittest.main()
