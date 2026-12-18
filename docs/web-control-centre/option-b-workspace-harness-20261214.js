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

  // -- 17. Signed-in management busy/refresh regression section (additive,
  //       2026-12-16, strengthened). Reproduces the operator journey on the
  //       app through the ACTUAL UI handlers only: the real login-form submit,
  //       the real rail chips, the real scoped tab clicks and the real #refresh
  //       click handler — with a held response so the pending window is
  //       observable. Harness .click() does not enforce disabled, so every
  //       disabled assertion reads node.disabled directly and the probe never
  //       relies on clicking a disabled element. No existing assertion is
  //       altered; this block only adds checks before the final summary. It
  //       ends with a 401 that must clear the signed-in UI.
  {
    const nav17 = (id) => document.getElementById(id);
    const body17 = nav17("control-service-body");
    const tab17 = (key) => [...body17.querySelectorAll('[role="tab"]')]
      .find((node) => node.id === `workspace-tab-${key}`);
    const gridButton17 = (action, serviceId) => queryAll(nav17("services"), "button")
      .find((node) => node.dataset.controlAction === action && node.dataset.controlServiceId === serviceId);

    // Deterministic baseline routes for the whole section: sections 13–16 may
    // have left probe overrides behind, so the five read endpoints are reset
    // to their baseline fixture responders here. No existing assertion depends
    // on those overrides (they were probe-local), and this only re-points the
    // route map for the new checks.
    route("/api/configuration", () => configurationFixture());
    route("/api/inventory", inventoryFixture);
    route("/api/status", statusFixture);
    route("/api/service-control", controlFixture);
    route("/api/accounts", { state: "managed", accounts: [] });
    const savedRoutes17 = {
      "/api/configuration": routes.get("/api/configuration"),
      "/api/inventory": routes.get("/api/inventory"),
      "/api/status": routes.get("/api/status"),
      "/api/service-control": routes.get("/api/service-control"),
      "/api/accounts": routes.get("/api/accounts"),
    };

    // Valid incarnation-v1 fixture: readable by latestConfigurationReadable()
    // (identity_protocol, string revision, unique ports, 32-hex incarnations,
    // string regions, unique string endpoint ids, integer desired_revision).
    const configurationFixture17 = () => ({
      identity_protocol: "incarnation-v1",
      revision: "rev-1",
      services: [
        { service_id: "svc-alpha", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
          incarnation: "a".repeat(32), desired_revision: 3, configured_address: "10.20.0.5:9001" },
        { service_id: "svc-beta", port: 9002, region: "eu", endpoint_ids: ["nl-ams-01"],
          incarnation: "b".repeat(32), desired_revision: 1, configured_address: "10.20.0.6:9002" },
        { service_id: null, port: 9003, region: "*", endpoint_ids: null },
      ],
    });
    // Truly empty but fully readable population for the Activity probes:
    // readable configuration, no saved services, no runtime records.
    const configurationFixtureEmpty17 = () => ({
      identity_protocol: "incarnation-v1",
      revision: "rev-1",
      services: [],
    });
    const controlFixtureEmpty17 = () => ({
      configuration_revision: "rev-1",
      runtime_binding: "configured",
      qualification_acquisition: "none",
      services: [],
    });

    // -- 17.0 Sign in through the REAL login-form submit wiring. Section 16
    //       ended signed out, so the probes reproduce the signed-in journey.
    const loginSubmit17 = nav17("login-form").listeners.get("submit") || [];
    ok(loginSubmit17.length === 1, "17: login-form has exactly one submit listener");
    route("/api/login", () => ({ csrf: "csrf-section17", session: "sess-section17" }));
    nav17("token").value = "section17-admin-password";
    await loginSubmit17[0]({ preventDefault() {} });
    ok(g("session") === "sess-section17", "17: sign-in restores the session through the real form path");
    ok(nav17("login").hidden === true && nav17("workspace").hidden === false,
      "17: login hidden and workspace visible after sign-in");
    ok(nav17("object-rail").hidden === false, "17: object rail visible after sign-in");
    const writes17 = navWrites(); // POST /api/login counted; the probes must add none

    // -- 17a. Rail eligibility after the real sign-in: every rail chip's real
    //       disabled state plus the busy flag are asserted directly.
    ok(g("busy") === false, "17a: the sign-in busy window has closed");
    for (const label of ["svc-alpha", "svc-beta", "svc-orphan", "Legacy listener 9003"]) {
      const chip = railByText(label);
      ok(Boolean(chip), `17a: rail shows ${label}`);
      ok(Boolean(chip) && chip.disabled === false, `17a: the ${label} rail chip is usable after sign-in`);
    }
    const ambiguous17 = railButtons().filter((node) => textOf(node).includes("identity ambiguous"));
    ok(ambiguous17.length === 2 && ambiguous17.every((node) => node.disabled === true),
      "17a: both ambiguous duplicate-port chips stay disabled");
    ok(railByText("svc-alpha").dataset.presentationKey === "saved|svc-alpha",
      "17a: the svc-alpha chip binds its selection key");

    // -- 17b. Selection through the real chip click: the chip must be enabled
    //       BEFORE the click (never click a disabled element), and the click
    //       routes to the Services destination with the scoped overview. The
    //       rail lives inside the Quick-switch disclosure, so open it first:
    //       the chip is reachable only while the disclosure is open.
    ok(railByText("svc-alpha").disabled === false,
      "17b: the svc-alpha chip is enabled before selection");
    nav17("workspace-shortcuts").open = true;
    railByText("svc-alpha").click();
    ok(g("workspaceSelection") === "saved|svc-alpha" && g("navDestination") === "services",
      "17b: selection binds svc-alpha under the Services destination");
    ok(nav17("control-service").hidden === false, "17b: the scoped service view is visible");
    ok(tab17("route") !== undefined, "17b: the scoped tab strip is rendered");
    tab17("route").click();
    ok(g("workspaceTab") === "route", "17b: the Route section is active after the tab click");
    ok(navWrites() === writes17, "17b: selection and tab switch issued no mutating request");

    // -- 17c. Refresh on a READABLE configuration with a held status response:
    //       the pending window must show honest feedback, disable the guarded
    //       controls, and never duplicate the request. On completion the tab,
    //       selection, chip, Edit and the allowed Stop must all be usable.
    routes.set("/api/configuration", configurationFixture17);
    let release17 = null;
    const held17 = new Promise((resolve) => { release17 = resolve; });
    routes.set("/api/status", () => held17.then(() => statusFixture));
    const before17 = apiCalls.length;
    ok(nav17("refresh").disabled === false, "17c: refresh is enabled before the click");
    nav17("refresh").click();
    await flush(); // the five GETs are in flight; the held status keeps refresh pending
    ok(g("busy") === true, "17c: refresh is pending while the response is held");
    ok(apiCalls.length === before17 + 5, "17c: exactly five GET requests are in flight");
    ok(apiCalls.slice(before17).every((entry) => entry.options.method === "GET"),
      "17c: the refresh issues no non-GET request");
    ok(nav17("message").textContent.includes("Refreshing evidence"),
      "17c: the pending window reports the refresh in the status message");
    for (const id of ["refresh", "logout", "settings-open", "library-open", "save"]) {
      ok(nav17(id).disabled === true, `17c: ${id} is disabled while busy`);
    }
    for (const id of ["nav-control", "nav-services", "nav-providers", "nav-activity", "nav-settings"]) {
      ok(nav17(id).disabled === true, `17c: ${id} is disabled while busy`);
    }
    ok(nav17("control-service-clear").disabled === true,
      "17c: Back to overview is disabled while busy");
    ok(queryAll(nav17("services"), "button").every((node) => node.disabled === true),
      "17c: every grid control is disabled while busy");
    ok(queryAll(nav17("control-service-body"), "button").every((node) => node.disabled === true),
      "17c: every scoped-body control is disabled while busy");
    // Clicks on guarded controls while busy must not change state: the guards
    // are what is proven here (harness .click() does not enforce disabled).
    railByText("svc-beta").click();
    tab17("overview").click();
    nav17("refresh").click();
    ok(g("workspaceSelection") === "saved|svc-alpha", "17c: busy blocks selection changes");
    ok(g("workspaceTab") === "route", "17c: busy blocks section switches");
    ok(apiCalls.length === before17 + 5, "17c: the second refresh click never duplicates the request");
    release17(statusFixture);
    await flush();
    ok(g("busy") === false, "17c: the busy window closes on completion");
    ok(g("workspaceTab") === "route", "17c: the active section survives the refresh");
    // Explicit active-tab proof in the DOM, not only in state: the Route tab
    // carries aria-selected/aria-current and its panel is the visible one.
    ok(tab17("route").getAttribute("aria-selected") === "true"
      && tab17("route").getAttribute("aria-current") === "page",
      "17c: the Route tab is explicitly marked active after the refresh");
    const routePanel17 = queryAll(nav17("control-service-body"), '[role="tabpanel"]')
      .find((node) => node.getAttribute("aria-labelledby") === "workspace-tab-route");
    ok(Boolean(routePanel17) && routePanel17.hidden === false,
      "17c: the Route panel is the visible scoped panel after the refresh");
    ok(tab17("route").disabled === false,
      "17c: the active Route tab is an enabled control after the refresh");
    ok(g("workspaceSelection") === "saved|svc-alpha", "17c: the selection survives the refresh");
    const chip17 = railByText("svc-alpha");
    ok(Boolean(chip17) && chip17.disabled === false, "17c: the svc-alpha chip is usable after the refresh");
    // Edit configuration lives in the scoped Configuration tab panel (a div
    // inside the scoped body), not inside the overview card article — search
    // the whole scoped body. Hidden panels keep their nodes; disabled state is
    // what the check proves.
    const edit17 = queryAll(nav17("control-service-body"), "button")
      .find((node) => textOf(node).trim() === "Edit configuration");
    ok(Boolean(edit17) && edit17.disabled === false, "17c: Edit configuration is usable after the refresh");
    // The scoped overview card's own Configure control for svc-alpha (the same
    // serviceCard builder the grid uses) must also be usable after the refresh.
    const configure17 = queryAll(nav17("control-service-body"), "button")
      .find((node) => textOf(node).trim() === "Configure" && node.dataset.serviceId === "svc-alpha");
    ok(Boolean(configure17) && configure17.disabled === false,
      "17c: the svc-alpha scoped Configure is usable after the refresh");
    const stop17c = gridButton17("stop", "svc-alpha");
    ok(Boolean(stop17c) && stop17c.disabled === false,
      "17c: the allowed Stop control is usable after the refresh");
    // The same Stop control inside the scoped body (the scoped overview card),
    // re-enabled by the same refresh — scoped and grid states must agree.
    const scopedStop17 = queryAll(nav17("control-service-body"), "button")
      .find((node) => node.dataset.controlAction === "stop"
        && node.dataset.controlServiceId === "svc-alpha");
    ok(Boolean(scopedStop17) && scopedStop17.disabled === false,
      "17c: the scoped Stop control is usable after the refresh");
    for (const id of ["refresh", "logout", "settings-open", "library-open"]) {
      ok(nav17(id).disabled === false, `17c: ${id} is re-enabled after the refresh`);
    }
    for (const id of ["nav-control", "nav-services", "nav-providers", "nav-activity", "nav-settings"]) {
      ok(nav17(id).disabled === false, `17c: ${id} is re-enabled after the refresh`);
    }
    ok(nav17("control-service-clear").disabled === false,
      "17c: Back to overview is re-enabled after the refresh");
    ok(nav17("message").textContent.includes("Evidence refreshed"),
      "17c: the completed refresh reports its evidence result");
    ok(apiCalls.length === before17 + 5 && navWrites() === writes17,
      "17c: the refresh issued exactly five GETs and no writes");

    // -- 17c2. Restore the ambiguous fixture and refresh again: permanently
    //       blocked chips stay disabled across the busy window, eligible chips
    //       are re-enabled, and the message names the unavailable area instead
    //       of claiming blanket success.
    routes.set("/api/configuration", () => configurationFixture());
    const before172 = apiCalls.length;
    nav17("refresh").click();
    await flush();
    ok(g("busy") === false, "17c2: the refresh settles");
    ok(apiCalls.length === before172 + 5, "17c2: the refresh issued exactly five GETs");
    ok(railByText("svc-alpha").disabled === false && railByText("svc-beta").disabled === false,
      "17c2: eligible chips are re-enabled after the busy window");
    ok(railByText("Legacy listener 9003").disabled === false,
      "17c2: the unique legacy chip is re-enabled after the busy window");
    const ambiguous172 = railButtons().filter((node) => textOf(node).includes("identity ambiguous"));
    ok(ambiguous172.length === 2 && ambiguous172.every((node) => node.disabled === true),
      "17c2: ambiguous chips stay disabled across the busy window");
    ok(ambiguous172.every((node) => node.dataset.blocked === "true"),
      "17c2: ambiguous chips carry the permanent-block mirror");
    ok(!nav17("message").textContent.includes("Evidence refreshed"),
      "17c2: an unavailable area is not reported as blanket success");
    ok(nav17("message").textContent.includes("configuration"),
      "17c2: the status message names the unavailable area");
    // Retry guidance must name the real control ("Refresh evidence"), not a
    // button label that does not exist.
    ok(nav17("message").textContent.includes("Refresh evidence"),
      "17c2: the status message carries retry guidance for the real control");

    // -- 17d. Selection, section and scoped/grid consistency after refresh.
    ok(nav17("control-service").hidden === false && scopedCards().length === 1,
      "17d: the scoped card is still rendered for the selection");
    ok(textOf(scopedCards()[0]).includes("svc-alpha"), "17d: the scoped card still shows svc-alpha");
    ok(textOf(scopedCards()[0]) === textOf(overviewCards().find((card) => textOf(card).includes("svc-alpha"))),
      "17d: the scoped card matches the grid card from the same builder");
    ok(navWrites() === writes17, "17d: the refreshes issued no mutating request");

    // -- 17e. Partial failures through the REAL refresh click handler: a
    //       failed area must not be reported as blanket success, the missing
    //       area must be named in the status message, and the unavailable area
    //       must keep its own visible surface. The configuration route is set
    //       to the readable fixture so each case's message names exactly its
    //       own failed area (17f re-asserts the same fixture anyway). Each
    //       case restores the ACTUAL prior responder it captured with
    //       routes.get(), never the section baseline, so a later case never
    //       inherits a different fixture (e.g. the duplicate-ports original).
    routes.set("/api/configuration", configurationFixture17);
    const partial17 = async (name, path, responder, surfaces, extra) => {
      const prior17 = routes.get(path);
      routes.set(path, responder);
      const before17e = apiCalls.length;
      nav17("refresh").click();
      await flush();
      ok(g("busy") === false, `17e/${name}: the refresh settles after the partial failure`);
      ok(apiCalls.length === before17e + 5 && apiCalls.slice(before17e).every((entry) => entry.options.method === "GET"),
        `17e/${name}: the partial refresh issued exactly five GETs and no writes`);
      const message17e = nav17("message").textContent;
      ok(!message17e.includes("Evidence refreshed"),
        `17e/${name}: the failed area is not reported as blanket success`);
      ok(message17e.includes("unavailable"),
        `17e/${name}: the status message states the failure`);
      ok(message17e.includes("Refresh evidence"),
        `17e/${name}: the status message carries retry guidance`);
      // A single-area failure is an INCOMPLETE refresh, not a failed one: the
      // message must carry the incomplete/partial wording so the two severities
      // are never conflated (only an all-areas failure may say "failed").
      ok(message17e.includes("incomplete") || message17e.includes("partial"),
        `17e/${name}: the status message distinguishes an incomplete refresh from a failed one`);
      ok(!message17e.includes("Unconfigured"),
        `17e/${name}: the status message makes no unconfigured claim`);
      for (const [id, token] of surfaces) {
        ok(textOf(nav17(id)).includes(token), `17e/${name}: the visible ${id} surface names the unavailable area`);
      }
      // No absent-history or unconfigured claim anywhere on Activity while any
      // evidence area failed: the failed projection is never presented as an
      // empty population and never as "no observations collected".
      ok(!textOf(nav17("status-services")).includes("No runtime observations have been collected"),
        `17e/${name}: Activity never claims absent observations over failed evidence`);
      ok(!textOf(nav17("status-summary")).includes("Unconfigured — no services saved"),
        `17e/${name}: Activity never claims an unconfigured population over failed evidence`);
      if (extra) extra();
      routes.set(path, prior17);
    };
    await partial17("status", "/api/status", () => ({ status: 500, error: "status unavailable" }),
      [["status-summary", "Status projection unavailable"]],
      () => {
        ok(nav17("message").textContent.includes("status"), "17e/status: the status message names the unavailable area");
        // Fragment-level, not just the exact sentence: a failed status area
        // never claims no observations were collected anywhere on Activity.
        ok(!textOf(nav17("status-services")).includes("No runtime observations have been collected"),
          "17e/status: a failed status area never claims no observations were collected");
      });
    await partial17("inventory", "/api/inventory", () => ({ status: 500, error: "inventory unavailable" }),
      [["library-summary", "Inventory refresh unavailable"]],
      () => ok(nav17("message").textContent.includes("inventory"),
        "17e/inventory: the status message names the unavailable area"));
    await partial17("control", "/api/service-control", () => ({ status: 500, error: "control unavailable" }),
      [["runtime-label", "Runtime control unavailable"]],
      () => {
        ok(nav17("message").textContent.includes("runtime control"),
          "17e/control: the status message names the unavailable area");
        // Failed control evidence: every control stays disabled with the named
        // installation-wide reason — never silently actionable.
        const stop17e = gridButton17("stop", "svc-alpha");
        ok(Boolean(stop17e) && stop17e.disabled === true && stop17e.dataset.blocked === "true",
          "17e/control: the retained Stop stays disabled with failed control evidence");
        ok(textOf(nav17("runtime-summary")).includes("Refresh evidence before runtime control"),
          "17e/control: the disabled control states the refresh-evidence reason, not an empty claim");
        // Explanation ids are unique installation-wide: one paragraph per
        // distinct reason, no duplicated DOM ids in the scoped overview.
        // (Stub-safe lookup: role/aria attribute selectors only — the harness
        // stub has no #id or descendant-combinator support.)
        const scopedPanel17 = queryAll(nav17("control-service-body"), '[role="tabpanel"]')
          .find((node) => node.getAttribute("aria-labelledby") === "workspace-tab-overview");
        ok(Boolean(scopedPanel17), "17e/control: the scoped overview panel exists");
        const reasonIds17 = queryAll(scopedPanel17, "p").map((node) => node.id)
          .filter((id) => id && id.startsWith("scoped-control-reason-"));
        ok(reasonIds17.length > 0 && new Set(reasonIds17).size === reasonIds17.length,
          "17e/control: scoped overview explanation ids are unique (no duplicated ids)");
      });
    await partial17("configuration", "/api/configuration", () => ({ status: 500, error: "configuration unavailable" }),
      [["runtime-summary", "Saved configuration is unavailable, not empty"]],
      () => {
        ok(nav17("message").textContent.includes("configuration"),
          "17e/configuration: the status message names the unavailable area");
        ok(nav17("add-service").disabled === true && nav17("add-service").dataset.blocked === "true",
          "17e/configuration: Add service stays blocked while the configuration is unavailable");
        // Retained Stop with failed configuration (control evidence readable):
        // the retained runtime intent stays stoppable — controlBlocker keeps
        // Stop separate from configuration availability. Contrast with the
        // failed-control case above where Stop is disabled.
        const orphanStop17 = gridButton17("stop", "svc-orphan");
        ok(Boolean(orphanStop17) && orphanStop17.disabled === false,
          "17e/configuration: the retained Stop stays usable with failed configuration");
      });
    await partial17("accounts", "/api/accounts", () => ({ status: 500, error: "accounts unavailable" }),
      [["account-summary", "Account metadata unavailable"]],
      () => {
        ok(nav17("message").textContent.includes("accounts"),
          "17e/accounts: the status message names the unavailable area");
        // Accounts-only fixture: configuration stays readable, so it must not
        // be listed as a failed area in the status message.
        ok(!nav17("message").textContent.includes("configuration"),
          "17e/accounts: configuration is not listed as failed in the accounts-only case");
      });

    // -- 17e/total. ALL five read routes fail at once through ONE manual
    //       Refresh (the five single-area cases above are incomplete refreshes;
    //       this is the total-failure contrast): the refresh settles, the status
    //       message is error-styled and says failed (never refreshed), names all
    //       five areas, and Activity never invents empty/no-observation or
    //       unconfigured claims over the failed evidence. All five routes are
    //       restored here so 17f still proves recovery on the readable fixture.
    route("/api/configuration", () => ({ status: 500, error: "configuration unavailable" }));
    route("/api/inventory", () => ({ status: 500, error: "inventory unavailable" }));
    route("/api/status", () => ({ status: 500, error: "status unavailable" }));
    route("/api/service-control", () => ({ status: 500, error: "control unavailable" }));
    route("/api/accounts", () => ({ status: 500, error: "accounts unavailable" }));
    const before17t = apiCalls.length;
    const writes17t = navWrites();
    nav17("refresh").click();
    await flush();
    ok(apiCalls.length === before17t + 5
      && apiCalls.slice(before17t).every((entry) => entry.options.method === "GET"),
      "17e/total: the all-fail refresh issued exactly five GETs");
    ok(navWrites() === writes17t, "17e/total: the all-fail refresh issued no writes");
    ok(g("busy") === false, "17e/total: the busy window closes after the total failure");
    ok(nav17("message").classList.contains("nx-note-error"),
      "17e/total: the status message carries the error class");
    const message17t = nav17("message").textContent;
    ok(message17t.includes("failed") && !message17t.includes("refreshed"),
      "17e/total: the message reports a failure, never a refreshed success");
    ok(["configuration", "inventory", "status", "runtime control", "accounts"]
      .every((area) => message17t.includes(area)),
      "17e/total: the message names all five unavailable areas");
    ok(message17t.includes("Refresh evidence"),
      "17e/total: the message carries retry guidance for the real control");
    ok(!textOf(nav17("status-summary")).includes("Unconfigured — no services saved"),
      "17e/total: the Activity summary never claims an unconfigured population over failed evidence");
    ok(!textOf(nav17("history-summary")).includes("No runtime observations have been collected"),
      "17e/total: the history summary never claims absent observations over failed evidence");
    ok(!textOf(nav17("status-services")).includes("No runtime observations have been collected"),
      "17e/total: Activity never claims absent observations over failed evidence");
    for (const path of ["/api/configuration", "/api/inventory", "/api/status",
      "/api/service-control", "/api/accounts"]) {
      routes.set(path, savedRoutes17[path]);
    }

    // -- 17f. Full recovery on the readable fixture: the success message and
    //       the usable controls return.
    routes.set("/api/configuration", configurationFixture17);
    const before17f = apiCalls.length;
    nav17("refresh").click();
    await flush();
    ok(call("latestConfigurationReadable()") === true, "17f: the configuration is readable after recovery");
    ok(nav17("message").textContent.includes("Evidence refreshed"),
      "17f: the recovered refresh reports its evidence result");
    ok(textOf(nav17("runtime-summary")).includes("Runtime integration bound"),
      "17f: the runtime integration evidence is restored");
    ok(nav17("add-service").disabled === false, "17f: Add service is usable again after recovery");
    ok(apiCalls.length === before17f + 5 && navWrites() === writes17,
      "17f: the recovery refresh issued exactly five GETs and no writes");

    // -- 17g. No false "Saving…" label while a refresh is in flight: only the
    //       actual save operation may claim "Saving…", and the release always
    //       restores the honest label.
    let release17g = null;
    const held17g = new Promise((resolve) => { release17g = resolve; });
    routes.set("/api/status", () => held17g.then(() => statusFixture));
    nav17("refresh").click();
    await flush();
    ok(g("busy") === true, "17g: the refresh is pending");
    ok(!nav17("save").textContent.includes("Saving"),
      "17g: a refresh never claims Saving… on the save control");
    ok(!nav17("import-submit").textContent.includes("Working"),
      "17g: a refresh never claims Working… on the import control");
    ok(!nav17("message").textContent.includes("Saving"),
      "17g: the status message does not claim a save during the refresh");
    release17g(statusFixture);
    await flush();
    ok(!nav17("save").textContent.includes("Saving"),
      "17g: the save label is honest after the refresh settles");
    ok(nav17("save").textContent === "Save configuration",
      "17g: the save label is restored after the refresh settles");
    ok(nav17("import-submit").textContent === "Inspect and import profile",
      "17g: the import label is restored after the refresh settles");
    routes.set("/api/status", savedRoutes17["/api/status"]);

    // -- 17h. Activity (status) must never claim an empty population from
    //       failed evidence: a failed status or configuration area may not
    //       render "No saved services in this projection…" or
    //       "Unconfigured — no services saved" over unavailable evidence. The
    //       legitimate fully-empty readable case keeps the original wording.
    routes.set("/api/configuration", configurationFixtureEmpty17);
    routes.set("/api/service-control", controlFixtureEmpty17);
    routes.set("/api/status", () => ({ status: 500, error: "status unavailable" }));
    nav17("refresh").click();
    await flush();
    ok(g("busy") === false, "17h/status-fail: the refresh settles");
    ok(textOf(nav17("status-summary")) === "Status projection unavailable — service availability unknown",
      "17h/status-fail: the summary states the projection is unavailable");
    ok(!textOf(nav17("status-services")).includes("No runtime observations have been collected"),
      "17h/status-fail: no false empty-observation claim over failed status evidence");
    ok(textOf(nav17("status-services")).includes("Status evidence unavailable"),
      "17h/status-fail: the Activity surface states the evidence is unavailable");
    ok(!textOf(nav17("status-summary")).includes("Unconfigured — no services saved"),
      "17h/status-fail: no unconfigured claim over failed evidence");
    routes.set("/api/status", { configuration_revision: "rev-1", services: [] });
    routes.set("/api/configuration", () => ({ status: 500, error: "configuration unavailable" }));
    nav17("refresh").click();
    await flush();
    ok(g("busy") === false, "17h/config-fail: the refresh settles");
    ok(textOf(nav17("status-summary")) === "Saved configuration unavailable — availability unknown",
      "17h/config-fail: the summary states the configuration is unavailable");
    ok(!textOf(nav17("status-summary")).includes("Unconfigured — no services saved"),
      "17h/config-fail: an unavailable configuration is never presented as unconfigured");
    ok(!textOf(nav17("status-services")).includes("No runtime observations have been collected"),
      "17h/config-fail: no false empty-observation claim over unavailable configuration");
    ok(textOf(nav17("status-services")).includes("Saved configuration unavailable"),
      "17h/config-fail: the Activity surface states the configuration is unavailable");
    // Configuration unavailable: history/incident coverage is unknown, so the
    // history summary must never claim "not collected" over failed configuration.
    ok(!textOf(nav17("history-summary")).includes("not collected"),
      "17h/config-fail: the history summary never claims coverage not collected over failed configuration");
    routes.set("/api/configuration", configurationFixtureEmpty17);
    routes.set("/api/status", { configuration_revision: "rev-1", services: [] });
    routes.set("/api/service-control", controlFixtureEmpty17);
    nav17("refresh").click();
    await flush();
    ok(g("busy") === false, "17h/empty-readable: the refresh settles");
    ok(textOf(nav17("status-summary")) === "Unconfigured — no services saved",
      "17h/empty-readable: a truly empty readable population is reported as unconfigured");
    ok(textOf(nav17("status-services")).includes("No saved services in this projection. No runtime observations have been collected."),
      "17h/empty-readable: the legitimate empty wording is kept");
    // Genuine readable-empty population: the normal not-collected coverage
    // wording stays (the only place it is legitimate).
    ok(textOf(nav17("history-summary")).includes("History and incident coverage: not collected"),
      "17h/empty-readable: the normal not-collected coverage wording is kept");
    routes.set("/api/configuration", savedRoutes17["/api/configuration"]);
    routes.set("/api/status", savedRoutes17["/api/status"]);
    routes.set("/api/service-control", savedRoutes17["/api/service-control"]);

    // -- 17h2. Dirty draft across two incomplete refreshes, through the real
    //       manual Refresh only (five GETs each, zero writes): a FAILED
    //       configuration read must never confirm a revision change (no stale
    //       flag, no "saved revision changed" summary, save locked by the
    //       unavailable-evidence hold), while a readable CHANGED revision with
    //       a failed accounts read confirms staleness honestly and keeps the
    //       draft retained and locked. No state is forced and no disabled
    //       control is clicked; the port edit rides the real input listener.
    typeSearch("");
    if (g("workspaceSelection") !== null) nav17("control-service-clear").click();
    ok(g("workspaceSelection") === null, "17h2: any scoped selection is exited before the draft journey");
    // Rebind the readable configuration fixture through a real refresh: the
    // 17h probes left an empty readable snapshot with no svc-beta in the grid.
    // The control route is already the rev-1 controlFixture (aligned).
    routes.set("/api/configuration", configurationFixture17);
    const before17h2 = apiCalls.length;
    const writes17h2 = navWrites();
    nav17("refresh").click();
    await flush();
    ok(g("busy") === false, "17h2: the rebinding refresh settles");
    ok(g("latestConfigurationReadable()") === true, "17h2: the readable configuration is bound");
    ok(nav17("message").textContent.includes("Evidence refreshed"),
      "17h2: the rebinding refresh reports full success");
    ok(apiCalls.length === before17h2 + 5 && navWrites() === writes17h2,
      "17h2: the rebinding refresh issued exactly five GETs and no writes");
    // The actual enabled grid Configure opens the draft; the port edit rides
    // the real "port" input listener (dirty flag + captured fields).
    const betaConfigure17h2 = queryAll(nav17("services"), "button")
      .find((node) => textOf(node).trim() === "Configure" && node.dataset.serviceId === "svc-beta");
    ok(Boolean(betaConfigure17h2) && betaConfigure17h2.disabled === false,
      "17h2: the svc-beta grid Configure is enabled before the click");
    betaConfigure17h2.click();
    ok(g("controlView") === "editor" && Boolean(g("draft")) && g("draft").values.service_id === "svc-beta",
      "17h2: the grid Configure opens the svc-beta draft in the editor");
    const draft17h2 = g("draft");
    const membership17h2 = [...draft17h2.selected].sort().join();
    ok(membership17h2 === "nl-ams-01", "17h2: the draft carries the exact saved membership");
    const port17h2 = nav17("port");
    port17h2.value = "9012";
    for (const handler of port17h2.listeners.get("input") || []) handler({ target: port17h2 });
    ok(draft17h2.dirty === true && draft17h2.values.port === "9012",
      "17h2: the port edit marks the draft dirty and captures the new value");
    nav17("editor-back").click();
    ok(g("controlView") === "overview" && g("draft") === draft17h2 && draft17h2.values.port === "9012",
      "17h2: the editor Back keeps the dirty draft and its edited port");
    // Phase 1: the configuration read FAILS. The incomplete refresh may not
    // invent a revision change over unreadable evidence.
    routes.set("/api/configuration", () => ({ status: 500, error: "configuration unavailable" }));
    const calls17h2a = apiCalls.length;
    const writes17h2a = navWrites();
    nav17("refresh").click();
    await flush();
    ok(g("busy") === false, "17h2/config-fail: the refresh settles");
    ok(apiCalls.length === calls17h2a + 5 && navWrites() === writes17h2a,
      "17h2/config-fail: the refresh issued exactly five GETs and no writes");
    ok(nav17("message").textContent.includes("Refresh incomplete: configuration unavailable")
      && nav17("message").textContent.includes("Your unsaved draft is preserved"),
      "17h2/config-fail: the message names the failed area and preserves the draft");
    ok(!nav17("message").textContent.includes("saved configuration changed"),
      "17h2/config-fail: a failed read never claims the saved configuration changed");
    ok(textOf(nav17("draft-summary")).includes("svc-beta")
      && !textOf(nav17("draft-summary")).includes("saved revision changed"),
      "17h2/config-fail: the draft summary never claims a revision change");
    ok(draft17h2.stale !== true, "17h2/config-fail: no stale confirmation over a failed read");
    ok(nav17("save").disabled === true
      && textOf(nav17("save-blocker")).includes("Latest saved settings are unavailable"),
      "17h2/config-fail: save stays locked by the unavailable-evidence hold");
    ok(g("draft") === draft17h2 && draft17h2.values.service_id === "svc-beta"
      && draft17h2.values.port === "9012" && port17h2.value === "9012"
      && [...draft17h2.selected].sort().join() === membership17h2,
      "17h2/config-fail: the draft identity, port and membership are unchanged");
    // Phase 2: a readable rev-2 configuration (same identities, matching
    // control revision) with a FAILED accounts read. Staleness is confirmed
    // exactly by the readable comparison; accounts stays named as failed.
    routes.set("/api/configuration", () => {
      const fixture = configurationFixture17();
      fixture.revision = "rev-2";
      return fixture;
    });
    routes.set("/api/service-control", () => ({ ...controlFixture, configuration_revision: "rev-2" }));
    routes.set("/api/accounts", () => ({ status: 500, error: "accounts unavailable" }));
    const calls17h2b = apiCalls.length;
    const writes17h2b = navWrites();
    nav17("refresh").click();
    await flush();
    ok(g("busy") === false, "17h2/rev-2: the refresh settles");
    ok(apiCalls.length === calls17h2b + 5 && navWrites() === writes17h2b,
      "17h2/rev-2: the refresh issued exactly five GETs and no writes");
    ok(nav17("message").textContent.includes("Refresh incomplete: accounts unavailable")
      && nav17("message").textContent.includes("Your unsaved draft is preserved")
      && nav17("message").textContent.includes("The saved configuration changed; review updated settings before saving."),
      "17h2/rev-2: accounts stays failed and the confirmed revision change is stated");
    ok(textOf(nav17("draft-summary")).includes("saved revision changed"),
      "17h2/rev-2: the readable comparison confirms the revision change in the summary");
    ok(draft17h2.stale === true, "17h2/rev-2: the draft is confirmed stale");
    ok(nav17("save").disabled === true
      && textOf(nav17("save-blocker")).includes("Saved configuration changed"),
      "17h2/rev-2: save stays locked by the confirmed staleness blocker");
    ok(g("draft") === draft17h2 && draft17h2.values.service_id === "svc-beta"
      && draft17h2.values.port === "9012" && port17h2.value === "9012"
      && [...draft17h2.selected].sort().join() === membership17h2,
      "17h2/rev-2: the draft identity, port and membership are retained");
    // Restore every read route before the 401 journey; the 401 sign-out
    // clears the draft with the session (signedOut -> clearDraft).
    for (const path of ["/api/configuration", "/api/inventory", "/api/status",
      "/api/service-control", "/api/accounts"]) {
      routes.set(path, savedRoutes17[path]);
    }

    // -- 17i. A 401 during a manual refresh clears the signed-in UI: the
    //       session-bound api() 401 path signs out exactly the session that
    //       received the 401, and the refresh handler reports it as an error.
    routes.set("/api/status", () => ({ status: 401, error: "session expired" }));
    nav17("refresh").click();
    await flush();
    ok(g("session") === "", "17i: the 401 clears the session");
    ok(nav17("login").hidden === false && nav17("workspace").hidden === true,
      "17i: the signed-in UI is replaced by the login surface");
    ok(nav17("object-rail").hidden === true && railButtons().length === 0,
      "17i: the object rail is cleared");
    ok(g("workspaceSelection") === null && g("workspaceTab") === "overview" && g("navDestination") === "control",
      "17i: session-bound selection and section state are cleared");
    ok(nav17("message").classList.contains("nx-note-error"),
      "17i: the 401 refresh failure is presented as an error");
    ok(g("busy") === false, "17i: the busy window closes after the 401 sign-out");
    routes.set("/api/status", savedRoutes17["/api/status"]);
  }

  // -- 18. Interaction regression (additive, corrected oracle 2026-12-16).
  //       Markup shape (tagName/type/details nesting) belongs to the Python
  //       markup checks; this block drives real handlers and runtime state
  //       only. Synthetic data only: the clipboard is the harness's in-memory
  //       stub, and the only non-GET calls are the synthetic login, the control
  //       plans and the logout teardown. Harness .click() does not enforce
  //       disabled; disabled assertions read node.disabled directly. Reuses
  //       the section-level nav/typeSearch/searchInput helpers; every zero-HTTP
  //       claim asserts the apiCalls delta, not only nav writes.
  {
    const scopedStop18 = (serviceId) => queryAll(nav("control-service-body"), "button")
      .find((node) => node.dataset.controlAction === "stop" && node.dataset.controlServiceId === serviceId);
    const gridButtons18 = () => queryAll(nav("services"), "button");
    const betaName18 = () => gridButtons18()
      .find((node) => node.dataset.presentationKey === JSON.stringify(["svc-beta", 9002, "identity"]));

    // 18.0 Restore all five synthetic read routes explicitly and sign in
    //      through the real login-form submit handler (independent of any
    //      preceding section's ending route/session state). The control route
    //      carries control_revision: 7 so the sign-in refresh (openWorkspace
    //      -> refresh) binds controlProjection with it before any plan journey:
    //      requestControl reads expected_control_revision from
    //      controlProjection, and the server demands both expected revisions.
    route("/api/configuration", () => configurationFixture());
    route("/api/inventory", inventoryFixture);
    route("/api/status", statusFixture);
    route("/api/service-control", () => ({ ...controlFixture, control_revision: 7 }));
    route("/api/accounts", { state: "managed", accounts: [] });
    route("/api/login", () => ({ csrf: "csrf-section18", session: "sess-section18" }));
    ok(g("session") === "", "18: the section starts signed out");
    const loginSubmit18 = nav("login-form").listeners.get("submit") || [];
    ok(loginSubmit18.length === 1, "18: login-form has exactly one submit listener");
    nav("token").value = "section18-final-password";
    await loginSubmit18[0]({ preventDefault() {} });
    ok(g("session") === "sess-section18" && nav("workspace").hidden === false,
      "18: sign-in binds the session through the real form path");
    ok(g("controlProjection") && g("controlProjection").control_revision === 7,
      "18: the sign-in refresh binds the local control fixture revision");

    // 18a. #workspace-shortcuts: starts closed; a valid rail selection closes
    //      it and focuses the exact scoped title; Escape dispatched only to the
    //      details handler closes it and leaves focus on the summary.
    const shortcuts18 = nav("workspace-shortcuts");
    ok(shortcuts18.open === false, "18a: the shortcuts start closed");
    shortcuts18.open = true;
    const chipBeta18 = railByText("svc-beta");
    ok(Boolean(chipBeta18) && chipBeta18.disabled === false,
      "18a: the svc-beta rail chip is an enabled selection control");
    chipBeta18.click();
    ok(g("workspaceSelection") === "saved|svc-beta" && nav("control-service").hidden === false,
      "18a: the rail selection opens the svc-beta scope");
    ok(shortcuts18.open === false, "18a: a valid selection closes the shortcuts");
    ok(document.activeElement === nav("control-service-title"),
      "18a: selection focuses the exact scoped title");
    // Escape must be dispatched while the disclosure is actually OPEN: the
    // real handler is a no-op on a closed disclosure, and the selection above
    // already closed it. Reopen first, then capture preventDefault and
    // stopPropagation with booleans instead of empty no-op methods.
    shortcuts18.open = true;
    let escaped18Prevented = false;
    let escaped18Stopped = false;
    for (const handler of shortcuts18.listeners.get("keydown") || []) {
      // The real handler stops propagation so the window-level Escape path
      // never also fires; the stub event must carry that method.
      handler({ key: "Escape", target: shortcuts18,
        preventDefault() { escaped18Prevented = true; },
        stopPropagation() { escaped18Stopped = true; } });
    }
    ok(escaped18Prevented === true && escaped18Stopped === true,
      "18a: Escape on the open disclosure calls preventDefault and stopPropagation");
    ok(shortcuts18.open === false, "18a: Escape from the details handler closes the shortcuts");
    ok(document.activeElement === nav("shortcuts-toggle"),
      "18a: Escape leaves focus on the summary");
    nav("control-service-clear").click(); // visible Back exits the selection
    ok(g("workspaceSelection") === null && nav("control-service").hidden === true,
      "18a: the visible Back exits the selected view");
    // Overview from the OPEN shortcuts: every usable rail entry closes the
    // disclosure it lives in, so the Overview click must close it too.
    shortcuts18.open = true;
    const overviewRail18 = railByText("Overview");
    ok(Boolean(overviewRail18) && overviewRail18.disabled === false,
      "18a: the Overview rail entry is an enabled control");
    overviewRail18.click();
    ok(shortcuts18.open === false,
      "18a: the Overview click from the open shortcuts closes them");

    // 18b. Collection visible before use; the Clear button tracks the query
    //      (hidden with none, visible and enabled with one, hidden after
    //      clearing); clearing restores every record and focuses the search
    //      with zero HTTP at all.
    typeSearch("");
    ok(nav("service-search-clear").hidden === true,
      "18b: the Clear button is hidden with no query");
    ok(nav("services").hidden === false && overviewCards().length === 6,
      "18b: the collection is visible with every record before use");
    typeSearch("zzz-no-such-record");
    ok(textOf(nav("services")).includes("No records match this search"),
      "18b: the zero-result grid states the filter");
    const columns18 = nav("service-columns");
    ok(columns18.hidden === true, "18b: the column header hides while no records are visible");
    const clear18 = nav("service-search-clear");
    ok(clear18.hidden === false && clear18.disabled === false,
      "18b: the Clear button is visible and enabled with an active query");
    const writes18b = navWrites();
    const calls18b = apiCalls.length;
    clear18.click();
    ok(g("servicesSearchQuery") === "" && searchInput.value === "",
      "18b: clearing empties the session query and the input");
    ok(clear18.hidden === true, "18b: the Clear button hides again with no query");
    ok(overviewCards().length === 6, "18b: clearing shows every record again");
    ok(columns18.hidden === false, "18b: the column header returns once records are visible");
    ok(document.activeElement === searchInput, "18b: clearing focuses the search input");
    ok(apiCalls.length === calls18b && navWrites() === writes18b,
      "18b: clearing issued zero HTTP");

    // 18c. Grid name svc-beta -> scope -> Back: focus returns to the
    //      exact (rebuilt, enabled) svc-beta grid button; the query is
    //      unchanged and Back issues zero HTTP at all.
    typeSearch("beta");
    const nameBefore18 = betaName18();
    ok(Boolean(nameBefore18) && nameBefore18.disabled === false,
      "18c: the svc-beta grid name is an enabled control before the click");
    nameBefore18.focus();
    ok(document.activeElement === nameBefore18, "18c: the grid name holds focus before the click");
    nameBefore18.click();
    ok(g("workspaceSelection") === "saved|svc-beta" && nav("control-service").hidden === false,
      "18c: the name click opens the svc-beta scope");
    const writes18c = navWrites();
    const calls18c = apiCalls.length;
    nav("control-service-clear").click();
    ok(g("workspaceSelection") === null && nav("control-service").hidden === true,
      "18c: Back clears the scope");
    const nameAfter18 = betaName18();
    ok(Boolean(nameAfter18) && nameAfter18.disabled === false,
      "18c: the svc-beta grid name is enabled after Back");
    ok(document.activeElement === nameAfter18,
      "18c: focus returns to the exact grid name button, not the overview title");
    ok(g("servicesSearchQuery") === "beta" && searchInput.value === "beta",
      "18c: the existing query is unchanged");
    ok(apiCalls.length === calls18c && navWrites() === writes18c,
      "18c: Back issued zero HTTP");

    // 18d. Draft first, in the visible grid (never a hidden Configure): svc-beta
    //      Configure, then the visible editor Back — the draft must survive.
    const configureBeta18 = gridButtons18()
      .find((node) => textOf(node).trim() === "Configure" && node.dataset.serviceId === "svc-beta");
    ok(Boolean(configureBeta18) && configureBeta18.disabled === false,
      "18d: the svc-beta Configure is enabled before the click");
    configureBeta18.click();
    ok(g("controlView") === "editor" && Boolean(g("draft")) && g("draft").values.service_id === "svc-beta",
      "18d: the svc-beta draft opens in the visible grid");
    const draft18 = g("draft"); // captured BEFORE Back so identity can be compared
    nav("editor-back").click();
    ok(g("controlView") === "overview" && g("draft") === draft18 && draft18.values.service_id === "svc-beta",
      "18d: the visible editor Back keeps the draft");

    // 18d. Quick switch to svc-alpha while the "beta" query excludes it from
    //      the grid; blocked plan, then a cancelled allowed plan through the
    //      synthetic dialog cancel. Deltas are counted from case start.
    const writes18d = navWrites();
    const calls18d = apiCalls.length;
    const plan18 = apiCalls.filter((entry) => entry.url === "/api/service-control/plan").length;
    const action18 = apiCalls.filter((entry) => entry.url === "/api/service-control/action").length;
    shortcuts18.open = true; // open the Quick switch before using it
    const chipAlpha18 = railByText("svc-alpha");
    ok(Boolean(chipAlpha18) && chipAlpha18.disabled === false,
      "18d: the svc-alpha rail chip is enabled before the click");
    chipAlpha18.click();
    ok(g("workspaceSelection") === "saved|svc-alpha" && g("navDestination") === "services"
      && g("workspaceTab") === "overview",
      "18d: the quick switch binds svc-alpha under Services at Overview");
    ok(!gridButtons18().some((node) => typeof node.dataset.presentationKey === "string"
      && node.dataset.presentationKey.includes("svc-alpha")),
      "18d: the query still excludes svc-alpha from the grid");
    const stop18 = scopedStop18("svc-alpha");
    ok(Boolean(stop18) && stop18.disabled === false, "18d: the scoped Stop is enabled before the click");
    stop18.focus();
    ok(document.activeElement === stop18, "18d: the scoped Stop holds focus before the click");
    route("/api/service-control/plan", () => ({ allowed: false, blocker: "impact_unavailable" }));
    stop18.click();
    await flush();
    const blockedPlans18 = apiCalls.filter((entry) => entry.url === "/api/service-control/plan").slice(plan18);
    ok(blockedPlans18.length === 1 && blockedPlans18[0].options.method === "POST",
      "18d: exactly one plan POST since case start");
    const blockedBody18 = JSON.parse(blockedPlans18[0]?.options.body || "{}");
    ok(blockedBody18.service_id === "svc-alpha" && blockedBody18.action === "stop",
      "18d: the plan request carries the exact target and action");
    ok(blockedBody18.expected_configuration_revision === "rev-1"
      && blockedBody18.expected_control_revision === 7,
      "18d: the plan request carries both expected revisions from the bound projection");
    ok(apiCalls.filter((entry) => entry.url === "/api/service-control/action").length === action18,
      "18d: no action request was ever sent");
    ok(textOf(nav("message")).includes("No action was sent"),
      "18d: the blocked plan reports no action was sent");
    ok(g("workspaceSelection") === "saved|svc-alpha" && g("workspaceTab") === "overview"
      && g("navDestination") === "services",
      "18d: the blocked stop retains key, tab and destination");
    ok(apiCalls.length === calls18d + 1 && navWrites() === writes18d + 1,
      "18d: the only delta since case start is the plan POST");
    const stopAfter18 = scopedStop18("svc-alpha");
    ok(Boolean(stopAfter18) && stopAfter18.disabled === false && document.activeElement === stopAfter18,
      "18d: focus returns to the exact enabled scoped Stop");
    ok(document.activeElement !== nav("refresh"), "18d: focus never falls to Refresh while the grid is filtered");

    // Cancelled allowed plan: the dialog cancel handler only — no confirm, no
    // action, exact scoped focus retained. The plan mirrors the bound
    // projection: control_revision 7 (the app rejects a plan whose revision
    // differs from expected_control_revision) and the target's configuration
    // revision alongside the control revision.
    route("/api/service-control/plan", () => ({
      allowed: true, service_id: "svc-alpha", action: "stop",
      control_revision: 7,
      target: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"],
        desired_revision: 3, configuration_revision: "rev-1" },
      impact: {}, impact_token: "tok-section18",
    }));
    const stopCancel18 = scopedStop18("svc-alpha");
    ok(Boolean(stopCancel18) && stopCancel18.disabled === false,
      "18d: the scoped Stop is enabled for the cancelled plan");
    stopCancel18.click();
    await flush();
    ok(nav("control-dialog").open === true, "18d: the allowed plan opens the review dialog");
    nav("control-cancel").onclick();
    await flush();
    ok(nav("control-dialog").open === false, "18d: the cancel handler closes the dialog");
    ok(textOf(nav("message")).includes("No action was sent"),
      "18d: the cancelled plan reports no action was sent");
    ok(apiCalls.filter((entry) => entry.url === "/api/service-control/action").length === action18,
      "18d: the cancelled plan sent no action request");
    ok(apiCalls.length === calls18d + 2 && navWrites() === writes18d + 2,
      "18d: the cancelled plan added exactly one plan POST");
    const stopCancelled18 = scopedStop18("svc-alpha");
    ok(Boolean(stopCancelled18) && stopCancelled18.disabled === false && document.activeElement === stopCancelled18,
      "18d: cancellation keeps focus on the exact enabled scoped Stop");
    ok(g("workspaceSelection") === "saved|svc-alpha" && g("workspaceTab") === "overview",
      "18d: cancellation retains the selection and tab");
    route("/api/service-control/plan", () => ({ status: 404, error: "plan probe removed" }));

    // 18e. Enter Activity through nav-activity with the draft and the alpha
    //      selection intact; Review service controls for the filtered-out
    //      svc-orphan must navigate to its scoped overview, focus its visible
    //      Stop, retain query and draft, and issue no HTTP at all.
    nav("nav-activity").click();
    ok(g("mode") === "status", "18e: nav-activity enters Activity");
    ok(g("draft") === draft18 && draft18.values.service_id === "svc-beta",
      "18e: the svc-beta draft survives entry to Activity");
    ok(g("workspaceSelection") === "saved|svc-alpha",
      "18e: the svc-alpha selection survives entry to Activity");
    const review18 = queryAll(nav("status-services"), "button")
      .find((node) => node.dataset.statusControls === "svc-orphan");
    ok(Boolean(review18) && review18.disabled === false,
      "18e: the svc-orphan status card offers an enabled Review service controls");
    const calls18e = apiCalls.length;
    review18.click();
    await flush();
    ok(apiCalls.length === calls18e, "18e: the review issued no HTTP at all");
    ok(g("mode") === "control" && g("controlView") === "overview" && g("navDestination") === "services",
      "18e: the review returns to the control overview under Services");
    ok(g("workspaceSelection") === "runtime|svc-orphan",
      "18e: the review binds the exact runtime-only svc-orphan key");
    ok(nav("control-service").hidden === false && scopedCards().length === 1
      && textOf(scopedCards()[0]).includes("svc-orphan"),
      "18e: the svc-orphan scoped overview is rendered");
    const orphanStop18 = scopedStop18("svc-orphan");
    ok(Boolean(orphanStop18) && orphanStop18.disabled === false,
      "18e: the svc-orphan scoped Stop is enabled");
    ok(document.activeElement === orphanStop18, "18e: focus lands on the svc-orphan scoped Stop");
    ok(g("servicesSearchQuery") === "beta" && searchInput.value === "beta", "18e: the search is retained");
    ok(g("draft") === draft18 && draft18.values.service_id === "svc-beta",
      "18e: the svc-beta draft is retained");
    nav("control-service-clear").click(); // visible Back returns to the collection
    ok(g("workspaceSelection") === null && nav("control-service").hidden === true,
      "18e: Back exits the scoped overview");

    // 18f. Copy configured address, success then rejection, through the
    //      in-memory clipboard stub only. The global #message must stay
    //      byte-identical (sentinel = the cancelled-plan notice); all copy
    //      feedback is inline on the card: the rejected status is ONE node
    //      with role=status, visible, error-styled and carrying the manual
    //      fallback wording. Zero HTTP asserted on the apiCalls delta.
    typeSearch("");
    ok(nav("services").hidden === false && overviewCards().length === 6,
      "18f: the collection is visible before the search reset");
    const betaCard18 = overviewCards().find((card) => textOf(card).includes("svc-beta"));
    const copyBeta18 = queryAll(betaCard18, "button")
      .find((node) => textOf(node).trim() === "Copy configured address");
    ok(Boolean(copyBeta18) && copyBeta18.disabled === false,
      "18f: the svc-beta card offers an enabled Copy configured address");
    const sentinel18 = textOf(nav("message"));
    ok(sentinel18.includes("No action was sent"),
      "18f: the sentinel is the cancelled-plan notice");
    const inlineStatus18 = (card) => queryAll(card, "*")
      .filter((node) => node.getAttribute("role") === "status");
    const calls18f = apiCalls.length;
    const writes18f = navWrites();
    let copyCalls18 = [];
    let copyFail18 = false;
    context.navigator.clipboard.writeText = async (value) => {
      copyCalls18.push(value);
      if (copyFail18) throw new Error("stub clipboard rejection");
    };
    copyBeta18.click();
    await flush();
    ok(copyCalls18.length === 1 && copyCalls18[0] === "10.20.0.6:9002",
      "18f: the success copy passes the exact configured address to the stub");
    ok(textOf(nav("message")) === sentinel18,
      "18f: the global message stays byte-identical on success");
    const successInline18 = inlineStatus18(betaCard18);
    ok(successInline18.some((node) => !node.hidden && textOf(node).includes("Configured address copied")
      && textOf(node).includes("does not test listener reachability")),
      "18f: the card shows the copied inline status on success");
    ok(successInline18.every((node) => !node.classList.contains("nx-note-error")),
      "18f: no inline error style on success");
    copyFail18 = true;
    copyBeta18.click();
    await flush();
    ok(copyCalls18.length === 2 && copyCalls18[1] === "10.20.0.6:9002",
      "18f: the rejection still passes the exact configured address");
    ok(textOf(nav("message")) === sentinel18,
      "18f: the global message stays byte-identical on rejection");
    const rejectedNode18 = inlineStatus18(betaCard18)
      .find((node) => !node.hidden && textOf(node).includes("Copy unavailable")
        && textOf(node).includes("Select and copy the displayed configured address")
        && node.classList.contains("nx-note-error"));
    ok(Boolean(rejectedNode18),
      "18f: ONE inline role=status node on the card carries the visible error-styled manual fallback");
    ok(copyCalls18.every((value) => value === "10.20.0.6:9002"),
      "18f: no other payload ever reached the stub — no global overwrite");
    ok(apiCalls.length === calls18f && navWrites() === writes18f,
      "18f: the copy checks issued zero HTTP");
    context.navigator.clipboard.writeText = async () => {};

    // 18f2. Review-service-controls handoff from Activity: the visible
    //       svc-beta, then the svc-alpha filtered out by the "beta" query,
    //       then svc-beta again. Each handoff focuses its exact enabled
    //       Configure target WITHOUT clicking it, keeps draft18 and the query,
    //       and issues zero HTTP. The third handoff must focus the freshly
    //       rendered scoped svc-beta Configure, never the stale svc-alpha node.
    typeSearch("beta");
    ok(nav("services").hidden === false && overviewCards().length === 1
      && textOf(overviewCards()[0]).includes("svc-beta"),
      "18f2: the beta query narrows the grid before the handoffs");
    nav("nav-activity").click();
    ok(g("mode") === "status", "18f2: nav-activity enters Activity for the first handoff");
    const review18f2 = (serviceId) => queryAll(nav("status-services"), "button")
      .find((node) => node.dataset.statusControls === serviceId);
    const gridConfigure18f2 = () => queryAll(nav("services"), "button")
      .find((node) => textOf(node).trim() === "Configure" && node.dataset.serviceId === "svc-beta");
    const scopedConfigure18f2 = (serviceId) => queryAll(nav("control-service-body"), "button")
      .find((node) => textOf(node).trim() === "Configure" && node.dataset.serviceId === serviceId);

    // First handoff: svc-beta is the only visible grid record, so the review
    // is the direct grid origin — Control overview, exact enabled grid
    // Configure, no selection bound.
    const betaReview18f2 = review18f2("svc-beta");
    ok(Boolean(betaReview18f2) && betaReview18f2.disabled === false,
      "18f2/1: the svc-beta Review control is enabled before the click");
    const calls18f2a = apiCalls.length;
    const writes18f2a = navWrites();
    betaReview18f2.click();
    await flush();
    ok(apiCalls.length === calls18f2a && navWrites() === writes18f2a,
      "18f2/1: the first handoff issued zero HTTP");
    ok(g("mode") === "control" && g("controlView") === "overview" && g("navDestination") === "control",
      "18f2/1: the grid-origin handoff returns to the Control overview");
    ok(g("workspaceSelection") === null && nav("control-service").hidden === true,
      "18f2/1: the grid-origin handoff binds no selection");
    const betaGridConfigure18f2 = gridConfigure18f2();
    ok(Boolean(betaGridConfigure18f2) && betaGridConfigure18f2.disabled === false,
      "18f2/1: the exact svc-beta grid Configure is enabled");
    ok(document.activeElement === betaGridConfigure18f2,
      "18f2/1: focus lands on the enabled svc-beta grid Configure, never the name button");
    ok(g("servicesSearchQuery") === "beta" && searchInput.value === "beta",
      "18f2/1: the beta query is retained");
    ok(g("draft") === draft18 && draft18.values.service_id === "svc-beta",
      "18f2/1: the svc-beta draft is retained");

    // Second handoff: the "beta" query filters svc-alpha out of the grid, so
    // the review binds the exact scoped key and focuses the scoped Configure.
    nav("nav-activity").click();
    ok(g("mode") === "status", "18f2/2: nav-activity re-enters Activity");
    const alphaReview18f2 = review18f2("svc-alpha");
    ok(Boolean(alphaReview18f2) && alphaReview18f2.disabled === false,
      "18f2/2: the svc-alpha Review control is enabled before the click");
    const calls18f2b = apiCalls.length;
    const writes18f2b = navWrites();
    alphaReview18f2.click();
    await flush();
    ok(apiCalls.length === calls18f2b && navWrites() === writes18f2b,
      "18f2/2: the second handoff issued zero HTTP");
    ok(g("workspaceSelection") === "saved|svc-alpha" && g("navDestination") === "services",
      "18f2/2: the filtered-out review binds the exact scoped svc-alpha key");
    ok(nav("services").hidden === true && nav("control-service").hidden === false,
      "18f2/2: the scoped view hides the grid and shows the selected service");
    const alphaScopedConfigure18f2 = scopedConfigure18f2("svc-alpha");
    ok(Boolean(alphaScopedConfigure18f2) && alphaScopedConfigure18f2.disabled === false,
      "18f2/2: the scoped svc-alpha Configure is enabled");
    ok(document.activeElement === alphaScopedConfigure18f2
      && nav("control-service-body").contains(document.activeElement),
      "18f2/2: focus lands on the scoped svc-alpha Configure without clicking it");
    ok(g("servicesSearchQuery") === "beta" && searchInput.value === "beta",
      "18f2/2: the beta query is retained");
    ok(g("draft") === draft18 && draft18.values.service_id === "svc-beta",
      "18f2/2: the svc-beta draft is retained");

    // Third handoff: svc-beta again while the alpha scope is open. The scope
    // re-renders, so the focus target must be the freshly mounted beta
    // Configure — provably not the stale (detached) alpha node.
    nav("nav-activity").click();
    ok(g("mode") === "status", "18f2/3: nav-activity re-enters Activity");
    const betaReviewAgain18f2 = review18f2("svc-beta");
    ok(Boolean(betaReviewAgain18f2) && betaReviewAgain18f2.disabled === false,
      "18f2/3: the svc-beta Review control is enabled before the click");
    const calls18f2c = apiCalls.length;
    const writes18f2c = navWrites();
    betaReviewAgain18f2.click();
    await flush();
    ok(apiCalls.length === calls18f2c && navWrites() === writes18f2c,
      "18f2/3: the third handoff issued zero HTTP");
    ok(g("workspaceSelection") === "saved|svc-beta",
      "18f2/3: the third handoff rebinds the exact svc-beta key");
    ok(nav("services").hidden === true && nav("control-service").hidden === false,
      "18f2/3: the scoped svc-beta view replaces the alpha scope");
    const betaScopedConfigure18f2 = scopedConfigure18f2("svc-beta");
    ok(Boolean(betaScopedConfigure18f2) && betaScopedConfigure18f2.disabled === false,
      "18f2/3: the scoped svc-beta Configure is enabled");
    ok(document.activeElement === betaScopedConfigure18f2
      && document.activeElement !== alphaScopedConfigure18f2
      && nav("control-service-body").contains(document.activeElement),
      "18f2/3: focus is the visible exact svc-beta Configure, never the stale alpha node");
    ok(g("servicesSearchQuery") === "beta" && searchInput.value === "beta",
      "18f2/3: the beta query is retained");
    ok(g("draft") === draft18 && draft18.values.service_id === "svc-beta",
      "18f2/3: the svc-beta draft is retained");

    // 18g. Sign out through the real logout handler: the shortcuts close, and
    //      session/search/selection/rail state is cleaned up.
    route("/api/logout", () => ({ ok: true }));
    shortcuts18.open = true;
    nav("logout").click();
    await flush();
    ok(g("session") === "", "18g: the real logout handler ends the session");
    ok(shortcuts18.open === false, "18g: sign-out closes the shortcuts");
    ok(g("servicesSearchQuery") === "" && searchInput.value === "", "18g: sign-out clears the search state");
    ok(g("workspaceSelection") === null && g("workspaceTab") === "overview",
      "18g: sign-out clears selection and tab");
    ok(railButtons().length === 0, "18g: the object rail is cleared");
  }
  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("harness error:", error);
  process.exit(1);
});