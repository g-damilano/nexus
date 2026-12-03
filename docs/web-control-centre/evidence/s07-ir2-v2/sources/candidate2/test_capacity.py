import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from evaluate import INDEX, qualify_scope, valid_case


class CapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {case: json.loads((Path((ROOT / (index + "-output.txt")).read_text()) / "observations.json").read_text())
                     for case, index in INDEX.items()}

    def test_actual_named_D_scopes(self):
        self.assertTrue(all(qualify_scope(d, self.cases) for d in ("D01", "D02", "D03", "D04")))

    def test_missing_timer_focus_not_PASS(self):
        bad = copy.deepcopy(self.cases["expiry"])
        del bad["facts"]["timer_retains_visible_focus_key_open_detail_scroll"]
        self.assertFalse(valid_case("expiry", bad))

    def test_truthy_NOT_RUN_and_integer_not_proof(self):
        for value in ("NOT_RUN", 1):
            bad = copy.deepcopy(self.cases["boundaries"])
            bad["facts"]["actual_confirm401_clears_context_capability_and_upload"]["observed"] = value
            self.assertFalse(valid_case("boundaries", bad))

    def test_wrong_confirm_count_not_masked_by_exit0(self):
        bad = copy.deepcopy(self.cases["capacity"])
        bad["actual_confirm_counts"]["history"] += 1
        self.assertFalse(valid_case("capacity", bad))

    def test_first_false_export_cannot_be_erased_by_later_true(self):
        bad = copy.deepcopy(self.cases["capacity"])
        bad["fact_observations"]["actual_exact_selected_digest_safe_focus_and_disclosure"][0] = False
        self.assertFalse(valid_case("capacity", bad))
        # Directly exercise the actual corrected collector, not a JS model.
        spec = importlib.util.spec_from_file_location("candidate_collector", ROOT / "sampler.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        out = {"facts": {}}
        module.fact(out, "repeat", False)
        module.fact(out, "repeat", True)
        self.assertEqual(out["fact_observations"]["repeat"], [False, True])
        self.assertIs(out["facts"]["repeat"]["observed"], False)

    def test_disclosure_alone_cannot_qualify_recovery(self):
        self.assertFalse(qualify_scope("D03", {"status": self.cases["status"]}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
