# Exact original function body from a64f9226:tests/test_management_workspace.py.
# Historical source assertion, not a current application or replayed test.
def test_single_submit_handler_and_field_enter_rule_preserve_button_keyboard():
    root, _ = structure()
    text = (root / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    assert text.count('$("service-form").addEventListener("submit"') == 1
    assert 'event.key === "Enter" && event.target.tagName !== "BUTTON"' in text
    assert 'controlView !== "editor"' in text
    assert 'if (!draft) { $("save").disabled = true; return; }' in text
