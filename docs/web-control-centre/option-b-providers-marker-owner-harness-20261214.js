// Option B providers marker owner-scoping regression harness (2026-12-14).
// Companion to the final independent review REJECT (report §5a): the id-only
// abandonment marker leaked past a FAILED abandoned operation (Event F) and
// caused a NEW operation's successful result to issue a mistaken cancel of the
// user's fresh staging (Event G control proves the marker is the sole cause).
// Settlement: the marker becomes an owner-scoped Map (providerId -> exact
// operation owner token); selectProvider marks the current owner only; the
// late check requires the marker to match this operation's owner; issue-time
// supersession; finally consumes the matching owner's marker even on
// rejection. This harness asserts the POST-REPAIR invariants and runs against
// a selectable app.js source:
//   node option-b-providers-marker-owner-harness-20261214.js [path-to-app.js]
// default: src/nexus/management/static/app.js (GREEN target).
// RED target: the private frozen byte copy of the pre-patch source retained in
// docs/web-control-centre/evidence/option-b-providers-eventf-g-20261214/
// (SHA-256 180AB3413E3CC2EFCACAB57EF67E54FC9632ACC12A68A88239E7A496AABC35DA):
// the Event F gates fail there (genuine RED, no reconstruction), and pass here.
// Pattern: option-b-providers-residual-harness-20261214.js (node + vm + stub
// DOM; no browser, no DOM engine, no network). All provider snapshots are
// SYNTHETIC fixtures in this file only; no real VPN login, no persistent
// provider account, no runtime/browser/network access.
// Exit 0 = all gates passed; exit 1 = gate failure or harness error.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.resolve(repo, "src", "nexus", "management", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");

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
    // A form's reset() clears every input it contains; the credential inputs
    // are wired as direct children of the credentials form (index.html:78-82).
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

// Browser-fidelity seam: removing a subtree that contains the focused element
// drops focus to <body> (repair-harness seam).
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

