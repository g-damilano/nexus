import importlib.util
from pathlib import Path
import unittest
import copy
import json

ROOT = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


candidate = module("candidate_sampler", ROOT / "sampler.py")
original = module("original_controls", ROOT.parent / "test_capacity.py")
evaluator = module("candidate_evaluator", ROOT / "evaluate.py")


class TruthControls(unittest.TestCase):
    def test_valid_negative_copy(self):
        self.assertTrue(candidate.saved_truth(
            "Desired accounts saved. No runtime credentials were changed or verified."))

    def test_positive_claim_canary_rejected(self):
        self.assertFalse(candidate.saved_truth("Desired accounts saved. Authentication verified."))
        self.assertFalse(candidate.saved_truth(
            "Desired accounts saved. No runtime credentials were changed or verified. VPN ready."))

    def test_missing_negative_clause_rejected(self):
        self.assertFalse(candidate.saved_truth("Desired accounts saved."))

    def test_first_false_not_relabelled(self):
        original.CapacityTests.setUpClass()
        self.assertIs(original.CapacityTests.data["tasks"]["explicit_account_return_review"]["saved_not_live_truth"], False)

    def test_actual_auth_atoms_not_invalid_copy_predicate(self):
        path = Path((ROOT / "auth-import-detail-output.txt").read_text()) / "observations.json"
        facts = json.loads(path.read_text())["facts"]
        self.assertIs(facts["auth_clears_context_draft_secrets"]["observed"], False)
        self.assertTrue(evaluator.auth_semantic_clear(facts))
        broken = copy.deepcopy(facts)
        broken["auth_atom_password"]["observed"] = False
        self.assertFalse(evaluator.auth_semantic_clear(broken))
        del facts["auth_atom_no_replay_notice"]
        self.assertFalse(evaluator.auth_semantic_clear(facts))

    def test_NOT_RUN_problem_origin_prevents_acceptance(self):
        self.assertFalse(evaluator.qualify({"managed_problem_origin": "NOT_RUN"}))


if __name__ == "__main__":
    suite = unittest.TestSuite((
        unittest.defaultTestLoader.loadTestsFromTestCase(original.CapacityTests),
        unittest.defaultTestLoader.loadTestsFromTestCase(TruthControls),
    ))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
