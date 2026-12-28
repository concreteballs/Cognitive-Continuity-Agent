import unittest
from agent.participant_analysis import analyze, features

class ParticipantAnalysisTests(unittest.TestCase):
    def test_features_are_bounded(self):
        f=features("I implemented an LLM retrieval API. We measured latency and benchmarked production.")
        self.assertTrue(all(0 <= v <= 1 for v in f.values()))
        self.assertGreater(f["technical_density"], 0)

    def test_groups_by_provider_and_public_author_label_only(self):
        rows=[
            {"provider":"discourse","author":"anon42","query":"AI memory","venue":"forum","description":"I implemented an LLM memory API. We measured latency and benchmarked production. However, the trade-off is retrieval cost.","url":"https://forum.example/t/1","reply_count":20},
            {"provider":"discourse","author":"anon42","query":"distributed systems","venue":"forum","description":"Our system uses a distributed architecture. We tested the failure mode and published a benchmark.","url":"https://forum.example/t/2","reply_count":30},
            {"provider":"hackernews","author":"anon42","query":"AI memory","venue":"HN","description":"short","url":"https://news.ycombinator.com/item?id=1","reply_count":2},
        ]
        out=analyze(rows)
        self.assertEqual(len(out),2)
        d=next(x for x in out if x["provider"]=="discourse")
        self.assertEqual(d["posts_or_threads_seen"],2)
        self.assertEqual(d["query_breadth"],2)
        self.assertIn("not identity",d["interpretation"])
        self.assertEqual(d["confidence"],"low")

    def test_no_author_means_no_person_record(self):
        self.assertEqual(analyze([{"provider":"hn","author":"","description":"text"}]), [])

if __name__ == "__main__": unittest.main()
