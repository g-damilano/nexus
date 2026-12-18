"""SL-5b (2026-12-18): server-derived effects classification at the explicit
approval gate — static source contracts only, following the
tests/test_sl5_expert_disclosure.py and tests/test_provider_setup.py:362-446
precedent.

Scope: reviewControl() in the packaged app.js now surfaces the server's own
impact-bearing classification (plan.impact.requires_acknowledgement) alongside
the already-rendered served impact facts (shared_endpoint_services,
routing_dependents, untracked_shared_use). The classification is presented, not
re-derived: no endpoint-membership intersection or client impact computation is
added. index.html is untouched by this slice, so the dialog aria contract is
pinned as unchanged. The behavioural replay lives in
docs/web-control-centre/sl5b-effects-harness-20261218.js.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "nexus" / "management" / "static"
MIRROR = ROOT / "nexus" / "management" / "static"

# The exact classification copy this slice ships, pinned so later slices cannot
# silently dilute or reword the server-derived classification.
IMPACT_CLASSIFICATION = (
    "Server classification: impact-bearing — acknowledgement required."
)
NON_IMPACT_CLASSIFICATION = (
    "Server classification: no server-reported dependent impact — "
    "acknowledgement not required."
)


def _sources():
    return ((SRC / "app.js").read_text(encoding="utf-8"),
            (SRC / "index.html").read_text(encoding="utf-8"))


def _review_control_body(app):
    """The reviewControl() function body, from its signature to the next
    top-level function (requestControl), matching the
    tests/test_sl5_expert_disclosure.py renderAdvanced() extraction pattern."""
    start = app.index("function reviewControl(plan) {")
    end = app.index("async function requestControl(serviceId, action) {", start)
    return app[start:end]


def test_sl5b_review_control_surfaces_the_server_classification():
    app, _ = _sources()
    body = _review_control_body(app)
    # The classification derives from the served field only, in both cases.
    assert "plan.impact?.requires_acknowledgement === true" in body
    assert IMPACT_CLASSIFICATION in body
    assert NON_IMPACT_CLASSIFICATION in body
    # Sentence case, composed with the dialog's existing muted-note pattern:
    # the classification paragraph reuses nx-muted (the same class as the
    # existing "None reported by the server." muted note — two uses in body).
    assert 'acknowledgement not required.", "nx-muted"' in body
    assert body.count('"nx-muted"') == 2
    # The classification line is appended to the same review content the served
    # impact facts render into — a new presentation line, never a new dialog.
    assert body.count('const content = $("control-review");') == 1


def test_sl5b_review_control_renders_the_served_impact_facts():
    app, _ = _sources()
    body = _review_control_body(app)
    # The served impact facts keep their existing rendered presentation inside
    # the same function that now carries the classification.
    assert '["shared_endpoint_services", "Shared endpoint services"]' in body
    assert '["routing_dependents", "Affected routing dependents"]' in body
    assert "plan.impact?.[key] || []" in body
    assert 'plan.impact?.untracked_shared_use' in body
    assert "The server reports untracked shared use." in body
    assert "None reported by the server." in body


def test_sl5b_classification_is_not_client_rederived():
    app, _ = _sources()
    body = _review_control_body(app)
    # ANTI-FABRICATION: the review body must contain no endpoint-membership
    # intersection or client impact re-derivation. target.endpoint_ids is read
    # exactly once — to render the server's own member list — and the
    # classification comes solely from the served plan fields.
    assert body.count("endpoint_ids") == 1
    assert "for (const id of target.endpoint_ids) members.append(element(\"li\", id));" in body
    for forbidden in ("intersection", "new Set(", ".filter(", ".map(", ".some(",
                      ".includes(", "reduce(", "routing_dependents(service",
                      "shared_endpoint_services("):
        assert forbidden not in body, forbidden
    # The served-field reads are the only impact sources in the body: the two
    # impact list keys, the untracked-use fact and the classification field.
    assert body.count("plan.impact?.") == 3


def test_sl5b_control_dialog_aria_contract_unchanged():
    _, html = _sources()
    # index.html is untouched by this slice: the control dialog keeps its exact
    # named-modal contract (tests/test_management_visual_contract.py:181-186).
    begin = html.index('<dialog id="control-dialog"')
    dialog = html[begin:html.index("</dialog>", begin)]
    assert 'aria-labelledby="control-review-title"' in dialog
    assert 'aria-describedby="control-review-help"' in dialog
    assert ('<p id="control-review-help" class="nx-muted">Review the exact '
            "server target and peer impact. Cancel or Escape sends no action.</p>") in dialog
    assert dialog.count("<button") == 2


def test_sl5b_start_review_skip_is_unchanged():
    app, _ = _sources()
    # The frozen start skip stays: reviewControl still runs only for
    # non-start actions; this slice adds no review gating for "start".
    assert 'if (action !== "start" && !await reviewControl(plan)) {' in app
    assert app.count("await reviewControl(plan)") == 1


def test_sl5b_changed_assets_are_mirror_equal():
    # Mirror equality of the surfaces this slice may touch, verified on
    # worktree bytes here; git blob-hash equality is recorded in the receipt
    # (core.autocrlf normalizes line endings inside the blobs).
    for name in ("app.js", "index.html"):
        assert (SRC / name).read_bytes() == (MIRROR / name).read_bytes(), name
