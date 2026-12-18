// SL-6 (2026-12-18) per-action server impact preview card rendering — offline
// only. Evidence artifact for
// docs/web-control-centre/sl6-impact-preview-20261218.md.
// Pattern: docs/web-control-centre/sl5b-effects-harness-20261218.js (node + vm
// + stub DOM, no browser, no DOM engine, no network, no fixtures served).
// Evaluates the FULL packaged src/nexus/management/static/app.js and drives the
// real serviceCard() render path with synthetic control rows carrying
// action_impact_preview. SL-6 adds no api() call site: the preview is read only
// from the already-served snapshot row.
// Known stub pitfalls (documented in the sl5a/sl5b harnesses and honoured here):
// document.activeElement defaults to <body>, never null; getElementById
// auto-creates a flat DIV for unknown ids, so no assertion depends on an
// auto-created element; the stub .click() ignores disabled/focus, so no
// assertion relies on a click being refused — this harness renders cards and
// reads their text without ever clicking a control.
// All fixtures below are SYNTHETIC and in this file only; no real VPN, server,
// browser or network access.
// Run: node docs/web-control-centre/sl6-impact-preview-harness-20261218.js
// Exit 0 = every assertion passed; exit 1 = assertion failure or harness error.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.resolve(repo, "src", "nexus", "management", "static", "app.js");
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
    remove() { this.parentNode && this.parentNode.removeChild(this); },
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
    querySelectorAll(selector) { return queryAll(this, selector); },
    contains(target) {
      let current = this;
      while (current) { if (current === node) return true; current = current.parentNode; }
      return false;
    },
    getClientRects() { return [{}]; },
    showModal() { this.open = true; },
    close() { this.open = false; },
    // Known pitfall: the stub .click() fires handlers regardless of disabled
    // state. This harness never clicks; it renders and reads text only.
    click() {
      for (const handler of this.listeners.get("click") || []) handler({ target: this, preventDefault() {} });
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

function queryAll(root, selector) {
  const wanted = selector.trim().toUpperCase();
  const out = [];
  for (const child of root.childNodes || []) {
    if (child.nodeType === 1 && child.tagName === wanted) out.push(child);
    out.push(...queryAll(child, selector));
  }
  return out;
}

// Known pitfall: getElementById auto-creates a flat DIV for unknown ids. This
// harness asserts only on nodes the real serviceCard() render creates.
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
  createTextNode: (data) => ({ nodeType: 3, data: String(data) }),
};
// Real browsers default document.activeElement to <body>, never null.
document.activeElement = document.body;

// ------------------------------------------------------------ stub globals
const apiCalls = [];
const routes = new Map();
function route(url, responder) { routes.set(url, responder); }

async function fetchStub(url, options) {
  apiCalls.push({ url, options });
  const responder = routes.get(url);
  if (!responder) return { status: 404, ok: false, text: async () => JSON.stringify({ error: `unrouted ${url}` }) };
  const value = typeof responder === "function" ? await responder(options) : responder;
  const status = value.status || 200;
  return { status, ok: status >= 200 && status < 300, text: async () => JSON.stringify(value.body ?? value) };
}

const storage = new Map();
const sessionStorageStub = {
  getItem: (key) => (storage.has(key) ? storage.get(key) : null),
  setItem: (key, value) => storage.set(key, String(value)),
  removeItem: (key) => storage.delete(key),
};
const localStorageStub = { ...sessionStorageStub };

const context = vm.createContext({
  document,
  window: { addEventListener() {}, scrollX: 0, scrollY: 0 },
  scrollX: 0, scrollY: 0, scrollTo() {},
  sessionStorage: sessionStorageStub,
  localStorage: localStorageStub,
  fetch: fetchStub,
  navigator: { clipboard: { writeText: async () => {} } },
  location: { port: "8443", protocol: "https:" },
  performance: { now: () => 1000 },
  setTimeout: (fn) => 0, clearTimeout() {},
  console,
});

// ---------------------------------------------------------------- fixtures
// Boot fixtures: same minimal shape as the sl5b harness boot. Empty services
// everywhere; the card is driven by calling the real serviceCard() directly
// with a synthetic presentation bound below, so no list render path runs.
route("/api/auth", { mode: "password" });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", { revision: "rev-1", services: [] });
route("/api/inventory", { endpoints: [] });
route("/api/status", { configuration_revision: "rev-1", services: [] });
route("/api/service-control", {
  configuration_revision: "rev-1", runtime_binding: "configured",
  qualification_acquisition: "none", control_revision: 7, services: [],
});
route("/api/accounts", { state: "managed", accounts: [] });
storage.set("nexus.management.session", "sess-fixture");

