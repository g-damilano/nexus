// SL-5b (2026-12-18) effects-classification-at-the-approval-gate behavioral
// replay — offline only. Evidence artifact for
// docs/web-control-centre/sl5b-effects-classification-20261218.md.
// Pattern: docs/web-control-centre/sl5a-disclosure-harness-20261218.js and
// docs/web-control-centre/option-b-workspace-harness-20261214.js (node + vm +
// stub DOM, no browser, no DOM engine, no network, no fixtures served).
// Evaluates the FULL packaged src/nexus/management/static/app.js so the real
// reviewControl() presentation, the real requestControl() plan-confirmation
// chain and the real dialog cancel/confirm wiring are exercised. SL-5b adds no
// api() call site and no gating change; this replay qualifies that the served
// plan.impact classification is presented inside the existing review dialog and
// that cancelling still sends no mutation.
// Known stub pitfalls (documented in the sl5a harness and honoured here):
// document.activeElement defaults to <body>, never null; getElementById
// auto-creates a flat DIV for unknown ids, so hidden/open state is asserted
// only on ids the real handlers exercise; the stub .click() ignores disabled
// state, so no assertion relies on a click being refused — the cancel path is
// driven through the real $("control-cancel").onclick handler the app assigns.
// All fixtures below are SYNTHETIC and in this file only; no real VPN, server,
// browser or network access.
// Run: node docs/web-control-centre/sl5b-effects-harness-20261218.js
// Exit 0 = every assertion passed; exit 1 = assertion failure or harness error.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.resolve(repo, "src", "nexus", "management", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");
const markup = fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "index.html"), "utf8");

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
    // Additive stub extension for SL-5b: reviewControl()'s finish() removes
    // its "cancel" listener and the dialog close() is faithful to the DOM
    // (fires "close" listeners). No existing SL-5b assertion depends on a
    // listener being refused or dropped silently.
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
    close(value) {
      this.open = false;
      if (value !== undefined) this.returnValue = value;
      for (const handler of this.listeners.get("close") || []) handler({ target: this });
    },
    // Known pitfall: the stub .click() fires handlers regardless of disabled
    // state. The SL-5b assertions never rely on a click being refused; the
    // cancel path is driven through the app-assigned onclick property.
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

// Known pitfall: getElementById auto-creates a flat DIV for unknown ids, so a
// typo'd id never errors — it silently yields a fresh element. The harness
// therefore asserts open/text state only on the ids the real handlers exercise
// (control-dialog, control-review, control-cancel, control-confirm, message)
// and pins the shipped dialog markup separately in section 5.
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
// Real browsers default document.activeElement to <body>, never null; the stub
// must match or render-path focus reads crash on null.dataset.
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
// Boot fixtures: same minimal shape as the sl5a harness boot, plus the bound
// control projection revision. Empty services everywhere: the control-gate
// row is bound below through the same variable refresh() would set, so no
// rich-card render path runs inside this replay.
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
// The action endpoint only needs a 200 shape: the app forwards the plan's
// opaque token and reports the server outcome without parsing a detail body.
route("/api/service-control/action", { recorded: true, revision: 8 });

// The stored session makes the real boot chain run /api/auth -> /api/session
// -> openWorkspace() -> refresh(), binding controlProjection and controlFresh
// exactly as the real sign-in flow does.
storage.set("nexus.management.session", "sess-fixture");

// ------------------------------------------------------------------ boot
vm.runInContext(source, context, { filename: "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }
function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }
function dialog() { return document.getElementById("control-dialog"); }
function review() { return document.getElementById("control-review"); }
function actionCalls() { return apiCalls.filter((entry) => entry.url === "/api/service-control/action"); }
function planCalls() { return apiCalls.filter((entry) => entry.url === "/api/service-control/plan"); }

const IMPACT_PLAN = {
  allowed: true, service_id: "svc-alpha", action: "stop", control_revision: 7,
  configuration_revision: "rev-1",
  target: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"],
    desired_revision: 3, configuration_revision: "rev-1" },
  impact: { shared_endpoint_services: ["svc-orphan"], routing_dependents: ["svc-beta"],
    untracked_shared_use: false, requires_acknowledgement: true },
  impact_token: "tok-sl5b-impact",
};
const NON_IMPACT_PLAN = {
  allowed: true, service_id: "svc-alpha", action: "stop", control_revision: 7,
  configuration_revision: "rev-1",
  target: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"],
    desired_revision: 3, configuration_revision: "rev-1" },
  impact: { shared_endpoint_services: [], routing_dependents: [],
    untracked_shared_use: false, requires_acknowledgement: false },
  impact_token: null,
};

