// Option B providers marker owner-scoping — NEW event-local CORRECT-BEHAVIOR gate
// (2026-12-14, independent marker-owner re-test). Companion to the 40-gate
// marker-owner harness: that harness covers the leak-failed→fresh-stage sequence
// (F-3) and newer-owner supersession via cancel (O-3) and superseded late result
// (R3). This oracle adds the adversarial interleaving those gates do not assert:
//
//   Event H — the OLD abandoned operation FAILS (500) AFTER a NEWER operation
//   has been issued for the same row (issue-time supersession already removed
//   the old mark and re-owned the row). Required correct behavior:
//     H-1 the old operation's failure never clears the newer operation's
//         owner/pending state (owner-match fences);
//     H-2 the old operation's failure never issues a cancel (no stale mark,
//         ownership fence) — the newer staging is never cancelled;
//     H-3 the old failure leaves only a VISIBLE conservative unconfirmed hold
//         (no silent discard), reported explicitly;
//     H-4 the superseding cancel issues exactly one cancel of its own, and a
//         later authoritative refresh reconciles the conservative hold;
//     H-5 no abandonment mark lingers after the sequence, and a further new
//         operation on the row issues no stale reconcile cancel.
//
// These are CORRECT-BEHAVIOR assertions (post-repair invariants), NOT
// defect-presence probes. Pattern: option-b-providers-marker-owner-harness-
// 20261214.js (node + vm + stub DOM; no browser, no DOM engine, no network).
// All provider snapshots are SYNTHETIC fixtures in this file only.
// Exit 0 = all gates pass; exit 1 = gate failure or harness error.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const appPath = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.resolve(__dirname, "..", "..", "..", "..", "src", "nexus", "management", "static", "app.js");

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
    remove() { this.parentNode && this.parentNode.removeChild(this); },
    setAttribute(name, value) { this.attributes.set(name, String(value)); },
    getAttribute(name) { return this.attributes.has(name) ? this.attributes.get(name) : null; },
    removeAttribute(name) { this.attributes.delete(name); },
    addEventListener(type, handler) {
      if (!this.listeners.has(type)) this.listeners.set(type, []);
      this.listeners.get(type).push(handler);
    },
    focus() { document.activeElement = this; },
    querySelectorAll(selector) { return queryAll(this, selector); },
    contains(target) {
      let current = target;
      while (current) {
        if (current === this) return true;
        current = current.parentNode;
      }
      return false;
    },
    getClientRects() { return [{}]; },
    click() {
      for (const handler of this.listeners.get("click") || []) handler({ target: this, preventDefault() {} });
    },
    reset() {
      this.value = "";
      for (const child of this.childNodes) {
        if (typeof child.value === "string") child.value = "";
      }
    },
    close(value) { this.open = false; if (value !== undefined) this.returnValue = value; },
  };
  node.classList = makeClassList(node);
  return node;
}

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

