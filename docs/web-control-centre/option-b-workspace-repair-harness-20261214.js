// Option B workspace repair — per-gate behavioral counterexamples (2026-12-14).
// Producer-owned companion to the independent review:
// docs/web-control-centre/option-b-workspace-independent-20261214.md.
// Each gate below asserts the CORRECTED invariant. Run against the current
// (post-repair) app.js they must all pass (GREEN); run with --prefix the
// in-memory reconstruction of the pre-fix source makes the F1/F2/F3 gates fail
// (RED) — genuine failing-run evidence, not counts.
//
// Run:
//   node docs/web-control-centre/option-b-workspace-repair-harness-20261214.js
//   node docs/web-control-centre/option-b-workspace-repair-harness-20261214.js --prefix
// Exit 0 = harness ran; every printed FAIL line is a gate that did not hold.
// Stub pattern mirrors the producer 63-assertion harness and the reviewer
// counterexample harness (detached-subtree focus-drop seam included).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.join(repo, "src", "nexus", "management", "static", "app.js");
const prefixMode = process.argv.includes("--prefix");
let source = fs.readFileSync(appPath, "utf8");

// The working tree is CRLF; harness literals are LF. Normalize the edit pairs
// to the source's dominant EOL so matching is exact (prefix mode is
// in-memory only; the on-disk file is never rewritten).
const eol = source.includes("\r\n") ? "\r\n" : "\n";
const toSourceEol = (text) => text.replace(/\r\n/g, "\n").replace(/\n/g, eol);

