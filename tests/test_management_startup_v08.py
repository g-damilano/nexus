"""Exact approved startup-only delta and its default-behavior source custody."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
FIXED_STARTUP = '''if (session) {
  const restoreOwner = session;
  const currentRestore = () => session === restoreOwner;
  api("/api/session").then(async (result) => {
    if (!currentRestore()) return;
    csrf = result.csrf;
    await openWorkspace(currentRestore);
  }).catch((error) => { if (currentRestore()) message(error.message, true); });
}
'''
OLD_STARTUP = '''if (session) api("/api/session").then(async (result) => {
  csrf = result.csrf;
  await openWorkspace();
}).catch((error) => { message(error.message, true); });
'''


def normalize_startup_restore(text):
    """Remove only the five literal authorized gates/plumbing, never arbitrary code."""
    changes = [
        ('async function refresh(current = null) {\n  if (current && !current()) return null;\n',
         'async function refresh() {\n'),
        ('  if (current && !current()) return null;\n  endpoints = inventory.endpoints;',
         '  endpoints = inventory.endpoints;'),
        ('async function openWorkspace(current = null) {\n  if (current && !current()) return;\n',
         'async function openWorkspace() {\n'),
        ('  await refresh(current);\n}\nfunction setBusy(value)',
         '  await refresh();\n}\nfunction setBusy(value)'),
        (FIXED_STARTUP, OLD_STARTUP),
    ]
    for new, old in changes:
        assert text.count(new) == 1, "Missing or altered explicitly qualified startup gate"
        text = text.replace(new, old, 1)
    return text


def test_only_startup_gates_change_all_other_qualified_candidate4_app_bytes_exact():
    proof = json.loads((ROOT /
        "docs/web-control-centre/evidence/management-events-ui-v1/candidate4-functional.json").read_bytes())
    from tests.test_workspace_economy import normalize_workspace_economy
    assert sha256(normalize_startup_restore(normalize_workspace_economy(APP)).encode()).hexdigest() == proof[
        "artifact_custody"]["package_sha256"]["nexus/management/static/app.js"]


@pytest.mark.parametrize("old,new", [
    ("if (!currentRestore()) return;", "/* removed success fence */"),
    ("if (currentRestore()) message(error.message, true);", "message(error.message, true);"),
    ("await refresh(current);", "await refresh();"),
])
def test_missing_success_error_or_projection_fence_cannot_pass_historical_source_pins(old, new):
    with pytest.raises(AssertionError):
        normalize_startup_restore(APP.replace(old, new, 1))
