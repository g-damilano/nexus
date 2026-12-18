"""Option B providers pane slice — structural contracts (in-process, offline).

Behavioural coverage (boot through the real api()/refresh()/renderers, empty
catalogue gating, per-provider pending/uncertain fences, held-request
independence, stale-epoch and session fences, removal/duplicate selection
hygiene, leave compensation, library round trip, refresh no-steal, sign-out
reset) lives in the node-vm harness
``docs/web-control-centre/option-b-providers-harness-20261214.js``. That harness
runs directly via the agent shell because ``scripts/safe_pytest.py`` blocks
``subprocess.Popen`` under the audit guard (repo precedent: in-process-only
tests under the guard, e.g. tests/test_start_docker_credential.py). This file
pins the static structural contracts that are guard-safe and collectable with
the frozen population: the providers pane markup, the global-only settings
dialog, the epoch/session fences, the compensation path and the mirror
equivalence of the two changed assets. No subprocess, no network, no browser,
no fixture serving.
"""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/nexus/management/static"
MIRROR = ROOT / "nexus/management/static"

# Every provider-pane id that must exist exactly once in the workspace pane.
PANE_IDS = (
    "providers", "providers-title", "providers-library", "provider-refresh",
    "provider-scope", "provider-list", "provider-select", "provider-setup-panel",
    "provider-setup-title", "provider-library-version", "provider-phase",
    "provider-credentials-form", "provider-credential-fields", "provider-username",
    "provider-password", "provider-stage", "provider-test", "provider-complete",
    "provider-cancel", "provider-result",
)


def _src(rel: str) -> str:
    return (STATIC / rel).read_text(encoding="utf-8")


