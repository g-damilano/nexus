// Independent copy-delta retest oracle (2026-12-14) — NEW regression oracle.
// Evidence for docs/web-control-centre/option-b-scope-independent-copy-retest-20261214.md.
//
// This oracle expects the CORRECTED truthful copy. It is deliberately separate
// from the frozen defect-presence probe
// (evidence/option-b-independent-20261214/counterexample-runtime-only-copy.js,
// 15 assertions, NOT modified here): that probe asserted the old misrepresenting
// subtitle and now legitimately fails 3 copy assertions while all behavior
// assertions pass (producer re-run: 12/15).
//
// Expectations (new):
//  1. The collection subtitle is the settled truthful wording naming saved
//     service configuration AND retained runtime records; the old
//     "All configured services" claim is absent.
//  2. Scenario A (runtime-only record beside a healthy configuration): the
//     actual grid card carries the explicit retained-runtime label
//     "No saved desired service. Process-local runtime record retained for
//     review and cleanup.", and the subtitle's "retained runtime records"
//     wording truthfully covers it.
//  3. Scenario B (configuration unavailable): an unknown/unavailable snapshot
//     is NOT read as complete availability — the runtime summary states the
//     configuration is unavailable and the runtime-only presentation's
//     availability is "unknown", never "available"/"degraded".
//  4. Collection hide/show behavior is unchanged (app.js byte-identical to the
//     prior 60/60 proof; spot-checked here: select hides the collection,
//     clear restores it).
//
// Run: node counterexample-truthful-copy-oracle.js  (exit 0 = all pass)
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..", "..", "..");
const appPath = path.join(repo, "src", "nexus", "management", "static", "app.js");
const indexPath = path.join(repo, "src", "nexus", "management", "static", "index.html");
const source = fs.readFileSync(appPath, "utf8");
const markup = fs.readFileSync(indexPath, "utf8");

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
// (same offline stub pattern as the frozen probes and the scope harness)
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
    uid: `el${Math.random().toString(36).slice(2)}`,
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
    close(value) { this.open = false; this.returnValue = value; },
  };
  const set = new Set();
  node.classList = {
    add(...names) { for (const n of names) set.add(n); node.className = [...set].join(" "); },
    remove(...names) { for (const n of names) set.delete(n); node.className = [...set].join(" "); },
    toggle(name, force) {
      const on = force === undefined ? !set.has(name) : Boolean(force);
      if (on) set.add(name); else set.delete(name);
      node.className = [...set].join(" ");
      return on;
    },
    contains(name) { return set.has(name); },
  };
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
    } else if (value === undefined) { if (!node.getAttribute(name)) return false; }
    else if (node.getAttribute(name) !== value) return false;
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
  createTextNode(data) { return { nodeType: 3, data, parentNode: null }; },
};

const routes = new Map();
function route(pathname, responder) { routes.set(pathname, responder); }
async function fetchStub(url) {
  const responder = routes.get(url);
  if (!responder) return { status: 404, ok: false, text: async () => JSON.stringify({ error: `unrouted ${url}` }) };
  const value = await responder();
  const status = value.__status || 200;
  return { status, ok: status >= 200 && status < 300, text: async () => JSON.stringify(value.body ?? value) };
}

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const storageStub = {
  getItem: (key) => (storage.has(key) ? storage.get(key) : null),
  setItem: (key, value) => storage.set(key, String(value)),
  removeItem: (key) => storage.delete(key),
};

const context = vm.createContext({
  document,
  window: { confirm: () => true, addEventListener() {}, scrollX: 0, scrollY: 0 },
  scrollX: 0,
  scrollY: 0,
  scrollTo() {},
  sessionStorage: storageStub,
  localStorage: { ...storageStub },
  fetch: fetchStub,
  navigator: { clipboard: { writeText: async () => {} } },
  location: { port: "8443", protocol: "https:", hash: "" },
  performance: { now: () => 1000 },
  setTimeout: () => 0,
  clearTimeout: () => {},
  console,
});

