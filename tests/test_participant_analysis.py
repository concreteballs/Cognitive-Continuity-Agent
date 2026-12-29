import unittest
from agent.participant_analysis import analyze, features

class ParticipantAnalysisTests(unittest.TestCase):
    def test_features_are_bounded(self):
        f=features("I implemented an LLM retrieval API. We measured latency and benchmarked production.")
        self.assertTrue(all(0 <= v <= 1 for v in f.values()))
        self.assertGreater(f["technical_density"], 0)

    def test_groups_by_provider_and_public_author_label_only(self):
        rows=[
            {"provider":"hackernews","author":"anon42","query":"AI memory","venue":"HN","description":"I implemented an LLM memory API. We measured latency and benchmarked production. However, the trade-off is retrieval cost.","url":"https://news.ycombinator.com/item?id=1","reply_count":20},
            {"provider":"hackernews","author":"anon42","query":"distributed systems","venue":"HN","description":"Our system uses a distributed architecture. We tested the failure mode and published a benchmark.","url":"https://news.ycombinator.com/item?id=2","reply_count":30},
            {"provider":"github_discussions","author":"anon42","query":"AI memory","venue":"repo/project","description":"short","url":"https://github.com/repo/project/discussions/1","reply_count":2},
        ]
        out=analyze(rows)
        self.assertEqual(len(out),2)
        h=next(x for x in out if x["provider"]=="hackernews")
        self.assertEqual(h["posts_or_threads_seen"],2)
        self.assertEqual(h["query_breadth"],2)
        self.assertEqual(h["author_attribution"],"story_submitter")
        self.assertGreater(h["connector_signal_score"],0)
        self.assertEqual(h["thread_activity_signal"],100.0)
        self.assertIn("not evidence",h["thread_activity_note"])
        self.assertEqual(h["confidence"],"low")

    def test_thread_popularity_does_not_make_single_author_a_connector(self):
        row={"provider":"hackernews","author":"popular-thread","query":"AI memory","venue":"HN","description":"A short thread.","url":"https://news.ycombinator.com/item?id=3","reply_count":500}
        result=analyze([row])[0]
        self.assertEqual(result["connector_signal_score"],0.0)
        self.assertEqual(result["thread_activity_signal"],100.0)
        self.assertEqual(result["confidence"],"low")

    def test_discourse_last_poster_is_not_misclassified_as_topic_author(self):
        row={"provider":"discourse","author":"last-replier","query":"AI memory","venue":"forum","description":"I am a maintainer.","url":"https://forum.example/t/1","reply_count":30}
        self.assertEqual(analyze([row]),[])

    def test_no_author_means_no_person_record(self):
        self.assertEqual(analyze([{"provider":"hackernews","author":"","description":"text"}]), [])

if __name__ == "__main__": unittest.main()
