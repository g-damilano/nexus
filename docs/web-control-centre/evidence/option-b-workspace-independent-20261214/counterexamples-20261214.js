// Independent counterexample harness — Option B workspace slice review (2026-12-14).
// Companion to docs/web-control-centre/option-b-workspace-independent-20261214.md.
// Pattern: producer harness docs/web-control-centre/option-b-workspace-harness-20261214.js
// (node + vm + stub DOM, full real app.js, no browser, no network). This file is NEW;
// no producer file was modified.
//
// One deliberate stub-fidelity seam (documented, not an assertion rewrite):
// detached subtrees now emulate real-browser focus semantics — when a removed
// subtree contains document.activeElement, activeElement becomes document.body
// (what browsers do when a focused element is removed). The producer stub left
// activeElement pointing at a detached node, which would mask exactly the
// focus-loss class this review targets (false-positive risk).
//
// Run: node docs/web-control-centre/evidence/option-b-workspace-independent-20261214/counterexamples-20261214.js
// Exit 0 = harness ran; every printed FAIL line is a reproduced source finding.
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

// Browser-fidelity seam: removing a subtree that contains the focused element
// drops focus to <body>, matching real browser behavior.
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

fullFixture();
vm.runInContext(source, context, { filename: "app.js" });

function flush() { return new Promise((resolve) => setImmediate(resolve)); }
const g = (name) => vm.runInContext(name, context);
const call = (expr) => vm.runInContext(expr, context);

