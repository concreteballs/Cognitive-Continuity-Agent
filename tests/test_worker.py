import unittest
from datetime import datetime, timedelta, timezone

from agent.worker import run_task


def ts(seconds):
    value = datetime.now(timezone.utc) + timedelta(seconds=seconds)
    return value.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def task():
    return {
        "protocol_version": "1",
        "task_id": "test-001",
        "idempotency_key": "test-001-v1",
        "created_at": ts(-10),
        "expires_at": ts(600),
        "objective": "Return a greeting.",
        "actions": [{"name": "echo", "args": {"text": "hello"}}],
        "limits": {"max_actions": 3, "max_output_chars": 100},
    }


class WorkerTests(unittest.TestCase):
    def test_echo_completes(self):
        report = run_task(task())
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["results"][0]["output"], "hello")
        self.assertEqual(len(report["task_sha256"]), 64)

    def test_unknown_action_fails_closed(self):
        item = task()
        item["actions"] = [{"name": "run_shell", "args": {"command": "whoami"}}]
        report = run_task(item)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][0]["status"], "rejected")

    def test_expired_task_is_not_run(self):
        item = task()
        item["expires_at"] = ts(-1)
        report = run_task(item)
        self.assertEqual(report["status"], "expired")
        self.assertEqual(report["results"], [])

    def test_invalid_task_is_rejected(self):
        report = run_task({"task_id": "../escape"})
        self.assertEqual(report["status"], "rejected")
        self.assertTrue(report["errors"])


if __name__ == "__main__":
    unittest.main()