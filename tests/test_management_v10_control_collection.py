"""V10 control-collection behavior slice — static source contracts (in-process, offline).

This slice fixes the confirmed ``serviceCard`` bug (the status track was built
but never appended to the card) and pins the static structural contracts of the
V10 control collection: one ``serviceCard`` builder reused by the overview grid
(6-arg, selectionKey) and the scoped body (5-arg, no selectionKey), the fixed
track order with the status track actually mounted, the identity track whose
name is a control only through ``selectWorkspaceObject`` with the exact
selectionKeys binding, and the display-only search whose matcher is an id
substring / port substring / exact endpoint match with zero HTTP on the path.

The frozen control chain (``servicePresentations``, ``controlBlocker``,
``requestControl``) is pinned as present and structurally unchanged: the busy/
blocker guard, the guard ordering and the plan-confirmation chain are exactly
as the earlier slices adjudicated.

Behavioural coverage lives in the node harness
``docs/web-control-centre/option-b-workspace-harness-20261214.js`` section 15.
This file pins only static source contracts: no subprocess, no network, no
browser, no DOM engine, no CSS/geometry assertions (style custody belongs to
the CSS slice), and no fixture serving. Mirror equality is asserted because
this slice edits ``src/nexus/management/static/app.js`` with its exact mirror.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

TRACK_CLASSES = (
    "nx-v10-service-identity",
    "nx-v10-service-status",
    "nx-v10-service-address",
    "nx-v10-service-actions",
    "nx-v10-service-details",
)


def _app() -> str:
    return (STATIC / "app.js").read_text(encoding="utf-8")


def _selector(name: str) -> str:
    """The canonical region from a function declaration to the next top-level function."""
    app = _app()
    start = app.index(f"function {name}(")
    return app[start:app.index("\nfunction ", start + 1)]


# ---------------------------------------------------------------- mirror equality


def test_app_and_index_mirror_are_byte_equal():
    for name in ("app.js", "index.html"):
        source = (STATIC / name).read_bytes()
        mirror = (MIRROR / name).read_bytes()
        assert source == mirror, f"{name} mirror drifted"


# ---------------------------------------------------------------- one builder, two call shapes


def test_service_card_builder_is_declared_exactly_once():
    app = _app()
    assert app.count("function serviceCard(") == 1
    body = _selector("serviceCard")
    # The sixth parameter is the optional selection key; the default null keeps
    # every legacy call shape valid and unchanged.
    assert "function serviceCard(presentation, index, openDetails, " \
           "installationReasons, idPrefix, selectionKey = null) {" in body


def test_grid_call_passes_six_arguments_with_the_selection_key():
    app = _app()
    assert app.count('serviceCard(presentation, index, openDetails, installationReasons, "", key)') == 1


def test_scoped_call_reuses_the_builder_without_a_selection_key():
    app = _app()
    call = ('serviceCard(selected, presentations.indexOf(selected), '
            'openDetails, installationReasons, "scoped")')
    assert app.count(call) == 1
    # Exactly five arguments — the sixth selection key is not passed, so the
    # scoped body never becomes a second selection control.
    assert call.count(",") == 4
    assert "key" not in call


# ---------------------------------------------------------------- fixed track order, status mounted


def test_status_track_is_built_and_actually_mounted_on_the_card():
    body = _selector("serviceCard")
    assert 'const status = element("div", undefined, "nx-v10-service-status");' in body
    # The confirmed bug: the track was previously a detached build product.
    assert "card.append(status);" in body


def test_card_tracks_are_appended_in_the_fixed_order():
    body = _selector("serviceCard")
    markers = [
        ("identity", 'card.append(identity);'),
        ("status", "card.append(status);"),
        ("address", "card.append(addressTrack);"),
        ("rule", 'card.append(element("hr", undefined, "nx-rule"));'),
        ("actions", "card.append(actions);"),
        ("details", "card.append(details);"),
    ]
    positions = [body.index(marker) for _, marker in markers]
    assert positions == sorted(positions), "track order must be identity/status/address/rule/actions/details"


def test_all_track_class_hooks_exist_exactly_once_each():
    body = _selector("serviceCard")
    for hook in TRACK_CLASSES:
        # The actions track shares its element with "nx-row", so the hook is
        # matched as a bare class name, not a full quoted class list.
        assert body.count(hook) == 1, f"track hook {hook} missing or duplicated"


# ---------------------------------------------------------------- identity track and name control


def test_name_is_a_control_only_through_the_existing_selection_path():
    body = _selector("serviceCard")
    assert 'const title = button(name, () => selectWorkspaceObject(selectionKey), undefined);' in body
    assert 'title.classList.add("nx-v10-service-name");' in body
    # The name button carries the exact presentation key for focus restoration.
    assert "title.dataset.presentationKey" in body


def test_ambiguous_or_unbound_identity_renders_a_plain_heading():
    body = _selector("serviceCard")
    # The only heading branch: no button, no other-object selection when the
    # caller passed no selection key (ambiguous/null key).
    assert 'titleBox.append(element("h3", name));' in body
    # No second eligibility algorithm: the builder never computes keys itself.
    assert "selectionKeys(" not in body


def test_name_button_and_heading_are_inside_the_identity_track():
    body = _selector("serviceCard")
    identity_start = body.index('const identity = element("div", undefined, "nx-v10-service-identity");')
    identity_end = body.index("card.append(identity);")
    identity_block = body[identity_start:identity_end]
    assert 'titleBox.append(element("h3", name));' in identity_block
    assert "() => selectWorkspaceObject(selectionKey)" in identity_block


# ---------------------------------------------------------------- search is display-only


def test_search_input_has_exactly_one_listener_that_only_renders():
    app = _app()
    listener = '''$("service-search").addEventListener("input", () => {
  servicesSearchQuery = $("service-search").value;
  renderServices();
});'''
    assert app.count(listener) == 1
    # Zero HTTP on the search path: the handler issues no request of any kind.
    handler_body = listener[listener.index("() => {"):]
    assert "api(" not in handler_body
    assert "fetch(" not in handler_body


def test_search_state_is_session_bound_and_cleared_on_sign_out():
    app = _app()
    assert app.count("let servicesSearchQuery = ") == 1
    assert 'servicesSearchQuery = "";' in app
    assert '$("service-search").value = "";' in app


def test_render_services_filters_after_all_state_is_computed_unfiltered():
    body = _selector("renderServices")
    # presentations and keys are computed from the unfiltered read model; only
    # the visible list is filtered. Selection, rail, draft and projection are
    # untouched by the query.
    assert "const presentations = servicePresentations();" in body
    assert "const keys = selectionKeys(presentations);" in body
    assert ".filter((entry) => serviceMatchesQuery(entry.presentation.service, query))" in body
    presentations_pos = body.index("const presentations = servicePresentations();")
    keys_pos = body.index("const keys = selectionKeys(presentations);")
    filter_pos = body.index(".filter((entry) => serviceMatchesQuery(entry.presentation.service, query))")
    # The read model and the key binding are computed from the unfiltered read
    # model; only the visible list is filtered, after both exist.
    assert filter_pos > presentations_pos and filter_pos > keys_pos


def test_search_matcher_is_id_substring_port_substring_exact_endpoint():
    body = _selector("serviceMatchesQuery")
    # service-id: substring, case-normalised.
    assert "service.service_id.toLocaleLowerCase().includes(query)" in body
    # port: substring.
    assert "String(service.port).includes(query)" in body
    # endpoint id: EXACT match only — never a substring, no partial endpoint leak.
    assert "(service.endpoint_ids || []).some((id) => id.toLocaleLowerCase() === query)" in body
    # No request issuance inside the matcher.
    assert "api(" not in body
    assert "fetch(" not in body


def test_count_text_states_visible_over_total_truthfully():
    body = _selector("renderServices")
    assert 'Showing ${visible.length} of ${presentations.length} service records.' in body
    assert "Search changes only what is displayed" in body


# ---------------------------------------------------------------- frozen control chain


def test_frozen_control_functions_are_present_and_guarded():
    app = _app()
    assert app.count("function servicePresentations(") == 1
    assert app.count("function controlBlocker(") == 1
    assert app.count("async function requestControl(") == 1
    # The busy/blocker guard is the entry gate of requestControl, unchanged.
    request_body = _selector("requestControl")
    assert "if (busy || controlBlocker(row, action)) return;" in request_body
    # The two-step plan-confirmation chain is intact: plan first, review for
    # non-start actions, opaque token forwarded only from this exact plan.
    assert 'api("/api/service-control/plan", "POST", body)' in request_body
    assert "if (plan.impact_token != null) body.impact_token = plan.impact_token;" in request_body


def test_control_blocker_guard_order_is_unchanged():
    body = _selector("controlBlocker")
    guards = [
        "if (!controlFresh)",
        "if (controlProjection.runtime_binding",
        'if (action !== "stop"',
        "if (!row)",
        "if (row.operation_pending)",
    ]
    positions = [body.index(marker) for marker in guards]
    assert positions == sorted(positions), "controlBlocker guard order is part of the frozen contract"


def test_action_buttons_bind_the_frozen_request_control_path():
    body = _selector("serviceCard")
    assert "() => requestControl(service.service_id, action)" in body
    # Per-action datasets keep the existing reason-id and binding chain.
    assert 'node.dataset.controlAction = action;' in body
    assert "node.dataset.controlServiceId = service.service_id;" in body
    # Reason ids stay unique between grid and scoped body via idPrefix.
    assert "control-reason-${index}-${localReasons.size}" in body