"""Small strict scope proof controls; never a Python model of browser behavior."""
import pytest
from scripts.management_library_workspace_browser import exact_targets


def test_exact_targets_positive():
    assert exact_targets(["north:managed"], ["north:managed"])
    assert exact_targets(["UK:a", "DE:b"], ["DE:b", "UK:a"])


@pytest.mark.parametrize("values", [None, {}, [], [""], ["north:managed", "north:managed"],
    ["north:managed", "east:alpha"], ["north:other"], ["NORTH:managed"], [False]])
def test_missing_duplicate_case_rewritten_or_widened_targets_never_pass(values):
    assert not exact_targets(values, ["north:managed"])


def test_target_review_is_native_and_outside_disabled_account_fields():
    from tests.test_management_workspace import structure
    _, ids = structure()
    assert ("form", "account-form") in ids["account-use-context"][2]
    assert ("fieldset", "account-fields") not in ids["account-use-context"][2]
    assert ids["account-use-context"][1]["type"] == "button"
    assert ids["account-scope"][1]["aria-live"] == "polite"


def test_library_task_buttons_are_not_new_forms_or_submits():
    from tests.test_management_workspace import structure
    _, ids = structure()
    for name in ("library-import", "library-accounts", "library-overview", "import-account-action"):
        assert ids[name][0] == "button" and ids[name][1]["type"] == "button"


def test_existing_single_writer_handlers_remain_with_task_fences():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    for form in ("service-form", "account-form", "import-form"):
        assert source.count(f'$("{form}").addEventListener("submit"') == 1
    assert 'libraryTask !== "accounts"' in source and 'libraryTask !== "import"' in source


def test_account_scope_replacement_is_bound_to_explicit_native_review_action():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    action = source.split('$("account-use-context").addEventListener("click"', 1)[1].split('$("library-tasks")', 1)[0]
    assert "accountSelected.clear()" in action
    assert "accountSelected.add(accountContext.endpoint_id)" in action
    assert "draft.selected" not in action


@pytest.mark.asyncio
async def test_layout_replay_never_rescues_hidden_service_submit_negative():
    from scripts.management_library_workspace_browser import LibraryLayoutReplay
    class Client:
        def __init__(self):
            self.expressions = []

        async def evaluate(self, expression):
            self.expressions.append(expression)
            return False

    client = Client()
    adapter = LibraryLayoutReplay(client, object())
    adapter.legacy_submit_navigation = False
    expression = "document.getElementById('service-form').requestSubmit()"
    assert await adapter.evaluate(expression) is False
    assert client.expressions == [expression]
    assert adapter.adaptations == []


@pytest.mark.asyncio
async def test_legacy_cleanup_uses_explicit_native_decision_not_private_dirty_write():
    from scripts.management_library_workspace_browser import LibraryLayoutReplay
    class Client:
        async def evaluate(self, expression):
            assert "draft.dirty=false" not in expression
            assert "window.confirm=()=>true" in expression
            return None

    adapter = LibraryLayoutReplay(Client(), object())
    await adapter.evaluate("draft.dirty=false")
    assert adapter.adaptations
