"use strict";
let csrf = "";
let session = sessionStorage.getItem("nexus.management.session") || localStorage.getItem("nexus.management.session") || "";
let adminPasswordMode = false;
let initialisationMode = false;
let settingsReturnMode = "control";
let providerProjection = null;
let providerViewEpoch = 0;
let providerFetchEpoch = 0;
let providerCatalogFetchEpoch = 0;
// Provider HTTP transport seam slice 3: informational consent sub-panel state.
// Dedicated fetch epoch so the consent read never cancels or is cancelled by
// the catalog or provider-setup reads; pending fence guards the one POST.
let providerTransportFetchEpoch = 0;
let providerTransportPending = false;
let providerTransportServices = null;
// Provider custom injection slice 7: in-memory pre-qualification sub-panel
// state. The catalog load populates the service select; the chosen .ovpn is
// read with FileReader into memory as base64 and POSTed exactly once to the
// existing qualification route. Pending fence guards the one POST; nothing is
// stored, and the state is session-bound (cleared on sign-out).
let providerCustomInjectionServices = null;
let providerCustomInjectionPending = false;
// Provider catalog update evaluation slice 10: candidate-catalog evaluation
// sub-panel state. The chosen .json is read with file.arrayBuffer() into
// memory, base64-encoded in 32 KiB chunks and POSTed exactly once to the
// existing evaluation route through the shared CSRF api() path. Pending fence
// guards the one POST; evaluation only (applying an update stays a reviewed
// custody act); nothing is stored, and the state is session-bound (cleared on
// sign-out).
let providerCatalogUpdatePending = false;
const providerPending = new Set();
const providerUncertain = new Set();
// Rows abandoned by an explicit switch while an operation was still in flight:
// the switch must not issue a mid-flight cancel (the pending fence blocks it),
// so the row is marked here and the operation's own result reconciles it once
// through the late path, with its CAS revision and the ownership/session
// fences. Session-bound: cleared with the rest of the provider state on
// sign-out. The mark is owner-scoped — the value is the exact in-flight
// operation's owner token, so a newer operation's result only reconciles
// through the mark when the mark belongs to its own owner: a stale mark from
// a failed older operation can never cancel credentials staged by newer work,
// and the owning operation consumes its own mark even when it fails.
const providerOperationAbandoned = new Map();
// Bounded per-provider operation ownership: at most one entry per provider id.
// A late operation result may reconcile (cancel once, with CAS) only while its
// sequence number is still the latest issued for that provider, so a stale
// result after leave→reopen never cancels credentials staged by a newer
// operation. Entries are removed on sign-out and when superseded.
let providerOperationSeq = 0;
const providerOperationOwner = new Map();
// Canonical committed provider selection, mirrored wherever the select value
// is committed, so an explicit switch knows the previous row even after the
// DOM value has already changed (the select change event fires post-change).
let providerSelectedId = "";
let snapshot = null;
let endpoints = [];
let accountProjection = null;
let accountInventoryFresh = false;
const accountSelected = new Set();
let statusProjection = null;
let statusReceivedAt = 0;
let diagnosticsExpiryTimer = null;
let controlProjection = null;
let controlFresh = false;
let configurationConflict = false;
let cancelControlReview = null;
let historyPreview = null;
let archiveExport = null;
let archivePreview = null;
let historyTask = "overview";
let historyContext = null;
let historyReturnFocus = null;
let historyReturnToRepair = false;
let draft = null;
let busy = false;
let importRefreshPending = false;
let runtimeLogGeneration = 0;
let runtimeLogPending = false;
let runtimeLogFresh = null;
// Per-request owner token: only the request that owns the pending slot may
// clear it and re-enable the buttons, so a late response from an older request
// never clobbers a newer request or the signed-out state.
let runtimeLogRequestOwner = null;
// Inventory change review (Library task). The baseline id is memory-only and
// bound to the exact session token that captured it; it is cleared on
// sign-out, on any 401 and on every new login. No persistence, no auto-advance
// and no auto-retry: every capture/review/replace is one explicit action.
let inventoryBaseline = null; // {session, id} of the captured baseline, or null
let inventoryReviewGeneration = 0;
let inventoryReviewPending = false;
let inventoryReviewOwner = null;
let inventoryConflict = null; // {reason, current} awaiting an explicit operator choice
let inventoryReplaceConfirm = false; // Replace baseline needs its own confirm step
let mode = "control";
let controlView = "overview";
// Option B selected-object context: in-memory object-rail selection only. It is
// never mapped to a different configuration, survives refresh, and is cleared
// on sign-out. Runtime-only objects keep their own identity; nothing is
// auto-selected when a selection stops being available.
let workspaceSelection = null;
// V10 control-collection search (slice 3, 2026-12-15): session-bound,
// display-only state. It filters which records the collection grid displays —
// never membership, action eligibility, the control projection, the workspace
// selection, the draft or the read model (runtime cleanup records stay in it
// and in the rail regardless of the query). It resets with the session.
let servicesSearchQuery = "";
// V10 nav presentation destination (slice 1): which rail destination the
// operator is on — "control" (the overview and the services collection),
// "services" (the saved/runtime collection, or the scoped context of the
// remembered selection when one is active), with the providers workspace and
// status mode read from the existing view state. The destination is the
// presentation authority: the visible surfaces (renderScopedService) and the
// current entry (renderObjectRail, renderWorkspaceNav) follow it, never the
// selection alone. It is set only by explicit nav/selection actions, never
// re-derived from the selection at render time, and resets with the session.
let navDestination = "control";
let providersViewActive = false; // Option B providers workspace: session-bound view state.
// V10 selected-service workspace (slice 2, 2026-12-14): session-bound section
// state inside the scoped service view. Presentation-only — it never changes
// the selection, the destination, the draft or the evidence; it resets on
// sign-out and on every new selection, survives refresh on the same key, and
// never re-derives a selection for a stale or ambiguous key.
let workspaceTab = "overview";
const workspaceTabs = [
  {key: "overview", label: "Overview"},
  {key: "configuration", label: "Configuration"},
  {key: "evidence", label: "Connection evidence"},
  {key: "route", label: "Route & impact"},
];
let libraryOrigin = "overview";
let libraryTask = "overview";
let libraryReturnFocus = null;
let accountContext = null;
let importedAccountTarget = null;
let batchMode = false;
let batchFiles = [];
let batchAttempts = [];
let authorizationNotice = "";
const $ = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function icon(name) {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.classList.add("nx-icon");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const use = document.createElementNS(SVG_NS, "use");
  use.setAttribute("href", `/icons.svg#nx-${name}`);
  svg.append(use);
  return svg;
}
function button(text, action, iconName, primary = false) {
  const node = element("button", undefined, `nx-btn${primary ? " nx-btn-primary" : ""}`);
  node.type = "button";
  if (iconName) node.append(icon(iconName));
  node.append(document.createTextNode(text));
  node.disabled = busy;
  node.addEventListener("click", (...args) => { if (!busy) action(...args); });
  return node;
}
function stateLabel(text, warning = false) {
  const node = element("span", undefined, `nx-state ${warning ? "nx-degraded" : "nx-unknown"}`);
  node.append(icon(warning ? "warning" : "unknown"), document.createTextNode(text));
  return node;
}
function message(text, error = false) {
  if (!session && authorizationNotice) {
    text = authorizationNotice;
    error = true;
  }
  $("message").textContent = text;
  $("message").hidden = !text;
  $("message").classList.toggle("nx-note-error", error);
}
function renderLoginMode() {
  $("initialise-confirm").hidden = !initialisationMode;
  $("confirm-password").required = initialisationMode;
  $("initialise-cancel").hidden = !initialisationMode;
  $("remember-choice").hidden = !adminPasswordMode;
  $("revoke-sessions").hidden = !adminPasswordMode || initialisationMode;
  $("settings-sessions").hidden = !adminPasswordMode || initialisationMode;
  $("sign-in").textContent = initialisationMode ? "Create password and open Nexus" : "Sign in";
  if (initialisationMode) {
    $("login-title").textContent = "Create administrator password";
    $("login-secret-label").textContent = "Administrator password";
    $("token").autocomplete = "new-password";
    $("login-guidance").textContent = "Set your administrator password once, here in Nexus. Use it for normal sign-in on your devices.";
    $("login-help").textContent = "Use 8–256 characters and confirm the same password. No VPN starts. HTTP on a trusted LAN does not encrypt your password or session.";
  } else {
    $("login-title").textContent = "Administrator sign in";
    $("login-secret-label").textContent = "Administrator password";
    $("token").autocomplete = "current-password";
    $("login-guidance").textContent = "Sign in to manage Nexus with your administrator password.";
    $("login-help").textContent = "Remembered devices stay signed in for 30 days, including management restarts. HTTP on a trusted LAN does not encrypt your password or session.";
  }
}
function signedOut(reason = "expired") {
  if (initialisationMode) { initialisationMode = false; adminPasswordMode = false; }
  authorizationNotice = reason === "logout"
    ? "Signed out. Local drafts and temporary inputs were cleared. Sign in again with your administrator password."
    : "Local authorization ended. Local service drafts and temporary inputs were cleared. Drafts are not retained across sign-in because operator and instance continuity cannot be proved. No operation will be replayed. Sign in again to start a new draft.";
  clearDraft();
  runtimeLogGeneration += 1;
  runtimeLogPending = false;
  runtimeLogFresh = null;
  runtimeLogRequestOwner = null;
  $("runtime-log-status").textContent = "";
  $("runtime-log-status").hidden = true;
  $("runtime-log-status").classList.remove("nx-note-error");
  $("runtime-log-evidence").replaceChildren();
  $("runtime-log-evidence").hidden = true;
  $("runtime-log-from").value = "";
  $("runtime-log-to").value = "";
  $("runtime-log-limit").value = "64";
  $("runtime-log-run").disabled = false;
  $("runtime-log-export").disabled = true;
  // Inventory review state is session-bound: never survives sign-out or 401.
  inventoryReviewGeneration += 1;
  inventoryReviewPending = false;
  inventoryReviewOwner = null;
  inventoryBaseline = null;
  inventoryConflict = null;
  inventoryReplaceConfirm = false;
  inventoryReviewStatus("");
  $("inventory-review-results").replaceChildren();
  $("inventory-review-results").hidden = true;
  $("inventory-conflict").hidden = true;
  $("inventory-replace-confirm").hidden = true;
  updateInventoryReviewControls();
  libraryTask = "overview";
  libraryReturnFocus = null;
  accountContext = null;
  importedAccountTarget = null;
  $("account-context-targets").textContent = "";
  $("account-context").hidden = true;
  $("import-account-action").hidden = true;
  $("import-account-action").textContent = "Set up imported endpoint account";
  $("account-scope").textContent = "";
  $("return-to-selection").hidden = true;
  controlView = "overview";
  workspaceSelection = null;
  // V10 collection search is session-bound too: no stale query survives the
  // session, and the input is cleared with it.
  servicesSearchQuery = "";
  $("service-search").value = "";
  // The quick-switch disclosure is session-bound too: it closes on sign-out.
  $("workspace-shortcuts").open = false;
  // The grid focus origin is session-bound too: no stale origin survives sign-out.
  selectionOriginKey = null;
  // V10 selected-service section state is session-bound too: no stale section
  // survives sign-out.
  workspaceTab = "overview";
  // V10 nav presentation state is session-bound too: no stale destination or
  // dialog origin survives sign-out.
  navDestination = "control";
  settingsNavOrigin = null;
  libraryOrigin = "overview";
  snapshot = null;
  endpoints = [];
  statusProjection = null;
  statusReceivedAt = 0;
  if (diagnosticsExpiryTimer) clearTimeout(diagnosticsExpiryTimer);
  diagnosticsExpiryTimer = null;
  $("services").replaceChildren();
  for (const id of ["status-services", "advanced-services", "account-endpoints"]) $(id).replaceChildren();
  for (const id of ["library-summary", "account-summary", "account-result", "import-result"]) $(id).textContent = "";
  $("library-tasks").open = false;
  $("profile-import").open = false;
  clearArchiveReview();
  historyTask = "overview";
  historyContext = null;
  historyReturnFocus = null;
  historyReturnToRepair = false;
  $("history-tools").open = false;
  renderHistoryTask();
  if ($("history-dialog").open) $("history-dialog").close();
  historyPreview = null;
  $("history-form").reset();
  $("history-review").replaceChildren();
  $("history-result").textContent = "";
  $("history-result").hidden = true;
  if (cancelControlReview) cancelControlReview();
  $("control-review").replaceChildren();
  controlProjection = null;
  controlFresh = false;
  csrf = "";
  session = "";
  $("token").value = "";
  $("confirm-password").value = "";
  mode = "control";
  sessionStorage.removeItem("nexus.management.session");
  localStorage.removeItem("nexus.management.session");
  $("import-form").reset();
  $("account-form").reset();
  accountProjection = null;
  accountSelected.clear();
  $("account-endpoints").replaceChildren();
  $("account-fields").disabled = true;
  $("login").hidden = false;
  if ($("settings-dialog").open) $("settings-dialog").close("signed-out");
  providerViewEpoch++;
  providerProjection = null;
  providerPending.clear();
  providerUncertain.clear();
  providerOperationAbandoned.clear();
  providerOperationOwner.clear();
  providersViewActive = false;
  $("providers").hidden = true;
  $("provider-list").replaceChildren();
  $("provider-catalog-list").replaceChildren();
  $("provider-catalog-status").textContent = "";
  providerTransportFetchEpoch++;
  providerTransportPending = false;
  providerTransportServices = null;
  $("provider-transport-services").replaceChildren();
  $("provider-transport-status").textContent = "";
  $("provider-transport-result").textContent = "";
  $("provider-transport-result").hidden = true;
  $("provider-transport-record").disabled = true;
  providerCustomInjectionServices = null;
  providerCustomInjectionPending = false;
  $("provider-custom-injection-service").replaceChildren();
  $("provider-custom-injection-service").disabled = true;
  $("provider-custom-injection-credential").textContent = "";
  $("provider-custom-injection-file").value = "";
  $("provider-custom-injection-file").disabled = true;
  $("provider-custom-injection-submit").disabled = true;
  $("provider-custom-injection-result").textContent = "";
  $("provider-custom-injection-result").hidden = true;
  providerCatalogUpdatePending = false;
  $("provider-catalog-update-file").value = "";
  $("provider-catalog-update-file").disabled = true;
  $("provider-catalog-update-submit").disabled = true;
  $("provider-catalog-update-result").textContent = "";
  $("provider-catalog-update-result").hidden = true;
  $("provider-select").value = "";
  providerSelectedId = "";
  $("provider-credentials-form").reset();
  $("provider-setup-panel").hidden = true;
  $("provider-select").replaceChildren();
  $("provider-phase").textContent = "";
  $("provider-library-version").textContent = "";
  $("provider-result").textContent = "";
  $("provider-result").hidden = true;
  renderLoginMode();
  // Option B surfaces are session-bound: the object rail and the scoped
  // service section must disappear with their evidence, never persist stale
  // session-derived entries after sign-out.
  renderObjectRail();
  renderScopedService();
  for (const id of ["workspace", "mode-nav", "advanced-toggle", "settings-open", "workspace-nav", "nav-menu-toggle"]) $(id).hidden = true;
  resetWorkspaceNav();
  message(authorizationNotice, true);
  $("token").focus();
}
async function api(path, method = "GET", body) {
  // Bind the 401 sign-out to the exact session this request used: a late 401
  // from an older session must never clear a newer signed-in session. The
  // initial anonymous first-run setup keeps its 401 sign-out semantics.
  const sentSession = session;
  const response = await fetch(path, {
    method, credentials: "omit",
    headers: {"Content-Type": "application/json", "X-Nexus-CSRF": csrf, "X-Nexus-Session": session,
      ...(["/api/configuration", "/api/services"].includes(path) ? {"X-Nexus-Configuration-Protocol": "incarnation-v1"} : {}),
      // ND-05 routing-scope fence: qualification_fence.FENCED_OPERATIONS is the
      // source of truth for this pair list. Attest exactly once on a fenced
      // operation so real-browser mutations are not refused 403.
      ...([["POST", "/api/services"], ["PUT", "/api/services"],
          ["POST", "/api/service-control/plan"], ["POST", "/api/service-control/action"]]
        .some(([m, p]) => m === method && p === path)
        ? {"X-Nexus-Routing-Scope-Attestation": "nexus.routing-scope/1"} : {})},
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  if (response.status === 401 && session === sentSession) signedOut();
  const text = await response.text();
  let value;
  try { value = JSON.parse(text); } catch (_) { value = {error: text}; }
  if (!response.ok) {
    const error = new Error(value.error || "Local management request failed.");
    error.status = response.status;
    error.reason = value.reason;
    error.reasons = Array.isArray(value.reasons) ? value.reasons : [];
    // Bounded inventory enrichment: ONLY the two inventory review endpoints
    // and ONLY the fixed conflict reason retain the validated opaque
    // current_baseline_id (shape-checked string, or explicit null). Nothing
    // beyond this allowlist is copied; every other error semantic is unchanged.
    if ((path === "/api/inventory/baseline" || path === "/api/inventory/changes")
        && response.status === 409 && value.reason === "inventory_baseline_conflict") {
      const current = value.current_baseline_id;
      if (typeof current === "string" && INVENTORY_BASELINE_ID_SHAPE.test(current)) error.current_baseline_id = current;
      else if (current === null) error.current_baseline_id = null;
    }
    throw error;
  }
  return value;
}
function showMode(next, focus = false) {
  if (controlView === "library" && (next !== "control" || focus)) clearLibrarySecrets();
  captureDraftFields();
  if (next === "control" && focus) controlView = "overview";
  mode = next;
  $("control").hidden = mode !== "control";
  $("status").hidden = mode !== "status";
  for (const value of ["control", "status"]) {
    if (value === mode) $(`${value}-tab`).setAttribute("aria-current", "page");
    else $(`${value}-tab`).removeAttribute("aria-current");
  }
  renderWorkspace();
  if (focus) $(`${mode}-title`).focus();
}
function advancedPreference() {
  try { return localStorage.getItem("nexus.management.advanced") === "true"; }
  catch (_) { return false; }
}
function showAdvanced() {
  $("advanced-panel").hidden = !$("advanced").checked || (mode === "control" && controlView !== "overview");
}
function captureDraftFields() {
  if (!draft) return;
  draft.values.service_id = draft.service ? draft.service.service_id : $("service-id").value;
  draft.values.port = $("port").value;
}
function updateDraftContext() {
  $("draft-context").hidden = !draft || (mode === "control" && controlView === "editor");
  $("draft-summary").textContent = draft
    ? `${draft.dirty ? "Unsaved changes" : "Editing draft"} · ${draft.values.service_id || "New service"}${draft.stale ? " · saved revision changed" : ""}`
    : "";
}
function renderWorkspace() {
  $("control-overview").hidden = controlView !== "overview";
  $("editor").hidden = controlView !== "editor" || !draft;
  $("library").hidden = controlView === "editor" || controlView === "providers";
  // Providers is a first-class workspace view. Leaving it clears staged
  // credential forms and issues the same cancellation compensation as before
  // (failed compensation is reported, never retried silently).
  const leavingProviders = providersViewActive && controlView !== "providers";
  $("providers").hidden = controlView !== "providers";
  if (leavingProviders) closeProviderView();
  providersViewActive = controlView === "providers";
  if (controlView !== "library") $("library-tasks").open = false;
  updateDraftContext();
  renderLibraryTask();
  showAdvanced();
  renderObjectRail();
  renderScopedService();
  renderWorkspaceNav();
}
// Option B: the object rail is generated only from real joined configuration/
// runtime/status objects (servicePresentations). Selection keys bind the exact
// service identity; runtime-only objects are never mapped to another config.
// Anonymous legacy identity follows the existing uniqueness rule: selectable
// only while its port is unambiguous, so a duplicate port never rebinds the
// selection to another object.
function selectionKeys(presentations) {
  const anonymousPorts = new Map();
  const identityCounts = new Map();
  for (const {service} of presentations) {
    if (!service.service_id && !service.runtimeOnly) {
      anonymousPorts.set(service.port, (anonymousPorts.get(service.port) || 0) + 1);
    }
    const identity = service.runtimeOnly ? `runtime|${service.service_id}`
      : service.service_id ? `saved|${service.service_id}` : null;
    if (identity) identityCounts.set(identity, (identityCounts.get(identity) || 0) + 1);
  }
  return presentations.map(({service}) => {
    // Uniqueness covers saved and runtime ids too: an out-of-band duplicate
    // service_id makes every matching entry ambiguous — no chip is current,
    // no first-match binding exists, and the entry is disabled with an
    // explicit reason (the same rule as duplicate anonymous ports).
    const identity = service.runtimeOnly ? `runtime|${service.service_id}`
      : service.service_id ? `saved|${service.service_id}` : null;
    if (identity && identityCounts.get(identity) > 1) return null;
    if (service.runtimeOnly) return `runtime|${service.service_id}`;
    if (service.service_id) return `saved|${service.service_id}`;
    return anonymousPorts.get(service.port) === 1 ? `legacy|${service.port}` : null;
  });
}
function railButton(label, action, iconName, current) {
  // Any usable rail entry closes the quick-switch disclosure it lives in; the
  // disabled/busy/session guard keeps blocked activations inert.
  const node = button(label, () => {
    if (node.disabled || busy || !session) return;
    $("workspace-shortcuts").open = false;
    action();
  }, iconName);
  node.classList.add("nx-object-item");
  if (current) node.setAttribute("aria-current", "true");
  return node;
}
// Focus origin of the current selection: the grid name button a selection
// started from, when it is a mounted grid control. Cleared on every
// selection that did not originate in the grid.
let selectionOriginKey = null;
function selectWorkspaceObject(key) {
  if (busy || !session) return;
  // Focus origin: only the exact mounted grid name control for this key is
  // recorded, so Back can never restore a different row. Rail and programmatic
  // selections never originate in the grid and keep the overview-title return.
  if (key) {
    const focused = document.activeElement;
    selectionOriginKey = focused && focused.dataset.workspaceKey === key ? key : null;
  }
  workspaceSelection = key;
  // A new selection always starts at the Overview section: section state is
  // presentation-only and never carries across objects.
  workspaceTab = "overview";
  // Choosing an object is a Services-destination action: the scoped view (or,
  // when cleared, the collection) is presented under Services, and the rail
  // active state follows the presentation destination — never the selection
  // alone. Clearing keeps the old overview semantics exactly.
  navDestination = key ? "services" : "control";
  controlView = "overview";
  showMode("control");
  if (key) {
    // A valid selection closes the quick-switch disclosure; the summary
    // control remains the way to reopen it.
    $("workspace-shortcuts").open = false;
    $("control-service-title").focus();
  } else {
    // Back returns focus to the originating grid name only when it is still
    // an enabled mounted control for the same key; otherwise the overview title.
    const origin = selectionOriginKey ? [...$("services").querySelectorAll("button")].find((node) =>
      node.dataset.workspaceKey === selectionOriginKey && !node.disabled) : null;
    selectionOriginKey = null;
    (origin || $("control-title")).focus();
  }
}
// V10 selected-service workspace (slice 2, 2026-12-14): section switching is
// presentation state only — no HTTP, no selection/destination/draft/evidence
// change. The same section survives a refresh on the same key; sign-out and
// every new selection reset it to Overview. An unknown key is ignored rather
// than guessed at, so a stale value can never present another section.
function selectWorkspaceTab(key) {
  if (busy || !session) return;
  if (!workspaceTabs.some((tab) => tab.key === key)) return;
  workspaceTab = key;
  renderScopedService();
}
function renderObjectRail() {
  const rail = $("object-rail");
  // Capture focus before rebuild: if it is inside the rail, restore the
  // matching control by presentation key (the scoped-body/service pattern).
  // Never steal focus from outside the rail; never leave it on <body> when a
  // fallback exists.
  const focused = rail.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = focused?.dataset.presentationKey;
  rail.replaceChildren();
  rail.hidden = !session;
  if (!session) return;
  // Current entries follow the display destination, never the remembered key:
  // Overview is current on the Control destination regardless of any retained
  // selection; a service chip is current only on the Services destination.
  const overview = railButton("Overview", () => {
    // The Overview shortcut is a fresh presentation, never a row return: the
    // remembered grid origin is cleared so no stale row is restored.
    selectionOriginKey = null;
    selectWorkspaceObject(null);
  }, "globe",
    mode === "control" && controlView === "overview" && navDestination === "control");
  overview.dataset.presentationKey = "overview";
  rail.append(overview);
  const presentations = servicePresentations();
  const keys = selectionKeys(presentations);
  for (const [index, presentation] of presentations.entries()) {
    const {service} = presentation;
    const key = keys[index];
    if (key === null) {
      // Ambiguous identity: shown for discovery, never selectable, because no
      // stable binding exists (mirrors the existing uniqueness rule).
      if (service.service_id || service.runtimeOnly) {
        const node = railButton(service.service_id, () => {}, "globe", false);
        node.disabled = true;
        node.dataset.blocked = "true";
        const reason = service.runtimeOnly
          ? "Runtime identity ambiguous — duplicate runtime service id; disabled"
          : "Service identity ambiguous — duplicate service id; disabled";
        node.title = reason;
        node.setAttribute("aria-label", reason);
        rail.append(node);
      } else {
        const node = railButton(`Legacy listener ${service.port} — identity ambiguous`, () => {}, "globe", false);
        node.disabled = true;
        node.dataset.blocked = "true";
        rail.append(node);
      }
      continue;
    }
    const chip = railButton(service.service_id || `Legacy listener ${service.port}`,
      () => selectWorkspaceObject(key), "globe",
      mode === "control" && controlView === "overview" && navDestination === "services"
        && workspaceSelection === key);
    chip.dataset.presentationKey = key;
    rail.append(chip);
  }
  const add = railButton("Add service", () => { if (!busy && session) openEditor(); }, "plus",
    controlView === "editor" && mode === "control");
  add.dataset.presentationKey = "add-service";
  add.dataset.blocked = $("add-service").dataset.blocked === "true" ? "true" : "false";
  add.disabled = busy || add.dataset.blocked === "true";
  rail.append(add);
  const providers = railButton("Providers", openProviders, "settings",
    mode === "control" && controlView === "providers");
  providers.dataset.presentationKey = "providers";
  rail.append(providers);
  const library = railButton("VPN library", () => openLibrary(), "folder",
    controlView === "library" && mode === "control");
  library.dataset.presentationKey = "vpn-library";
  rail.append(library);
  const status = railButton("Service status & history", () => showMode("status", true), "monitor",
    mode === "status");
  status.dataset.presentationKey = "status-mode";
  rail.append(status);
  // Never restore focus into the rail while the disclosure is closed: the
  // closed rail is hidden, and focus must never land on a hidden element.
  if (focusKey && $("workspace-shortcuts").open) {
    const restored = [...rail.querySelectorAll("button")].find((node) =>
      node.dataset.presentationKey === focusKey && !node.disabled);
    const target = restored || overview;
    if (target && !target.disabled) target.focus({preventScroll: true});
  }
}
function renderScopedService() {
  const section = $("control-service");
  const body = $("control-service-body");
  const active = body.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = active?.dataset.presentationKey;
  const presentations = servicePresentations();
  const keys = selectionKeys(presentations);
  const selected = workspaceSelection
    ? presentations.find((presentation, index) => keys[index] === workspaceSelection) : null;
  // The presentation destination is the visibility authority; the selection is
  // the remembered identity, never the display key. The scoped selected-service
  // body is a Services-destination surface: on the Control destination the
  // collection and grid stay visible even while a key is remembered, so a
  // remembered (possibly stale) service can never hide the Control collection.
  const scopedView = navDestination === "services";
  $("services").hidden = Boolean(selected) && scopedView;
  const gridHidden = $("services").hidden;
  // One display unit: the whole collection (heading + library/Add + grid) is
  // hidden only under the Services destination while a selection is active, so
  // no orphaned global list can appear under the scoped selected-service view.
  // Under the Control destination the collection is the visible surface. The
  // grid's own flag above keeps the existing hidden-grid semantics used by
  // editor focus restore.
  $("services-collection").hidden = workspaceSelection !== null && scopedView;
  // The toolbar and column headers belong to the grid display unit: they hide
  // with the grid under an active scoped selection, and the column header also
  // hides while the rendered grid holds no record.
  $("service-toolbar").hidden = gridHidden;
  $("service-columns").hidden = gridHidden || !$("services").querySelectorAll("article").length;
  if (controlView !== "overview" || mode !== "control") {
    // Guard first: the scoped section belongs only to the control overview.
    // In editor/library mode the section stays hidden even when the selection
    // went stale; the stale key is retained so the removal note returns with
    // the overview, and nothing is re-selected automatically.
    section.hidden = true;
    body.replaceChildren();
    $("control-service-context").textContent = "";
    return;
  }
  if (!scopedView) {
    // Control destination: the collection and grid above are the visible
    // surface; the scoped section stays hidden and its body is cleared. The
    // remembered key is retained untouched — returning to Services restores
    // the exact key, or states the removal note here, and never selects
    // anything else.
    section.hidden = true;
    body.replaceChildren();
    $("control-service-context").textContent = "";
    return;
  }
  if (workspaceSelection && !selected) {
    // Explicit removal is stated; no other object is selected automatically.
    section.hidden = false;
    $("control-service-context").textContent = "";
    body.replaceChildren(element("p",
      "The selected service is no longer available or its identity is no longer unique. Nothing was selected automatically. Return to Overview or choose another object.",
      "nx-note nx-note-warn"));
    return;
  }
  if (!selected) {
    section.hidden = true;
    body.replaceChildren();
    $("control-service-context").textContent = "";
    return;
  }
  section.hidden = false;
  $("control-service-context").textContent =
    `Service context · ${selected.service.service_id || `Legacy listener ${selected.service.port}`} · `
    + "installation-wide facts and controls remain in the overview above; this view shows only this service.";
  const openDetails = new Set([...body.querySelectorAll("details[open][data-service-details-key]")]
    .map((node) => node.dataset.serviceDetailsKey));
  const installationReasons = installationControlReasons(presentations, "scoped-control-reason-");
  body.replaceChildren();
  // V10 selected-service workspace (slice 2, 2026-12-14): four presentation
  // sections over this one service. Every pass rebuilds all four panels and
  // hides the inactive ones, so the Overview section keeps owning the exact
  // existing scoped card — same evidence, same control chain, nothing
  // duplicated or re-derived. Section switches are presentation-only: no HTTP,
  // no change to the selection, the destination, the draft or the evidence. An
  // unknown section key renders Overview rather than guessing.
  const activeTab = workspaceTabs.some((tab) => tab.key === workspaceTab) ? workspaceTab : "overview";
  // Prefix-scoped structural hooks (slice 2): the strip and panels carry
  // .nx-v10-service-tabs / .nx-v10-service-panel as stable selectors for the
  // structural tests. style.css is contractually frozen for this workspace
  // (its leading byte range is hash-pinned and the /status segment after it
  // must stay .ps10-only), so zero CSS bytes are added here; the strip is
  // styled entirely by the frozen components.css rules — the .nx-mode strip
  // container, the .nx .nx-btn 44px targets, and the
  // .nx-mode [aria-current="page"] active-tab chain. ARIA wiring unchanged.
  const tabList = element("div", undefined, "nx-mode nx-v10-service-tabs");
  tabList.setAttribute("role", "tablist");
  tabList.setAttribute("aria-label", "Service sections");
  for (const [index, tab] of workspaceTabs.entries()) {
    const tabButton = button(tab.label, () => selectWorkspaceTab(tab.key));
    tabButton.id = `workspace-tab-${tab.key}`;
    // Section keys ride the existing guarded focus restore, so activating a
    // section by pointer keeps focus on the newly active section control.
    tabButton.dataset.presentationKey = `workspace-tab-${tab.key}`;
    tabButton.setAttribute("role", "tab");
    tabButton.setAttribute("aria-selected", String(tab.key === activeTab));
    tabButton.setAttribute("aria-controls", `workspace-panel-${tab.key}`);
    if (tab.key === activeTab) tabButton.setAttribute("aria-current", "page");
    tabButton.tabIndex = tab.key === activeTab ? 0 : -1;
    // Pointer clicks keep focus on the activated tab through the presentation-
    // key restore below; arrow/Home/End move the selection and then focus the
    // newly active tab so the focus ring never lands on a hidden section. The
    // rebuilt strip is re-queried from the scoped body — the same lookup style
    // as the focus restore below, so no dynamic-id lookup is introduced.
    tabButton.addEventListener("keydown", (event) => {
      const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[event.key];
      const target = step !== undefined ? (index + step + workspaceTabs.length) % workspaceTabs.length
        : event.key === "Home" ? 0 : event.key === "End" ? workspaceTabs.length - 1 : null;
      if (target === null) return;
      event.preventDefault();
      selectWorkspaceTab(workspaceTabs[target].key);
      const rebuilt = [...body.querySelectorAll('[role="tab"]')];
      if (rebuilt[target]) rebuilt[target].focus();
    });
    tabList.append(tabButton);
  }
  body.append(tabList);
  const fact = (label, value, className) => {
    const group = element("div", undefined, "nx-tight");
    group.append(element("p", label, "nx-muted"));
    group.append(element("p", value, className));
    return group;
  };
  const saved = Boolean(selected.service.service_id) && !selected.service.runtimeOnly;
  // Configuration: read-only saved facts plus the existing guided editor —
  // the same openEditor(service) path and the same disabled policy as the
  // card's Configure action; no second editing policy is introduced.
  // Slice-2 remediation: the saved desired revision is bound from the actual
  // saved record, and every exact saved member carries its existing
  // qualification record from the actual inventory. A member missing from the
  // library is stated as retained-needs-review, never inferred statically
  // valid. Runtime-only records label their process-local intent as retained
  // runtime membership — never as "Saved endpoint membership".
  const configurationPanel = element("div", undefined, "nx-stack");
  configurationPanel.append(element("h3", "Configuration"));
  if (saved) configurationPanel.append(fact("Service identity", selected.service.service_id, "nx-mono"));
  if (selected.service.runtimeOnly) configurationPanel.append(element("p",
    "Runtime-only record — no saved service configuration exists to edit. The retained process-local intent stays available for review and cleanup.",
    "nx-note"));
  if (!selected.service.service_id && !selected.service.runtimeOnly) configurationPanel.append(element("p",
    "Legacy listener — no saved service identity exists, so there is no configuration to edit here. Explicit membership migration is not available in this view.",
    "nx-note"));
  configurationPanel.append(fact("Configured port", String(selected.service.port), "nx-mono"));
  if (saved) configurationPanel.append(fact("Saved desired revision",
    typeof selected.service.desired_revision === "number" ? String(selected.service.desired_revision) : "Unknown",
    "nx-mono"));
  const membership = Array.isArray(selected.service.endpoint_ids) ? selected.service.endpoint_ids : null;
  configurationPanel.append(fact(selected.service.runtimeOnly ? "Retained runtime membership" : "Saved endpoint membership",
    membership ? `${membership.length} explicit endpoint${membership.length === 1 ? "" : "s"} · connectivity unverified`
      : "No saved endpoint membership — legacy regional record", "nx-mono"));
  if (membership) {
    const members = element("ul", undefined, "nx-review");
    for (const id of membership) {
      const record = endpoints.find((item) => item.endpoint_id === id) || null;
      members.append(element("li", record ? `${id} · ${endpointQualification(record)}`
        : `${id} · missing from the current library — retained, needs review`));
    }
    configurationPanel.append(members);
  }
  if (selected.service.runtimeOnly && membership) configurationPanel.append(element("p",
    "Retained runtime membership is process-local intent — not a saved endpoint membership, and not qualified as a saved selection.",
    "nx-muted"));
  configurationPanel.append(fact("Configured address",
    selected.configuredAddress || "Unavailable — no configured address is bound to this record",
    selected.configuredAddress ? "nx-mono" : undefined));
  if (saved) {
    const edit = button("Edit configuration", () => openEditor(selected.service));
    edit.disabled = busy || Boolean(snapshot.unavailable || configurationConflict);
    edit.dataset.blocked = String(Boolean(snapshot.unavailable || configurationConflict));
    configurationPanel.append(edit);
    configurationPanel.append(element("p",
      "Editing opens the existing guided configuration; saving never starts or applies a VPN.", "nx-muted"));
  }
  // Route & impact: the three membership facts are kept strictly separate —
  // saved desired, last applied and retained runtime intent — mirroring the
  // scoped card's detail loop, so a saved selection is never shown as applied
  // routing and a retained intent is never shown as saved configuration.
  // Scope is stated as only this service's configured listener; device-wide
  // protection, DNS/domain and fallback behaviour are not established here.
  // Impact is estimated only during an explicit action review, never inferred
  // from lifecycle state, and no control action, CAS or policy changes here.
  const routePanel = element("div", undefined, "nx-stack");
  routePanel.append(element("h3", "Route & impact"));
  for (const [label, intent] of [
    ["Saved desired membership", selected.service.runtimeOnly ? null : selected.service],
    ["Last applied membership", selected.control?.applied],
    ["Retained runtime membership", selected.control?.retained_intent],
  ]) {
    routePanel.append(fact(label,
      !intent ? "Not recorded for this service."
        : Array.isArray(intent.endpoint_ids) ? intent.endpoint_ids.join(", ")
        : "Legacy regional record — explicit membership is not established", "nx-mono"));
  }
  if (selected.control?.applied) {
    routePanel.append(element("p",
      "Applied membership is a recorded claim, not observed routing.", "nx-muted"));
  }
  routePanel.append(fact("Configured address",
    selected.configuredAddress || "Unavailable — reachability is not evidence of a running listener",
    selected.configuredAddress ? "nx-mono" : undefined));
  routePanel.append(element("p",
    "Only traffic sent through this service's configured listener is in scope. Device-wide protection and other routes are not asserted.",
    "nx-muted"));
  routePanel.append(fact("Device-wide traffic", "Not established.", "nx-muted"));
  routePanel.append(fact("DNS / domains / fallback", "No verified route policy evidence.", "nx-muted"));
  const recorded = Object.entries(selected.blockers).filter(([, reason]) => Boolean(reason));
  if (recorded.length) {
    for (const [action, reason] of recorded) {
      routePanel.append(element("p", `${action[0].toUpperCase()}${action.slice(1)}: ${reason}`, "nx-note nx-note-warn"));
    }
  } else {
    routePanel.append(element("p", "No control blocker is recorded for this service.", "nx-muted"));
  }
  routePanel.append(element("p",
    "Route impact is estimated only during an explicit action review; no action has been authorized from this section. Lifecycle state alone is not evidence of availability.",
    "nx-muted"));
  // Connection evidence (slice-2 remediation): only bound observation fields,
  // rendered through the existing formatters (availabilityLabel with the joined
  // availability state, observationTime, statusSampleText). History, incidents,
  // gaps and storage reuse the exact read model and backend limits of the
  // diagnostic status renderer (last three samples, last eight incidents, gap
  // list); no second health classification is derived here. UNKNOWN/stale/
  // historical states are stated explicitly, and the "fresh bound request only"
  // claim is conditional — it is replaced by "historical or stale; not current
  // availability" whenever the joined availability is unknown.
  const evidencePanel = element("div", undefined, "nx-stack");
  evidencePanel.append(element("h3", "Connection evidence"));
  if (selected.observation) {
    const record = selected.observation;
    const event = record.last_observation || {};
    evidencePanel.append(fact("Availability", availabilityLabel(record)));
    evidencePanel.append(fact("Last observed request",
      typeof event.observed_at === "number" && Number.isFinite(event.observed_at)
        ? observationTime(event.observed_at) : "Time unknown", "nx-mono"));
    evidencePanel.append(fact("Generation", record.current_generation || "Unknown", "nx-mono"));
    evidencePanel.append(fact("Configuration revision",
      typeof event.configuration_revision === "string" ? event.configuration_revision : "Unknown", "nx-mono"));
    evidencePanel.append(fact("Evidence kind",
      event.evidence === "passive_runtime_request" ? "Passive runtime request"
        : typeof event.evidence === "string" && event.evidence ? event.evidence : "Unavailable", "nx-mono"));
    const elapsed = typeof event.observed_at === "number" && Number.isFinite(event.observed_at)
      ? (Date.now() / 1000 - event.observed_at) : null;
    evidencePanel.append(element("p",
      `Last sample: ${observationTime(event.observed_at)}${elapsed !== null && elapsed >= 0 ? ` · ${Math.floor(elapsed)} seconds ago` : " · age unknown"}${selected.availability === "unknown" ? " · historical or stale; not current availability" : " · fresh bound request only"}`,
      "nx-muted"));
    const storage = {durable: "Private retained history", unavailable: "History storage unavailable · retained file was not reset",
      memory_only: "Process-local history only"}[record.history_storage] || "History storage not reported";
    evidencePanel.append(fact("History storage",
      `${storage}${record.retention_seconds ? " · seven-day eligibility, bounded samples" : ""}`,
      record.history_storage === "unavailable" ? "nx-note nx-note-warn" : "nx-muted"));
    const history = Array.isArray(record.history) ? record.history : [];
    if (!history.length) {
      evidencePanel.append(element("p", "History unavailable — no observed interval", "nx-muted"));
    } else {
      evidencePanel.append(element("p", "Recent request observations · not uptime", "nx-muted"));
      const list = element("ol", undefined, "nx-tight");
      list.setAttribute("aria-label", "Recent request observations");
      for (const item of history.slice(-3)) list.append(element("li", statusSampleText(item, record)));
      evidencePanel.append(list, element("p",
        `Showing ${Math.min(history.length, 3)} of ${history.length} retained samples${record.history_truncated ? " · earlier samples discarded" : ""}. Gaps are unknown, not healthy intervals.`,
        "nx-muted"));
    }
    const incidents = Array.isArray(record.incidents) ? record.incidents : [];
    if (incidents.length) {
      evidencePanel.append(element("p", "Request incidents · not confirmed VPN outages", "nx-muted"));
      const list = element("ul", undefined, "nx-tight");
      for (const item of incidents.slice(-8)) {
        const incidentState = item.state === "open" && selected.availability === "unknown" ? "coverage_lost" : item.state;
        const state = {open: "Open at last observation", resolved: "Resolved by a completed request", coverage_lost: "Coverage lost · recovery unknown"}[incidentState] || "State unknown";
        list.append(element("li", `${observationTime(item.started_at)} · ${state}${item.resolved_at ? ` · ${observationTime(item.resolved_at)}` : ""}${item.before_restart ? " · before restart" : ""}${record.current_generation && item.generation !== record.current_generation ? " · prior configuration/route generation" : ""}`));
      }
      evidencePanel.append(list);
      if (record.incidents_truncated || incidents.length > 8) evidencePanel.append(element("p",
        "Only recent incidents shown; earlier incidents are outside this view.", "nx-muted"));
    }
    if (record.gaps?.length) {
      evidencePanel.append(element("p",
        `Recorded coverage gaps (${record.gaps.length}${record.gaps_truncated ? " · older gaps discarded" : ""})`, "nx-muted"));
      const list = element("ul", undefined, "nx-tight");
      for (const gap of record.gaps) list.append(element("li",
        `${observationTime(gap.observed_at)} · ${{restart: "Restart · no continuity or recovery inferred",
          configuration_generation_changed: "Configuration/route generation changed",
          observation_gap: "Observation gap · recovery unknown",
          history_restore: "History restored · no continuity or availability inferred"}[gap.reason] || "Coverage unknown"}`));
      evidencePanel.append(list);
    }
    evidencePanel.append(element("p",
      "Observed listener identity and exit address are not part of the bound status evidence; "
      + (selected.availability === "unknown"
        ? "the history above is historical or stale, not current availability."
        : "availability above reflects the last bound request only."),
      "nx-muted"));
  } else {
    evidencePanel.append(element("p",
      selected.evidenceReason || "No bound connection evidence for this record. Refresh evidence to inspect availability.",
      "nx-note nx-note-warn"));
    evidencePanel.append(element("p",
      "Observed listener identity and exit address are not part of the bound status evidence; nothing is inferred here.",
      "nx-muted"));
  }
  const panels = {configuration: configurationPanel, route: routePanel, evidence: evidencePanel};
  for (const tab of workspaceTabs) {
    const panel = element("div", undefined, "nx-stack nx-v10-service-panel");
    panel.id = `workspace-panel-${tab.key}`;
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", `workspace-tab-${tab.key}`);
    panel.tabIndex = 0;
    if (tab.key === "overview") {
      // The existing scoped card path, unchanged: blocker explanations and the
      // card are built by the same call chain as before this slice.
      // One paragraph per distinct reason: the same blocker across all three
      // actions must not duplicate the explanation id in the scoped overview.
      const seenReasons = new Set();
      for (const action of ["start", "stop", "reconnect"]) {
        const reason = selected.blockers[action];
        if (reason && installationReasons.has(reason) && !seenReasons.has(reason)) {
          seenReasons.add(reason);
          const explanation = element("p", reason);
          explanation.id = installationReasons.get(reason);
          panel.append(explanation);
        }
      }
      panel.append(serviceCard(selected, presentations.indexOf(selected), openDetails, installationReasons, "scoped"));
    } else {
      panel.append(panels[tab.key]);
    }
    if (tab.key !== activeTab) panel.hidden = true;
    body.append(panel);
  }
  if (focusKey) {
    const restored = [...body.querySelectorAll("button, summary")].find((node) =>
      node.dataset.presentationKey === focusKey);
    if (restored && !restored.disabled) restored.focus({preventScroll: true});
  }
}
function restoreEditorOrigin(serviceId = null) {
  if (!session) { $("token").focus(); return; }
  if (!$("services").hidden) {
    const origin = [...$("services").querySelectorAll("button[data-service-id]")].find((node) =>
      node.dataset.serviceId === serviceId && !node.disabled);
    if (origin) { origin.focus(); return; }
  }
  // Scoped context: return to the selected service scope rather than a hidden
  // overview button or an unrelated control.
  if (workspaceSelection && !$("control-service").hidden) { $("control-service-title").focus(); return; }
  ($("add-service").disabled ? $("refresh") : $("add-service")).focus();
}
function backToControl() {
  if (busy) return;
  captureDraftFields();
  controlView = "overview";
  showMode("control");
  restoreEditorOrigin(draft?.service?.service_id);
}
function resumeEditor(focusId = "editor-title") {
  if (busy || !draft || !session) return;
  controlView = "editor";
  showMode("control");
  $(focusId).focus();
}
function clearLibrarySecrets() {
  $("account-username").value = "";
  $("account-password").value = "";
  $("import-file").value = "";
  disposeBatchInputs();
}
function renderLibraryTask() {
  $("library-actions").hidden = libraryTask !== "overview";
  $("library-overview").hidden = libraryTask === "overview";
  $("account-form").hidden = libraryTask !== "accounts";
  $("profile-import").hidden = libraryTask !== "import";
  $("profile-import").open = libraryTask === "import";
  $("library-import-help").hidden = libraryTask !== "import";
  $("inventory-review").hidden = libraryTask !== "review";
  $("inventory-replace-confirm").hidden = libraryTask !== "review" || !inventoryReplaceConfirm;
  $("library-task-title").textContent = libraryTask === "accounts" ? "Manage endpoint accounts"
    : libraryTask === "import" ? "Import one VPN profile"
    : libraryTask === "review" ? "Review inventory changes" : "VPN library tasks";
  $("account-context").hidden = !accountContext;
  $("account-context-targets").textContent = accountContext
    ? `Requested endpoint: ${accountContext.endpoint_id}. ${accountSelected.size} endpoint${accountSelected.size === 1 ? "" : "s"} currently selected for accounts; exact targets remain listed below.` : "";
  $("account-use-context").disabled = busy || !accountContext || !accountEditable()
    || !endpoints.some((row) => row.endpoint_id === accountContext.endpoint_id);
  $("account-fields").disabled = busy || !accountEditable() || Boolean(accountContext && !accountContext.reviewed);
  $("import-account-action").hidden = !importedAccountTarget;
  $("import-account-action").textContent = importedAccountTarget
    ? `Set up account for ${importedAccountTarget}` : "Set up imported endpoint account";
  updateAccountSave();
  updateInventoryReviewControls();
}
function openLibrary(origin = "overview", importProfile = false, task = importProfile ? "import" : "overview") {
  if (busy || !session) return;
  captureDraftFields();
  if (controlView !== "library") {
    const active = document.activeElement;
    libraryReturnFocus = active.dataset.selectionKey
      ? {selectionKey: active.dataset.selectionKey} : {id: active.id || "editor-library"};
  }
  clearLibrarySecrets();
  accountContext = null;
  libraryTask = task;
  libraryOrigin = origin;
  $("library-close").textContent = origin === "settings" ? "Back to Settings"
    : origin === "providers" ? "Back to providers" : "Close library";
  controlView = "library";
  showMode("control");
  $("library-tasks").open = true;
  if (importProfile) $("profile-import").open = true;
  $(importProfile ? "import-region" : "library-task-title").focus();
}
function openAccountTask(endpointId) {
  openLibrary(controlView === "library" ? libraryOrigin : "editor", false, "accounts");
  accountContext = {endpoint_id: endpointId, reviewed: false};
  renderLibraryTask();
  ($("account-use-context").disabled ? $("library-task-title") : $("account-use-context")).focus();
}
function closeLibrary() {
  if (busy) return;
  clearLibrarySecrets();
  accountContext = null;
  if (libraryOrigin === "editor" && draft) {
    resumeEditor("editor-title");
    if (libraryReturnFocus?.selectionKey) restoreEndpointFocus(libraryReturnFocus.selectionKey, true);
    else {
      const target = $(libraryReturnFocus?.id || "endpoint-search");
      (target && !target.disabled && target.getClientRects().length ? target : $("endpoint-search")).focus();
    }
  } else if (libraryOrigin === "providers") {
    // Back from the library to the providers workspace: reload its evidence
    // through the same gated path as opening the view directly.
    openProviders();
  } else {
    controlView = "overview";
    renderWorkspace();
    if (libraryOrigin === "settings") {
      showMode(settingsReturnMode);
      openSettings();
    } else if (workspaceSelection && !$("control-service").hidden) {
      // The identity is retained AND the scoped section is actually visible
      // after renderWorkspace (the Services destination — including the stale
      // or ambiguous removal note): scoped focus on its heading, the same
      // visibility guard as restoreEditorOrigin. Never a display-hidden node.
      $("control-service-title").focus();
    } else {
      // Control destination (or no remembered identity): the collection is the
      // visible surface, so focus its library button. If it is not usable —
      // hidden, disabled, or its collection container hidden — fall back to
      // the existing visible appbar control, never a hidden panel.
      const libraryButton = $("library-open");
      const collection = $("services-collection");
      const usable = collection && !collection.hidden
        && !libraryButton.hidden && !libraryButton.disabled;
      (usable ? libraryButton : $("refresh")).focus();
    }
  }
}
// Option B providers workspace: the provider list/details view is a
// first-class control workspace, separate from the global settings dialog.
// Selection follows the existing uniqueness rule: a removed provider is never
// auto-selected, and a duplicate provider id makes every matching entry
// ambiguous (disabled, no selection) instead of picking one implicitly.
function providerIdentityCounts() {
  const counts = new Map();
  for (const row of providerProjection?.providers || []) {
    counts.set(row.id, (counts.get(row.id) || 0) + 1);
  }
  return counts;
}
// Clear the transient credential inputs by their actual values, not only by
// the form reset, so a removed/ambiguous selection or an unavailable
// projection never leaves secrets lingering in a hidden panel or under
// another provider's identity.
function clearProviderCredentialSecrets() {
  $("provider-username").value = "";
  $("provider-password").value = "";
  $("provider-credentials-form").reset();
}
function openProviders() {
  if (busy || !session || initialisationMode) return;
  captureDraftFields();
  controlView = "providers";
  showMode("control");
  providerViewEpoch++;
  loadProviderSetup();
  // Consent sub-panel (slice 3): reads its state after the catalog load so the
  // checkbox rows can reuse the catalog's service identities; both reads stay
  // fenced on their own epochs and the consent GET alone drives the status.
  loadProviderCatalog().then((services) => { loadProviderTransportConsent(services); initProviderCustomInjection(services); initProviderCatalogUpdate(services); });
  $("providers-title").focus();
}
function closeProviderView() {
  const row = currentProvider(), capability = session;
  providerViewEpoch++;
  providerProjection = null;
  $("provider-credentials-form").reset();
  $("provider-setup-panel").hidden = true;
  $("provider-select").value = "";
  providerSelectedId = "";
  $("provider-list").replaceChildren();
  $("provider-result").textContent = "";
  $("provider-result").hidden = true;
  // Cancellation compensation on leave is equivalent to the former settings
  // close path: one explicit cancel for the selected provider at its exact CAS
  // revision; a conflict or failure is a visible unconfirmed hold on that
  // provider only — never retried, never blocking unrelated providers.
  if (capability) cancelProviderDraft(row, capability);
}
// Provider catalog slice 1: informational-only VPN services list. One
// authenticated GET when the providers view opens; no action buttons, no
// mutations, no HTML injection. Epoch/session fences mirror loadProviderSetup,
// on a dedicated fetch epoch so the catalog read never cancels or is
// cancelled by the provider-setup projection read.
const providerCatalogCredentialLabels = {
  username_password: "Username and password",
  service_credentials: "Service credentials",
  account_id: "Account ID",
  account_number: "Account number"
};
const providerCatalogAvailabilityLabels = {
  official_download: "OpenVPN files via official download",
  official_generator: "OpenVPN files via official generator",
  account_portal: "OpenVPN files via account portal",
  account_generator: "OpenVPN files via account config generator",
  retired: "OpenVPN retired by the provider"
};
function providerCatalogLabel(map, key) {
  return Object.prototype.hasOwnProperty.call(map, key) ? map[key] : "Not listed";
}
async function loadProviderCatalog() {
  const view = providerViewEpoch, request = ++providerCatalogFetchEpoch, capability = session;
  try {
    const value = await api("/api/provider-catalog");
    if (view !== providerViewEpoch || request !== providerCatalogFetchEpoch || capability !== session) return null;
    if (!Array.isArray(value.services) || typeof value.catalog_version !== "string") throw new Error("Catalog evidence is unavailable.");
    renderProviderCatalog(value);
    return value.services;
  } catch (_) {
    // Same ownership fence as the success path: a superseded request never
    // replaces newer catalog evidence, and an older session's failure never
    // touches a newer session. Informational only — nothing is retried.
    if (view !== providerViewEpoch || request !== providerCatalogFetchEpoch || capability !== session) return null;
    $("provider-catalog-list").replaceChildren();
    $("provider-catalog-status").textContent = "VPN service catalog unavailable. Nothing was retried.";
    return null;
  }
}
function renderProviderCatalog(value) {
  const status = $("provider-catalog-status"), list = $("provider-catalog-list");
  list.replaceChildren();
  status.textContent = `Catalog ${value.catalog_version} — informational metadata bundled with this build.`;
  for (const row of value.services) {
    const wrap = element("div", undefined, "nx-stack nx-tight");
    wrap.append(element("strong", row.name));
    const facts = element("p", undefined, "nx-muted nx-tight");
    facts.append(document.createTextNode(providerCatalogLabel(providerCatalogCredentialLabels, row.credential_type)
      + " · " + providerCatalogLabel(providerCatalogAvailabilityLabels, row.ovpn.availability)));
    // The official source renders as a link only for a non-empty https URL;
    // the reader already validated this, the UI re-checks defensively.
    const source = row.ovpn.source;
    if (typeof source === "string" && source.startsWith("https://") && source.length > "https://".length) {
      facts.append(document.createTextNode(" · Official source: "));
      const link = document.createElement("a");
      link.href = source;
      link.textContent = source;
      link.rel = "noopener noreferrer";
      link.target = "_blank";
      facts.append(link);
    }
    wrap.append(facts);
    wrap.append(element("p", row.notes, "nx-muted nx-tight"));
    list.append(wrap);
  }
}
// Provider HTTP transport seam slice 3: informational consent sub-panel. One
// authenticated GET of /api/provider-transport when the providers view opens
// (after the catalog load, so checkbox rows reuse catalog identities); the
// Record consent button POSTs the selected catalog ids exactly once. This
// records operator intent only: it enables no retrieval, downloads nothing
// and sends nothing to a provider. Epoch/session fences mirror
// loadProviderCatalog on a dedicated fetch epoch.
const providerTransportReasons = {
  invalid_consent_fields: "The consent request was invalid. Nothing was recorded.",
  operator_confirmation_required: "Consent must be explicitly confirmed. Nothing was recorded.",
  unknown_provider: "A selected service is not in the bundled catalog. Nothing was recorded.",
  provider_source_unavailable: "A selected service has no usable official source. Nothing was recorded."
};
function providerTransportReasonText(error) {
  return Object.prototype.hasOwnProperty.call(providerTransportReasons, error.reason)
    ? providerTransportReasons[error.reason]
    : "Consent was rejected. Nothing was recorded.";
}
function providerTransportRecordState() {
  const checked = $("provider-transport-services").querySelectorAll("input[type=checkbox]:checked").length;
  $("provider-transport-record").disabled = busy || providerTransportPending || !session
    || initialisationMode || checked === 0;
}
async function loadProviderTransportConsent(services) {
  const view = providerViewEpoch, request = ++providerTransportFetchEpoch, capability = session;
  providerTransportPending = false;
  providerTransportServices = Array.isArray(services) ? services : null;
  try {
    const value = await api("/api/provider-transport");
    if (view !== providerViewEpoch || request !== providerTransportFetchEpoch || capability !== session) return;
    if (value.wired !== true || value.fetch_enabled !== false || !Array.isArray(value.allowed_hosts)
        || !("consent" in value) || !("caps" in value)) throw new Error("Transport state is unavailable.");
    renderProviderTransportConsent(value);
  } catch (_) {
    // Same ownership fence as the success path: informational only, nothing retried.
    if (view !== providerViewEpoch || request !== providerTransportFetchEpoch || capability !== session) return;
    $("provider-transport-services").replaceChildren();
    $("provider-transport-status").textContent = "Retrieval consent state unavailable. Nothing was retried.";
    providerTransportRecordState();
  }
}
function renderProviderTransportConsent(value) {
  const services = $("provider-transport-services"), status = $("provider-transport-status");
  services.replaceChildren();
  const consent = value.consent;
  const recorded = consent !== null && Array.isArray(consent?.allowed_provider_ids)
    ? consent.allowed_provider_ids : null;
  if (providerTransportServices === null) {
    status.textContent = "VPN service catalog unavailable — consent selection unavailable. "
      + (recorded ? "A consent record exists for this server process." : "Nothing was retried.");
    providerTransportRecordState();
    return;
  }
  for (const row of providerTransportServices) {
    const label = element("label", undefined, "nx-check");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.value = row.id;
    input.checked = recorded !== null && recorded.includes(row.id);
    input.addEventListener("change", providerTransportRecordState);
    label.append(input, document.createTextNode(row.name));
    services.append(label);
  }
  if (recorded === null) {
    status.textContent = "No retrieval consent recorded for this server process. Recording consent "
      + "downloads nothing and enables no retrieval in this build.";
  } else {
    const names = recorded.map((id) => providerTransportServices.find((row) => row.id === id)?.name || id);
    status.textContent = `Retrieval consent recorded for ${names.join(", ")}. Retrieval remains `
      + "disabled in this build; nothing has been downloaded.";
  }
  providerTransportRecordState();
}
async function recordProviderTransportConsent() {
  if (busy || !session || initialisationMode || providerTransportPending) return;
  const ids = Array.from($("provider-transport-services").querySelectorAll("input[type=checkbox]:checked"))
    .map((input) => input.value);
  if (!ids.length) return;
  providerTransportPending = true;
  $("provider-transport-record").disabled = true;
  const result = $("provider-transport-result");
  result.textContent = "";
  result.hidden = true;
  try {
    const value = await api("/api/provider-transport/consent", "POST",
      {operator_confirmed: true, allowed_provider_ids: ids});
    if (value.ok !== true || !Array.isArray(value.allowed_provider_ids)
        || !Array.isArray(value.allowed_hosts)) throw new Error("Consent acknowledgement is unavailable.");
    result.textContent = "Consent recorded for this server process only. Retrieval remains disabled; "
      + "nothing was downloaded and nothing was sent to any provider.";
    result.hidden = false;
    await loadProviderTransportConsent(providerTransportServices);
  } catch (error) {
    if (error.status === 401) return;  // the session fence signs out; nothing to report here.
    result.textContent = providerTransportReasonText(error);
    result.hidden = false;
    providerTransportPending = false;
    providerTransportRecordState();
  }
}
$("provider-transport-record").addEventListener("click", recordProviderTransportConsent);
// Provider catalog update evaluation slice 10: candidate-catalog evaluation
// sub-panel inside the VPN services section, wired to the existing slice-9
// POST /api/provider-catalog-update route. Evaluation only: a chosen
// catalog.json is read into this browser's memory with file.arrayBuffer(),
// converted to base64 in 32 KiB chunks (never one spread over the whole
// file), and POSTed exactly once through the shared CSRF api() path with the
// exact single-field body {"candidate": <base64>}. The response is the fixed
// 8-field report rendered as honest text via text nodes only - candidate file
// content, name or size are never rendered, server error text is never
// echoed, and applying an update remains a custody act (a reviewed commit),
// never a runtime operation. Nothing is stored and the state is session-bound
// (cleared on sign-out).
const providerCatalogUpdateReasons = {
  content_encoding_not_supported: "Content encoding is not supported for this request. Nothing was evaluated.",
  candidate_too_large: "The candidate catalog is larger than the 64 KiB limit. Nothing was evaluated.",
  invalid_request_body: "The catalog update request was invalid. Nothing was evaluated.",
  invalid_base64: "The candidate file could not be read as base64. Nothing was evaluated.",
  invalid_catalog_update_fields: "The catalog update request fields were invalid. Nothing was evaluated.",
  provider_catalog_unavailable: "The provider catalog is unavailable. Nothing was evaluated."
};
// The report-level fixed refusal enum from the slice-8 evaluation seam; it
// rides inside the 200 report, not the HTTP status, and is rendered only from
// this fixed map (unknown values fall back to honest fixed text).
const providerCatalogUpdateRefusals = {
  candidate_unreadable: "The candidate file could not be read as a catalog file. Nothing was applied.",
  candidate_invalid: "The candidate file is not a valid catalog. Nothing was applied.",
  version_not_newer: "The candidate catalog is not newer than the installed catalog. Nothing was applied."
};
function providerCatalogUpdateReasonText(error) {
  return Object.prototype.hasOwnProperty.call(providerCatalogUpdateReasons, error.reason)
    ? providerCatalogUpdateReasons[error.reason]
    : "The candidate catalog was not evaluated.";
}
function providerCatalogUpdateRefusalText(reason) {
  return Object.prototype.hasOwnProperty.call(providerCatalogUpdateRefusals, reason)
    ? providerCatalogUpdateRefusals[reason]
    : "The candidate catalog was not accepted. Nothing was applied.";
}
function providerCatalogUpdateState() {
  $("provider-catalog-update-submit").disabled = busy || providerCatalogUpdatePending || !session
    || initialisationMode || $("provider-catalog-update-file").files.length === 0;
}
function initProviderCatalogUpdate(services) {
  providerCatalogUpdatePending = false;
  const result = $("provider-catalog-update-result");
  result.textContent = "";
  result.hidden = true;
  const file = $("provider-catalog-update-file");
  file.value = "";
  // Truthful availability gate: the file control enables only when the
  // installed catalog is present and a session exists, mirroring the custom-
  // injection sub-panel; a broken catalog still answers the route with the
  // fixed 503 provider_catalog_unavailable, rendered as fixed text.
  file.disabled = !(Array.isArray(services) && services.length > 0) || !session;
  providerCatalogUpdateState();
}
function renderProviderCatalogUpdateReport(value, result) {
  // Fixed report fields only, as honest text lines separated by <br>: text
  // nodes only, never an HTML parse of server text, and never any candidate
  // file content, name or size.
  result.replaceChildren();
  const lines = [];
  lines.push(value.accepted === true
    ? "Accepted for review: candidate catalog " + value.candidate_version
      + " evaluated against installed catalog " + value.current_version + "."
    : "Not accepted: installed catalog " + value.current_version + "."
      + (value.candidate_version === null ? ""
        : " Candidate version read as " + value.candidate_version + "."));
  lines.push(value.added.length ? "Added services: " + value.added.join(", ") + "." : "Added services: none.");
  lines.push(value.removed.length ? "Removed services: " + value.removed.join(", ") + "." : "Removed services: none.");
  if (value.changed.length) {
    lines.push("Changed fields:");
    for (const item of value.changed) {
      for (const path of item.fields) lines.push(item.service_id + ": " + path);
    }
  } else {
    lines.push("Changed fields: none.");
  }
  if (value.distribution_changes.length) {
    lines.push("Distribution changes:");
    for (const item of value.distribution_changes) {
      lines.push(item.service_id + ": " + item.old + " → " + item.new);
    }
  } else {
    lines.push("Distribution changes: none.");
  }
  if (value.refusal_reason !== null) {
    lines.push(providerCatalogUpdateRefusalText(value.refusal_reason));
  }
  lines.push("Evaluation only: nothing was applied, stored or sent anywhere else. "
    + "Applying a catalog update is a reviewed custody act.");
  for (let index = 0; index < lines.length; index++) {
    if (index > 0) result.append(document.createElement("br"));
    result.append(document.createTextNode(lines[index]));
  }
}
async function evaluateProviderCatalogUpdate() {
  if (busy || !session || initialisationMode || providerCatalogUpdatePending) return;
  const file = $("provider-catalog-update-file").files[0];
  if (!file) return;
  const result = $("provider-catalog-update-result");
  result.textContent = "";
  result.hidden = true;
  providerCatalogUpdatePending = true;
  $("provider-catalog-update-submit").disabled = true;
  const capability = session;
  try {
    const buffer = await file.arrayBuffer();
    if (capability !== session) return;  // a sign-out supersedes this read.
    const bytes = new Uint8Array(buffer);
    let binary = "";
    for (let offset = 0; offset < bytes.length; offset += 32768) {
      binary += String.fromCharCode(...bytes.subarray(offset, offset + 32768));
    }
    if (capability !== session) return;
    const value = await api("/api/provider-catalog-update", "POST", {candidate: btoa(binary)});
    if (capability !== session) return;
    if (value === null || typeof value !== "object" || Array.isArray(value)
        || typeof value.accepted !== "boolean"
        || typeof value.current_version !== "string"
        || !(value.candidate_version === null || typeof value.candidate_version === "string")
        || !Array.isArray(value.added) || !Array.isArray(value.removed)
        || !Array.isArray(value.changed) || !Array.isArray(value.distribution_changes)
        || !value.added.every((id) => typeof id === "string")
        || !value.removed.every((id) => typeof id === "string")
        || !value.changed.every((item) => item !== null && typeof item === "object"
            && typeof item.service_id === "string" && Array.isArray(item.fields)
            && item.fields.every((path) => typeof path === "string"))
        || !value.distribution_changes.every((item) => item !== null && typeof item === "object"
            && typeof item.service_id === "string" && typeof item.old === "string"
            && typeof item.new === "string")
        || !(value.refusal_reason === null || typeof value.refusal_reason === "string")) {
      throw new Error("Catalog update evidence is unavailable.");
    }
    renderProviderCatalogUpdateReport(value, result);
    result.hidden = false;
    providerCatalogUpdatePending = false;
    providerCatalogUpdateState();
  } catch (error) {
    if (error.status === 401) return;  // the session fence signs out; nothing to report here.
    if (capability !== session) return;
    result.textContent = providerCatalogUpdateReasonText(error);
    result.hidden = false;
    providerCatalogUpdatePending = false;
    providerCatalogUpdateState();
  }
}
$("provider-catalog-update-file").addEventListener("change", providerCatalogUpdateState);
$("provider-catalog-update-submit").addEventListener("click", evaluateProviderCatalogUpdate);
// Provider custom injection slice 7: in-memory pre-qualification sub-panel.
// The catalog load populates the service select (catalog identities only;
// credential-type labels reused from the catalog renderer); a chosen .ovpn
// file is read with FileReader into memory as base64 with the data-URL prefix
// stripped, the 128 KiB limit is checked client-side before any request, and
// the profile is POSTed exactly once to the existing qualification route.
// The response is the fixed 8-field projection rendered as honest text: no
// profile bytes, inline content or credentials are ever echoed, stored,
// re-read or sent anywhere else, and this sub-panel persists nothing.
const providerCustomInjectionReasons = {
  profile_too_large: "The profile is larger than the 128 KiB limit; it was not checked.",
  unsupported_encoding: "The profile uses a character encoding this build does not support; it was not pre-qualified.",
  unsupported_control_character: "The profile contains a control character this build does not support; it was not pre-qualified.",
  unsupported_directive_encoding: "The profile contains a directive encoding this build does not support; it was not pre-qualified.",
  unsupported_escape_syntax: "The profile uses an escape syntax this build does not support; it was not pre-qualified.",
  unsupported_quoting: "The profile uses quoting this build does not support; it was not pre-qualified.",
  unsafe_directive: "The profile contains a directive this build treats as unsafe; it was not pre-qualified.",
  unsupported_arguments: "The profile contains directive arguments this build does not support; it was not pre-qualified.",
  unsupported_device: "The profile requests a device type this build does not support; it was not pre-qualified.",
  unsupported_protocol: "The profile requests a protocol this build does not support; it was not pre-qualified.",
  unsupported_remote: "The profile's remote directive is not in a form this build supports; it was not pre-qualified.",
  unsupported_dependency_syntax: "The profile uses a dependency syntax this build does not support; it was not pre-qualified.",
  duplicate_credential_directive: "The profile contains a duplicate credential directive; it was not pre-qualified.",
  empty_inline_block: "The profile contains an empty inline block; it was not pre-qualified.",
  unsupported_inline_syntax: "The profile uses an inline-block syntax this build does not support; it was not pre-qualified.",
  unterminated_inline_block: "The profile contains an unterminated inline block; it was not pre-qualified.",
  unsupported_directive: "The profile contains a directive this build does not support; it was not pre-qualified.",
  required_client_directive_missing: "The profile is missing a directive this build requires for client profiles; it was not pre-qualified.",
  certificate_key_pair_incomplete: "The profile's certificate and key directives are incomplete; it was not pre-qualified.",
  inline_credential_unsupported: "The profile carries an inline credential block this build does not support; it was not pre-qualified.",
  credential_type_mismatch: "The profile's credential requirement does not match this service's account type. Nothing was installed.",
  unknown_provider: "The selected service is not in the bundled catalog. Nothing was checked.",
  invalid_base64: "The profile could not be read as base64. Nothing was checked.",
  invalid_request_body: "The pre-qualification request was invalid. Nothing was checked.",
  invalid_custom_injection_fields: "The pre-qualification request fields were invalid. Nothing was checked.",
  content_encoding_not_supported: "Content encoding is not supported for this request. Nothing was checked.",
  provider_catalog_unavailable: "The provider catalog is unavailable. Nothing was checked."
};
function providerCustomInjectionReasonText(error) {
  return Object.prototype.hasOwnProperty.call(providerCustomInjectionReasons, error.reason)
    ? providerCustomInjectionReasons[error.reason]
    : "The profile was not pre-qualified.";
}
function providerCustomInjectionReady() {
  return Array.isArray(providerCustomInjectionServices) && providerCustomInjectionServices.length > 0
    && $("provider-custom-injection-service").value !== ""
    && $("provider-custom-injection-file").files.length > 0;
}
function providerCustomInjectionState() {
  $("provider-custom-injection-submit").disabled = busy || providerCustomInjectionPending || !session
    || initialisationMode || !providerCustomInjectionReady();
}
function initProviderCustomInjection(services) {
  providerCustomInjectionServices = Array.isArray(services) ? services : null;
  const select = $("provider-custom-injection-service");
  const result = $("provider-custom-injection-result");
  select.replaceChildren();
  result.textContent = "";
  result.hidden = true;
  providerCustomInjectionPending = false;
  if (providerCustomInjectionServices === null) {
    // Truthful unavailable state: the catalog read failed, so no service can
    // be chosen and no profile is ever sent. Nothing is retried.
    select.disabled = true;
    $("provider-custom-injection-credential").textContent =
      "VPN service catalog unavailable — pre-qualification unavailable. Nothing was retried.";
    $("provider-custom-injection-file").disabled = true;
    providerCustomInjectionState();
    return;
  }
  for (const row of providerCustomInjectionServices) {
    const option = document.createElement("option");
    option.value = row.id;
    option.textContent = row.name;
    select.append(option);
  }
  select.disabled = false;
  $("provider-custom-injection-file").disabled = false;
  providerCustomInjectionCredentialHint();
  providerCustomInjectionState();
}
function providerCustomInjectionCredentialHint() {
  const row = providerCustomInjectionServices?.find(
    (entry) => entry.id === $("provider-custom-injection-service").value);
  $("provider-custom-injection-credential").textContent = row
    ? "Credential type for this service: "
      + providerCatalogLabel(providerCatalogCredentialLabels, row.credential_type) + "."
    : "";
}
async function submitProviderCustomInjection() {
  if (busy || !session || initialisationMode || providerCustomInjectionPending) return;
  const file = $("provider-custom-injection-file").files[0];
  const providerId = $("provider-custom-injection-service").value;
  if (!file || !providerId) return;
  const result = $("provider-custom-injection-result");
  result.textContent = "";
  result.hidden = true;
  if (file.size > 131072) {
    // Client-side pre-check of the same fixed limit the route enforces: the
    // oversized file is never read and never sent.
    result.textContent = "File is larger than the 128 KiB limit; it was not checked.";
    result.hidden = false;
    return;
  }
  providerCustomInjectionPending = true;
  $("provider-custom-injection-submit").disabled = true;
  const capability = session;
  try {
    const encoded = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result).replace(/^data:[^;]*;base64,/, ""));
      reader.onerror = () => reject(new Error("The profile file could not be read."));
      reader.readAsDataURL(file);
    });
    if (capability !== session) return;  // a sign-out supersedes this read.
    const value = await api("/api/provider-custom-injection", "POST",
      {provider_id: providerId, profile: encoded});
    if (capability !== session) return;
    if (value === null || typeof value !== "object" || Array.isArray(value)
        || typeof value.provider_id !== "string" || typeof value.catalog_version !== "string"
        || typeof value.sha256 !== "string" || typeof value.static_valid !== "boolean"
        || typeof value.credential_requirement !== "string"
        || typeof value.credential_type !== "string"
        || typeof value.credential_type_match !== "boolean"
        || !(value.reason === null || typeof value.reason === "string")) {
      throw new Error("Qualification evidence is unavailable.");
    }
    const row = providerCustomInjectionServices?.find((entry) => entry.id === value.provider_id);
    const name = row ? row.name : value.provider_id;
    if (value.static_valid === true && value.credential_type_match === true && value.reason === null) {
      result.textContent = "Pre-qualified: the profile passed the static check for " + name
        + " and its credential requirement matches this service's account type. "
        + "Nothing was installed, stored or sent to the provider.";
    } else if (value.static_valid === true && value.reason === "credential_type_mismatch") {
      result.textContent = "The profile passed the static check, but its credential requirement "
        + "does not match this service's account type. Nothing was installed or stored.";
    } else {
      result.textContent = providerCustomInjectionReasonText(
        {reason: typeof value.reason === "string" ? value.reason : ""});
    }
    result.hidden = false;
    providerCustomInjectionPending = false;
    providerCustomInjectionState();
  } catch (error) {
    if (error.status === 401) return;  // the session fence signs out; nothing to report here.
    if (capability !== session) return;
    result.textContent = providerCustomInjectionReasonText(error);
    result.hidden = false;
    providerCustomInjectionPending = false;
    providerCustomInjectionState();
  }
}
$("provider-custom-injection-file").addEventListener("change", providerCustomInjectionState);
$("provider-custom-injection-service").addEventListener("change", () => {
  providerCustomInjectionCredentialHint();
  providerCustomInjectionState();
});
$("provider-custom-injection-submit").addEventListener("click", submitProviderCustomInjection);
function renderProviderList() {
  const list = $("provider-list");
  // Capture keyboard focus before rebuild (workspace F2 pattern): if focus is
  // inside the list, restore the matching entry by its stable provider key.
  // Never steal focus from outside the list or a modal; a removed or ambiguous
  // identity falls back to the enabled provider select or the visible pane
  // heading — never <body>.
  const focused = list.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = focused?.dataset.providerKey;
  list.replaceChildren();
  const rows = providerProjection?.providers || [];
  const counts = providerIdentityCounts();
  // V10 providers STAGE A (real rows, 2026-12-15): one row wrapper per real DTO
  // under a neutral heading. The row carries the library identity (name,
  // version/profile_count — a count, never a connectivity claim), the phase
  // text (only via providerPhaseText) and a "Review setup" action wired to the
  // existing selectProvider(row.id). The action carries a provider-specific
  // accessible name and — when its row is selected — the single aria-current
  // indicator of the row-action contract, on the action node itself (never on
  // both wrapper and child). The five nx-v10-provider-* classes are
  // DYNAMIC Stage-B styling hooks emitted here at render time; they are not in
  // the static markup and carry no CSS until STAGE B. The renderer sends no
  // POST, retry or evidence flags: listing is presentation-only.
  list.append(element("h3", "Provider libraries", "nx-tight"));
  if (providerProjection === null) {
    // Truthful unavailable state: no evidence, nothing offered, nothing sent.
    list.append(element("p", "Provider setup evidence is unavailable. Refresh to reconcile; no provider action was sent from this view.",
      "nx-muted nx-tight"));
  } else if (!rows.length) {
    // Truthful empty-catalogue state: distinct from unavailable.
    list.append(element("p", "The provider catalogue is empty — no libraries are offered yet. Provider setup needs a compatible library and a qualified sample verifier.",
      "nx-muted nx-tight"));
  } else {
    list.append(element("p", "Each row reports the offered library version and profile count — not connectivity. Sample verification covers one approved sample endpoint, not every endpoint. Staged credentials are a session draft, not a persistent provider account.",
      "nx-muted nx-tight"));
    for (const row of rows) {
      const ambiguous = counts.get(row.id) > 1;
      const pending = providerPending.has(row.id), uncertain = providerUncertain.has(row.id);
      const selected = !ambiguous && $("provider-select").value === row.id;
      const rowNode = element("div", undefined, "nx-row nx-between nx-tight nx-v10-provider-row");
      rowNode.dataset.providerKey = row.id;
      const identity = element("div", undefined, "nx-grow nx-tight nx-v10-provider-identity");
      identity.append(
        element("span", row.name, "nx-tight"),
        element("p", `Library ${row.version} · ${row.profile_count} profiles; connectivity is not established by this count.`,
          "nx-muted nx-tight nx-v10-provider-library"));
      const state = element("p", ambiguous ? "Provider identity ambiguous — duplicate provider id; disabled"
        : providerPhaseText(row, pending, uncertain, false), "nx-muted nx-tight nx-v10-provider-state");
      const action = element("div", undefined, "nx-v10-provider-action");
      const node = button("Review setup", () => selectProvider(row.id));
      node.dataset.providerKey = row.id;
      // Provider-specific accessible name: the visible "Review setup" label
      // repeats across rows, so the name carries this row's library identity
      // as DOM text via setAttribute — never HTML injection, never an account
      // or connection claim.
      node.setAttribute("aria-label", `Review setup for ${row.name}`);
      // One selected-current indicator per the row-action contract: it sits on
      // the actionable node itself (the prior rail-button contract), never on
      // both the row wrapper and its child. The wrapper keeps the stable
      // provider key and the focus restoration below is unchanged.
      if (selected) node.setAttribute("aria-current", "true");
      if (ambiguous) {
        // Duplicates are disabled with an explicit reason; nothing is auto-replaced.
        node.disabled = true;
        node.title = "Provider identity ambiguous — duplicate provider id; disabled";
      } else if (pending || uncertain) {
        node.title = uncertain ? "Provider request outcome unconfirmed" : "Provider request in progress";
      }
      action.append(node);
      rowNode.append(identity, state, action);
      list.append(rowNode);
    }
  }
  if (focusKey) {
    const restored = [...list.querySelectorAll("button")].find((node) =>
      node.dataset.providerKey === focusKey && !node.disabled);
    const select = $("provider-select");
    const target = restored || (select.disabled ? $("providers-title") : select);
    if (target && !target.disabled) target.focus({preventScroll: true});
  }
}
// Cancellation compensation: one cancel per row, CAS-guarded with that row's
// exact revision from its own evidence snapshot. A conflict (409) or failure is
// a visible unconfirmed hold on that provider only — never retried, never
// blocking unrelated providers, and never claiming cleanup is confirmed.
function cancelProviderDraft(row, capability) {
  if (!row?.can_cancel) return;
  api("/api/provider-setup", "POST", {
    operation: "cancel", provider_id: row.id, expected_revision: row.revision
  }).catch(() => {
    // CAS conflict (provider_setup_changed) or failure: the outcome is
    // unconfirmed. Keep a visible per-provider hold until an authoritative
    // refresh reconciles it; do not retry and do not touch other providers.
    // The hold and its notice are session-scoped: a refusal landing under a
    // different session must never hold that session's provider.
    if (session === capability) {
      providerUncertain.add(row.id);
      message("Provider cancellation is unconfirmed. Reopen the providers view to reconcile; no automatic retry was sent.", true);
    }
  });
}
function selectProvider(id) {
  if (busy || !session) return;
  const counts = providerIdentityCounts();
  if (counts.get(id) !== 1) return; // Ambiguous identities are never selected.
  const previous = providerProjection?.providers.find((row) => row.id === providerSelectedId);
  // Explicit provider switch: the previous row's server-side staging is not
  // discarded by the local form reset. Reconcile it once with the exact CAS
  // revision before new work on another provider; a conflict leaves a visible
  // unconfirmed hold on the affected provider, never a silent discard. A
  // provider with an in-flight operation is excluded: its pending fence
  // already blocks new work, and the operation's own authoritative result
  // reconciles the row through the late/finally path — a mid-flight cancel
  // would only add a CAS conflict, not cleanup.
  if (previous && previous.id !== id && !providerPending.has(previous.id)) {
    cancelProviderDraft(previous, session);
  }
  if (previous && previous.id !== id && providerPending.has(previous.id)) {
    // Switching away from a row with an in-flight operation: the pending fence
    // blocks a mid-flight cancel, so the row is marked abandoned — with the
    // exact owner token of its in-flight operation — and the operation's own
    // result reconciles it once through the late path — with its CAS revision
    // and the ownership/session fences — instead of the switch silently
    // discarding server-side staging. A newer operation on this row owns a
    // different token, so it never reconciles through this mark.
    providerOperationAbandoned.set(previous.id, providerOperationOwner.get(previous.id));
  }
  $("provider-select").value = id;
  providerSelectedId = id;
  $("provider-credentials-form").reset();
  $("provider-result").hidden = true;
  renderProviderSetup();
}
function openSettings() {
  if (busy || !session || initialisationMode) return;
  settingsReturnMode = mode;
  $("settings-dialog").returnValue = "";
  $("settings-dialog").showModal();
}
function currentProvider() {
  return providerProjection?.providers.find((row) => row.id === $("provider-select").value);
}
const PROVIDER_PHASE_LABELS = {
  credentials_required: "Enter this provider's service login.",
  sample_required: "Credentials staged. Test one sample before continuing.",
  sample_testing: "Testing one sample; full setup has not started.",
  sample_verified: "Sample verification succeeded in simulation only.",
  credentials_rejected: "The sample verifier rejected the service credentials.",
  network_error: "Sample network failure; login is not verified.",
  tunnel_error: "Sample tunnel failure; login is not verified.",
  unsupported_profile: "Unsupported sample profile; login is not verified.",
  cleanup_unconfirmed: "Sample cleanup is unconfirmed. New tests are blocked.",
  setup_unconfirmed: "Setup outcome is unconfirmed. Reconciliation is required.",
  setup_simulated: "Setup handoff simulated. No durable provider account or VPN connection was created.",
  cancelling: "Cancellation requested; waiting for sample cleanup.",
  cancelled: "Provider setup cancelled; staged credentials cleared.",
  library_changed: "The library changed. Stage credentials and test again.",
  account_state_changed: "Canonical account state changed. Stage credentials and test again.",
  account_or_library_changed: "Account or library inputs changed. Stage credentials and test again.",
  expired: "Provider setup expired.",
  unavailable: "No qualified sample verifier is available."
};
function providerPhaseText(row, pending, uncertain, dirty) {
  return uncertain ? "Request outcome unconfirmed. Refresh status before another action."
    : row.setup_hold ? PROVIDER_PHASE_LABELS.setup_unconfirmed
    : providerProjection.cleanup_hold ? PROVIDER_PHASE_LABELS.cleanup_unconfirmed
    : dirty ? "New credentials are not staged; they have not been tested."
    : pending ? "Provider setup request in progress; no automatic retry."
    : PROVIDER_PHASE_LABELS[row.phase] || "Provider state is unknown.";
}
function renderProviderSetup() {
  renderProviderList();
  const row = currentProvider();
  $("provider-setup-panel").hidden = !row;
  if (!row) return;
  const pending = providerPending.has(row.id), uncertain = providerUncertain.has(row.id);
  const dirty = !!($("provider-username").value || $("provider-password").value);
  $("provider-setup-title").textContent = row.name;
  $("provider-library-version").textContent = `Library ${row.version} · ${row.profile_count} profiles; connectivity is not established by this count.`;
  $("provider-phase").textContent = providerPhaseText(row, pending, uncertain, dirty);
  $("provider-credential-fields").disabled = busy || pending || uncertain || row.can_stage !== true;
  $("provider-test").disabled = busy || pending || uncertain || dirty || row.can_test !== true;
  $("provider-complete").disabled = busy || pending || uncertain || dirty || row.can_complete !== true;
  $("provider-cancel").disabled = busy || row.can_cancel !== true;
  const primary = dirty || !row.credentials_staged ? "provider-stage" : row.can_complete ? "provider-complete" : "provider-test";
  for (const id of ["provider-stage", "provider-test", "provider-complete"]) $(id).classList.toggle("nx-btn-primary", id === primary);
  $("provider-test").textContent = providerProjection.verification_scope === "synthetic" ? "2 · Test sample (simulation)" : "2 · Test one sample connection";
  $("provider-complete").textContent = providerProjection.verification_scope === "synthetic" ? "3 · Continue setup (simulation)" : "3 · Continue setup";
}
async function loadProviderSetup() {
  const view = providerViewEpoch, request = ++providerFetchEpoch, capability = session;
  try {
    const value = await api("/api/provider-setup");
    if (view !== providerViewEpoch || request !== providerFetchEpoch || capability !== session) return;
    if (!Array.isArray(value.providers) || value.runtime_applied !== false
        || !["synthetic", "unavailable"].includes(value.verification_scope)) throw new Error("Provider setup evidence is unavailable.");
    const selected = $("provider-select").value;
    providerProjection = value;
    providerUncertain.clear();
    $("provider-select").replaceChildren();
    for (const row of value.providers) {
      const option = document.createElement("option");
      option.value = row.id; option.textContent = row.name; $("provider-select").append(option);
    }
    if (!value.providers.length) {
      const option = document.createElement("option");
      option.value = ""; option.textContent = "No provider libraries available"; $("provider-select").append(option);
    }
    if (value.providers.some((row) => row.id === selected)
        && providerIdentityCounts().get(selected) === 1) $("provider-select").value = selected;
    else $("provider-select").value = ""; // Removed or ambiguous selection is never auto-replaced.
    providerSelectedId = $("provider-select").value;
    // A removed or ambiguous selection never leaves the previous row's staged
    // credential inputs behind: clear them before the panel hides, so nothing
    // lingers hidden or transfers to another provider's identity.
    if ($("provider-select").value !== selected) clearProviderCredentialSecrets();
    $("provider-select").disabled = !value.providers.length;
    $("provider-scope").textContent = value.verification_scope === "synthetic"
      ? "Simulation only: no real VPN login or persistent provider setup is verified."
      : value.providers.length ? "No qualified sample verifier is connected; provider setup is unavailable."
      : "No distributable provider libraries are available. A compatible library and qualified sample verifier are required.";
    renderProviderSetup();
  } catch (_) {
    // Same ownership fence as the success path: a superseded request must
    // never wipe a newer projection, and an older session's failure must
    // never touch a newer session.
    if (view !== providerViewEpoch || request !== providerFetchEpoch || capability !== session) return;
    providerProjection = null;
    $("provider-select").disabled = true;
    $("provider-select").value = "";
    providerSelectedId = "";
    clearProviderCredentialSecrets();
    $("provider-list").replaceChildren();
    $("provider-setup-panel").hidden = true;
    $("provider-scope").textContent = "Provider setup evidence unavailable. Refresh to reconcile; no setup action was retried.";
  }
}
async function providerOperation(operation, credentials) {
  const row = currentProvider(), view = providerViewEpoch, capability = session;
  if (!row || busy || providerPending.has(row.id) && operation !== "cancel") return;
  if (operation !== "cancel" && providerUncertain.has(row.id)) return;
  if (operation === "sample" && $("provider-test").disabled || operation === "complete" && $("provider-complete").disabled) return;
  // Operation ownership: this operation is the latest issued for its provider.
  // A late result may reconcile only while it still owns the entry, so a stale
  // response after leave→reopen never cancels credentials staged by a newer
  // operation on the same provider.
  const owner = {seq: ++providerOperationSeq};
  providerOperationOwner.set(row.id, owner);
  // Supersede any abandonment mark for this row: it can only belong to an
  // older operation, and this operation now owns the row — keeping the stale
  // mark could let it linger after this operation finishes.
  providerOperationAbandoned.delete(row.id);
  const body = {operation, provider_id: row.id, expected_revision: row.revision,
    ...(operation === "sample" ? {consent: true} : {}), ...(credentials || {})};
  providerPending.add(row.id); renderProviderSetup();
  $("provider-result").hidden = true;
  try {
    const result = await api("/api/provider-setup", "POST", body);
    // Late result after the view moved, or for a row abandoned by an explicit
    // switch while this operation was in flight: reconcile once, guarded by
    // ownership, with the CAS revision from this response's own snapshot —
    // never a naive cancel that could drop credentials staged by a newer
    // operation. Works whether the view is closed or reopened; ownership is
    // the at-most-once fence (one response per operation, superseded entries
    // fail). The abandonment mark is owner-scoped: a newer operation issued
    // for this row owns a different token, so the stale mark from a failed
    // older operation can never reconcile — or cancel — the newer operation's
    // own result.
    if ((view !== providerViewEpoch || providerOperationAbandoned.get(row.id) === owner) && capability === session
        && providerOperationOwner.get(row.id) === owner) {
      providerOperationAbandoned.delete(row.id); // Consumed once by this result.
      const closed = result?.providers?.find((value) => value.id === row.id);
      if (closed?.can_cancel) {
        try {
          await api("/api/provider-setup", "POST", {
            operation: "cancel", provider_id: row.id, expected_revision: closed.revision
          });
        } catch (_) {
          // CAS conflict (provider_setup_changed) or failure: a visible
          // unconfirmed hold on this provider only — no automatic retry, no
          // unrelated provider disabled, no cleanup claim without evidence.
          // An older session's failure never holds a newer session.
          if (session === capability) {
            providerUncertain.add(row.id);
            message("Provider cancellation is unconfirmed. Reopen the providers view to reconcile; no automatic retry was sent.", true);
          }
        }
      }
    }
    if (view === providerViewEpoch && capability === session) await loadProviderSetup();
  } catch (error) {
    if (view !== providerViewEpoch || capability !== session) return;
    providerUncertain.add(row.id);
    $("provider-result").textContent = error.status
      ? "Provider action was refused or incomplete. Refresh its status before continuing."
      : "Provider request outcome unconfirmed. Refresh before retrying; no automatic retry was sent.";
    $("provider-result").hidden = false;
  } finally {
    // Ownership-scoped cleanup: a superseded operation never clears a newer
    // operation's pending state or owner entry for the same provider. The
    // abandonment mark this operation owns is consumed here on both the
    // success and rejection paths — a rejected abandoned operation still
    // resolves its own mark, so it can never fire for a later operation.
    if (providerOperationOwner.get(row.id) === owner) {
      providerOperationOwner.delete(row.id);
      providerPending.delete(row.id);
    }
    if (providerOperationAbandoned.get(row.id) === owner) {
      providerOperationAbandoned.delete(row.id);
    }
    if (capability === session && providersViewActive) renderProviderSetup();
  }
}
function settingsLibrary(task) {
  const origin = controlView === "editor" && draft ? "editor" : "settings";
  $("settings-dialog").close("navigate");
  openLibrary(origin, task === "import", task);
}
function discardQuestion() {
  return draft?.saveUncertain
    ? "Discard this local draft? A prior save outcome is unconfirmed; discarding does not undo a possible save."
    : "Discard the current unsaved service draft?";
}
function clearDraft() {
  draft = null;
  $("service-form").reset();
  $("service-id").value = "";
  $("service-id").readOnly = false;
  $("port").value = "";
  $("endpoint-search").value = "";
  $("endpoints").replaceChildren();
  $("selection-review").replaceChildren();
  $("selection-problem-list").replaceChildren();
  $("selection-problems").hidden = true;
  $("selection-evidence").textContent = "";
  $("save-review").textContent = "";
  $("save-blocker").textContent = "";
  $("selected-count").textContent = "0 endpoints selected";
  $("conflict-fields").replaceChildren();
  $("conflict-review").hidden = true;
  $("save-observation").textContent = "";
  $("save-observation").hidden = true;
  $("review-updated").hidden = true;
  updateDraftContext();
}
function proposedSettings() {
  const names = new Set(snapshot.services.map((service) => service.service_id));
  let suffix = 1;
  while (names.has(`service-${suffix}`)) suffix += 1;
  const ports = new Set(snapshot.services.map((service) => service.port));
  ports.add(Number(location.port || (location.protocol === "https:" ? 443 : 80)));
  let port = 8000;
  while (port <= 65535 && ports.has(port)) port += 1;
  return {name: `service-${suffix}`, port: port <= 65535 ? port : ""};
}
function openEditor(service = null) {
  if (!session || busy) return;
  if (draft && (service?.service_id || null) === (draft.service?.service_id || null)) {
    resumeEditor();
    return;
  }
  if (draft && draft.dirty && !window.confirm(discardQuestion())) return;
  const proposed = proposedSettings();
  const initial = {
    service_id: service ? service.service_id : proposed.name,
    port: service ? service.port : proposed.port, region: service ? service.region : "*",
    endpoint_ids: Object.freeze([...(service?.endpoint_ids || [])])
  };
  const base = Object.freeze({...initial, incarnation: service?.incarnation ?? null,
    desired_revision: service?.desired_revision ?? null, revision: snapshot.revision});
  draft = {
    selected: new Set(service ? (service.endpoint_ids || []) : []), dirty: false,
    values: {service_id: initial.service_id, port: String(initial.port), region: initial.region}
  };
  const editing = draft;
  Object.defineProperties(draft, {
    base: {value: base, enumerable: true},
    service: {value: service ? Object.freeze({...initial}) : null, enumerable: true},
    revision: {get: () => editing.accepted?.revision || base.revision, enumerable: true}
  });
  $("service-form").reset();
  $("service-id").value = initial.service_id;
  $("service-id").readOnly = Boolean(service);
  $("port").value = initial.port;
  $("editor-title").textContent = service ? "Configure service" : "Add a service";
  controlView = "editor";
  showMode("control");
  renderEndpoints();
  $("editor-title").focus();
}
function closeEditor(force = false, serviceId = null) {
  if (!force && draft && draft.dirty && !window.confirm(discardQuestion())) return;
  const previous = serviceId || (draft && draft.service && draft.service.service_id);
  clearDraft();
  $("return-to-selection").hidden = true;
  controlView = "overview";
  if (session) showMode("control");
  restoreEditorOrigin(previous);
}
function qualification(record) {
  if (!record) return "Missing profile — explicitly remove or replace this member";
  if (record.status === "static_valid") {
    if (record.credential_requirement === "managed_account") {
      const account = record.account_state === "configured"
        ? "account configured (encrypted), not authenticated"
        : record.account_state === "required" ? "account setup required" : "account state unknown";
      return `Profile valid — ${account} — connectivity unverified`;
    }
    return "Profile valid — connectivity unverified";
  }
  return `${record.status === "missing" ? "Missing" : "Blocked"} — ${(record.reasons || []).join(", ") || "profile qualification required"}`;
}
// Only these nonsecret fields enter ephemeral comparison state.
const intentFields = ["service_id", "port", "region", "endpoint_ids"];
function serviceIntent(value) {
  return Object.freeze({
    service_id: value.service_id, port: Number(value.port), region: value.region,
    endpoint_ids: Object.freeze([...(value.endpoint_ids || [])])
  });
}
function sameIntentField(field, left, right) {
  if (field !== "endpoint_ids") return left === right;
  return Array.isArray(left) && Array.isArray(right) && left.length === right.length
    && new Set(left).size === left.length && new Set(right).size === right.length
    && left.every((id) => right.includes(id));
}
function compareIntent(base, current, latest) {
  return intentFields.map((field) => {
    const draftChanged = !sameIntentField(field, base[field], current[field]);
    const latestChanged = !sameIntentField(field, base[field], latest[field]);
    const agrees = sameIntentField(field, current[field], latest[field]);
    return {field, conflict: draftChanged && latestChanged && !agrees,
      proposal: !draftChanged ? latest[field] : current[field],
      state: agrees ? "Agreement" : !draftChanged ? "Latest saved change" : !latestChanged ? "Your change" : "Choose explicitly"};
  });
}
function currentIntent() {
  captureDraftFields();
  return serviceIntent({...draft.values, endpoint_ids: [...draft.selected]});
}
function latestConfigurationReadable() {
  if (!snapshot || snapshot.identity_protocol !== "incarnation-v1" || snapshot.unavailable || configurationConflict || typeof snapshot.revision !== "string"
    || !snapshot.revision || !Array.isArray(snapshot.services)) return false;
  const ids = new Set(), ports = new Set();
  return snapshot.services.every((row) => {
    if (!row || !Number.isInteger(row.port) || row.port < 1 || row.port > 65535 || ports.has(row.port)) return false;
    ports.add(row.port);
    if (row.service_id === null) return true; // Legacy listener still owns its port.
    if (typeof row.service_id !== "string" || !row.service_id || ids.has(row.service_id)
      || typeof row.incarnation !== "string" || !/^[0-9a-f]{32}$/.test(row.incarnation)
      || typeof row.region !== "string" || !Array.isArray(row.endpoint_ids)
      || !row.endpoint_ids.every((id) => typeof id === "string" && id)
      || new Set(row.endpoint_ids).size !== row.endpoint_ids.length
      || !Number.isInteger(row.desired_revision) || row.desired_revision < 1) return false;
    ids.add(row.service_id);
    return true;
  });
}
function recoveryHold() {
  if (draft.saveUncertain && draft.reconcileReadRequired) return "Save outcome not confirmed. A fresh authoritative read after this attempt is required before review or another mutation. Your draft is retained; use Refresh evidence.";
  if (!latestConfigurationReadable()) return "Latest saved settings are unavailable or inconsistent. Your draft is retained and locked. Refresh evidence; Back to Control keeps independent cleanup reachable.";
  if (draft.targetLost) return "The original service identity changed, was observed deleted, or its revision regressed. This draft cannot overwrite, rebind or recreate that target. Explicitly discard and choose a current service.";
  if (draft.service && !snapshot.services.some((row) => row.service_id === draft.service.service_id)) return "The original service was deleted. This draft cannot silently recreate it. Explicitly discard and choose a new service.";
  return "";
}
function candidateProblem(value) {
  if (!/^[A-Za-z0-9][A-Za-z0-9_.:\-]*$/.test(value.service_id) || value.service_id.length > 128) return "Choose a valid unique service identity.";
  if (!Number.isInteger(value.port) || value.port < 1 || value.port > 65535
    || value.port === Number(location.port || (location.protocol === "https:" ? 443 : 80))) return "Choose a valid port other than management's port.";
  if (snapshot.services.some((row) => (row.port === value.port || (!draft.service && row.service_id === value.service_id))
    && (!draft.service || row.service_id !== draft.service.service_id))) return "Service identity or port is already configured. Cancel comparison and choose an unused value; an existing target is never silently replaced.";
  if (!accountInventoryFresh) return "Refresh current profile evidence before accepting or saving.";
  if (!value.endpoint_ids.length || value.endpoint_ids.some((id) =>
    !endpoints.some((row) => row.endpoint_id === id && row.status === "static_valid"))) return "Exact selection contains missing or blocked members, or is empty. Cancel comparison and explicitly resolve selection; no replacement is automatic.";
  return "";
}
function comparisonCandidate() {
  const review = draft.comparison;
  const candidate = {};
  for (const row of review.rows) {
    if (row.conflict && !review.choices.has(row.field)) return null;
    candidate[row.field] = row.conflict
      ? (review.choices.get(row.field) === "draft" ? review.current : review.latest)[row.field]
      : row.proposal;
  }
  return serviceIntent(candidate);
}
function renderComparison() {
  const review = draft.comparison, root = $("conflict-fields");
  root.replaceChildren();
  const label = {service_id: "Service identity", port: "Local port", region: "Location scope", endpoint_ids: "Exact endpoint membership"};
  const describe = (field, value) => field === "endpoint_ids" ? (value.join(", ") || "(none)") : String(value);
  for (const row of review.rows) {
    const section = element("fieldset", undefined, "nx-stack");
    section.append(element("legend", label[row.field]));
    const bases = review.base === draft.base ? [["Original base (comparison base)", review.base]]
      : [["Original base (context only)", draft.base], ["Comparison base (last accepted saved settings)", review.base]];
    for (const [name, value] of [...bases, ["Your draft", review.current], ["Latest saved", review.latest]]) {
      section.append(element("p", `${name}: ${describe(row.field, value[row.field])}`));
    }
    if (row.field === "endpoint_ids") {
      for (const [name, value] of [["Draft", review.current], ["Latest", review.latest]]) {
        const added = value.endpoint_ids.filter((id) => !review.base.endpoint_ids.includes(id));
        const removed = review.base.endpoint_ids.filter((id) => !value.endpoint_ids.includes(id));
        section.append(element("p", `${name} additions from comparison base: ${added.join(", ") || "(none)"} · removals: ${removed.join(", ") || "(none)"}`, "nx-muted"));
      }
    }
    section.append(element("p", row.state, "nx-muted"));
    if (row.conflict) {
      for (const [choice, text] of [["draft", "Use my draft"], ["latest", "Use latest saved"]]) {
        const control = element("input");
        control.type = "radio";
        control.name = `conflict-${row.field}`;
        control.value = choice;
        control.dataset.conflictField = row.field;
        control.checked = review.choices.get(row.field) === choice;
        control.addEventListener("change", () => {
          if (busy || draft?.comparison !== review) return;
          review.choices.set(row.field, choice);
          updateReview();
        });
        const wrapper = element("label", undefined, "nx-check");
        wrapper.append(control, document.createTextNode(text));
        section.append(wrapper);
      }
    } else section.append(element("p", `Proposed: ${describe(row.field, row.proposal)}`));
    root.append(section);
  }
}
function beginComparison() {
  if (busy || !draft || !session || recoveryHold()) return;
  const current = currentIntent();
  const row = snapshot.services.find((item) => item.service_id === draft.service?.service_id);
  const latest = row ? serviceIntent(row) : current; // Create collisions remain blockers, never adopted targets.
  const base = draft.accepted?.latest || draft.base;
  draft.comparison = {
    revision: snapshot.revision, base, current, latest,
    rows: compareIntent(base, current, latest), choices: new Map()
  };
  renderComparison();
  updateReview();
  $("conflict-title").focus();
}
function updateRecovery() {
  const hold = recoveryHold();
  const needed = draft.stale || draft.saveUncertain || draft.targetLost;
  $("review-updated").hidden = !needed;
  $("review-updated").disabled = busy || Boolean(hold) || Boolean(draft.comparison);
  $("conflict-review").hidden = !draft.comparison;
  $("save-observation").hidden = !draft.saveUncertain;
  if (draft.saveUncertain) {
    let observed = "unknown: refresh readable, consistent saved settings";
    if (!draft.reconcileReadRequired && latestConfigurationReadable()) {
      const row = snapshot.services.find((item) => item.service_id === draft.values.service_id);
      observed = row && intentFields.every((field) => sameIntentField(field, serviceIntent(row)[field], draft.attempt[field]))
        ? "matching the attempted fields" : "different from the attempted fields (or target absent)";
    }
    $("save-observation").textContent = `Save outcome not confirmed. Observed current state: ${observed}. A matching observation does not prove which request caused it. No retry was sent. Review explicitly before a new intent; discarding does not undo a possible save.`;
  }
  if (draft.comparison) {
    const value = comparisonCandidate();
    const problem = hold || (draft.comparison.revision !== snapshot.revision ? "Saved settings changed again. Cancel comparison and review fresh evidence." : !value ? "Choose every conflicting field explicitly." : candidateProblem(value));
    $("conflict-blocker").textContent = problem || "Review all proposed fields and exact membership, then accept. Save remains a separate explicit action.";
    $("conflict-accept").disabled = busy || Boolean(problem);
    $("conflict-cancel").disabled = busy;
    for (const node of $("conflict-fields").querySelectorAll("input")) node.disabled = busy;
  }
  for (const fieldset of $("service-form").querySelectorAll("fieldset")) fieldset.disabled =
    busy || Boolean(draft.comparison) || Boolean(hold);
  return hold;
}
function endpointQualification(record) {
  if (!accountInventoryFresh) return "Stale profile evidence — current eligibility unknown; refresh before new selection or saving. Connectivity unverified.";
  if (record && !["static_valid", "blocked", "missing"].includes(record.status)) return "Profile eligibility unknown — not selectable; refresh evidence. Connectivity unverified.";
  return qualification(record);
}
function endpointFocusKey() {
  const active = document.activeElement;
  if (active === $("endpoint-search")) return "search";
  return $("endpoints").contains(active) || $("selection-problems").contains(active)
    || $("selection-review").contains(active)
    ? active.dataset.selectionKey : null;
}
function restoreEndpointFocus(key, reveal = false) {
  if (!key || busy || !draft || !session || mode !== "control" || controlView !== "editor") return;
  const node = key === "search" ? $("endpoint-search")
    : [...$("editor").querySelectorAll("[data-selection-key]")].find((item) => item.dataset.selectionKey === key);
  if (node && !node.disabled && node.getClientRects().length) node.focus({preventScroll: !reveal});
  else $("endpoint-search").focus({preventScroll: !reveal});
}
function updateReview() {
  updateDraftContext();
  $("return-to-selection").hidden = !draft;
  if (!draft) { $("save").disabled = true; return; }
  const selected = [...draft.selected];
  const records = new Map(endpoints.map((record) => [record.endpoint_id, record]));
  const invalid = selected.filter((id) => !records.has(id) || records.get(id).status !== "static_valid");
  $("selection-evidence").textContent = accountInventoryFresh
    ? "Profile inventory inspected for desired configuration only. Connectivity is unverified."
    : "Inventory evidence is stale or unavailable. Previous profile facts are not current eligibility; refresh before new selection or saving. Your exact draft is retained.";
  const problems = accountInventoryFresh ? invalid : selected;
  $("selection-problems").hidden = problems.length === 0;
  $("selection-problems-title").textContent = "Missing saved members or other selected-profile problems";
  const problemList = $("selection-problem-list");
  problemList.replaceChildren();
  for (const id of problems) {
    const row = element("li", undefined, "nx-row nx-between");
    const description = element("div", undefined, "nx-grow nx-tight");
    description.append(element("p", id), element("p", endpointQualification(records.get(id)), "nx-muted"));
    const remove = button("Remove from draft", () => {
      if (!draft) return;
      draft.selected.delete(id);
      draft.dirty = true;
      renderEndpoints();
    });
    remove.dataset.selectionKey = `remove:${id}`;
    remove.setAttribute("aria-label", `Remove ${id} from draft`);
    row.append(description, remove);
    if (records.get(id)?.credential_requirement === "managed_account") row.append(accountTaskButton(records.get(id), "problem"));
    problemList.append(row);
  }
  $("selected-count").textContent = `${selected.length} endpoint${selected.length === 1 ? "" : "s"} selected`;
  // The tray lists every exact draft member — including search-hidden,
  // missing, stale and blocked ids — with the existing qualification text.
  // Removal is per-id and explicit; nothing here is replaced or filtered.
  $("selection-review").replaceChildren();
  if (!selected.length) $("selection-review").append(element("li", "No endpoints selected."));
  for (const id of selected) {
    const item = element("li", undefined, "nx-row nx-between nx-tight");
    const description = element("div", undefined, "nx-grow nx-tight");
    description.append(element("span", id), element("span", qualification(records.get(id)), "nx-muted"));
    const remove = button("Remove from draft", () => {
      if (!draft) return;
      draft.selected.delete(id);
      draft.dirty = true;
      renderEndpoints();
    });
    remove.dataset.selectionKey = `tray-remove:${id}`;
    remove.setAttribute("aria-label", `Remove ${id} from selection tray`);
    item.append(description, remove);
    $("selection-review").append(item);
  }
  const port = $("port").value;
  $("save-review").textContent = `${$("service-id").value || "Unnamed service"} · local port ${port || "not chosen"} · ${selected.length} explicit members. Save only; no runtime apply or verification.`;
  let blocker = updateRecovery();
  if (blocker) { /* Keep the precise readable recovery hold. */ }
  else if (snapshot?.unavailable || configurationConflict) blocker = "Saved configuration is unavailable or inconsistent with control evidence. Draft preserved; refresh evidence before editing or saving.";
  else if (!accountInventoryFresh) blocker = "Inventory evidence is stale or unavailable. Draft preserved; refresh inventory before selecting or saving.";
  else if (!selected.length) blocker = "Select at least one statically valid profile. Nothing is automatically selected.";
  else if (invalid.length) blocker = "Saved blocked or missing members remain selected. Explicitly remove or replace them before saving.";
  else if (draft.saveUncertain) blocker = "Save outcome not confirmed. Duplicate saving is blocked. Refresh and review the observed saved intent before explicitly accepting a new intent.";
  else if (draft.stale) blocker = "Saved configuration changed. Your draft is preserved. Review updated settings and explicitly accept the exact result before saving.";
  else if (draft.comparison) blocker = "Finish or cancel comparison. Acceptance changes the draft only, not saved settings.";
  else blocker = candidateProblem(currentIntent());
  $("save-blocker").textContent = blocker;
  $("save").disabled = busy || Boolean(blocker);
}
function renderEndpoints() {
  if (!draft) return;
  const root = $("endpoints");
  const focusKey = endpointFocusKey();
  if (!draft.endpointExpansion) draft.endpointExpansion = new Map();
  root.replaceChildren();
  const query = $("endpoint-search").value.trim().toLocaleLowerCase();
  const locations = [...new Set(endpoints.map((item) => item.region))].sort();
  let visible = 0;
  for (const region of locations) {
    const all = endpoints.filter((item) => item.region === region);
    const matches = all.filter((item) => `${item.region} ${item.endpoint_id}`.toLocaleLowerCase().includes(query));
    if (!matches.length) continue;
    visible += matches.length;
    const valid = all.filter((item) => item.status === "static_valid");
    const selectedValid = valid.filter((item) => draft.selected.has(item.endpoint_id));
    const selectedProblems = all.filter((item) => draft.selected.has(item.endpoint_id) && item.status !== "static_valid");
    if (!draft.endpointExpansion.has(region)) {
      draft.endpointExpansion.set(region, selectedValid.length > 0 && all.length <= 12);
    }
    const open = Boolean(query) || draft.endpointExpansion.get(region);
    const group = element("section", undefined, "nx-region nx-tight");
    const header = element("div", undefined, "nx-row nx-between");
    const label = element("label", undefined, "nx-check nx-grow");
    const locationBox = element("input");
    locationBox.type = "checkbox";
    locationBox.dataset.selectionKey = `region:${region}`;
    locationBox.checked = valid.length > 0 && selectedValid.length === valid.length;
    locationBox.indeterminate = selectedValid.length > 0 && selectedValid.length < valid.length;
    locationBox.disabled = !accountInventoryFresh || valid.length === 0;
    label.append(locationBox, element("span", `Select entire location ${region} (${valid.length}${accountInventoryFresh ? "" : " last-known"} profiles)`, "nx-grow"));
    const rows = element("div", undefined, "nx-indent nx-tight");
    rows.id = "endpoint-members-" + [...region].map((c) => c.codePointAt(0).toString(16)).join("-");
    rows.hidden = !open;
    const toggle = button(open ? "Collapse" : "Expand", () => {
      draft.endpointExpansion.set(region, !draft.endpointExpansion.get(region));
      renderEndpoints();
    }, "chevron");
    toggle.dataset.selectionKey = `expand:${region}`;
    toggle.setAttribute("aria-label", `${open ? "Collapse" : "Expand"} ${region}`);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-controls", rows.id);
    toggle.dataset.blocked = String(Boolean(query));
    toggle.disabled = busy || Boolean(query);
    if (query) toggle.title = "Search expands matching locations. Clear search to restore your disclosure choice.";
    const scope = [`${selectedValid.length} selected of ${valid.length} ${accountInventoryFresh ? "eligible for desired configuration" : "last-known eligible; current eligibility unknown"}`];
    if (query) scope.push(`${matches.length} search match${matches.length === 1 ? "" : "es"} of ${all.length} profiles`);
    if (selectedProblems.length) scope.push(`${selectedProblems.length} selected requiring review`);
    const counts = element("p", scope.join(" · "), "nx-muted");
    counts.id = rows.id + "-counts";
    locationBox.setAttribute("aria-describedby", counts.id);
    header.append(label, toggle);
    group.append(header, counts);
    locationBox.addEventListener("change", () => {
      if (busy || !accountInventoryFresh) return;
      // Resolve the full current location explicitly, never a search result.
      for (const item of valid) {
        if (locationBox.checked) draft.selected.add(item.endpoint_id);
        else draft.selected.delete(item.endpoint_id);
      }
      draft.dirty = true;
      renderEndpoints();
    });
    for (const item of matches) rows.append(endpointRow(item));
    group.append(rows);
    root.append(group);
  }
  if (!endpoints.length) root.append(element("p", "No VPN profiles found. Import an existing .ovpn profile to begin. Importing does not select it or start routing.", "nx-muted"));
  else if (!visible) root.append(element("p", "No matching endpoints. Your draft selection is unchanged.", "nx-muted"));
  updateReview();
  restoreEndpointFocus(focusKey);
}
function endpointRow(item) { // Membership retains the single existing checkbox handler.
  const label = element("label", undefined, "nx-check nx-endpoint");
  const checkbox = element("input");
  checkbox.type = "checkbox";
  checkbox.dataset.selectionKey = `endpoint:${item.endpoint_id}`;
  checkbox.checked = draft.selected.has(item.endpoint_id);
  checkbox.disabled = !accountInventoryFresh || (item.status !== "static_valid" && !checkbox.checked);
  const content = element("span", undefined, "nx-grow nx-tight");
  content.append(element("span", item.endpoint_id), stateLabel(endpointQualification(item), item.status !== "static_valid"));
  label.append(checkbox, content); // Account actions are siblings, never checkbox labels.
  checkbox.addEventListener("change", () => {
    if (busy || !accountInventoryFresh) return;
    if (checkbox.checked && item.status === "static_valid") draft.selected.add(item.endpoint_id);
    else if (!checkbox.checked) draft.selected.delete(item.endpoint_id);
    draft.dirty = true;
    renderEndpoints();
  });
  if (item.credential_requirement === "managed_account") {
    const row = element("div", undefined, "nx-tight");
    row.append(label, accountTaskButton(item));
    return row;
  }
  return label;
}
function accountTaskButton(item, context = "endpoint") {
  const control = button(`Configure account for ${item.endpoint_id}`, () => openAccountTask(item.endpoint_id));
  control.dataset.selectionKey = `${context}-account:${item.endpoint_id}`;
  control.dataset.blocked = String(!accountInventoryFresh);
  control.disabled = busy || !accountInventoryFresh;
  return control;
}
// These scopes only place existing canonical explanations; they never grant
// permission. Every action still uses its unchanged presentation.blockers.
function installationControlReasons(presentations, idPrefix = "installation-control-reason-") {
  const installationReasons = new Map();
  for (const presentation of presentations) {
    for (const action of ["start", "stop", "reconnect"]) {
      const reason = presentation.blockers[action];
      const installationWide = !controlFresh || controlProjection.runtime_binding !== "configured"
        || (action !== "stop" && (controlProjection.qualification_acquisition === "resources_pending"
          || (presentation.control && !presentation.control.operation_pending
            && (snapshot.unavailable || configurationConflict))));
      if (reason && installationWide && !installationReasons.has(reason)) {
        installationReasons.set(reason, `${idPrefix}${installationReasons.size}`);
      }
    }
  }
  return installationReasons;
}
function servicePresentations() {
  const services = [...(snapshot?.services || [])];
  for (const row of controlProjection?.services || []) {
    if (!services.some((service) => service.service_id === row.service_id)) {
      services.push({...(row.retained_intent || row.applied || {}), service_id: row.service_id, runtimeOnly: true});
    }
  }
  return services.map((service) => {
    const controls = (controlProjection?.services || []).filter((row) => row.service_id === service.service_id);
    const control = service.service_id && controls.length === 1 ? controls[0] : null;
    const rows = (Array.isArray(statusProjection?.services) ? statusProjection.services : []).filter((row) =>
      row.port === service.port && row.service_id === service.service_id
      && row.desired_revision === service.desired_revision);
    const candidate = rows.length === 1 ? rows[0] : null;
    // Anonymous legacy identity is usable only when its port is unambiguous.
    const unique = service.service_id || services.filter((row) => row.port === service.port).length === 1;
    const revision = statusProjection?.configuration_revision ?? candidate?.last_observation?.configuration_revision;
    const identityBound = Boolean(candidate && unique && !service.runtimeOnly
      && !snapshot.unavailable && !configurationConflict);
    const bound = identityBound && typeof snapshot.revision === "string" && revision === snapshot.revision;
    // Keep correctly identified historical/storage evidence even without a
    // current request binding. Its presence never makes availability current.
    const observation = identityBound ? candidate : null;
    const event = observation?.last_observation;
    const eventBound = Boolean(bound && event && service.service_id && controlFresh && control
      && controlProjection.runtime_binding === "configured"
      && control.observed?.current_admission === "active" && control.observed?.execution_scope === "live"
      && !control.operation_pending && !control.cleanup_required
      && event.configuration_revision === snapshot.revision
      && event.desired_revision === service.desired_revision
      && typeof event.generation === "string" && event.generation
      && event.generation === observation.current_generation
      && event.evidence === "passive_runtime_request" && event.before_restart !== true
      && typeof event.observed_at === "number" && Number.isFinite(event.observed_at)
      && event.availability === observation.availability);
    const status = observation ? {...observation, availability: eventBound ? observation.availability : "unknown"} : null;
    const availability = availabilityState(status);
    const lifecycle = controlFresh ? control?.observed?.lifecycle : null;
    let summary = "Availability unknown";
    if (controlFresh && control?.cleanup_required) summary = "Cleanup required — review retained Stop";
    else if (controlFresh && control?.operation_pending) summary = `Operation pending — ${lifecycle || "refresh evidence"}`;
    else if (availability === "available") summary = `Last request successful · ${observationTime(event.observed_at)}`;
    else if (availability === "degraded") summary = `Request incident · ${observationTime(event.observed_at)} · inspect Service status`;
    else if (lifecycle === "stopped") summary = "Stopped · availability unknown";
    else if (controlFresh && control?.desired && !control.applied && !control.retained_intent
      && control.observed?.current_admission === "inactive") summary = "Settings saved — not applied";
    const blockers = Object.fromEntries(["start", "stop", "reconnect"].map((action) => [action, controlBlocker(control, action)]));
    const primaryAction = controlFresh && control?.cleanup_required && !blockers.stop ? "stop"
      : availability === "available" && !blockers.stop ? "stop"
      : lifecycle === "stopped" && !blockers.start ? "start" : null;
    return {service, control, observation: status, summary, availability, primaryAction,
      configuredAddress: !service.runtimeOnly && !snapshot.unavailable
        && typeof service.configured_address === "string" ? service.configured_address : null,
      blockers,
      evidenceReason: !identityBound ? "Status snapshot is unavailable or not bound to this saved service and revision. Refresh evidence."
        : bound ? "" : "Status revision unconfirmed — retained history only; availability unknown."};
  });
}
function renderServices() {
  const root = $("services");
  // The search input is display state only; keep it in sync with the
  // session-bound query (sign-out clears both).
  const searchInput = $("service-search");
  if (searchInput.value !== servicesSearchQuery) searchInput.value = servicesSearchQuery;
  const active = root.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = active?.dataset.presentationKey;
  const openDetails = new Set([...root.querySelectorAll("details[open][data-service-details-key]")]
    .map((node) => node.dataset.serviceDetailsKey));
  root.replaceChildren();
  const presentations = servicePresentations();
  const installationReasons = installationControlReasons(presentations);
  $("runtime-summary").replaceChildren(element("p",
    controlFresh && controlProjection.runtime_binding === "configured"
      ? "Runtime integration bound. Actions require a current server plan and qualification. Saving does not apply changes; lifecycle state alone is not evidence of availability."
      : "Saving configuration does not start or apply VPNs."));
  for (const [reason, id] of installationReasons) {
    const explanation = element("p", reason);
    explanation.id = id;
    $("runtime-summary").append(explanation);
  }
  $("runtime-label").textContent = controlFresh && controlProjection.runtime_binding === "configured" ? "Lifecycle and passive request evidence" : "Runtime control unavailable";
  if (snapshot.unavailable) $("runtime-summary").append(element("p",
    "Saved configuration is unavailable, not empty. Retained runtime intent remains available for cleanup."));
  // Display-only filtering: the query changes what this grid shows and
  // nothing else. presentations/keys/rail/selection/draft/projection above and
  // below are all computed from the unfiltered read model.
  const query = servicesSearchQuery.trim().toLocaleLowerCase();
  const keys = selectionKeys(presentations);
  const visible = presentations.map((presentation, index) => ({presentation, index, key: keys[index]}))
    .filter((entry) => serviceMatchesQuery(entry.presentation.service, query));
  const count = $("service-count");
  if (query) {
    count.textContent = `Showing ${visible.length} of ${presentations.length} service records. Search changes only what is displayed; selection, eligibility, drafts and retained runtime records are unchanged.`;
    count.hidden = false;
  } else {
    count.textContent = "";
    count.hidden = true;
  }
  // The clear affordance exists only for an active query; the column header
  // visibility is owned by renderScopedService, the single writer.
  $("service-search-clear").hidden = !query;
  if (!presentations.length) {
    const empty = element("div", undefined, "nx-panel nx-empty nx-tight");
    empty.append(element("h3", snapshot.unavailable ? "Saved configuration unavailable" : "No services configured"), element("p", snapshot.unavailable ? "Refresh evidence to recover desired services. An unavailable configuration is not proof that no runtime resources exist." : "Add a service to choose explicit endpoints and save a desired local listener. No VPN is started.", "nx-muted"));
    root.append(empty);
  } else if (!visible.length) {
    // An empty search result is not an availability or configuration claim.
    const empty = element("div", undefined, "nx-panel nx-empty nx-tight");
    empty.append(element("h3", "No records match this search"), element("p", "The saved configuration and retained runtime records are unchanged. Clear the search to see every record.", "nx-muted"));
    root.append(empty);
  } else {
    for (const {presentation, index, key} of visible) {
      root.append(serviceCard(presentation, index, openDetails, installationReasons, "", key));
    }
  }
  renderAdvanced();
  renderObjectRail();
  renderScopedService();
  if (focusKey) {
    const restored = [...root.querySelectorAll("button, summary")].find((node) =>
      node.dataset.presentationKey === focusKey);
    if (restored && !restored.disabled) restored.focus({preventScroll: true});
    else $("refresh").focus({preventScroll: true});
  }
}
// Display-only search matcher for the collection grid: service identity
// (substring), port (substring) or an exact endpoint id. It never widens
// eligibility and never re-derives identity — selection keys come from the
// existing selectionKeys(presentations) binding, and the read model, rail,
// draft and control projection are untouched by the query.
function serviceMatchesQuery(service, query) {
  if (!query) return true;
  if (service.service_id && service.service_id.toLocaleLowerCase().includes(query)) return true;
  if (String(service.port).includes(query)) return true;
  return (service.endpoint_ids || []).some((id) => id.toLocaleLowerCase() === query);
}
// One service renderer, reused by the overview grid and the selected-service
// scope. It owns the exact same evidence, blockers and actions; nothing is
// duplicated or re-derived for the scoped view. idPrefix keeps DOM ids unique
// between the hidden overview grid and the visible scoped body.
function serviceCard(presentation, index, openDetails, installationReasons, idPrefix, selectionKey = null) {
  const {service, control, observation} = presentation;
  const card = element("article", undefined, "nx-service");
  // Identity track. The name is a control only through the existing workspace
  // selection path — selectWorkspaceObject with the exact selectionKeys
  // binding passed by the caller. An ambiguous or unbound key is never a
  // control, so it renders as a plain heading; no second eligibility
  // algorithm exists here.
  const identity = element("div", undefined, "nx-v10-service-identity");
  const titleBox = element("div", undefined, "nx-grow nx-tight");
  const name = service.service_id || `Legacy listener ${service.port}`;
  if (selectionKey) {
    const title = button(name, () => selectWorkspaceObject(selectionKey), undefined);
    title.classList.add("nx-v10-service-name");
    title.dataset.presentationKey = JSON.stringify([service.service_id || null, service.port, "identity"]);
    // Exact selection key beside the presentation key: only this name control
    // is a valid Back origin for the selection.
    title.dataset.workspaceKey = selectionKey;
    titleBox.append(title);
  } else {
    titleBox.append(element("h3", name));
  }
  titleBox.append(element("p", service.region === "*" ? "Explicit endpoint set" : service.region, "nx-muted"));
  identity.append(icon("globe"), titleBox);
  card.append(identity);
  // Connection-evidence track: the same badge, summaries and notes the card
  // has always carried — nothing re-derived, nothing widened.
  const status = element("div", undefined, "nx-v10-service-status");
  const conciseSummary = presentation.summary.replace(/ · availability unknown$/, "");
  if (conciseSummary !== "Availability unknown") status.append(element("p", conciseSummary));
  status.append(healthBadge(observation));
  if (control?.cleanup_required) status.append(stateLabel("Cleanup required · retained intent must be reviewed", true));
  if (!control) status.append(element("p", "Saved desired configuration · runtime lifecycle unknown", "nx-muted"));
  if (service.runtimeOnly) status.append(element("p", "No saved desired service. Process-local runtime record retained for review and cleanup.", "nx-note"));
  // The status track is mounted in the fixed identity/status/address/actions/
  // details order: the health badge, cleanup label and runtime notes the track
  // owns are part of the card, never a detached build product.
  card.append(status);
  // Configured-address track. The desired snapshot owns configured addresses,
  // never a delayed status row; it does not establish an observed listener or
  // request availability.
  const address = presentation.configuredAddress;
  const addressRow = element("div", undefined, "nx-row");
  const addressTrack = element("div", undefined, "nx-v10-service-address");
  if (typeof address === "string" && address) {
    const copyStatus = element("p", "", "nx-note");
    copyStatus.setAttribute("role", "status");
    copyStatus.hidden = true;
    addressRow.append(element("p", address, "nx-mono nx-address"));
    addressRow.append(button("Copy configured address", async () => {
      // Feedback stays inline on this card: the global message is never
      // overwritten by a copy result, so unrelated status copy is preserved.
      try {
        await navigator.clipboard.writeText(address);
        copyStatus.textContent = "Configured address copied. This does not test listener reachability.";
        copyStatus.classList.remove("nx-note-error");
        copyStatus.hidden = false;
      } catch (_) {
        copyStatus.textContent = "Copy unavailable. Select and copy the displayed configured address.";
        copyStatus.classList.add("nx-note-error");
        copyStatus.hidden = false;
      }
    }, "copy"));
    addressTrack.append(addressRow);
    addressTrack.append(copyStatus);
    addressTrack.append(element("p", "Configured address only — not an observed running listener", "nx-muted"));
  } else addressTrack.append(element("p", `Configured port ${service.port} · address unavailable without bind-host evidence`, "nx-muted"));
  addressTrack.append(element("p", service.endpoint_ids ? `${service.endpoint_ids.length} explicit endpoint${service.endpoint_ids.length === 1 ? "" : "s"} · connectivity unverified` : "Legacy regional membership · explicit migration not available here", "nx-muted"));
  card.append(addressTrack);
  card.append(element("hr", undefined, "nx-rule"));
  const actions = element("div", undefined, "nx-row nx-v10-service-actions");
  if (service.service_id && !service.runtimeOnly) {
    const configure = button("Configure", () => openEditor(service), "settings",
      presentation.summary === "Settings saved — not applied");
    configure.dataset.serviceId = service.service_id;
    configure.dataset.blocked = String(Boolean(snapshot.unavailable || configurationConflict));
    configure.disabled = busy || Boolean(snapshot.unavailable || configurationConflict);
    actions.append(configure);
  }
  if (service.service_id) {
    const localReasons = new Map();
    for (const action of ["start", "stop", "reconnect"]) {
      const node = button(action[0].toUpperCase() + action.slice(1), () => requestControl(service.service_id, action).then(() => {
        // Settlement focus return only on the scoped Overview surface: the
        // exact enabled action regains focus, never a grid button or Refresh;
        // an ended session keeps requestControl's own focus.
        if (!session || $("control-service").hidden || controlView !== "overview") return;
        if (idPrefix !== "scoped" || workspaceTab !== "overview") return;
        if (workspaceSelection !== (service.runtimeOnly ? `runtime|${service.service_id}` : `saved|${service.service_id}`)) return;
        const settled = [...$("control-service-body").querySelectorAll("button")].find((item) =>
          item.dataset.controlServiceId === service.service_id && item.dataset.controlAction === action);
        if (settled && !settled.disabled) { settled.focus(); return; }
        $("control-service-title").focus();
      }), undefined, presentation.primaryAction === action);
      const blocker = presentation.blockers[action];
      node.dataset.controlAction = action;
      node.dataset.controlServiceId = service.service_id;
      node.dataset.blocked = String(Boolean(blocker));
      node.disabled = busy || Boolean(blocker);
      actions.append(node);
      if (blocker) {
        if (installationReasons.has(blocker)) {
          node.setAttribute("aria-describedby", installationReasons.get(blocker));
        } else {
          if (!localReasons.has(blocker)) {
            localReasons.set(blocker, {id: `${idPrefix}control-reason-${index}-${localReasons.size}`, labels: []});
          }
          const group = localReasons.get(blocker);
          group.labels.push(node.textContent);
          node.setAttribute("aria-describedby", group.id);
        }
      }
    }
    for (const [reason, group] of localReasons) {
      const explanation = element("p", `${group.labels.join(" / ")}: ${reason}`, "nx-muted");
      explanation.id = group.id;
      actions.append(explanation);
    }
  }
  // SL-6 server-derived per-action impact preview: served classification facts
  // only, read from the control row. Never re-derived from endpoint membership
  // or target data, never an eligibility/blocker input, and never rendered when
  // the server supplied no preview. An incomplete server impact is reported as
  // incomplete and never as "no impact".
  const impactPreview = control?.action_impact_preview;
  if (impactPreview && ["start", "stop", "reconnect"].some((action) => impactPreview[action])) {
    const summaries = [];
    for (const action of ["start", "stop", "reconnect"]) {
      const entry = impactPreview[action];
      if (!entry) continue;
      const label = action[0].toUpperCase() + action.slice(1);
      let verdict;
      if (entry.requires_acknowledgement === true) {
        verdict = "impact-bearing — acknowledgement required";
      } else if (entry.impact_complete === false) {
        verdict = "server could not establish complete peer impact";
      } else {
        verdict = "no server-reported dependent impact";
      }
      const counts = [];
      const shared = (entry.shared_endpoint_services || []).length;
      const dependents = (entry.routing_dependents || []).length;
      if (shared > 0) counts.push(`${shared} shared endpoint service${shared === 1 ? "" : "s"}`);
      if (dependents > 0) counts.push(`${dependents} affected routing dependent${dependents === 1 ? "" : "s"}`);
      summaries.push(`${label}: ${verdict}${counts.length ? ` — ${counts.join(" · ")}` : ""}`);
    }
    if (summaries.length) {
      actions.append(element("p", `Server impact preview — ${summaries.join(" · ")}`, "nx-muted"));
    }
    // SL-7 safety disclosures (validation + recovery plan): rendered exactly as
    // served in each preview entry's safety_disclosures. The client never
    // re-derives, rewrites or fabricates disclosure text; identical served
    // values are merged for readability, and an entry without served
    // disclosures renders nothing.
    const validationParts = [];
    const validationSeen = new Set();
    const recoverySeen = new Map();
    for (const action of ["start", "stop", "reconnect"]) {
      const safety = impactPreview[action]?.safety_disclosures;
      if (!safety) continue;
      const checks = Array.isArray(safety.validation?.required_checks)
        ? safety.validation.required_checks.join(", ") : "";
      const seconds = safety.validation?.max_proof_seconds;
      const validation = checks && typeof seconds === "number" && Number.isFinite(seconds)
        ? `required checks ${checks}; proof window ${seconds} seconds` : "";
      if (validation && !validationSeen.has(validation)) {
        validationSeen.add(validation);
        validationParts.push(validation);
      }
      const recovery = typeof safety.recovery === "string" ? safety.recovery : "";
      if (recovery) {
        const label = action[0].toUpperCase() + action.slice(1);
        if (!recoverySeen.has(recovery)) recoverySeen.set(recovery, []);
        recoverySeen.get(recovery).push(label.toLowerCase());
      }
    }
    const disclosureParts = [];
    if (validationParts.length) disclosureParts.push(`validation: ${validationParts.join(" / ")}`);
    for (const [recovery, labels] of recoverySeen) {
      disclosureParts.push(`recovery (${labels.join("/")}): ${recovery}`);
    }
    if (disclosureParts.length) {
      actions.append(element("p", `Safety disclosures — ${disclosureParts.join(" · ")}`, "nx-muted"));
    }
  }
  if (presentation.availability === "degraded") actions.append(button("Inspect service status", () => showMode("status", true)));
  for (const node of [...addressRow.querySelectorAll("button"), ...actions.querySelectorAll("button")]) node.dataset.presentationKey =
    JSON.stringify([service.service_id || null, service.port, node.dataset.controlAction || node.textContent]);
  card.append(actions);
  const details = element("details", undefined, "nx-v10-service-details");
  const detailsKey = JSON.stringify([service.service_id || null,
    service.service_id ? null : service.port, "service-details"]);
  details.dataset.serviceDetailsKey = detailsKey;
  details.open = openDetails.has(detailsKey);
  const summary = element("summary", "Service details");
  summary.dataset.presentationKey = detailsKey;
  details.append(summary);
  if (presentation.evidenceReason) details.append(element("p", presentation.evidenceReason, "nx-muted"));
  if (control) appendControlState(details, control);
  for (const [label, intent] of [
    ["Saved desired", service.runtimeOnly ? null : service],
    ["Last applied", control?.applied], ["Retained runtime", control?.retained_intent]
  ]) {
    if (!intent) continue;
    details.append(element("p", `${label} membership`, "nx-muted"));
    const members = element("ul", undefined, "nx-review");
    for (const id of intent.endpoint_ids || []) members.append(element("li", id));
    details.append(members);
  }
  card.append(details);
  return card;
}
function appendControlState(card, row) {
  const observed = row.observed || {};
  const freshness = controlFresh ? "" : "Stale last snapshot — current lifecycle, admission and execution scope unconfirmed. ";
  card.append(element("p", `${freshness}Lifecycle: ${observed.lifecycle || "unknown"} · ${controlFresh ? "current admission" : "last snapshot admission"}: ${observed.current_admission || "unknown"} · execution scope: ${observed.execution_scope || "unverified"}`, "nx-muted"));
  card.append(element("p", `Desired revision: ${row.desired?.desired_revision ?? "none"} · last applied: ${row.applied?.desired_revision ?? "none"} · retained: ${row.retained_intent?.desired_revision ?? "none"} · currently runtime-applied: ${controlFresh && row.runtime_applied === true ? "yes" : "not confirmed"}`, "nx-muted"));
  if (typeof observed.observed_at === "number" && Number.isFinite(observed.observed_at)) card.append(element("p", `Last lifecycle observation: ${new Date(observed.observed_at * 1000).toLocaleString()} · not a health check`, "nx-muted"));
  if (row.cleanup_required) card.append(stateLabel("Cleanup required · retained intent must be reviewed", true));
  if (observed.reason) card.append(element("p", controlReason(observed.reason), "nx-muted"));
}
function controlBlocker(row, action) {
  if (!controlFresh) return "Refresh evidence before runtime control. No action will be replayed.";
  if (controlProjection.runtime_binding !== "configured") return "Runtime integration is not bound. Start, stop and reconnect are unavailable.";
  if (action !== "stop" && controlProjection.qualification_acquisition === "resources_pending") return "Qualification probe resources require cleanup before activation.";
  if (!row) return "No managed control record. Legacy listeners require explicit membership before control.";
  if (row.operation_pending) return "A server operation is pending. Refresh evidence after it settles.";
  if (action !== "stop" && (snapshot.unavailable || configurationConflict)) return "Saved configuration is unavailable or changed during refresh. Refresh consistent evidence before starting or reconnecting. Retained Stop remains separate.";
  if (action === "start" && !row.desired) return "No saved desired service to start. Retained intent may still be stopped.";
  if (action !== "start" && !row.retained_intent) return "No retained runtime intent to stop or reconnect.";
  return "";
}
function controlReason(reason) {
  const reasons = {
    qualification_cleanup_required: "Qualification probe cleanup is not confirmed. Runtime activation remains blocked until trusted cleanup succeeds.",
    live_runtime_unavailable: "A live runtime integration is unavailable; dry-run or unverified execution cannot start service.",
    qualification_unavailable: "Current authentication, tunnel, DNS and traffic qualification is unavailable.",
    qualification_stale: "Live qualification expired. Refreshing this page does not create qualification.",
    shared_physical_reconnect_blocked: "Reconnect is blocked because a physical tunnel is shared. Peer services must not be interrupted.",
    stop_required_before_apply: "Stop the retained runtime intent before starting the saved desired revision.",
    impact_unavailable: "The server could not establish peer impact. No action is permitted.",
    service_not_managed: "No retained managed intent is available for this operation.",
    configuration_changed: "Saved configuration changed. Refresh evidence before another action.",
    control_revision_changed: "Runtime control state changed. Refresh evidence before another action.",
    operation_failed: "The runtime operation failed. Refresh evidence to inspect lifecycle and cleanup requirements."
  };
  return reasons[reason] || "The server could not authorize or confirm this operation. Review configuration and runtime evidence before continuing.";
}
function invalidateControl() {
  controlFresh = false;
  if (snapshot) {
    renderServices();
    renderStatus();
  }
}
function reviewControl(plan) {
  const dialog = $("control-dialog");
  $("control-review-title").textContent = `Review ${plan.action}`;
  const target = plan.target;
  const content = $("control-review");
  content.replaceChildren(
    element("p", `Target service: ${target.service_id} · port ${target.port} · desired revision ${target.desired_revision}`, "nx-note"),
    element("p", `Target configuration revision: ${target.configuration_revision}`, "nx-mono"),
    element("p", "This interrupts the target service. Availability is unknown. Reconnect releases and restarts retained intent, not a newer saved configuration."),
    element("h3", "Exact target endpoints")
  );
  const members = element("ul", undefined, "nx-review");
  for (const id of target.endpoint_ids) members.append(element("li", id));
  content.append(members);
  for (const [key, label] of [["shared_endpoint_services", "Shared endpoint services"], ["routing_dependents", "Affected routing dependents"]]) {
    content.append(element("h3", label));
    const ids = plan.impact?.[key] || [];
    const list = element("ul", undefined, "nx-review");
    for (const id of ids) list.append(element("li", id));
    content.append(ids.length ? list : element("p", "None reported by the server.", "nx-muted"));
  }
  if (plan.impact?.untracked_shared_use) content.append(element("p", "The server reports untracked shared use.", "nx-note"));
  // SL-5b: present the server-derived effects classification exactly as served —
  // the dialog surfaces plan.impact.requires_acknowledgement and the served
  // impact facts above; it never re-derives impact from target membership.
  const acknowledgement = plan.impact?.requires_acknowledgement === true;
  content.append(element("p", acknowledgement
    ? "Server classification: impact-bearing — acknowledgement required."
    : "Server classification: no server-reported dependent impact — acknowledgement not required.", "nx-muted"));
  // SL-7 safety disclosures: the served validation + recovery text for this
  // exact plan action, read from the same served snapshot row the service card
  // preview uses. Never re-derived from the plan or target, and never rendered
  // when the server served no disclosure for this action.
  const safetyRow = controlProjection?.services?.find(
    (item) => item.service_id === plan.target.service_id);
  const safety = safetyRow?.action_impact_preview?.[plan.action]?.safety_disclosures;
  if (safety) {
    const checks = Array.isArray(safety.validation?.required_checks)
      ? safety.validation.required_checks.join(", ") : "";
    const seconds = safety.validation?.max_proof_seconds;
    if (checks && typeof seconds === "number" && Number.isFinite(seconds)) {
      content.append(element("p",
        `Validation: required checks ${checks}; proof window ${seconds} seconds.`, "nx-note"));
    }
    if (typeof safety.recovery === "string" && safety.recovery) {
      content.append(element("p", `Recovery: ${safety.recovery}`, "nx-note"));
    }
  }
  $("control-confirm").textContent = `Confirm ${plan.action}`;
  return new Promise((resolve) => {
    const finish = (accepted) => {
      dialog.removeEventListener("cancel", cancel);
      $("control-cancel").onclick = null;
      $("control-confirm").onclick = null;
      cancelControlReview = null;
      dialog.close();
      resolve(accepted);
    };
    const cancel = (event) => { event.preventDefault(); finish(false); };
    cancelControlReview = () => finish(false);
    dialog.addEventListener("cancel", cancel);
    $("control-cancel").onclick = () => finish(false);
    $("control-confirm").onclick = () => finish(true);
    dialog.showModal();
    $("control-cancel").focus();
  });
}
async function requestControl(serviceId, action) {
  const row = controlProjection?.services?.find((item) => item.service_id === serviceId);
  if (busy || controlBlocker(row, action)) return;
  const body = {
    service_id: serviceId, action,
    // Stop remains possible with retained intent after desired configuration loss.
    expected_configuration_revision: controlProjection.configuration_revision ?? "",
    expected_control_revision: controlProjection.control_revision
  };
  setBusy(true);
  let actionSent = false;
  try {
    message(`Checking ${action} plan for ${serviceId}…`);
    const plan = await api("/api/service-control/plan", "POST", body);
    if (plan.allowed !== true) {
      message(`${action} blocked: ${controlReason(plan.blocker)} No action was sent.`, true);
      return;
    }
    if (plan.service_id !== serviceId || plan.action !== action || plan.control_revision !== body.expected_control_revision
        || !plan.target || plan.target.service_id !== serviceId || !Array.isArray(plan.target.endpoint_ids)) {
      throw new Error("Server plan did not match the requested target and revision.");
    }
    if (action !== "start" && !await reviewControl(plan)) {
      message("Runtime action cancelled. No action was sent.");
      return;
    }
    if (!session) return;
    // Only the opaque token returned by this exact server plan is forwarded.
    if (plan.impact_token != null) body.impact_token = plan.impact_token;
    actionSent = true;
    await api("/api/service-control/action", "POST", body);
    controlFresh = false;
    await refresh();
    message(`${action} completed according to the server. Review lifecycle and admission; service availability remains unknown.`);
  } catch (error) {
    invalidateControl();
    message(`${actionSent ? "Action outcome may be uncertain; do not repeat it." : "Plan could not be confirmed; no action was sent."} ${controlReason(error.message)} ${error.status === 401 ? "Session ended. Sign in again; no action will be replayed." : "Refresh evidence before another runtime action."}`, true);
  } finally {
    setBusy(false);
    const origin = [...$("services").querySelectorAll("button[data-control-action]")].find((node) => node.dataset.controlServiceId === serviceId && node.dataset.controlAction === action);
    if (!session) $("token").focus();
    else if (origin && !origin.disabled) origin.focus();
    else $("refresh").focus();
  }
}
function renderAdvanced() {
  $("advanced-services").replaceChildren();
  if (!snapshot.services.length) $("advanced-services").append(element("p", "No saved service revisions.", "nx-muted"));
  for (const service of snapshot.services) {
    const row = element("div", undefined, "nx-tight");
    row.append(element("h3", service.service_id || `Legacy port ${service.port}`));
    row.append(element("p", `Desired: ${service.desired_revision ?? "legacy / unspecified"} · recorded applied: ${service.recorded_applied_revision ?? "not recorded"} · runtime applied: see separate process-lifetime ledger`, "nx-mono"));
    $("advanced-services").append(row);
  }
  for (const row of controlProjection?.services || []) {
    const details = element("section", undefined, "nx-tight");
    details.append(element("h3", `${row.service_id} · process-lifetime control ledger`));
    appendControlState(details, row);
    for (const [key, label] of [["desired", "Desired"], ["applied", "Last successfully applied"], ["retained_intent", "Retained cleanup intent"]]) {
      const intent = row[key];
      details.append(element("p", intent
        ? `${label}: configuration ${intent.configuration_revision ?? controlProjection.configuration_revision} · revision ${intent.desired_revision} · port ${intent.port} · endpoints: ${(intent.endpoint_ids || []).join(", ")}`
        : `${label}: none`, "nx-mono"));
    }
    $("advanced-services").append(details);
  }
}
const RUNTIME_LOG_STAMP = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$/;
const RUNTIME_LOG_EXPORT_FILENAME = "nexus-runtime-retry-log-query.json";
function runtimeLogQueryBody(exportRequested) {
  const from = $("runtime-log-from").value.trim();
  const to = $("runtime-log-to").value.trim();
  for (const [value, label] of [[from, "From"], [to, "To"]]) {
    if (value && (!RUNTIME_LOG_STAMP.test(value) || Number(value.slice(0, 4)) < 1970 || Number(value.slice(0, 4)) > 9998)) {
      throw new Error(`${label} must be strict UTC YYYY-MM-DDTHH:MM:SS.ffffffZ with year 1970–9998, or empty for an unbounded side.`);
    }
  }
  if (from && to && from > to) throw new Error("From must not be after To. No query was sent.");
  const limit = Number($("runtime-log-limit").value);
  if (!Number.isInteger(limit) || limit < 1 || limit > 64) throw new Error("Limit must be a whole number from 1 to 64. No query was sent.");
  // Frozen fresh copy per call: the stored identity can never be mutated by a
  // caller, and export re-sends via Object.assign (its own copy).
  return Object.freeze({from_utc: from || null, to_utc: to || null, severity: "error", limit: limit, export: exportRequested});
}
// Safe shape check for a successful query/export envelope before it is
// rendered, stored or downloaded. A 200 with a malformed body is an error,
// never fresh or partial evidence.
function runtimeLogResultShapeOk(result) {
  return Boolean(result) && typeof result === "object" && !Array.isArray(result)
    && typeof result.contract === "string"
    && Array.isArray(result.rows)
    && Boolean(result.source_snapshot) && typeof result.source_snapshot === "object";
}
function runtimeLogStatus(text, error = false) {
  $("runtime-log-status").textContent = text;
  $("runtime-log-status").hidden = !text;
  $("runtime-log-status").classList.toggle("nx-note-error", error);
}
function runtimeLogError(error) {
  if (error.status === 400) return "Invalid runtime log query. Check the strict UTC stamps, limit and window; the source returned nothing.";
  if (error.status === 503) return "Runtime log source unavailable. No evidence was retrieved; anything previously displayed is stale and not a health claim.";
  return "Query could not be completed. No evidence was retrieved; anything previously displayed is stale and not a health claim.";
}
function runtimeLogField(label, value) {
  const row = element("p", undefined, "nx-mono");
  row.append(document.createTextNode(`${label}: `), element("span", value === null || value === undefined ? "none" : String(value)));
  return row;
}
function renderRuntimeLog(result) {
  const evidence = $("runtime-log-evidence");
  evidence.replaceChildren();
  const snapshot = result.source_snapshot;
  const summary = element("div", undefined, "nx-tight");
  summary.append(element("h3", "Query evidence"));
  summary.append(element("p", "Bounded retrieval of at most 64 executor failure records. This is not the complete window or history, and empty matches are not proof of health or absence of failures.", "nx-muted"));
  for (const [label, value] of [
    ["Source state", snapshot.state], ["Coverage", snapshot.coverage],
    ["Retention", snapshot.retention], ["Attach generation", snapshot.attach_generation],
    ["Capacity", snapshot.capacity], ["Snapshot limit", snapshot.snapshot_limit],
    ["Snapshot truncated", snapshot.truncated], ["Oldest sequence", snapshot.oldest_sequence],
    ["Latest sequence", snapshot.latest_sequence], ["Evicted", snapshot.evicted],
    ["Discarded on attach", snapshot.discarded_on_attach], ["Rejected", snapshot.rejected],
    ["Ignored", snapshot.ignored], ["Observer failures", snapshot.observer_failures],
    ["Retrieved", result.retrieved_count], ["Matched", result.matched_count],
    ["Returned", result.returned_count], ["Query truncated", result.query_truncated],
  ]) summary.append(runtimeLogField(label, value));
  evidence.append(summary);
  for (const row of result.rows) {
    const item = element("div", undefined, "nx-tight nx-selected");
    for (const [label, field] of [
      ["Timestamp", "timestamp"], ["Attempt", "attempt"], ["Dry run", "dry_run"],
      ["Execution context", "execution_context"], ["Severity", "severity"],
      ["Kind", "kind"], ["Message", "message"], ["Source", "source"],
      ["Scope", "scope"], ["Sequence", "sequence"], ["Attach generation", "attach_generation"],
    ]) item.append(runtimeLogField(label, row[field]));
    evidence.append(item);
  }
  evidence.hidden = false;
}
// Cancellation-of-relevance policy: ANY control edit invalidates generation
// and freshness, even while a request is pending. The network request may
// still finish, but its result is then stale: it is never rendered, stored,
// downloaded or used to re-enable export, and there is no blind auto retry.
// The pending UI stays until the request's own completion cleans it up via
// its owner token (so a sign-out or a newer request is never clobbered).
for (const id of ["runtime-log-from", "runtime-log-to", "runtime-log-limit"]) {
  $(id).addEventListener("input", () => {
    runtimeLogGeneration += 1;
    runtimeLogFresh = null;
    $("runtime-log-export").disabled = true;
    runtimeLogStatus("Controls changed since the last successful query; export is unavailable until you run the query again. Any request already in flight will be ignored when it finishes; nothing stale is displayed, enabled or carried into new evidence.");
  });
}
async function runRuntimeLogQuery() {
  if (runtimeLogPending || !session || busy) return {outcome: "no-result", reason: "busy"};
  let body;
  try { body = runtimeLogQueryBody(false); }
  catch (error) {
    runtimeLogFresh = null;
    $("runtime-log-export").disabled = true;
    runtimeLogStatus(`${error.message} Export is blocked until a query succeeds with the current controls.`, true);
    return {outcome: "invalid", reason: error.message};
  }
  runtimeLogPending = true;
  const owner = {};
  runtimeLogRequestOwner = owner;
  const generation = ++runtimeLogGeneration;
  $("runtime-log-run").disabled = true;
  $("runtime-log-export").disabled = true;
  runtimeLogStatus("Running query…");
  try {
    const result = await api("/api/runtime-logs/query", "POST", body);
    // Relevance guards: a generation bump (control edit or sign-out), session
    // loss, or a newer owning request makes this response stale — ignored,
    // never rendered, stored or re-enabled.
    if (generation !== runtimeLogGeneration || !session || runtimeLogRequestOwner !== owner) {
      return {outcome: "no-result", reason: "stale"};
    }
    if (!runtimeLogResultShapeOk(result)) {
      runtimeLogFresh = null;
      $("runtime-log-evidence").replaceChildren();
      $("runtime-log-evidence").hidden = true;
      runtimeLogStatus("The source returned a malformed result; nothing was retrieved, no evidence is displayed and no export is available.", true);
      return {outcome: "error", reason: "malformed-result"};
    }
    renderRuntimeLog(result);
    // Immutable identity of the successful query: exact body, generation and
    // displayed result. Export may only re-send this exact body with
    // export:true; it never reads the currently edited controls.
    runtimeLogFresh = {generation, body, result};
    runtimeLogStatus("Query completed. Rows are error records only, from a bounded retrieved snapshot; empty matches are not proof of health or absence of failures.");
    return {outcome: "success", result};
  } catch (error) {
    if (generation !== runtimeLogGeneration || !session || runtimeLogRequestOwner !== owner) return {outcome: "no-result", reason: "stale"};
    runtimeLogFresh = null;
    $("runtime-log-evidence").replaceChildren();
    $("runtime-log-evidence").hidden = true;
    runtimeLogStatus(`${runtimeLogError(error)} Nothing was retrieved; no evidence is displayed and no export is available.`, true);
    return {outcome: "error", reason: error.message};
  } finally {
    // Only this request's own completion cleans the pending slot; a newer
    // request or a sign-out already owns/cleared it and must not be clobbered.
    if (runtimeLogRequestOwner === owner) {
      runtimeLogRequestOwner = null;
      runtimeLogPending = false;
      $("runtime-log-run").disabled = false;
      $("runtime-log-export").disabled = runtimeLogFresh === null;
    }
  }
}
$("runtime-log-run").addEventListener("click", () => { runRuntimeLogQuery(); });
$("runtime-log-export").addEventListener("click", async () => {
  // Typed no-result guard first: busy/pending/sign-out never downloads.
  if (runtimeLogPending || busy || !session) {
    runtimeLogStatus("A query is already running or the session is unavailable; nothing was exported.");
    return {outcome: "no-result", reason: "busy"};
  }
  // Local invalid input blocks the download outright: no re-send, no reuse
  // of any stored result. (Freshness invalidation on control edits happens
  // in the input listeners; a blocked click here changes nothing.)
  try { runtimeLogQueryBody(false); }
  catch (error) {
    runtimeLogStatus(`${error.message} Export is blocked until a query succeeds with the current controls.`, true);
    return {outcome: "invalid", reason: error.message};
  }
  if (!runtimeLogFresh || runtimeLogFresh.generation !== runtimeLogGeneration) {
    runtimeLogStatus("Run query first: export is only available for the exact query currently displayed.");
    return {outcome: "no-result", reason: "not-fresh"};
  }
  const owner = {};
  runtimeLogRequestOwner = owner;
  runtimeLogPending = true;
  const generation = runtimeLogGeneration;
  $("runtime-log-run").disabled = true;
  $("runtime-log-export").disabled = true;
  runtimeLogStatus("Exporting the displayed query…");
  try {
    const exportResult = await api("/api/runtime-logs/query", "POST", Object.assign({}, runtimeLogFresh.body, {export: true}));
    // Relevance guard BEFORE any delivery (standing decision): a generation
    // bump (a real control edit or sign-out), session loss, or a newer owning
    // request makes this response stale — nothing is downloaded, rendered or
    // stored, and the operator's newer status is never overwritten.
    if (generation !== runtimeLogGeneration || !session || runtimeLogRequestOwner !== owner) return {outcome: "no-result", reason: "stale"};
    // Safe shape check: a malformed 200 is an error, never a download.
    if (!runtimeLogResultShapeOk(exportResult)) {
      runtimeLogFresh = null;
      $("runtime-log-evidence").replaceChildren();
      $("runtime-log-evidence").hidden = true;
      runtimeLogStatus("The export response was malformed; nothing was downloaded, no evidence is displayed and no export is available.", true);
      return {outcome: "error", reason: "malformed-result"};
    }
    // Generation is intact here (the guard above returned otherwise), so the
    // downloaded file is the ACTUAL export response for the displayed query:
    // update the displayed snapshot and the fresh identity's result to it.
    downloadJson(exportResult, RUNTIME_LOG_EXPORT_FILENAME);
    runtimeLogFresh.result = exportResult;
    renderRuntimeLog(exportResult);
    runtimeLogStatus(`Exported as ${RUNTIME_LOG_EXPORT_FILENAME}: the downloaded file is the actual response to the export request (export:true) for the displayed query, and the displayed evidence now shows that export response. Error records only, from a bounded snapshot; not health evidence and not a durable audit.`);
    return {outcome: "success"};
  } catch (error) {
    // Generation relevance too: a late failure must never overwrite the newer
    // control-change status or clear a newer request's state.
    if (generation !== runtimeLogGeneration || !session || runtimeLogRequestOwner !== owner) return {outcome: "no-result", reason: "stale"};
    runtimeLogFresh = null;
    $("runtime-log-evidence").replaceChildren();
    $("runtime-log-evidence").hidden = true;
    runtimeLogStatus(`${runtimeLogError(error)} Nothing was exported; no evidence is displayed and no export is available until you run the query again.`, true);
    return {outcome: "error", reason: error.message};
  } finally {
    // Only this request's own completion cleans the pending slot; preserve
    // signed-out state and any newer request's state.
    if (runtimeLogRequestOwner === owner) {
      runtimeLogRequestOwner = null;
      runtimeLogPending = false;
      $("runtime-log-run").disabled = false;
      $("runtime-log-export").disabled = runtimeLogFresh === null;
    }
  }
});
// ---------------------------------------------------------------------------
// Inventory change review (Library task) — bounded and explicit. One canonical
// control plane: only the existing backend endpoints POST /api/inventory/baseline
// and POST /api/inventory/changes. No request is sent on page load, library
// disclosure, task navigation or refresh; every capture/review/replace is one
// explicit operator action. No auto-advance (a review never replaces the
// baseline), no auto-retry after any failure, and no persistence: the baseline
// id is memory-only and bound to the exact session that captured it.
const INVENTORY_BASELINE_PATH = "/api/inventory/baseline";
const INVENTORY_CHANGES_PATH = "/api/inventory/changes";
// Opaque urlsafe token shape (backend: non-empty ASCII, at most 64 chars).
const INVENTORY_BASELINE_ID_SHAPE = /^[A-Za-z0-9_-]{1,64}$/;
// Fixed backend verdict reason codes only; anything else is never echoed.
const INVENTORY_SCAN_REASON_SHAPE = /^[a-z][a-z0-9_]{0,63}$/;
const INVENTORY_CLASSIFICATION_LABELS = {
  added: "Added since the baseline",
  missing: "Missing since the baseline",
  changed_profile: "Profile content changed",
  changed_status: "Readiness status changed",
  changed_dependencies: "Dependencies changed",
  changed_reasons: "Qualification reasons changed",
};
const INVENTORY_FIELD_LABELS = {
  region: "region", status: "status", profile_sha256: "profile_sha256",
  dependencies: "dependencies", reasons: "reasons",
  credential_requirement: "credential_requirement",
};
function inventoryReviewStatus(text, error = false) {
  $("inventory-review-status").textContent = text;
  $("inventory-review-status").hidden = !text;
  $("inventory-review-status").classList.toggle("nx-note-error", error);
}
function inventoryBaselineActive() {
  return Boolean(inventoryBaseline && session && inventoryBaseline.session === session
    && INVENTORY_BASELINE_ID_SHAPE.test(inventoryBaseline.id));
}
function updateInventoryReviewControls() {
  const active = inventoryBaselineActive();
  const locked = busy || inventoryReviewPending;
  $("inventory-capture").disabled = locked;
  $("inventory-review-run").disabled = locked || !active;
  $("inventory-baseline-replace").disabled = locked || !active;
  $("inventory-baseline-note").textContent = active
    ? "A baseline is captured in this sign-in. Review changes compares the current files with it; Replace baseline needs its own explicit confirmation."
    : "No baseline is captured in this sign-in. Capture a baseline first; nothing is compared until you do.";
}
function inventoryReviewErrorText(error, action) {
  // Fixed operator guidance keyed ONLY on settled fixed reason codes. No
  // exception text, paths or request contents are ever echoed.
  if (error.reason === "inventory_baseline_conflict") {
    return action === "capture"
      ? "The stored baseline changed since this page last learned it. Nothing was captured or replaced, and the request was not retried."
      : "The baseline used for this review is no longer the stored baseline. No comparison was produced, and the request was not retried.";
  }
  if (error.reason === "inventory_baseline_required") {
    return "No baseline exists in this sign-in (for example after a management restart). Nothing was compared, and the request was not retried.";
  }
  if (error.reason === "inventory_baseline_slots_full") {
    return "Review capacity for active sign-ins is full. Nothing was captured or replaced, and the request was not retried.";
  }
  if (error.reason === "inventory_scan_incomplete") {
    return action === "capture"
      ? "The inventory scan was incomplete, so no baseline was captured. The previous baseline, if any, is unchanged."
      : "The inventory scan was incomplete, so no comparison was produced. The baseline is unchanged and any earlier result is stale, not a current diff.";
  }
  if (error.status === 400) return "The request was rejected as malformed. Nothing was captured, replaced or compared, and the request was not retried.";
  return "The request did not complete. Nothing was captured, replaced or compared, and the request was not retried.";
}
function inventoryScanReasonTexts(error) {
  const texts = [];
  for (const reason of Array.isArray(error.reasons) ? error.reasons : []) {
    if (typeof reason === "string" && INVENTORY_SCAN_REASON_SHAPE.test(reason)) texts.push(reason);
  }
  return texts;
}
function showInventoryConflict(error, action) {
  // Explicit operator choice only; the failed request is never retried.
  inventoryConflict = {reason: error.reason, current: error.current_baseline_id ?? null, action};
  const current = typeof inventoryConflict.current === "string" ? inventoryConflict.current : null;
  $("inventory-conflict-detail").textContent = current
    ? `${inventoryReviewStatusTextForConflict(inventoryConflict)} The stored baseline id is ${current}. Choose explicitly: use it for the next review, or capture a new baseline.`
    : `${inventoryReviewStatusTextForConflict(inventoryConflict)} No current baseline id is available. Choose explicitly: capture a new baseline.`;
  $("inventory-conflict-use-current").hidden = !current;
  $("inventory-conflict").hidden = false;
  updateInventoryReviewControls();
}
function inventoryReviewStatusTextForConflict(conflict) {
  return conflict.reason === "inventory_baseline_conflict"
    ? "Baseline conflict: the stored baseline no longer matches the one this page last learned about."
    : "No baseline is stored in this sign-in, so the local baseline reference is stale.";
}
async function captureInventoryBaseline(expectedId) {
  if (busy || !session || inventoryReviewPending) return;
  inventoryReplaceConfirm = false;
  $("inventory-replace-confirm").hidden = true;
  const owner = {};
  inventoryReviewOwner = owner;
  inventoryReviewPending = true;
  const generation = ++inventoryReviewGeneration;
  const sessionAtStart = session;
  updateInventoryReviewControls();
  inventoryReviewStatus(expectedId === null ? "Capturing a new baseline…" : "Replacing the baseline with a fresh capture…");
  try {
    const result = await api(INVENTORY_BASELINE_PATH, "POST", {expected_baseline_id: expectedId});
    // Relevance guard BEFORE any state change: sign-out, a generation bump or
    // a newer owning request makes this response stale; nothing is stored.
    if (generation !== inventoryReviewGeneration || !session || sessionAtStart !== session
        || inventoryReviewOwner !== owner) return;
    // Explicit id shape required: a malformed reply is never a fresh baseline.
    if (!result || typeof result !== "object" || typeof result.baseline_id !== "string"
        || !INVENTORY_BASELINE_ID_SHAPE.test(result.baseline_id)) {
      inventoryReviewStatus("The baseline response was malformed. No baseline was adopted, stored or displayed, and nothing was retried.", true);
      return;
    }
    inventoryBaseline = {session, id: result.baseline_id};
    inventoryConflict = null;
    $("inventory-conflict").hidden = true;
    const counts = result.counts && typeof result.counts === "object" ? result.counts : null;
    inventoryReviewStatus(counts
      ? `Baseline captured: ${counts.endpoints} endpoint${counts.endpoints === 1 ? "" : "s"} in ${counts.regions} region${counts.regions === 1 ? "" : "s"}. Per-file consistency only; connectivity is unverified. The baseline id is held in memory for this sign-in only.`
      : "Baseline captured. Per-file consistency only; connectivity is unverified. The baseline id is held in memory for this sign-in only.");
  } catch (error) {
    if (generation !== inventoryReviewGeneration || !session || sessionAtStart !== session
        || inventoryReviewOwner !== owner) return;
    handleInventoryReviewError(error, "capture");
  } finally {
    // Only this request's own completion cleans the pending slot.
    if (inventoryReviewOwner === owner) {
      inventoryReviewOwner = null;
      inventoryReviewPending = false;
      updateInventoryReviewControls();
    }
  }
}
async function reviewInventoryChanges() {
  if (busy || !session || inventoryReviewPending || !inventoryBaselineActive()) return;
  const baselineId = inventoryBaseline.id; // Frozen at call time; never re-read.
  const owner = {};
  inventoryReviewOwner = owner;
  inventoryReviewPending = true;
  const generation = ++inventoryReviewGeneration;
  const sessionAtStart = session;
  updateInventoryReviewControls();
  inventoryReviewStatus("Reviewing changes against the captured baseline…");
  try {
    const result = await api(INVENTORY_CHANGES_PATH, "POST", {baseline_id: baselineId});
    if (generation !== inventoryReviewGeneration || !session || sessionAtStart !== session
        || inventoryReviewOwner !== owner) return;
    if (!inventoryReviewResultShapeOk(result)) {
      inventoryReviewStatus("The review response was malformed. No comparison is displayed and the baseline is unchanged; nothing was retried.", true);
      return;
    }
    // Explicit shape gate first, then render. A review never advances or
    // replaces the baseline: the stored id is untouched by any review.
    renderInventoryReview(result);
    inventoryReviewStatus(`Review complete for the captured baseline. Per-file consistency only; connectivity is unverified. The baseline is unchanged by this review.`);
  } catch (error) {
    if (generation !== inventoryReviewGeneration || !session || sessionAtStart !== session
        || inventoryReviewOwner !== owner) return;
    handleInventoryReviewError(error, "review");
  } finally {
    if (inventoryReviewOwner === owner) {
      inventoryReviewOwner = null;
      inventoryReviewPending = false;
      updateInventoryReviewControls();
    }
  }
}
function inventoryReviewResultShapeOk(result) {
  return Boolean(result) && typeof result === "object" && !Array.isArray(result)
    && result.contract === "nexus.inventory-change-report/1"
    && typeof result.baseline_id === "string" && INVENTORY_BASELINE_ID_SHAPE.test(result.baseline_id)
    && result.scan_complete === true && Array.isArray(result.changes)
    && result.counts && typeof result.counts === "object" && !Array.isArray(result.counts)
    && typeof result.impact_truncated === "boolean" && typeof result.detail_truncated === "boolean";
}
function handleInventoryReviewError(error, action) {
  const reasons = inventoryScanReasonTexts(error);
  const reasonLine = reasons.length ? ` Scan reasons: ${reasons.join(", ")}.` : "";
  inventoryReviewStatus(`${inventoryReviewErrorText(error, action)}${reasonLine}`, true);
  if (action === "review" && !$("inventory-review-results").hidden) {
    // A failed review never yields a diff: mark any displayed results stale.
    const notice = $("inventory-review-notice");
    const stale = "This review produced no diff, so any results displayed are stale and not a current comparison. The baseline is unchanged.";
    if (!notice.textContent.includes("stale and not a current comparison")) {
      notice.textContent = notice.hidden ? stale : `${notice.textContent} ${stale}`;
      notice.hidden = false;
    }
  }
  if (error.status === 409
      && ["inventory_baseline_conflict", "inventory_baseline_required"].includes(error.reason)) {
    showInventoryConflict(error, action);
    return;
  }
  // inventory_baseline_slots_full and inventory_scan_incomplete: message only.
  // No choice is offered and nothing is retried; a failed capture/review
  // leaves any previous baseline and its local reference untouched.
  updateInventoryReviewControls();
}
function renderInventoryReview(result) {
  const rows = $("inventory-review-rows");
  rows.replaceChildren();
  const counts = result.counts;
  const summary = element("p", `Added: ${counts.added} · Missing: ${counts.missing} · Changed profile: ${counts.changed_profile} · Changed status: ${counts.changed_status} · Changed dependencies: ${counts.changed_dependencies} · Changed reasons: ${counts.changed_reasons} · Unchanged: ${counts.unchanged}`);
  rows.append(summary);
  const notices = [];
  if (result.detail_truncated) {
    notices.push("The per-endpoint detail was too large and was replaced by these counts only. No missing endpoint is claimed: a count of zero missing is not proven by a truncated report.");
  }
  if (result.impact_truncated) {
    notices.push("Saved-reference detail capped; not a complete list.");
  }
  if (result.consistency !== "static" && result.consistency !== "exact") {
    notices.push("Consistency is per file only; no cross-file or whole-inventory snapshot is claimed.");
  }
  const notice = $("inventory-review-notice");
  notice.textContent = notices.length ? notices.join(" ") : "";
  notice.hidden = notices.length === 0;
  // affected_services_total is deliberately never displayed: it counts
  // (service, endpoint) pairs, not distinct services, and may hide counts
  // when saved references are unknown. Only per-row saved references are shown.
  $("inventory-review-results").hidden = false;
  if (!result.changes.length) {
    // A true no-change claim requires a complete, untruncated report with
    // every change class at zero. A detail-truncated report renders counts
    // only and must never claim "no changes"; when counts are non-zero with
    // no detail, the report must say explicitly that detail is unavailable.
    const zeroChangeCounts = counts.added === 0 && counts.missing === 0 &&
      counts.changed_profile === 0 && counts.changed_status === 0 &&
      counts.changed_dependencies === 0 && counts.changed_reasons === 0;
    if (!result.detail_truncated && !result.impact_truncated && zeroChangeCounts) {
      rows.append(element("p", "No added, missing or changed endpoints in this comparison. Unchanged endpoints are counted above; this is not a connectivity or health claim.", "nx-muted"));
    } else if (result.detail_truncated) {
      rows.append(element("p", "Per-endpoint detail is unavailable for this truncated report; the counts above are the only comparison evidence. No claim is made that no changes occurred.", "nx-muted"));
    } else {
      rows.append(element("p", "No per-endpoint rows to display in this report; impact detail is capped. No claim is made that no changes occurred.", "nx-muted"));
    }
    return;
  }
  for (const change of result.changes) {
    const row = element("div", undefined, "nx-service");
    row.dataset.inventoryEndpoint = String(change.endpoint_id);
    const label = INVENTORY_CLASSIFICATION_LABELS[change.classification];
    row.append(element("p", `${change.endpoint_id} — ${label || "Changed"}`));
    if (Array.isArray(change.changed_fields) && change.changed_fields.length) {
      const fields = change.changed_fields
        .map((field) => INVENTORY_FIELD_LABELS[field] || field)
        .join(", ");
      row.append(element("p", `Changed fields: ${fields}`, "nx-muted"));
    }
    if (change.previous_status !== null && change.previous_status !== undefined) {
      row.append(element("p", `Previous status: ${change.previous_status}`, "nx-muted"));
    }
    if (change.current_status !== null && change.current_status !== undefined) {
      row.append(element("p", `Current status: ${change.current_status}`, "nx-muted"));
    }
    if (Array.isArray(change.reasons) && change.reasons.length) {
      row.append(element("p", `Reasons: ${change.reasons.join(", ")}`, "nx-muted"));
    }
    if (typeof change.changed_dependency_count === "number") {
      row.append(element("p", `Dependency changes: ${change.changed_dependency_count}`, "nx-muted"));
    }
    if (change.classification === "missing") {
      row.append(element("p", "The endpoint was present in the baseline and is absent from the current complete enumeration. Nothing about connectivity is inferred.", "nx-muted"));
    }
    if (Array.isArray(change.affected_services)) {
      row.append(element("p", change.affected_services.length
        ? `Saved services referencing this endpoint: ${change.affected_services.join(", ")}`
        : "Saved services referencing this endpoint: none in the saved configuration.", "nx-muted"));
    } else if (change.affected_services === "unknown") {
      row.append(element("p", "Saved-service impact is unknown: the saved configuration could not be proven exact for this endpoint.", "nx-muted"));
    }
    row.append(element("p", "Connectivity is unverified.", "nx-muted"));
    rows.append(row);
  }
}
$("inventory-capture").addEventListener("click", () => captureInventoryBaseline(null));
$("inventory-review-run").addEventListener("click", () => reviewInventoryChanges());
$("inventory-baseline-replace").addEventListener("click", () => {
  // Replace is its own explicit review/confirm/cancel flow; the click only
  // opens the confirmation, it never captures directly.
  if (busy || !session || inventoryReviewPending || !inventoryBaselineActive()) return;
  inventoryConflict = null;
  $("inventory-conflict").hidden = true;
  inventoryReplaceConfirm = true;
  $("inventory-replace-confirm").hidden = false;
  $("inventory-replace-confirm-yes").focus();
});
$("inventory-replace-confirm-yes").addEventListener("click", () => {
  if (busy || !session || inventoryReviewPending || !inventoryBaselineActive()) return;
  inventoryReplaceConfirm = false;
  $("inventory-replace-confirm").hidden = true;
  captureInventoryBaseline(inventoryBaseline.id); // Confirmed: expected = captured id.
});
$("inventory-replace-confirm-no").addEventListener("click", () => {
  inventoryReplaceConfirm = false;
  $("inventory-replace-confirm").hidden = true;
  inventoryReviewStatus("Baseline replacement was cancelled. Nothing was captured or replaced.");
  updateInventoryReviewControls();
});
$("inventory-conflict-use-current").addEventListener("click", () => {
  // Explicit adoption of the server-reported current baseline id. The choice
  // only settles the local reference; no request runs automatically.
  if (busy || !session || !inventoryConflict) return;
  const current = inventoryConflict.current;
  if (typeof current !== "string" || !INVENTORY_BASELINE_ID_SHAPE.test(current)) return;
  inventoryBaseline = {session, id: current};
  inventoryConflict = null;
  $("inventory-conflict").hidden = true;
  inventoryReviewStatus("The current stored baseline is adopted for this sign-in. No review or capture ran automatically; run an action explicitly when ready.");
  updateInventoryReviewControls();
});
$("inventory-conflict-capture-new").addEventListener("click", () => {
  // Explicit fresh-capture choice: clears the stale local reference first.
  // No request runs automatically; Capture baseline remains an explicit action.
  if (busy || !session || inventoryReviewPending) return;
  inventoryBaseline = null;
  inventoryConflict = null;
  $("inventory-conflict").hidden = true;
  inventoryReviewStatus("The stale local baseline reference was cleared. Nothing was captured automatically; choose Capture baseline to capture a new baseline explicitly.");
  updateInventoryReviewControls();
});
function availabilityState(service) {
  const seconds = service?.fresh_for_seconds;
  const age = performance.now() - statusReceivedAt;
  return typeof seconds === "number" && Number.isFinite(seconds) && seconds > 0 && seconds <= 60
    && Number.isFinite(age) && age >= 0 && age < seconds * 1000
    && ["available", "degraded"].includes(service.availability) ? service.availability : "unknown";
}
function availabilityLabel(service) {
  return {available: "Available · last observed request", degraded: "Degraded · request incident",
    unknown: "Availability unknown · no fresh bound request"}[availabilityState(service)];
}
function healthBadge(service) {
  const state = availabilityState(service);
  const node = element("span", undefined, `nx-state ${state === "available" ? "nx-operational" : state === "degraded" ? "nx-degraded" : "nx-unknown"}`);
  node.dataset.healthPort = String(service?.port ?? "");
  node.append(icon(state === "available" ? "check" : state === "degraded" ? "warning" : "unknown"), document.createTextNode(availabilityLabel(service)));
  return node;
}
function scheduleDiagnosticsExpiry() {
  clearTimeout(diagnosticsExpiryTimer);
  const remaining = (statusProjection?.services || []).map((service) =>
    service.fresh_for_seconds * 1000 - (performance.now() - statusReceivedAt))
    .filter((value) => Number.isFinite(value) && value > 0 && value <= 60000);
  if (!remaining.length) return;
  diagnosticsExpiryTimer = setTimeout(() => {
    if (!session) return;
    renderServices();
    renderStatus();
    scheduleDiagnosticsExpiry();
  }, Math.ceil(Math.min(...remaining)) + 1);
}
function observationTime(value) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Date(value * 1000).toLocaleString() : "Time unknown";
}
function statusServiceControls(serviceId) {
  if (busy || !session) return;
  // Resolve the exact unique identity with the same selection-key rule the
  // rail uses; an ambiguous or removed identity is never guessed at.
  const presentations = servicePresentations();
  const keys = selectionKeys(presentations);
  const index = keys.findIndex((entry) => entry === `saved|${serviceId}` || entry === `runtime|${serviceId}`);
  if (index < 0) {
    message("This service is missing or has a duplicate ID. Refresh evidence before choosing a service.");
    return;
  }
  const key = keys[index];
  const runtimeOnly = presentations[index].service.runtimeOnly;
  // One target rule for both surfaces: a saved key binds only its Configure
  // control, a runtime-only key only its retained Stop. A disabled Configure
  // is never replaced by Stop.
  const target = (root) => (runtimeOnly
    ? [...root.querySelectorAll("button")].find((node) =>
        node.dataset.controlServiceId === serviceId && node.dataset.controlAction === "stop" && !node.disabled)
    : [...root.querySelectorAll("button")].find((node) => node.dataset.serviceId === serviceId && !node.disabled));
  // A visible grid carrying this exact key is the direct origin: show the
  // Control overview and focus the exact enabled target, or the grid name.
  const name = $("services").hidden ? null : [...$("services").querySelectorAll("button")].find((node) =>
    node.dataset.workspaceKey === key);
  if (name) {
    navDestination = "control";
    controlView = "overview";
    showMode("control");
    (target($("services")) || name).focus();
    return;
  }
  // Filtered out or already scoped: bind the exact key through the existing
  // selection path (no HTTP), then focus the scoped target or its title.
  selectWorkspaceObject(key);
  (target($("control-service-body")) || $("control-service-title")).focus();
}
function openHistoryTask(task = "overview", serviceId = null) {
  if (busy || !session) return;
  if (serviceId !== null) {
    historyContext = serviceId;
    historyReturnFocus = document.activeElement?.dataset.statusKey || null;
  }
  if (task === "archives" && historyTask === "repair") historyReturnToRepair = true;
  historyTask = task;
  $("history-tools").open = true;
  renderHistoryTask();
  $(task === "repair" ? "history-preview" : task === "archives" ? "archive-list" : "history-task-title").focus();
}
function renderHistoryTask() {
  $("history-actions").hidden = historyTask !== "overview";
  $("history-repair-task").hidden = historyTask !== "repair";
  $("history-archive-task").hidden = historyTask !== "archives";
  $("history-task-back").hidden = historyTask === "overview";
  $("history-return-repair").hidden = historyTask !== "archives" || !historyReturnToRepair;
  $("history-task-title").textContent = {overview: "Diagnostic history tasks",
    repair: "Repair diagnostic history", archives: "Review preserved recovery archives"}[historyTask];
  $("history-context").textContent = `Installation-wide diagnostic history${historyContext ? ` · opened from ${historyContext}` : ""}. Backups and repairs include retained services, not only the originating service. Current availability and VPN runtime are never restored.`;
}
function statusSampleText(item, service, technical = false) {
  return `${observationTime(item.observed_at)} · ${item.availability === "available" ? "Request completed" : "Request incident"}${technical ? ` · saved revision ${item.desired_revision}` : ""}${item.before_restart ? " · before restart" : ""}${service.current_generation && item.generation !== service.current_generation ? " · prior configuration/route generation" : !service.current_generation && !item.before_restart ? " · historical binding" : ""}`;
}
function renderStatus() {
  const root = $("status-services");
  const active = root.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = active?.dataset.statusKey;
  const position = {x: scrollX, y: scrollY};
  const openDetails = new Set([...root.querySelectorAll("details[open][data-status-details-key]")]
    .map((node) => node.dataset.statusDetailsKey));
  root.replaceChildren();
  const collected = statusProjection && Array.isArray(statusProjection.services);
  const presentations = servicePresentations();
  const services = presentations.map(({service, observation}) => observation || service);
  const counts = {available: 0, degraded: 0, unknown: 0};
  for (const presentation of presentations) counts[presentation.availability]++;
  $("status-summary").textContent = !collected ? "Status projection unavailable — service availability unknown"
    : services.length ? `${counts.available} last request successful · ${counts.degraded} request incident${counts.degraded === 1 ? "" : "s"} · ${counts.unknown} unknown · passive samples, not continuous monitoring`
      : snapshot.unavailable || configurationConflict ? "Saved configuration unavailable — availability unknown"
      : "Unconfigured — no services saved";
  // Only a genuinely readable empty population may claim no saved services and
  // no collected observations; a failed status or configuration projection is
  // never presented as an empty one, and a configuration conflict is never
  // presented as unconfigured.
  if (!services.length) {
    if (!collected) $("status-services").append(element("p", "Status evidence unavailable. Refresh evidence to retry.", "nx-panel nx-empty"));
    else if (snapshot.unavailable || configurationConflict) $("status-services").append(element("p", "Saved configuration unavailable — availability unknown. Refresh evidence to recover desired services; an unavailable configuration is not proof that no runtime resources exist.", "nx-panel nx-empty"));
    else $("status-services").append(element("p", "No saved services in this projection. No runtime observations have been collected.", "nx-panel nx-empty"));
  }
  for (const presentation of presentations) {
    const service = presentation.observation || presentation.service;
    const card = element("article", undefined, "nx-service");
    const statusKey = (kind) => JSON.stringify([presentation.service.service_id || null, presentation.service.port, kind]);
    const disclosure = (label, kind) => {
      const details = element("details");
      details.dataset.statusDetailsKey = statusKey(kind);
      details.open = openDetails.has(details.dataset.statusDetailsKey);
      const summary = element("summary", label);
      summary.dataset.statusKey = statusKey(kind);
      details.append(summary);
      return details;
    };
    card.append(element("h2", service.service_id || `Legacy listener ${service.port}`),
      healthBadge(presentation.observation));
    if (presentation.evidenceReason) card.append(element("p", presentation.evidenceReason, "nx-muted"));
    const control = presentation.control;
    const event = service.last_observation;
    const elapsed = event && Number.isFinite(event.observed_at) ? (Date.now() / 1000 - event.observed_at) : null;
    card.append(element("p", event
      ? `Last sample: ${observationTime(event.observed_at)}${elapsed !== null && elapsed >= 0 ? ` · ${Math.floor(elapsed)} seconds ago` : " · age unknown"}${presentation.availability === "unknown" ? " · historical or stale; not current availability" : " · fresh bound request only"}`
      : collected
        ? "Last sample: none — availability unknown"
        : "Last sample unavailable — availability unknown", "nx-muted"));
    const technical = disclosure("Observation and runtime details", "evidence");
    if (control) appendControlState(technical, control);
    const storage = {durable: "Private retained history", unavailable: "History storage unavailable · retained file was not reset",
      memory_only: "Process-local history only"}[service.history_storage] || "History storage not reported";
    technical.append(element("p", `${storage}${service.retention_seconds ? " · seven-day eligibility, bounded samples" : ""}`, "nx-muted"));
    if (service.history_storage === "unavailable") card.append(element("p", storage, "nx-note nx-note-warn"));
    const history = Array.isArray(service.history) ? service.history : [];
    if (!history.length) card.append(element("p", "History unavailable — no observed interval", "nx-history-empty"));
    else {
      card.append(element("h3", "Recent request observations · not uptime"));
      const list = element("ol", undefined, "nx-tight");
      list.setAttribute("aria-label", "Recent request observations");
      for (const item of history.slice(-3)) list.append(element("li", statusSampleText(item, service)));
      card.append(list, element("p", `Showing ${Math.min(history.length, 3)} of ${history.length} retained samples${service.history_truncated ? " · earlier samples discarded" : ""}. Gaps are unknown, not healthy intervals.`, "nx-muted"));
      const full = disclosure(`Full retained observations (${history.length})`, "history");
      const fullList = element("ol", undefined, "nx-tight");
      for (const item of history) fullList.append(element("li", statusSampleText(item, service, true)));
      full.append(fullList);
      card.append(full);
    }
    const incidents = Array.isArray(service.incidents) ? service.incidents : [];
    if (incidents.length) {
      card.append(element("h3", "Request incidents · not confirmed VPN outages"));
      const list = element("ul", undefined, "nx-tight");
      for (const item of incidents.slice(-8)) {
        const incidentState = item.state === "open" && availabilityState(service) === "unknown" ? "coverage_lost" : item.state;
        const state = {open: "Open at last observation", resolved: "Resolved by a completed request", coverage_lost: "Coverage lost · recovery unknown"}[incidentState] || "State unknown";
        list.append(element("li", `${observationTime(item.started_at)} · ${state}${item.resolved_at ? ` · ${observationTime(item.resolved_at)}` : ""}${item.before_restart ? " · before restart" : ""}${service.current_generation && item.generation !== service.current_generation ? " · prior configuration/route generation" : ""}`));
      }
      card.append(list);
      if (service.incidents_truncated || incidents.length > 8) card.append(element("p",
        "Only recent incidents shown; earlier incidents are outside this view.", "nx-muted"));
    }
    if (service.gaps?.length) {
      const details = disclosure(`Recorded coverage gaps (${service.gaps.length}${service.gaps_truncated ? " · older gaps discarded" : ""})`, "gaps");
      const list = element("ul", undefined, "nx-tight");
      for (const gap of service.gaps) list.append(element("li",
        `${observationTime(gap.observed_at)} · ${{restart: "Restart · no continuity or recovery inferred",
          configuration_generation_changed: "Configuration/route generation changed",
          observation_gap: "Observation gap · recovery unknown",
          history_restore: "History restored · no continuity or availability inferred"}[gap.reason] || "Coverage unknown"}`));
      details.append(list);
      card.append(details);
    }
    if (collected && service.reason) technical.append(element("p", service.reason, "nx-muted"));
    technical.append(element("p", "Saved intent is not evidence of availability, an outage, or an intentionally stopped service.", "nx-muted"));
    const actions = element("div", undefined, "nx-row");
    if (presentation.service.service_id) {
      const controls = button("Review service controls", () => statusServiceControls(presentation.service.service_id));
      controls.dataset.statusControls = presentation.service.service_id;
      controls.dataset.statusKey = statusKey("controls");
      actions.append(controls);
    }
    const recovery = button("History & recovery", () => openHistoryTask("overview", presentation.service.service_id));
    recovery.dataset.statusKey = statusKey("recovery");
    actions.append(recovery);
    card.append(actions, technical);
    $("status-services").append(card);
  }
  $("history-summary").textContent = collected
    ? snapshot.unavailable || configurationConflict
      // Failed or unavailable evidence: coverage is unknown, never claimed
      // "not collected" over evidence that failed to bind.
      ? "History coverage is unknown because saved settings could not be confirmed. Refresh evidence to retry."
      : services.some((service) => service.history?.length)
        ? "Bounded retained request samples only. Restart, stale evidence and configuration changes leave unknown gaps; no uptime percentage is inferred."
        : "History and incident coverage: not collected. Empty records do not establish an incident-free or available service."
    : "Status projection unavailable. No runtime history or incident observations can be shown.";
  if (focusKey) {
    const restored = [...root.querySelectorAll("button, summary")].find((node) => node.dataset.statusKey === focusKey);
    if (restored && !restored.disabled) restored.focus({preventScroll: true});
    else $("refresh").focus({preventScroll: true});
  }
  if (mode === "status") scrollTo(position.x, position.y);
}
async function refresh() {
  invalidateControl();
  const statusRequestedAt = performance.now();
  const [inventory, configuration, status, control, accounts] = await Promise.all([
    api("/api/inventory").catch((error) => {
      if (error.status === 401) throw error;
      return {endpoints, unavailable: true};
    }), api("/api/configuration").catch((error) => {
      if (error.status === 401) throw error;
      return {revision: null, services: [], unavailable: true};
    }),
    api("/api/status").catch((error) => {
      if (error.status === 401) throw error;
      return null;
    }),
    api("/api/service-control").catch((error) => {
      if (error.status === 401) throw error;
      return null;
    }),
    api("/api/accounts").catch((error) => {
      if (error.status === 401) throw error;
      return null;
    })
  ]);
  endpoints = inventory.endpoints;
  accountProjection = accounts;
  accountInventoryFresh = !inventory.unavailable;
  renderAccounts();
  snapshot = configuration;
  statusProjection = status;
  statusReceivedAt = statusRequestedAt; // Include transport and other projection latency.
  scheduleDiagnosticsExpiry();
  controlProjection = control;
  controlFresh = Boolean(control);
  configurationConflict = Boolean(control && control.configuration_revision !== configuration.revision);
  $("add-service").dataset.blocked = String(Boolean(configuration.unavailable || configurationConflict));
  $("add-service").disabled = busy || $("add-service").dataset.blocked === "true";
  $("library-summary").textContent = `${endpoints.length} existing profile${endpoints.length === 1 ? "" : "s"} inspected · ${endpoints.filter((item) => item.status !== "static_valid").length} blocked or missing · ${endpoints.filter((item) => item.credential_requirement === "managed_account" && item.account_state === "required").length} account setup required · all connectivity unverified`;
  if (inventory.unavailable) $("library-summary").textContent = "Inventory refresh unavailable. Previous profile evidence may be stale; no new qualification is established. Retained runtime cleanup remains separate.";
  if (draft) {
    // Stale is confirmed only by a readable configuration comparison; a failed
    // read never presents a confirmed revision change (keeps any prior
    // confirmation intact and never sets one from an unreadable snapshot).
    if (latestConfigurationReadable()) draft.stale = draft.revision !== snapshot.revision;
    if (draft.saveUncertain && latestConfigurationReadable()) draft.reconcileReadRequired = false;
    if (latestConfigurationReadable() && draft.service) {
      const latest = snapshot.services.find((row) => row.service_id === draft.service.service_id);
      if (!latest || latest.incarnation !== draft.base.incarnation
        || latest.desired_revision < (draft.observedDesiredRevision || draft.base.desired_revision)) draft.targetLost = true;
      if (latest) draft.observedDesiredRevision = Math.max(draft.observedDesiredRevision || 0, latest.desired_revision);
    }
    if (draft.comparison && (draft.comparison.revision !== snapshot.revision || !latestConfigurationReadable())) {
      draft.comparison = null;
      $("conflict-fields").replaceChildren();
    }
    renderEndpoints(); // Refresh evidence, never replace draft membership.
  }
  renderServices();
  renderStatus();
  if (importRefreshPending && !inventory.unavailable) {
    showImportResult("Inventory refreshed. Imported profiles remain unselected unless you chose them. Connectivity is unverified.");
    importRefreshPending = false;
  }
  // Availability is the declared shape of each projection, not mere object
  // presence: status/control must carry their services array and accounts must
  // declare its metadata. A 401 still throws through the api() session path.
  return {inventoryAvailable: !inventory.unavailable, configurationAvailable: latestConfigurationReadable(),
    statusAvailable: Boolean(status && Array.isArray(status.services)),
    controlAvailable: Boolean(control && Array.isArray(control.services)),
    accountsAvailable: Boolean(accounts && typeof accounts.state === "string" && Array.isArray(accounts.accounts))};
}
async function openWorkspace() {
  $("login").hidden = true;
  for (const id of ["workspace", "mode-nav", "advanced-toggle", "settings-open", "workspace-nav", "nav-menu-toggle"]) $(id).hidden = false;
  // The public status link targets the real login-free /status route (server
  // content negotiation returns HTML for browser navigation). It is assigned
  // here, not in markup, because the static asset contract only allows #… or
  // packaged asset paths in index.html hrefs.
  $("nav-public-status").href = "/status";
  $("advanced").checked = advancedPreference();
  showAdvanced();
  showMode(mode);
  await refresh();
}
function setBusy(value, kind) {
  if (value && draft) draft.pendingSelectionFocus = endpointFocusKey();
  busy = value;
  $("revoke-sessions").disabled = value;
  $("remember-device").disabled = value;
  $("initialise-cancel").disabled = value;
  for (const id of ["settings-open", "settings-import", "settings-accounts", "settings-sessions", "settings-providers"]) $(id).disabled = value;
  renderProviderSetup();
  for (const id of ["save", "add-service", "cancel-edit", "editor-back", "resume-edit", "editor-library", "library-open", "library-close", "library-import", "library-accounts", "library-overview", "library-review", "inventory-capture", "inventory-review-run", "inventory-baseline-replace", "inventory-replace-confirm-yes", "inventory-replace-confirm-no", "import-account-action", "refresh", "logout", "sign-in", "editor-import", "import-submit", "return-to-selection", "history-export", "history-preview", "history-repair-open", "history-archives-open", "history-task-back", "history-close", "history-capacity-action", "history-return-repair", "archive-list", "archive-preview"]) $(id).disabled = value || $(id).dataset.blocked === "true";
  $("archive-fields").disabled = value;
  for (const button of $("archive-items").querySelectorAll("button")) button.disabled = value;
  $("history-fields").disabled = value;
  $("service-form").setAttribute("aria-busy", String(value));
  $("workspace").setAttribute("aria-busy", String(value));
  for (const fieldset of $("service-form").querySelectorAll("fieldset")) fieldset.disabled = value || Boolean(snapshot?.unavailable || configurationConflict);
  $("import-fields").disabled = value;
  $("account-fields").disabled = value || !accountEditable();
  $("account-form").setAttribute("aria-busy", String(value));
  updateAccountSave();
  $("import-form").setAttribute("aria-busy", String(value));
  updateBatchControls();
  $("import-submit").textContent = value && kind === "import" ? "Working…" : "Inspect and import profile";
  for (const node of $("status-services").querySelectorAll("button")) node.disabled = value;
  for (const node of $("editor").querySelectorAll("#endpoints button, #selection-problems button")) node.disabled = value || node.dataset.blocked === "true";
  for (const id of ["services", "object-rail", "control-service-body"]) {
    for (const node of $(id).querySelectorAll("button")) node.disabled = value || node.dataset.blocked === "true";
  }
  $("control-service-clear").disabled = value || $("control-service-clear").dataset.blocked === "true";
  for (const id of ["nav-control", "nav-services", "nav-providers", "nav-activity", "nav-settings"]) $(id).disabled = value;
  $("save").textContent = value && kind === "save" ? "Saving…" : "Save configuration";
  updateReview();
  renderLibraryTask();
  if (!value && draft?.pendingSelectionFocus) {
    const key = draft.pendingSelectionFocus;
    delete draft.pendingSelectionFocus;
    if (document.activeElement === document.body || endpointFocusKey()) restoreEndpointFocus(key);
  }
}
$("control-tab").addEventListener("click", (event) => { event.preventDefault(); showMode("control", true); });
$("status-tab").addEventListener("click", (event) => { event.preventDefault(); showMode("status", true); });
// V10 production navigation: presentation state only. The rail reuses the
// existing view functions (showMode, openProviders, openSettings) and never
// becomes a second configuration owner: no draft, session, CAS or selection
// machinery is touched here. Nav interactions issue no unintended HTTP
// MUTATION of their own; the only requests they can cause are the reused
// views' existing GET evidence loads (openProviders -> loadProviderSetup)
// and the providers view's existing single cancellation compensation on
// leave — both pre-existing semantics, never a new mutation and never
// retried.
let workspaceNavOpen = false;
// Visible origin of the settings dialog for the close-focus contract: a
// dialog opened from the rail must restore focus to a control that is still
// visible, never into the hidden rail. Set only by the nav Settings trigger.
let settingsNavOrigin = null;
function resetWorkspaceNav() {
  workspaceNavOpen = false;
  $("workspace-nav").classList.remove("open");
  $("nav-menu-toggle").setAttribute("aria-expanded", "false");
}
function renderWorkspaceNav() {
  // Active state mirrors the presentation destination, not the selection:
  // Control is the overview destination; Services is the collection/scoped
  // destination and is current even without a selection. Providers and
  // Activity keep their existing view state. The Settings item is a dialog
  // trigger, never a page, so it never carries aria-current.
  const current = {
    "nav-control": mode === "control" && controlView === "overview" && navDestination === "control",
    "nav-services": mode === "control" && controlView === "overview" && navDestination === "services",
    "nav-providers": mode === "control" && controlView === "providers",
    "nav-activity": mode === "status",
  };
  for (const [id, active] of Object.entries(current)) {
    if (active) $(id).setAttribute("aria-current", "page");
    else $(id).removeAttribute("aria-current");
  }
}
$("nav-menu-toggle").addEventListener("click", () => {
  if (!session) return;
  if (workspaceNavOpen) { resetWorkspaceNav(); return; }
  workspaceNavOpen = true;
  $("workspace-nav").classList.add("open");
  $("nav-menu-toggle").setAttribute("aria-expanded", "true");
  $("nav-control").focus();
});
$("nav-menu-close").addEventListener("click", () => {
  // Closing the disclosure is not a page change: it stays available while
  // busy so an operator can always dismiss the narrow-viewport rail.
  resetWorkspaceNav();
  $("nav-menu-toggle").focus();
});
// Escape from the quick-switch disclosure closes it and leaves focus on the
// summary control; propagation stops here so the window-level Escape path
// (the narrow-viewport nav disclosure) never also fires. A closed disclosure
// is a no-op: focus is never moved into or out of it.
$("workspace-shortcuts").addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  if (!$("workspace-shortcuts").open) return;
  event.preventDefault();
  event.stopPropagation();
  $("workspace-shortcuts").open = false;
  $("shortcuts-toggle").focus();
});
window.addEventListener("keydown", (event) => {
  // Escape closes the narrow-viewport disclosure and returns focus to the
  // Menu button. On narrow viewports the closed rail is display:none (CSS),
  // so nothing inside it is reachable by tab while closed.
  if (event.key === "Escape" && workspaceNavOpen && session) {
    resetWorkspaceNav();
    $("nav-menu-toggle").focus();
  }
});
$("nav-control").addEventListener("click", () => {
  // Page-change guards: a busy operation owns the view; the rail must not
  // navigate underneath it.
  if (busy || !session) return;
  resetWorkspaceNav();
  navDestination = "control";
  showMode("control", true); // same semantics as the existing #control-tab
});
$("nav-services").addEventListener("click", () => {
  if (busy || !session) return;
  resetWorkspaceNav();
  navDestination = "services";
  showMode("control", true);
  // Saved/runtime collection, or the existing selected-service context when
  // a selection is active. Selection keys and the draft are untouched, and
  // nothing is auto-selected when the selection stopped being available.
  const collection = $("services-collection");
  const scoped = $("control-service");
  if (!scoped.hidden) $("control-service-title").focus();
  else if (collection && !collection.hidden) $("services-collection-title").focus();
  else $("control-title").focus(); // defensive: selection stale outside overview
});
$("nav-providers").addEventListener("click", () => {
  if (busy || !session) return;
  resetWorkspaceNav();
  openProviders(); // retains its own cancellation compensation and secret erasure
});
$("nav-activity").addEventListener("click", () => {
  if (busy || !session) return;
  resetWorkspaceNav();
  showMode("status", true); // same semantics as the existing #status-tab
});
$("nav-settings").addEventListener("click", () => {
  if (busy || !session) return;
  // Record the visible origin before closing the disclosure: on a narrow
  // viewport the rail is a Menu disclosure (the rail item is hidden once
  // closed), on a wide viewport the rail item itself is visible.
  settingsNavOrigin = workspaceNavOpen ? $("nav-menu-toggle") : $("nav-settings");
  resetWorkspaceNav();
  openSettings(); // existing settings dialog; no new page, no new owner
});
function historyResult(text, error = false) {
  $("history-capacity-action").hidden = true;
  $("history-result").textContent = text;
  $("history-result").hidden = false;
  $("history-result").classList.toggle("nx-note-error", error);
}
$("history-repair-open").addEventListener("click", () => openHistoryTask("repair"));
$("history-archives-open").addEventListener("click", () => openHistoryTask("archives"));
$("history-capacity-action").addEventListener("click", () => openHistoryTask("archives"));
$("history-return-repair").addEventListener("click", () => openHistoryTask("repair"));
$("history-task-back").addEventListener("click", () => {
  if (busy) return;
  const origin = historyTask === "repair" ? "history-repair-open" : "history-archives-open";
  openHistoryTask();
  $(origin).focus();
});
$("history-close").addEventListener("click", () => {
  if (busy) return;
  historyTask = "overview";
  historyReturnToRepair = false;
  renderHistoryTask();
  $("history-tools").open = false;
  const origin = [...$("status-services").querySelectorAll("button")].find((node) =>
    node.dataset.statusKey === historyReturnFocus && !node.disabled);
  (origin || $("status-title")).focus();
  historyContext = null;
  historyReturnFocus = null;
});
function historyError(error) {
  return ({
    history_backup_unavailable: "No verified history backup is available. Existing stored evidence was not reset.",
    history_backup_rejected: "Backup is invalid, expired by clock policy, or belongs to another installation. No repair was applied.",
    history_preview_changed: "History or configuration changed. Validate a new preview; no automatic retry.",
    history_preview_expired: "Review expired. Validate the backup again; no automatic retry.",
    history_preview_required: "A current signed-in preview is required. No repair was confirmed.",
    history_installation_changed: "Installation identity or key changed. Repair is held; reopen protected management with matching state before reviewing again.",
    history_evidence_capacity_reached: "Private recovery archive capacity is full. No evidence was deleted; repair is held.",
    history_evidence_requires_manual_custody: "Unexpected pending evidence requires qualified recovery. Nothing was automatically removed."
  })[error.message] || "Repair outcome is not confirmed. Refresh evidence before reviewing again; do not automatically repeat a confirmation.";
}
function clearArchiveReview() {
  archiveExport = null; archivePreview = null;
  if ($("archive-dialog").open) $("archive-dialog").close();
  $("archive-form").reset(); $("archive-form").hidden = true;
  $("archive-items").replaceChildren(); $("archive-review").replaceChildren();
  $("archive-selected").textContent = "";
  $("archive-result").textContent = ""; $("archive-result").hidden = true;
}
function archiveResult(text, error = false) {
  $("archive-result").textContent = text; $("archive-result").hidden = false;
  $("archive-result").classList.toggle("nx-note-error", error);
}
function archiveError(error) {
  return ({
    archive_id_rejected: "Archive identity is not supported. No removal was requested.",
    archive_custody_held: "Unknown, unsafe or unreadable archive evidence is held. Nothing was automatically removed; qualified custody is required.",
    archive_changed: "Archive evidence changed. Review the archive list and download again; no automatic retry.",
    archive_review_required: "A current signed-in export and review are required. Start again from the archive list.",
    archive_review_expired: "Archive review expired. Download and review again; no automatic retry.",
    archive_saved_copy_acknowledgement_required: "Confirm that you saved the encrypted download before reviewing removal.",
    history_installation_changed: "Installation identity or key changed. Archive custody is held."
  })[error.message] || "Archive removal outcome is not confirmed. Review the archive list; do not automatically repeat confirmation.";
}
function downloadJson(value, filename) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(value)], {type: "application/json"}));
  const link = element("a"); link.href = url; link.download = filename;
  document.body.append(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function loadArchives() {
  archiveExport = null; archivePreview = null;
  $("history-result").hidden = true;
  $("archive-form").reset(); $("archive-form").hidden = true;
  const value = await api("/api/history/archives/list", "POST", {});
  $("archive-items").replaceChildren();
  for (const row of value.archives) {
    const panel = element("div", null, "nx-stack");
    panel.append(element("p", `${observationTime(row.saved_at)} · ${row.bytes} encrypted bytes`, "nx-muted"));
    panel.append(element("p", `Archive: ${row.archive_id}`, "nx-muted"));
    const button = element("button", "Download encrypted evidence", "nx-btn");
    button.type = "button"; button.dataset.archiveId = row.archive_id;
    button.addEventListener("click", () => exportArchive(row.archive_id));
    panel.append(button); $("archive-items").append(panel);
  }
  archiveResult(`${value.archives.length} of ${value.capacity} local archive slots used. Nothing is automatically deleted.`);
}
$("archive-list").addEventListener("click", async () => {
  if (busy) return; setBusy(true);
  try { await loadArchives(); }
  catch (error) { clearArchiveReview(); archiveResult(archiveError(error), true); }
  finally { setBusy(false); }
});
async function exportArchive(id) {
  if (busy) return; setBusy(true);
  archiveExport = null; archivePreview = null;
  $("archive-form").reset(); $("archive-form").hidden = true;
  try {
    const value = await api("/api/history/archives/export", "POST", {archive_id: id});
    downloadJson(value.download, `nexus-evidence-${id}.nxevidence`);
    archiveExport = value.export_token;
    $("archive-selected").textContent = `Downloaded archive ${id}. Save and retain the file before continuing. Export review expires after five minutes.`;
    $("archive-form").hidden = false;
    archiveResult("Encrypted evidence download requested. No local archive has been removed.");
  } catch (error) { archiveResult(archiveError(error), true); }
  finally { setBusy(false); }
}
$("archive-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy || !archiveExport || !$("archive-saved").checked) return;
  setBusy(true); $("archive-result").hidden = true;
  const token = archiveExport; archiveExport = null;
  try {
    const value = await api("/api/history/archives/preview", "POST",
      {export_token: token, saved_copy_confirmed: true});
    archivePreview = value.preview_token;
    const digest = element("details");
    digest.append(element("summary", "Exact evidence digest"),
      element("p", `SHA-256: ${value.sha256}`, "nx-muted"));
    $("archive-review").replaceChildren(
      element("p", `Archive: ${value.archive_id}`, "nx-muted"),
      element("p", `${value.bytes} encrypted bytes · preserved ${observationTime(value.saved_at)}`),
      digest);
    $("archive-confirm").disabled = false;
    $("archive-dialog").showModal(); $("archive-cancel").focus();
  } catch (error) { archiveResult(archiveError(error), true); setBusy(false); }
});
async function cancelArchive() {
  archivePreview = null; archiveExport = null; $("archive-dialog").close();
  $("archive-form").reset(); $("archive-form").hidden = true;
  try { await api("/api/history/cancel", "POST", {}); } catch (_) { /* Never replay. */ }
  setBusy(false); $("archive-list").focus();
  archiveResult("Removal cancelled. Local archive kept.");
}
$("archive-cancel").addEventListener("click", cancelArchive);
$("archive-dialog").addEventListener("cancel", event => { event.preventDefault(); cancelArchive(); });
$("archive-confirm").addEventListener("click", async () => {
  if (!archivePreview || $("archive-confirm").disabled) return;
  const token = archivePreview; archivePreview = null;
  $("archive-confirm").disabled = true; $("archive-dialog").close();
  $("archive-form").reset(); $("archive-form").hidden = true;
  try {
    await api("/api/history/archives/confirm", "POST", {preview_token: token});
    await loadArchives();
    archiveResult("Selected local archive removed. Keep your encrypted download. History and VPN runtime were not changed.");
  } catch (error) { archiveResult(archiveError(error), true); }
  finally { setBusy(false); $("archive-list").focus(); }
});
$("history-export").addEventListener("click", async () => {
  if (busy) return;
  $("history-result").hidden = true;
  setBusy(true);
  let url;
  try {
    const value = await api("/api/history/backup", "POST", {});
    url = URL.createObjectURL(new Blob([JSON.stringify(value)], {type: "application/json"}));
    const link = element("a");
    link.href = url; link.download = "nexus-history.nxbak";
    document.body.append(link); link.click(); link.remove();
    historyResult("Encrypted backup download requested. Keep it with this installation's identity/key backup; this is diagnostic metadata only.");
  } catch (error) { historyResult(historyError(error), true); }
  finally { if (url) setTimeout(() => URL.revokeObjectURL(url), 1000); setBusy(false); }
});
$("history-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy) return;
  $("history-result").hidden = true;
  setBusy(true);
  historyPreview = null;
  try {
    const file = $("history-file").files[0];
    if (!file || file.size > 6 * 1024 * 1024) throw new Error("history_backup_rejected");
    let backup;
    try { backup = JSON.parse(await file.text()); } catch (_) { throw new Error("history_backup_rejected"); }
    const value = await api("/api/history/preview", "POST", {backup});
    historyPreview = value.preview_token;
    $("history-review").replaceChildren(
      element("p", `${value.services} service${value.services === 1 ? "" : "s"} · ${value.samples} retained sample${value.samples === 1 ? "" : "s"} · ${value.incidents} incident${value.incidents === 1 ? "" : "s"}`),
      element("p", `Backup saved: ${observationTime(value.backup_saved_at)} · ${value.expired_samples} expired samples excluded`),
      element("p", `${value.preserved_files} existing files will be preserved · ${value.archive_slots_left} recovery archive slots available`),
      element("p", `Service identities: ${(value.service_names || []).join(", ") || "none retained"}`, "nx-muted"));
    $("history-confirm").disabled = false;
    $("history-dialog").showModal();
    $("history-cancel").focus();
  } catch (error) {
    historyResult(historyError(error), true);
    $("history-capacity-action").hidden = error.message !== "history_evidence_capacity_reached";
    setBusy(false);
  }
});
async function cancelHistory() {
  historyPreview = null;
  $("history-dialog").close();
  try { await api("/api/history/cancel", "POST", {}); }
  catch (_) { /* Local capability discarded; server preview still expires/binds session. */ }
  setBusy(false);
  $("history-preview").focus();
  historyResult("Repair cancelled. No replacement was requested.");
}
$("history-cancel").addEventListener("click", cancelHistory);
$("history-dialog").addEventListener("cancel", (event) => { event.preventDefault(); cancelHistory(); });
$("history-confirm").addEventListener("click", async () => {
  if (!historyPreview || $("history-confirm").disabled) return;
  const token = historyPreview;
  historyPreview = null;
  $("history-confirm").disabled = true;
  try {
    await api("/api/history/confirm", "POST", {preview_token: token});
    $("history-dialog").close();
    $("history-form").reset();
    await refresh();
    historyResult("History restored as historical only; displaced evidence preserved privately. No runtime action was sent.");
  } catch (error) {
    $("history-dialog").close();
    historyResult(historyError(error), true);
  } finally { setBusy(false); $("history-preview").focus(); }
});
$("advanced").addEventListener("change", () => {
  try { localStorage.setItem("nexus.management.advanced", String($("advanced").checked)); } catch (_) {}
  showAdvanced();
});
$("add-service").addEventListener("click", () => { if (!busy && snapshot) openEditor(); });
$("control-service-clear").addEventListener("click", () => selectWorkspaceObject(null));
$("cancel-edit").addEventListener("click", () => closeEditor());
$("editor-review-open").addEventListener("click", () => {
  $("editor-review").focus();
  $("editor-review").scrollIntoView({block: "start"});
});
// V10 editor section navigation: presentation-only focus/scroll targets.
// Zero HTTP, no draft/selection/recovery writes. aria-current="location"
// here is the only writer; the rail keeps its own aria-current="page".
for (const id of ["editor-section-endpoints", "editor-section-settings", "editor-section-review"]) {
  $(id).addEventListener("click", () => {
    const target = $($(id).dataset.editorSectionTarget);
    for (const sibling of ["editor-section-endpoints", "editor-section-settings", "editor-section-review"]) {
      if (sibling === id) $(sibling).setAttribute("aria-current", "location");
      else $(sibling).removeAttribute("aria-current");
    }
    if (target) {
      target.focus();
      target.scrollIntoView({block: "start"});
    }
  });
}
$("endpoint-search").addEventListener("input", renderEndpoints);
// Batch state is confined to the existing Import task. No inventory-based
// reconciliation, automatic retries, or second service/account writer.
const BATCH_MIB = 1024 * 1024;
const MAX_BATCH_RESULT_ROWS = 512;
const BATCH_CAPACITY_NOTICE = "Result history limit: 512 rows per authorized app lifetime. This batch cannot fit. Existing results and fences retained; no files read or request sent.";
const BATCH_REASONS = new Set([
  "invalid_region", "invalid_filename", "content_must_be_bytes", "profile_too_large",
  "invalid_expected_sha256", "profile_exists", "replacement_target_missing",
  "profile_revision_conflict", "unsafe_destination", "linked_library_path",
  "unsafe_library_directory", "library_directory_must_be_private", "case_alias_collision",
  "inputs_changed_during_import", "profile_write_failed", "profile_missing", "profile_unreadable",
  "path_outside_library", "path_escape", "linked_path", "not_regular_file", "file_too_large",
  "file_changed_during_read", "unsafe_dependency_path", "dependency_missing",
  "dependency_unreadable", "dependency_empty", "unsupported_encoding",
  "unsupported_control_character", "empty_inline_block", "unsupported_inline_syntax",
  "unsupported_directive_encoding", "unsupported_escape_syntax", "unsupported_quoting",
  "unsafe_directive", "credential_prerequisite_unverified", "duplicate_credential_directive",
  "unsupported_dependency_syntax", "unsupported_arguments", "unsupported_device",
  "unsupported_protocol", "unsupported_remote", "unsupported_directive",
  "unterminated_inline_block", "required_client_directive_missing", "certificate_key_pair_incomplete"
]);
function batchKeys(value, required, optional = []) {
  return Boolean(value && typeof value === "object" && !Array.isArray(value)
    && required.every((key) => Object.hasOwn(value, key))
    && Object.keys(value).every((key) => [...required, ...optional].includes(key)));
}
function batchPrewrite(status, value) {
  const codes = {
    400: ["invalid_batch_fields", "invalid_batch_count", "invalid_upload_fields",
      "invalid_base64", "content_encoding_not_supported", "invalid_request_body"],
    413: ["profile_too_large", "batch_too_large"], 415: ["invalid_request_body"]
  };
  return Boolean(batchKeys(value, ["outcome", "reasons", "results", "live_verification", "runtime_applied"])
    && value.outcome === "rejected" && value.runtime_applied === false
    && value.live_verification === "not_run" && Array.isArray(value.results) && !value.results.length
    && Array.isArray(value.reasons) && value.reasons.length === 1
    && codes[status]?.includes(value.reasons[0]));
}
function batchLedger(value, inputs) {
  if (!batchKeys(value, ["outcome", "reasons", "results", "live_verification", "runtime_applied"])
      || value.runtime_applied !== false || value.live_verification !== "not_run"
      || !Array.isArray(value.results) || value.results.length !== inputs.length
      || !Array.isArray(value.reasons)) return false;
  let fenced = false;
  for (let index = 0; index < inputs.length; index += 1) {
    const row = value.results[index], input = inputs[index];
    if (!batchKeys(row, ["index", "outcome", "reasons", "profile"])
        || row.index !== index || !Array.isArray(row.reasons)) return false;
    if (fenced) {
      if (row.outcome !== "not_attempted" || row.profile !== null
          || JSON.stringify(row.reasons) !== '["prior_import_unconfirmed"]') return false;
      continue;
    }
    if (row.outcome === "unconfirmed") {
      if (row.profile !== null || row.reasons.length !== 1
          || !["profile_write_failed", "profile_import_unconfirmed"].includes(row.reasons[0])) return false;
      fenced = true;
      continue;
    }
    if (row.outcome === "accepted") {
      if (row.reasons.length || !row.profile || row.profile.status !== "static_valid") return false;
    } else if (row.outcome === "duplicate_existing") {
      if (row.profile !== null || JSON.stringify(row.reasons) !== '["profile_exists"]') return false;
    } else if (["blocked", "unsupported"].includes(row.outcome)) {
      if (row.reasons.length !== 1 || !BATCH_REASONS.has(row.reasons[0])
          || row.reasons[0] === "profile_write_failed"
          || (row.outcome === "unsupported" && !row.reasons[0].startsWith("unsupported_"))) return false;
    } else return false;
    if (row.profile !== null) {
      const profile = row.profile;
      if (!batchKeys(profile, ["endpoint_id", "region", "status", "connectivity"], ["credential_requirement"])
          || profile.region !== input.region || profile.endpoint_id !== `${input.region}:${input.filename.slice(0, -5)}`
          || !input.filename.endsWith(".ovpn") || profile.connectivity !== "unverified"
          || !["static_valid", "blocked", "missing"].includes(profile.status)
          || (Object.hasOwn(profile, "credential_requirement")
            && (profile.credential_requirement !== "managed_account" || !input.managed))) return false;
    }
  }
  return value.outcome === (fenced ? "unconfirmed" : "completed")
    && JSON.stringify(value.reasons) === (fenced ? '["import_unconfirmed"]' : "[]");
}
function batchActive() {
  return Boolean(session && batchMode && mode === "control" && controlView === "library" && libraryTask === "import");
}
function batchLimit(files) {
  if (!files.length) return "No files chosen.";
  if (files.length > 32) return "Choose at most 32 files.";
  if (files.some((row) => !row.file || row.file.size > BATCH_MIB)) return "Each file must be at most 1 MiB.";
  if (files.reduce((total, row) => total + row.file.size, 0) > 2 * BATCH_MIB) return "The selected files exceed 2 MiB total.";
  return "";
}
function retainedImportTargetFenced(region, filename) {
  // Canonical names are ASCII; compare its rejected case aliases without
  // changing the reviewed labels or using inventory as publication evidence.
  const fold = (value) => value.replace(/[A-Z]/g, (letter) => letter.toLowerCase());
  return batchAttempts.some((attempt) => attempt.rows.some((row) =>
    ["accepted", "unconfirmed"].includes(row.outcome)
    && fold(row.region) === fold(region) && fold(row.filename) === fold(filename)));
}
function batchResultCount() {
  return batchAttempts.reduce((total, attempt) => total + attempt.rows.length, 0);
}
function batchHasCapacity(count) {
  return count >= 1 && count <= 32 && batchResultCount() + count <= MAX_BATCH_RESULT_ROWS;
}
function updateBatchControls() {
  const capacityBlocked = batchResultCount() >= MAX_BATCH_RESULT_ROWS
    || (batchFiles.length > 0 && !batchHasCapacity(batchFiles.length));
  const fenced = batchFiles.some((file) => retainedImportTargetFenced(file.region, file.filename));
  $("batch-blocker").textContent = capacityBlocked ? BATCH_CAPACITY_NOTICE : fenced
    ? "Previously accepted or unconfirmed targets are fenced. Do not resend them."
    : batchFiles.some((row) => !row.region.trim()) ? "Enter a location for every reviewed file." : "";
  $("import-fields").disabled = busy || batchMode;
  $("batch-fields").disabled = busy;
  for (const id of ["import-single-mode", "import-batch-mode", "batch-refresh"]) $(id).disabled = busy;
  $("batch-submit").disabled = busy || capacityBlocked || fenced || !batchActive() || Boolean(batchLimit(batchFiles))
    || batchFiles.some((row) => !row.region.trim());
  $("batch-remaining").disabled = busy || !batchActive()
    || !batchAttempts.some((attempt) => attempt.rows.some((row) => row.retry && row.file));
  $("batch-results").querySelectorAll("button,input").forEach((node) => { node.disabled = busy; });
}
function disposeBatchInputs() {
  batchFiles = [];
  for (const attempt of batchAttempts) for (const row of attempt.rows) {
    row.file = null;
    row.retry = false;
  }
  batchMode = false;
  $("batch-files").value = "";
  $("batch-review").replaceChildren();
  $("batch-notice").textContent = "No files chosen.";
  $("batch-import").hidden = true;
  $("import-fields").hidden = false;
  $("import-single-mode").setAttribute("aria-pressed", "true");
  $("import-batch-mode").setAttribute("aria-pressed", "false");
  renderBatchResults();
}
function clearBatchImport() {
  // Full existing form reset is the authorization cleanup boundary. Ordinary
  // navigation disposes raw inputs only; safe feedback/fences remain in memory.
  disposeBatchInputs();
  batchAttempts = [];
  renderBatchResults();
}
function renderBatchReview() {
  $("batch-review").replaceChildren();
  batchFiles.forEach((row, index) => {
    const section = element("div", undefined, "nx-tight nx-batch-row");
    section.append(element("h4", `${index + 1} · ${row.filename}`),
      element("p", `${row.file.size} bytes · original filename retained`, "nx-muted"));
    const field = element("div", undefined, "nx-field");
    const label = element("label", `Location for file ${index + 1}`);
    const location = element("input", undefined, "nx-input");
    location.id = `batch-region-${index}`;
    location.maxLength = 80;
    location.autocomplete = "off";
    location.value = row.region;
    label.htmlFor = location.id;
    location.addEventListener("input", () => { row.region = location.value; updateBatchControls(); });
    field.append(label, location);
    const opt = element("label", undefined, "nx-check");
    const managed = element("input");
    managed.type = "checkbox";
    managed.id = `batch-managed-${index}`;
    managed.checked = row.managed;
    managed.addEventListener("change", () => { row.managed = managed.checked; });
    opt.append(managed, document.createTextNode(`Import file ${index + 1} for managed account setup (bare auth-user-pass only)`));
    section.append(field, opt);
    $("batch-review").append(section);
  });
  $("batch-notice").textContent = batchLimit(batchFiles)
    || `${batchFiles.length} files. Review every location and managed choice before importing once.`;
  updateBatchControls();
}
function renderBatchResults() {
  const root = $("batch-results");
  root.replaceChildren();
  $("batch-empty").hidden = Boolean(batchAttempts.length);
  batchAttempts.forEach((attempt, attemptIndex) => {
    const section = element("section", undefined, "nx-stack");
    section.append(element("h4", `Attempt ${attemptIndex + 1}`));
    attempt.rows.forEach((row, index) => {
      const item = element("div", undefined, "nx-tight nx-batch-row");
      item.dataset.outcome = row.outcome;
      item.append(element("p", `${index + 1} · ${row.region} / ${row.filename}`),
        element("strong", row.outcome.replaceAll("_", " ")));
      const detail = {
        accepted: "Imported — connection unverified. Retained; never included in remaining files.",
        duplicate_existing: "An existing target was not overwritten. This does not prove matching contents or which request created it.",
        blocked: "Not imported. Review the reason and fix the source or location explicitly.",
        unsupported: "Not imported. Outside the supported profile subset; companion files are not uploaded.",
        unconfirmed: "May have been written. Fenced: do not reimport. Inventory identity cannot prove content or causality.",
        not_attempted: "Not attempted after an unconfirmed row. A separate explicit reviewed intent is required.",
        rejected_prewrite: "Verified empty-ledger preflight rejection: no files imported by this request. Fix inputs before explicitly reviewing again."
      }[row.outcome];
      item.append(element("p", detail, "nx-muted"));
      if (row.reasons.length) item.append(element("p", `Reason: ${row.reasons.join(", ")}`, "nx-muted"));
      if (row.profile) item.append(element("p", `Canonical endpoint: ${row.profile.endpoint_id}`, "nx-muted"));
      if (row.file) {
        const label = element("label", undefined, "nx-check");
        const input = element("input");
        input.type = "checkbox";
        input.checked = Boolean(row.retry);
        input.dataset.remaining = `${attemptIndex}:${index}`;
        input.addEventListener("change", () => { row.retry = input.checked; updateBatchControls(); });
        label.append(input, document.createTextNode("Select this definite nonwrite / not-attempted file for a new reviewed intent"));
        item.append(label);
      } else if (!["accepted", "unconfirmed"].includes(row.outcome)) {
        item.append(element("p", "No raw file retained in this result. Reselect the file for a new explicit reviewed intent if needed. Accepted and unconfirmed targets remain fenced.", "nx-muted"));
      }
      if (row.outcome === "accepted" && row.profile?.credential_requirement === "managed_account") {
        const action = button(`Set up account for ${row.profile.endpoint_id}`,
          () => openAccountTask(row.profile.endpoint_id));
        action.dataset.batchAccount = row.profile.endpoint_id;
        item.append(action);
      }
      section.append(item);
    });
    root.append(section);
  });
  updateBatchControls();
}
$("import-form").addEventListener("reset", clearBatchImport);
$("import-batch-mode").addEventListener("click", () => {
  if (busy || !session) return;
  batchMode = true;
  $("import-file").value = "";
  $("import-fields").hidden = true;
  $("batch-import").hidden = false;
  $("import-single-mode").setAttribute("aria-pressed", "false");
  $("import-batch-mode").setAttribute("aria-pressed", "true");
  renderBatchReview();
  renderBatchResults();
  $("batch-files").focus();
});
$("import-single-mode").addEventListener("click", () => {
  if (busy) return;
  disposeBatchInputs();
  $("import-region").focus();
});
$("batch-files").addEventListener("change", () => {
  if (busy || !batchActive()) return;
  const files = [...$("batch-files").files];
  const rows = files.map((file) => ({file, filename: file.name, region: "", managed: false}));
  // Do not retain an unbounded over-limit selection in application state.
  const problem = batchLimit(rows);
  batchFiles = problem ? [] : rows;
  $("batch-files").value = "";
  renderBatchReview();
  if (problem) $("batch-notice").textContent = problem;
  else $("batch-region-0").focus();
});
$("batch-remaining").addEventListener("click", () => {
  if (busy || !batchActive()) return;
  batchFiles = [];
  for (const attempt of batchAttempts) for (const row of attempt.rows) {
    if (!row.retry || !row.file) continue;
    batchFiles.push({file: row.file, filename: row.filename, region: row.region, managed: row.managed});
    row.file = null; // Move, never duplicate a retryable source across attempts.
    row.retry = false;
  }
  renderBatchResults();
  renderBatchReview();
  if (batchFiles.length) $("batch-region-0").focus();
});
$("batch-refresh").addEventListener("click", async () => {
  if (busy || !batchActive()) return;
  setBusy(true);
  try {
    const result = await refresh();
    if (session) $("batch-notice").textContent = result.inventoryAvailable
      ? "Evidence refreshed. Results retained; no file reimported or selected. Identity alone cannot reconcile unconfirmed writes."
      : "Evidence refresh failed. Results retained; do not repeat accepted or unconfirmed imports.";
  } catch (_) {
    if (session) $("batch-notice").textContent = "Evidence refresh failed. Results retained; no automatic retry.";
  } finally { setBusy(false); }
});
$("batch-submit").addEventListener("click", async () => {
  if (busy || !batchActive() || $("batch-submit").disabled) return;
  if (batchFiles.some((row) => retainedImportTargetFenced(row.region, row.filename))) {
    $("batch-blocker").textContent = "Previously accepted or unconfirmed targets are fenced. Do not resend them.";
    return;
  }
  if (!batchHasCapacity(batchFiles.length)) {
    $("batch-blocker").textContent = BATCH_CAPACITY_NOTICE;
    return;
  }
  const reviewed = batchFiles.map((row) => ({...row}));
  setBusy(true);
  let sent = false;
  let recorded = false;
  try {
    const files = [];
    for (const row of reviewed) {
      const bytes = new Uint8Array(await row.file.arrayBuffer());
      let binary = "";
      for (let offset = 0; offset < bytes.length; offset += 8192)
        binary += String.fromCharCode(...bytes.subarray(offset, offset + 8192));
      const item = {region: row.region, filename: row.filename, content_base64: btoa(binary)};
      if (row.managed) item.credential_mode = "managed";
      files.push(item);
    }
    const body = JSON.stringify({files});
    if (new TextEncoder().encode(body).length > 3 * BATCH_MIB) {
      $("batch-notice").textContent = "Request exceeds 3 MiB. Shorten location labels or choose fewer files; nothing sent.";
      return;
    }
    sent = true;
    const sentBatchSession = session;
    const response = await fetch("/api/profiles/batch", {method: "POST",
      headers: {"Content-Type": "application/json", "X-Nexus-CSRF": csrf, "X-Nexus-Session": session}, body});
    // Same session binding as api(): a late 401 from an older session never
    // clears the newer session that replaced it.
    if (response.status === 401 && session === sentBatchSession) { signedOut(); return; }
    const value = JSON.parse(await response.text());
    const prewrite = batchPrewrite(response.status, value);
    const valid = response.status === 200 && batchLedger(value, reviewed);
    const rows = reviewed.map((input, index) => {
      const result = valid ? value.results[index] : {
        outcome: prewrite ? "rejected_prewrite" : "unconfirmed",
        reasons: prewrite ? value.reasons : ["profile_import_unconfirmed"], profile: null
      };
      return {...input, ...result, retry: false,
        file: ["accepted", "unconfirmed"].includes(result.outcome) ? null : input.file};
    });
    batchAttempts.push({rows});
    recorded = true;
    batchFiles = [];
    renderBatchReview();
    renderBatchResults();
    $("batch-notice").textContent = valid ? "Per-file results retained. No automatic retry or service selection."
      : prewrite ? "Verified prewrite rejection. Fix inputs and explicitly select remaining files to review a new intent."
        : "Response is unconfirmed. All possibly written files are fenced; no automatic retry.";
    $("batch-results-title").focus();
    if (valid && rows.some((row) => row.outcome === "accepted")) {
      try {
        const refreshed = await refresh();
        if (session && !refreshed.inventoryAvailable)
          $("batch-notice").textContent = "Results retained, but inventory refresh failed. Accepted files stay imported. Use Refresh evidence; never resubmit them.";
      } catch (_) {
        if (session) $("batch-notice").textContent = "Results retained, but evidence refresh failed. No automatic import retry.";
      }
    }
  } catch (_) {
    if (!session) return;
    if (sent && !recorded) {
      batchAttempts.push({rows: reviewed.map((row) => ({...row, file: null, retry: false,
        outcome: "unconfirmed", reasons: ["profile_import_unconfirmed"], profile: null}))});
      batchFiles = [];
      renderBatchReview();
      renderBatchResults();
      $("batch-notice").textContent = "Import response lost or unreadable. Files may have been written. All rows fenced; no automatic retry.";
      $("batch-results-title").focus();
    } else if (!sent) $("batch-notice").textContent = "Local file could not be read. Nothing sent; choose files again.";
    else $("batch-notice").textContent = "Recorded results retained; display refresh failed. No import retry.";
  } finally { setBusy(false); }
});
function showImportResult(text, error = false) {
  $("import-result").textContent = text;
  $("import-result").hidden = !text;
  $("import-result").classList.toggle("nx-note-error", error);
}
function importFailure(error) {
  if (error.status === 409) return "A profile with this location and filename already exists. Nothing was overwritten. Choose a different location label or rename your local file before importing again.";
  if (error.status === 413) return "Profile is too large. Choose one .ovpn file up to 1 MiB.";
  const reasons = {
    invalid_region: "Use a location label starting with a letter or digit, with simple letters, digits, spaces, dots, parentheses, underscores or hyphens. Do not end with a space or dot.",
    invalid_filename: "Use a simple filename ending in lowercase .ovpn. Archives and paths are not accepted.",
    unsafe_directive: "This profile contains a script or unsafe directive. Nexus did not retain it.",
    credential_prerequisite_unverified: "This profile needs separate credentials and remains blocked by import policy, even after account setup. Nexus did not retain it. For a bare auth-user-pass directive only, explicitly choose Import for managed account setup. Credential files and key passphrases remain unsupported.",
    dependency_missing: "This profile references a missing companion file. Single-file import cannot provide that dependency.",
    unsafe_dependency_path: "This profile references an unsafe companion-file path. Nexus did not retain it.",
    unsupported_directive: "This profile uses an option outside the supported static-validation subset. Nexus did not retain it."
  };
  return (error.reasons || []).map((reason) => reasons[reason]).filter(Boolean).join(" ")
    || "Import could not be confirmed. No file was selected for your service and no VPN was started. Refresh inventory before retrying.";
}
$("editor-back").addEventListener("click", backToControl);
$("resume-edit").addEventListener("click", () => resumeEditor());
$("editor-library").addEventListener("click", () => openLibrary("editor"));
$("editor-import").addEventListener("click", () => openLibrary("editor", true));
$("library-open").addEventListener("click", () => openLibrary());
// V10 collection search: display-only input. It re-renders the collection
// grid from the session-bound query; nothing else changes.
$("service-search").addEventListener("input", () => {
  servicesSearchQuery = $("service-search").value;
  renderServices();
});
// Clearing the search is display-only state: it empties the session-bound
// query, restores the full grid and refocuses the input. Zero HTTP.
$("service-search-clear").addEventListener("click", () => {
  servicesSearchQuery = "";
  $("service-search").value = "";
  renderServices();
  $("service-search").focus();
});
$("settings-open").addEventListener("click", openSettings);
$("settings-close").addEventListener("click", () => $("settings-dialog").close());
$("settings-import").addEventListener("click", () => settingsLibrary("import"));
$("settings-accounts").addEventListener("click", () => settingsLibrary("accounts"));
$("settings-sessions").addEventListener("click", () => {
  $("settings-dialog").close("navigate");
  $("revoke-sessions").click();
});
// SL-3 (2026-12-18): one guided entry from Settings into the SAME existing
// providers view — first-run setup and later provider changes reuse
// openProviders()/loadProviderSetup()/renderProviderSetup() and the existing
// phase labels. No new wizard, no new endpoint, no new route, no server
// change. "navigate" suppresses the close-time focus restore: the providers
// view takes focus on itself (providers-title), as when opened from the rail.
$("settings-providers").addEventListener("click", () => {
  if (busy || !session || initialisationMode) return;
  $("settings-dialog").close("navigate");
  openProviders();
});
$("settings-dialog").addEventListener("close", () => {
  // Provider state is owned by the providers workspace, not by this dialog;
  // closing settings only restores focus to the entry point it came from.
  if (session && $("settings-dialog").returnValue !== "navigate") {
    // Never restore focus into a hidden element: a dialog opened from the
    // rail records its visible origin (the Menu button on a narrow viewport,
    // the rail item on a wide one). Any other origin — or an origin that is
    // hidden now — falls back to the always-visible appbar entry point.
    const origin = settingsNavOrigin;
    settingsNavOrigin = null;
    if (origin && !origin.hidden) origin.focus();
    else $("settings-open").focus();
  }
});
$("provider-select").addEventListener("change", () => {
  // The select is the same explicit provider switch as the rail chips: an
  // ambiguous id is never auto-selected (same uniqueness rule as the list and
  // the service rail), and a valid switch reconciles the previous row's
  // staging once through the same CAS compensation.
  const value = $("provider-select").value;
  if (providerIdentityCounts().get(value) !== 1) {
    $("provider-select").value = "";
    providerSelectedId = "";
    $("provider-credentials-form").reset(); $("provider-result").hidden = true;
    renderProviderSetup();
    return;
  }
  selectProvider(value);
});
$("provider-refresh").addEventListener("click", loadProviderSetup);
$("providers-library").addEventListener("click", () => openLibrary("providers"));
// V10 providers STAGE A: the real Manual import header entry. It opens the
// existing library import task from this pane through the same gated
// openLibrary path the library's own Import button uses — no new workflow, no
// new endpoint, no new POST. Its Close returns to the providers view.
$("provider-manual-import").addEventListener("click", () => openLibrary("providers", true));
$("provider-credentials-form").addEventListener("submit", (event) => {
  event.preventDefault();
  if ($("provider-credential-fields").disabled) return;
  const credentials = {username: $("provider-username").value, password: $("provider-password").value};
  $("provider-credentials-form").reset();
  providerOperation("credentials", credentials);
});
for (const id of ["provider-username", "provider-password"]) $(id).addEventListener("input", renderProviderSetup);
$("provider-test").addEventListener("click", () => providerOperation("sample"));
$("provider-complete").addEventListener("click", () => providerOperation("complete"));
$("provider-cancel").addEventListener("click", () => providerOperation("cancel"));
$("library-close").addEventListener("click", closeLibrary);
$("library-import").addEventListener("click", () => openLibrary(libraryOrigin, true));
$("library-accounts").addEventListener("click", () => openLibrary(libraryOrigin, false, "accounts"));
$("library-overview").addEventListener("click", () => openLibrary(libraryOrigin));
$("library-review").addEventListener("click", () => openLibrary(libraryOrigin, false, "review"));
$("import-account-action").addEventListener("click", () => {
  if (importedAccountTarget) openAccountTask(importedAccountTarget);
});
$("account-use-context").addEventListener("click", () => {
  if (busy || !accountContext || $("account-use-context").disabled) return;
  clearLibrarySecrets();
  accountSelected.clear(); // Explicit Use-only-reviewed-target action, never an import side effect.
  accountSelected.add(accountContext.endpoint_id);
  accountContext.reviewed = true;
  renderAccounts();
  renderLibraryTask();
  $("account-username").focus();
});
$("library-tasks").addEventListener("toggle", () => {
  if (!$("library-tasks").open) clearLibrarySecrets();
  if ($("library-tasks").open && controlView !== "library" && session) {
    clearLibrarySecrets();
    libraryTask = "overview";
    accountContext = null;
    libraryReturnFocus = {id: "library-open"};
    libraryOrigin = "overview";
    controlView = "library";
    renderWorkspace();
  }
});
$("return-to-selection").addEventListener("click", () => {
  closeLibrary();
});
function accountEditable() {
  return Boolean(accountProjection && accountInventoryFresh
    && ["managed", "unconfigured"].includes(accountProjection.state));
}
function updateAccountSave() {
  $("account-save").disabled = busy || !accountEditable() || !accountSelected.size
    || mode !== "control" || controlView !== "library" || libraryTask !== "accounts"
    || Boolean(accountContext && !accountContext.reviewed)
    || [...accountSelected].some((id) => !endpoints.some((row) => row.endpoint_id === id));
  $("account-scope").textContent = `Account save targets: ${[...accountSelected].join(", ") || "(none)"}. Service membership is unchanged.`;
}
function renderAccounts() {
  $("account-summary").textContent = !accountProjection
    ? "Account metadata unavailable. Refresh evidence before saving; runtime cleanup remains separate."
    : accountProjection.state === "legacy_unmanaged"
      ? "Existing legacy accounts are read-only. Explicit migration is not supported here."
      : `${accountProjection.accounts.length} endpoint accounts configured · credentials never displayed · connectivity unverified`;
  if (!accountInventoryFresh) $("account-summary").textContent += " Current inventory unavailable; saving is disabled.";
  const root = $("account-endpoints");
  const focused = root.contains(document.activeElement) ? document.activeElement.dataset.endpointId : null;
  root.replaceChildren();
  const configured = new Set((accountProjection?.accounts || []).filter((row) => row.configured === true).map((row) => row.endpoint_id));
  // No location/wildcard assignment, no automatic selection or refresh widening.
  for (const row of endpoints) {
    const label = element("label", undefined, "nx-check nx-endpoint");
    const input = element("input");
    input.type = "checkbox";
    input.dataset.endpointId = row.endpoint_id;
    input.checked = accountSelected.has(row.endpoint_id);
    input.addEventListener("change", () => {
      if (input.checked) accountSelected.add(row.endpoint_id);
      else accountSelected.delete(row.endpoint_id);
      updateAccountSave();
    });
    const text = element("span", undefined, "nx-grow nx-tight");
    text.append(element("span", row.endpoint_id), element("span", `${configured.has(row.endpoint_id) ? "Account configured" : "No managed account"} · ${qualification(row)}`, "nx-muted"));
    label.append(input, text);
    root.append(label);
  }
  for (const id of accountSelected) {
    if (endpoints.some((row) => row.endpoint_id === id)) continue;
    const label = element("label", undefined, "nx-check");
    const input = element("input");
    input.type = "checkbox";
    input.checked = true;
    input.addEventListener("change", () => { accountSelected.delete(id); renderAccounts(); });
    label.append(input, document.createTextNode(`${id} · missing selected endpoint; remove explicitly before saving`));
    root.append(label);
  }
  if (!endpoints.length) root.append(element("p", "No existing endpoints. Import an eligible profile before assigning an account.", "nx-muted"));
  $("account-fields").disabled = busy || !accountEditable();
  updateAccountSave();
  if (focused) [...root.querySelectorAll("input")].find((node) => node.dataset.endpointId === focused)?.focus();
}
function accountResult(text, error = false) {
  $("account-result").textContent = text;
  $("account-result").hidden = !text;
  $("account-result").classList.toggle("nx-note-error", error);
}
$("account-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy || $("account-save").disabled || mode !== "control" || controlView !== "library" || libraryTask !== "accounts") return;
  const body = {
    expected_revision: accountProjection.configuration_revision,
    endpoint_ids: [...accountSelected],
    username: $("account-username").value,
    password: $("account-password").value
  };
  // Capture only for this request; clear immediately, including on errors.
  $("account-username").value = "";
  $("account-password").value = "";
  setBusy(true);
  accountResult("Saving desired accounts…");
  let saved = false;
  try {
    accountProjection = await api("/api/accounts", "PUT", body);
    saved = true;
    if (draft) draft.stale = draft.revision !== accountProjection.configuration_revision;
    invalidateControl();
    await refresh();
    accountResult("Desired accounts saved. No runtime credentials were changed or verified. Existing service drafts and endpoint selections are preserved; return to the editor and Review updated settings before saving changed revisions.");
  } catch (error) {
    // Never render server text from a secret-bearing operation, or retry it.
    accountProjection = null;
    renderAccounts();
    accountResult(saved
      ? "Accounts saved, but evidence refresh failed. Do not repeat the save. Refresh evidence; service drafts are preserved."
      : error.status === 409
        ? "Configuration changed. Save was rejected; selection preserved. Refresh evidence and enter both account fields again."
        : "Account save could not be confirmed. No automatic retry. Refresh evidence and enter both fields again only after reviewing the outcome.", true);
  } finally {
    delete body.username;
    delete body.password;
    $("account-username").value = "";
    $("account-password").value = "";
    setBusy(false);
  }
});
$("import-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy || batchMode || mode !== "control" || controlView !== "library" || libraryTask !== "import") return;
  const file = $("import-file").files[0];
  if (!file) return;
  if (retainedImportTargetFenced($("import-region").value, file.name)) {
    showImportResult("This target is fenced by a retained accepted or unconfirmed batch result. No file was read or request sent. Use existing library profiles where appropriate, or choose a different unfenced target. Inventory identity alone cannot reconcile an unconfirmed import.", true);
    return;
  }
  if (file.size > 1024 * 1024) {
    showImportResult("Profile is too large. Choose one .ovpn file up to 1 MiB.", true);
    return;
  }
  setBusy(true, "import");
  importedAccountTarget = null;
  renderLibraryTask();
  showImportResult("Inspecting profile…");
  try {
    const bytes = new Uint8Array(await file.arrayBuffer());
    // Chunk conversion avoids argument/stack limits; bytes never enter storage or logs.
    let binary = "";
    for (let offset = 0; offset < bytes.length; offset += 8192)
      binary += String.fromCharCode(...bytes.subarray(offset, offset + 8192));
    const body = {
      region: $("import-region").value, filename: file.name, content_base64: btoa(binary)
    };
    if ($("import-managed-account").checked) body.credential_mode = "managed";
    const imported = await api("/api/profiles", "POST", body);
    importedAccountTarget = imported.profile?.credential_requirement === "managed_account"
      && typeof imported.profile.endpoint_id === "string" ? imported.profile.endpoint_id : null;
    $("import-file").value = "";
    showImportResult(imported.profile?.credential_requirement === "managed_account"
      ? "Profile imported — account setup required. Configure endpoint accounts using Set up account for this endpoint; review the exact target before saving. No account was assigned; your service selection is unchanged. Authentication and connectivity are unverified."
      : "Profile imported — connectivity unverified. Your service selection is unchanged. Select the new endpoint explicitly if wanted.");
    try {
      const refreshed = await refresh();
      if (!refreshed.inventoryAvailable) {
        importRefreshPending = true;
        showImportResult("Profile imported, but inventory refresh failed. Your draft is preserved. Refresh evidence before selecting the new endpoint.", true);
      }
    }
    catch (error) {
      importRefreshPending = true;
      if (error.status === 401) {
        message("Profile imported, but the local session ended before inventory refresh. Sign in again and refresh evidence; do not repeat the import.", true);
        $("token").focus();
      } else showImportResult("Profile imported, but inventory refresh failed. Your draft is preserved. Refresh evidence before selecting the new endpoint.", true);
    }
  } catch (error) {
    if (error.status === 401) {
      message("Local session ended. Import was not confirmed. Sign in again and refresh inventory before retrying.", true);
      $("token").focus();
    } else showImportResult(importFailure(error), true);
  } finally { setBusy(false); }
});
for (const id of ["service-id", "port"]) $(id).addEventListener("input", () => {
  if (draft) draft.dirty = true;
  captureDraftFields();
  updateReview();
});
$("review-updated").addEventListener("click", beginComparison);
$("conflict-cancel").addEventListener("click", () => {
  if (busy || !draft || !session) return;
  draft.comparison = null;
  $("conflict-fields").replaceChildren();
  updateReview();
  $("review-updated").focus();
});
$("conflict-accept").addEventListener("click", () => {
  if (busy || !draft?.comparison || !session || $("conflict-accept").disabled) return;
  const review = draft.comparison, value = comparisonCandidate();
  if (recoveryHold() || review.revision !== snapshot.revision || !value || candidateProblem(value)) {
    updateReview();
    return;
  }
  draft.accepted = Object.freeze({revision: review.revision, latest: review.latest});
  draft.values = {service_id: value.service_id, port: String(value.port), region: value.region};
  draft.selected = new Set(value.endpoint_ids);
  draft.stale = false;
  draft.saveUncertain = false;
  draft.dirty = true;
  draft.comparison = null;
  delete draft.attempt;
  $("conflict-fields").replaceChildren();
  $("service-id").value = value.service_id;
  $("port").value = value.port;
  renderEndpoints();
  $("save").focus();
  message("Reviewed settings accepted into your draft only. Choose Save configuration explicitly; nothing was saved or activated.");
});
$("service-form").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !["BUTTON", "SUMMARY"].includes(event.target.tagName)) event.preventDefault();
});
$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy) return; // One submitted sign-in/setup attempt at a time.
  const token = $("token").value;
  const remember = adminPasswordMode && $("remember-device").checked;
  const initialising = initialisationMode;
  const confirmation = $("confirm-password").value;
  if (initialising && (token.length < 8 || token !== confirmation)) {
    message("Enter and confirm the same administrator password (8–256 characters).", true);
    $("confirm-password").focus();
    return;
  }
  $("token").value = "";
  $("confirm-password").value = "";
  setBusy(true);
  try {
    const result = initialising
      ? await api("/api/admin/initialise", "POST", {password: token, confirmation, remember})
      : await api("/api/login", "POST", {password: token, remember});
    csrf = result.csrf;
    session = result.session;
    inventoryBaseline = null; // A new login never inherits a prior baseline.
    inventoryConflict = null;
    authorizationNotice = "";
    sessionStorage.removeItem("nexus.management.session");
    localStorage.removeItem("nexus.management.session");
    (remember ? localStorage : sessionStorage)
      .setItem("nexus.management.session", session);
    initialisationMode = false;
    adminPasswordMode = true;
    renderLoginMode();
    await openWorkspace();
    message("Signed in. No runtime action was sent. Service availability remains unknown.");
    $("control-title").focus();
  } catch (error) {
    if (initialising) {
      try {
        const configuration = await api("/api/auth");
        if (configuration.mode === "password") {
          initialisationMode = false;
          adminPasswordMode = true;
          session = ""; csrf = "";
          authorizationNotice = "";
          sessionStorage.removeItem("nexus.management.session");
          localStorage.removeItem("nexus.management.session");
          renderLoginMode();
          message("Password setup may have completed. Sign in with your chosen administrator password; setup was not repeated.", true);
          return;
        }
      } catch (_) { /* Preserve the original error; never retry setup automatically. */ }
    }
    message(error.message, true);
  }
  finally { setBusy(false); }
});
$("service-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy || !session || mode !== "control" || controlView !== "editor" || !draft || $("save").disabled) return;
  captureDraftFields();
  const body = {
    expected_revision: draft.revision, service_id: draft.values.service_id,
    expected_incarnation: draft.service ? draft.base.incarnation : null,
    port: Number(draft.values.port), endpoint_ids: [...draft.selected],
    region: draft.values.region
  };
  const method = draft.service ? "PUT" : "POST"; // One canonical writer.
  let savedServiceId = null; // Success remains distinct from evidence refresh.
  setBusy(true, "save");
  draft.attempt = serviceIntent({...body});
  try {
    snapshot = await api("/api/services", method, body);
    controlFresh = false;
    savedServiceId = body.service_id;
    // A successful save is not retried if a subsequent evidence refresh fails.
    clearDraft();
    controlView = "overview";
    renderWorkspace();
    renderServices();
    renderStatus();
    message("Desired configuration saved. No runtime apply or connectivity verification has occurred.");
    try {
      const refreshed = await refresh();
      if (!refreshed.configurationAvailable || !refreshed.inventoryAvailable) message("Desired configuration saved; refresh required because current evidence is unavailable or inconsistent. No second save was sent. Nothing was applied.", true);
    } catch (_) { message("Desired configuration saved; refreshing evidence failed. Refresh evidence before another edit. No second save was sent.", true); }
  } catch (error) {
    if (draft) {
      if (error.reason === "service_identity_changed") draft.targetLost = true;
      if (error.status === 409) draft.stale = true;
      else if (!error.status || error.status >= 500) {
        draft.saveUncertain = true;
        draft.reconcileReadRequired = true;
      }
    }
    invalidateControl();
    if (!session) { message(authorizationNotice, true); $("token").focus(); }
    else message(error.message + (draft ? " Your draft selection is preserved." : ""), true);
    if (session && draft && error.status === 409) {
      draft.comparison = null;
      try { await refresh(); } catch (_) { /* Retain the draft and readable hold. */ }
    }
  } finally {
    setBusy(false);
    if (savedServiceId) closeEditor(true, savedServiceId);
    else if (draft?.stale && !draft.saveUncertain && !recoveryHold()) beginComparison();
  }
});
$("refresh").addEventListener("click", async () => {
  if (busy) return;
  setBusy(true);
  message("Refreshing evidence…");
  try {
    const result = await refresh();
    const failed = [];
    if (!result.inventoryAvailable) failed.push("inventory");
    if (!result.configurationAvailable) failed.push("configuration");
    if (!result.statusAvailable) failed.push("status");
    if (!result.controlAvailable) failed.push("runtime control evidence");
    if (!result.accountsAvailable) failed.push("accounts");
    if (failed.length === 5) {
      message(`Evidence refresh failed: ${failed.join(", ")} unavailable. Press Refresh evidence to retry.`, true);
    } else if (failed.length) {
      // Name each unavailable area; never claim a blanket success over partial
      // evidence. Draft and selection are unchanged; stale guidance rides only
      // on a configuration read that actually confirmed a change.
      const staleNote = draft && result.configurationAvailable && draft.stale
        ? " The saved configuration changed; review updated settings before saving." : "";
      message(`Refresh incomplete: ${failed.join(", ")} unavailable. Press Refresh evidence to retry.` + (draft ? " Your unsaved draft is preserved." : "") + staleNote, true);
    } else {
      message(draft && draft.stale
        ? "Evidence refreshed. Your unsaved draft is preserved; the saved configuration changed — review updated settings before saving."
        : "Evidence refreshed.");
    }
  } catch (error) { invalidateControl(); message("Evidence refresh failed. Runtime control is locked until a successful refresh.", true); }
  finally { setBusy(false); }
});
$("logout").addEventListener("click", async () => {
  if (busy) return;
  if (draft && draft.dirty && !window.confirm("Sign out? " + discardQuestion())) return;
  $("account-username").value = "";
  $("account-password").value = "";
  setBusy(true);
  try {
    await api("/api/logout", "POST", {});
    signedOut("logout");
    $("token").focus();
  } catch (error) { message(error.message, true); }
  finally { setBusy(false); }
});
$("revoke-sessions").addEventListener("click", async () => {
  if (busy || !session || !adminPasswordMode) return;
  if (!window.confirm("Sign out all other devices? This device will stay signed in.")) return;
  setBusy(true);
  try {
    await api("/api/sessions/revoke-others", "POST", {});
    message("Other devices have been signed out. This device remains signed in.");
  } catch (error) { message(error.message, true); }
  finally { setBusy(false); }
});
$("initialise-cancel").addEventListener("click", () => {
  if (busy || !initialisationMode) return;
  $("token").value = "";
  $("confirm-password").value = "";
  $("remember-device").checked = false;
  message("Initialisation was not submitted. No password was set. You can continue here when ready.");
  $("token").focus();
});
window.addEventListener("beforeunload", (event) => {
  if (draft && draft.dirty) { event.preventDefault(); event.returnValue = ""; }
});
api("/api/auth").then(async (configuration) => {
  // Password-first first run: a fresh instance opens directly on "Create
  // administrator password" + confirmation. No bootstrap token step exists.
  initialisationMode = configuration.mode === "setup";
  adminPasswordMode = configuration.mode === "password" || initialisationMode;
  renderLoginMode();
  $("sign-in").disabled = false;
  if (session) {
    const result = await api("/api/session");
    csrf = result.csrf;
    await openWorkspace();
  }
}).catch((error) => { message(error.message, true); });
