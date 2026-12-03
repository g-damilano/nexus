"""Small negatives for this sampler's demonstrated false/missing-fact risk."""
import copy
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
CORE = {
    "single_import_return": (
        "actual_editor_import_entry", "original_B_D_incarnation_preserved_on_entry",
        "one_real_POST_accepted_persisted", "accepted_account_required_not_live",
        "no_autoselect_no_service_or_account_write", "exact_return_with_visible_search_focus",
    ),
    "explicit_account_return_review": (
        "actual_library_entry_and_draft", "one_exact_canonical_target_request",
        "encrypted_exact_target_unrelated_envelope_preserved",
        "account_save_no_service_membership_or_incarnation_change",
        "password_cleared_after_save_and_no_storage_URL_console_leak",
        "known_revision_change_from_canonical_AccountStore",
        "exact_return_focus_and_B_D_not_hidden_CAS_adoption",
        "review_entry_visible_actionable", "actual_explicit_review_visible",
        "review_does_not_save_or_replace_B", "explicit_accept_only_new_CAS_original_B_incarnation",
        "hidden_account_input_rejects_focus", "no_repeat_no_service_save_no_runtime_action",
        "canonical_protocol_retained",
    ),
}


def task_core(data, name):
    facts = data.get("tasks", {}).get(name, {})
    return all(facts.get(k) is True for k in CORE[name])


def account_exit_obligation(data):
    facts = data.get("tasks", {}).get("explicit_account_return_review", {})
    return task_core(data, "explicit_account_return_review") and (
        facts.get("password_cleared_on_library_close") is True
        and facts.get("saved_not_live_truth") is True)


class CapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((Path((ROOT / "baseline-output.txt").read_text()) / "capacity.json").read_text())

    def test_actual_core_positives(self):
        self.assertTrue(all(task_core(self.data, n) for n in CORE))

    def test_actual_exit_false_not_accepted(self):
        self.assertIs(self.data["tasks"]["explicit_account_return_review"]["password_cleared_on_library_close"], False)
        self.assertFalse(account_exit_obligation(self.data))

    def test_missing_proof_not_pass(self):
        value = copy.deepcopy(self.data)
        del value["tasks"]["single_import_return"]["one_real_POST_accepted_persisted"]
        self.assertFalse(task_core(value, "single_import_return"))

    def test_truthy_not_proof(self):
        value = copy.deepcopy(self.data)
        value["tasks"]["explicit_account_return_review"]["one_exact_canonical_target_request"] = "NOT_RUN"
        self.assertFalse(task_core(value, "explicit_account_return_review"))

    def test_completion_is_not_acceptance(self):
        # The original runner scenario denotes completion only. Neither it nor
        # these selected core positives certify the unexecuted Stage06 branches.
        self.assertTrue(self.data["not_run"])
        self.assertEqual(self.data["status"], "BASELINE_CAPACITY_OBSERVED_NOT_STAGE06_ACCEPTANCE")
        self.assertFalse(account_exit_obligation(self.data))


if __name__ == "__main__":
    unittest.main()
