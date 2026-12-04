"""Literal authorized guard delta, with unchanged historical app/source pins."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OLD = 'if (event.key === "Enter" && event.target.tagName !== "BUTTON") event.preventDefault();'
NEW = 'if (event.key === "Enter" && !["BUTTON", "SUMMARY"].includes(event.target.tagName)) event.preventDefault();'


def normalize_disclosure_guard(text):
    # Explicit origin-return reveal is separately pinned; preserve historical guard/app hashes.
    from tests.test_workspace_context_return import normalize_context_return
    text = normalize_context_return(text)
    assert text.count(NEW) == 1, "Missing or altered literal BUTTON/SUMMARY Enter guard"
    normalized = text.replace(NEW, OLD, 1)
    prior = json.loads((ROOT / "docs/web-control-centre/evidence/workspace-economy-v1/package-candidate3.json").read_bytes())
    assert sha256(normalized.encode()).hexdigest() == prior["package_sha256"]["nexus/management/static/app.js"]
    return normalized


def test_only_authorized_literal_guard_differs_from_candidate3_app():
    normalize_disclosure_guard((ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8"))


@pytest.mark.parametrize("bad", [
    "",
    OLD,
    NEW.replace('"SUMMARY"', '"SUMMARY", "INPUT"'),
    NEW.replace('"SUMMARY"', '"SUMMARY", "A"'),
    NEW.replace("event.preventDefault()", "void 0"),
])
def test_removed_old_widened_or_defanged_guard_rejected_by_original_app_pins(bad):
    app = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    with pytest.raises(AssertionError):
        normalize_disclosure_guard(app.replace(NEW, bad, 1))


def test_native_guard_does_not_add_disclosure_handler_or_second_writer():
    app = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    old_app = normalize_disclosure_guard(app)
    assert OLD in old_app
    assert app.count('$("service-form").addEventListener("keydown"') == 1
    assert app.count('$("service-form").addEventListener("submit"') == 1