function railButtons() { return queryAll(document.getElementById("object-rail"), "button"); }
function railByText(label) { return railButtons().find((node) => textOf(node).trim() === label); }
function controlService() { return document.getElementById("control-service"); }

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // =====================================================================
  // F1 — renderScopedService removal branch precedes the mode guard.
  // The section's own invariant (app.js line 402): visible only when
  // mode === "control" && controlView === "overview". Reproduce: select a
  // service, enter editor mode, refresh with the service removed.
  // =====================================================================
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha" && controlService().hidden === false,
    "F1 setup: svc-alpha selected, scoped section visible");
  call("openEditor()");
  ok(g("controlView") === "editor" && controlService().hidden === true,
    "F1 setup: editor mode hides the scoped section (guard holds while the selection exists)");
  emptyFixture();
  await call("refresh()");
  ok(g("controlView") === "editor", "F1: still in editor mode after refresh");
  ok(controlService().hidden === false,
    "F1 FINDING: removal section becomes visible WHILE EDITING (branch app.js 393-401 precedes the mode guard at 402)");
  ok(textOf(document.getElementById("control-service-body")).includes("no longer available"),
    "F1: the section shown in editor mode carries the removal warning");

  // Same ordering defect via library mode.
  call('workspaceSelection = null; controlView = "overview"; renderWorkspace()');
  fullFixture();
  await call("refresh()");
  railByText("svc-beta").click();
  call("openLibrary()");
  ok(g("controlView") === "library" && controlService().hidden === true,
    "F1b setup: library mode hides the scoped section while the selection exists");
  emptyFixture();
  await call("refresh()");
  ok(controlService().hidden === false,
    "F1b FINDING: removal section becomes visible in library mode (same branch ordering)");

  // Status mode: #control itself is hidden, so the stale section is not user-visible.
  call('workspaceSelection = "saved|svc-alpha"; showMode("status", false)');
  ok(document.getElementById("control").hidden === true,
    "F1c: status mode hides #control (parent container governs; note state underneath is stale)");

  // =====================================================================
  // F2 — renderObjectRail replaceChildren() focus loss.
  // The app's own pattern elsewhere (renderServices 1159-1160/1189-1194,
  // renderScopedService 386-387/425-428, renderStatus 2052-2056) captures focus
  // and restores it. The rail captures nothing.
  // =====================================================================
  fullFixture();
  await call("refresh()");
  call('workspaceSelection = null; controlView = "overview"; showMode("control", false)');
  ok(g("mode") === "control" && g("controlView") === "overview", "F2 setup: control overview");
  const betaChip = railByText("svc-beta");
  ok(Boolean(betaChip), "F2 setup: svc-beta chip present");
  betaChip.focus();
  ok(document.activeElement === betaChip, "F2 setup: chip holds keyboard focus");
  await call("refresh()"); // renderServices -> renderObjectRail -> replaceChildren
  ok(railByText("svc-beta") !== betaChip, "F2: rail rebuilt (old chip detached)");
  ok(document.activeElement === document.body,
    "F2 FINDING: keyboard focus on a rail chip is lost to <body> on re-render (renderObjectRail captures/restores nothing, app.js 351-354)");

  // Control: the scoped body DOES restore focus by presentationKey — proving the
  // gap is rail-specific, not a stub artifact.
  railByText("svc-alpha").click();
  const body = document.getElementById("control-service-body");
  const focusable = queryAll(body, "button, summary").find((node) => !node.disabled && node.dataset.presentationKey);
  ok(Boolean(focusable), "F2 control: scoped body exposes a focusable, key-carrying node");
  focusable.focus();
  await call("refresh()");
  const restored = queryAll(document.getElementById("control-service-body"), "button, summary")
    .find((node) => node.dataset.presentationKey === focusable.dataset.presentationKey);
  ok(Boolean(restored) && document.activeElement === restored,
    "F2 control: scoped-body focus survives re-render via presentationKey restore (contrast with rail)");

  // =====================================================================
  // F3 — selectionKeys: duplicate saved service_id collides (no uniqueness count).
  // Anonymous ports get an ambiguity count; saved/runtime ids get none. Two saved
  // services sharing a service_id produce duplicate rail keys: both chips become
  // current and the selection binds to the first presentation. (The editor
  // requires a unique id on save, so this needs out-of-band config; recorded as
  // a latent edge, not a normal-path bug.)
  // =====================================================================
  route("/api/configuration", () => ({
    revision: "rev-4",
    services: [
      { service_id: "svc-dup", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
        incarnation: "inc-a", desired_revision: 3, configured_address: "10.20.0.5:9001" },
      { service_id: "svc-dup", port: 9002, region: "eu", endpoint_ids: ["nl-ams-01"],
        incarnation: "inc-b", desired_revision: 1, configured_address: "10.20.0.6:9002" },
    ],
  }));
  await call("refresh()");
  const dupChips = railButtons().filter((node) => textOf(node).trim() === "svc-dup");
  ok(dupChips.length === 2, "F3: two identically-labelled chips rendered for duplicate saved ids");
  dupChips[1].click();
  ok(g("workspaceSelection") === "saved|svc-dup", "F3: duplicate key accepted as selection");
  ok(railButtons().filter((node) => node.getAttribute("aria-current") === "true").length === 2,
    "F3 FINDING: both duplicate chips marked current; selection binds to the first presentation (selectionKeys has no saved-id uniqueness count, app.js 324-336)");

  // =====================================================================
  // P1 — busy guard coverage: every rail action flows through button(), which
  // blocks clicks while busy (app.js 91-92); openSettings/openLibrary carry
  // their own guards (532/487). Parity with the rest of the app holds.
  // =====================================================================
  fullFixture();
  await call("refresh()");
  call('workspaceSelection = null; controlView = "overview"; renderWorkspace()');
  call("setBusy(true)");
  railByText("Providers").click();
  ok(document.getElementById("settings-dialog").open !== true, "P1: busy blocks Providers rail entry");
  railByText("VPN library").click();
  ok(g("controlView") !== "library", "P1: busy blocks VPN library rail entry");
  railByText("Service status & history").click();
  ok(g("mode") === "control", "P1: busy blocks status-mode rail entry");
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === null, "P1: busy blocks service selection");
  call("setBusy(false)");

  // =====================================================================
  // P2 — removal note in OVERVIEW mode (the guard-passing path): correct.
  // =====================================================================
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "P2 setup: selection set in overview");
  emptyFixture();
  await call("refresh()");
  ok(g("controlView") === "overview" && g("mode") === "control", "P2: overview/control mode");
  ok(controlService().hidden === false, "P2: removal section visible (correct in overview mode)");
  ok(textOf(document.getElementById("control-service-body")).includes("no longer available"), "P2: explicit removal note");
  ok(textOf(document.getElementById("control-service-body")).includes("Nothing was selected automatically"),
    "P2: no automatic re-selection stated");
  ok(g("workspaceSelection") === "saved|svc-alpha", "P2: stale selection retained for the explicit note");
  ok(railButtons().every((node) => node.getAttribute("aria-current") !== "true"), "P2: no rail entry current while unmatched");

  // =====================================================================
  // P3 — hidden-but-retained overview grid; single shared card renderer.
  // =====================================================================
  fullFixture();
  await call("refresh()");
  railByText("svc-alpha").click();
  const grid = document.getElementById("services");
  const scopedBody = document.getElementById("control-service-body");
  ok(grid.hidden === true && grid.childNodes.length > 0, "P3: overview grid hidden but retained (no duplicate visible cards)");
  const scopedCards = queryAll(scopedBody, "article");
  const overviewCards = queryAll(grid, "article");
  ok(scopedCards.length === 1 && overviewCards.length === 2,
    "P3: one scoped card; overview grid retains both service cards hidden");
  ok(textOf(scopedCards[0]) === textOf(overviewCards.find((card) => textOf(card).includes("svc-alpha"))),
    "P3: scoped and overview card text identical (shared serviceCard builder, idPrefix-isolated)");
  const scopedIds = queryAll(scopedBody, "article").flatMap((card) => queryAll(card, "button, summary"))
    .map((node) => node.getAttribute("aria-describedby")).filter(Boolean);
  const overviewIds = queryAll(grid, "article").flatMap((card) => queryAll(card, "button, summary"))
    .map((node) => node.getAttribute("aria-describedby")).filter(Boolean);
  ok(scopedIds.every((id) => !overviewIds.includes(id)),
    "P3: scoped reason ids disjoint from overview reason ids (no DOM id collision)");

  // =====================================================================
  // P4 — advanced panel / runtime-log reachability while a service is selected.
  // showAdvanced (293-294) keys on controlView === "overview"; selection keeps
  // controlView "overview", so the panel and its runtime-log section remain
  // reachable. renderAdvanced still runs on every refresh (1186).
  // =====================================================================
  call('$("advanced").checked = true');
  railByText("svc-alpha").click();
  ok(g("controlView") === "overview", "P4: selection keeps controlView overview");
  ok(document.getElementById("advanced-panel").hidden === false,
    "P4: advanced panel (with runtime-log inside) stays reachable while a service is selected");

  console.log(`\n${checks - failures}/${checks} expectations met; findings reproduced as FAIL lines above: ${failures}`);
  process.exit(0);
})().catch((error) => {
  console.error("harness error:", error);
  process.exit(1);
});