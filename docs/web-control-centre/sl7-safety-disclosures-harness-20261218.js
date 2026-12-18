// SL-7 (2026-12-18) safety-disclosure rendering (validation + recovery plan)
// for the service-card preview and the control review dialog — offline only.
// Evidence artifact for docs/web-control-centre/sl7-safety-disclosures-20261218.md.
// Pattern: docs/web-control-centre/sl6-impact-preview-harness-20261218.js
// (node + vm + stub DOM, no browser, no DOM engine, no network, no fixtures
// served). Evaluates the FULL packaged src/nexus/management/static/app.js and
// drives the real serviceCard() and reviewControl() render paths with
// synthetic served fields. SL-7 adds no api() call site: the disclosures are
// read only from the already-served snapshot row (card) and from the same
// served controlProjection row the plan action names (dialog).
// Known stub pitfalls (documented in the sl5a/sl5b/sl6 harnesses and honoured
// here): document.activeElement defaults to <body>, never null; getElementById
// auto-creates a flat DIV for unknown ids, so no assertion depends on an
// auto-created element; the stub .click() ignores disabled/focus, so no
// assertion relies on a click being refused.
// All fixtures below are SYNTHETIC and in this file only; no real VPN, server,
// browser or network access.
// Run: node docs/web-control-centre/sl7-safety-disclosures-harness-20261218.js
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
      if (!this.listeners.has(type)) this.listeners.set(type, []);
      this.listeners.get(type).push(handler);
    },
    removeEventListener(type, handler) {
      const list = this.listeners.get(type);
      if (!list) return;
      const index = list.indexOf(handler);
      if (index >= 0) list.splice(index, 1);
    },
    focus() { document.activeElement = this; },
    querySelectorAll(selector) { return queryAll(this, selector); },
    contains(target) {
      let current = target;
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
// harness asserts only on nodes the real render paths create.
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
// Boot fixtures: same minimal shape as the sl6 harness boot. Empty services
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
  call(`globalThis.__sl7Presentation = ${JSON.stringify({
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
  return call("serviceCard(__sl7Presentation, 0, new Set(), new Map(), 'sl7')");
}

function paragraphsStarting(card, prefix) {
  return queryAll(card, "p").filter((node) => textOf(node).startsWith(prefix));
}
function disclosureParagraph(card) {
  return paragraphsStarting(card, "Safety disclosures — ")[0] || null;
}
function review() { return document.getElementById("control-review"); }
function dialog() { return document.getElementById("control-dialog"); }

// Synthetic served disclosure values. Deliberately NOT the production
// constants (authentication/dns/tunnel/traffic, 300 s): if the client ever
// re-derived instead of reading the served fields, these assertions fail.
const CHECKS = ["tunnel", "authentication"];
const PROOF_SECONDS = 42;
const START_RECOVERY = "START-RECOVERY-FIXTURE";
const STOP_RECOVERY = "STOP-RECOVERY-FIXTURE";
function servedEntry(extra) {
  return Object.assign({
    shared_endpoint_services: [], routing_dependents: [],
    untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true,
    safety_disclosures: {
      validation: { required_checks: CHECKS, max_proof_seconds: PROOF_SECONDS },
      recovery: STOP_RECOVERY,
    },
  }, extra);
}

(async () => {
  // Boot with the stored session so the app globals (snapshot, busy,
  // configurationConflict, session) are bound as in the real sign-in flow.
  await flush();
  ok(g("session") === "sess-fixture",
    "0: boot with the stored session reaches the bound workspace");
  call(`snapshot = { revision: "rev-1", services: [], unavailable: false }`);

  // -- 1. Served disclosures render verbatim from the served fields.
  const full = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: {
      start: servedEntry({ safety_disclosures: {
        validation: { required_checks: CHECKS, max_proof_seconds: PROOF_SECONDS },
        recovery: START_RECOVERY } }),
      stop: servedEntry(),
      reconnect: servedEntry(),
    },
  });
  const card = disclosureParagraph(full);
  ok(card !== null, "1: a served safety_disclosures entry renders a Safety disclosures paragraph");
  ok(card.className === "nx-muted",
    "1: the disclosure paragraph carries the existing nx-muted class only");
  const cardText = textOf(card);
  ok(cardText.includes(`validation: required checks ${CHECKS.join(", ")}; proof window ${PROOF_SECONDS} seconds`),
    "1: the validation segment renders the served checks and proof window verbatim (served order, no re-sort)");
  ok(cardText.includes(`recovery (start): ${START_RECOVERY}`),
    "1: the start recovery text renders verbatim under its action label");
  ok(cardText.includes(`recovery (stop/reconnect): ${STOP_RECOVERY}`),
    "1: identical served stop/reconnect recovery merges into ONE labelled segment");
  ok(cardText.split("validation:").length === 2,
    "1: identical served validation across actions merges into ONE segment");
  ok(!cardText.includes("impact_token") && !textOf(full).includes("impact_token"),
    "1: no impact_token text anywhere in the card");

  // -- 2. SL-6 shape regression: entries WITHOUT safety_disclosures render the
  //   impact preview paragraph and NO disclosure paragraph (never fabricate).
  const sl6Shape = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: {
      start: { shared_endpoint_services: [], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true },
      stop: { shared_endpoint_services: [], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: true, impact_complete: true },
      reconnect: null,
    },
  });
  ok(paragraphsStarting(sl6Shape, "Server impact preview — ").length === 1,
    "2: the SL-6 impact preview paragraph still renders");
  ok(disclosureParagraph(sl6Shape) === null,
    "2: entries without safety_disclosures render no disclosure paragraph");
  ok(!textOf(sl6Shape).includes("Safety disclosures"),
    "2: no disclosure text anywhere in the sl6-shape card");

  // -- 3. Field absent / all-null preview: nothing renders (SL-6 contract holds).
  const absent = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
  });
  const allNull = renderCardWith({
    desired: null, applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: { start: null, stop: null, reconnect: null },
  });
  ok(disclosureParagraph(absent) === null && !textOf(absent).includes("Safety disclosures"),
    "3: a control row without action_impact_preview renders no disclosure paragraph");
  ok(disclosureParagraph(allNull) === null && !textOf(allNull).includes("Safety disclosures"),
    "3: an all-null action_impact_preview renders no disclosure paragraph");

  // -- 4. Partial disclosures: only served entries render; labels name only
  //   the actions that actually served a recovery text.
  const partial = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: {
      start: servedEntry({ safety_disclosures: {
        validation: { required_checks: CHECKS, max_proof_seconds: PROOF_SECONDS },
        recovery: START_RECOVERY } }),
      stop: null, reconnect: null,
    },
  });
  const partialText = textOf(disclosureParagraph(partial));
  ok(partialText.includes(`recovery (start): ${START_RECOVERY}`),
    "4: the served start recovery renders");
  ok(!partialText.includes("stop") && !partialText.includes("reconnect"),
    "4: actions with a null preview render no recovery label");
  ok(partialText.includes(`proof window ${PROOF_SECONDS} seconds`),
    "4: the served validation renders once");

  // -- 5. Anti-fabrication: a served entry whose disclosure fields are empty
  //   renders NOTHING — the client never substitutes defaults (no invented
  //   checks, no invented proof window, no invented recovery text).
  const empty = renderCardWith({
    desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
    applied: null, retained_intent: null, observed: null,
    runtime_applied: false, operation_pending: false, cleanup_required: false,
    action_impact_preview: {
      start: { shared_endpoint_services: [], routing_dependents: [],
        untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true,
        safety_disclosures: { validation: { required_checks: [], max_proof_seconds: null }, recovery: "" } },
      stop: null, reconnect: null,
    },
  });
  ok(disclosureParagraph(empty) === null,
    "5: empty served disclosure fields render no paragraph (never fabricate defaults)");

  // -- 6. reviewControl dialog: the served disclosure for the exact plan
  //   action renders in the dialog's nx-note register; cancelling sends no
  //   mutation and adds no call.
  const plan = {
    allowed: true, service_id: "svc-alpha", action: "stop", control_revision: 7,
    configuration_revision: "rev-1",
    target: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"],
      desired_revision: 3, configuration_revision: "rev-1" },
    impact: { shared_endpoint_services: [], routing_dependents: [],
      untracked_shared_use: false, requires_acknowledgement: false },
    impact_token: null,
  };
  call(`globalThis.__sl7Plan = ${JSON.stringify(plan)}`);
  call(`controlProjection = {
    configuration_revision: "rev-1", control_revision: 7,
    runtime_binding: "configured", qualification_acquisition: "none",
    services: [{ service_id: "svc-alpha",
      desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      applied: null,
      retained_intent: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      observed: null, runtime_applied: false, operation_pending: false, cleanup_required: false,
      action_impact_preview: {
        start: null,
        stop: { shared_endpoint_services: [], routing_dependents: [],
          untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true,
          safety_disclosures: {
            validation: { required_checks: ["dns"], max_proof_seconds: 7 },
            recovery: "DIALOG-RECOVERY-FIXTURE" } },
        reconnect: null,
      } }],
  };`);
  const callsBefore = apiCalls.length;
  const reviewPromise = call("reviewControl(__sl7Plan)");
  await flush();
  ok(dialog().open === true, "6: the served plan opens the real review dialog");
  const dialogText = textOf(review());
  ok(dialogText.includes("Validation: required checks dns; proof window 7 seconds."),
    "6: the dialog renders the served validation disclosure verbatim");
  ok(dialogText.includes("Recovery: DIALOG-RECOVERY-FIXTURE"),
    "6: the dialog renders the served recovery disclosure verbatim");
  const noteParagraphs = queryAll(review(), "p").filter(
    (node) => node.className === "nx-note" &&
      (/^Validation: /.test(textOf(node)) || /^Recovery: /.test(textOf(node))));
  ok(noteParagraphs.length === 2,
    "6: both disclosures render in the dialog's existing nx-note register");
  ok(!dialogText.includes("impact_token"),
    "6: no impact_token text in the dialog");
  document.getElementById("control-cancel").onclick();
  await reviewPromise;
  await flush();
  ok(dialog().open === false, "6: the cancel handler closes the dialog");
  ok(apiCalls.length === callsBefore,
    "6: the review added no call — the disclosures are read from the served row only");

  // -- 7. Dialog anti-fabrication: a served row WITHOUT disclosures (the SL-5b
  //   shape) renders no disclosure paragraphs, and a row whose preview lacks
  //   the plan's action renders nothing for that action.
  call(`controlProjection.services[0].action_impact_preview = undefined;`);
  const review2 = call("reviewControl(__sl7Plan)");
  await flush();
  const plainText = textOf(review());
  ok(!plainText.includes("Validation:") && !plainText.includes("Recovery:"),
    "7: a served row without safety_disclosures renders no dialog disclosure paragraphs");
  document.getElementById("control-cancel").onclick();
  await review2;
  await flush();

  call(`controlProjection.services[0].action_impact_preview = {
    start: { shared_endpoint_services: [], routing_dependents: [],
      untracked_shared_use: false, requires_acknowledgement: false, impact_complete: true,
      safety_disclosures: { validation: { required_checks: ["dns"], max_proof_seconds: 7 },
        recovery: "DIALOG-RECOVERY-FIXTURE" } },
    stop: null, reconnect: null,
  };`);
  const review3 = call("reviewControl(__sl7Plan)");
  await flush();
  const mismatchText = textOf(review());
  ok(!mismatchText.includes("Validation:") && !mismatchText.includes("Recovery:"),
    "7: a preview entry null for the plan action renders no dialog disclosure");
  document.getElementById("control-cancel").onclick();
  await review3;
  await flush();

  // -- 8. Source pins: no new call site; disclosures are read only from the
  //   served fields; the card block never re-derives from endpoint membership.
  ok((source.match(/api\("\/api\/service-control/g) || []).length === 3,
    "8: the control chain still carries exactly the three existing service-control call sites");
  ok(source.includes("impactPreview[action]?.safety_disclosures"),
    "8: the card reads the disclosure only from the served preview entry");
  ok(source.includes("action_impact_preview?.[plan.action]?.safety_disclosures"),
    "8: the dialog reads the disclosure only from the served snapshot row for the plan action");
  ok((source.match(/Safety disclosures — /g) || []).length === 1,
    "8: exactly one card disclosure render site exists");
  const cardBlock = source.slice(
    source.indexOf("const impactPreview = control?.action_impact_preview"),
    source.indexOf("card.append(actions)"),
  );
  ok(!/endpoint_ids/.test(cardBlock),
    "8: the card preview+disclosure block never re-derives from endpoint membership");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});