// --prefix: reconstruct the pre-repair source exactly (the three edits that the
// repair changed, reversed). Fails loudly if any replacement no longer matches.
const PREFIX_EDITS = [
  [
`function selectionKeys(presentations) {
  const anonymousPorts = new Map();
  const identityCounts = new Map();
  for (const {service} of presentations) {
    if (!service.service_id && !service.runtimeOnly) {
      anonymousPorts.set(service.port, (anonymousPorts.get(service.port) || 0) + 1);
    }
    const identity = service.runtimeOnly ? \`runtime|\${service.service_id}\`
      : service.service_id ? \`saved|\${service.service_id}\` : null;
    if (identity) identityCounts.set(identity, (identityCounts.get(identity) || 0) + 1);
  }
  return presentations.map(({service}) => {
    // Uniqueness covers saved and runtime ids too: an out-of-band duplicate
    // service_id makes every matching entry ambiguous — no chip is current,
    // no first-match binding exists, and the entry is disabled with an
    // explicit reason (the same rule as duplicate anonymous ports).
    const identity = service.runtimeOnly ? \`runtime|\${service.service_id}\`
      : service.service_id ? \`saved|\${service.service_id}\` : null;
    if (identity && identityCounts.get(identity) > 1) return null;
    if (service.runtimeOnly) return \`runtime|\${service.service_id}\`;
    if (service.service_id) return \`saved|\${service.service_id}\`;
    return anonymousPorts.get(service.port) === 1 ? \`legacy|\${service.port}\` : null;
  });
}`,
`function selectionKeys(presentations) {
  const anonymousPorts = new Map();
  for (const {service} of presentations) {
    if (!service.service_id && !service.runtimeOnly) {
      anonymousPorts.set(service.port, (anonymousPorts.get(service.port) || 0) + 1);
    }
  }
  return presentations.map(({service}) => {
    if (service.runtimeOnly) return \`runtime|\${service.service_id}\`;
    if (service.service_id) return \`saved|\${service.service_id}\`;
    return anonymousPorts.get(service.port) === 1 ? \`legacy|\${service.port}\` : null;
  });
}`,
  ],
  [
`    if (key === null) {
      // Ambiguous identity: shown for discovery, never selectable, because no
      // stable binding exists (mirrors the existing uniqueness rule).
      if (service.service_id || service.runtimeOnly) {
        const node = railButton(service.service_id, () => {}, "globe", false);
        node.disabled = true;
        const reason = service.runtimeOnly
          ? "Runtime identity ambiguous — duplicate runtime service id; disabled"
          : "Service identity ambiguous — duplicate service id; disabled";
        node.title = reason;
        node.setAttribute("aria-label", reason);
        rail.append(node);
      } else {
        const node = railButton(\`Legacy listener \${service.port} — identity ambiguous\`, () => {}, "globe", false);
        node.disabled = true;
        rail.append(node);
      }
      continue;
    }
    const chip = railButton(service.service_id || \`Legacy listener \${service.port}\`,
      () => selectWorkspaceObject(key), "globe",
      mode === "control" && controlView === "overview" && workspaceSelection === key);
    chip.dataset.presentationKey = key;
    rail.append(chip);`,
`    if (key === null) {
      // Ambiguous identity: shown for discovery, never selectable, because no
      // stable binding exists (mirrors the existing uniqueness rule).
      const node = railButton(\`Legacy listener \${service.port} — identity ambiguous\`, () => {}, "globe", false);
      node.disabled = true;
      rail.append(node);
      continue;
    }
    rail.append(railButton(service.service_id || \`Legacy listener \${service.port}\`,
      () => selectWorkspaceObject(key), "globe",
      mode === "control" && controlView === "overview" && workspaceSelection === key));`,
  ],
  [
`  const rail = $("object-rail");
  // Capture focus before rebuild: if it is inside the rail, restore the
  // matching control by presentation key (the scoped-body/service pattern).
  // Never steal focus from outside the rail; never leave it on <body> when a
  // fallback exists.
  const focused = rail.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = focused?.dataset.presentationKey;
  rail.replaceChildren();
  rail.hidden = !session;
  if (!session) return;
  const overview = railButton("Overview", () => selectWorkspaceObject(null), "globe",
    mode === "control" && controlView === "overview" && !workspaceSelection);
  overview.dataset.presentationKey = "overview";
  rail.append(overview);`,
`  const rail = $("object-rail");
  rail.replaceChildren();
  rail.hidden = !session;
  if (!session) return;
  rail.append(railButton("Overview", () => selectWorkspaceObject(null), "globe",
    mode === "control" && controlView === "overview" && !workspaceSelection));`,
  ],
  [
`  const status = railButton("Service status & history", () => showMode("status", true), "monitor",
    mode === "status");
  status.dataset.presentationKey = "status-mode";
  rail.append(status);
  if (focusKey) {
    const restored = [...rail.querySelectorAll("button")].find((node) =>
      node.dataset.presentationKey === focusKey && !node.disabled);
    const target = restored || overview;
    if (target && !target.disabled) target.focus({preventScroll: true});
  }
}
function renderScopedService() {`,
`  rail.append(railButton("Service status & history", () => showMode("status", true), "monitor",
    mode === "status"));
}
function renderScopedService() {`,
  ],
  [
`  $("services").hidden = Boolean(selected);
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
  if (workspaceSelection && !selected) {`,
`  $("services").hidden = Boolean(selected);
  if (workspaceSelection && !selected) {`,
  ],
  [
`    return;
  }
  if (!selected) {
    section.hidden = true;
    body.replaceChildren();
    $("control-service-context").textContent = "";
    return;
  }
  section.hidden = false;`,
`    return;
  }
  if (!selected || controlView !== "overview" || mode !== "control") {
    section.hidden = true;
    body.replaceChildren();
    $("control-service-context").textContent = "";
    return;
  }
  section.hidden = false;`,
  ],
];
if (prefixMode) {
  for (const [index, [after, before]] of PREFIX_EDITS.entries()) {
    const afterText = toSourceEol(after);
    if (!source.includes(afterText)) {
      console.error(`--prefix reconstruction failed: edit ${index} post-repair text not found in ${appPath}`);
      process.exit(2);
    }
    source = source.replace(afterText, () => toSourceEol(before));
  }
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
    type: "",
    id: "",
    className: "",
    textContent: "",
    returnValue: "",
    title: "",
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
      if (!seen.has(node.uid)) {
        seen.add(node.uid);
        if (matchesSimple(node, group)) result.push(node);
      }
    }
  }
  return result;
}