def _between(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    stop = text.index(end, begin + len(start))
    return text[begin:stop]


def _providers_section(html: str) -> str:
    return _between(html, '<section id="providers"', '<section id="editor"')


def _settings_dialog(html: str) -> str:
    return _between(html, '<dialog id="settings-dialog"', '</dialog>')


# ---------------------------------------------------------------- index.html

def test_providers_pane_section_contract():
    html = _src("index.html")
    section = _providers_section(html)
    assert '<section id="providers" class="nx-panel nx-stack nx-v10-service-providers" aria-labelledby="providers-title" hidden>' in section
    assert '<h2 id="providers-title" tabindex="-1">VPN providers</h2>' in section
    # The pane states its own boundary: global settings stay in Settings, and
    # nothing here starts, applies or verifies a VPN automatically.
    assert "Global settings stay in Settings" in section
    assert "nothing here starts, applies or verifies a VPN automatically" in section
    for pane_id in PANE_IDS:
        assert f'id="{pane_id}"' in section, pane_id


def test_providers_pane_placement_inside_workspace_before_editor():
    html = _src("index.html")
    # Workspace order: overview, scoped service, providers pane, editor.
    assert (html.index('id="control-service"')
            < html.index('<section id="providers"')
            < html.index('<section id="editor"'))


def test_provider_credentials_form_is_step_one_and_gated():
    html = _src("index.html")
    section = _providers_section(html)
    # Step 1 is the credentials fieldset (disabled until the row allows staging).
    assert '<fieldset id="provider-credential-fields" class="nx-stack" disabled>' in section
    assert "1 · Provider service credentials" in section
    assert '<button id="provider-stage" class="nx-btn" type="submit">Stage credentials for the sample test</button>' in section
    # Steps 2/3 and cancel ship disabled; the phase/result notes are live regions.
    assert '<button id="provider-test" class="nx-btn nx-btn-primary" type="button" disabled>' in section
    assert '<button id="provider-complete" class="nx-btn" type="button" disabled>' in section
    assert '<button id="provider-cancel" class="nx-btn nx-btn-quiet" type="button" disabled>' in section
    assert '<p id="provider-phase" class="nx-note" role="status" aria-live="polite"></p>' in section
    assert '<p id="provider-result" class="nx-note" role="status" aria-live="polite" hidden></p>' in section
    # Credentials are never persisted in the markup: no autocomplete, bounded length.
    assert 'id="provider-username" class="nx-input" autocomplete="off" maxlength="1024" required' in section
    assert 'id="provider-password" class="nx-input" type="password" autocomplete="off" maxlength="1024" required' in section


def test_settings_dialog_is_global_only():
    html = _src("index.html")
    dialog = _settings_dialog(html)
    # Global items remain: import, accounts, sessions, close.
    assert 'id="settings-import"' in dialog
    assert 'id="settings-accounts"' in dialog
    assert 'id="settings-sessions"' in dialog
    assert 'id="settings-close"' in dialog
    # The availability note stays in the dialog (provider setup moved out).
    assert "Automatic provider-specific retrieval is not available yet" in dialog
    # No provider-setup id survives inside the dialog.
    for pane_id in PANE_IDS:
        assert f'id="{pane_id}"' not in dialog, pane_id
    # No provider-pane element id of any kind remains (the dialog keeps its
    # global buttons — including the guided provider entry — and the global
    # availability note).
    assert 'id="provider' not in dialog
    assert dialog.count("<button") == 5
    # The guided entry is a plain secondary button reusing the existing
    # contract; the row keeps its single primary (Import provider files).
    assert '<button id="settings-providers" class="nx-btn" type="button">Open provider setup</button>' in dialog
    assert dialog.count("nx-btn-primary") == 1
    assert 'id="settings-import" class="nx-btn nx-btn-primary"' in dialog


def test_settings_help_points_to_the_workspace():
    html = _src("index.html")
    dialog = _settings_dialog(html)
    # The disclaimer states the guided-entry relationship (first-run setup and
    # later changes route through the Open provider setup entry).
    assert ("Provider library setup is a guided workspace view: the Open provider setup "
            "entry below takes you there for first-run setup and later provider changes.") in dialog


# ---------------------------------------------------------------- app.js

def test_provider_functions_exist_exactly_once():
    js = _src("app.js")
    for name in ("providerIdentityCounts", "openProviders", "closeProviderView",
                 "renderProviderList", "selectProvider", "currentProvider",
                 "providerPhaseText", "renderProviderSetup", "loadProviderSetup",
                 "providerOperation"):
        assert js.count(f"function {name}(") == 1, name


def test_providers_rail_entry_opens_the_workspace_and_tracks_current():
    js = _src("app.js")
    rail = _between(js, "function renderObjectRail(", "\nfunction renderScopedService(")
    assert 'railButton("Providers", openProviders,' in rail
    assert 'mode === "control" && controlView === "providers"' in rail
    assert 'providers.dataset.presentationKey = "providers";' in rail


def test_open_and_close_provider_view_move_the_epoch_and_clear_state():
    js = _src("app.js")
    opened = _between(js, "function openProviders(", "\nfunction closeProviderView(")
    assert "providerViewEpoch++;" in opened
    assert "loadProviderSetup();" in opened
    assert '$("providers-title").focus();' in opened
    closed = _between(js, "function closeProviderView(", "\nfunction renderProviderList(")
    assert "providerViewEpoch++;" in closed
    assert "providerProjection = null;" in closed
    assert '$("provider-credentials-form").reset();' in closed
    assert '$("provider-list").replaceChildren();' in closed
    # Leaving reconciles the selected row through the shared one-cancel CAS
    # compensation helper; the compensation itself (single POST, no retry,
    # session-scoped visible hold) is pinned in the repair tests below.
    assert "if (capability) cancelProviderDraft(row, capability);" in closed
    assert "providerSelectedId = \"\";" in closed


def test_render_workspace_routes_leaves_through_compensation():
    js = _src("app.js")
    workspace = _between(js, "function renderWorkspace(", "\n// Option B: the object rail")
    assert "const leavingProviders = providersViewActive && controlView !== \"providers\";" in workspace
    assert '$("providers").hidden = controlView !== "providers";' in workspace
    assert "if (leavingProviders) closeProviderView();" in workspace
    assert 'providersViewActive = controlView === "providers";' in workspace


def test_provider_load_is_epoch_and_session_fenced():
    js = _src("app.js")
    load = _between(js, "async function loadProviderSetup(", "\nasync function providerOperation(")
    assert "const view = providerViewEpoch, request = ++providerFetchEpoch, capability = session;" in load
    assert ("if (view !== providerViewEpoch || request !== providerFetchEpoch "
            "|| capability !== session) return;") in load
    # Evidence gate: the runtime must not claim applied state, and the
    # verification scope must be one of the two qualified values.
    assert "if (!Array.isArray(value.providers) || value.runtime_applied !== false" in load
    assert '!["synthetic", "unavailable"].includes(value.verification_scope)' in load
    assert 'throw new Error("Provider setup evidence is unavailable.");' in load
    # Removed or ambiguous selection is never auto-replaced.
    assert "if (value.providers.some((row) => row.id === selected)" in load
    assert '&& providerIdentityCounts().get(selected) === 1) $("provider-select").value = selected;' in load
    assert 'else $("provider-select").value = "";' in load
    assert "Removed or ambiguous selection is never auto-replaced." in load
    # The empty catalogue states the qualified-library requirement.
    assert "No distributable provider libraries are available. A compatible library " in load
    assert "and qualified sample verifier are required." in load
    assert 'option.textContent = "No provider libraries available";' in load


def test_provider_operation_guards_pending_uncertain_and_closed_view():
    js = _src("app.js")
    operation = _between(js, "async function providerOperation(", "\nfunction settingsLibrary(")
    assert "const row = currentProvider(), view = providerViewEpoch, capability = session;" in operation
    # Per-provider pending blocks non-cancel operations for that provider only.
    assert ('if (!row || busy || providerPending.has(row.id) && operation !== "cancel") return;') in operation
    # Uncertain outcome blocks every new non-cancel operation.
    assert 'if (operation !== "cancel" && providerUncertain.has(row.id)) return;' in operation
    # Sample/complete honour the rendered button gating.
    assert ('if (operation === "sample" && $("provider-test").disabled '
            '|| operation === "complete" && $("provider-complete").disabled) return;') in operation
    # A late result reconciles once, guarded by per-provider ownership and the
    # response's own CAS revision; a stale response never cancels credentials
    # staged by a newer operation, and a failed cancel is a visible hold. A row
    # abandoned by an explicit switch while an operation was in flight also
    # reconciles through this branch (the owner-scoped mark is consumed once by
    # that result, and only while this operation still owns the row).
    assert ("if ((view !== providerViewEpoch || providerOperationAbandoned.get(row.id) === owner) && capability === session\n"
            "        && providerOperationOwner.get(row.id) === owner) {") in operation
    assert "expected_revision: closed.revision" in operation
    assert ("Provider cancellation is unconfirmed. Reopen the providers view to "
            "reconcile; no automatic retry was sent.") in operation
    # Error path marks uncertainty with an explicit, non-retrying result.
    assert "providerUncertain.add(row.id);" in operation
    assert "Provider action was refused or incomplete. Refresh its status before continuing." in operation
    assert "Provider request outcome unconfirmed. Refresh before retrying; no automatic retry was sent." in operation


def test_provider_selection_never_auto_selects_ambiguous_identities():
    js = _src("app.js")
    select = _between(js, "function selectProvider(", "\nfunction openSettings(")
    assert "if (counts.get(id) !== 1) return; // Ambiguous identities are never selected." in select
    change = _between(js, '$("provider-select").addEventListener("change"', "\n$(\"provider-refresh\")")
    assert 'const value = $("provider-select").value;' in change
    assert "if (providerIdentityCounts().get(value) !== 1) {" in change
    assert "selectProvider(value);" in change
    rail = _between(js, "function renderProviderList(", "\nfunction selectProvider(")
    assert "Provider identity ambiguous — duplicate provider id; disabled" in rail
    assert "node.disabled = true;" in rail


def test_provider_event_wiring_is_complete():
    js = _src("app.js")
    assert '$("provider-refresh").addEventListener("click", loadProviderSetup);' in js
    assert '$("providers-library").addEventListener("click", () => openLibrary("providers"));' in js
    submit = _between(js, '$("provider-credentials-form").addEventListener("submit"', "\nfor (const id of")
    assert "event.preventDefault();" in submit
    # The form is cleared synchronously before the operation is dispatched, so
    # draft secrets never linger in the DOM after staging.
    assert '$("provider-credentials-form").reset();' in submit
    assert 'providerOperation("credentials", credentials);' in submit
    assert '$("provider-test").addEventListener("click", () => providerOperation("sample"));' in js
    assert '$("provider-complete").addEventListener("click", () => providerOperation("complete"));' in js
    assert '$("provider-cancel").addEventListener("click", () => providerOperation("cancel"));' in js


def test_provider_library_round_trip_reloads_through_the_gated_path():
    js = _src("app.js")
    assert '$("library-close").textContent = $("library-close").textContent' not in js
    opened = _between(js, "function openLibrary(", "\nfunction openAccountTask(")
    assert '"Back to providers"' in opened
    closed = _between(js, "function closeLibrary(", "\n// Option B providers workspace:")
    assert 'else if (libraryOrigin === "providers") {' in closed
    assert "openProviders();" in closed


def test_signed_out_clears_the_whole_providers_view():
    js = _src("app.js")
    signed_out = _between(js, "function signedOut(", "\nasync function api(")
    assert "providerViewEpoch++;" in signed_out
    assert "providerProjection = null;" in signed_out
    assert "providerPending.clear();" in signed_out
    assert "providerUncertain.clear();" in signed_out
    assert "providersViewActive = false;" in signed_out
    assert '$("providers").hidden = true;' in signed_out
    assert '$("provider-list").replaceChildren();' in signed_out
    assert '$("provider-select").value = "";' in signed_out
    assert '$("provider-credentials-form").reset();' in signed_out


def test_phase_labels_cover_the_qualified_state_machine():
    js = _src("app.js")
    labels = _between(js, "const PROVIDER_PHASE_LABELS = {", "\nfunction providerPhaseText(")
    for phase in ("credentials_required", "sample_required", "sample_testing",
                  "sample_verified", "credentials_rejected", "network_error",
                  "tunnel_error", "unsupported_profile", "cleanup_unconfirmed",
                  "setup_unconfirmed", "setup_simulated", "cancelling",
                  "cancelled", "library_changed", "account_state_changed",
                  "account_or_library_changed", "expired", "unavailable"):
        assert f"{phase}:" in labels, phase
    assert "No qualified sample verifier is available." in labels
    # The simulation ceiling is stated on the verified-sample label.
    assert "Sample verification succeeded in simulation only." in labels


def test_providers_pane_uses_canonical_classes_only():
    html = _src("index.html")
    section = _providers_section(html)
    classes = set(re.findall(r'class="([^"]+)"', section))
    allowed = {"nx-panel", "nx-stack", "nx-row", "nx-between", "nx-tight",
               "nx-muted", "nx-btn", "nx-btn-quiet", "nx-btn-primary",
               "nx-note", "nx-field", "nx-input",
               # V10 providers STAGE A inert structural hooks (2026-12-15): the
               # pane root and the provider-list container. Styled only by the
               # later STAGE B CSS slice; inert until then. No other new token.
               "nx-v10-service-providers", "nx-v10-providers"}
    for entry in classes:
        for token in entry.split():
            assert token in allowed, token


def test_changed_assets_are_mirror_equal():
    for name in ("app.js", "index.html"):
        assert (STATIC / name).read_bytes() == (MIRROR / name).read_bytes(), name


def test_no_inner_html_anywhere_in_app_js():
    assert "innerHTML" not in _src("app.js")


# ---------------------------------------------------------------------------
# Repair slice (2026-12-14): P1 focus preservation, P2 request-epoch catch
# fence, P3 credential-secret clearing, P4 switch/leave one-cancel CAS
# compensation, P5 ownership-fenced late reconciliation. Pins are per-line
# fragments of the repaired source; behavioural counterexamples live in the
# node harness docs/web-control-centre/option-b-providers-repair-harness-20261214.js.
# ---------------------------------------------------------------------------


def test_repair_p1_focus_is_restored_by_stable_provider_key():
    js = _src("app.js")
    rail = _between(js, "function renderProviderList(", "\nfunction cancelProviderDraft(")
    assert "const focused = list.contains(document.activeElement) ? document.activeElement : null;" in rail
    assert "const focusKey = focused?.dataset.providerKey;" in rail
    assert "node.dataset.providerKey = row.id;" in rail
    assert "node.dataset.providerKey === focusKey && !node.disabled);" in rail
    assert 'const target = restored || (select.disabled ? $("providers-title") : select);' in rail
    assert "if (target && !target.disabled) target.focus({preventScroll: true});" in rail


def test_repair_p2_load_catch_carries_the_request_epoch_fence():
    js = _src("app.js")
    load = _between(js, "async function loadProviderSetup(", "\nasync function providerOperation(")
    # The catch path carries the same triple fence as the success path, so a
    # superseded request never wipes a newer projection or session.
    guard = "if (view !== providerViewEpoch || request !== providerFetchEpoch || capability !== session) return;"
    assert load.count(guard) == 2


def test_repair_p3_credential_secrets_are_cleared_by_actual_value():
    js = _src("app.js")
    helper = _between(js, "function clearProviderCredentialSecrets(", "\nfunction openProviders(")
    assert '$("provider-username").value = "";' in helper
    assert '$("provider-password").value = "";' in helper
    assert '$("provider-credentials-form").reset();' in helper
    load = _between(js, "async function loadProviderSetup(", "\nasync function providerOperation(")
    # Removed or ambiguous selection clears secrets before the panel hides.
    assert 'if ($("provider-select").value !== selected) clearProviderCredentialSecrets();' in load
    # An unavailable projection also clears before the panel hides.
    assert load.count("clearProviderCredentialSecrets();") == 2


def test_repair_p4_switch_reconciles_previous_row_once_with_cas():
    js = _src("app.js")
    compensation = _between(js, "function cancelProviderDraft(", "\nfunction selectProvider(")
    assert "if (!row?.can_cancel) return;" in compensation
    assert 'operation: "cancel", provider_id: row.id, expected_revision: row.revision' in compensation
    # Exactly one cancel POST is issued; a conflict or failure sets a
    # per-provider visible hold scoped to the issuing session, never retried.
    assert compensation.count('api("/api/provider-setup", "POST", {') == 1
    assert "providerUncertain.add(row.id);" in compensation
    assert "if (session === capability)" in compensation
    select = _between(js, "function selectProvider(", "\nfunction openSettings(")
    assert "const previous = providerProjection?.providers.find((row) => row.id === providerSelectedId);" in select
    assert "if (previous && previous.id !== id && !providerPending.has(previous.id)) {" in select
    assert "cancelProviderDraft(previous, session);" in select
    assert 'providerSelectedId = id;' in select


def test_repair_p4_select_change_routes_valid_switches_through_select_provider():
    js = _src("app.js")
    change = _between(js, '$("provider-select").addEventListener("change"', "\n$(\"provider-refresh\")")
    assert 'const value = $("provider-select").value;' in change
    assert "if (providerIdentityCounts().get(value) !== 1) {" in change
    assert 'providerSelectedId = "";' in change
    assert "selectProvider(value);" in change


def test_repair_p5_late_reconciliation_is_ownership_and_revision_fenced():
    js = _src("app.js")
    operation = _between(js, "async function providerOperation(", "\nfunction settingsLibrary(")
    # Ownership issued per operation; superseded entries fail the identity check.
    assert "const owner = {seq: ++providerOperationSeq};" in operation
    assert "providerOperationOwner.set(row.id, owner);" in operation
    assert "providerOperationOwner.get(row.id) === owner" in operation
    # The late cancel uses the revision from this response's own snapshot, and
    # a failed reconciliation is a session-scoped visible hold, never retried.
    assert "expected_revision: closed.revision" in operation
    assert "if (session === capability) {" in operation
    # Ownership-scoped cleanup: a superseded operation never clears a newer
    # operation's pending state or owner entry for the same provider.
    assert "if (providerOperationOwner.get(row.id) === owner) {" in operation
    assert "providerOperationOwner.delete(row.id);" in operation
    assert "providerPending.delete(row.id);" in operation


def test_repair_state_and_sign_out_cover_the_new_owner_tracking():
    js = _src("app.js")
    assert "let providerOperationSeq = 0;" in js
    assert "const providerOperationOwner = new Map();" in js
    assert 'let providerSelectedId = "";' in js
    signed_out = _between(js, "function signedOut(", "\nasync function api(")
    assert "providerOperationOwner.clear();" in signed_out
    assert 'providerSelectedId = "";' in signed_out


def test_residual_r1_cancel_uncertain_hold_is_session_fenced():
    """R1: the cancel-compensation failure hold is session-scoped.

    A cancel refused under an old session must never mark that session's
    provider uncertain: the hold and its notice sit behind the same session
    fence, in fence-before-hold-before-message order, with exactly one hold
    site so no unfenced path can add it.
    """
    js = _src("app.js")
    compensation = _between(js, "function cancelProviderDraft(", "\nfunction selectProvider(")
    assert compensation.count("providerUncertain.add(row.id);") == 1
    fence = compensation.index("if (session === capability) {")
    hold = compensation.index("providerUncertain.add(row.id);")
    notice = compensation.index('message("Provider cancellation is unconfirmed.')
    assert fence < hold < notice


def test_residual_r2_pending_switch_marks_abandonment_and_reconciles_once():
    """R2: switching away from a pending row marks it abandoned; the late
    branch consumes the marker once; sign-out clears the marker state.
    """
    js = _src("app.js")
    assert "const providerOperationAbandoned = new Map();" in js
    select = _between(js, "function selectProvider(", "\nfunction openSettings(")
    # Mutually exclusive marking: a pending previous row is marked, never
    # cancelled mid-flight (the pending fence keeps blocking that cancel).
    assert "if (previous && previous.id !== id && providerPending.has(previous.id)) {" in select
    assert "providerOperationAbandoned.set(previous.id, providerOperationOwner.get(previous.id));" in select
    operation = _between(js, "async function providerOperation(", "\nfunction settingsLibrary(")
    # The late branch fires on the marker as well as the epoch change, under
    # the same session/ownership fences, and consumes the marker once.
    assert "providerOperationAbandoned.get(row.id) === owner" in operation
    assert "providerOperationAbandoned.delete(row.id);" in operation
    signed_out = _between(js, "function signedOut(", "\nasync function api(")
    assert "providerOperationAbandoned.clear();" in signed_out


def test_residual_r2_abandonment_is_not_a_global_epoch_bump():
    """R2 scoping: the abandonment marker must not be a global epoch bump —
    an explicit switch leaves the in-flight view's epoch and fetch epoch
    untouched, so only the abandoned row reconciles, not the whole view.
    """
    js = _src("app.js")
    select = _between(js, "function selectProvider(", "\nfunction openSettings(")
    assert "providerViewEpoch" not in select
    assert "providerFetchEpoch" not in select