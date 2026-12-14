// Independent regression harness — Option B workspace RE-TEST (2026-12-14).
// Companion to docs/web-control-centre/option-b-workspace-independent-retest-20261214.md.
// Role: independent re-test subagent. Source-only, offline. Producer files
// (repair receipt/harness, build receipt, app.js, index.html, style.css, structural
// tests, repair evidence) are READ-ONLY here; this file and its capture are NEW.
//
// The original 35-case counterexample harness
// (evidence/option-b-workspace-independent-20261214/counterexamples-20261214.js)
// asserted the PRESENCE of F1/F2/F3, so its 6 FINDING lines now FAIL (29/35) —
// that is expected post-fix, not a regression. This file asserts the ABSENCE of
// those defects through the SAME original scenarios, reaching the exact
// post-repair branches in app.js (post-repair SHA-256 99CAF39A…BED52EF):
//   F1: renderScopedService guard-first (app.js 439-448) ahead of the removal
//       branch (449-457); warning returns only on overview re-entry, stale key
//       retained, nothing auto-selected.
//   F2: renderObjectRail focus capture/restore by presentationKey with Overview
//       fallback (app.js 362-428, 422-427); no steal from outside the rail;
//       deleted-identity fallback to Overview; sign-out leaves no stale rail state.
//   F3: selectionKeys identity counting (app.js 324-347) fails closed on
//       duplicate saved/runtime ids — disabled chips, explicit reason in
//       title/aria-label, no first-match binding, no duplicated aria-current.
//
// Stub fidelity: same detached-subtree focus-drop seam as the original review
// harness (removing a subtree containing document.activeElement drops focus to
// <body>, matching real browsers). "FAIL" lines below are genuine assertion
// failures — every line must pass for the re-test to hold.
//
// Run: node docs/web-control-centre/evidence/option-b-workspace-independent-retest-20261214/regressions-20261214.js
// Exit 0 = all regressions hold; exit 1 = assertion failure or harness error.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..", "..", "..");
const appPath = path.join(repo, "src", "nexus", "management", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");

let failures = 0;
let checks = 0;
function ok(condition, label) {
  checks += 1;
  if (!condition) { failures += 1; console.log(`FAIL ${label}`); }
  else console.log(`pass ${label}`);
}

// ---------------------------------------------------------------- stub DOM
function makeClassList(node) {
  const set = new Set();
  return {
    add(...names) { for (const n of names) set.add(n); sync(); },
    remove(...names) { for (const n of names) set.delete(n); sync(); },
    toggle(name, force) {
      const on = force === undefined ? !set.has(name) : Boolean(force);
      if (on) set.add(name); else set.delete(name);
      sync();
      return on;
    },
    contains(name) { return set.has(name); },
  };
  function sync() { node.className = [...set].join(" "); }
}

let elementCount = 0;
function makeElement(tag) {
  const node = {
    tagName: String(tag).toUpperCase(),
    nodeType: 1,
    childNodes: [],
    parentNode: null,
    dataset: {},
    attributes: new Map(),
    listeners: new Map(),
    style: {},
    value: "",
    checked: false,
    disabled: false,
    hidden: false,
    open: false,
    readOnly: false,
    required: false,
    type: "",
    id: "",
    className: "",
    textContent: "",
    returnValue: "",
    uid: `el${++elementCount}`,
    classList: null,
    append(...children) {
      for (const child of children) {
        if (child.parentNode) child.parentNode.removeChild(child);
        child.parentNode = this;
        this.childNodes.push(child);
      }
    },
    replaceChildren(...children) {
      for (const child of this.childNodes) detach(child);
      this.childNodes = [];
      this.append(...children);
    },
    removeChild(child) {
      const index = this.childNodes.indexOf(child);
      if (index >= 0) this.childNodes.splice(index, 1);
      detach(child);
    },
    remove() { if (this.parentNode) this.parentNode.removeChild(this); },
    setAttribute(name, value) { this.attributes.set(name, String(value)); },
    getAttribute(name) { return this.attributes.has(name) ? this.attributes.get(name) : null; },
    removeAttribute(name) { this.attributes.delete(name); },
    addEventListener(type, handler) {
      if (!this.listeners.has(type)) this.listeners.set(type, []);
      this.listeners.get(type).push(handler);
    },
    removeEventListener(type, handler) {
      const list = this.listeners.get(type) || [];
      const index = list.indexOf(handler);
      if (index >= 0) list.splice(index, 1);
    },
    focus() { document.activeElement = this; },
    contains(target) {
      let current = target;
      while (current) {
        if (current === this) return true;
        current = current.parentNode;
      }
      return false;
    },
    queryAll: undefined, // set below after queryAll is defined
    querySelectorAll(selector) { return queryAll(this, selector); },
    getClientRects() { return [{}]; },
    showModal() { this.open = true; },
    close(value) { this.open = false; if (value !== undefined) this.returnValue = value; },
    reset() { this.value = ""; },
    click() {
      const list = this.listeners.get("click") || [];
      for (const handler of list) handler({ target: this, preventDefault() {} });
    },
  };
  node.classList = makeClassList(node);
  return node;
}

// Browser-fidelity seam (same as the original review harness): removing a
// subtree containing the focused element drops focus to <body>.
function containsFocused(node) {
  let current = document.activeElement;
  while (current) {
    if (current === node) return true;
    current = current.parentNode;
  }
  return false;
}
function detach(child) {
  if (child.nodeType === 1 && containsFocused(child)) document.activeElement = document.body;
  child.parentNode = null;
}

function textOf(node) {
  if (!node) return "";
  if (node.nodeType === 3) return node.data;
  let text = node.textContent || "";
  for (const child of node.childNodes) text += textOf(child);
  return text;
}

function matchesSimple(node, simple) {
  if (node.nodeType !== 1) return false;
  const tagMatch = /^([a-zA-Z]+)/.exec(simple);
  if (tagMatch && node.tagName !== tagMatch[1].toUpperCase()) return false;
  const classPattern = /\.([A-Za-z][\w-]*)/g;
  let classMatch;
  while ((classMatch = classPattern.exec(simple))) {
    const classes = new Set((node.className || "").split(/\s+/).filter(Boolean));
    if (!classes.has(classMatch[1])) return false;
  }
  const attrPattern = /\[([a-zA-Z-]+)(?:="([^"]*)")?\]/g;
  let match;
  while ((match = attrPattern.exec(simple))) {
    const [, name, value] = match;
    if (name.startsWith("data-")) {
      const key = name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      const actual = node.dataset[key];
      if (value === undefined) { if (actual === undefined) continue; return false; }
      if (String(actual) !== value) return false;
    } else if (name === "open") {
      if (!node.open) return false;
    } else {
      const actual = node.getAttribute(name);
      if (value === undefined) { if (actual === null) continue; return false; }
      if (actual !== value) return false;
    }
  }
  return true;
}

function collect(root, out) {
  for (const child of root.childNodes || []) {
    out.push(child);
    if (child.nodeType === 1) collect(child, out);
  }
  return out;
}

function queryAll(root, selector) {
  const groups = selector.split(",").map((part) => part.trim());
  const seen = new Set();
  const result = [];
  for (const node of collect(root, [])) {
    for (const group of groups) {
      if (!seen.has(node.uid) && matchesSimple(node, group)) {
        seen.add(node.uid);
        result.push(node);
        break;
      }
    }
  }
  return result;
}

const byId = new Map();
function elementById(id) {
  if (!byId.has(id)) {
    const node = makeElement("div");
    node.id = id;
    byId.set(id, node);
  }
  return byId.get(id);
}

const document = {
  activeElement: null,
  body: makeElement("body"),
  getElementById: elementById,
  createElement: makeElement,
  createElementNS: (_ns, tag) => makeElement(tag),
  createTextNode: (data) => ({ nodeType: 3, data: String(data), parentNode: null }),
};

// ---------------------------------------------------------------- fixtures
const apiCalls = [];
const routes = new Map();
function route(pathname, responder) { routes.set(pathname, responder); }

async function fetchStub(url, options) {
  apiCalls.push({ url, options });
  const responder = routes.get(url);
  if (!responder) return { status: 404, ok: false, text: async () => JSON.stringify({ error: `unrouted ${url}` }) };
  const value = typeof responder === "function" ? await responder(options) : responder;
  const status = value.status || 200;
  return { status, ok: status >= 200 && status < 300, text: async () => JSON.stringify(value.body ?? value) };
}

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const sessionStorageStub = {
  getItem: (key) => (storage.has(key) ? storage.get(key) : null),
  setItem: (key, value) => storage.set(key, String(value)),
  removeItem: (key) => storage.delete(key),
};
const localStorageStub = { ...sessionStorageStub };

const context = vm.createContext({
  document,
  window: { confirm: () => true, addEventListener() {}, scrollX: 0, scrollY: 0 },
  scrollX: 0,
  scrollY: 0,
  scrollTo() {},
  sessionStorage: sessionStorageStub,
  localStorage: localStorageStub,
  fetch: fetchStub,
  navigator: { clipboard: { writeText: async () => {} } },
  location: { port: "8443", protocol: "https:", hash: "" },
  performance: { now: () => 1000 },
  setTimeout: () => 1,
  clearTimeout: () => {},
  console,
});

const NOW = 999;

route("/api/auth", { mode: "password" });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/inventory", {
  endpoints: [
    { endpoint_id: "de-fra-01", region: "de-fra", status: "static_valid", credential_requirement: "none" },
    { endpoint_id: "nl-ams-01", region: "nl-ams", status: "static_valid", credential_requirement: "none" },
  ],
});
route("/api/accounts", { state: "managed", accounts: [] });