const byId = new Map();
function elementById(id) {
  if (!byId.has(id)) byId.set(id, makeElement("div"));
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
        history: [], incidents: [],
        last_observation: { configuration_revision: "rev-1", desired_revision: 3, generation: "gen-a",
          evidence: "passive_runtime_request", before_restart: false, observed_at: NOW, availability: "available" } },
      { port: 9002, service_id: "svc-beta", desired_revision: 1, availability: "available",
        current_generation: "gen-b", fresh_for_seconds: 30, history_storage: "memory_only",
        history: [], incidents: [],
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
vm.runInContext(source, context, { filename: prefixMode ? "app.js(prefix)" : "app.js" });

function flush() { return new Promise((resolve) => setImmediate(resolve)); }
const g = (name) => vm.runInContext(name, context);
const call = (expr) => vm.runInContext(expr, context);

function railButtons() { return queryAll(document.getElementById("object-rail"), "button"); }
function railByText(label) { return railButtons().find((node) => textOf(node).trim() === label); }

let failures = 0;
let checks = 0;
function ok(condition, label) {
  checks += 1;
  if (!condition) { failures += 1; console.log(`FAIL ${label}`); }
  else console.log(`pass ${label}`);
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // ---------------------------------------------------------------- F1 gates
  // Guard-before-removal: the scoped section stays hidden in editor/library
  // mode even when the selection went stale; the stale key is retained and the
  // note returns only on overview re-entry; nothing is re-selected.
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "F1 setup: svc-alpha selected");
  call("openEditor()");
  emptyFixture();
  await call("refresh()");
  ok(g("controlView") === "editor", "F1: still in editor mode after stale refresh");
  ok(document.getElementById("control-service").hidden === true,
    "F1-a: scoped section hidden in editor mode with stale selection (guard first)");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "F1-b: stale selection retained, nothing re-selected automatically");
  ok(textOf(document.getElementById("control-service-body")) === "",
    "F1-c: no removal warning body content while the guard hides the section");
  call("backToControl()");
  ok(g("controlView") === "overview", "F1-d: editor-back returns to overview");
  ok(document.getElementById("control-service").hidden === false,
    "F1-e: removal note returns on overview re-entry with stale key retained");
  ok(textOf(document.getElementById("control-service-body")).includes("no longer available"),
    "F1-f: explicit removal warning present on overview");
  ok(textOf(document.getElementById("control-service-body")).includes("Nothing was selected automatically"),
    "F1-g: no-auto-reselection stated");

  // Same guard for library mode.
  call("openLibrary()");
  ok(g("controlView") === "library" && document.getElementById("control-service").hidden === true,
    "F1-h: library mode hides the scoped section with stale selection");
  emptyFixture();
  await call("refresh()");
  ok(document.getElementById("control-service").hidden === true,
    "F1-i: library mode stays hidden after stale refresh (guard first)");
  // Status mode: #control is hidden by the mode switch; the section itself is
  // now hidden too (no stale hidden=false state underneath).
  call('workspaceSelection = "saved|svc-alpha"; showMode("status", false)');
  ok(document.getElementById("control").hidden === true
    && document.getElementById("control-service").hidden === true,
    "F1-j: status mode hides #control and the scoped section (no stale state)");

  // ---------------------------------------------------------------- F2 gates
  // Rail focus capture/restore: keyboard focus inside the rail survives a
  // re-render; focus outside the rail is never stolen; a removed/disabled
  // identity falls back to Overview, never <body>; signed-out leaves no rail
  // focus.
  fullFixture();
  await call("refresh()");
  call('workspaceSelection = null; controlView = "overview"; showMode("control", false)');
  const betaChip = railByText("svc-beta");
  ok(Boolean(betaChip), "F2 setup: svc-beta chip present");
  // The rail lives inside the quick-switch disclosure and its chips are only
  // focusable while the disclosure is open (focus restore is gated on it in
  // renderObjectRail). The stub DOM defaults to closed, so open it explicitly
  // before modelling keyboard focus; production opens it from the summary
  // control and the harness drives state directly (same mechanism as F3).
  document.getElementById("workspace-shortcuts").open = true;
  betaChip.focus();
  ok(document.activeElement === betaChip, "F2 setup: chip holds keyboard focus");
  await call("refresh()");
  const rebuiltBeta = railByText("svc-beta");
  ok(Boolean(rebuiltBeta) && rebuiltBeta !== betaChip, "F2-a: rail rebuilt (old chip detached)");
  ok(document.activeElement === rebuiltBeta,
    "F2-b: keyboard focus restored to the rebuilt chip (presentationKey), not <body>");
  ok(document.getElementById("workspace-shortcuts").open === true,
    "F2-a2: disclosure stays open through the rebuild refresh");

  // Focus outside the rail is not stolen by a re-render.
  document.getElementById("token").focus();
  await call("refresh()");
  ok(document.activeElement === document.getElementById("token"),
    "F2-c: focus outside the rail is never stolen by re-render");

  // Removed identity falls back to Overview, never <body>.
  ok(document.getElementById("workspace-shortcuts").open === true,
    "F2-c2: disclosure still open before the alpha focus leg");
  const alphaChip = railByText("svc-alpha");
  alphaChip.focus();
  ok(document.activeElement === alphaChip, "F2 setup: alpha chip focused");
  emptyFixture();
  await call("refresh()");
  ok(document.activeElement === railByText("Overview"),
    "F2-d: removed rail identity falls back to Overview focus, never <body>");

  // Negative counterexample: with the disclosure closed, a rebuild never
  // restores focus into the hidden rail. Model the stale chip focus first,
  // close the disclosure, then re-render the rail directly.
  fullFixture();
  await call("refresh()");
  const staleBeta = railByText("svc-beta");
  ok(Boolean(staleBeta), "F2-g setup: svc-beta chip present for closed-disclosure rebuild");
  staleBeta.focus();
  document.getElementById("workspace-shortcuts").open = false;
  call("renderObjectRail()");
  const closedRebuild = railByText("svc-beta");
  ok(Boolean(closedRebuild) && closedRebuild !== staleBeta,
    "F2-g: rail rebuilt while the disclosure stays closed");
  ok(document.activeElement !== closedRebuild
    && !document.getElementById("object-rail").contains(document.activeElement),
    "F2-h: closed disclosure never restores hidden rail focus on rebuild");

  // Signed out: rail hidden, no stale rail focus.
  call("signedOut()");
  ok(document.getElementById("object-rail").hidden === true, "F2-e: rail hidden after signed-out");
  ok(document.activeElement !== betaChip && document.activeElement !== alphaChip,
    "F2-f: no stale rail focus after signed-out");

  // ---------------------------------------------------------------- F3 gates
  // Saved/runtime id uniqueness: duplicate saved ids render disabled chips
  // with an explicit reason, never duplicate aria-current, never a selection
  // binding; runtime ids are covered by the same count.
  // F3 needs a live session again; fixtures drive state directly (the same
  // mechanism the reviewer harness uses for workspaceSelection).
  call('session = "sess-fixture";');
  duplicateIdFixture();
  await call("refresh()");
  const dupChips = railButtons().filter((node) => textOf(node).trim() === "svc-dup");
  ok(dupChips.length === 2, "F3 setup: two svc-dup chips rendered");
  ok(dupChips.every((node) => node.disabled === true),
    "F3-a: duplicate saved ids render disabled (no first-match binding)");
  ok(dupChips.every((node) => (node.title || "").includes("ambiguous")
    || (node.getAttribute("aria-label") || "").includes("ambiguous")),
    "F3-b: disabled chips carry an explicit ambiguity reason");
  dupChips[1].click();
  ok(g("workspaceSelection") === null,
    "F3-d: clicking a disabled duplicate chip never selects (no first-match binding)");
  ok(railButtons().filter((node) => node.getAttribute("aria-current") === "true").length === 1
    && railByText("Overview").getAttribute("aria-current") === "true",
    "F3-c: no duplicated aria-current after the click; only Overview is current");
  ok(call("selectionKeys([{service:{service_id:'svc-x',runtimeOnly:true}},{service:{service_id:'svc-x',runtimeOnly:true}}])")
    .every((key) => key === null),
    "F3-e: runtime duplicate ids also fail closed (null keys)");

  // Preserved: legacy duplicate ports keep the label-based ambiguity rule.
  legacyPortFixture();
  await call("refresh()");
  const legacyChips = railButtons().filter((node) => textOf(node).includes("identity ambiguous"));
  ok(legacyChips.length === 2 && legacyChips.every((node) => node.disabled === true),
    "F3-f: legacy duplicate-port ambiguity rule preserved (disabled, labelled)");

  // Preserved: unique saved id still selects normally.
  fullFixture();
  await call("refresh()");
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "F3-g: unique saved id selection unchanged");
  ok(document.getElementById("control-service").hidden === false,
    "F3-h: unique selection renders the scoped section");

  console.log(`\n${checks - failures}/${checks} gate assertions passed; failures: ${failures}`);
  console.log(prefixMode ? "MODE: --prefix (pre-repair reconstruction)" : "MODE: current (post-repair)");
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error(error);
  process.exit(1);
});