(async () => {
  // Boot with the stored session: the real chain binds the workspace and the
  // empty control projection.
  await flush();
  ok(g("session") === "sess-fixture",
    "0: boot with the stored session reaches the bound workspace");
  ok(g("controlFresh") === true && g("controlProjection.runtime_binding") === "configured",
    "0: the real refresh bound a configured control projection");

  // Bind the control-gate row through the same variable the real refresh()
  // sets, so the frozen controlBlocker() gate sees a retained-intent stop
  // target without any rich-card render path in this replay.
  call(`controlProjection = {
    configuration_revision: "rev-1", control_revision: 7,
    runtime_binding: "configured", qualification_acquisition: "none",
    services: [{ service_id: "svc-alpha",
      desired: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      applied: null,
      retained_intent: { service_id: "svc-alpha", port: 9001, endpoint_ids: ["de-fra-01"], desired_revision: 3 },
      observed: null, runtime_applied: false, operation_pending: false, cleanup_required: false }],
  };`);

  // -- 1. Impact-bearing served plan: the review dialog presents the server's
  //   own classification and the served impact facts; cancelling sends no
  //   mutation and adds no call beyond the single plan POST. The request is
  //   fired, not awaited up front: its promise only settles when the dialog
  //   resolves, so the harness interacts first and awaits after (the same
  //   fire-then-interact pattern the option-b workspace harness uses for the
  //   scoped Stop clicks).
  route("/api/service-control/plan", IMPACT_PLAN);
  let callsBefore = apiCalls.length;
  let plansBefore = planCalls().length;
  let actionsBefore = actionCalls().length;
  const review1 = call('requestControl("svc-alpha", "stop")');
  await flush();
  ok(dialog().open === true,
    "1: the served allowed plan opens the real review dialog");
  const impactText = textOf(review());
  ok(impactText.includes("Server classification: impact-bearing — acknowledgement required."),
    "1: the dialog renders the served impact-bearing classification verbatim");
  ok(!impactText.includes("acknowledgement not required"),
    "1: the non-impact classification is absent for an impact-bearing plan");
  ok(impactText.includes("svc-orphan") && impactText.includes("svc-beta"),
    "1: the served shared_endpoint_services and routing_dependents facts render");
  ok(impactText.includes("Target service: svc-alpha"),
    "1: the existing served target presentation is unchanged");
  ok(document.getElementById("control-confirm").textContent === "Confirm stop",
    "1: the confirm button keeps its existing served-action label");
  const storageKeysBefore = [...storage.keys()].sort();
  document.getElementById("control-cancel").onclick();
  await review1;
  await flush();
  ok(dialog().open === false,
    "1: the cancel handler closes the dialog");
  ok(textOf(document.getElementById("message")).includes("Runtime action cancelled. No action was sent."),
    "1: the cancelled plan reports no action was sent");
  ok(g("cancelControlReview") === null,
    "1: the review cleanup clears the pending-review handle");
  ok(apiCalls.length === callsBefore + 1,
    "1: the whole impact review added exactly one call — the existing plan POST");
  ok(planCalls().length === plansBefore + 1 && planCalls()[plansBefore].options.method === "POST",
    "1: the only added call is the existing plan POST");
  ok(actionCalls().length === actionsBefore,
    "1: cancel sent no action mutation");
  const impactBody = JSON.parse(planCalls()[plansBefore]?.options.body || "{}");
  ok(impactBody.service_id === "svc-alpha" && impactBody.action === "stop",
    "1: the plan request carries the exact target and action");
  ok(JSON.stringify([...storage.keys()].sort()) === JSON.stringify(storageKeysBefore),
    "1: the review added no storage writes");

  // -- 2. Non-impact served plan (dependents empty): the dialog renders the
  //   server's non-impact classification; cancelling still sends no mutation.
  route("/api/service-control/plan", NON_IMPACT_PLAN);
  callsBefore = apiCalls.length;
  plansBefore = planCalls().length;
  actionsBefore = actionCalls().length;
  const review2 = call('requestControl("svc-alpha", "stop")');
  await flush();
  ok(dialog().open === true,
    "2: the non-impact served plan also opens the review dialog");
  const plainText = textOf(review());
  ok(plainText.includes("Server classification: no server-reported dependent impact — acknowledgement not required."),
    "2: the dialog renders the served non-impact classification verbatim");
  ok(!plainText.includes("impact-bearing"),
    "2: the impact-bearing classification is absent without served dependents");
  ok((plainText.match(/None reported by the server\./g) || []).length === 2,
    "2: both empty served impact lists keep their existing muted presentation");
  document.getElementById("control-cancel").onclick();
  await review2;
  await flush();
  ok(dialog().open === false,
    "2: the cancel handler closes the dialog");
  ok(apiCalls.length === callsBefore + 1 && planCalls().length === plansBefore + 1,
    "2: the non-impact review added exactly one call — the existing plan POST");
  ok(actionCalls().length === actionsBefore,
    "2: cancel sent no action mutation");

  // -- 3. The existing plan/apply sequence is intact end to end: confirming
  //   the impact-bearing plan forwards only this plan's opaque impact_token
  //   and issues the one existing action POST; no new call site exists.
  const confirmPlan = { ...IMPACT_PLAN, impact_token: "tok-sl5b-confirm" };
  route("/api/service-control/plan", confirmPlan);
  callsBefore = apiCalls.length;
  plansBefore = planCalls().length;
  actionsBefore = actionCalls().length;
  const review3 = call('requestControl("svc-alpha", "stop")');
  await flush();
  ok(dialog().open === true,
    "3: the confirm replay opens the review dialog with the served classification");
  ok(textOf(review()).includes("Server classification: impact-bearing — acknowledgement required."),
    "3: the classification is presented before the confirm decision");
  document.getElementById("control-confirm").onclick();
  await review3;
  await flush();
  ok(dialog().open === false,
    "3: the confirm handler closes the dialog");
  ok(planCalls().length === plansBefore + 1 && actionCalls().length === actionsBefore + 1,
    "3: the sequence is exactly one plan POST then one action POST");
  const actionBody = JSON.parse(actionCalls()[actionsBefore]?.options.body || "{}");
  ok(actionBody.service_id === "svc-alpha" && actionBody.action === "stop"
    && actionBody.impact_token === "tok-sl5b-confirm",
    "3: the action forwards only this plan's opaque impact_token");
  ok(apiCalls.length === callsBefore + 7,
    "3: the confirmed action added exactly the existing plan+action+five refresh GETs");
  ok(textOf(document.getElementById("message")).includes("completed according to the server"),
    "3: the confirmed action reports the server outcome");
  ok(g("controlFresh") === true,
    "3: the post-action refresh re-bound a fresh control projection as before");

  // -- 4. No new api() call site: the packaged source issues the same control
  //   endpoints as before this slice (static pin, matching the visual
  //   contract test's endpoint inventory).
  ok(source.includes('api("/api/service-control/plan", "POST", body)')
    && source.includes('api("/api/service-control/action", "POST", body)')
    && (source.match(/api\("\/api\/service-control/g) || []).length === 3,
    "4: the control chain still carries exactly the three existing service-control call sites");
  ok(source.includes("plan.impact?.requires_acknowledgement === true"),
    "4: the classification field is read in the packaged source");

  // -- 5. Shipped dialog markup contract (the stub DOM does not parse
  //   index.html): the named-modal aria attributes and the two explicit
  //   buttons are unchanged by this slice.
  const dialogBegin = markup.indexOf('<dialog id="control-dialog"');
  const dialogMarkup = markup.slice(dialogBegin, markup.indexOf("</dialog>", dialogBegin));
  ok(dialogMarkup.includes('aria-labelledby="control-review-title"'),
    "5: the control dialog keeps aria-labelledby=control-review-title");
  ok(dialogMarkup.includes('aria-describedby="control-review-help"'),
    "5: the control dialog keeps aria-describedby=control-review-help");
  ok((dialogMarkup.match(/<button/g) || []).length === 2,
    "5: the control dialog keeps its two explicit buttons");
  ok(dialogMarkup.includes("Cancel or Escape sends no action."),
    "5: the dialog help text keeps the no-mutation-on-cancel contract");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});