// ---------------------------------------------------------------- fixtures
const NOW = 999;
const configured = {
  revision: "rev-1",
  services: [
    { service_id: "svc-saved", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
      incarnation: "inc-a", desired_revision: 3, configured_address: "10.20.0.5:9001" },
  ],
};
const controlWithGhost = {
  configuration_revision: "rev-1",
  runtime_binding: "configured",
  qualification_acquisition: "none",
  services: [
    { service_id: "svc-saved",
      desired: { service_id: "svc-saved", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      applied: { service_id: "svc-saved", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      retained_intent: { service_id: "svc-saved", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      observed: { lifecycle: "running", current_admission: "active", execution_scope: "live", observed_at: NOW },
      runtime_applied: true, operation_pending: false, cleanup_required: false },
    { service_id: "svc-ghost",
      desired: null, applied: null,
      retained_intent: { service_id: "svc-ghost", port: 9009, endpoint_ids: ["nl-ams-01"], desired_revision: 1 },
      observed: { lifecycle: "running", current_admission: "active", execution_scope: "live", observed_at: NOW },
      runtime_applied: true, operation_pending: false, cleanup_required: false },
  ],
};

route("/api/auth", { state: "configured", password_set: true });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", () => configured);
route("/api/inventory", { endpoints: [
  { endpoint_id: "de-fra-01", region: "de-fra", status: "static_valid", credential_requirement: "none" },
  { endpoint_id: "nl-ams-01", region: "nl-ams", status: "static_valid", credential_requirement: "none" },
] });
route("/api/status", () => ({ configuration_revision: "rev-1", services: [] }));
route("/api/service-control", () => controlWithGhost);
route("/api/accounts", { state: "managed", accounts: [] });
route("/api/providers", { state: "managed", providers: [] });

function flush() { return new Promise((resolve) => setImmediate(resolve)); }
const g = (name) => vm.runInContext(name, context);
const call = (expr) => vm.runInContext(expr, context);
const $ = (id) => document.getElementById(id);
function cards() { return queryAll($("services"), "article"); }
function cardText() { return cards().map((node) => textOf(node)).join(" "); }
function railButtons() { return queryAll($("object-rail"), "button"); }

(async () => {
  vm.runInContext(source, context, { filename: "app.js" });
  await flush();
  await call("refresh()");

  // -- 1. Corrected header: settled truthful subtitle, old claim absent.
  const regionStart = markup.indexOf('<section id="services-collection"');
  ok(regionStart !== -1, "markup: #services-collection region exists");
  const region = markup.slice(regionStart, markup.indexOf("</section>", regionStart));
  ok(region.includes('<p class="nx-muted">Saved service configuration and retained runtime records for this installation. Select a service in the rail for its scoped context.</p>'),
    "header: settled truthful subtitle present verbatim (saved configuration + retained runtime records)");
  ok(!markup.includes("All configured services for this installation"),
    "header: the old misrepresenting 'All configured services' claim is absent");
  ok(region.includes('<div id="services" class="nx-columns"></div>'),
    "markup: the #services grid still lives inside the collection region");
  ok((markup.match(/id="services-collection-title"/g) || []).length === 1,
    "markup: aria-labelledby target id remains unique");

  // -- 2. Scenario A: runtime-only record beside a healthy configuration.
  ok(cards().length === 2, `A: grid renders the saved service and the runtime-only record (${cards().length} cards)`);
  ok(cardText().includes("svc-saved") && cardText().includes("svc-ghost"),
    "A: both actual cards are present in the collection grid");
  ok(cardText().includes("No saved desired service. Process-local runtime record retained for review and cleanup."),
    "A: the runtime-only card carries the explicit retained-runtime label");
  ok(cardText().includes("retained") || region.includes("retained runtime records"),
    "A: the collection copy's 'retained runtime records' wording truthfully covers the class of card the grid actually renders");

  // -- 3. Hide/show behavior unchanged (selection hides the collection).
  const ghostRail = railButtons().find((node) => textOf(node).includes("svc-ghost"));
  ok(Boolean(ghostRail), "A: runtime-only record is presented as a selectable rail entry");
  ghostRail.click();
  ok(g("workspaceSelection") !== null && $("services-collection").hidden === true && $("control-service").hidden === false,
    "hide/show: selection hides the collection and shows the scoped view (unchanged)");
  $("control-service-clear").click();
  ok(g("workspaceSelection") === null && $("services-collection").hidden === false,
    "hide/show: clear restores the collection (unchanged)");

  // -- 4. Scenario B: unavailable configuration is not read as complete availability.
  route("/api/configuration", () => ({ __status: 503 }));
  await call("refresh()");
  ok(g("snapshot.unavailable") === true,
    "B: unavailable configuration snapshot is explicitly unavailable, never read as complete");
  ok(textOf($("runtime-summary")).includes("Saved configuration is unavailable"),
    "B: the runtime summary states the saved configuration is unavailable");
  ok(cardText().includes("svc-ghost") && cardText().includes("No saved desired service"),
    "B: the runtime-only record remains rendered with its explicit retained-runtime label");
  const ghostAvailability = call(
    "(() => { const p = servicePresentations().find((x) => x.service.service_id === 'svc-ghost'); return p ? p.availability : 'missing'; })()");
  ok(ghostAvailability === "unknown",
    `B: the runtime-only presentation's availability stays 'unknown' (got '${ghostAvailability}'), never complete/available`);

  console.log(`\n${checks - failures}/${checks} oracle assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("oracle error:", error);
  process.exit(1);
});