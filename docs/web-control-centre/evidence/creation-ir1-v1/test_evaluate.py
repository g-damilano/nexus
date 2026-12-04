"""Synthetic literal-only rejection controls; never native PASS evidence."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("custody_frozen_evaluator", Path(__file__).with_name("evaluate.py"))
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)


class Controls(unittest.TestCase):
    def test_complete_boolean_facts_positive(self):
        self.assertTrue(e.qualify({k: True for k in e.REQUIRED}))

    def test_missing_rejected(self):
        with self.assertRaises(ValueError):
            e.qualify({"host_exited": True})

    def test_false_rejected(self):
        facts = {k: True for k in e.REQUIRED}
        facts["historical_UNKNOWN_preserved"] = False
        self.assertFalse(e.qualify(facts))

    def test_nonbools_rejected(self):
        for value in (1, "PASS", "NOT_RUN", None):
            facts = {k: True for k in e.REQUIRED}
            facts["final_JSON_parsed"] = value
            with self.assertRaises(ValueError):
                e.qualify(facts)

    def test_absent_pending_not_native_PASS(self):
        facts = {k: True for k in e.REQUIRED}
        facts["actual_pending_process_before_dispose"] = False
        self.assertFalse(e.qualify(facts))


if __name__ == "__main__":
    unittest.main(verbosity=2)