// ------------------------------------------------------------------ boot
vm.runInContext(source, context, { filename: "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }
function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }

function renderCardWith(control) {
  call(`globalThis.__sl6Presentation = ${JSON.stringify({
    service: { service_id: "svc-alpha", port: 9001, region: "eu", endpoint_ids: ["de-fra-01"] },
    control,
    observation: null,
    summary: "Settings saved — not applied",
    primaryAction: "start",
    blockers: {},
    configuredAddress: "127.0.0.1:9001",
    availability: "unknown",
    evidenceReason: null,
  })}`);
  const card = call("serviceCard(__sl6Presentation, 0, new Set(), new Map(), 'sl6')");
  return card;
}

function previewParagraph(card) {
  const paragraphs = queryAll(card, "p");
  return paragraphs.find((node) => textOf(node).startsWith("Server impact preview — ")) || null;
}

(async () => {
  // Boot with the stored session so the app globals (snapshot, busy,
  // configurationConflict, session) are bound as in the real sign-in flow.
  await flush();
  ok(g("session") === "sess-fixture",
    "0: boot with the stored session reaches the bound workspace");
  call(`snapshot = { revision: "rev-1", services: [], unavailable: false }`);

  // -- 1. Field absent: a control row without action_impact_preview renders no
  //   preview paragraph at all.
  const absent = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
  });
  ok(previewParagraph(absent) === null,
    "1: a control row without action_impact_preview renders no preview paragraph");
  ok(!textOf(absent).includes("Server impact preview"),
    "1: no preview text anywhere in the absent-field card");

  // -- 2. All-null preview: the three actions present but every value null
  //   (server had no intent for any action) renders nothing.
  const allNull = renderCardWith({
    desired: null, applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: { start: null, stop: null, reconnect: null },
  });
  ok(previewParagraph(allNull) === null,
    "2: an all-null action_impact_preview renders nothing");
  ok(!textOf(allNull).includes("Server impact preview"),
    "2: no preview text anywhere in the all-null card");

  // -- 3. Served classification only: the text comes from the served fields.
  //   requires_acknowledgement true -> impact-bearing wording; counts render
  //   only when non-zero, with exact sentence-case pluralization.
  const impactBearing = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: {
      start: { shared_endpoint_services: ["svc-beta"], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true },
      stop: { shared_endpoint_services: ["svc-beta"], routing_dependents: ["svc-gamma", "svc-delta"],
        untracked_shared_use: false, requires_acknowledgement: true, impact_complete: true },
      reconnect: { shared_endpoint_services: [], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true },
    },
  });
  const impactText = textOf(previewParagraph(impactBearing));
  ok(impactText.includes("Start: no server-reported dependent impact"),
    "3: a complete non-acknowledgement action renders the served no-impact classification");
  ok(impactText.includes("Stop: impact-bearing — acknowledgement required"),
    "3: requires_acknowledgement true renders the served impact-bearing classification");
  ok(impactText.includes("1 shared endpoint service") && !impactText.includes("1 shared endpoint services"),
    "3: singular count renders exactly '1 shared endpoint service'");
  ok(impactText.includes("2 affected routing dependents"),
    "3: non-zero dependent count renders '2 affected routing dependents'");
  ok(!impactText.includes("0 shared endpoint service") && !impactText.includes("0 affected routing dependent"),
    "3: zero counts are never rendered");
  ok(previewParagraph(impactBearing).className === "nx-muted",
    "3: the preview paragraph carries the existing nx-muted class only");

  // -- 4. impact_complete false: the served incomplete classification renders
  //   and the card NEVER claims "no server-reported dependent impact" for that
  //   action, even when the served lists are empty.
  const incomplete = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: {
      start: { shared_endpoint_services: [], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: false, impact_complete: false },
      stop: { shared_endpoint_services: [], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true },
      reconnect: null,
    },
  });
  const incompleteText = textOf(previewParagraph(incomplete));
  ok(incompleteText.includes("Start: server could not establish complete peer impact"),
    "4: an incomplete action renders the served incomplete-peer-impact classification");
  ok(incompleteText.includes("Stop: no server-reported dependent impact"),
    "4: a complete non-acknowledgement action still renders the no-impact classification");
  const startSegment = incompleteText.split(" · ")[0];
  ok(!startSegment.includes("no server-reported dependent impact"),
    "4: the incomplete action's own segment never claims no impact");
  ok(!incompleteText.includes("Reconnect"),
    "4: a null action renders no segment");

  // -- 5. Anti-fabrication pins. The client never second-guesses the server:
  //   (a) empty served lists with requires_acknowledgement true still render
  //   "impact-bearing"; (b) non-empty served lists with
  //   requires_acknowledgement false still render the no-impact classification.
  const antiFabrication = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: {
      start: { shared_endpoint_services: [], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: true, impact_complete: true },
      stop: { shared_endpoint_services: ["svc-beta"], routing_dependents: ["svc-gamma"],
        untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true },
      reconnect: null,
    },
  });
  const antiText = textOf(previewParagraph(antiFabrication));
  ok(antiText.includes("Start: impact-bearing — acknowledgement required"),
    "5: empty served lists with requires_acknowledgement true still render impact-bearing");
  ok(antiText.includes("1 shared endpoint service") && antiText.includes("1 affected routing dependent"),
    "5: served counts render exactly as served");
  ok(antiText.includes("Stop: no server-reported dependent impact"),
    "5: non-empty served lists with requires_acknowledgement false still render the served no-impact classification");

  // -- 6. No new call site and no re-derivation: the packaged source reads the
  //   preview only from the served control row and issues the same control
  //   endpoints as before this slice.
  ok(source.includes("control?.action_impact_preview"),
    "6: the preview is read only from the served control row field");
  ok((source.match(/api\("\/api\/service-control/g) || []).length === 3,
    "6: the control chain still carries exactly the three existing service-control call sites");
  const previewBlock = source.slice(
    source.indexOf("const impactPreview = control?.action_impact_preview"),
    source.indexOf("card.append(actions)"),
  );
  ok(previewBlock.includes("impactPreview[action]")
    && !/endpoint_ids/.test(previewBlock),
    "6: the preview block never re-derives from endpoint membership or target data");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});