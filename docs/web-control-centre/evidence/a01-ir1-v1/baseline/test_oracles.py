"""Synthetic literal-only strict controls. No product models/private inputs."""
import unittest
from evaluate import assess, explanations, retained_stop


class Controls(unittest.TestCase):
    def test_false_cannot_pass(self):
        self.assertFalse(assess({"preserved": False}, {"dedup": True})["critical_pass"])

    def test_missing_not_run_integer_rejected(self):
        for value in ("NOT_RUN", 1, None):
            with self.assertRaises(ValueError):
                assess({"preserved": value}, {"dedup": True})
        with self.assertRaises(ValueError):
            assess({}, {"dedup": True})

    def test_two_distinct_reasons_cannot_overmerge(self):
        actions = [dict(present=True, blocked=True, explained=True,
                        reason=r, description="First distinct full reason.")
                   for r in ("First distinct full reason.", "Second distinct full reason.")]
        self.assertFalse(explanations(actions))

    def test_shared_visible_full_reasons_allowed(self):
        self.assertTrue(explanations([
            dict(present=True, blocked=True, explained=True,
                 reason=r, description="First full reason. Second full reason.")
            for r in ("First full reason.", "Second full reason.")]))

    def test_disabled_stop_strictly_rejected(self):
        fact = dict(present=True, enabled=False, visible=True,
                    exact_target=True, plan_allowed=True)
        self.assertFalse(retained_stop(fact))

    def test_enabled_stop_positive(self):
        self.assertTrue(retained_stop(dict(present=True, enabled=True, visible=True,
                                         exact_target=True, plan_allowed=True)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
