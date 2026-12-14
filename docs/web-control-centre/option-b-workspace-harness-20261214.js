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
const NOW = 999; // observed_at epoch seconds; performance.now() fixed at 1000 ms.

const inventoryFixture = {
  endpoints: [
    { endpoint_id: "de-fra-01", status: "static_valid", credential_requirement: "none" },
    { endpoint_id: "nl-ams-01", status: "static_valid", credential_requirement: "none" },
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

  // -- 10. Sign-out clears the selection (session-bound semantics).
  railByText("svc-alpha").click();
  ok(g("workspaceSelection") === "saved|svc-alpha", "selection set before sign-out");
  call('signedOut("logout")');
  ok(g("workspaceSelection") === null, "signedOut clears workspace selection");
  ok(document.getElementById("object-rail").hidden === true, "rail hidden after sign-out");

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

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("harness error:", error);
  process.exit(1);
});