function queryAll(root, selector) {
  const trimmed = selector.trim();
  const classWant = /^\.([A-Za-z][\w-]*)$/.exec(trimmed);
  const tagWant = classWant ? null : trimmed.toUpperCase();
  const out = [];
  for (const child of root.childNodes || []) {
    if (child.nodeType === 1) {
      const tagOk = !tagWant || child.tagName === tagWant;
      const classOk = !classWant || child.classList.contains(classWant[1]);
      if (tagOk && classOk) out.push(child);
    }
    out.push(...queryAll(child, selector));
  }
  return out;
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

// ------------------------------------------------------------ stub network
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

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const sessionStorageStub = {
  getItem: (key) => storage.has(key) ? storage.get(key) : null,
  setItem: (key, value) => storage.set(key, String(value)),
  removeItem: (key) => storage.delete(key),
};
const localStorageStub = { ...sessionStorageStub };

let providerSnapshot = snapshot([]);
let providerGetFails = false;
let cancelResponder = null;
let postResponder = null;
let heldSample = null;
let heldSampleResolve = null;
let heldCancel = null;
let heldCancelRelease = null;

function providerRow(id, name, extra) {
  return {
    id, name, version: "1.0.0", profile_count: 2,
    phase: "credentials_required", credentials_staged: false, setup_hold: false,
    revision: `${id}-rev-1`,
    can_stage: true, can_test: false, can_complete: false, can_cancel: false,
    ...(extra || {}),
  };
}
function snapshot(providers, extra) {
  return { providers, verification_scope: "synthetic", cleanup_hold: false,
    runtime_applied: false, ...(extra || {}) };
}

// Boot fixtures (same shape as the marker-owner harness): the app's init needs
// these routes before the object rail renders.
route("/api/auth", { mode: "password" });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", {
  revision: "rev-1",
  services: [{ service_id: "svc-alpha", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
    incarnation: "inc-a", desired_revision: 1, configured_address: "10.20.0.5:9001" }],
});
route("/api/inventory", { endpoints: [{ endpoint_id: "de-fra-01", status: "static_valid", credential_requirement: "none" }] });
route("/api/status", { configuration_revision: "rev-1", services: [] });
route("/api/service-control", {
  configuration_revision: "rev-1", runtime_binding: "configured", qualification_acquisition: "none",
  services: [{ service_id: "svc-alpha", observed: null, runtime_applied: false, operation_pending: false, cleanup_required: false }],
});
route("/api/accounts", { state: "managed", accounts: [] });
route("/api/login", { csrf: "csrf-second", session: "sess-second" });

route("/api/provider-setup", (options) => {
  if (options.method === "GET") {
    if (providerGetFails) return { status: 503, error: "provider setup unavailable" };
    return providerSnapshot;
  }
  const body = JSON.parse(options.body || "{}");
  if (body.operation === "cancel") {
    if (cancelResponder) return cancelResponder(options);
    if (heldCancel && heldCancel(body)) {
      return new Promise((resolve) => { heldCancelRelease = () => resolve(providerSnapshot); });
    }
    return providerSnapshot;
  }
  if (heldSample && heldSample(body)) {
    return new Promise((resolve) => { heldSampleResolve = resolve; });
  }
  if (postResponder) return postResponder(options);
  return providerSnapshot;
});

const context = vm.createContext({
  document,
  window: { addEventListener() {}, scrollX: 0, scrollY: 0, scrollTo() {} },
  scrollX: 0, scrollY: 0,
  sessionStorage: sessionStorageStub,
  localStorage: localStorageStub,
  fetch: fetchStub,
  navigator: { clipboard: { writeText: async () => {} } },
  location: { port: "8443", protocol: "https:" },
  performance: { now: () => 1000 },
  setTimeout: () => 0,
  clearTimeout: () => {},
});
vm.runInContext(fs.readFileSync(appPath, "utf8"), context, { filename: "app.js" });

// Mirror the real form topology (same seam as the marker-owner harness): the
// credential inputs are direct children of the credentials form, so form.reset()
// reaches them.
document.getElementById("provider-credentials-form").append(
  document.getElementById("provider-username"),
  document.getElementById("provider-password"),
);

function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }
function flush() { return new Promise((resolve) => setImmediate(resolve)); }

