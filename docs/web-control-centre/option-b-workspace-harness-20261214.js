// Option B workspace behavioral replay harness — offline only.
// Evidence artifact for docs/web-control-centre/option-b-workspace-receipt-20261214.md.
// Pattern: docs/web-control-centre/evidence/runtime-log-ui-20261212/js-logic-harness.js
// (node + vm + stub DOM, no browser, no DOM engine, no network).
// Unlike the reference harness (region slice), this evaluates the FULL packaged
// app.js so the real boot wiring, real api()/signedOut() session semantics and
// the real servicePresentations()/serviceCard() evidence chain are exercised.
// Run: node docs/web-control-centre/option-b-workspace-harness-20261214.js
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
// Stub fidelity fix (2026-12-15, V10 control-collection slice): the real DOM
// keeps className and classList synchronized in BOTH directions, so a class
// assigned directly to node.className (the app's element() helper) is visible
// to later classList operations. This stub previously kept only the classList
// set, so classList.add() silently dropped classes set via className (e.g. a
// button built with "nx-btn" that then adds "nx-v10-service-name" would lose
// "nx-btn"). refresh() re-parses className before every operation; sync() still
// writes the merged set back. This makes the stub MORE faithful — no existing
// assertion is weakened, and the pre-fix 315/315 run is re-verified below with
// the same oracle.
function makeClassList(node) {
  const set = new Set();
  function refresh() {
    for (const name of String(node.className || "").split(/\s+/).filter(Boolean)) set.add(name);
  }
  return {
    add(...names) { refresh(); for (const n of names) set.add(n); sync(); },
    remove(...names) { refresh(); for (const n of names) set.delete(n); sync(); },
    toggle(name, force) {
      refresh();
      const on = force === undefined ? !set.has(name) : Boolean(force);
      if (on) set.add(name); else set.delete(name);
      sync();
      return on;
    },
    contains(name) { refresh(); return set.has(name); },
  };
  function sync() { node.className = [...set].join(" "); }
}

// Records scrollIntoView calls from every stub element (additive, section 16).
const scrollCalls = [];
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
    // Additive stub extension (2026-12-15, V10 endpoint-editor slice): the real
    // DOM scrolls elements into view. Recording instead of dropping lets
    // section 16 prove the editor section-nav targets are real scroll/focus
    // destinations. No existing section clicks a scroll target, so no existing
    // assertion changes.
    scrollIntoView(options) { scrollCalls.push({ node: this, options }); },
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
    close(value) {
      this.open = false;
      if (value !== undefined) this.returnValue = value;
      // Faithful to the DOM: close() fires the dialog's "close" event, so the
      // app's focus-restoration listener runs here too. The settings dialog is
      // the only close listener in the app, so no existing assertion changes.
      for (const handler of this.listeners.get("close") || []) handler({ target: this });
    },
    reset() { this.value = ""; },
    click() {
      const list = this.listeners.get("click") || [];
      for (const handler of list) handler({ target: this, preventDefault() {} });
    },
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

