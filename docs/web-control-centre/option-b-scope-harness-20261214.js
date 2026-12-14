// Option B display-scope behavioral replay harness — offline only.
// Evidence artifact for docs/web-control-centre/option-b-scope-receipt-20261214.md.
// Target behavior: ONE object context at a time. While a workspace selection is
// active, the global "Your services" collection region (#services-collection:
// heading row + library/Add buttons + #services grid) must be hidden as a whole
// display unit, so no orphaned global heading/list appears under the scoped
// selected-service view. Removed/ambiguous selections must keep exactly the
// scoped warning and nothing else selected or re-listed as current.
// Pattern: docs/web-control-centre/option-b-workspace-harness-20261214.js
// (node + vm + stub DOM, full packaged app.js, no browser, no network).
// Run: node docs/web-control-centre/option-b-scope-harness-20261214.js
// Exit 0 = every assertion passed; exit 1 = assertion failure or harness error.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.join(repo, "src", "nexus", "management", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");

let failures = 0;
let checks = 0;
function ok(condition, label) {
  checks += 1;
  if (!condition) {
    failures += 1;
    console.log(`FAIL ${label}`);
  } else {
    console.log(`pass ${label}`);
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
    required: false,
    type: "",
    id: "",
    className: "",
    textContent: "",
    returnValue: "",
    uid: `el${++elementCount}`,
    append(...children) {
      for (const child of children) {
        if (child.parentNode) child.parentNode.removeChild(child);
        child.parentNode = this;
        this.childNodes.push(child);
      }
    },
    replaceChildren(...children) {
      for (const child of this.childNodes) child.parentNode = null;
      this.childNodes = [];
      this.append(...children);
    },
    removeChild(child) {
      const index = this.childNodes.indexOf(child);
      if (index >= 0) this.childNodes.splice(index, 1);
      child.parentNode = null;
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
    click() {
      const list = this.listeners.get("click") || [];
      for (const handler of list) handler({ target: this, preventDefault() {} });
    },
    reset() { this.value = ""; },
    getClientRects() { return [{}]; },
    showModal() { this.open = true; },
    close(value) { this.open = false; if (value !== undefined) this.returnValue = value; },
  };
  node.classList = makeClassList(node);
  return node;
}

function textOf(node) {
  if (!node) return "";
  if (node.nodeType === 3) return node.data;
  let text = node.textContent || "";
  for (const child of node.childNodes) text += textOf(child);
  return text;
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

function matchesSimple(node, simple) {
  if (node.nodeType !== 1) return false;
  const tagMatch = /^([a-zA-Z][a-zA-Z0-9]*)/.exec(simple);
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
    if (name === "id") {
      if (value !== undefined && node.id !== value) return false;
    } else if (name.startsWith("data-")) {
      const key = name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      const actual = node.dataset[key];
      if (value === undefined) { if (actual === undefined) return false; }
      else if (String(actual) !== value) return false;
    } else if (name === "open") {
      if (!node.open) return false;
    } else if (value === undefined) {
      if (!node.getAttribute(name)) return false;
    } else if (node.getAttribute(name) !== value) return false;
  }
  return true;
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
  createElementNS(_ns, tag) { return makeElement(tag); },
  createTextNode(data) { return { nodeType: 3, data: String(data), parentNode: null }; },
};

// ------------------------------------------------------------ stub globals
const apiCalls = [];
const routes = new Map();
function route(pathname, responder) { routes.set(pathname, responder); }

async function fetchStub(url, options) {
  apiCalls.push({ url, options });
  const responder = routes.get(url);
  if (!responder) return { status: 404, ok: false, text: async () => JSON.stringify({ error: `unrouted ${url}` }) };
  const value = typeof responder === "function" ? await responder(options) : responder;
  const status = value.status || 200;
  return {
    status,
    ok: status >= 200 && status < 300,
    text: async () => JSON.stringify(value.body ?? value),
  };
}

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const sessionStorageStub = {
  getItem: (key) => (storage.has(key) ? storage.get(key) : null),
  setItem: (key, value) => storage.set(key, String(value)),
  removeItem: (key) => storage.delete(key),
};
const localStorageStub = { ...sessionStorageStub };

const timers = [];
const context = vm.createContext({
  document,
  window: {
    confirm: () => true,
    addEventListener() {},
    scrollX: 0,
    scrollY: 0,
  },
  scrollX: 0,
  scrollY: 0,
  scrollTo() {},
  sessionStorage: sessionStorageStub,
  localStorage: localStorageStub,
  fetch: fetchStub,
  navigator: { clipboard: { writeText: async () => {} } },
  location: { port: "8443", protocol: "https:", hash: "" },
  performance: { now: () => 1000 },
  setTimeout: (fn) => { timers.push(fn); return timers.length; },
  clearTimeout: () => {},
  console,
});

// ---------------------------------------------------------------- fixtures
const NOW = 999;

function configurationFixture() {
  return {
    revision: "rev-1",
    services: [
      { service_id: "svc-alpha", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
        incarnation: "inc-a", desired_revision: 3, configured_address: "10.20.0.5:9001" },
      { service_id: "svc-beta", port: 9002, region: "eu", endpoint_ids: ["nl-ams-01"],
        incarnation: "inc-b", desired_revision: 1, configured_address: "10.20.0.6:9002" },
      { port: 9003, region: "*", endpoint_ids: null },              // anonymous, unique port
      { port: 9005, region: "*", endpoint_ids: null },              // anonymous, duplicate port
      { port: 9005, region: "*", endpoint_ids: null },              // anonymous, duplicate port
    ],
  };
}

const inventoryFixture = {
  endpoints: [
    { endpoint_id: "de-fra-01", region: "de-fra", status: "static_valid", credential_requirement: "none" },
    { endpoint_id: "nl-ams-01", region: "nl-ams", status: "static_valid", credential_requirement: "none" },
  ],
};

const statusFixture = {
  configuration_revision: "rev-1",
  services: [
    { port: 9001, service_id: "svc-alpha", desired_revision: 3, availability: "available",
      current_generation: "gen-a", fresh_for_seconds: 30, history_storage: "memory_only",
      history: [{ observed_at: NOW, availability: "available", desired_revision: 3, generation: "gen-a" }],
      incidents: [],
      last_observation: { configuration_revision: "rev-1", desired_revision: 3, generation: "gen-a",
        evidence: "passive_runtime_request", before_restart: false, observed_at: NOW,
        availability: "available" } },
    { port: 9002, service_id: "svc-beta", desired_revision: 1, availability: "degraded",
      current_generation: "gen-b", fresh_for_seconds: 30, history_storage: "memory_only",
      history: [{ observed_at: NOW, availability: "degraded", desired_revision: 1, generation: "gen-b" }],
      incidents: [{ state: "open", started_at: NOW - 5 }],
      last_observation: { configuration_revision: "rev-1", desired_revision: 1, generation: "gen-b",
        evidence: "passive_runtime_request", before_restart: false, observed_at: NOW,
        availability: "degraded" } },
  ],
};

const controlFixture = {
  configuration_revision: "rev-1",
  runtime_binding: "configured",
  qualification_acquisition: "none",
  services: [
    { service_id: "svc-alpha", desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      applied: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      retained_intent: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      observed: { lifecycle: "running", current_admission: "active", execution_scope: "live", observed_at: NOW },
      runtime_applied: true, operation_pending: false, cleanup_required: false },
    { service_id: "svc-beta", desired: { service_id: "svc-beta", port: 9002, endpoint_ids: ["nl-ams-01"], desired_revision: 1 },
      applied: null,
      retained_intent: { service_id: "svc-beta", port: 9002, endpoint_ids: ["nl-ams-01"], desired_revision: 1 },
      observed: { lifecycle: "running", current_admission: "active", execution_scope: "live", observed_at: NOW },
      runtime_applied: false, operation_pending: false, cleanup_required: false },
  ],
};

route("/api/auth", { status: 200, body: { state: "configured", password_set: true } });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", configurationFixture);
route("/api/inventory", inventoryFixture);
route("/api/status", statusFixture);
route("/api/service-control", controlFixture);
route("/api/accounts", { state: "managed", accounts: [] });
route("/api/providers", { state: "managed", providers: [] });

// ---------------------------------------------------------------- run
vm.runInContext(source, context, { filename: "app.js" });

function flush() { return new Promise((resolve) => setImmediate(resolve)); }

const g = (name) => vm.runInContext(name, context);
const call = (expr) => vm.runInContext(expr, context);
const $ = (id) => document.getElementById(id);

function railButtons() { return queryAll($("object-rail"), "button"); }
function railByText(label) {
  return railButtons().find((node) => textOf(node).trim() === label);
}
function scopedCards() { return queryAll($("control-service-body"), "article"); }
function overviewCards() { return queryAll($("services"), "article"); }
function collection() { return $("services-collection"); }

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // -- 1. Overview: the collection region is the single display unit and is
  //       visible while no service is selected; global installation facts live
  //       inside the overview and remain present.
  ok(g("workspaceSelection") === null, "boot: no selection");
  ok(collection().hidden === false, "overview: collection region visible with no selection");
  ok(overviewCards().length >= 3 && overviewCards().some((card) => textOf(card).includes("svc-alpha"))
    && overviewCards().some((card) => textOf(card).includes("svc-beta")),
    "overview: configured services rendered in the grid");
  ok($("control-service").hidden === true, "overview: scoped section hidden with no selection");
  ok(textOf($("control-service-context")) === "", "overview: no scoped context text");
  ok(textOf($("runtime-summary")).length > 0 && textOf($("runtime-label")).length > 0,
    "overview: global installation facts (runtime summary/label) present");

  // -- 2. Select svc-alpha: exactly one object context. The whole collection
  //       region must hide — no orphaned "Your services" heading or grid while
  //       the scoped selected-service view is shown.
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "selection: svc-alpha selected");
  ok(collection().hidden === true, "selection: whole collection region hidden (no orphaned global heading/list)");
  ok($("services").hidden === true, "selection: overview grid hidden");
  ok($("control-service").hidden === false, "selection: scoped section visible");
  ok(scopedCards().length === 1 && textOf(scopedCards()[0]).includes("svc-alpha"),
    "selection: exactly one scoped card");
  ok(document.activeElement === $("control-service-title"), "selection: focus moves to scoped title");
  ok(!collection().contains(document.activeElement), "selection: focus is not inside the hidden collection");
  ok(textOf($("control-service-context")).includes("installation-wide facts"),
    "selection: scoped context labels the installation-wide separation");
  ok(textOf($("runtime-summary")).length > 0,
    "selection: global installation facts still exist in state (hidden region, not deleted)");

  // -- 3. Library round-trip while a selection is active: closing the library
  //       must not focus #library-open inside the hidden collection region.
  railByText("VPN library").click();
  ok(g("controlView") === "library" && $("control-overview").hidden === true,
    "library: overview region display-hidden while library view is open");
  ok(collection().hidden === true, "library: collection region stays hidden while a selection is active");
  $("library-close").click();
  ok(g("controlView") === "overview" && g("workspaceSelection") === "saved|svc-alpha",
    "library: closing returns to overview and preserves the selection");
  ok(document.activeElement === $("control-service-title"),
    "library: close focuses the scoped title, never the hidden collection's button");
  ok(!collection().contains(document.activeElement), "library: focus is not inside the hidden collection after close");

  // -- 4. Editor round-trip with a dirty draft: the selection survives, the
  //       collection stays hidden, and returning focuses the scoped view.
  railByText("Add service").click();
  ok(g("controlView") === "editor" && g("workspaceSelection") === "saved|svc-alpha",
    "editor: opened with the selection preserved");
  ok(collection().hidden === true && $("control-overview").hidden === true,
    "editor: overview display-hidden while editing, selection tracked in state");
  $("service-id").value = "draft-only";
  for (const handler of $("service-id").listeners.get("input") || []) handler({ target: $("service-id") });
  ok(g("draft") !== null && g("draft.dirty") === true, "editor: draft marked dirty by real input event");
  $("editor-back").click();
  ok(g("controlView") === "overview" && g("draft.dirty") === true,
    "editor: back to overview preserves the unsaved draft");
  ok(document.activeElement === $("control-service-title"),
    "editor: back focuses the scoped title (grid hidden, no hidden-grid focus restore)");
  ok(collection().hidden === true, "editor: collection stays hidden while the selection is active");

  // -- 5. Refresh with a selection + dirty draft: no context loss, no focus
  //       theft, collection stays hidden.
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-alpha" && g("draft.dirty") === true,
    "refresh: selection and dirty draft both survive");
  ok(collection().hidden === true, "refresh: collection region stays hidden while selected");
  ok(document.activeElement === $("control-service-title"),
    "refresh: focus is not stolen (stays on the scoped title)");

  // -- 6. Providers view with an active selection: the collection stays hidden
  //       via the selection, and the scoped section is view-gated.
  railByText("Providers").click();
  ok(g("controlView") === "providers" && $("control-overview").hidden === true,
    "providers: providers view open, overview display-hidden");
  ok(collection().hidden === true && g("workspaceSelection") === "saved|svc-alpha",
    "providers: selection retained in state, collection display-hidden via the overview gate");
  ok($("control-service").hidden === true, "providers: scoped section hidden outside the overview view");
  railByText("Overview").click();
  ok(g("controlView") === "overview" && g("workspaceSelection") === null,
    "providers: rail Overview clears the selection (existing Option B semantics)");
  ok(collection().hidden === false && $("services").hidden === false,
    "providers: collection visible again after clearing");

  // -- 7. Status mode with an active selection: the whole control stack (and
  //       therefore the collection) is display-hidden; the selection persists.
  railByText("svc-beta").click();
  ok(g("workspaceSelection") === "saved|svc-beta", "status: svc-beta selected before the mode switch");
  railByText("Service status & history").click();
  ok(g("mode") === "status" && $("control").hidden === true,
    "status: control display hidden in status mode (collection display-hidden too)");
  ok(collection().hidden === true && g("workspaceSelection") === "saved|svc-beta",
    "status: selection retained, collection hidden by the selection");
  railByText("Overview").click();
  ok(g("mode") === "control" && $("control").hidden === false && g("workspaceSelection") === null,
    "status: return to control mode; Overview clears the selection");

  // -- 8. Selection removed upstream: only the scoped warning remains; no
  //       orphaned collection, no automatic re-selection, no rail current.
  railByText("svc-beta").click();
  ok(g("workspaceSelection") === "saved|svc-beta", "removed: svc-beta selected before upstream removal");
  routes.set("/api/configuration", () => {
    const services = configurationFixture().services;
    return { revision: "rev-2", services: [services[0], services[3], services[4]] };
  });
  routes.set("/api/status", () => ({ configuration_revision: "rev-2", services: [] }));
  routes.set("/api/service-control", () => ({
    configuration_revision: "rev-2", runtime_binding: "configured",
    qualification_acquisition: "none", services: [],
  }));
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-beta", "removed: stale selection key retained, nothing auto-selected");
  ok($("control-service").hidden === false
    && textOf($("control-service-body")).includes("no longer available"),
    "removed: the sole scoped warning is shown");
  ok(collection().hidden === true, "removed: collection region hidden under the warning (no orphaned list)");
  ok($("services").hidden === false, "removed: grid hidden-flag semantics unchanged (region is the display unit)");
  ok(railButtons().every((node) => node.getAttribute("aria-current") !== "true"),
    "removed: no rail entry is current");
  ok(railByText("Overview").getAttribute("aria-current") === null,
    "removed: Overview is not marked current while the selection is unmatched");

  // -- 9. Ambiguous entries never select, even beside a scoped warning state.
  const ambiguous = railButtons().filter((node) => node.disabled && textOf(node).includes("ambiguous"));
  ok(ambiguous.length >= 1, "ambiguous: duplicate-port entries are present and disabled");
  ambiguous[0].click();
  ok(g("workspaceSelection") === "saved|svc-beta", "ambiguous: clicking an ambiguous entry changes nothing");
  ok(collection().hidden === true, "ambiguous: collection stays hidden while any selection key is active");

  // -- 10. Clear returns to overview: collection visible again, grid visible,
  //       scoped section hidden, focus on the control title.
  $("control-service-clear").click();
  ok(g("workspaceSelection") === null, "clear: selection cleared");
  ok(collection().hidden === false && $("services").hidden === false,
    "clear: collection region and grid visible again");
  ok($("control-service").hidden === true && textOf($("control-service-context")) === "",
    "clear: scoped section hidden and context cleared");
  ok(document.activeElement === $("control-title"), "clear: focus on control title");

  // -- 11. Empty overview: the collection region stays visible with the honest
  //       empty state (never silently dropped, never dummy data).
  routes.set("/api/configuration", () => ({ revision: "rev-3", services: [] }));
  routes.set("/api/status", () => ({ configuration_revision: "rev-2", services: [] }));
  routes.set("/api/service-control", () => ({
    configuration_revision: "rev-2", runtime_binding: "configured",
    qualification_acquisition: "none", services: [],
  }));
  await call("refresh()");
  ok(collection().hidden === false, "empty: collection region visible with no services");
  ok(overviewCards().length === 0, "empty: no service cards");
  ok(queryAll($("services"), "h3").some((node) => /No services configured|unavailable/.test(textOf(node))),
    "empty: honest empty-state panel stays visible in the visible collection");
  ok($("control-service").hidden === true, "empty: no scoped section");
  ok(textOf($("runtime-summary")).length > 0, "empty: global installation facts still present");

  // -- 12. Sign-out clears the selection and the collection display state.
  routes.set("/api/configuration", configurationFixture);
  routes.set("/api/service-control", controlFixture);
  await call("refresh()");
  railByText("svc-beta").click();
  ok(g("workspaceSelection") === "saved|svc-beta", "signout: selection set before sign-out");
  call('signedOut("logout")');
  ok(g("workspaceSelection") === null && $("object-rail").hidden === true,
    "signout: selection cleared and rail hidden");
  ok(collection().hidden === false, "signout: collection display state resets to visible (workspace hidden anyway)");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("harness error:", error);
  process.exit(1);
});