function fullFixture() {
  route("/api/configuration", () => ({
    revision: "rev-1",
    services: [
      { service_id: "svc-alpha", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
        incarnation: "inc-a", desired_revision: 3, configured_address: "10.20.0.5:9001" },
      { service_id: "svc-beta", port: 9002, region: "eu", endpoint_ids: ["nl-ams-01"],
        incarnation: "inc-b", desired_revision: 1, configured_address: "10.20.0.6:9002" },
    ],
  }));
  route("/api/status", () => ({
    configuration_revision: "rev-1",
    services: [
      { port: 9001, service_id: "svc-alpha", desired_revision: 3, availability: "available",
        current_generation: "gen-a", fresh_for_seconds: 30, history_storage: "memory_only",
        history: [{ observed_at: NOW, availability: "available", desired_revision: 3, generation: "gen-a" }],
        incidents: [],
        last_observation: { configuration_revision: "rev-1", desired_revision: 3, generation: "gen-a",
          evidence: "passive_runtime_request", before_restart: false, observed_at: NOW, availability: "available" } },
      { port: 9002, service_id: "svc-beta", desired_revision: 1, availability: "available",
        current_generation: "gen-b", fresh_for_seconds: 30, history_storage: "memory_only",
        history: [{ observed_at: NOW, availability: "available", desired_revision: 1, generation: "gen-b" }],
        incidents: [],
        last_observation: { configuration_revision: "rev-1", desired_revision: 1, generation: "gen-b",
          evidence: "passive_runtime_request", before_restart: false, observed_at: NOW, availability: "available" } },
    ],
  }));
  route("/api/service-control", () => ({
    configuration_revision: "rev-1", runtime_binding: "configured", qualification_acquisition: "none",
    services: [
      { service_id: "svc-alpha", desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
        applied: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
        retained_intent: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
        observed: { lifecycle: "running", current_admission: "active", execution_scope: "live", observed_at: NOW },
        runtime_applied: true, operation_pending: false, cleanup_required: false },
      { service_id: "svc-beta", desired: { service_id: "svc-beta", port: 9002, endpoint_ids: ["nl-ams-01"], desired_revision: 1 },
        applied: null, retained_intent: null,
        observed: { lifecycle: "stopped", current_admission: "inactive", execution_scope: "live", observed_at: NOW },
        runtime_applied: false, operation_pending: false, cleanup_required: false },
    ],
  }));
}

