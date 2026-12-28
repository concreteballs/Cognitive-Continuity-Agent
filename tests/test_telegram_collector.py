import tempfile
import unittest
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from agent.telegram_collector import ConsentError, collect_sources, ensure_private_path, validate_manifest


def manifest():
    return {
        "schema_version": 1,
        "purpose": "Human-supervised research; content may be analyzed by an AI system.",
        "sources": [{
            "source": "@consented_test_channel",
            "access_authorized": True,
            "all_relevant_users_consented": True,
            "consent_for_ai_processing": True,
            "consent_record_ref": "local-consent-records/test-channel",
            "consented_sender_ids": [101],
            "max_messages": 10,
        }],
    }


class FakeClient:
    async def iter_messages(self, source, limit):
        self.request = (source, limit)
        for item in [
            SimpleNamespace(id=1, sender_id=101, message="consented text",
                            date=datetime(2026, 12, 28, tzinfo=timezone.utc)),
            SimpleNamespace(id=2, sender_id=202, message="not consented", date=None),
            SimpleNamespace(id=3, sender_id=101, message="", date=None),
        ]:
            yield item


class TelegramCollectorTests(unittest.IsolatedAsyncioTestCase):
    def test_manifest_requires_explicit_ai_consent_and_bounded_sources(self):
        self.assertEqual(len(validate_manifest(manifest())), 1)
        invalid = manifest()
        invalid["sources"][0]["consent_for_ai_processing"] = False
        with self.assertRaises(ConsentError):
            validate_manifest(invalid)

    def test_manifest_rejects_excessive_limit(self):
        invalid = manifest()
        invalid["sources"][0]["max_messages"] = 251
        with self.assertRaises(ConsentError):
            validate_manifest(invalid)

    def test_manifest_rejects_empty_sender_list(self):
        invalid = manifest()
        invalid["sources"][0]["consented_sender_ids"] = []
        with self.assertRaises(ConsentError):
            validate_manifest(invalid)

    def test_private_path_rejects_repository_paths(self):
        repo_root = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError):
            ensure_private_path(repo_root / "telegram.sqlite3")

    async def test_only_consented_authors_are_stored_locally(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "messages.sqlite3"
            result = await collect_sources(FakeClient(), manifest(), db)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["sources"][0]["fetched"], 3)
            self.assertEqual(result["sources"][0]["stored_new"], 1)
            with sqlite3.connect(db) as connection:
                rows = connection.execute(
                    "SELECT message_id, message_text FROM telegram_messages"
                ).fetchall()
            self.assertEqual(rows, [(1, "consented text")])


if __name__ == "__main__":
    unittest.main()
