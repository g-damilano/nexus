"use strict";
let csrf = "";
let session = sessionStorage.getItem("nexus.management.session") || "";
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
let mode = "control";
let controlView = "overview";
let libraryOrigin = "overview";
let libraryTask = "overview";
let libraryReturnFocus = null;
let accountContext = null;
let importedAccountTarget = null;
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
function signedOut(reason = "expired") {
  resetManagementEvents();
  authorizationNotice = reason === "logout"
    ? "Signed out. Local drafts and temporary inputs were cleared. Nothing will be replayed. Restart management to issue a new local one-time token."
    : "Local authorization ended. Local service drafts and temporary inputs were cleared. Drafts are not retained across sign-in because operator and instance continuity cannot be proved. No operation will be replayed. Sign in again to start a new draft.";
  clearDraft();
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
  mode = "control";
  sessionStorage.removeItem("nexus.management.session");
  $("import-form").reset();
  $("account-form").reset();
  accountProjection = null;
  accountSelected.clear();
  $("account-endpoints").replaceChildren();
  $("account-fields").disabled = true;
  $("login").hidden = false;
  for (const id of ["workspace", "mode-nav", "advanced-toggle"]) $(id).hidden = true;
  message(authorizationNotice, true);
  $("token").focus();
}
async function api(path, method = "GET", body, eventRead = null) {
  const owner = session;
  const extra = {};
  if (eventRead) {
    if (!["/api/events", "/api/events/export"].includes(path) || method !== "GET" || body !== undefined) throw new Error("Invalid event read.");
    for (const [key, value] of Object.entries(eventRead.headers)) {
      if (!["Limit", "Cursor", "Service", "Severity", "Since", "Until"].includes(key) || typeof value !== "string") throw new Error("Invalid event header.");
      extra[`X-Nexus-Events-${key}`] = value;
    }
  }
  const response = await fetch(path, {
    method, credentials: "omit",
    headers: {"Content-Type": "application/json", "X-Nexus-CSRF": csrf, "X-Nexus-Session": session,
      ...(["/api/configuration", "/api/services"].includes(path) ? {"X-Nexus-Configuration-Protocol": "incarnation-v1"} : {}), ...extra},
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  // Authentication revocation belongs to the capability that made this request.
  // A current-session401 still signs out even if its viewer context changed.
  if (response.status === 401 && owner === session) signedOut();
  if (eventRead && (owner !== session || !eventRead.current())) return null;
  const text = await response.text();
  if (eventRead && (owner !== session || !eventRead.current())) return null;
  let value;
  try { value = JSON.parse(text); } catch (_) { value = {error: text}; }
  if (!response.ok) {
    const error = new Error(value.error || "Local management request failed.");
    error.status = response.status;
    error.reason = value.reason;
    error.reasons = Array.isArray(value.reasons) ? value.reasons : [];
    throw error;
  }
  if (eventRead && path === "/api/events/export") {
    if (response.headers.get("Content-Disposition") !== 'attachment; filename="nexus-management-events.json"'
      || !response.headers.get("Content-Type")?.startsWith("application/json")
      || response.headers.get("X-Content-Type-Options") !== "nosniff"
      || response.headers.get("Cache-Control") !== "no-store") throw new Error("Invalid event export.");
    return {value, text};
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
  syncManagementEvents();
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
  $("library").hidden = controlView === "editor";
  if (controlView !== "library") $("library-tasks").open = false;
  updateDraftContext();
  renderLibraryTask();
  showAdvanced();
}
function restoreEditorOrigin(serviceId = null) {
  if (!session) { $("token").focus(); return; }
  const origin = [...$("services").querySelectorAll("button[data-service-id]")].find((node) =>
    node.dataset.serviceId === serviceId && !node.disabled);
  (origin || (!$("add-service").disabled ? $("add-service") : $("refresh"))).focus();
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
}
function renderLibraryTask() {
  $("library-actions").hidden = libraryTask !== "overview";
  $("library-overview").hidden = libraryTask === "overview";
  $("account-form").hidden = libraryTask !== "accounts";
  $("profile-import").hidden = libraryTask !== "import";
  $("profile-import").open = libraryTask === "import";
  $("library-import-help").hidden = libraryTask !== "import";
  $("library-task-title").textContent = libraryTask === "accounts" ? "Manage endpoint accounts"
    : libraryTask === "import" ? "Import one VPN profile" : "VPN library tasks";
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
  } else {
    controlView = "overview";
    renderWorkspace();
    $("library-open").focus();
  }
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
  $("selection-review").replaceChildren();
  if (!selected.length) $("selection-review").append(element("li", "No endpoints selected."));
  for (const id of selected) {
    const item = element("li", undefined, "nx-tight");
    item.append(element("span", id), element("span", qualification(records.get(id)), "nx-muted"));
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
  const active = root.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = active?.dataset.presentationKey;
  const openDetails = new Set([...root.querySelectorAll("details[open][data-service-details-key]")]
    .map((node) => node.dataset.serviceDetailsKey));
  root.replaceChildren();
  const presentations = servicePresentations();
  // These scopes only place existing canonical explanations; they never grant
  // permission. Every action still uses its unchanged presentation.blockers.
  const installationReasons = new Map();
  for (const presentation of presentations) {
    for (const action of ["start", "stop", "reconnect"]) {
      const reason = presentation.blockers[action];
      const installationWide = !controlFresh || controlProjection.runtime_binding !== "configured"
        || (action !== "stop" && (controlProjection.qualification_acquisition === "resources_pending"
          || (presentation.control && !presentation.control.operation_pending
            && (snapshot.unavailable || configurationConflict))));
      if (reason && installationWide && !installationReasons.has(reason)) {
        installationReasons.set(reason, `installation-control-reason-${installationReasons.size}`);
      }
    }
  }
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
  if (!presentations.length) {
    const empty = element("div", undefined, "nx-panel nx-empty nx-tight");
    empty.append(element("h3", snapshot.unavailable ? "Saved configuration unavailable" : "No services configured"), element("p", snapshot.unavailable ? "Refresh evidence to recover desired services. An unavailable configuration is not proof that no runtime resources exist." : "Add a service to choose explicit endpoints and save a desired local listener. No VPN is started.", "nx-muted"));
    root.append(empty);
  }
  for (const [index, presentation] of presentations.entries()) {
    const {service, control, observation} = presentation;
    const card = element("article", undefined, "nx-service");
    const header = element("div", undefined, "nx-row");
    const title = element("div", undefined, "nx-grow nx-tight");
    title.append(element("h3", service.service_id || `Legacy listener ${service.port}`), element("p", service.region === "*" ? "Explicit endpoint set" : service.region, "nx-muted"));
    header.append(icon("globe"), title);
    card.append(header);
    const conciseSummary = presentation.summary.replace(/ · availability unknown$/, "");
    if (conciseSummary !== "Availability unknown") card.append(element("p", conciseSummary));
    card.append(healthBadge(observation));
    if (control?.cleanup_required) card.append(stateLabel("Cleanup required · retained intent must be reviewed", true));
    if (!control) card.append(element("p", "Saved desired configuration · runtime lifecycle unknown", "nx-muted"));
    if (service.runtimeOnly) card.append(element("p", "No saved desired service. Process-local runtime record retained for review and cleanup.", "nx-note"));
    // The desired snapshot owns configured addresses, never a delayed status row.
    // It does not establish an observed listener or request availability.
    const address = presentation.configuredAddress;
    const addressRow = element("div", undefined, "nx-row");
    if (typeof address === "string" && address) {
      addressRow.append(element("p", address, "nx-mono nx-address"));
      addressRow.append(button("Copy configured address", async () => {
        try {
          await navigator.clipboard.writeText(address);
          message("Configured address copied. This does not test listener reachability.");
        } catch (_) { message("Copy unavailable. Select and copy the displayed configured address.", true); }
      }, "copy"));
      card.append(addressRow);
      card.append(element("p", "Configured address only — not an observed running listener", "nx-muted"));
    } else card.append(element("p", `Configured port ${service.port} · address unavailable without bind-host evidence`, "nx-muted"));
    card.append(element("p", service.endpoint_ids ? `${service.endpoint_ids.length} explicit endpoint${service.endpoint_ids.length === 1 ? "" : "s"} · connectivity unverified` : "Legacy regional membership · explicit migration not available here", "nx-muted"));
    card.append(element("hr", undefined, "nx-rule"));
    const actions = element("div", undefined, "nx-row");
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
        const node = button(action[0].toUpperCase() + action.slice(1), () => requestControl(service.service_id, action),
          undefined, presentation.primaryAction === action);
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
              localReasons.set(blocker, {id: `control-reason-${index}-${localReasons.size}`, labels: []});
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
        card.append(explanation);
      }
    }
    if (presentation.availability === "degraded") actions.append(button("Inspect service status", () => showMode("status", true)));
    for (const node of [...addressRow.querySelectorAll("button"), ...actions.querySelectorAll("button")]) node.dataset.presentationKey =
      JSON.stringify([service.service_id || null, service.port, node.dataset.controlAction || node.textContent]);
    card.append(actions);
    const details = element("details");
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
    root.append(card);
  }
  renderAdvanced();
  if (focusKey) {
    const restored = [...root.querySelectorAll("button, summary")].find((node) =>
      node.dataset.presentationKey === focusKey);
    if (restored && !restored.disabled) restored.focus({preventScroll: true});
    else $("refresh").focus({preventScroll: true});
  }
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
  controlView = "overview";
  showMode("control");
  const origin = [...$("services").querySelectorAll("button")].find((node) =>
    !node.disabled && (node.dataset.serviceId === serviceId || node.dataset.controlServiceId === serviceId));
  (origin || $("control-title")).focus();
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
      : snapshot.unavailable ? "Saved configuration unavailable — availability unknown" : "Unconfigured — no services saved";
  if (!services.length) $("status-services").append(element("p", "No saved services in this projection. No runtime observations have been collected.", "nx-panel nx-empty"));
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
      : "Last sample: none — availability unknown", "nx-muted"));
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
    ? services.some((service) => service.history?.length)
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
async function refresh(current = null) {
  if (current && !current()) return null;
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
  if (current && !current()) return null;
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
    draft.stale = draft.revision !== snapshot.revision;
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
  return {inventoryAvailable: !inventory.unavailable, configurationAvailable: latestConfigurationReadable()};
}
async function openWorkspace(current = null) {
  if (current && !current()) return;
  $("login").hidden = true;
  for (const id of ["workspace", "mode-nav", "advanced-toggle"]) $(id).hidden = false;
  $("advanced").checked = advancedPreference();
  showAdvanced();
  showMode(mode);
  await refresh(current);
}
function setBusy(value) {
  if (value && draft) draft.pendingSelectionFocus = endpointFocusKey();
  busy = value;
  for (const id of ["save", "add-service", "cancel-edit", "editor-back", "resume-edit", "editor-library", "library-open", "library-close", "library-import", "library-accounts", "library-overview", "import-account-action", "refresh", "logout", "sign-in", "editor-import", "import-submit", "return-to-selection", "history-export", "history-preview", "history-repair-open", "history-archives-open", "history-task-back", "history-close", "history-capacity-action", "history-return-repair", "archive-list", "archive-preview"]) $(id).disabled = value || $(id).dataset.blocked === "true";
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
  $("import-submit").textContent = value ? "Working…" : "Inspect and import profile";
  for (const node of $("services").querySelectorAll("button")) node.disabled = value || node.dataset.blocked === "true";
  for (const node of $("status-services").querySelectorAll("button")) node.disabled = value;
  for (const node of $("editor").querySelectorAll("#endpoints button, #selection-problems button")) node.disabled = value || node.dataset.blocked === "true";
  $("save").textContent = value ? "Saving…" : "Save configuration";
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
$("cancel-edit").addEventListener("click", () => closeEditor());
$("editor-review-open").addEventListener("click", () => {
  $("editor-review").focus();
  $("editor-review").scrollIntoView({block: "start"});
});
$("endpoint-search").addEventListener("input", renderEndpoints);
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
$("library-close").addEventListener("click", closeLibrary);
$("library-import").addEventListener("click", () => openLibrary(libraryOrigin, true));
$("library-accounts").addEventListener("click", () => openLibrary(libraryOrigin, false, "accounts"));
$("library-overview").addEventListener("click", () => openLibrary(libraryOrigin));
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
  if (busy || mode !== "control" || controlView !== "library" || libraryTask !== "import") return;
  const file = $("import-file").files[0];
  if (!file) return;
  if (file.size > 1024 * 1024) {
    showImportResult("Profile is too large. Choose one .ovpn file up to 1 MiB.", true);
    return;
  }
  setBusy(true);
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
  if (busy) return;
  const token = $("token").value;
  $("token").value = "";
  setBusy(true);
  try {
    const result = await api("/api/login", "POST", {token});
    csrf = result.csrf;
    session = result.session;
    authorizationNotice = "";
    sessionStorage.setItem("nexus.management.session", session);
    await openWorkspace();
    message("Signed in locally. No runtime action was sent. Service availability remains unknown.");
    $("control-title").focus();
  } catch (error) { message(error.message, true); }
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
  setBusy(true);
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
  try {
    await refresh();
    message(draft && draft.stale ? "Configuration changed. Your unsaved draft is preserved; review updated settings before saving." : "Evidence refreshed. Draft membership is unchanged; this refresh triggered no traffic or qualification.");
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
window.addEventListener("beforeunload", (event) => {
  if (draft && draft.dirty) { event.preventDefault(); event.returnValue = ""; }
});
// Management-only read state: one page, no writer, storage, busy fence or runtime authority.
const managementEvents = {epoch: 0, timer: null, pending: false, queued: false, visible: false,
  paused: false, dirty: false, filters: {Limit: "128"}, cursor: null, page: null, metadata: null,
  windowHeaders: null, notice: "", contextUnavailable: false, downloadURL: null};
const eventMessages = {
  saved: "Desired configuration saved; runtime not applied.",
  allowed: "Control plan allowed; no action executed.",
  blocked: "Control plan blocked; no action executed.",
  applied: "Control action completed with runtime result evidence.",
  uncertain: "Management result uncertain; runtime application unverified.",
  rejected: "Management operation rejected.",
  failed: "Management operation failed; runtime state not inferred."
};
function eventVisible() {
  return Boolean(session && !$("workspace").hidden && !$("advanced-panel").hidden && !document.hidden);
}
function invalidateEventRead() {
  managementEvents.epoch++;
  clearTimeout(managementEvents.timer);
  managementEvents.timer = null;
  managementEvents.queued = false;
  if (managementEvents.downloadURL) URL.revokeObjectURL(managementEvents.downloadURL);
  managementEvents.downloadURL = null;
}
function resetManagementEvents() {
  invalidateEventRead();
  Object.assign(managementEvents, {visible: false, paused: false, dirty: false,
    filters: {Limit: "128"}, cursor: null, page: null, metadata: null, windowHeaders: null,
    notice: "", contextUnavailable: false});
  $("event-filters").reset();
  $("event-search").value = "";
  $("event-rows").replaceChildren();
  $("event-service").replaceChildren(new Option("All services", ""));
  $("event-state").textContent = "";
  $("event-window").textContent = "";
  $("event-clear-service").hidden = true;
  $("advanced").checked = false;
}
function syncManagementEvents() {
  const visible = eventVisible();
  if (visible === managementEvents.visible) return;
  invalidateEventRead();
  managementEvents.visible = visible;
  if (!visible) return;
  const selected = $("event-service").value;
  const ids = (snapshot?.services || []).map((row) => row.service_id)
    .filter((id) => typeof id === "string" && /^[a-z][a-z0-9_-]{0,47}$/.test(id));
  $("event-service").replaceChildren(new Option("All services", ""),
    ...ids.map((id) => new Option(id, id)));
  if (ids.includes(selected)) $("event-service").value = selected;
  else if (selected) {
    $("event-service").append(new Option("Previous service selection — review required", selected));
    $("event-service").value = selected;
  }
  renderManagementEvents();
  if (!managementEvents.paused && !managementEvents.dirty) readManagementEvents();
}
function eventPageValid(value) {
  const keys = ["events", "cursor", "generation", "has_more", "gap", "retention", "capacity",
    "evicted", "oldest_sequence", "latest_sequence", "delivery_failures", "coverage"];
  const rowKeys = ["event_id", "sequence", "timestamp", "severity", "kind", "outcome", "message",
    "service_id", "action", "http_status", "scope", "runtime_applied"];
  const exact = (item, allowed) => item && typeof item === "object" && !Array.isArray(item)
    && Object.keys(item).length === allowed.length && Object.keys(item).every((key) => allowed.includes(key));
  const integer = (n) => Number.isSafeInteger(n) && n >= 0;
  return exact(value, keys) && Array.isArray(value.events) && value.events.length <= 128
    && /^[a-f0-9]{32}$/.test(value.generation) && /^[a-f0-9]{32}:\d{1,19}$/.test(value.cursor)
    && typeof value.has_more === "boolean" && [null, "initial_memory_window", "evicted", "generation_changed"].includes(value.gap)
    && value.retention === "process_memory_only" && value.capacity === 512
    && ["evicted", "oldest_sequence", "latest_sequence", "delivery_failures"].every((key) => integer(value[key]))
    && value.coverage === "management_operations_only_not_runtime_logs_or_health"
    && value.events.every((row) => exact(row, rowKeys) && integer(row.sequence)
      && row.event_id === `${value.generation}:${row.sequence}`
      && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z$/.test(row.timestamp)
      && ["info", "warning", "error"].includes(row.severity)
      && /^management\.(create|edit|plan|action)$/.test(row.kind)
      && Object.hasOwn(eventMessages, row.outcome) && row.message === eventMessages[row.outcome]
      && (row.service_id === null || (typeof row.service_id === "string" && /^[a-z][a-z0-9_-]{0,47}$/.test(row.service_id)))
      && [null, "start", "stop", "reconnect"].includes(row.action)
      && (row.http_status === null || (integer(row.http_status) && row.http_status >= 100 && row.http_status <= 599))
      && row.scope === "management_operation" && typeof row.runtime_applied === "boolean");
}
function renderManagementEvents() {
  const state = managementEvents, metadata = state.metadata;
  const scroll = $("event-rows").scrollTop, position = {x: scrollX, y: scrollY};
  const query = $("event-search").value.toLocaleLowerCase().slice(0, 128);
  const rows = (state.page?.events || []).filter((row) =>
    [row.timestamp, row.severity, row.kind, row.message, row.service_id || "", row.event_id]
      .join(" ").toLocaleLowerCase().includes(query));
  $("event-rows").replaceChildren(...rows.map((row) => {
    const item = element("li", undefined, "nx-event");
    item.append(element("p", `${row.timestamp} · ${row.severity} · ${row.service_id || "No service identity"}`),
      element("p", row.message), element("p", `${row.kind}${row.action ? ` · ${row.action}` : ""} · HTTP ${row.http_status ?? "not returned"} · Event ${row.event_id}`, "nx-small"));
    return item;
  }));
  $("event-rows").scrollTop = scroll;
  window.scrollTo(position.x, position.y);
  const gaps = {initial_memory_window: "Initial memory window; earlier process history is unavailable.",
    evicted: "History gap: older events were evicted.", generation_changed: "History gap: management generation changed; prior history was not restored."};
  $("event-state").textContent = state.notice || [
    state.paused ? "Paused; no reads until Resume." : state.pending ? "Reading one bounded page…" : "Reading while this Advanced panel is visible.",
    metadata ? gaps[metadata.gap] || "Cursor continuation; not proof of complete history." : "No page read yet; availability is unknown.",
    metadata ? `Evicted: ${metadata.evicted}. Event delivery failures: ${metadata.delivery_failures}.` : ""
  ].filter(Boolean).join(" ");
  $("event-window").textContent = `${rows.length} of ${state.page?.events.length || 0} events in the displayed server page (maximum 128). ${state.page?.events.length ? "" : "No events in this window does not mean healthy or complete."} Search covers this displayed page only.`;
  $("event-pause").textContent = state.paused ? "Resume" : "Pause";
  $("event-refresh").disabled = state.paused || state.dirty;
  $("event-next").disabled = state.paused || state.dirty || !metadata?.has_more;
  $("event-export").disabled = !state.paused || state.pending || state.dirty || !state.page || Boolean(query);
  $("event-clear-service").hidden = !state.contextUnavailable;
}
function scheduleManagementEvents() {
  clearTimeout(managementEvents.timer);
  managementEvents.timer = null;
  if (eventVisible() && !managementEvents.paused && !managementEvents.dirty
    && !managementEvents.metadata?.has_more) {
    managementEvents.timer = setTimeout(() => readManagementEvents(), 5000);
  }
}
async function readManagementEvents(exportPage = false) {
  const state = managementEvents;
  if (!eventVisible() || state.dirty || (!exportPage && state.paused)) return;
  if (state.pending) { if (!exportPage) state.queued = true; return; }
  const epoch = state.epoch, owner = session;
  const current = () => eventVisible() && owner === session && epoch === state.epoch;
  const headers = exportPage ? {...state.windowHeaders} : {...state.filters,
    ...(state.cursor ? {Cursor: state.cursor} : {})};
  state.pending = true;
  state.notice = "";
  renderManagementEvents();
  try {
    const response = await api(exportPage ? "/api/events/export" : "/api/events", "GET", undefined, {headers, current});
    if (!current() || !response) return;
    const page = exportPage ? response.value : response;
    if (!eventPageValid(page)) throw new Error("Invalid event page.");
    if (exportPage) {
      if (JSON.stringify(page) !== JSON.stringify(state.page)) {
        state.notice = "The server page changed. No download was started. Resume and refresh to review it before exporting.";
      } else {
        const url = URL.createObjectURL(new Blob([response.text], {type: "application/json"}));
        state.downloadURL = url;
        const link = element("a");
        link.href = url;
        link.download = "nexus-management-events.json";
        link.click();
        setTimeout(() => { URL.revokeObjectURL(url); if (state.downloadURL === url) state.downloadURL = null; }, 1000);
        state.notice = `Prepared this one bounded page${page.has_more ? "; more server pages exist" : ""}. Browser delivery and a saved copy are not verified.`;
      }
    } else {
      if (page.events.length || !state.page || page.gap === "generation_changed") {
        state.page = page;
        state.windowHeaders = headers;
      }
      state.metadata = page;
      state.cursor = page.cursor;
      state.contextUnavailable = false;
    }
  } catch (error) {
    if (!current()) return;
    state.paused = true;
    state.contextUnavailable = error.status === 503 && Boolean(state.filters.Service)
      && error.message === "Management event service filter context unavailable.";
    state.notice = state.contextUnavailable
      ? "Service filter context unavailable. Retained view may be stale. Choose All services explicitly to clear this filter; no broader read was sent."
      : "Management events unavailable or disconnected. Retained view may be stale. Resume explicitly; no operation was retried.";
  } finally {
    state.pending = false;
    if (current()) renderManagementEvents();
    if (state.queued && eventVisible() && !state.paused && !state.dirty) {
      state.queued = false;
      readManagementEvents();
    } else scheduleManagementEvents();
  }
}
function eventUTC(id) {
  const value = $(id).value;
  if (!value) return null;
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) throw new Error("Invalid local time.");
  const iso = date.toISOString().replace(/(\.\d{3})Z$/, "$1000Z");
  if (!/^(19[7-9]\d|[2-9]\d{3})-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z$/.test(iso)) throw new Error("Invalid local time.");
  return iso;
}
function applyEventFilters() {
  if (!eventVisible() || !$("event-filters").reportValidity()) return;
  try {
    const since = eventUTC("event-since"), until = eventUTC("event-until");
    if (since && until && since > until) throw new Error("Time range reversed.");
    invalidateEventRead();
    managementEvents.filters = {Limit: "128",
      ...($("event-service").value ? {Service: $("event-service").value} : {}),
      ...($("event-severity").value ? {Severity: $("event-severity").value} : {}),
      ...(since ? {Since: since} : {}), ...(until ? {Until: until} : {})};
    Object.assign(managementEvents, {dirty: false, paused: false, cursor: null, page: null,
      metadata: null, windowHeaders: null, contextUnavailable: false, notice: ""});
    $("event-search").value = "";
    readManagementEvents();
  } catch (_) {
    managementEvents.notice = "Choose valid local times with From no later than Until. No read was sent.";
    renderManagementEvents();
  }
}
$("event-filters").addEventListener("submit", (event) => { event.preventDefault(); applyEventFilters(); });
$("event-filters").addEventListener("input", () => {
  invalidateEventRead();
  managementEvents.dirty = true;
  managementEvents.notice = "Filters changed. Apply to read the new scope; the displayed page is unchanged.";
  renderManagementEvents();
});
$("event-search").addEventListener("input", renderManagementEvents);
$("event-pause").addEventListener("click", () => {
  invalidateEventRead();
  managementEvents.paused = !managementEvents.paused;
  managementEvents.notice = "";
  renderManagementEvents();
  if (!managementEvents.paused) readManagementEvents();
});
$("event-refresh").addEventListener("click", () => {
  invalidateEventRead();
  managementEvents.cursor = null;
  readManagementEvents();
});
$("event-next").addEventListener("click", () => { invalidateEventRead(); readManagementEvents(); });
$("event-export").addEventListener("click", () => {
  if (!$("event-export").disabled) readManagementEvents(true);
});
$("event-clear-service").addEventListener("click", () => {
  $("event-service").value = "";
  applyEventFilters();
});
document.addEventListener("visibilitychange", syncManagementEvents);
if (session) {
  const restoreOwner = session;
  const currentRestore = () => session === restoreOwner;
  api("/api/session").then(async (result) => {
    if (!currentRestore()) return;
    csrf = result.csrf;
    await openWorkspace(currentRestore);
  }).catch((error) => { if (currentRestore()) message(error.message, true); });
}