function emptyFixture() {
  route("/api/configuration", () => ({ revision: "rev-2", services: [] }));
  route("/api/status", () => ({ configuration_revision: "rev-2", services: [] }));
  route("/api/service-control", () => ({
    configuration_revision: "rev-2", runtime_binding: "configured", qualification_acquisition: "none", services: [],
  }));
}

function duplicateIdFixture() {
  route("/api/configuration", () => ({
    revision: "rev-4",
    services: [
      { service_id: "svc-dup", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
        incarnation: "inc-a", desired_revision: 3, configured_address: "10.20.0.5:9001" },
      { service_id: "svc-dup", port: 9002, region: "eu", endpoint_ids: ["nl-ams-01"],
        incarnation: "inc-b", desired_revision: 1, configured_address: "10.20.0.6:9002" },
    ],
  }));
  route("/api/status", () => ({ configuration_revision: "rev-4", services: [] }));
  route("/api/service-control", () => ({
    configuration_revision: "rev-4", runtime_binding: "configured", qualification_acquisition: "none", services: [],
  }));
}

function legacyPortFixture() {
  route("/api/configuration", () => ({
    revision: "rev-5",
    services: [
      { port: 9001, region: "*", endpoint_ids: ["de-fra-01"], incarnation: "inc-a", desired_revision: 1,
        configured_address: "10.20.0.5:9001" },
      { port: 9001, region: "eu", endpoint_ids: ["nl-ams-01"], incarnation: "inc-b", desired_revision: 1,
        configured_address: "10.20.0.6:9001" },
    ],
  }));
  route("/api/status", () => ({ configuration_revision: "rev-5", services: [] }));
  route("/api/service-control", () => ({
    configuration_revision: "rev-5", runtime_binding: "configured", qualification_acquisition: "none", services: [],
  }));
}