function railByText(label) {
  return queryAll(document.getElementById("object-rail"), "button").find((n) => textOf(n).trim() === label);
}
function chipByPrefix(prefix) {
  return document.getElementById("provider-list").childNodes.find((n) => textOf(n).startsWith(prefix));
}
function providerPosts() {
  return apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "POST")
    .map((c) => JSON.parse(c.options.body));
}
function cancelPosts() { return providerPosts().filter((b) => b.operation === "cancel"); }
function markerHas(id) {
  return vm.runInContext(`typeof providerOperationAbandoned !== 'undefined' && providerOperationAbandoned.has(${JSON.stringify(id)})`, context);
}
function resetFixtures() {
  cancelResponder = null;
  postResponder = null;
  providerGetFails = false;
  heldSample = null;
  heldSampleResolve = null;
  heldCancel = null;
  heldCancelRelease = null;
  providerSnapshot = snapshot([]);
}
async function boot(providers) {
  resetFixtures();
  providerSnapshot = snapshot(providers);
  railByText("Providers").click();
  await flush();
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // ================================================================ Event H
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click(); // operation A (held), pending
  await flush();
  ok(g("providerPending").has("alpha"), "H setup: operation A in flight (pending)");
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending (mark A)
  await flush();
  ok(markerHas("alpha"), "H setup: the abandoned pending row is marked (owner A)");
  chipByPrefix("Alpha VPN").click(); // return to the abandoned row
  await flush();
  ok(markerHas("alpha"), "H setup: the mark survives the round trip (still owner A)");

  // NEWER operation C: a cancel supersedes A at issue time (owner -> C, mark
  // removed). Hold C so A's failure interleaves while C is still in flight.
  heldCancel = (body) => body.operation === "cancel" && body.provider_id === "alpha";
  document.getElementById("provider-cancel").click(); // operation C (held)
  await flush();
  const afterC = cancelPosts().length; // C's own cancel POST is recorded at issue
  ok(afterC === 1 && cancelPosts()[0].provider_id === "alpha",
    "H setup: the superseding cancel operation C issued its own cancel");
  ok(!markerHas("alpha"), "H setup: issue-time supersession removed A's mark when C was issued");

  // Interleave: A's sample FAILS (500) while C is still in flight.
  heldSampleResolve({ status: 500, error: "verifier refused" });
  heldSample = null;
  await flush();

  // H-1: A's failure did NOT clear C's pending/owner state.
  ok(g("providerPending").has("alpha"),
    "H-1: the old failed operation did not clear the newer operation's pending state");
  ok(call("providerOperationOwner.get('alpha') !== undefined"),
    "H-1: the old failed operation did not clear the newer operation's owner entry");
  // H-2: A's failure issued NO cancel — the newer staging is never cancelled.
  ok(cancelPosts().length === afterC,
    "H-2: the old failed operation issued no cancel (ownership fence; newer staging preserved)");
  // H-3: A's failure leaves a visible conservative hold, reported explicitly.
  ok(g("providerUncertain").has("alpha"),
    "H-3: the old failed operation leaves a visible conservative unconfirmed hold");
  ok(/refused|unconfirmed/i.test(textOf(document.getElementById("provider-result"))),
    "H-3: the old failure is reported explicitly, never silent");

  // H-4: C resolves cleanly (exactly one cancel total, C's own), and a later
  // authoritative refresh reconciles the conservative hold.
  heldCancelRelease();
  heldCancel = null;
  await flush();
  ok(cancelPosts().length === afterC,
    "H-4: exactly one cancel issued in total — the superseding operation's own");
  document.getElementById("provider-refresh").click();
  await flush();
  ok(!g("providerUncertain").has("alpha"),
    "H-4: the authoritative refresh reconciles the conservative hold");

  // H-5: no mark lingers; a further new operation issues no stale reconcile
  // cancel and creates no new mark.
  ok(!markerHas("alpha"), "H-5: no abandonment mark lingers after the sequence");
  postResponder = () => snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-5" }),
    providerRow("beta", "Beta VPN"),
  ]);
  document.getElementById("provider-username").value = "fresh-user";
  document.getElementById("provider-password").value = "fresh-pass";
  for (const handler of document.getElementById("provider-credentials-form").listeners.get("submit") || []) {
    handler({ preventDefault() {} });
  }
  await flush();
  postResponder = null;
  ok(cancelPosts().length === afterC,
    "H-5: a further new operation after the sequence issues no stale reconcile cancel");
  ok(!markerHas("alpha"), "H-5: no abandonment mark is created by the later operation");
  ok(!g("providerUncertain").has("alpha"), "H-5: the later operation completes cleanly (no hold)");

  console.log(`${checks - failures}/${checks} assertions passed; failures: ${failures}`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR", error);
  process.exit(1);
});