// Selector support: bare tag names and ".class" (the code under test uses "button").
function queryAll(root, selector) {
  const trimmed = selector.trim();
  const classWant = /^\.([A-Za-z][\w-]*)$/.exec(trimmed);
  const tagWant = classWant ? null : trimmed.toUpperCase();
  const out = [];
  for (const child of root.childNodes || []) {
    if (child.nodeType === 1) {
      const tagOk = !tagWant || tagWant === child.tagName;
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

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const sessionStorageStub = {
  getItem: (key) => storage.has(key) ? storage.get(key) : null,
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
  setTimeout: () => 0,
  clearTimeout: () => {},
});

// ---------------------------------------------------------------- fixtures
// Minimal boot fixtures (same shape as the residual harness).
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

let providerSnapshot = snapshot([]);
let providerGetFails = false;                     // make provider GETs fail (refresh without evidence)
let cancelResponder = null;                       // governs cancel POSTs
let postResponder = null;                         // governs non-cancel POSTs
let heldSample = null;                            // predicate: hold this sample POST
let heldSampleResolve = null;                     // resolve the held sample POST
let heldCancel = null;                            // predicate: hold this cancel POST
let heldCancelRelease = null;                     // release the held cancel POST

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

// ------------------------------------------------------------------ boot
vm.runInContext(source, context, { filename: "app.js" });

function flush() { return new Promise((resolve) => setImmediate(resolve)); }
function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }

// Marker state access that is safe on BOTH the pre-patch Set and the patched
// owner-scoped Map: has(id) -> membership; ownerOf(id) -> the exact owner token
// the mark records (undefined when the mark is absent or the binding is not a
// Map). Never throws on either source shape.
function markerHas(id) {
  return vm.runInContext(`typeof providerOperationAbandoned !== 'undefined' && providerOperationAbandoned.has(${JSON.stringify(id)})`, context);
}
function markerOwnerOf(id) {
  return vm.runInContext(`typeof providerOperationAbandoned !== 'undefined' && typeof providerOperationAbandoned.get === 'function' ? providerOperationAbandoned.get(${JSON.stringify(id)}) : undefined`, context);
}

// Mirror the real form topology: credential inputs are direct children of the
// credentials form, so form.reset() reaches them.
document.getElementById("provider-credentials-form").append(
  document.getElementById("provider-username"),
  document.getElementById("provider-password"),
);

function railByText(label) {
  return queryAll(document.getElementById("object-rail"), "button").find((n) => textOf(n).trim() === label);
}
// V10 providers STAGE A (real rows, 2026-12-15): #provider-list renders one row
// wrapper per real DTO (plus a heading and notes) keyed by dataset.providerKey;
// the actionable node is the row's "Review setup" button. providerChips() keeps
// one entry per DTO (rows); chipByPrefix returns the row's action button so every
// existing .click()/.focus() site selects exactly as before.
function providerRows() {
  return document.getElementById("provider-list").childNodes
    .filter((n) => n.dataset && n.dataset.providerKey);
}
function providerChips() { return providerRows(); }
function providerActionOf(row) {
  return queryAll(row, "button").find((n) => n.dataset.providerKey);
}
function chipByPrefix(prefix) {
  const row = providerRows().find((n) => textOf(n).startsWith(prefix));
  return row ? providerActionOf(row) : undefined;
}
function providerPosts() {
  return apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "POST")
    .map((c) => JSON.parse(c.options.body));
}
function cancelPosts() { return providerPosts().filter((b) => b.operation === "cancel"); }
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
async function stageCredentials(user, pass) {
  document.getElementById("provider-username").value = user;
  document.getElementById("provider-password").value = pass;
  for (const handler of document.getElementById("provider-credentials-form").listeners.get("submit") || []) {
    handler({ preventDefault() {} });
  }
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // ================================================================ Event F
  // Lifecycle probe (DEFECT-PRESENCE, pre-patch): an abandoned row whose
  // operation FAILS never consumes its marker (the catch path returns before
  // the late branch). The marker survives a refresh (refresh clears uncertain,
  // not the marker). Returning to the row and performing a NEW successful
  // operation therefore meets the late branch via the stale marker: the new
  // operation's own result consumes the marker and, when its response reports
  // the row cancellable, issues a cancel of the NEWER work — a mistaken new
  // cancel over fresh staging. POST-REPAIR the owner-scoped mark is consumed
  // by the failed operation's own finally block, so the newer operation never
  // reconciles through it and issues NO cancel.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  ok(g("providerPending").has("alpha"), "F setup: alpha sample request in flight (held)");
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  ok(markerHas("alpha"), "F setup: the abandoned pending row is marked (pre- and post-patch)");
  // The held sample resolves as a REFUSED result (status 500): the abandoned
  // row's operation fails, so the catch path runs and the late branch never does.
  heldSampleResolve({ status: 500, error: "verifier refused" });
  heldSample = null;
  await flush();
  ok(g("providerUncertain").has("alpha"), "F setup: the failed abandoned operation holds alpha uncertain");
  ok(!markerHas("alpha"),
    "F-1: the FAILED abandoned operation consumes its own owner-scoped mark in its finally block (no leak)");
  ok(g("providerPending").size === 0, "F-1: the failed operation's pending state is cleared");

  // A fresh view clears the uncertain hold but must NOT leave the stale mark.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, credentials_staged: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]);
  ok(!g("providerUncertain").has("alpha"), "F-2: a fresh view clears the prior uncertain hold");
  ok(!markerHas("alpha"), "F-2: a refresh/reopen does not leave a stale abandonment mark behind");

  // Return to alpha and perform a NEW successful operation. Its response reports
  // alpha cancellable at alpha-rev-3 (the fresh staging). POST-REPAIR the stale
  // mark is gone, so the newer operation's result never fires the late branch
  // and issues NO cancel of the newer staging.
  chipByPrefix("Alpha VPN").click();
  const beforeF = cancelPosts().length;
  postResponder = () => snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-3" }),
    providerRow("beta", "Beta VPN"),
  ]);
  await stageCredentials("fresh-user", "fresh-pass");
  await flush();
  postResponder = null;
  const fCancels = cancelPosts().slice(beforeF);
  ok(fCancels.length === 0,
    "F-3: a NEW successful operation after a failed abandoned operation issues NO cancel of the newer staging");
  ok(!markerHas("alpha"), "F-3: no abandonment mark lingers after the newer operation");
  ok(g("providerUncertain").size === 0, "F-3: the newer operation completes cleanly (no unconfirmed hold)");

  // ================================================================ Event G
  // Control (passes on both source shapes): with NO stale marker, the same new
  // operation issues no cancel. This proves the marker was the sole cause of
  // the mistaken cancel in Event F.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, credentials_staged: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]);
  call("providerOperationAbandoned.delete('alpha')"); // clean-slate control (Set/Map-safe)
  chipByPrefix("Alpha VPN").click();
  const beforeG = cancelPosts().length;
  postResponder = () => snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-3" }),
    providerRow("beta", "Beta VPN"),
  ]);
  await stageCredentials("fresh-user", "fresh-pass");
  await flush();
  postResponder = null;
  ok(cancelPosts().length === beforeG, "G: with no stale marker, the same new operation issues no cancel");

  // ================================================================ R2-a
  // Preservation: an abandoned row whose operation SUCCEEDS still reconciles
  // once through the late branch with its own CAS revision (the behaviour the
  // residual repair established; the owner-scoped mark must not regress it).
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  const beforeReconcile = cancelPosts().length;
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();
  const reconciles = cancelPosts().slice(beforeReconcile);
  ok(reconciles.length === 1 && reconciles[0].provider_id === "alpha"
    && reconciles[0].expected_revision === "alpha-rev-2",
    "R2-a: the abandoned pending row reconciles once with its own CAS revision");
  ok(!markerHas("alpha"), "R2-a: the mark is consumed once by the reconciling result");
  ok(!g("providerUncertain").has("alpha"), "R2-a: a successful reconciliation leaves no unconfirmed hold");
  ok(!g("providerPending").has("alpha"), "R2-a: the abandoned row's pending state is cleared");

  // ================================================================ R2-b
  // Preservation: a CAS conflict on the abandoned-row reconciliation leaves a
  // visible session-scoped hold on the affected provider only — no silent
  // discard, no automatic retry, unrelated provider not disabled.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  cancelResponder = () => ({ status: 409, error: "provider setup changed", reason: "provider_setup_changed" });
  providerGetFails = true; // the same-result refresh cannot produce evidence
  const beforeConflict = cancelPosts().length;
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();
  cancelResponder = null;
  ok(cancelPosts().length === beforeConflict + 1, "R2-b: the conflicted reconciliation issued exactly one cancel");
  ok(g("providerUncertain").has("alpha"),
    "R2-b: a CAS conflict leaves a visible unconfirmed hold while no authoritative refresh confirmed it");
  ok(!g("providerUncertain").has("beta"), "R2-b: the unrelated provider is not disabled by the conflict");
  ok(textOf(document.getElementById("message")).includes("unconfirmed"),
    "R2-b: the conflict is reported for reconciliation, never silently discarded");
  const afterConflict = cancelPosts().length;
  await flush();
  ok(cancelPosts().length === afterConflict, "R2-b: no automatic retry after the conflict");
  // A successful authoritative refresh reconciles the unconfirmed hold.
  providerGetFails = false;
  document.getElementById("provider-refresh").click();
  await flush();
  ok(!g("providerUncertain").has("alpha"), "R2-b: the authoritative refresh reconciles the unconfirmed hold");

  // ================================================================ R3
  // Preservation: a superseded late result never cancels credentials staged by
  // a NEWER operation on the same row (ownership fence).
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click(); // operation A (held), pending
  await flush();
  railByText("Overview").click(); // leave while A is pending (alpha not cancellable -> no cancel)
  await flush();
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: true, revision: "alpha-rev-2" })]);
  railByText("Providers").click(); // reopen; A's owner entry still owned by A
  await flush();
  ok(g("providersViewActive") === true, "R3 setup: view reopened (A's late result must still be ownership-fenced)");
  chipByPrefix("Alpha VPN").click(); // reselect alpha for operation C
  const beforeStale = cancelPosts().length;
  document.getElementById("provider-cancel").click(); // operation C (supersedes A's entry)
  await flush();
  ok(cancelPosts().length === beforeStale + 1, "R3 setup: the superseding cancel operation issued its own cancel");
  heldSampleResolve(snapshot([providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-8" })]));
  heldSample = null;
  await flush();
  ok(cancelPosts().length === beforeStale + 1,
    "R3: a superseded late result never cancels (ownership fence; newer staging preserved)");

  // ================================================================ S
  // Preservation: sign-out clears the abandonment state with the rest of the
  // provider state, and the old session's in-flight sample never reconciles in
  // a NEW session (session fence on the late branch).
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  ok(g("providerPending").has("alpha"), "S setup: alpha pending");
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  call("signedOut()");
  await flush();
  ok(vm.runInContext("typeof providerOperationAbandoned === 'undefined' || providerOperationAbandoned.size === 0", context),
    "S-a: sign-out clears the abandonment state (Set/Map-safe)");
  ok(g("providerPending").size === 0 && g("providerUncertain").size === 0,
    "S-a: sign-out clears pending and uncertain sets");
  ok(g("providerSelectedId") === "", "S-a: sign-out clears the committed selection mirror");
  // A new session is established; the old session's late result must not cancel.
  document.getElementById("token").value = "second-password";
  for (const handler of document.getElementById("login-form").listeners.get("submit") || []) {
    handler({ preventDefault() {} });
  }
  await flush();
  ok(g("session") === "sess-second", "S setup: a new session is established");
  const beforeS = cancelPosts().length;
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();
  ok(cancelPosts().length === beforeS, "S: the old session's late result never cancels in the new session");
  ok(!markerHas("alpha"), "S: no marker leak across the session boundary");

  // ================================================================ O-1
  // Owner-scoped marking: switching away from a pending row records the exact
  // owner token of its in-flight operation (pre-patch: the mark is an id-only
  // Set with no owner binding — the gate fails cleanly there).
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  const ownerBeforeSwitch = g("providerOperationOwner").get("alpha");
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  ok(ownerBeforeSwitch !== undefined && markerOwnerOf("alpha") === ownerBeforeSwitch,
    "O-1: the abandonment mark records the exact owner token of the in-flight operation");
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();

  // ================================================================ O-2
  // Return-to-same-provider: switching back to the abandoned pending row adds
  // no mark for the other provider and does not cancel mid-flight (the pending
  // fence blocks it); the in-flight operation's owner entry is untouched.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  const beforeReturn = cancelPosts().length;
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  chipByPrefix("Alpha VPN").click(); // return to the abandoned pending row
  await flush();
  ok(cancelPosts().length === beforeReturn, "O-2: returning to the pending row issues no mid-flight cancel");
  ok(!markerHas("beta"), "O-2: no abandonment mark is added for the other provider");
  ok(markerHas("alpha"), "O-2: the abandoned row's mark survives the round trip (owned by the in-flight op)");
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();

  // ================================================================ O-3
  // Cancel-operation supersession: issuing a cancel for the abandoned row
  // supersedes the stale mark at issue time (the new operation owns the row),
  // so the mark cannot fire for the newer operation's result. The old
  // operation's late result is ownership-fenced and never cancels.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click(); // operation A (held), pending
  await flush();
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending (mark A)
  await flush();
  chipByPrefix("Alpha VPN").click(); // return to the abandoned row
  await flush();
  ok(markerHas("alpha"), "O-3 setup: the abandoned row is marked (owned by operation A)");
  heldCancel = (body) => body.operation === "cancel" && body.provider_id === "alpha";
  const beforeCancelOp = cancelPosts().length;
  document.getElementById("provider-cancel").click(); // operation C (cancel; supersedes A's owner)
  await flush();
  ok(!markerHas("alpha"),
    "O-3: issuing a cancel for the abandoned row supersedes the stale mark at issue time");
  heldCancelRelease();
  heldCancel = null;
  await flush();
  ok(cancelPosts().length === beforeCancelOp + 1, "O-3: the superseding cancel operation issued exactly one cancel");
  // A's late result arrives after C owns the row: ownership-fenced, no cancel.
  heldSampleResolve(snapshot([providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-9" })]));
  heldSample = null;
  await flush();
  ok(cancelPosts().length === beforeCancelOp + 1,
    "O-3: the superseded late result never cancels (ownership fence preserved)");
  ok(!markerHas("alpha"), "O-3: no abandonment mark lingers after the sequence");

  // -- V10 providers layout unit STAGE A (2026-12-15): the two inert namespace
  //   hooks land in the REAL shipped markup and app.js stays keyed on none of
  //   them. This harness's stub DOM does not parse index.html, so the hook
  //   contract is verified against the shipped files directly. No CSS is landed
  //   in STAGE A; row/identity/state/action styling is a later STAGE B slice.
  const v10Markup = fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "index.html"), "utf8");
  const v10Providers = v10Markup.slice(v10Markup.indexOf('<section id="providers"'), v10Markup.indexOf('<section id="editor"'));
  ok(v10Providers.includes('class="nx-panel nx-stack nx-v10-service-providers"'),
    "V10-A: the providers pane root carries nx-v10-service-providers");
  ok(v10Providers.includes('id="provider-list" class="nx-stack nx-v10-providers"'),
    "V10-A: the provider-list container carries nx-v10-providers");
  ok(v10Providers.split("nx-v10-service-providers").length === 2 && v10Providers.split("nx-v10-providers").length === 2,
    "V10-A: each V10 hook appears exactly once in the providers pane");
  ok(!fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8").includes("nx-v10-service-providers")
    && !fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8").includes("nx-v10-providers"),
    "V10-A: app.js carries no logic keyed on the inert hooks");

  // -- V10 providers STAGE A real rows (2026-12-15): live behavioural check on
  //   the current list — one keyed row wrapper per real DTO carrying the
  //   dynamic row hook, and a "Review setup" action button keyed by the same
  //   provider id (the ownership flows above already selected through these
  //   buttons via chipByPrefix).
  ok(providerChips().length === 2
      && providerChips().every((n) => n.dataset.providerKey && n.className.includes("nx-v10-provider-row")),
    "V10-B: live rows are keyed wrappers carrying the dynamic row hook");
  ok(providerChips().every((n) => {
    const action = providerActionOf(n);
    return action && action.tagName === "BUTTON" && textOf(action) === "Review setup"
      && action.dataset.providerKey === n.dataset.providerKey;
  }),
    "V10-B: every live row carries its Review setup action keyed by the row's provider id");

  console.log(`\n${checks - failures}/${checks} assertions passed; failures: ${failures}`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR", error);
  process.exit(1);
});