fullFixture();
vm.runInContext(source, context, { filename: "app.js" });

function flush() { return new Promise((resolve) => setImmediate(resolve)); }
const g = (name) => vm.runInContext(name, context);
const call = (expr) => vm.runInContext(expr, context);

function railButtons() { return queryAll(document.getElementById("object-rail"), "button"); }
function railByText(label) { return railButtons().find((node) => textOf(node).trim() === label); }
function railByLabelFragment(fragment) {
  return railButtons().filter((node) => textOf(node).includes(fragment));
}
function controlService() { return document.getElementById("control-service"); }
function bodyText() { return textOf(document.getElementById("control-service-body")); }

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // =====================================================================
  // R1 — F1 ABSENCE: removal branch no longer precedes the mode guard.
  // Original scenario (original harness F1/F1b): selection -> editor mode ->
  // config emptied -> refresh. Post-fix the guard (app.js 439-448) fires first.
  // =====================================================================
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha" && controlService().hidden === false,
    "R1 setup: svc-alpha selected, scoped section visible in overview");
  call("openEditor()");
  ok(g("controlView") === "editor" && controlService().hidden === true,
    "R1 setup: editor mode hides the scoped section while the selection exists");
  emptyFixture();
  await call("refresh()");
  ok(g("controlView") === "editor", "R1: still in editor mode after stale refresh");
  ok(controlService().hidden === true,
    "R1 (F1 absence): scoped section stays HIDDEN in editor mode with a stale selection (guard first, app.js 439-448)");
  ok(bodyText() === "",
    "R1: no removal-warning body content while the guard hides the section (body cleared, 445-446)");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "R1: stale selection retained — nothing re-selected automatically");

  // Library mode: same branch ordering, same absence.
  fullFixture();
  await call("refresh()");
  railByText("svc-beta").click();
  call("openLibrary()");
  ok(g("controlView") === "library" && controlService().hidden === true,
    "R2 setup: library mode hides the scoped section while the selection exists");
  emptyFixture();
  await call("refresh()");
  ok(g("controlView") === "library", "R2: still in library mode after stale refresh");
  ok(controlService().hidden === true,
    "R2 (F1 absence): scoped section stays HIDDEN in library mode (guard first)");
  ok(g("workspaceSelection") === "saved|svc-beta",
    "R2: stale selection retained in library mode");

  // Status mode: #control hidden by the mode switch; the section itself is now
  // also hidden — no stale hidden=false state underneath (F1-j parity).
  call('workspaceSelection = "saved|svc-alpha"; showMode("status", false)');
  ok(document.getElementById("control").hidden === true && controlService().hidden === true,
    "R3 (F1 absence): status mode hides #control AND the scoped section (no stale state underneath)");

  // Warning returns ONLY on overview re-entry, with the selection preserved.
  call("backToControl()");
  ok(g("controlView") === "overview" && g("mode") === "control",
    "R4: back to overview/control");
  ok(controlService().hidden === false,
    "R4 (F1 fixed): removal warning RETURNS on overview re-entry (only there)");
  ok(bodyText().includes("no longer available") && bodyText().includes("Nothing was selected automatically"),
    "R4: explicit removal warning with no-auto-reselection statement");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "R4: selection preserved across the whole editor/library/status round trip (no auto re-selection, no clearing)");
  ok(railButtons().every((node) => node.getAttribute("aria-current") !== "true"),
    "R4: no rail entry marked current while the selection is unmatched");

  // Sanity: a VALID selection in editor mode is hidden too (guard, not staleness).
  fullFixture();
  await call("refresh()");
  railByText("svc-alpha").click();
  call("openEditor()");
  ok(controlService().hidden === true && g("workspaceSelection") === "saved|svc-alpha",
    "R5: valid selection + editor mode -> section hidden, selection intact (guard is mode-based, not staleness-based)");
  call("backToControl()");
  ok(controlService().hidden === false
    && document.getElementById("control-service-context").textContent.includes("Service context")
    && queryAll(document.getElementById("control-service-body"), "article").length === 1
    && !bodyText().includes("no longer available"),
    "R5 sanity: valid selection returns to a scoped card in overview (no false removal note)");

  // =====================================================================
  // R6 — F2 ABSENCE: rail focus survives re-render via stable presentationKey.
  // Original scenario (original harness F2): focus svc-beta chip -> refresh.
  // =====================================================================
  fullFixture();
  await call("refresh()");
  call('workspaceSelection = null; controlView = "overview"; showMode("control", false)');
  ok(g("mode") === "control" && g("controlView") === "overview", "R6 setup: control overview");
  const betaChip = railByText("svc-beta");
  ok(Boolean(betaChip), "R6 setup: svc-beta chip present");
  betaChip.focus();
  ok(document.activeElement === betaChip, "R6 setup: chip holds keyboard focus");
  await call("refresh()");
  const rebuiltBeta = railByText("svc-beta");
  ok(Boolean(rebuiltBeta) && rebuiltBeta !== betaChip,
    "R6: rail rebuilt (old chip detached — the original defect's trigger still occurs)");
  ok(document.activeElement === rebuiltBeta,
    "R6 (F2 absence): keyboard focus RESTORED to the rebuilt chip by presentationKey, not dropped to <body>");
  ok(rebuiltBeta.dataset.presentationKey === "saved|svc-beta",
    "R6: restored via the stable key (saved|svc-beta), not by position or label luck");

  // aria-current state persists across the re-render for the selection.
  railByText("svc-alpha").click();
  await call("refresh()");
  const alphaChip = railByText("svc-alpha");
  ok(alphaChip.getAttribute("aria-current") === "true",
    "R7: selected chip keeps aria-current=true across re-render");
  ok(railByText("Overview").getAttribute("aria-current") !== "true",
    "R7: Overview loses current while a service is selected");

  // R8 — F2: focus OUTSIDE the rail is never stolen by a re-render.
  document.getElementById("token").focus();
  await call("refresh()");
  ok(document.activeElement === document.getElementById("token"),
    "R8 (F2 absence): focus outside the rail (token field) is not stolen by rail re-render");

  // R9 — F2: modal focus is not stolen (dialog open, focus inside modal).
  const dialog = document.getElementById("settings-dialog");
  dialog.open = true;
  const modalButton = document.createElement("button");
  dialog.append(modalButton);
  modalButton.focus();
  ok(document.activeElement === modalButton && dialog.contains(document.activeElement),
    "R9 setup: focus inside the open modal");
  await call("refresh()");
  ok(document.activeElement === modalButton,
    "R9 (F2 absence): rail re-render does not steal focus from an open modal");
  document.getElementById("settings-dialog").open = false;

  // R10 — F2: busy state does not corrupt rendering; rail actions stay blocked.
  // Contract while busy: every newly built control is disabled (button() sets
  // node.disabled = busy, app.js 91), so focus can NEVER land on a disabled
  // chip — the restore block (422-427) targets only enabled controls, and
  // disabled elements are not focusable in real browsers. Focus may rest on
  // <body> during the transient busy window; that is busy gating, not an F2
  // focus-loss regression (F2's scenario is the non-busy rebuild, R6).
  call("setBusy(true)");
  call("workspaceSelection = null; renderWorkspace()");
  railByText("svc-beta").focus();
  ok(document.activeElement === railByText("svc-beta"),
    "R10 setup: chip focused before the busy render");
  await call("renderObjectRail()");
  ok(document.activeElement !== railByText("svc-beta") || railByText("svc-beta").disabled === false,
    "R10 (busy contract): focus is NEVER left on a disabled chip — either restored to an enabled target or released");
  ok(railByText("svc-beta").disabled === true,
    "R10 (busy contract): rail chips rebuilt during busy are disabled (button(), app.js 91)");
  railByText("Providers").click();
  ok(document.getElementById("settings-dialog").open !== true, "R10: busy blocks Providers rail entry");
  railByText("VPN library").click();
  ok(g("controlView") !== "library", "R10: busy blocks VPN library rail entry");
  railByText("Service status & history").click();
  ok(g("mode") === "control", "R10: busy blocks status-mode rail entry");
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === null,
    "R10 (F2 busy): busy blocks a NEW selection (no binding while busy; selectWorkspaceObject guard app.js 355)");
  call("setBusy(false)");

  // R11 — F2: deleted selected identity falls back to Overview, never <body>.
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "R11 setup: svc-alpha selected (busy cleared, selection works)");
  const alphaChipBefore = railByText("svc-alpha");
  alphaChipBefore.focus();
  ok(document.activeElement === alphaChipBefore, "R11 setup: alpha chip focused");
  emptyFixture();
  await call("refresh()");
  ok(document.activeElement === railByText("Overview"),
    "R11 (F2 absence): removed rail identity falls back to Overview focus (restored || overview, app.js 422-427), never <body>");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "R11: stale selection retained for the explicit overview note (no auto re-selection)");
  ok(bodyText().includes("no longer available"),
    "R11: the removal note is present in overview after the fallback (F1 path intact)");

  // =====================================================================
  // R12 — F3 ABSENCE: duplicate saved ids fail closed, no wrong-object binding.
  // Original scenario (original harness F3): out-of-band duplicate service_id.
  // =====================================================================
  duplicateIdFixture();
  await call("refresh()");
  // Clear the stale R11 selection so the F3 assertions observe the duplicate-id
  // state itself, not the removal-note path from the prior fixture.
  call("workspaceSelection = null; renderWorkspace()");
  ok(g("workspaceSelection") === null && controlService().hidden === true,
    "R12 setup: no selection, scoped section hidden");
  const dupChips = railButtons().filter((node) => textOf(node).trim() === "svc-dup");
  ok(dupChips.length === 2, "R12 setup: two identically-labelled svc-dup chips rendered (discoverable, not hidden)");
  ok(dupChips.every((node) => node.disabled === true),
    "R12 (F3 absence): duplicate saved chips are DISABLED — no first-match binding exists");
  ok(dupChips.every((node) => node.getAttribute("aria-current") !== "true"),
    "R12 (F3 absence): neither duplicate chip is marked current (no duplicated aria-current)");
  ok(railButtons().filter((node) => node.getAttribute("aria-current") === "true").length === 1
    && railByText("Overview").getAttribute("aria-current") === "true",
    "R12: with no selection, only Overview is current");
  dupChips[1].click();
  dupChips[0].click();
  ok(g("workspaceSelection") === null,
    "R12 (F3 absence): clicking either duplicate never binds a selection (no wrong-object first-match)");
  ok(controlService().hidden === true && queryAll(document.getElementById("control-service-body"), "article").length === 0,
    "R12: no scoped card renders for an ambiguous identity (scoped section stays hidden)");
  // Reason discoverability: title + aria-label carry the explicit reason.
  ok(dupChips.every((node) => (node.title || "").includes("ambiguous") && (node.title || "").includes("duplicate service id")),
    "R12 (F3 reason): title tooltip carries the explicit duplicate-id reason");
  ok(dupChips.every((node) => (node.getAttribute("aria-label") || "").includes("ambiguous")
    && (node.getAttribute("aria-label") || "").includes("duplicate service id")),
    "R12 (F3 reason): aria-label carries the same explicit reason (screen-reader discoverable)");
  // Informational (not asserted as a defect): the visible label is the service id;
  // the reason is attribute-borne (title/aria-label), not permanent visible text.
  console.log(`info R12: duplicate chip visible label = "${textOf(dupChips[0]).trim()}"; reason lives in title/aria-label (hover/AT), not in label text`);

  // R13 — F3: runtime duplicate ids fail closed at the key level (unit seam).
  // servicePresentations dedupes runtime rows by service_id, so the runtime
  // duplicate branch is reached through selectionKeys directly (pure function).
  const runtimeKeys = call("selectionKeys([{service:{service_id:'svc-x',runtimeOnly:true,port:1}},{service:{service_id:'svc-x',runtimeOnly:true,port:2}}])");
  ok(Array.isArray(runtimeKeys) && runtimeKeys.length === 2 && runtimeKeys.every((key) => key === null),
    "R13 (F3 absence): duplicate runtime ids produce null keys (fail closed, no runtime| binding)");
  // Namespaced identities are distinct by design (saved| vs runtime| vs legacy|).
  const mixedKeys = call("selectionKeys([{service:{service_id:'svc-x'}},{service:{service_id:'svc-x',runtimeOnly:true,port:2}}])");
  ok(mixedKeys[0] === "saved|svc-x" && mixedKeys[1] === "runtime|svc-x",
    "R13: saved/runtime same-id strings are distinct identities (namespaced keys; unreachable via servicePresentations anyway)");
  // Legacy duplicate-port rule preserved (visible reason in the label itself).
  legacyPortFixture();
  await call("refresh()");
  const legacyChips = railByLabelFragment("identity ambiguous");
  ok(legacyChips.length === 2 && legacyChips.every((node) => node.disabled === true),
    "R13 (legacy preserved): duplicate anonymous ports stay disabled with a VISIBLE 'identity ambiguous' label");
  legacyChips[0].click();
  ok(g("workspaceSelection") === null,
    "R13: legacy ambiguous chips are not selectable (no first-match)");

  // R14 — sanity: unique saved id selection unchanged (repair did not over-reach).
  fullFixture();
  await call("refresh()");
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "R14: unique saved id still selects normally");
  ok(controlService().hidden === false && queryAll(document.getElementById("control-service-body"), "article").length === 1,
    "R14: scoped card renders for the unique selection");

  // =====================================================================
  // R15 — F2/F1 sign-out: no stale rail/selection state after sign-out.
  // =====================================================================
  railByText("svc-beta").focus();
  call("signedOut('logout')");
  ok(document.getElementById("object-rail").hidden === true,
    "R15 (F2 absence): rail hidden after signed-out (no stale session-derived entries)");
  ok(g("workspaceSelection") === null,
    "R15 (F1 absence): selection cleared on sign-out (workspaceSelection = null, app.js 175)");
  ok(!document.getElementById("object-rail").contains(document.activeElement),
    "R15: no stale rail focus after signed-out (focus moved off the rail)");
  ok(controlService().hidden === true,
    "R15: scoped section hidden after signed-out");
  ok(document.activeElement === document.getElementById("token"),
    "R15: focus lands on the login token field, not on a detached rail node");

  console.log(`\n${checks - failures}/${checks} regression assertions passed; failures: ${failures}`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("harness error:", error);
  process.exit(1);
});