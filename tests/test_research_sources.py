import unittest

from agent.research_sources import FeedError, parse_feed, validate_config


class ResearchSourceTests(unittest.TestCase):
    def test_config_requires_https_and_exact_host_allowlist(self):
        config = {"schema_version": 1, "feeds": [{
            "name": "Example", "url": "https://example.org/feed.xml",
            "allowed_hosts": ["example.org"]
        }]}
        self.assertEqual(validate_config(config)[0]["name"], "Example")
        config["feeds"][0]["url"] = "http://example.org/feed.xml"
        with self.assertRaises(FeedError):
            validate_config(config)

    def test_rejects_host_not_in_allowlist(self):
        config = {"schema_version": 1, "feeds": [{
            "name": "Example", "url": "https://other.example/feed.xml",
            "allowed_hosts": ["example.org"]
        }]}
        with self.assertRaises(FeedError):
            validate_config(config)

    def test_parses_rss_metadata(self):
        xml = b"""<rss version="2.0"><channel><item>
          <title>Continuity research</title><link>https://example.org/paper</link>
          <description>Short abstract</description><guid>paper-1</guid>
          <pubDate>Sun, 27 Dec 2026 10:00:00 GMT</pubDate>
        </item></channel></rss>"""
        items = parse_feed(xml, "Example", "https://example.org/feed.xml")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Continuity research")
        self.assertEqual(items[0]["url"], "https://example.org/paper")
        self.assertEqual(len(items[0]["record_id"]), 64)

    def test_parses_atom_metadata(self):
        xml = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <id>tag:example.org,2026:1</id><title>Agent memory</title>
          <link href="https://example.org/agent-memory"/>
          <summary>Research note</summary><updated>2026-12-28T10:00:00Z</updated>
        </entry></feed>"""
        items = parse_feed(xml, "Atom", "https://example.org/feed")
        self.assertEqual(items[0]["title"], "Agent memory")
        self.assertEqual(items[0]["summary"], "Research note")

    def test_rejects_non_feed_xml(self):
        with self.assertRaises(FeedError):
            parse_feed(b"<html><body>not a feed</body></html>", "X", "https://x.example/feed")


if __name__ == "__main__":
    unittest.main()