function matchesSimple(node, simple) {
  if (node.nodeType !== 1) return false;
  const tagMatch = /^([a-zA-Z]+)/.exec(simple);
  if (tagMatch && node.tagName !== tagMatch[1].toUpperCase()) return false;
  const classPattern = /\.([A-Za-z][\w-]*)/g;
  let classMatch;
  while ((classMatch = classPattern.exec(simple))) {
    const classes = new Set((node.className || "").split(/\s+/).filter(Boolean));
    if (node.classList && node.classList.contains) {
      // className stays in sync with classList in this stub.
    }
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
  createElementNS(_ns, tag) { return makeElement(tag); },
  createTextNode(data) { return { nodeType: 3, data: String(data), parentNode: null }; },
};

// ------------------------------------------------------------ stub globals
const apiCalls = [];
const routes = new Map(); // path -> {status, body} | function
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
// Window listeners are recorded so tests can fire them (V10 nav Escape key).
// Recording instead of dropping does not change any existing assertion: the
// only pre-existing window listener is beforeunload, which no test fires.
const windowListeners = new Map();
const context = vm.createContext({
  document,
  window: {
    confirm: () => true,
    addEventListener(type, handler) {
      if (!windowListeners.has(type)) windowListeners.set(type, []);
      windowListeners.get(type).push(handler);
    },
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
const NOW = 999; // observed_at epoch seconds; performance.now() fixed at 1000 ms.

const inventoryFixture = {
  endpoints: [
    // region matches the real inventory shape renderEndpoints groups by; the
    // section-13 editor probe is the first harness pass that renders it.
    { endpoint_id: "de-fra-01", region: "de", status: "static_valid", credential_requirement: "none" },
    { endpoint_id: "nl-ams-01", region: "nl", status: "static_valid", credential_requirement: "none" },
  ],
};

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
    { service_id: "svc-orphan", desired: null, applied: null,
      retained_intent: { port: 9004, region: "*", endpoint_ids: ["de-fra-01"] },
      observed: { lifecycle: "running", current_admission: "active", execution_scope: "live", observed_at: NOW },
      runtime_applied: true, operation_pending: false, cleanup_required: false },
  ],
};

route("/api/auth", { mode: "password" });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", () => configurationFixture());
route("/api/inventory", inventoryFixture);
route("/api/status", statusFixture);
route("/api/service-control", controlFixture);
route("/api/accounts", { state: "managed", accounts: [] });

// ------------------------------------------------------------------ boot
vm.runInContext(source, context, { filename: "app.js" });

function flush() { return new Promise((resolve) => setImmediate(resolve)); }

function railButtons() { return queryAll(document.getElementById("object-rail"), "button"); }
function railByText(label) {
  return railButtons().find((node) => textOf(node).trim() === label);
}
function scopedCards() { return queryAll(document.getElementById("control-service-body"), "article"); }
function overviewCards() { return queryAll(document.getElementById("services"), "article"); }
function controlService() { return document.getElementById("control-service"); }
function fireWindowKey(key) {
  for (const handler of windowListeners.get("keydown") || []) handler({ key, preventDefault() {} });
}
function navWrites() {
  return apiCalls.filter((entry) => entry.options.method && entry.options.method !== "GET").length;
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  const g = (name) => vm.runInContext(name, context);
  const call = (expr) => vm.runInContext(expr, context);

  if (process.env.OPTION_B_DEBUG) {
    console.log("DEBUG urls:", apiCalls.map((c) => c.url).join(" | "));
    console.log("DEBUG controlProjection:", JSON.stringify(call("controlProjection")).slice(0, 300));
    console.log("DEBUG controlFresh:", call("controlFresh"));
    console.log("DEBUG snapshot.services:", JSON.stringify(call("snapshot && snapshot.services.map((s) => s.service_id)")).slice(0, 200));
    try {
      const direct = await call("api('/api/service-control')");
      console.log("DEBUG direct api:", JSON.stringify(direct).slice(0, 150));
    } catch (error) {
      console.log("DEBUG direct api error:", error.message, "status:", error.status);
    }
  }

  // -- 1. Boot completed and the rail is generated from real joined data.
  ok(document.getElementById("login").hidden === true, "boot hides login");
  ok(document.getElementById("workspace").hidden === false, "boot shows workspace");
  ok(document.getElementById("object-rail").hidden === false, "rail visible after boot");
  const labels = railButtons().map((node) => textOf(node).trim());
  ok(labels[0] === "Overview", "rail starts with Overview");
  ok(labels.includes("svc-alpha") && labels.includes("svc-beta"), "rail lists saved services by id");
  ok(labels.includes("Legacy listener 9003"), "rail lists unique anonymous legacy listener");
  ok(labels.filter((label) => label === "Legacy listener 9005 — identity ambiguous").length === 2,
    "both duplicate-port anonymous entries are labelled ambiguous");
  ok(labels.includes("Add service") && labels.includes("Providers") && labels.includes("VPN library")
    && labels.includes("Service status & history"), "rail keeps global entries");
  ok(railButtons().filter((node) => node.getAttribute("aria-current") === "true").length === 1
    && railByText("Overview").getAttribute("aria-current") === "true", "Overview is current at boot");
  const ambiguous = railButtons().filter((node) => textOf(node).includes("identity ambiguous"));
  ok(ambiguous.length === 2 && ambiguous.every((node) => node.disabled === true),
    "ambiguous duplicate-port entries are disabled");
  ambiguous[0].click();
  ok(g("workspaceSelection") === null, "clicking an ambiguous entry never selects anything");

  // -- 2. Selecting a saved service shows exactly one scoped card, reusing the
  //       same builder as the overview grid (no duplicate card architecture).
  ok(labels.includes("svc-orphan"), "rail lists runtime-only synthesized entry");
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "selecting svc-alpha sets saved selection key");
  ok(controlService().hidden === false, "scoped section visible for selection");
  ok(document.getElementById("services").hidden === true, "overview grid hidden while scoped");
  ok(scopedCards().length === 1, "scoped body renders exactly one service card");
  ok(textOf(document.getElementById("control-service-context")).includes("installation-wide facts and controls remain in the overview"),
    "scoped context labels installation-wide separation");
  ok(document.getElementById("control-service-title") === document.activeElement, "selection focuses scoped title");
  const scopedCard = scopedCards()[0];
  const overviewCard = overviewCards().find((card) => textOf(card).includes("svc-alpha"));
  ok(Boolean(overviewCard), "overview grid still holds the same service card (hidden, not removed)");
  ok(textOf(scopedCard) === textOf(overviewCard), "scoped card content equals overview card content (one builder)");
  ok(railByText("svc-alpha").getAttribute("aria-current") === "true", "selected service entry is current in rail");
  ok(railByText("Overview").getAttribute("aria-current") === null, "Overview loses current when scoped");

  // -- 3. Scoped card exposes the same real evidence semantics: saved/observed
  //       separation, health badge state, control actions with blockers.
  ok(queryAll(scopedCard, ".nx-state").some((node) => node.className.includes("nx-operational")),
    "svc-alpha scoped card shows operational health from fresh bound observation");
  ok(textOf(scopedCard).includes("Last request successful"), "scoped summary reflects observed success, not a green guess");
  const scopedStart = queryAll(scopedCard, "button").find((node) => textOf(node).trim() === "Start");
  const scopedStop = queryAll(scopedCard, "button").find((node) => textOf(node).trim() === "Stop");
  ok(scopedStart && scopedStart.dataset.controlServiceId === "svc-alpha", "scoped Start action binds service id");
  ok(scopedStop && scopedStop.dataset.controlAction === "stop", "scoped Stop action carries control action");
  ok(scopedStop.disabled === false, "Stop enabled for retained intent with fresh control");
  ok(textOf(scopedCard).includes("Saved desired") && textOf(scopedCard).includes("Last applied"),
    "scoped card separates saved intent from applied state");

  // -- 4. Runtime-only entry: synthesized from control projection, never mapped
  //       to a saved configuration.
  railByText("svc-orphan").click();
  ok(g("workspaceSelection") === "runtime|svc-orphan", "runtime-only selection key used");
  ok(scopedCards().length === 1, "runtime-only scoped card rendered");
  ok(textOf(scopedCards()[0]).includes("No saved desired service"), "runtime-only card states no saved desired service");
  ok(textOf(scopedCards()[0]).includes("retained"), "runtime-only card references retained intent");
  const orphanConfigure = queryAll(scopedCards()[0], "button").find((node) => textOf(node).trim() === "Configure");
  ok(!orphanConfigure, "runtime-only card offers no Configure (no saved config to edit)");
  const orphanStart = queryAll(scopedCards()[0], "button").find((node) => textOf(node).trim() === "Start");
  ok(orphanStart && orphanStart.disabled === true, "runtime-only Start blocked without saved desired");
  // Reason-id isolation: the same blocker in the hidden overview grid and the
  // visible scoped body must produce different, non-colliding DOM ids.
  const scopedReasonId = orphanStart?.getAttribute("aria-describedby");
  const overviewOrphanCard = overviewCards().find((node) => textOf(node).includes("svc-orphan"));
  const overviewOrphanStart = overviewOrphanCard
    ? queryAll(overviewOrphanCard, "button").find((node) => textOf(node).trim() === "Start") : null;
  const overviewReasonId = overviewOrphanStart?.getAttribute("aria-describedby");
  ok(Boolean(scopedReasonId) && Boolean(overviewReasonId) && scopedReasonId !== overviewReasonId,
    "scoped and overview reason ids are distinct (no id collision)");

  // -- 5. Overview clear button returns to the global inventory view.
  document.getElementById("control-service-clear").click();
  ok(g("workspaceSelection") === null, "clear button resets selection");
  ok(controlService().hidden === true, "scoped section hidden after clear");
  ok(document.getElementById("services").hidden === false, "overview grid visible after clear");
  ok(document.getElementById("control-title") === document.activeElement, "clear focuses control title");

  // -- 6. Providers workspace / VPN library / status rail entries.
  // Approved behavior change (providers pane slice): Providers now opens the
  // first-class provider workspace instead of the settings dialog.
  const before = apiCalls.length;
  railByText("Providers").click();
  ok(g("controlView") === "providers", "Providers opens the provider workspace view");
  ok(document.getElementById("providers").hidden === false, "providers pane visible");
  ok(document.getElementById("settings-dialog").open === false, "Providers no longer opens the settings dialog");
  ok(apiCalls.length > before, "Providers triggers real provider loading through api()");
  railByText("Overview").click();
  ok(g("controlView") === "overview" && document.getElementById("providers").hidden === true,
    "leaving the providers view hides it (compensation path, no retry)");
  railByText("VPN library").click();
  ok(g("controlView") === "library", "VPN library switches to library view");
  railByText("Service status & history").click();
  ok(g("mode") === "status", "status entry switches to status mode");
  railByText("Overview").click();
  ok(g("mode") === "control" && g("controlView") === "overview", "Overview returns to control overview");

  // -- 7. Refresh preserves the selection (no silent context loss).
  railByText("svc-beta").click();
  ok(g("workspaceSelection") === "saved|svc-beta", "svc-beta selected");
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-beta", "selection survives refresh");
  ok(scopedCards().length === 1 && textOf(scopedCards()[0]).includes("svc-beta"), "scoped card re-rendered after refresh");
  const betaCard = scopedCards()[0];
  ok(queryAll(betaCard, ".nx-state").some((node) => node.className.includes("nx-degraded")),
    "svc-beta scoped card shows degraded health from fresh bound incident evidence");
  ok(textOf(betaCard).includes("Request incident"), "degraded summary is explicit, never green");
  ok(queryAll(betaCard, "button").some((node) => textOf(node).trim() === "Inspect service status"),
    "degraded card offers the existing inspect-status action");

  // -- 8. Selection removed upstream: explicit unavailable note, no auto-select.
  routes.set("/api/configuration", () => ({
    revision: "rev-2",
    services: [configurationFixture().services[0]], // svc-beta gone
  }));
  routes.set("/api/service-control", () => ({
    configuration_revision: "rev-2", runtime_binding: "configured",
    qualification_acquisition: "none", services: [],
  }));
  await call("refresh()");
  ok(controlService().hidden === false, "scoped section stays visible to explain removal");
  ok(textOf(document.getElementById("control-service-body")).includes("no longer available"),
    "explicit not-available note shown");
  ok(textOf(document.getElementById("control-service-body")).includes("Nothing was selected automatically")
    || textOf(document.getElementById("control-service-body")).includes("nothing was selected automatically"),
    "note states no automatic selection");
  ok(g("workspaceSelection") === "saved|svc-beta", "stale selection key retained for the explicit note");
  ok(document.getElementById("services").hidden === false, "overview grid visible when selection unmatched");
  ok(railButtons().every((node) => node.getAttribute("aria-current") !== "true"),
    "no rail entry is current while selection is unmatched");

  // -- 9. Busy blocks context changes.
  document.getElementById("control-service-clear").click();
  call("setBusy(true)");
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === null, "busy blocks rail selection");
  call("setBusy(false)");

  // -- 9b. V10 production nav (slice 1): presentation-only wiring onto the
  //       existing views; no HTTP mutation, no selection/draft/CAS changes.
  const nav = (id) => document.getElementById(id);
  nav("nav-control").click();
  ok(g("mode") === "control" && g("controlView") === "overview", "nav Control opens the control overview");
  ok(nav("nav-control").getAttribute("aria-current") === "page", "nav Control is current on the overview");
  ok(nav("nav-services").getAttribute("aria-current") === null, "nav Services is not current without a selection");
  nav("nav-services").click();
  ok(g("mode") === "control", "nav Services stays inside the control workspace");
  ok(nav("services-collection-title") === document.activeElement, "nav Services focuses the saved/runtime collection");
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "nav Services test: selection untouched by nav clicks");
  nav("nav-services").click();
  ok(nav("control-service-title") === document.activeElement, "nav Services focuses the selected-service context when scoped");
  ok(g("workspaceSelection") === "saved|svc-alpha", "nav Services never clears or rebinds the selection");
  ok(nav("nav-services").getAttribute("aria-current") === "page", "nav Services is current with a selection");
  nav("control-service-clear").click();
  ok(g("workspaceSelection") === null, "scoped context cleared before the providers/nav check");
  nav("nav-providers").click();
  ok(g("controlView") === "providers" && nav("providers").hidden === false, "nav Providers invokes the existing openProviders view");
  ok(nav("nav-providers").getAttribute("aria-current") === "page", "nav Providers is current in the providers view");
  ok(nav("settings-dialog").open === false, "nav Providers does not open the settings dialog");
  nav("nav-activity").click();
  ok(g("mode") === "status" && nav("status").hidden === false, "nav Activity opens the authenticated status/history section");
  ok(nav("nav-activity").getAttribute("aria-current") === "page", "nav Activity is current in status mode");
  nav("nav-settings").click();
  ok(nav("settings-dialog").open === true, "nav Settings opens the existing settings dialog");
  ok(nav("nav-control").getAttribute("aria-current") === null, "no rail item is current for the settings dialog");
  nav("settings-close").click();
  ok(nav("settings-dialog").open === false, "settings dialog closes through the existing control");
  ok(navWrites() === 0, "no nav interaction has sent any non-GET request");
  // Narrow-viewport disclosure: Menu toggles, Escape and Close return focus.
  nav("nav-menu-toggle").click();
  ok(nav("nav-menu-toggle").getAttribute("aria-expanded") === "true", "Menu opens the disclosure");
  ok(nav("workspace-nav").classList.contains("open"), "rail carries the open class while disclosed");
  ok(nav("nav-control") === document.activeElement, "opening the disclosure focuses the first nav item");
  fireWindowKey("Escape");
  ok(nav("nav-menu-toggle").getAttribute("aria-expanded") === "false", "Escape closes the disclosure");
  ok(!nav("workspace-nav").classList.contains("open"), "rail loses the open class on Escape");
  ok(nav("nav-menu-toggle") === document.activeElement, "Escape returns focus to the Menu button");
  nav("nav-menu-toggle").click();
  nav("nav-menu-close").click();
  ok(nav("nav-menu-toggle").getAttribute("aria-expanded") === "false", "Close button closes the disclosure");
  ok(nav("nav-menu-toggle") === document.activeElement, "Close button returns focus to the Menu button");
  nav("nav-menu-toggle").click();
  nav("nav-activity").click();
  ok(!nav("workspace-nav").classList.contains("open"), "choosing a nav item closes the disclosure");
  ok(g("mode") === "status", "nav item still performs its navigation after closing the disclosure");

  // -- 9c. Coordinator-review repairs: destination routing independent of
  //       selection, busy guards, the honest mutation claim, and the
  //       settings-dialog visible-origin focus contract.
  // Destination routing is presentation-only: Control shows the overview and
  // keeps any selection; Services is current as a destination even without a
  // selection; clearing the selection returns the Control destination.
  railByText("svc-alpha").click();
  ok(g("navDestination") === "services", "choosing a service routes to the Services destination");
  ok(g("workspaceSelection") === "saved|svc-alpha", "rail selection still binds the exact identity");
  nav("nav-control").click();
  ok(g("navDestination") === "control", "nav Control routes to the Control destination");
  ok(g("workspaceSelection") === "saved|svc-alpha", "Control destination does not clear the selection");
  ok(nav("nav-control").getAttribute("aria-current") === "page", "Control is current as the destination");
  ok(nav("nav-services").getAttribute("aria-current") === null,
    "Services is not current while Control is the destination");
  nav("nav-services").click();
  ok(nav("nav-services").getAttribute("aria-current") === "page", "Services is current as the destination");
  ok(nav("control-service-title") === document.activeElement, "Services destination focuses the scoped context");
  nav("control-service-clear").click();
  ok(g("navDestination") === "control", "clearing the selection returns the Control destination");
  ok(nav("nav-services").getAttribute("aria-current") === null,
    "Services stops being current after the clear");
  // Busy guards: page-change nav handlers refuse while an operation owns the
  // view; the disclosure Close stays available because it is not a page change.
  nav("nav-menu-toggle").click();
  call("setBusy(true)");
  nav("nav-control").click();
  nav("nav-services").click();
  nav("nav-providers").click();
  nav("nav-activity").click();
  nav("nav-settings").click();
  ok(g("mode") === "control", "busy blocks the Activity page change (mode unchanged)");
  ok(g("controlView") === "overview", "busy blocks the Providers page change (view unchanged)");
  ok(nav("settings-dialog").open === false, "busy blocks the settings dialog from opening");
  ok(nav("workspace-nav").classList.contains("open"), "busy nav clicks leave the disclosure untouched");
  ok(navWrites() === 0, "blocked nav clicks send no requests at all");
  nav("nav-menu-close").click();
  ok(!nav("workspace-nav").classList.contains("open"), "disclosure Close stays available while busy");
  call("setBusy(false)");
  // Settings-dialog focus origin: a rail origin is restored only when visible;
  // a hidden origin falls back to the always-visible appbar entry point.
  nav("nav-settings").click(); // wide viewport: origin is the rail item
  ok(nav("settings-dialog").open === true, "settings dialog opens from the rail");
  nav("settings-close").click();
  ok(nav("nav-settings") === document.activeElement, "close restores focus to the visible rail origin");
  nav("nav-menu-toggle").click(); // narrow viewport: origin is the Menu button
  nav("nav-settings").click();
  ok(nav("settings-dialog").open === true, "settings dialog opens from the narrow-viewport disclosure");
  nav("settings-close").click();
  ok(nav("nav-menu-toggle") === document.activeElement, "close restores focus to the Menu button origin");
  nav("nav-settings").hidden = true; // synthetic hidden origin (a real hidden rail
  nav("nav-settings").click();       // item cannot be clicked; probes the fallback)
  ok(nav("settings-dialog").open === true, "settings dialog opens with a hidden recorded origin");
  nav("settings-close").click();
  ok(nav("settings-open") === document.activeElement, "hidden origin falls back to the appbar entry point");
  nav("nav-settings").hidden = false;
  // The honest mutation claim: nav interactions caused the reused views'
  // intended GET evidence load and zero MUTATING requests of their own.
  ok(apiCalls.some((entry) => entry.url === "/api/provider-setup" && entry.options.method === "GET"),
    "the reused providers view issued its intended GET evidence load");
  ok(navWrites() === 0, "no nav interaction has sent any unintended MUTATING request");

  // -- 9d. Independent-review probes (visible Control/Services context).
  //       navDestination is the PRESENTATION authority; workspaceSelection is
  //       the REMEMBERED identity. The three confirmed visible failures — the
  //       Control destination hid the collection/grid, kept the scoped body,
  //       and the two rails disagreed on current — are asserted here as real
  //       hidden state, not merely aria-current or function calls.
  // Probe A: baseline scoped semantics under the Services destination.
  railByText("svc-alpha").click();
  ok(g("navDestination") === "services", "probe A: rail selection routes to the Services destination");
  ok(g("workspaceSelection") === "saved|svc-alpha", "probe A: selection binds the exact identity");
  ok(controlService().hidden === false, "probe A: scoped body visible while scoped");
  ok(nav("services-collection").hidden === true, "probe A: collection hidden while scoped");
  ok(document.getElementById("services").hidden === true, "probe A: grid hidden while scoped");
  ok(railByText("svc-alpha").getAttribute("aria-current") === "true",
    "probe A: selected chip current under Services");
  ok(railByText("Overview").getAttribute("aria-current") === null,
    "probe A: Overview not current under Services");
  // Probe B: the Control destination shows the collection and grid, hides the
  // scoped body, and retains the remembered key (never cleared to fix Control).
  nav("nav-control").click();
  ok(g("navDestination") === "control", "probe B: Control destination set");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "probe B: remembered selection key retained, not cleared");
  ok(nav("services-collection").hidden === false,
    "probe B: Control destination shows the services collection");
  ok(document.getElementById("services").hidden === false,
    "probe B: overview service grid visible on the Control destination");
  ok(controlService().hidden === true, "probe B: Control destination hides the scoped service body");
  ok(scopedCards().length === 0, "probe B: scoped body cleared on the Control destination");
  ok(overviewCards().length >= 1, "probe B: overview grid still holds the service cards");
  ok(nav("control").hidden === false && nav("control-overview").hidden === false,
    "probe B: control section and overview ancestors visible");
  ok(nav("control-title") === document.activeElement,
    "probe B: focus lands on the visible control title");
  ok(document.activeElement.hidden === false,
    "probe B: focused heading is not itself hidden");
  // Probe E: both rails agree — V10 Control current AND object-rail Overview
  // current; the remembered service chip is not current on the Control
  // destination (no cross-surface contradiction).
  ok(nav("nav-control").getAttribute("aria-current") === "page", "probe E: V10 Control is current");
  ok(nav("nav-services").getAttribute("aria-current") === null, "probe E: V10 Services is not current");
  ok(railByText("Overview").getAttribute("aria-current") === "true",
    "probe E: object rail Overview current on the Control destination");
  ok(railByText("svc-alpha").getAttribute("aria-current") === null,
    "probe E: selected chip not current on the Control destination");
  // Probe C: Services returns the EXACT remembered key — never cleared, never
  // rebound to another object; the scoped surface returns and the collection
  // hides again under the scoped Services view.
  nav("nav-services").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "probe C: Services restores the exact selection key");
  ok(controlService().hidden === false, "probe C: scoped body visible again under Services");
  ok(scopedCards().length === 1 && textOf(scopedCards()[0]).includes("svc-alpha"),
    "probe C: scoped body shows the exact remembered service");
  ok(nav("services-collection").hidden === true, "probe C: collection hidden under scoped Services");
  ok(document.getElementById("services").hidden === true, "probe C: grid hidden under scoped Services");
  ok(railByText("svc-alpha").getAttribute("aria-current") === "true",
    "probe C: selected chip current under Services");
  ok(railByText("Overview").getAttribute("aria-current") === null,
    "probe C: Overview not current under Services");
  ok(nav("control-service-title") === document.activeElement,
    "probe C: focus on the visible scoped title");
  // Probe D: Services without a selection shows the visible collection and
  // focuses the collection title; the explicit clear keeps its legacy
  // selection-clearing contract; no chip is current anywhere.
  nav("control-service-clear").click();
  ok(g("workspaceSelection") === null,
    "probe D: explicit clear retains the legacy selection-clearing contract");
  ok(g("navDestination") === "control", "probe D: explicit clear returns the Control destination");
  ok(nav("services-collection").hidden === false && document.getElementById("services").hidden === false,
    "probe D: collection and grid visible after the clear");
  ok(controlService().hidden === true, "probe D: scoped body hidden after the clear");
  nav("nav-services").click();
  ok(g("navDestination") === "services", "probe D: Services destination without a selection");
  ok(g("workspaceSelection") === null, "probe D: nothing auto-selected for Services without a selection");
  ok(nav("services-collection").hidden === false,
    "probe D: Services shows the visible collection without a selection");
  ok(document.getElementById("services").hidden === false, "probe D: grid visible without a selection");
  ok(controlService().hidden === true, "probe D: scoped body hidden without a selection");
  ok(nav("services-collection-title") === document.activeElement,
    "probe D: focus on the visible collection title");
  ok(railButtons().every((node) => node.getAttribute("aria-current") !== "true"),
    "probe D: no object-rail entry is current for the bare Services destination");
  // Stale remembered key: the Control destination keeps the collection visible
  // (a remembered stale service never hides it), and Services states the
  // removal note without ever selecting another object.
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "stale probe: key remembered before the evidence change");
  const savedConfigRoute = routes.get("/api/configuration");
  const savedControlRoute = routes.get("/api/service-control");
  routes.set("/api/configuration", () => ({
    revision: "rev-3",
    services: [],
  }));
  routes.set("/api/service-control", () => ({
    configuration_revision: "rev-3", runtime_binding: "configured",
    qualification_acquisition: "none", services: [],
  }));
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-alpha", "stale probe: refresh never clears or rebinds the key");
  // Services destination with the stale key: the explicit removal note shows,
  // and no other object is ever selected.
  ok(controlService().hidden === false, "stale probe: Services states the removal state");
  ok(textOf(document.getElementById("control-service-body")).includes("no longer available"),
    "stale probe: Services note states the removal");
  ok(textOf(document.getElementById("control-service-body")).includes("Nothing was selected automatically")
    || textOf(document.getElementById("control-service-body")).includes("nothing was selected automatically"),
    "stale probe: note states no automatic selection");
  ok(scopedCards().length === 0, "stale probe: no other service is auto-selected under Services");
  ok(g("workspaceSelection") === "saved|svc-alpha", "stale probe: stale key retained, never rebound");
  // Control destination with the SAME stale key: the collection and grid stay
  // visible — a remembered stale service never hides the Control surface.
  nav("nav-control").click();
  ok(nav("services-collection").hidden === false,
    "stale probe: Control destination keeps the collection visible with a stale key");
  ok(document.getElementById("services").hidden === false,
    "stale probe: Control grid visible with a stale key");
  ok(controlService().hidden === true, "stale probe: scoped body hidden on the Control destination");
  ok(g("workspaceSelection") === "saved|svc-alpha", "stale probe: Control never clears the remembered key");
  ok(railByText("Overview").getAttribute("aria-current") === "true",
    "stale probe: Overview current on Control despite the stale remembered chip");
  // Restore the evidence routes so later sections see the real rail again;
  // the stale probe must not leak its empty configuration forward.
  routes.set("/api/configuration", savedConfigRoute);
  routes.set("/api/service-control", savedControlRoute);
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "restored evidence: the remembered key survives the route restoration");
  ok(Boolean(railByText("svc-alpha")), "restored evidence: svc-alpha chip is back in the rail");
  ok(navWrites() === 0, "visible-context probes sent no MUTATING requests of their own");

  // -- 10. Sign-out clears the selection (session-bound semantics).
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "selection set before sign-out");
  call('signedOut("logout")');
  ok(g("workspaceSelection") === null, "signedOut clears workspace selection");
  ok(document.getElementById("object-rail").hidden === true, "rail hidden after sign-out");
  ok(g("navDestination") === "control", "signedOut resets the nav presentation destination");
  ok(g("settingsNavOrigin") === null, "signedOut clears the settings dialog origin");

  // -- 11. Session-bound 401 semantics preserved (api() untouched): a 401
  //       whose request was sent under an older session must not sign out the
  //       newer session; a 401 under the current session still signs out.
  let releaseStale = null;
  route("/api/stale-probe", () => new Promise((resolve) => { releaseStale = resolve; }));
  storage.set("nexus.management.session", "sess-old");
  const stale = vm.runInContext("(async () => { session = 'sess-old'; try { await api('/api/stale-probe'); } catch (_) {} })()", context);
  call('session = "sess-new"'); // session changes while the request is in flight
  releaseStale({ status: 401, error: "session expired" });
  await stale.catch(() => {});
  ok(g("session") === "sess-new", "stale 401 from an older session does not sign out the current session");
  ok(apiCalls.some((entry) => entry.options.headers["X-Nexus-Session"] === "sess-old"),
    "stale request carried its own session header");
  route("/api/stale-probe", () => ({ status: 401, error: "session expired" }));
  const fresh = vm.runInContext("(async () => { session = 'sess-current'; try { await api('/api/stale-probe'); } catch (_) {} })()", context);
  await fresh.catch(() => {});
  ok(g("session") === "", "401 under the current session still signs out (unchanged semantics)");

  // -- 12. Review-2 closeLibrary visibility oracles (independent review #2,
  //       REVIEW-REPORT-2.md; probes F/G/H imported meaningfully): sections
  //       10-11 left the session signed out, so this section signs in through
  //       the REAL login-form submit wiring first — the same operator journey
  //       after a sign-out. closeLibrary may only focus a surface that is
  //       actually visible after renderWorkspace: the display-hidden scoped
  //       heading (the probe F repro) must never take focus on the Control
  //       destination, the visible scoped heading does under Services
  //       (probe G), restoreEditorOrigin keeps its guard (probe H), and a
  //       stale/ambiguous key under Services still scopes focus to the heading
  //       without silently selecting another service.
  const loginSubmit = nav("login-form").listeners.get("submit") || [];
  ok(loginSubmit.length === 1, "12: login-form has exactly one submit listener");
  route("/api/login", () => ({ csrf: "csrf-restore", session: "sess-restore" }));
  nav("token").value = "restored-admin-password";
  await loginSubmit[0]({ preventDefault() {} });
  ok(g("session") === "sess-restore", "12: sign-in restores the session through the real form path");
  ok(g("csrf") === "csrf-restore", "12: sign-in restores the CSRF token");
  ok(nav("login").hidden === true && nav("workspace").hidden === false,
    "12: login hidden and workspace visible after sign-in");
  ok(nav("object-rail").hidden === false, "12: the object rail is visible again after sign-in");
  ok(g("workspaceSelection") === null && g("navDestination") === "control",
    "12: a fresh sign-in starts on the Control destination with no selection");
  const writesAfterSignIn = navWrites(); // POST /api/login is counted; the probes must add none

  // 12a. Probe F (the Review-2 repro): Control destination with a retained
  // key — openLibrary then closeLibrary must focus the visible collection
  // library button, never the display-hidden scoped heading; the key stays.
  railByText("svc-alpha").click(); // Services destination, scoped visible
  nav("nav-control").click();      // Control destination, key retained
  ok(g("navDestination") === "control", "12a: Control destination with the retained key");
  ok(g("workspaceSelection") === "saved|svc-alpha", "12a: selected key retained");
  ok(controlService().hidden === true, "12a: scoped section display-hidden on the Control destination");
  ok(nav("services-collection").hidden === false, "12a: collection visible on the Control destination");
  ok(nav("library-open").hidden === false && nav("library-open").disabled === false,
    "12a: library-open visible and usable on the Control destination");
  railByText("VPN library").click(); // openLibrary(), default origin "overview"
  ok(g("controlView") === "library", "12a: library opened from the Control destination");
  nav("library-close").click();      // closeLibrary -> visible-surface fallback
  ok(g("controlView") === "overview", "12a: library closed back to overview");
  ok(controlService().hidden === true, "12a: scoped section still hidden after close");
  ok(nav("control-service-title") !== document.activeElement,
    "12a: close does NOT focus the display-hidden scoped heading");
  ok(nav("library-open") === document.activeElement,
    "12a: close focuses the visible collection library button");
  ok(document.activeElement.hidden === false && nav("services-collection").hidden === false,
    "12a: the focused library button is visible with its collection ancestor visible");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "12a: the key survives the library round trip untouched");
  ok(scopedCards().length === 0, "12a: scoped body cleared, nothing silently re-selected");
  ok(navWrites() === writesAfterSignIn, "12a: the library round trip sent no MUTATING requests");

  // 12b. Probe G: Services destination with a selection — the scoped section
  // IS visible, so the guarded scoped-heading focus is the correct target.
  railByText("svc-alpha").click();
  ok(g("navDestination") === "services", "12b: choosing a service is a Services-destination action");
  ok(controlService().hidden === false, "12b: scoped section visible under Services");
  railByText("VPN library").click();
  ok(g("controlView") === "library", "12b: library opened under Services");
  nav("library-close").click();
  ok(g("controlView") === "overview", "12b: library closed under Services");
  ok(controlService().hidden === false, "12b: scoped section still visible after close");
  ok(nav("control-service-title") === document.activeElement,
    "12b: close focuses the visible scoped heading under Services");
  ok(document.activeElement.hidden === false && controlService().hidden === false,
    "12b: the focused scoped heading is visible with its section ancestor visible");
  ok(g("workspaceSelection") === "saved|svc-alpha", "12b: key retained under Services");
  ok(scopedCards().length === 1 && textOf(scopedCards()[0]).includes("svc-alpha"),
    "12b: scoped body still shows the exact remembered service");

  // 12c. Stale/ambiguous key under Services: the scoped section stays visible
  // with the removal note; close scopes focus to that heading and no other
  // service is ever selected. The evidence routes are restored afterwards.
  const configRoute12 = routes.get("/api/configuration");
  const controlRoute12 = routes.get("/api/service-control");
  routes.set("/api/configuration", () => ({ revision: "rev-12", services: [] }));
  routes.set("/api/service-control", () => ({
    configuration_revision: "rev-12", runtime_binding: "configured",
    qualification_acquisition: "none", services: [],
  }));
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-alpha", "12c: stale key retained, never rebound");
  ok(controlService().hidden === false, "12c: scoped section visible under Services with the stale key");
  ok(textOf(document.getElementById("control-service-body")).includes("no longer available"),
    "12c: the removal note is stated");
  railByText("VPN library").click();
  ok(g("controlView") === "library", "12c: library opened with the stale key");
  nav("library-close").click();
  ok(g("controlView") === "overview", "12c: library closed with the stale key");
  ok(nav("control-service-title") === document.activeElement,
    "12c: close scopes focus to the visible scoped heading for the stale key");
  ok(document.activeElement.hidden === false && controlService().hidden === false,
    "12c: the focused heading is visible with its section ancestor visible");
  ok(scopedCards().length === 0, "12c: no other service silently selected for the stale key");
  routes.set("/api/configuration", configRoute12);
  routes.set("/api/service-control", controlRoute12);
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "12c: the remembered key survives the evidence restoration");
  ok(Boolean(railByText("svc-alpha")), "12c: svc-alpha chip is back in the rail");

  // 12d. Probe H: restoreEditorOrigin on the Control destination with the
  // retained key — the same visibility guard; it must NOT focus the hidden
  // scoped heading and falls through to the visible collection control
  // (add-service, or the appbar refresh if add-service is blocked).
  nav("nav-control").click();
  ok(controlService().hidden === true, "12d: scoped section hidden on the Control destination");
  call("restoreEditorOrigin(null)");
  ok(nav("control-service-title") !== document.activeElement,
    "12d: restoreEditorOrigin does NOT focus the hidden scoped heading");
  ok(document.activeElement.hidden === false && nav("services-collection").hidden === false,
    "12d: the restored focus target is visible with its collection ancestor visible");
  ok(nav("add-service") === document.activeElement,
    "12d: restoreEditorOrigin falls through to the visible add-service control");
  ok(navWrites() === writesAfterSignIn, "12: section 12 sent no MUTATING requests of its own");
  nav("control-service-clear").click();
  ok(g("workspaceSelection") === null, "12: cleanup clears the selection");

  // -- 13. V10 selected-service workspace (slice 2, 2026-12-14): four
  //       presentation sections (Overview / Configuration / Connection evidence
  //       / Route & impact) over the selected service. Presentation-only:
  //       every section switch issues zero HTTP, never changes the selection,
  //       destination or draft, and is session-bound. The Overview section
  //       keeps owning the exact existing scoped card — no duplicated builder.
  // Sections 8–12 left the reduced rev-2 routes in place (their own contracts
  // depend on them); section 13 is last, so it restores the full fixture
  // routes before probing. No earlier assertion runs after this point.
  routes.set("/api/configuration", () => configurationFixture());
  routes.set("/api/service-control", () => controlFixture);
  await call("refresh()");
  const writes13 = navWrites();
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "13: selection re-established for the section probes");
  ok(g("workspaceTab") === "overview", "13: a new selection always starts at Overview");
  const body13 = document.getElementById("control-service-body");
  const tab13 = (key) => [...body13.querySelectorAll('[role="tab"]')]
    .find((node) => node.id === `workspace-tab-${key}`);
  const panel13 = (key) => [...body13.querySelectorAll('[role="tabpanel"]')]
    .find((node) => node.id === `workspace-panel-${key}`);
  function fireKey(node, key) {
    for (const handler of node.listeners.get("keydown") || []) {
      handler({ key, preventDefault() {} });
    }
  }
  const lists13 = [...body13.querySelectorAll('[role="tablist"]')];
  ok(lists13.length === 1 && lists13[0].getAttribute("aria-label") === "Service sections",
    "13: exactly one labeled tablist renders above the sections");
  const tabs13 = [...body13.querySelectorAll('[role="tab"]')];
  ok(tabs13.map((node) => textOf(node).trim()).join("|")
    === "Overview|Configuration|Connection evidence|Route & impact",
    "13: the landed tab order renders in the declaration order");
  ok(tabs13.length === 4 && tabs13.every((node) =>
    node.getAttribute("aria-controls") === `workspace-panel-${node.id.slice("workspace-tab-".length)}`),
    "13: every tab controls its own panel id");
  ok(tabs13.filter((node) => node.getAttribute("aria-selected") === "true").length === 1
    && tab13("overview").getAttribute("aria-selected") === "true"
    && tab13("overview").getAttribute("aria-current") === "page",
    "13: exactly one selected tab — Overview — marked current for the existing selected styling");
  ok(tabs13.map((node) => node.tabIndex).join(",") === "0,-1,-1,-1",
    "13: roving tabindex — only the active tab is tabbable");
  const panels13 = [...body13.querySelectorAll('[role="tabpanel"]')];
  ok(panels13.length === 4 && panels13.every((node) =>
    node.getAttribute("aria-labelledby") === `workspace-tab-${node.id.slice("workspace-panel-".length)}`)
    && panels13.every((node) => node.tabIndex === 0),
    "13: four panels labelled by their tabs, each focusable");
  ok(panels13.filter((node) => node.hidden === false).length === 1
    && panel13("overview").hidden === false
    && panels13.filter((node) => node !== panel13("overview")).every((node) => node.hidden === true),
    "13: only the Overview panel is visible at selection");
  ok(scopedCards().length === 1 && textOf(panel13("overview")).includes("svc-alpha"),
    "13: the Overview section still owns exactly the one existing scoped card");

  // 13a. Pointer activation of Configuration. The stub click() does not move
  //      focus, so focus() first emulates the browser: the section key rides
  //      the existing guarded focus restore, keeping focus on the new tab.
  tab13("configuration").focus();
  tab13("configuration").click();
  ok(g("workspaceTab") === "configuration", "13a: clicking a section activates it");
  ok(navWrites() === writes13, "13a: section clicks issue zero HTTP of any method");
  ok(g("workspaceSelection") === "saved|svc-alpha" && g("navDestination") === "services",
    "13a: the selection and destination are untouched by a section switch");
  ok(document.activeElement === tab13("configuration"),
    "13a: focus stays on the activated section through the re-render");
  ok(panels13.filter((node) => node.hidden === false).length === 1
    && panel13("configuration").hidden === false,
    "13a: exactly the Configuration panel is visible");
  ok(scopedCards().length === 1 && panel13("overview").hidden === true,
    "13a: the scoped card survives, hidden inside the Overview panel");
  ok(textOf(panel13("configuration")).includes("svc-alpha")
    && textOf(panel13("configuration")).includes("9001")
    && textOf(panel13("configuration")).includes("de-fra-01")
    && textOf(panel13("configuration")).includes("10.20.0.5:9001")
    && textOf(panel13("configuration")).includes("connectivity unverified"),
    "13a: read-only facts show identity, port, membership and configured address");
  const edit13 = [...panel13("configuration").querySelectorAll("button")]
    .find((node) => textOf(node).trim() === "Edit configuration");
  ok(Boolean(edit13) && edit13.disabled === false,
    "13a: the existing guided editor is offered for the saved service, enabled by the card's policy");
  edit13.click();
  ok(g("controlView") === "editor" && document.getElementById("editor").hidden === false,
    "13a: Edit opens the existing editor — no second editing surface");
  ok(g("draft") && g("draft").values.service_id === "svc-alpha",
    "13a: the draft is bound to the selected service");
  ok(navWrites() === writes13, "13a: opening the editor issues zero HTTP");
  document.getElementById("cancel-edit").click();
  ok(g("controlView") === "overview" && g("draft") === null,
    "13a: the existing cancel path closes the editor cleanly");
  ok(g("workspaceTab") === "configuration" && panel13("configuration").hidden === false,
    "13a: the active section survives the editor round trip");

  // 13b. Connection evidence: bound observation fields only, through the
  //      existing formatters, plus the honest unobserved-listener copy.
  tab13("evidence").focus();
  tab13("evidence").click();
  ok(g("workspaceTab") === "evidence", "13b: the evidence section activates");
  ok(navWrites() === writes13, "13b: no HTTP was issued by the section switch");
  ok(panel13("evidence").hidden === false,
    "13b: the evidence panel is the visible one");
  ok(textOf(panel13("evidence")).includes("Available · last observed request")
    && textOf(panel13("evidence")).includes("gen-a")
    && textOf(panel13("evidence")).includes("rev-1")
    && textOf(panel13("evidence")).includes("Passive runtime request"),
    "13b: bound availability, generation, revision and evidence kind render via the existing formatters");
  ok(!textOf(panel13("evidence")).includes("Time unknown"),
    "13b: the bound observation time renders, never a placeholder");
  ok(textOf(panel13("evidence")).includes("Observed listener identity and exit address are not part of the bound status evidence"),
    "13b: unobserved listener/exit facts are stated as absent, never fabricated");

  // 13c. Route & impact: membership, address, recorded blockers and the
  //      explicit action-review boundary.
  tab13("route").focus();
  tab13("route").click();
  ok(g("workspaceTab") === "route", "13c: the route section activates");
  ok(navWrites() === writes13, "13c: no HTTP was issued by the section switch");
  ok(textOf(panel13("route")).includes("de-fra-01")
    && textOf(panel13("route")).includes("10.20.0.5:9001"),
    "13c: membership and configured address render as facts");
  ok(textOf(panel13("route")).includes("No control blocker is recorded for this service."),
    "13c: the recorded blocker state is reported honestly");
  ok(textOf(panel13("route")).includes("Route impact is estimated only during an explicit action review")
    && textOf(panel13("route")).includes("Lifecycle state alone is not evidence of availability."),
    "13c: no action is authorized from this section; lifecycle is not evidence");

  // 13d. Refresh preserves the same section on the same key (presentation
  //      state is session-bound, not refresh-bound).
  await call("refresh()");
  ok(g("workspaceTab") === "route" && g("workspaceSelection") === "saved|svc-alpha",
    "13d: the section and selection survive the refresh on the same key");
  ok(panel13("route").hidden === false
    && [...body13.querySelectorAll('[role="tabpanel"]')].filter((node) => node.hidden === false).length === 1,
    "13d: the refreshed strip shows exactly the same visible panel");
  ok(navWrites() === writes13, "13d: the refresh itself sent no MUTATING requests");

  // 13e. Keyboard activation: Arrow/Home/End with wrap-around, automatic
  //      activation and focus on the new tab; unhandled keys do nothing.
  fireKey(tab13("route"), "Home");
  ok(g("workspaceTab") === "overview" && document.activeElement === tab13("overview"),
    "13e: Home activates the first section and focuses it");
  fireKey(tab13("overview"), "ArrowLeft");
  ok(g("workspaceTab") === "route" && document.activeElement === tab13("route"),
    "13e: ArrowLeft wraps from the first to the last section");
  fireKey(tab13("route"), "ArrowDown");
  ok(g("workspaceTab") === "overview" && document.activeElement === tab13("overview"),
    "13e: ArrowDown wraps from the last to the first section");
  fireKey(tab13("overview"), "ArrowRight");
  ok(g("workspaceTab") === "configuration" && document.activeElement === tab13("configuration"),
    "13e: ArrowRight moves to the next section");
  fireKey(tab13("configuration"), "End");
  ok(g("workspaceTab") === "route" && document.activeElement === tab13("route"),
    "13e: End activates the last section");
  fireKey(tab13("route"), "Enter");
  ok(g("workspaceTab") === "route", "13e: an unhandled key changes nothing");
  ok(navWrites() === writes13, "13e: keyboard activation issues zero HTTP");
  ok(g("workspaceSelection") === "saved|svc-alpha" && g("navDestination") === "services",
    "13e: keyboard activation never changes the selection or destination");

  // 13f. A new selection resets the section to Overview — section state never
  //      carries across objects.
  railByText("svc-beta").click();
  ok(g("workspaceTab") === "overview" && g("workspaceSelection") === "saved|svc-beta",
    "13f: selecting another service resets the section to Overview");
  ok(panel13("overview").hidden === false && textOf(panel13("overview")).includes("svc-beta")
    && scopedCards().length === 1,
    "13f: the new service's scoped card renders in the Overview section");
  ok(textOf(panel13("configuration")).includes("svc-beta") && textOf(panel13("configuration")).includes("10.20.0.6:9002"),
    "13f: the hidden Configuration panel is rebuilt for the new selection, not stale");

  // 13g. Sign-out resets the session-bound section state.
  call('signedOut("logout")');
  ok(g("workspaceTab") === "overview" && g("workspaceSelection") === null,
    "13g: sign-out clears the selection and resets the section state");
  ok(navWrites() === writes13, "13: section 13 sent no MUTATING requests of its own");

  // -- 14. Slice-2 remediation probes (2026-12-15): honest membership
  //       qualification from the real inventory, retained-needs-review for a
  //       member missing from the library, runtime-only labelling that never
  //       claims a saved membership, the conditional freshness claim on stale
  //       evidence, and the strictly separated route facts. Section 13g left
  //       the session signed out, so this section signs in through the REAL
  //       login-form submit wiring first — the same operator journey after a
  //       sign-out. The fixture routes from section 13 are still in place, so
  //       only the probe-specific overrides below are added and restored.
  const loginSubmit14 = nav("login-form").listeners.get("submit") || [];
  ok(loginSubmit14.length === 1, "14: login-form has exactly one submit listener");
  route("/api/login", () => ({ csrf: "csrf-slice2", session: "sess-slice2" }));
  nav("token").value = "restored-admin-password";
  await loginSubmit14[0]({ preventDefault() {} });
  ok(g("session") === "sess-slice2", "14: sign-in restores the session through the real form path");
  ok(nav("login").hidden === true && nav("workspace").hidden === false,
    "14: login hidden and workspace visible after sign-in");
  const writes14 = navWrites(); // POST /api/login is counted; the probes must add none
  const body14 = document.getElementById("control-service-body");
  const tab14 = (key) => [...body14.querySelectorAll('[role="tab"]')]
    .find((node) => node.id === `workspace-tab-${key}`);
  const panel14 = (key) => [...body14.querySelectorAll('[role="tabpanel"]')]
    .find((node) => node.id === `workspace-panel-${key}`);
  function open14(key) {
    tab14(key).focus();
    tab14(key).click();
    ok(g("workspaceTab") === key, `14: the ${key} section activates`);
  }

  // 14a. Saved membership qualification: the saved desired revision is bound
  //      from the real record and every member carries its existing inventory
  //      qualification — never a second, invented qualification path.
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "14a: svc-alpha selected for the remediation probes");
  open14("configuration");
  ok(textOf(panel14("configuration")).includes("Saved desired revision"),
    "14a: the saved desired revision fact is present for a saved service");
  ok(textOf(panel14("configuration")).includes("de-fra-01 · Profile valid — connectivity unverified"),
    "14a: the saved member carries its existing inventory qualification");
  ok(textOf(panel14("configuration")).includes("1 explicit endpoint · connectivity unverified"),
    "14a: the membership count fact states connectivity is unverified");
  ok(!textOf(panel14("configuration")).includes("missing from the current library"),
    "14a: no missing-member note for a member present in the library");
  ok(navWrites() === writes14, "14a: the configuration probe issued zero HTTP");

  // 14b. A member missing from the current library is retained-needs-review,
  //      never inferred statically valid. Override only the configuration route.
  route("/api/configuration", () => ({
    revision: "rev-1",
    services: [
      { service_id: "svc-alpha", port: 9001, region: "*", endpoint_ids: ["de-fra-01", "se-sto-99"],
        incarnation: "inc-a", desired_revision: 3, configured_address: "10.20.0.5:9001" },
      { service_id: "svc-beta", port: 9002, region: "eu", endpoint_ids: ["nl-ams-01"],
        incarnation: "inc-b", desired_revision: 1, configured_address: "10.20.0.6:9002" },
      { port: 9003, region: "*", endpoint_ids: null },
      { port: 9005, region: "*", endpoint_ids: null },
      { port: 9005, region: "*", endpoint_ids: null },
    ],
  }));
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-alpha" && g("workspaceTab") === "configuration",
    "14b: the selection and section survive the configuration refresh");
  ok(textOf(panel14("configuration")).includes("se-sto-99 · missing from the current library — retained, needs review"),
    "14b: the member missing from the library is retained-needs-review, never inferred valid");
  ok(textOf(panel14("configuration")).includes("de-fra-01 · Profile valid — connectivity unverified"),
    "14b: the known member keeps its existing qualification alongside the missing one");
  ok(textOf(panel14("configuration")).includes("2 explicit endpoints · connectivity unverified"),
    "14b: the membership count reflects both saved members");
  ok(navWrites() === writes14, "14b: the override refresh issued no MUTATING requests");

  // 14c. Route & impact: the three membership facts stay strictly separate —
  //      saved desired, last applied, retained runtime — and applied membership
  //      is a recorded claim, never observed routing. Scope is stated as only
  //      this service's configured listener.
  routes.set("/api/configuration", () => configurationFixture());
  await call("refresh()");
  open14("route");
  ok(textOf(panel14("route")).includes("Saved desired membership"),
    "14c: the saved desired membership fact is present");
  ok(textOf(panel14("route")).includes("Last applied membership"),
    "14c: the last applied membership fact is present");
  ok(textOf(panel14("route")).includes("Retained runtime membership"),
    "14c: the retained runtime membership fact is present");
  ok(textOf(panel14("route")).includes("Applied membership is a recorded claim, not observed routing."),
    "14c: applied membership is stated as a recorded claim, not observed routing");
  ok(textOf(panel14("route")).includes("Only traffic sent through this service's configured listener is in scope."),
    "14c: the route scope is stated as this listener only");
  ok(textOf(panel14("route")).includes("Device-wide traffic") && textOf(panel14("route")).includes("Not established."),
    "14c: device-wide protection is stated as not established");
  ok(textOf(panel14("route")).includes("DNS / domains / fallback") && textOf(panel14("route")).includes("No verified route policy evidence."),
    "14c: DNS/domain/fallback scope is stated as not verified");
  ok(navWrites() === writes14, "14c: the route probe issued no HTTP");

  // 14d. Runtime-only record: the process-local retained intent is labelled as
  //      retained runtime membership — never as a saved endpoint membership —
  //      and the saved/applied facts state nothing is recorded.
  railByText("svc-orphan").click();
  ok(g("workspaceSelection") === "runtime|svc-orphan", "14d: the runtime-only entry is selected by its own key");
  open14("configuration");
  ok(textOf(panel14("configuration")).includes("Retained runtime membership"),
    "14d: the retained intent is labelled as runtime membership");
  ok(!textOf(panel14("configuration")).includes("Saved endpoint membership"),
    "14d: a process-local intent is never labelled as saved membership");
  ok(textOf(panel14("configuration")).includes("Runtime-only record"),
    "14d: the runtime-only state is stated honestly");
  ok(!textOf(panel14("configuration")).includes("Saved desired revision"),
    "14d: no saved desired revision is invented for a runtime-only record");
  open14("route");
  ok(textOf(panel14("route")).includes("Saved desired membershipNot recorded for this service."),
    "14d: the saved desired fact states nothing is recorded for a runtime-only record");
  ok(textOf(panel14("route")).includes("Last applied membershipNot recorded for this service."),
    "14d: no applied membership is claimed for a runtime-only record");
  ok(textOf(panel14("route")).includes("Retained runtime membershipde-fra-01"),
    "14d: the retained runtime membership renders as its own fact");
  ok(!textOf(panel14("route")).includes("Applied membership is a recorded claim"),
    "14d: no recorded-claim note without an applied record");
  ok(navWrites() === writes14, "14d: the runtime-only probe issued no HTTP");

  // 14e. Connection evidence on a stale record: the freshness claim is
  //      conditional — a stale record states "historical or stale; not current
  //      availability" and never claims "fresh bound request only".
  railByText("svc-alpha").click();
  route("/api/status", () => ({
    configuration_revision: "rev-1",
    services: [{
      port: 9001, service_id: "svc-alpha", desired_revision: 3, availability: "available",
      current_generation: "gen-a", fresh_for_seconds: 999, history_storage: "memory_only",
      history: [{ observed_at: NOW, availability: "available", desired_revision: 3, generation: "gen-a" }],
      incidents: [],
      last_observation: { configuration_revision: "rev-1", desired_revision: 3, generation: "gen-a",
        evidence: "passive_runtime_request", before_restart: false, observed_at: NOW,
        availability: "available" } },
    { port: 9002, service_id: "svc-beta", desired_revision: 1, availability: "degraded",
      current_generation: "gen-b", fresh_for_seconds: 30, history_storage: "memory_only",
      history: [{ observed_at: NOW, availability: "degraded", desired_revision: 1, generation: "gen-b" }],
      incidents: [],
      last_observation: { configuration_revision: "rev-1", desired_revision: 1, generation: "gen-b",
        evidence: "passive_runtime_request", before_restart: false, observed_at: NOW,
        availability: "degraded" } },
    ],
  }));
  await call("refresh()");
  open14("evidence");
  ok(textOf(panel14("evidence")).includes("historical or stale; not current availability"),
    "14e: the stale record states it is historical or stale, not current availability");
  ok(!textOf(panel14("evidence")).includes("fresh bound request only"),
    "14e: the fresh bound request claim never appears on a stale record");
  ok(textOf(panel14("evidence")).includes("Availability unknown · no fresh bound request"),
    "14e: the joined availability renders through the existing formatter");
  ok(textOf(panel14("evidence")).includes("Observed listener identity and exit address are not part of the bound status evidence"),
    "14e: unobserved listener/exit facts remain stated as absent");
  ok(navWrites() === writes14, "14e: the stale probe issued no HTTP");

  // 14f. Restore the fixture routes and the signed-out baseline so the harness
  //      ends in the same state it would have ended in without section 14.
  route("/api/status", statusFixture);
  routes.set("/api/configuration", () => configurationFixture());
  route("/api/login", () => ({ csrf: "csrf-restore", session: "sess-restore" }));
  await call("refresh()");
  ok(g("workspaceSelection") === "saved|svc-alpha",
    "14f: the selection survives the fixture restoration");
  ok(navWrites() === writes14, "14: section 14 sent no MUTATING requests of its own");

  // -- 15. V10 control-collection behaviour slice (2026-12-15). Everything
  //       below measures the ACTUAL mounted stub DOM: track order, mounted
  //       health/cleanup/runtime labels, real name-button bindings, and the
  //       pure-display search filter. No call spies: visibility means a real
  //       child of the card, and text means the mounted text content. The
  //       section ends signed out (like section 13g) so the harness leaves no
  //       session behind.
  ok(g("workspaceSelection") === "saved|svc-alpha", "15: entering from the 14f state with the saved selection");
  const writes15 = navWrites();
  railByText("Overview").click();
  ok(g("workspaceSelection") === null && document.getElementById("services").hidden === false,
    "15: the rail Overview entry clears the selection and shows the collection");
  ok(document.activeElement === document.getElementById("control-title"),
    "15: clearing the selection focuses the global control title");

  // 15a. The status track is ACTUALLY mounted: every card carries the fixed
  //      identity/status/address/rule/actions/details order as direct children,
  //      and the health, cleanup and runtime labels live inside the mounted
  //      status track — never a detached build product.
  const trackOf = (card, name) => card.childNodes.find((node) =>
    node.nodeType === 1 && (node.className || "").split(/\s+/).includes(name));
  const cardByLabel = (label) => overviewCards().find((card) => textOf(card).includes(label));
  for (const card of overviewCards()) {
    const shapes = card.childNodes.filter((node) => node.nodeType === 1).map((node) => {
      const classes = (node.className || "").split(/\s+/);
      if (node.tagName === "HR" && classes.includes("nx-rule")) return "rule";
      return ["nx-v10-service-identity", "nx-v10-service-status", "nx-v10-service-address",
        "nx-v10-service-actions", "nx-v10-service-details"].find((name) => classes.includes(name))
        || `?${node.tagName}`;
    });
    ok(shapes.join(",") === "nx-v10-service-identity,nx-v10-service-status,nx-v10-service-address,"
      + "rule,nx-v10-service-actions,nx-v10-service-details",
    `15a: card "${textOf(card).slice(0, 24)}" mounts the six tracks in the fixed order`);
  }
  const alphaStatus = trackOf(cardByLabel("svc-alpha"), "nx-v10-service-status");
  ok(Boolean(alphaStatus), "15a: the svc-alpha status track exists as a mounted child");
  ok(Boolean(trackOf(cardByLabel("svc-alpha"), "nx-v10-service-address"))
    && Boolean(trackOf(cardByLabel("svc-beta"), "nx-v10-service-address"))
    && Boolean(trackOf(cardByLabel("svc-orphan"), "nx-v10-service-address"))
    && Boolean(trackOf(cardByLabel("svc-alpha"), "nx-v10-service-actions"))
    && Boolean(trackOf(cardByLabel("svc-beta"), "nx-v10-service-actions"))
    && Boolean(trackOf(cardByLabel("svc-orphan"), "nx-v10-service-actions"))
    && Boolean(trackOf(cardByLabel("svc-alpha"), "nx-v10-service-details"))
    && Boolean(trackOf(cardByLabel("svc-beta"), "nx-v10-service-details"))
    && Boolean(trackOf(cardByLabel("svc-orphan"), "nx-v10-service-details")),
    "15a: identity, status, address, actions and details tracks are all mounted on real cards");
  const alphaBadge = queryAll(alphaStatus, ".nx-state").find((node) => node.className.includes("nx-operational"));
  ok(Boolean(alphaBadge) && alphaBadge.parentNode === alphaStatus,
    "15a: the operational health badge is mounted inside the status track");
  ok(Boolean(alphaBadge) && alphaBadge.dataset.healthPort === "9001",
    "15a: the mounted badge carries the real health port");
  ok(Boolean(alphaBadge) && textOf(alphaBadge).includes("Available · last observed request"),
    "15a: the mounted badge states the real observed availability, not a green guess");
  ok(textOf(alphaStatus).includes("Last request successful"),
    "15a: the observed-success summary is mounted in the status track");
  const betaStatus = trackOf(cardByLabel("svc-beta"), "nx-v10-service-status");
  ok(queryAll(betaStatus, ".nx-state").some((node) => node.className.includes("nx-degraded")
    && textOf(node).includes("Degraded · request incident")),
    "15a: svc-beta mounts the degraded health badge from incident evidence");
  ok(textOf(betaStatus).includes("Request incident"),
    "15a: the degraded summary is explicit in the mounted status track, never green");
  const orphanCard = cardByLabel("svc-orphan");
  const orphanStatus = trackOf(orphanCard, "nx-v10-service-status");
  ok(queryAll(orphanStatus, ".nx-state").some((node) => node.className.includes("nx-unknown")
    && textOf(node).includes("Availability unknown · no fresh bound request")),
    "15a: the runtime-only record mounts an unknown-state badge, never an invented health");
  ok(textOf(orphanStatus).includes("No saved desired service. Process-local runtime record retained for review and cleanup."),
    "15a: the runtime-only note is mounted inside the status track");
  ok(textOf(cardByLabel("Legacy listener 9003")).includes("Availability unknown"),
    "15a: the anonymous legacy card keeps its truthful unknown-availability summary");
  // The cleanup label is mounted in the status track only while the control
  // projection actually requires cleanup — and it disappears with the evidence.
  route("/api/service-control", () => ({
    ...controlFixture,
    services: controlFixture.services.map((row) => row.service_id === "svc-beta"
      ? { ...row, cleanup_required: true } : row),
  }));
  await call("refresh()");
  const cleanupStatus = trackOf(cardByLabel("svc-beta"), "nx-v10-service-status");
  ok(queryAll(cleanupStatus, ".nx-state").some((node) => textOf(node).includes("Cleanup required · retained intent must be reviewed")),
    "15a: the cleanup label is mounted inside the status track when cleanup is required");
  ok(textOf(cleanupStatus).includes("Cleanup required — review retained Stop"),
    "15a: the cleanup summary is mounted beside the health evidence, not instead of it");
  routes.set("/api/service-control", controlFixture);
  await call("refresh()");
  ok(!queryAll(trackOf(cardByLabel("svc-beta"), "nx-v10-service-status"), ".nx-state")
    .some((node) => textOf(node).includes("Cleanup required")),
    "15a: the cleanup label disappears when the restored evidence no longer requires cleanup");
  // No fictitious metrics: the status track carries only the truthful summary,
  // badge, conditional labels and notes — never latency, provider or KPI rows.
  for (const card of overviewCards()) {
    const status = trackOf(card, "nx-v10-service-status");
    ok(!/latency|provider|KPI|throughput|mbps/i.test(textOf(status)),
      "15a: the status track invents no latency, provider, throughput or KPI rows");
  }

  // 15b. Identity name is a control ONLY through the exact selectionKeys
  //      binding the caller passed; ambiguous keys render plain headings.
  const alphaName = queryAll(trackOf(cardByLabel("svc-alpha"), "nx-v10-service-identity"), "button")
    .find((node) => node.classList.contains("nx-v10-service-name"));
  ok(Boolean(alphaName) && textOf(alphaName).trim() === "svc-alpha",
    "15b: the svc-alpha name is a mounted name button, not a plain heading");
  ok(Boolean(alphaName) && alphaName.dataset.presentationKey === JSON.stringify(["svc-alpha", 9001, "identity"]),
    "15b: the name button carries its real identity presentation key");
  alphaName.click();
  ok(g("workspaceSelection") === "saved|svc-alpha" && g("navDestination") === "services",
    "15b: clicking the name selects exactly the key the caller bound");
  ok(document.activeElement === document.getElementById("control-service-title"),
    "15b: name selection focuses the scoped service title");
  const scopedStatus = trackOf(scopedCards()[0], "nx-v10-service-status");
  ok(Boolean(scopedStatus) && queryAll(scopedStatus, ".nx-state").some((node) => node.className.includes("nx-operational")),
    "15b: the scoped card is the SAME builder — the status track is mounted there too");
  railByText("Overview").click();
  ok(document.getElementById("services").hidden === false, "15b: returning to the collection keeps the grid mounted");
  const orphanName = queryAll(trackOf(cardByLabel("svc-orphan"), "nx-v10-service-identity"), "button")
    .find((node) => node.classList.contains("nx-v10-service-name"));
  ok(Boolean(orphanName) && orphanName.dataset.presentationKey === JSON.stringify(["svc-orphan", 9004, "identity"]),
    "15b: the runtime-only name button binds its runtime key");
  orphanName.click();
  ok(g("workspaceSelection") === "runtime|svc-orphan", "15b: the runtime-only name selects the runtime key");
  railByText("Overview").click();
  const legacyCard = cardByLabel("Legacy listener 9003");
  const legacyName = queryAll(trackOf(legacyCard, "nx-v10-service-identity"), "button")
    .find((node) => node.classList.contains("nx-v10-service-name"));
  ok(Boolean(legacyName) && legacyName.dataset.presentationKey === JSON.stringify([null, 9003, "identity"]),
    "15b: the unique anonymous legacy name button binds its legacy key");
  legacyName.click();
  ok(g("workspaceSelection") === "legacy|9003", "15b: the legacy name selects the legacy key");
  railByText("Overview").click();
  const ambiguousCards = overviewCards().filter((card) => textOf(card).includes("Legacy listener 9005"));
  ok(ambiguousCards.length === 2, "15b: both duplicate-port cards are present in the collection");
  // The stub tag selector only matches purely alphabetic names, so the plain
  // heading is inspected directly instead of queried as "h3".
  ok(ambiguousCards.every((card) => {
    const identity = trackOf(card, "nx-v10-service-identity");
    const titleBox = identity ? identity.childNodes.find((node) => node.tagName === "DIV") : null;
    const headings = titleBox ? titleBox.childNodes.filter((node) => node.nodeType === 1 && node.tagName === "H3") : [];
    return queryAll(identity, "button").length === 0
      && headings.length === 1 && textOf(headings[0]).trim() === "Legacy listener 9005";
  }), "15b: ambiguous identity renders a plain heading — no button, no other-object selection");
  // The busy guard: while busy, the name button never changes the selection.
  call("setBusy(true)");
  alphaName.click();
  ok(g("workspaceSelection") === null, "15b: a name click while busy never changes the selection");
  call("setBusy(false)");

  // 15c. Search is a pure display filter: service-id substring, port substring
  //      and exact endpoint id — and it mutates NOTHING underneath.
  const searchInput = document.getElementById("service-search");
  ok((searchInput.listeners.get("input") || []).length === 1,
    "15c: exactly one search input listener is wired");
  const railCount = railButtons().length;
  const snapshotBefore = JSON.stringify(g("snapshot"));
  const controlBefore = JSON.stringify(g("controlProjection"));
  const selectionBefore = g("workspaceSelection");
  const callsBefore = apiCalls.length;
  const typeSearch = (value) => {
    searchInput.value = value;
    for (const handler of searchInput.listeners.get("input") || []) handler({ target: searchInput });
  };
  typeSearch("svc-beta");
  ok(overviewCards().length === 1 && textOf(overviewCards()[0]).includes("svc-beta"),
    "15c: the id substring narrows the grid to the matching service only");
  ok(!textOf(document.getElementById("services")).includes("svc-alpha"),
    "15c: non-matching services leave the visible grid");
  ok(document.getElementById("service-count").hidden === false
    && textOf(document.getElementById("service-count")) === "Showing 1 of 6 service records. Search changes only what is displayed; selection, eligibility, drafts and retained runtime records are unchanged.",
    "15c: the count states the visible/total truth for an id-substring search");
  typeSearch("9002");
  ok(overviewCards().length === 1 && textOf(overviewCards()[0]).includes("svc-beta"),
    "15c: the port substring matches the configured port");
  typeSearch("NL-AMS-01");
  ok(overviewCards().length === 1 && textOf(overviewCards()[0]).includes("svc-beta"),
    "15c: an exact endpoint id matches case-insensitively");
  typeSearch("de-fra-01");
  ok(overviewCards().length === 2
    && overviewCards().some((card) => textOf(card).includes("svc-alpha"))
    && overviewCards().some((card) => textOf(card).includes("svc-orphan")),
    "15c: an exact endpoint id matches every record bound to it — saved and runtime-only");
  typeSearch("de-fra");
  ok(overviewCards().length === 0, "15c: an endpoint SUBSTRING does not match — only exact endpoint ids");
  ok(textOf(document.getElementById("services")).includes("No records match this search")
    && textOf(document.getElementById("services")).includes("The saved configuration and retained runtime records are unchanged."),
    "15c: an empty result states the filter, not an availability or configuration claim");
  ok(!textOf(document.getElementById("services")).includes("No services configured")
    && !textOf(document.getElementById("services")).includes("Saved configuration unavailable"),
    "15c: a filtered-empty grid is never rendered as configuration-empty or unavailable");
  ok(document.getElementById("service-count").hidden === false
    && textOf(document.getElementById("service-count")) === "Showing 0 of 6 service records. Search changes only what is displayed; selection, eligibility, drafts and retained runtime records are unchanged.",
    "15c: the empty-result count is truthful about visible versus total");
  typeSearch("");
  ok(overviewCards().length === 6 && document.getElementById("service-count").hidden === true
    && textOf(document.getElementById("service-count")) === "",
    "15c: clearing the search restores every card and hides the count");
  ok(apiCalls.length === callsBefore, "15c: search renders from local state — zero HTTP of any kind");
  ok(railButtons().length === railCount, "15c: the object rail is untouched by the search");
  ok(g("workspaceSelection") === selectionBefore, "15c: the selection is untouched by the search");
  ok(JSON.stringify(g("snapshot")) === snapshotBefore && JSON.stringify(g("controlProjection")) === controlBefore,
    "15c: snapshot and control projection are untouched by the search");
  // Search never widens eligibility: the ambiguous cards stay headings.
  typeSearch("9005");
  ok(overviewCards().length === 2 && overviewCards().every((card) =>
    queryAll(trackOf(card, "nx-v10-service-identity"), "button").length === 0),
    "15c: filtering to the ambiguous port never turns ambiguous identities into controls");
  typeSearch("");

  // 15d. The scoped Overview reuses the same builder: selecting from the rail
  //       shows one card whose content equals the collection card's content.
  railByText("svc-alpha").click();
  ok(scopedCards().length === 1 && textOf(scopedCards()[0]) === textOf(cardByLabel("svc-alpha")),
    "15d: the scoped card is the same builder output as the collection card");
  ok(Boolean(trackOf(scopedCards()[0], "nx-v10-service-status"))
    && queryAll(trackOf(scopedCards()[0], "nx-v10-service-status"), ".nx-state").length >= 1,
    "15d: the scoped card mounts the same status track with its health badge");

  // 15e. Sign-out clears the session-bound search state completely.
  call('signedOut("logout")');
  ok(g("servicesSearchQuery") === "" && searchInput.value === "",
    "15e: sign-out clears both the search state and the visible input value");
  ok(navWrites() === writes15, "15: section 15 sent no MUTATING requests of its own");

  // -- 16. V10 endpoint-editor STAGE A behavior slice (2026-12-15). The real
  //       editor markup (2-column browse + selection tray) and its
  //       presentation-only section navigation are replayed through the mounted
  //       stub DOM: the tray lists every exact draft member — including
  //       search-hidden, missing and blocked ids — with the existing
  //       qualification text, tray Remove deletes only that id, and the section
  //       nav moves focus/aria-current with zero HTTP. Section 15 ended signed
  //       out, so this section signs in through the REAL login-form submit
  //       wiring first, and ends signed out again with the fixture routes
  //       restored — the same state the harness would have ended in without
  //       section 16. No existing assertion is weakened: every probe below is
  //       new, and the pre-section-16 378/378 population is re-verified as-is.
  const loginSubmit16 = nav("login-form").listeners.get("submit") || [];
  ok(loginSubmit16.length === 1, "16: login-form has exactly one submit listener");
  route("/api/login", () => ({ csrf: "csrf-section16", session: "sess-section16" }));
  nav("token").value = "restored-admin-password";
  await loginSubmit16[0]({ preventDefault() {} });
  ok(g("session") === "sess-section16", "16: sign-in restores the session through the real form path");
  const writes16 = navWrites(); // POST /api/login is counted; the probes must add none
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "16: svc-alpha is selected for the editor probes");
  const body16 = document.getElementById("control-service-body");
  const tab16 = (key) => [...body16.querySelectorAll('[role="tab"]')]
    .find((node) => node.id === `workspace-tab-${key}`);
  const panel16 = (key) => [...body16.querySelectorAll('[role="tabpanel"]')]
    .find((node) => node.id === `workspace-panel-${key}`);
  tab16("configuration").focus();
  tab16("configuration").click();
  ok(g("workspaceTab") === "configuration", "16: the configuration section is visible for the editor entry");
  const edit16 = [...panel16("configuration").querySelectorAll("button")]
    .find((node) => textOf(node).trim() === "Edit configuration");
  ok(Boolean(edit16) && edit16.disabled === false, "16: the existing editor is offered for the saved service");
  edit16.click();
  ok(g("controlView") === "editor" && document.getElementById("editor").hidden === false,
    "16: the real editor opens on the saved service");
  ok(g("draft") && g("draft").values.service_id === "svc-alpha",
    "16: the draft is bound to svc-alpha");
  const calls16a = apiCalls.length;

  // 16a. The tray lists the exact saved member with its existing qualification
  //      text, a distinct selection key and its own aria-label.
  const tray = document.getElementById("selection-review");
  const trayItems = () => tray.childNodes.filter((node) => node.nodeType === 1);
  ok(trayItems().length === 1 && textOf(trayItems()[0]).includes("de-fra-01")
    && textOf(trayItems()[0]).includes("Profile valid — connectivity unverified"),
    "16a: the tray shows the saved member with its existing qualification text");
  ok(textOf(document.getElementById("selected-count")) === "1 endpoint selected",
    "16a: the tray count states the exact member count");
  const trayRemove = queryAll(tray, "button")
    .find((node) => node.dataset.selectionKey === "tray-remove:de-fra-01");
  ok(Boolean(trayRemove)
    && trayRemove.getAttribute("aria-label") === "Remove de-fra-01 from selection tray",
    "16a: the tray Remove carries its own selection key and aria-label");
  ok(document.getElementById("selection-problems").hidden === true,
    "16a: the problems section stays hidden for a clean valid draft");
  ok(apiCalls.length === calls16a, "16a: the tray render issued zero HTTP of any kind");

  // 16b. Browse selection grows the tray, and search-hidden members stay in the
  //      tray: the browse list filters, the tray never does.
  const browseKeys = () => new Set(queryAll(document.getElementById("endpoints"), "input")
    .map((node) => node.dataset.selectionKey).filter(Boolean));
  ok(browseKeys().has("endpoint:de-fra-01"), "16b: the saved member renders as a browse checkbox");
  const expandNl = queryAll(document.getElementById("endpoints"), "button")
    .find((node) => node.dataset.selectionKey === "expand:nl");
  ok(Boolean(expandNl) && expandNl.disabled === false, "16b: the nl location can be expanded");
  expandNl.click();
  ok(browseKeys().has("endpoint:nl-ams-01"), "16b: the expanded location renders its endpoint checkbox");
  const nlBox = queryAll(document.getElementById("endpoints"), "input")
    .find((node) => node.dataset.selectionKey === "endpoint:nl-ams-01");
  ok(Boolean(nlBox) && nlBox.disabled === false, "16b: the statically valid endpoint is selectable");
  nlBox.checked = true;
  for (const handler of nlBox.listeners.get("change") || []) handler({ target: nlBox });
  ok(trayItems().length === 2
    && textOf(document.getElementById("selected-count")) === "2 endpoints selected",
    "16b: the tray and the count grow with the exact draft membership");
  ok(trayItems().some((item) => textOf(item).includes("nl-ams-01")
    && textOf(item).includes("Profile valid — connectivity unverified")),
    "16b: the newly selected member appears in the tray with its qualification");
  const endpointSearch = document.getElementById("endpoint-search");
  ok((endpointSearch.listeners.get("input") || []).length === 1,
    "16b: exactly one endpoint-search listener is wired");
  const typeEndpointSearch = (value) => {
    endpointSearch.value = value;
    for (const handler of endpointSearch.listeners.get("input") || []) handler({ target: endpointSearch });
  };
  typeEndpointSearch("fra");
  ok(browseKeys().has("endpoint:de-fra-01") && !browseKeys().has("endpoint:nl-ams-01"),
    "16b: the search hides the non-matching endpoint from the browse list");
  ok(trayItems().length === 2
    && trayItems().some((item) => textOf(item).includes("nl-ams-01"))
    && textOf(document.getElementById("selected-count")) === "2 endpoints selected",
    "16b: the search-hidden member stays in the tray with its qualification");
  ok(apiCalls.length === calls16a, "16b: the endpoint search rendered locally — zero HTTP");
  typeEndpointSearch("");
  ok(browseKeys().has("endpoint:de-fra-01") && browseKeys().has("endpoint:nl-ams-01"),
    "16b: clearing the search restores both browse checkboxes");
  ok(trayItems().length === 2, "16b: the tray is unchanged by clearing the search");

  // 16c. Missing and blocked members: saved configuration and inventory are
  //      overridden so the draft carries a missing id and a blocked id; the tray
  //      keeps both with the existing qualification text, and tray Remove
  //      deletes only that id — no auto replacement. Focus falls back to the
  //      visible endpoint search when the removed tray control disappears.
  route("/api/configuration", () => ({
    revision: "rev-1",
    services: [
      { service_id: "svc-alpha", port: 9001, region: "*",
        endpoint_ids: ["de-fra-01", "se-sto-99", "pl-waw-01"],
        incarnation: "inc-a", desired_revision: 3, configured_address: "10.20.0.5:9001" },
      { service_id: "svc-beta", port: 9002, region: "eu", endpoint_ids: ["nl-ams-01"],
        incarnation: "inc-b", desired_revision: 1, configured_address: "10.20.0.6:9002" },
      { port: 9003, region: "*", endpoint_ids: null },
      { port: 9005, region: "*", endpoint_ids: null },
      { port: 9005, region: "*", endpoint_ids: null },
    ],
  }));
  route("/api/inventory", {
    endpoints: [
      { endpoint_id: "de-fra-01", region: "de", status: "static_valid", credential_requirement: "none" },
      { endpoint_id: "nl-ams-01", region: "nl", status: "static_valid", credential_requirement: "none" },
      { endpoint_id: "pl-waw-01", region: "pl", status: "blocked", credential_requirement: "none",
        reasons: ["certificate expired"] },
    ],
  });
  await call("refresh()");
  const calls16c = apiCalls.length; // refresh() itself fetches the five fixtures
  ok(g("draft") && g("draft").selected.has("de-fra-01") && g("draft").selected.has("nl-ams-01"),
    "16c: refresh never replaces the draft membership");
  document.getElementById("cancel-edit").click();
  ok(g("draft") === null && g("controlView") === "overview",
    "16c: cancel closes the dirty editor through the existing path");
  const edit16c = [...panel16("configuration").querySelectorAll("button")]
    .find((node) => textOf(node).trim() === "Edit configuration");
  ok(Boolean(edit16c) && edit16c.disabled === false, "16c: the editor is offered again for the saved service");
  edit16c.click();
  ok(g("draft") && g("draft").selected.has("de-fra-01") && g("draft").selected.has("se-sto-99")
    && g("draft").selected.has("pl-waw-01"),
    "16c: the fresh draft carries the saved missing and blocked members");
  ok(trayItems().length === 3
    && trayItems().some((item) => textOf(item).includes("se-sto-99")
      && textOf(item).includes("Missing profile — explicitly remove or replace this member"))
    && trayItems().some((item) => textOf(item).includes("pl-waw-01")
      && textOf(item).includes("Blocked — certificate expired")),
    "16c: the tray keeps missing and blocked members with their existing qualification text");
  ok(textOf(document.getElementById("selected-count")) === "3 endpoints selected",
    "16c: the count includes every exact draft member");
  ok(document.getElementById("selection-problems").hidden === false,
    "16c: the problems section surfaces the missing and blocked members");
  const trayRemoveSto = queryAll(tray, "button")
    .find((node) => node.dataset.selectionKey === "tray-remove:se-sto-99");
  ok(Boolean(trayRemoveSto)
    && trayRemoveSto.getAttribute("aria-label") === "Remove se-sto-99 from selection tray",
    "16c: the missing member's tray Remove has its own key and aria-label");
  trayRemoveSto.focus();
  ok(call("endpointFocusKey()") === "tray-remove:se-sto-99",
    "16c: the focus-key registry recognises the selection tray");
  trayRemoveSto.click();
  ok(g("draft") && !g("draft").selected.has("se-sto-99")
    && g("draft").selected.has("de-fra-01") && g("draft").selected.has("pl-waw-01"),
    "16c: tray Remove deletes only that id — no automatic replacement");
  ok(g("draft") && g("draft").dirty === true,
    "16c: tray Remove marks the draft dirty through the existing semantics");
  ok(trayItems().length === 2 && !trayItems().some((item) => textOf(item).includes("se-sto-99")),
    "16c: the tray re-renders without the removed member");
  ok(document.activeElement === endpointSearch,
    "16c: focus falls back to the visible endpoint search after the tray control is gone");
  ok(apiCalls.length === calls16c, "16c: the tray removal rendered locally — zero HTTP");

  // 16d. Presentation-only section navigation: the three editor section buttons
  //      move focus and aria-current="location" onto real in-editor targets,
  //      scroll them into view, and touch nothing else. The stub does not parse
  //      index.html, so the data-editor-section-target bindings and the initial
  //      aria-current are set here exactly as the markup ships them.
  const navButtons16 = ["editor-section-endpoints", "editor-section-settings", "editor-section-review"]
    .map((id) => document.getElementById(id));
  ok(navButtons16.every((node) => (node.listeners.get("click") || []).length === 1),
    "16d: each section-nav button has exactly one click listener");
  const navTargets16 = {
    "editor-section-endpoints": "editor-section-endpoints-target",
    "editor-section-settings": "editor-section-settings-target",
    "editor-section-review": "editor-review",
  };
  for (const [id, target] of Object.entries(navTargets16)) {
    document.getElementById(id).dataset.editorSectionTarget = target;
  }
  document.getElementById("editor-section-endpoints").setAttribute("aria-current", "location");
  const draftBefore16d = g("draft");
  const selectionBefore16d = g("workspaceSelection");
  const controlViewBefore16d = g("controlView");
  const scrollMark16d = scrollCalls.length;
  const calls16d = apiCalls.length;
  navButtons16[1].click();
  ok(document.activeElement === document.getElementById("editor-section-settings-target"),
    "16d: the Service settings nav focuses its real in-editor target");
  ok(scrollCalls.length === scrollMark16d + 1
    && scrollCalls[scrollCalls.length - 1].node === document.getElementById("editor-section-settings-target")
    && scrollCalls[scrollCalls.length - 1].options.block === "start",
    "16d: the Service settings nav scrolls its target into view");
  ok(document.getElementById("editor-section-settings").getAttribute("aria-current") === "location"
    && document.getElementById("editor-section-endpoints").getAttribute("aria-current") === null
    && document.getElementById("editor-section-review").getAttribute("aria-current") === null,
    "16d: aria-current=\"location\" moves to exactly the clicked section button");
  ok(g("draft") === draftBefore16d && g("workspaceSelection") === selectionBefore16d
    && g("controlView") === controlViewBefore16d,
    "16d: the draft, selection and view are untouched by the section nav");
  ok(apiCalls.length === calls16d, "16d: the section nav issued zero HTTP");
  navButtons16[2].click();
  ok(document.activeElement === document.getElementById("editor-review"),
    "16d: the Review nav focuses the existing review section");
  ok(document.getElementById("editor-section-review").getAttribute("aria-current") === "location"
    && document.getElementById("editor-section-settings").getAttribute("aria-current") === null,
    "16d: aria-current=\"location\" follows the clicked section button");
  navButtons16[0].click();
  ok(document.activeElement === document.getElementById("editor-section-endpoints-target"),
    "16d: the Endpoints nav focuses the endpoints fieldset target");
  ok(document.getElementById("editor-section-endpoints").getAttribute("aria-current") === "location"
    && document.getElementById("editor-section-review").getAttribute("aria-current") === null,
    "16d: aria-current=\"location\" returns to the Endpoints button");
  ok(railButtons().every((node) => node.getAttribute("aria-current") !== "location"),
    "16d: the rail never carries aria-current=\"location\" — page-level marking is untouched");

  // 16e. Restore the fixture routes and end signed out — the same state the
  //      harness would have ended in without section 16.
  route("/api/configuration", () => configurationFixture());
  route("/api/inventory", inventoryFixture);
  route("/api/login", () => ({ csrf: "csrf-restore", session: "sess-restore" }));
  call('signedOut("logout")');
  ok(g("session") === "", "16e: sign-out clears the session again");
  ok(navWrites() === writes16, "16: section 16 sent no MUTATING requests of its own");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("harness error:", error);
  process.exit(1);
});