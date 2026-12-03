"""Tiny strict negatives for the newly measured cancel/count/fact distinction."""
import copy
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent


def actual_facts(data, required):
    return bool(required) and all(data.get("facts", {}).get(k) == dict(
        expected=True, observed=True, status="PASS") for k in required)


def safe_cancel(data):
    return actual_facts(data, (
        "real_preview200_readonly_exact_impact_and_safe_focus",
        "preview_does_not_mutate_protected_files_or_archive_inventory",
        "native_Cancel200_no_confirm_and_exact_return_focus",
        "cancel_preserves_exact_bytes_no_archives_or_runtime_action",
    )) and data.get("actual_history_HTTP_counts") == {
        "/api/history/backup": 1, "/api/history/preview": 1,
        "/api/history/cancel": 1, "/api/history/confirm": 0,
    }


class CapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        output = Path((ROOT / "repair-output.txt").read_text())
        cls.data = json.loads((output / "observations.json").read_text())

    def test_actual_named_cancel_proof(self):
        self.assertTrue(safe_cancel(self.data))

    def test_actual_confirmation_count_cannot_hide_behind_completion(self):
        bad = copy.deepcopy(self.data)
        bad["actual_history_HTTP_counts"]["/api/history/confirm"] = 1
        self.assertFalse(safe_cancel(bad))

    def test_missing_or_false_preservation_is_not_PASS(self):
        bad = copy.deepcopy(self.data)
        del bad["facts"]["preview_does_not_mutate_protected_files_or_archive_inventory"]
        self.assertFalse(safe_cancel(bad))
        bad = copy.deepcopy(self.data)
        bad["facts"]["cancel_preserves_exact_bytes_no_archives_or_runtime_action"]["observed"] = False
        self.assertFalse(safe_cancel(bad))

    def test_layout_counts_and_exit_zero_cannot_certify_cancel(self):
        self.assertFalse(safe_cancel(dict(status="BASELINE_OBSERVED",
                                         workflow_before_repair=self.data["workflow_before_repair"])))
        self.assertTrue(self.data["NOT_RUN"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
