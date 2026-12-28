import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent.state import StateError, TaskLedger, atomic_write_json, ensure_project_memory
from agent.worker import finalize_report, run_task, canonical_json
import hashlib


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


def run_persisted(item, state_dir):
    report = run_task(item, state_dir=state_dir)
    if report["status"] not in {"rejected", "duplicate_skipped"}:
        report_path = Path(state_dir) / "reports" / f'{report["task_id"]}-{report["run_id"]}.json'
        atomic_write_json(report_path, report)
        finalize_report(report, state_dir, report_path)
    return report


class WorkerTests(unittest.TestCase):
    def test_echo_completes(self):
        report = run_task(task())
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["results"][0]["output"], "hello")
        self.assertEqual(len(report["task_sha256"]), 64)

    def test_registered_read_only_tool_runs_through_worker(self):
        with tempfile.TemporaryDirectory() as temp:
            item = task()
            item["actions"] = [{"name": "project_status", "args": {}}]
            item["limits"]["max_output_chars"] = 2000
            report = run_persisted(item, temp)
            self.assertEqual(report["status"], "completed")
            result = report["results"][0]
            self.assertEqual(result["permission"], "read_only")
            self.assertEqual(result["output"]["task_counts"]["processing"], 1)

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

    def test_completed_task_is_not_executed_twice(self):
        with tempfile.TemporaryDirectory() as temp:
            item = task()
            first = run_persisted(item, temp)
            second = run_persisted(item, temp)
            self.assertEqual(first["status"], "completed")
            self.assertEqual(second["status"], "duplicate_skipped")
            self.assertEqual(second["duplicate_of_run_id"], first["run_id"])
            ledger = TaskLedger(temp)
            self.assertEqual(ledger.data["tasks"]["test-001"]["attempts"], 1)

    def test_task_id_with_different_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            item = task()
            run_persisted(item, temp)
            changed = dict(item)
            changed["idempotency_key"] = "test-001-v2"
            report = run_persisted(changed, temp)
            self.assertEqual(report["status"], "rejected")
            self.assertTrue(any("different payload or idempotency_key" in error for error in report["errors"]))

    def test_same_key_with_changed_payload_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            item = task()
            run_persisted(item, temp)
            changed = dict(item)
            changed["objective"] = "A changed task payload."
            report = run_persisted(changed, temp)
            self.assertEqual(report["status"], "rejected")
            self.assertTrue(any("different payload or idempotency_key" in error for error in report["errors"]))

    def test_interrupted_processing_can_be_retried_and_counted(self):
        with tempfile.TemporaryDirectory() as temp:
            item = task()
            ledger = TaskLedger(temp)
            digest = hashlib.sha256(canonical_json(item)).hexdigest()
            ledger.begin("test-001", "test-001-v1", digest, "run-interrupted")
            report = run_persisted(item, temp)
            self.assertEqual(report["status"], "completed")
            updated = TaskLedger(temp)
            self.assertEqual(updated.data["tasks"]["test-001"]["attempts"], 2)

    def test_project_memory_skeleton_is_versioned(self):
        with tempfile.TemporaryDirectory() as temp:
            path = ensure_project_memory(temp)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], 1)
            self.assertEqual(data["facts"], [])
            self.assertEqual(data["hypotheses"], [])

    def test_corrupt_ledger_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            Path(temp, "ledger.json").write_text("{broken", encoding="utf-8")
            with self.assertRaises(StateError):
                TaskLedger(temp)


if __name__ == "__main__":
    unittest.main()
